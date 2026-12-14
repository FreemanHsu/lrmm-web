// Package archives owns the Unix-only candidate backup and restore paths.
package archives

import (
	"context"
	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net/url"
	"os"
	"os/exec"
	"path/filepath"
	"regexp"
	"sort"
	"strings"
	"sync"
	"syscall"
	"time"

	"github.com/jackc/pgx/v5"
	"lrmm/internal/admin"
	"lrmm/internal/store"
)

const database = "lrmm_s1_candidate"
const port = "55437"
const dumpFile = "database.dump"
const metaFile = "metadata.json"

var (
	archiveName = regexp.MustCompile(`^b-[0-9]{8}T[0-9]{6}Z-[a-f0-9]{16}$`)
	shaHex      = regexp.MustCompile(`^[a-f0-9]{64}$`)
	snapshotID  = regexp.MustCompile(`^[0-9A-F]+-[0-9A-F]+-[0-9]+$`)
	version17   = regexp.MustCompile(`\(PostgreSQL\) 17\.[0-9]+`)
)

type ArchiveStore struct {
	bin, candidate, backups, restores string
	mu                                sync.Mutex
}

var _ admin.Archives = (*ArchiveStore)(nil)

// Captured in the same transaction as pg_export_snapshot(). No player data
// is exposed by the operator list, which projects only name, bytes and at.
type totals struct {
	Schema       int    `json:"schema"`
	RulesVersion int64  `json:"rules_version"`
	RulesDigest  string `json:"rules_digest"`
	Manifest     string `json:"manifest"`
	Accounts     int64  `json:"accounts"`
	Characters   int64  `json:"characters"`
	Gold         int64  `json:"gold"`
	Bank         int64  `json:"bank"`
}
type metadata struct {
	totals
	Name           string `json:"name"`
	Database       string `json:"database"`
	At             int64  `json:"at"`
	CompletedAt    int64  `json:"completed_at"`
	Bytes          int64  `json:"bytes"`
	DatabaseBytes  int64  `json:"database_bytes"`
	SHA256         string `json:"sha256"`
	SoftwareSHA256 string `json:"software_sha256"`
	Postgres       string `json:"postgres"`
}

func (m metadata) valid(name string) bool {
	return archiveName.MatchString(name) && m.Name == name && m.Database == database && m.Bytes > 0 && m.DatabaseBytes > 0 &&
		m.At > 0 && m.CompletedAt >= m.At && m.Schema > 0 && m.RulesVersion > 0 && m.Accounts >= 0 && m.Characters >= 0 && m.Gold >= 0 && m.Bank >= 0 &&
		shaHex.MatchString(m.SHA256) && shaHex.MatchString(m.SoftwareSHA256) && shaHex.MatchString(m.RulesDigest) &&
		shaHex.MatchString(m.Manifest) && strings.HasPrefix(m.Postgres, "17.")
}

func environment() error {
	for _, v := range os.Environ() {
		if strings.HasPrefix(v, "PG") {
			return errors.New("candidate archives require an environment without PG* overrides")
		}
	}
	return nil
}

func socketLength(dir string) error {
	if len(filepath.Join(dir, "socket", ".s.PGSQL."+port)) > 103 {
		return errors.New("candidate or restore Unix socket path exceeds 103 bytes")
	}
	return nil
}

func directory(path string, private bool) error {
	real, err := filepath.EvalSymlinks(path)
	if err != nil {
		return err
	}
	fi, err := os.Lstat(path)
	if err != nil {
		return err
	}
	if real != path || !fi.IsDir() || fi.Sys().(*syscall.Stat_t).Uid != uint32(os.Geteuid()) || fi.Mode().Perm()&0022 != 0 || private && fi.Mode().Perm() != 0700 {
		return errors.New("expected owned non-redirected directory with restricted permissions: " + path)
	}
	return nil
}

func mkdir(path string) error {
	if err := os.Mkdir(path, 0700); err != nil && !errors.Is(err, os.ErrExist) {
		return err
	}
	return directory(path, true)
}

func newStore(root, pgbin, db string) (*ArchiveStore, error) {
	if db != database || !filepath.IsAbs(root) || root == "/" || root != filepath.Clean(root) || strings.ContainsAny(root, "\x00\r\n,\\'") ||
		!filepath.IsAbs(pgbin) || pgbin != filepath.Clean(pgbin) || filepath.Base(pgbin) != "bin" {
		return nil, errors.New("expected fixed candidate database and absolute local paths")
	}
	if err := environment(); err != nil {
		return nil, err
	}
	base := filepath.Join(root, "var", "s1")
	a := &ArchiveStore{candidate: filepath.Join(base, "candidate"), restores: filepath.Join(base, "restores")}
	a.backups = filepath.Join(a.candidate, "backups")
	for _, d := range []string{a.candidate, filepath.Join(a.restores, "r12345678")} {
		if err := socketLength(d); err != nil {
			return nil, err
		}
	}
	for _, d := range []string{root, filepath.Join(root, "var"), base, a.candidate, filepath.Join(a.candidate, "data"), filepath.Join(a.candidate, "socket")} {
		if err := directory(d, filepath.Base(d) == "data" || filepath.Base(d) == "socket"); err != nil {
			return nil, err
		}
	}
	bin, err := filepath.EvalSymlinks(pgbin)
	if err != nil {
		return nil, err
	}
	if filepath.Base(bin) != "bin" || len(filepath.Join(bin, "pg_restore")) >= 1024 {
		return nil, errors.New("PostgreSQL bin path invalid or too long")
	}
	a.bin = bin
	for _, path := range []string{bin, filepath.Join(bin, "initdb"), filepath.Join(bin, "postgres"), filepath.Join(bin, "pg_dump"), filepath.Join(bin, "pg_restore")} {
		fi, err := os.Lstat(path)
		if err != nil {
			return nil, err
		}
		uid := fi.Sys().(*syscall.Stat_t).Uid
		if (uid != 0 && uid != uint32(os.Geteuid())) || fi.Mode().Perm()&0022 != 0 || fi.Mode().Perm()&0111 == 0 ||
			(path == bin && !fi.IsDir()) || (path != bin && !fi.Mode().IsRegular()) {
			return nil, errors.New("untrusted PostgreSQL executable or bin directory")
		}
	}
	return a, nil
}

// New accepts installation configuration only. No executable, DSN, output
// path or restore target is ever selected by an HTTP caller.
func New(root, pgbin, db string) (*ArchiveStore, error) {
	a, err := newStore(root, pgbin, db)
	if err != nil {
		return nil, err
	}
	ctx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
	defer cancel()
	for _, name := range []string{"initdb", "postgres", "pg_dump", "pg_restore"} {
		out, err := a.command(ctx, name, "--version").Output()
		if err != nil || !version17.Match(out) {
			return nil, fmt.Errorf("%s must be PostgreSQL 17", name)
		}
	}
	for _, dir := range []string{a.backups, a.restores} {
		if err := mkdir(dir); err != nil {
			return nil, err
		}
	}
	return a, nil
}

func (a *ArchiveStore) command(ctx context.Context, name string, args ...string) *exec.Cmd {
	cmd := exec.CommandContext(ctx, filepath.Join(a.bin, name), args...)
	cmd.Dir = a.bin
	cmd.Env = []string{"LANG=C", "LC_ALL=C", "PATH=/usr/bin:/bin", "PGCONNECT_TIMEOUT=5", "PGPASSFILE=/var/empty/lrmm-no-password"}
	return cmd
}

func argsFor(dir string) []string {
	return []string{"--host", filepath.Join(dir, "socket"), "--port", port, "--username", "lrmm_s1", "--dbname", database, "--no-password"}
}

func connect(ctx context.Context, dir, db string) (*pgx.Conn, error) {
	if err := environment(); err != nil {
		return nil, err
	}
	socket := filepath.Join(dir, "socket")
	for _, d := range []string{socket, filepath.Join(dir, "data")} {
		if err := directory(d, true); err != nil {
			return nil, err
		}
	}
	fi, err := os.Lstat(filepath.Join(socket, ".s.PGSQL."+port))
	if err != nil {
		return nil, err
	}
	if fi.Mode()&os.ModeSocket == 0 || fi.Sys().(*syscall.Stat_t).Uid != uint32(os.Geteuid()) {
		return nil, errors.New("unexpected PostgreSQL socket")
	}
	opts := url.Values{"host": {socket}, "port": {port}, "passfile": {"/dev/null"}, "sslmode": {"disable"}, "connect_timeout": {"4"}}
	cfg, err := pgx.ParseConfig("postgres://lrmm_s1@/" + db + "?" + opts.Encode())
	if err != nil {
		return nil, err
	}
	if cfg.Host != socket || cfg.Port != 55437 || cfg.Database != db || cfg.User != "lrmm_s1" || cfg.TLSConfig != nil || len(cfg.Fallbacks) != 0 {
		return nil, errors.New("unexpected PostgreSQL connection settings")
	}
	conn, err := pgx.ConnectConfig(ctx, cfg)
	if err != nil {
		return nil, err
	}
	var own bool
	err = conn.QueryRow(ctx, `SELECT current_database()=$1 AND current_user='lrmm_s1' AND inet_client_addr() IS NULL
AND current_setting('data_directory')=$2 AND current_setting('unix_socket_directories')=$3
AND current_setting('port')='55437' AND current_setting('listen_addresses')=''
AND current_setting('server_encoding')='UTF8' AND current_setting('server_version_num')::int/10000=17`, db, filepath.Join(dir, "data"), socket).Scan(&own)
	if err != nil || !own {
		conn.Close(context.Background())
		return nil, errors.New("not the expected Unix-only PostgreSQL 17 cluster")
	}
	return conn, nil
}

func capacity(dir string, size int64, factor uint64) error {
	var disk syscall.Statfs_t
	if err := syscall.Statfs(dir, &disk); err != nil {
		return err
	}
	available := uint64(disk.Bavail) * uint64(disk.Bsize)
	const margin = 512 << 20
	if size <= 0 || available < margin || uint64(size) > (available-margin)/factor {
		return errors.New("insufficient local space for candidate archive or recovery")
	}
	return nil
}

func tag(n int) string {
	b := make([]byte, n)
	rand.Read(b)
	return hex.EncodeToString(b)
}

func hash(r io.Reader) (string, error) {
	h := sha256.New()
	if _, err := io.Copy(h, r); err != nil {
		return "", err
	}
	return hex.EncodeToString(h.Sum(nil)), nil
}

func syncDir(dir string) error {
	f, err := os.Open(dir)
	if err != nil {
		return err
	}
	defer f.Close()
	return f.Sync()
}

func privateFile(path string) (*os.File, error) {
	fd, err := syscall.Open(path, syscall.O_RDONLY|syscall.O_NOFOLLOW|syscall.O_NONBLOCK|syscall.O_CLOEXEC, 0)
	if err != nil {
		return nil, err
	}
	f := os.NewFile(uintptr(fd), path)
	fi, err := f.Stat()
	if err != nil || !fi.Mode().IsRegular() || fi.Mode().Perm() != 0600 || fi.Sys().(*syscall.Stat_t).Uid != uint32(os.Geteuid()) || fi.Sys().(*syscall.Stat_t).Nlink != 1 {
		f.Close()
		return nil, errors.New("expected private archive file")
	}
	return f, nil
}

func (a *ArchiveStore) inspect(name string) (metadata, *os.File, error) {
	var m metadata
	if !archiveName.MatchString(name) {
		return m, nil, errors.New("invalid archive name")
	}
	folder := filepath.Join(a.backups, name)
	for _, d := range []string{a.backups, folder} {
		if err := directory(d, true); err != nil {
			return m, nil, err
		}
	}
	f, err := privateFile(filepath.Join(folder, metaFile))
	if err != nil {
		return m, nil, err
	}
	defer f.Close()
	b, err := io.ReadAll(io.LimitReader(f, 16385))
	if err != nil || len(b) > 16384 || json.Unmarshal(b, &m) != nil || !m.valid(name) {
		return m, nil, errors.New("invalid archive metadata")
	}
	dump, err := privateFile(filepath.Join(folder, dumpFile))
	if err != nil {
		return m, nil, err
	}
	fi, err := dump.Stat()
	if err != nil || fi.Size() != m.Bytes {
		dump.Close()
		return m, nil, errors.New("archive length mismatch")
	}
	return m, dump, nil
}

func (a *ArchiveStore) List() ([]admin.Backup, error) {
	if err := directory(a.backups, true); err != nil {
		return nil, err
	}
	entries, err := os.ReadDir(a.backups)
	if err != nil {
		return nil, err
	}
	rows := []admin.Backup{}
	for _, e := range entries {
		if !archiveName.MatchString(e.Name()) {
			continue
		}
		m, f, err := a.inspect(e.Name())
		if err != nil {
			rows = append(rows, admin.Backup{Name: e.Name(), Invalid: true})
			continue
		}
		f.Close()
		rows = append(rows, admin.Backup{Name: m.Name, At: m.At, Bytes: m.Bytes})
	}
	sort.Slice(rows, func(i, j int) bool { return rows[i].At > rows[j].At })
	return rows, nil
}

func (a *ArchiveStore) Run(ctx context.Context, action, name string) error {
	switch action {
	case "backup":
		if name == "" {
			_, err := a.Save(ctx)
			return err
		}
	case "restore":
		_, err := a.Restore(ctx, name)
		return err
	}
	return errors.New("unknown archive action or invalid argument")
}

const snapshotSQL = `SELECT
(SELECT max(version) FROM public.migrations), version,digest,data::json->>'manifest',
(SELECT count(*) FROM public.accounts),(SELECT count(*) FROM public.characters),
(SELECT coalesce(sum(gold),0)::bigint FROM public.progress),
(SELECT coalesce(sum((state->>'bank')::bigint),0)::bigint FROM public.character_assets)
FROM public.rule_revisions
WHERE EXISTS(SELECT FROM public.s1_schema WHERE environment=current_database())
ORDER BY version DESC LIMIT 1`

func (v *totals) scan(row pgx.Row) error {
	return row.Scan(&v.Schema, &v.RulesVersion, &v.RulesDigest, &v.Manifest, &v.Accounts, &v.Characters, &v.Gold, &v.Bank)
}

// Use the same open file for checksum, table-of-contents check and restore.
func (a *ArchiveStore) verify(ctx context.Context, dump *os.File, m metadata) error {
	digest, err := hash(dump)
	if err != nil {
		return err
	}
	if digest != m.SHA256 {
		return errors.New("archive SHA-256 mismatch")
	}
	if _, err := dump.Seek(0, io.SeekStart); err != nil {
		return err
	}
	cmd := a.command(ctx, "pg_restore", "--list")
	cmd.Stdin = dump
	if err := cmd.Run(); err != nil {
		return fmt.Errorf("unreadable custom archive: %w", err)
	}
	_, err = dump.Seek(0, io.SeekStart)
	return err
}

func (a *ArchiveStore) Save(ctx context.Context) (string, error) {
	a.mu.Lock()
	defer a.mu.Unlock()
	lock, err := a.exclusive()
	if err != nil {
		return "", err
	}
	defer lock.Close()
	if err := directory(a.backups, true); err != nil {
		return "", err
	}
	conn, err := connect(ctx, a.candidate, database)
	if err != nil {
		return "", err
	}
	defer conn.Close(context.Background())
	if err = CheckIdentity(ctx, conn, filepath.Dir(filepath.Dir(filepath.Dir(a.candidate)))); err != nil {
		return "", err
	}
	tx, err := conn.BeginTx(ctx, pgx.TxOptions{IsoLevel: pgx.RepeatableRead, AccessMode: pgx.ReadOnly})
	if err != nil {
		return "", err
	}
	defer tx.Rollback(context.Background())
	m := metadata{Database: database}
	var snap string
	err = tx.QueryRow(ctx, `SELECT pg_export_snapshot(),pg_database_size(current_database()),
current_setting('server_version'),floor(extract(epoch FROM transaction_timestamp())*1000)::bigint`).Scan(&snap, &m.DatabaseBytes, &m.Postgres, &m.At)
	if err != nil {
		return "", err
	}
	if !snapshotID.MatchString(snap) {
		return "", errors.New("invalid snapshot identifier")
	}
	if err := m.scan(tx.QueryRow(ctx, snapshotSQL)); err != nil {
		return "", err
	}
	if m.Schema != store.Schema {
		return "", errors.New("candidate schema mismatch")
	}
	if err := capacity(a.backups, m.DatabaseBytes, 2); err != nil {
		return "", err
	}
	exe, err := os.Executable()
	if err != nil {
		return "", err
	}
	app, err := os.Open(exe)
	if err != nil {
		return "", err
	}
	m.SoftwareSHA256, err = hash(app)
	app.Close()
	if err != nil {
		return "", err
	}
	m.Name = "b-" + time.UnixMilli(m.At).UTC().Format("20060102T150405Z") + "-" + tag(8)
	temp := filepath.Join(a.backups, ".partial-"+m.Name)
	if err := os.Mkdir(temp, 0700); err != nil {
		return "", err
	}
	out, err := os.OpenFile(filepath.Join(temp, dumpFile), os.O_RDWR|os.O_CREATE|os.O_EXCL, 0600)
	if err != nil {
		return "", err
	}
	defer out.Close()
	args := append(argsFor(a.candidate), "--format=custom", "--snapshot="+snap, "--lock-wait-timeout=15s")
	cmd := a.command(ctx, "pg_dump", args...)
	cmd.Stdout = out
	if err := cmd.Run(); err != nil {
		return "", fmt.Errorf("pg_dump failed: %w", err)
	}
	if err := tx.Commit(ctx); err != nil {
		return "", err
	}
	if err := out.Sync(); err != nil {
		return "", err
	}
	m.Bytes, err = out.Seek(0, io.SeekEnd)
	if err != nil {
		return "", err
	}
	if _, err := out.Seek(0, io.SeekStart); err != nil {
		return "", err
	}
	m.SHA256, err = hash(out)
	if err != nil {
		return "", err
	}
	if _, err := out.Seek(0, io.SeekStart); err != nil {
		return "", err
	}
	if err := a.verify(ctx, out, m); err != nil {
		return "", err
	}
	m.CompletedAt = time.Now().UnixMilli()
	if !m.valid(m.Name) {
		return "", errors.New("invalid candidate snapshot")
	}
	f, err := os.OpenFile(filepath.Join(temp, metaFile), os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0600)
	if err != nil {
		return "", err
	}
	defer f.Close()
	if err := json.NewEncoder(f).Encode(m); err != nil {
		return "", err
	}
	if err := f.Sync(); err != nil {
		return "", err
	}
	if err := syncDir(temp); err != nil {
		return "", err
	}
	if err := ctx.Err(); err != nil {
		return "", err
	}
	final := filepath.Join(a.backups, m.Name)
	if _, err := os.Lstat(final); !errors.Is(err, os.ErrNotExist) {
		return "", errors.New("archive destination exists or unavailable")
	}
	if err := os.Rename(temp, final); err != nil {
		return "", err
	}
	return m.Name, syncDir(a.backups)
}

func (a *ArchiveStore) Restore(ctx context.Context, name string) (string, error) {
	a.mu.Lock()
	defer a.mu.Unlock()
	lock, err := a.exclusive()
	if err != nil {
		return "", err
	}
	defer lock.Close()
	if err := environment(); err != nil {
		return "", err
	}
	m, dump, err := a.inspect(name)
	if err != nil {
		return "", err
	}
	defer dump.Close()
	if err := a.verify(ctx, dump, m); err != nil {
		return "", err
	}
	if err := directory(a.restores, true); err != nil {
		return "", err
	}
	if err := capacity(a.restores, max(m.DatabaseBytes, m.Bytes), 3); err != nil {
		return "", err
	}
	folder := filepath.Join(a.restores, "r"+tag(4))
	if err := os.Mkdir(folder, 0700); err != nil {
		return "", err
	}
	if err := a.recover(ctx, folder, dump, m); err != nil {
		return "", fmt.Errorf("isolated restore in %s: %w", folder, err)
	}
	// The success marker is written only after shutdown and reconciliation.
	f, err := os.OpenFile(filepath.Join(folder, "restored.json"), os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0600)
	if err != nil {
		return "", err
	}
	defer f.Close()
	if err := json.NewEncoder(f).Encode(m); err != nil {
		return "", err
	}
	if err := f.Sync(); err != nil {
		return "", err
	}
	return folder, syncDir(folder)
}

func (a *ArchiveStore) recover(ctx context.Context, folder string, dump *os.File, m metadata) (result error) {
	socket, data := filepath.Join(folder, "socket"), filepath.Join(folder, "data")
	if err := os.Mkdir(socket, 0700); err != nil {
		return err
	}
	init := a.command(ctx, "initdb", "-D", data, "-U", "lrmm_s1", "--locale=C", "--encoding=UTF8", "--auth-local=trust", "--auth-host=reject", "--no-clean")
	if err := init.Run(); err != nil {
		return fmt.Errorf("initdb failed: %w", err)
	}
	// Persist isolation for the operator's subsequent startup, even without -o.
	config, err := os.OpenFile(filepath.Join(data, "postgresql.conf"), os.O_APPEND|os.O_WRONLY, 0)
	if err != nil {
		return err
	}
	_, err = fmt.Fprintf(config, "\nlisten_addresses = ''\nport = %s\nunix_socket_directories = '%s'\nunix_socket_permissions = 0700\n", port, socket)
	if closeErr := config.Close(); err == nil {
		err = closeErr
	}
	if err != nil {
		return err
	}
	if err := ctx.Err(); err != nil {
		return err
	}
	// Start the foreground process ourselves. Never signal by PID file; even on
	// cancellation only the child started here receives a fast, clean shutdown.
	server := a.command(context.Background(), "postgres", "-D", data)
	if err := server.Start(); err != nil {
		return err
	}
	done := make(chan struct{})
	var exit error
	go func() { exit = server.Wait(); close(done) }()
	defer func() {
		select {
		case <-done:
			result = errors.Join(result, errors.New("restore server stopped unexpectedly"))
			return
		default:
		}
		if err := server.Process.Signal(os.Interrupt); err != nil {
			result = errors.Join(result, err)
		}
		<-done
		if exit != nil {
			result = errors.Join(result, fmt.Errorf("restore shutdown: %w", exit))
		}
	}()
	start, cancel := context.WithTimeout(ctx, 45*time.Second)
	defer cancel()
	var initial *pgx.Conn
	for {
		select {
		case <-start.Done():
			return fmt.Errorf("isolated startup: %w", start.Err())
		case <-done:
			return errors.New("isolated startup failed")
		case <-time.After(100 * time.Millisecond):
		}
		initial, err = connect(start, folder, "postgres")
		if err == nil {
			break
		}
	}
	_, err = initial.Exec(ctx, "CREATE DATABASE lrmm_s1_candidate TEMPLATE template0 ENCODING 'UTF8'")
	initial.Close(context.Background())
	if err != nil {
		return err
	}
	args := append(argsFor(folder), "--single-transaction", "--exit-on-error", "--no-owner", "--no-privileges")
	restore := a.command(ctx, "pg_restore", args...)
	restore.Stdin = dump
	if err := restore.Run(); err != nil {
		return fmt.Errorf("pg_restore failed: %w", err)
	}
	conn, err := connect(ctx, folder, database)
	if err != nil {
		return err
	}
	defer conn.Close(context.Background())
	var actual totals
	if err := actual.scan(conn.QueryRow(ctx, snapshotSQL)); err != nil {
		return err
	}
	if actual != m.totals {
		return errors.New("restored counters, schema or rules differ from snapshot")
	}
	return nil
}

// CheckIdentity runs on each new application connection, before any schema
// update or lease operation. The control file pins a cluster to its own root.
func CheckIdentity(ctx context.Context, conn *pgx.Conn, root string) error {
	if err := environment(); err != nil {
		return err
	}
	dir := filepath.Join(root, "var", "s1", "candidate")
	for _, path := range []string{dir, filepath.Join(dir, "socket"), filepath.Join(dir, "data")} {
		if err := directory(path, true); err != nil {
			return err
		}
	}
	file := filepath.Join(dir, "cluster.id")
	st, err := os.Lstat(file)
	if err != nil || !st.Mode().IsRegular() || st.Mode().Perm()&0077 != 0 || st.Size() > 512 {
		return errors.New("expected private cluster identity")
	}
	raw, err := os.ReadFile(file)
	if err != nil {
		return err
	}
	var owned bool
	err = conn.QueryRow(ctx, `SELECT current_database()='lrmm_s1_candidate' AND current_user='lrmm_s1' AND inet_client_addr() IS NULL
AND current_setting('data_directory')=$1 AND current_setting('unix_socket_directories')=$2
AND current_setting('port')='55437' AND current_setting('listen_addresses')=''
AND current_setting('server_encoding')='UTF8' AND current_setting('server_version_num')::int/10000=17
AND $3::text=$4::text||' '||system_identifier::text FROM pg_control_system()`, filepath.Join(dir, "data"), filepath.Join(dir, "socket"), strings.TrimSpace(string(raw)), root).Scan(&owned)
	if err != nil || !owned {
		return errors.New("candidate PostgreSQL identity mismatch")
	}
	return nil
}

// The web panel and launchd can request archives concurrently. Lock the
// candidate directory inode so that distinct processes cannot overlap work.
func (a *ArchiveStore) exclusive() (*os.File, error) {
	if err := directory(a.candidate, true); err != nil {
		return nil, err
	}
	d, err := os.Open(a.candidate)
	if err != nil {
		return nil, err
	}
	if err = syscall.Flock(int(d.Fd()), syscall.LOCK_EX|syscall.LOCK_NB); err != nil {
		d.Close()
		return nil, errors.New("archive busy")
	}
	return d, nil
}
