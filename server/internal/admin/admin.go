// Package admin owns a loopback-only control plane. Neither the player API
// nor its web root has a route to these files or these sessions.
package admin

import (
	"context"
	"crypto/rand"
	"embed"
	"encoding/json"
	"errors"
	"io"
	"net/http"
	"os"
	"path/filepath"
	"strings"
	"sync"
	"time"

	"golang.org/x/crypto/bcrypt"
	"lrmm/content"
	"lrmm/internal/release"
	"lrmm/internal/session"
	"lrmm/internal/store"
	"lrmm/internal/tuning"
)

//go:embed ui/index.html ui/admin.css ui/admin.js
var ui embed.FS

type Identity struct {
	Name string `json:"name"`
	Role string `json:"role"`
	Hash string `json:"hash"`
}
type Backup struct {
	Invalid bool   `json:"invalid,omitempty"`
	Name    string `json:"name"`
	Bytes   int64  `json:"bytes"`
	At      int64  `json:"at"`
}
type Archives interface {
	List() ([]Backup, error)
	Run(context.Context, string, string) error
}
type operatorStore interface {
	OperatorRead(context.Context, string) (store.OperatorSnapshot, error)
	Rules(context.Context) (store.RuleRevision, error)
	Operate(context.Context, store.OperatorChange) (int64, error)
	BeginArchive(context.Context, store.OperatorChange, string) error
	FinishArchive(context.Context, store.OperatorChange, string, string, bool, int64) error
}

type request struct {
	Name     string         `json:"name"`
	Password string         `json:"password"`
	Query    string         `json:"query"`
	Action   string         `json:"action"`
	Account  string         `json:"account"`
	Text     string         `json:"text"`
	Values   *tuning.Values `json:"values"`
	Rollback int64          `json:"rollback"`
	Backup   string         `json:"backup"`
	Token    string         `json:"token"`
}
type control struct {
	token           string
	identity        Identity
	deadline, until time.Time
	pending         store.OperatorChange
	backup          string
}
type Server struct {
	host          string
	db            operatorStore
	world         *session.Service
	build         *release.Build
	files         Archives
	accounts      map[string]Identity
	dummy         []byte
	mu            sync.Mutex
	logins        map[string]*control
	failed        []time.Time
	archiveMu     sync.Mutex
	archiveDone   chan struct{}
	cancelArchive context.CancelFunc
	closing       bool
}

func New(host, path string, db *store.Store, world *session.Service, build *release.Build, files Archives) (*Server, error) {
	if !strings.HasPrefix(host, "127.0.0.1:") {
		return nil, errors.New("local admin listener required")
	}
	st, err := os.Lstat(path)
	if err != nil || !st.Mode().IsRegular() || st.Mode().Perm()&0077 != 0 {
		return nil, errors.New("admin account file must be private")
	}
	raw, err := os.ReadFile(path)
	if err != nil {
		return nil, err
	}
	var rows []Identity
	if json.Unmarshal(raw, &rows) != nil || len(rows) == 0 {
		return nil, errors.New("admin roles missing")
	}
	s := &Server{host: host, db: db, world: world, build: build, files: files, accounts: map[string]Identity{}, logins: map[string]*control{}}
	for _, a := range rows {
		cost, e := bcrypt.Cost([]byte(a.Hash))
		if a.Name == "" || s.accounts[a.Name].Name != "" || e != nil || cost < 10 || cost > 14 || a.Role != "viewer" && a.Role != "operator" && a.Role != "maintainer" {
			return nil, errors.New("invalid admin role or hash")
		}
		s.accounts[a.Name] = a
	}
	s.dummy, _ = bcrypt.GenerateFromPassword([]byte(rand.Text()), bcrypt.DefaultCost)
	return s, nil
}

type object = map[string]any

func reply(w http.ResponseWriter, status int, body any) {
	w.Header().Set("Content-Type", "application/json; charset=utf-8")
	w.WriteHeader(status)
	json.NewEncoder(w).Encode(body)
}
func deny(w http.ResponseWriter, status int, code string) { reply(w, status, object{"code": code}) }
func (s *Server) cookieName() string                      { return "lrmm_ops_" + strings.TrimPrefix(s.host, "127.0.0.1:") }
func (s *Server) issue(w http.ResponseWriter, id string, age int) {
	http.SetCookie(w, &http.Cookie{Name: s.cookieName(), Value: id, Path: "/ops/", HttpOnly: true, SameSite: http.SameSiteStrictMode, MaxAge: age})
}
func (s *Server) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	w.Header().Set("Cache-Control", "no-store")
	w.Header().Set("Content-Security-Policy", "default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
	w.Header().Set("X-Content-Type-Options", "nosniff")
	w.Header().Set("Referrer-Policy", "same-origin")
	if r.Host != s.host || r.URL.RawQuery != "" {
		deny(w, 403, "OPERATOR_DENIED")
		return
	}
	if r.Method == "GET" {
		name := map[string]string{"/ops/": "index.html", "/ops/admin.js": "admin.js", "/ops/admin.css": "admin.css"}[r.URL.Path]
		if name == "" {
			http.NotFound(w, r)
			return
		}
		w.Header().Set("Content-Type", map[string]string{"index.html": "text/html; charset=utf-8", "admin.css": "text/css; charset=utf-8", "admin.js": "text/javascript; charset=utf-8"}[name])
		raw, _ := ui.ReadFile("ui/" + name)
		w.Write(raw)
		return
	}
	if r.Method != "POST" || r.Header.Get("Origin") != "http://"+s.host || r.Header.Get("X-LRMM-Admin") != "1" || strings.Split(r.Header.Get("Content-Type"), ";")[0] != "application/json" {
		deny(w, 403, "OPERATOR_DENIED")
		return
	}
	var input request
	d := json.NewDecoder(http.MaxBytesReader(w, r.Body, 8192))
	d.DisallowUnknownFields()
	if d.Decode(&input) != nil || d.Decode(new(any)) != io.EOF {
		deny(w, 422, "INVALID_REQUEST")
		return
	}
	if work := s.dispatch(w, r, input); work != nil {
		work()
	}
}

// Authenticate and consume the one-use token while holding the login lock.
// Any long-running archive work is returned to ServeHTTP with immutable inputs.
func (s *Server) dispatch(w http.ResponseWriter, r *http.Request, input request) (work func()) {
	s.mu.Lock()
	defer s.mu.Unlock()
	now := time.Now()
	for k, l := range s.logins {
		if !now.Before(l.deadline) {
			delete(s.logins, k)
		}
	}
	cookie, _ := r.Cookie(s.cookieName())
	key := ""
	if cookie != nil {
		key = cookie.Value
	}
	if r.URL.Path == "/ops/login" {
		for len(s.failed) > 0 && now.Sub(s.failed[0]) > time.Minute {
			s.failed = s.failed[1:]
		}
		if len(s.failed) >= 12 {
			deny(w, 429, "RATE_LIMITED")
			return
		}
		a, ok := s.accounts[input.Name]
		hash := s.dummy
		if ok {
			hash = []byte(a.Hash)
		}
		if len(input.Password) > 72 || bcrypt.CompareHashAndPassword(hash, []byte(input.Password)) != nil || !ok {
			s.failed = append(s.failed, now)
			deny(w, 401, "AUTH_FAILED")
			return
		}
		delete(s.logins, key)
		id := rand.Text()
		s.logins[id] = &control{identity: a, deadline: now.Add(30 * time.Minute)}
		s.issue(w, id, 1800)
		reply(w, 200, object{"name": a.Name, "role": a.Role})
		return
	}
	l := s.logins[key]
	if l == nil {
		deny(w, 401, "SESSION_EXPIRED")
		return
	}
	ctx := r.Context()
	switch r.URL.Path {
	case "/ops/logout":
		delete(s.logins, key)
		s.issue(w, "", -1)
		reply(w, 200, object{"ok": true})
	case "/ops/read":
		page, err := s.db.OperatorRead(ctx, input.Query)
		if err != nil {
			deny(w, 503, "STORAGE_UNAVAILABLE")
			return
		}
		metrics := s.world.Status()
		var backups = []Backup{}
		if s.files != nil {
			backups, err = s.files.List()
			if err != nil {
				deny(w, 503, "BACKUP_UNAVAILABLE")
				return
			}
		}
		current, err := s.db.Rules(ctx)
		if err != nil {
			deny(w, 503, "STORAGE_UNAVAILABLE")
			return
		}
		reply(w, 200, object{"name": l.identity.Name, "role": l.identity.Role, "presets": tuning.Presets(s.build.TestWorld), "test_world": s.build.TestWorld, "build": object{"id": s.build.ID, "counts": s.build.Counts, "format": 2, "base": content.Base, "changes": s.build.Changes()},
			"data": page, "online": metrics.Online, "metrics": metrics, "backups": backups, "current": object{"version": current.Version, "values": tuning.Current()}})
	case "/ops/preview":
		s.preview(ctx, w, l, input, now)
	case "/ops/confirm":
		op, token, backup := l.pending, l.token, l.backup
		l.pending, l.token, l.backup = store.OperatorChange{}, "", ""
		if op.RequestID == "" || input.Token == "" || token != input.Token || !now.Before(l.until) {
			deny(w, 409, "PREVIEW_EXPIRED")
			return
		}
		op.At = now.UnixMilli()
		if op.Action == "restore" || op.Action == "backup" {
			return func() {
				status, code := s.runArchive(op, backup)
				if code != "" {
					deny(w, status, code)
					return
				}
				reply(w, 200, object{"ok": true})
			}
		}
		s.confirm(ctx, w, op)
	default:
		http.NotFound(w, r)
	}
	return
}

func (s *Server) preview(ctx context.Context, w http.ResponseWriter, l *control, x request, now time.Time) {
	l.pending, l.token, l.backup = store.OperatorChange{}, "", ""
	role := l.identity.Role
	if role == "viewer" || role != "maintainer" && x.Action != "announce" && x.Action != "create" && x.Action != "disable" && x.Action != "enable" {
		deny(w, 403, "OPERATOR_DENIED")
		return
	}
	r, err := s.db.Rules(ctx)
	if err != nil {
		deny(w, 503, "STORAGE_UNAVAILABLE")
		return
	}
	op := store.OperatorChange{RequestID: rand.Text(), Role: role, Operator: l.identity.Name, Version: r.Version, Action: x.Action, At: now.UnixMilli()}
	summary := map[string]string{"create": "创建玩家账号", "enable": "启用玩家账号", "disable": "停用账号并终止在线会话",
		"announce": "向全服发布公告", "publish": "发布新数值版本", "rollback": "恢复历史数值并追加版本", "backup": "创建新服一致性备份", "restore": "恢复到新隔离库，保留当前世界"}[x.Action]
	l.token = rand.Text()
	result := object{"token": l.token}
	switch x.Action {
	case "create", "enable", "disable":
		if x.Account == "" {
			deny(w, 422, "INVALID_REQUEST")
			return
		}
		op.Account = x.Account
		summary += " · " + x.Account
		if x.Action == "create" {
			if len(x.Password) < 8 || len(x.Password) > 72 {
				deny(w, 422, "INVALID_REQUEST")
				return
			}
			op.PasswordHash, err = bcrypt.GenerateFromPassword([]byte(x.Password), bcrypt.DefaultCost)
			if err != nil {
				deny(w, 422, "INVALID_REQUEST")
				return
			}
		}
	case "announce":
		op.Text = x.Text
		summary += " · " + x.Text
	case "publish", "rollback":
		if x.Action == "publish" {
			if x.Values == nil {
				deny(w, 422, "INVALID_RULES")
				return
			}
			op.Data, err = s.build.Encode(*x.Values)
		} else {
			var page store.OperatorSnapshot
			page, err = s.db.OperatorRead(ctx, "")
			for _, row := range page.Rules {
				if row.Version == x.Rollback && row.Version < r.Version {
					op.Data = row.Data
					break
				}
			}
		}
		if err != nil || op.Data == nil {
			deny(w, 422, "INVALID_RULES")
			return
		}
		values, e := s.build.Decode(op.Data)
		if e != nil {
			deny(w, 422, "INVALID_RULES")
			return
		}
		result["version"], result["before_values"], result["after_values"] = r.Version, tuning.Current(), values
		result["before"], result["after"] = release.Preview(tuning.Current()), release.Preview(values)
		a, _ := json.Marshal(tuning.Current())
		b, _ := json.Marshal(values)
		summary += " · " + string(a) + " → " + string(b)
	case "backup", "restore":
		if s.files == nil {
			deny(w, 503, "BACKUP_UNAVAILABLE")
			return
		}
		l.backup = ""
		if x.Action == "restore" {
			files, e := s.files.List()
			if e != nil {
				deny(w, 503, "BACKUP_UNAVAILABLE")
				return
			}
			for _, f := range files {
				if !f.Invalid && f.Name == x.Backup {
					l.backup = f.Name
				}
			}
			if l.backup == "" {
				deny(w, 422, "INVALID_REQUEST")
				return
			}
			summary += " · " + l.backup
		}
	default:
		deny(w, 422, "INVALID_REQUEST")
		return
	}
	l.pending = op
	l.until = now.Add(time.Minute)
	result["summary"] = summary
	reply(w, 200, result)
}

func (s *Server) confirm(ctx context.Context, w http.ResponseWriter, op store.OperatorChange) {
	var err error
	if op.Action == "publish" || op.Action == "rollback" {
		var v tuning.Values
		v, err = s.build.Decode(op.Data)
		if err == nil {
			err = s.world.Publish(ctx, op, v)
		}
	} else if op.Action == "disable" {
		err = s.world.Disable(ctx, op)
	} else {
		_, err = s.db.Operate(ctx, op)
	}
	if err != nil {
		if code := store.Code(err); code != "" {
			deny(w, 409, code)
		} else {
			deny(w, 503, "STORAGE_UNAVAILABLE")
		}
		return
	}
	reply(w, 200, object{"ok": true})
}

// Close cancels only the server-owned job and waits for subprocess cleanup
// and durable completion. Call before HTTP shutdown and before closing the DB.
func (s *Server) Close() {
	s.archiveMu.Lock()
	s.closing = true
	done := s.archiveDone
	if s.cancelArchive != nil {
		s.cancelArchive()
	}
	s.archiveMu.Unlock()
	if done != nil {
		<-done
	}
}

// Browser disconnects must not strand a started job or suppress its outcome.
func (s *Server) runArchive(op store.OperatorChange, source string) (status int, code string) {
	if op.Role != "maintainer" || s.files == nil {
		return 403, "OPERATOR_DENIED"
	}
	s.archiveMu.Lock()
	if s.closing || s.archiveDone != nil {
		s.archiveMu.Unlock()
		return 409, "ARCHIVE_BUSY"
	}
	job, cancel := context.WithTimeout(context.Background(), 20*time.Minute)
	s.archiveDone = make(chan struct{})
	s.cancelArchive = cancel
	s.archiveMu.Unlock()
	defer func() {
		cancel()
		s.archiveMu.Lock()
		close(s.archiveDone)
		s.archiveDone, s.cancelArchive = nil, nil
		s.archiveMu.Unlock()
	}()
	begin, stop := context.WithTimeout(job, 10*time.Second)
	err := s.db.BeginArchive(begin, op, source)
	stop()
	if err != nil {
		if c := store.Code(err); c != "" {
			return 409, c
		}
		return 503, "STORAGE_UNAVAILABLE"
	}

	name, destination, success := source, "", false
	defer func() {
		finish, stop := context.WithTimeout(context.Background(), 10*time.Second)
		defer stop()
		at := time.Now().UnixMilli()
		err := s.db.FinishArchive(finish, op, name, destination, success, at)
		if err != nil && store.Code(err) == "" && finish.Err() == nil {
			// A lost commit response is safe to retry. Never repeat the file operation.
			err = s.db.FinishArchive(finish, op, name, destination, success, at)
		}
		if err != nil {
			status, code = 503, "STORAGE_UNAVAILABLE"
		}
	}()
	if job.Err() != nil {
		return 503, "BACKUP_UNAVAILABLE"
	}
	// The native store returns the exact artifact or isolated restore directory.
	// Keep the minimal Archives interface for existing implementations.
	if files, ok := s.files.(interface {
		Save(context.Context) (string, error)
		Restore(context.Context, string) (string, error)
	}); ok {
		if op.Action == "backup" {
			name, err = files.Save(job)
		} else {
			var folder string
			folder, err = files.Restore(job, source)
			if folder != "" {
				destination = filepath.Base(folder)
			}
		}
	} else {
		err = s.files.Run(job, op.Action, source)
	}
	if err != nil {
		return 503, "BACKUP_UNAVAILABLE"
	}
	success = true
	return 200, ""
}
