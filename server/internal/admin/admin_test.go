package admin

import (
	"context"
	"encoding/json"
	"errors"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"

	"lrmm/internal/release"
	"lrmm/internal/session"
	"lrmm/internal/store"
)

const artifact = "b-20261214T120000Z-0123456789abcdef"

type fakeJournal struct {
	operatorStore
	started   chan store.OperatorChange
	completed chan store.OperatorAudit
	reject    bool
}

func (j *fakeJournal) Rules(context.Context) (store.RuleRevision, error) {
	return store.RuleRevision{}, nil
}
func (j *fakeJournal) OperatorRead(context.Context, string) (store.OperatorSnapshot, error) {
	return store.OperatorSnapshot{}, nil
}
func (j *fakeJournal) BeginArchive(ctx context.Context, op store.OperatorChange, name string) error {
	if _, ok := ctx.Deadline(); !ok || ctx.Err() != nil || j.reject {
		return errors.New("cannot record")
	}
	j.started <- op
	return nil
}
func (j *fakeJournal) FinishArchive(ctx context.Context, op store.OperatorChange, name, destination string, ok bool, at int64) error {
	if _, bounded := ctx.Deadline(); !bounded || ctx.Err() != nil || at < op.At {
		return errors.New("invalid audit deadline")
	}
	result := "failure"
	if ok {
		result = "success"
	}
	j.completed <- store.OperatorAudit{Operator: op.Operator, Action: op.Action, RequestID: op.RequestID, Status: result, Archive: name, Destination: destination}
	return nil
}

type delayedArchive struct {
	active chan context.Context
	resume chan struct{}
}

func (f *delayedArchive) List() ([]Backup, error) { return []Backup{{Name: artifact}}, nil }
func (f *delayedArchive) Run(ctx context.Context, action, name string) error {
	f.active <- ctx
	select {
	case <-ctx.Done():
		return ctx.Err()
	case <-f.resume:
		return nil
	}
}

type namedArchive struct{ *delayedArchive }

func (f namedArchive) Save(ctx context.Context) (string, error) {
	return artifact, f.Run(ctx, "backup", "")
}
func (f namedArchive) Restore(ctx context.Context, name string) (string, error) {
	return "/private/isolated/r12345678", f.Run(ctx, "restore", name)
}

func archiveServer(t *testing.T) (*Server, *fakeJournal, *delayedArchive) {
	t.Helper()
	j := &fakeJournal{started: make(chan store.OperatorChange, 2), completed: make(chan store.OperatorAudit, 2)}
	files := &delayedArchive{make(chan context.Context, 2), make(chan struct{})}
	s := &Server{host: "127.0.0.1:18875", db: j, files: namedArchive{files}, build: &release.Build{}, world: &session.Service{}, logins: map[string]*control{}}
	for _, role := range []string{"maintainer", "viewer", "operator"} {
		s.logins[role] = &control{identity: Identity{Name: role + "-id", Role: role}, deadline: time.Now().Add(time.Minute)}
	}
	t.Cleanup(s.Close)
	return s, j, files
}
func dispatchTest(ctx context.Context, s *Server, cookie, role, path, body string) *httptest.ResponseRecorder {
	req := httptest.NewRequestWithContext(ctx, "POST", "http://"+s.host+"/ops/"+path, strings.NewReader(body))
	req.Header.Set("Origin", "http://"+s.host)
	req.Header.Set("Content-Type", "application/json")
	req.Header.Set("X-LRMM-Admin", "1")
	req.AddCookie(&http.Cookie{Name: cookie, Value: role})
	w := httptest.NewRecorder()
	s.ServeHTTP(w, req)
	return w
}
func awaitEvent[T any](t *testing.T, ch <-chan T) T {
	t.Helper()
	select {
	case value := <-ch:
		return value
	case <-time.After(3 * time.Second):
		t.Fatal("operator API blocked")
	}
	var zero T
	return zero
}
func TestArchiveIndependentOfRequest(t *testing.T) {
	for _, action := range []string{"backup", "restore"} {
		t.Run(action, func(t *testing.T) {
			s, j, f := archiveServer(t)
			key := s.cookieName()
			if key != "lrmm_ops_18875" || (&Server{host: "127.0.0.1:18873"}).cookieName() == key {
				t.Fatal("admin cookies overlap")
			}
			request := func(role, path, body string) *httptest.ResponseRecorder {
				return dispatchTest(t.Context(), s, key, role, path, body)
			}
			if dispatchTest(t.Context(), s, "lrmm_ops_18873", "maintainer", "read", "{}").Code != 401 {
				t.Fatal("e2e cookie accepted")
			}
			body := `{"action":"` + action + `"}`
			if action == "restore" {
				body = `{"action":"restore","backup":"` + artifact + `"}`
			}
			for _, role := range []string{"viewer", "operator"} {
				if request(role, "preview", body).Code != 403 {
					t.Fatal("unauthorized preview")
				}
			}
			preview := request("maintainer", "preview", body)
			var token struct {
				Token string `json:"token"`
			}
			if preview.Code != 200 || json.Unmarshal(preview.Body.Bytes(), &token) != nil || token.Token == "" {
				t.Fatal("preview failed")
			}
			confirm := `{"token":"` + token.Token + `"}`
			client, disconnect := context.WithCancel(t.Context())
			defer disconnect()
			out := make(chan int, 1)
			go func() { out <- dispatchTest(client, s, key, "maintainer", "confirm", confirm).Code }()
			job := awaitEvent(t, f.active)
			if len(j.started) != 1 {
				t.Fatal("job started without durable intent")
			}
			op := awaitEvent(t, j.started)
			if op.RequestID == token.Token || op.Role != "maintainer" || op.Operator != "maintainer-id" {
				t.Fatal("missing actor or exposed token")
			}
			disconnect()
			if job.Err() != nil {
				t.Fatal("disconnect cancelled job")
			}
			controls := make(chan bool, 1)
			go func() {
				controls <- request("maintainer", "confirm", confirm).Code == 409 &&
					request("maintainer", "read", "{}").Code == 200 && request("maintainer", "logout", "{}").Code == 200 &&
					request("maintainer", "read", "{}").Code == 401
			}()
			if !awaitEvent(t, controls) {
				t.Fatal("replay, logout or read failed")
			}
			if _, code := s.runArchive(op, ""); code != "ARCHIVE_BUSY" {
				t.Fatal("parallel execution")
			}
			close(f.resume)
			if awaitEvent(t, out) != 200 {
				t.Fatal("archive did not complete")
			}
			end := awaitEvent(t, j.completed)
			if end.Status != "success" || end.Operator != op.Operator || end.RequestID != op.RequestID || end.Archive != artifact ||
				(action == "restore" && end.Destination != "r12345678") || len(j.started)+len(j.completed) != 0 {
				t.Fatal("incorrect archive receipt")
			}
		})
	}
}

func TestArchiveShutdown(t *testing.T) {
	s, j, f := archiveServer(t)
	s.files = f // Original Archives interface remains supported.
	op := store.OperatorChange{Operator: "test", Role: "maintainer", Action: "restore", At: time.Now().UnixMilli(), RequestID: "r1"}
	j.reject = true
	if _, code := s.runArchive(op, artifact); code != "STORAGE_UNAVAILABLE" || len(f.active) > 0 {
		t.Fatal("operation ran after failed claim")
	}
	j.reject = false
	result := make(chan string, 1)
	go func() { _, code := s.runArchive(op, artifact); result <- code }()
	job := awaitEvent(t, f.active)
	s.Close()
	if job.Err() == nil || len(j.completed) != 1 || awaitEvent(t, result) != "BACKUP_UNAVAILABLE" {
		t.Fatal("close did not wait for audit")
	}
	r := awaitEvent(t, j.completed)
	if r.Status != "failure" || r.Archive != artifact {
		t.Fatal("cancelled job lost its target")
	}
	if _, code := s.runArchive(op, artifact); code != "ARCHIVE_BUSY" {
		t.Fatal("job accepted after close")
	}
}
