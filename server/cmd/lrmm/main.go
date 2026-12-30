// Command lrmm starts the single-writer local remake service.
package main

import (
	"bufio"
	"context"
	"crypto/sha256"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"log"
	"lrmm/internal/admin"
	"lrmm/internal/archives"
	"lrmm/internal/private"
	"lrmm/internal/release"
	"net"
	"net/http"
	"os"
	"os/signal"
	"path/filepath"
	"regexp"
	"syscall"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"golang.org/x/crypto/bcrypt"
	"lrmm/internal/config"
	"lrmm/internal/httpapi"
	"lrmm/internal/session"
	"lrmm/internal/store"
)

func main() {
	if err := run(); err != nil {
		log.Fatal(err)
	}
}

func run() error {
	if len(os.Args) == 2 && os.Args[1] == "operators" {
		return operatorFile(os.Stdin, os.Stdout)
	}
	if len(os.Args) >= 3 && (os.Args[1] == "cert" || os.Args[1] == "backup" || os.Args[1] == "restore") {
		return candidateTask(os.Args[1:])
	}
	if len(os.Args) != 3 || (os.Args[1] != "rollback" && os.Args[1] != "inspect" && os.Args[1] != "activate" && os.Args[1] != "migrate" && os.Args[1] != "account" && os.Args[1] != "serve") {
		return errors.New("usage: lrmm migrate|account|inspect|activate|rollback|serve play|e2e|test|v03|candidate")
	}
	root, err := os.Getwd()
	if err != nil {
		return err
	}
	cfg, err := config.Local(root, os.Args[2])
	if err != nil {
		return err
	}
	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()
	pc, err := pgxpool.ParseConfig(cfg.DSN)
	if err != nil {
		return err
	}
	// The application accepts no connection overrides from shell profiles.
	if pc.ConnConfig.Host != cfg.Socket || len(pc.ConnConfig.Fallbacks) != 0 || pc.ConnConfig.Database != cfg.Database {
		return errors.New("unexpected database configuration")
	}
	if cfg.Profile == "candidate" {
		if pc.ConnConfig.Port != 55437 || pc.ConnConfig.User != "lrmm_s1" || pc.ConnConfig.TLSConfig != nil {
			return errors.New("unexpected candidate database")
		}
		pc.AfterConnect = func(ctx context.Context, c *pgx.Conn) error { return archives.CheckIdentity(ctx, c, root) }
	}
	pc.MaxConns = 12
	pool, err := pgxpool.NewWithConfig(ctx, pc)
	if err != nil {
		return err
	}
	defer pool.Close()
	if mode := os.Args[1]; mode == "inspect" || mode == "activate" || mode == "rollback" {
		return activate(ctx, pool, store.New(pool), cfg, mode)
	}
	if err = store.Migrate(ctx, pool); err != nil {
		return fmt.Errorf("S1 migration: %w", err)
	}
	db := store.New(pool)
	switch os.Args[1] {
	case "account":
		return addAccount(ctx, db, os.Stdin)
	case "serve":
		return serve(ctx, cfg, pool, db)
	}
	return nil // migrate
}

func addAccount(ctx context.Context, db *store.Store, r io.Reader) error {
	input := bufio.NewScanner(r)
	if !input.Scan() || !regexp.MustCompile(`^[a-zA-Z0-9_-]{3,32}$`).Match(input.Bytes()) {
		return errors.New("account: use 3-32 letters, numbers, _ or -")
	}
	name := input.Text()
	if !input.Scan() || len(input.Bytes()) < 8 || len(input.Bytes()) > 72 {
		return errors.New("password must be 8–72 bytes")
	}
	hash, err := bcrypt.GenerateFromPassword(input.Bytes(), bcrypt.DefaultCost)
	if err != nil {
		return errors.New("could not hash password")
	}
	if err = db.AddAccount(ctx, name, hash); err != nil {
		return errors.New("account could not be created (already exists or database unavailable)")
	}
	return nil
}

func serve(ctx context.Context, cfg config.Config, pool *pgxpool.Pool, db *store.Store) error {
	if cfg.Profile == "test" {
		return errors.New("unit test database is not a web profile")
	}
	assets, err := httpapi.Assets(filepath.Join(cfg.Root, "web"))
	if err != nil {
		return err
	}
	defer assets.Close()
	listener, err := net.Listen("tcp6", cfg.Addr)
	if err != nil {
		return err
	}
	defer listener.Close()
	lock, err := pool.Acquire(ctx)
	if err != nil {
		return err
	}
	defer lock.Release()
	var acquired bool
	if err = lock.QueryRow(ctx, "SELECT pg_try_advisory_lock(18801, 57)").Scan(&acquired); err != nil || !acquired {
		return errors.New("cannot acquire exclusive S1 server lease")
	}
	// Check the publication before touching leases or reading live drops
	// with a potentially incompatible executable.
	fingerprint, err := release.Compile()
	if err != nil {
		return err
	}
	fingerprint.TestWorld = cfg.Profile == "e2e"
	if _, err = fingerprint.Start(ctx, db); err != nil {
		return err
	}
	if err = db.ResetLeases(ctx); err != nil {
		return err
	}
	service := session.New(db, filepath.Join(cfg.Root, "server", "world", "057.json"), time.Now, 2*time.Minute)
	if err = service.Restore(ctx); err != nil {
		return err
	}
	service.Configure()
	// Layout preferences must not follow character IDs into another cluster
	// served on the same loopback port. Never expose the raw cluster ID.
	var cluster string
	if err = lock.QueryRow(ctx, "SELECT system_identifier::text FROM pg_control_system()").Scan(&cluster); err != nil {
		return fmt.Errorf("resolve installation: %w", err)
	}
	scope := sha256.Sum256([]byte("lrmm:layout:v1:" + cluster + ":" + cfg.Database))
	gameAPI := func(host string) http.Handler {
		api := httpapi.New(host, service, assets, pool.Ping)
		api.ContentID = fingerprint.ID
		api.InstallationID = fmt.Sprintf("%x", scope[:16])
		return api
	}
	var stopAdmin, stopPrivate func()
	adminExit := make(chan error, 3)
	if path := os.Getenv("LRMM_OPS_FILE"); path != "" {
		if cfg.Profile != "e2e" && cfg.Profile != "candidate" {
			return errors.New("operator interface is unavailable for this profile")
		}
		host := "127.0.0.1:19405"
		var archive admin.Archives
		if cfg.Profile == "candidate" {
			host = "127.0.0.1:18975"
			files, e := archives.New(cfg.Root, os.Getenv("LRMM_PGBIN"), cfg.Database)
			if e != nil {
				return e
			}
			archive = files
		}
		control, e := admin.New(host, path, db, service, fingerprint, archive)
		if e != nil {
			return e
		}
		socket, e := net.Listen("tcp4", host)
		if e != nil {
			return e
		}
		manager := &http.Server{Handler: control, ReadHeaderTimeout: 4 * time.Second, ReadTimeout: 10 * time.Second, IdleTimeout: 30 * time.Second, MaxHeaderBytes: 8192}
		defer manager.Close()
		defer control.Close()
		stopAdmin = func() {
			control.Close()
			drain, cancel := context.WithTimeout(context.Background(), 10*time.Second)
			defer cancel()
			if err := manager.Shutdown(drain); err != nil {
				manager.Close()
			}
		}
		go func() { adminExit <- manager.Serve(socket) }()
	}
	if cfg.Profile == "candidate" {
		if os.Getenv("LRMM_OPS_FILE") == "" {
			return errors.New("candidate requires local operator credentials")
		}
		shutdown, e := private.Serve(filepath.Join(cfg.Root, "var", "s1", "candidate"), gameAPI, adminExit)
		if e != nil {
			return e
		}
		stopPrivate = shutdown
		defer shutdown()
	}
	service.StartWorld()
	api := gameAPI(cfg.Addr)
	server := &http.Server{
		Handler:           api,
		ReadHeaderTimeout: 5 * time.Second,
		ReadTimeout:       10 * time.Second,
		IdleTimeout:       60 * time.Second,
		MaxHeaderBytes:    16 << 10,
	}
	done := make(chan error, 1)
	go func() { done <- server.Serve(listener) }()
	log.Printf("S1 %s http://%s/", cfg.Profile, cfg.Addr)
	tick := time.NewTicker(2 * time.Second)
	defer tick.Stop()
loop:
	for {
		select {
		case err = <-adminExit:
			break loop
		case <-service.Emergency():
			err = errors.New("uncertain game commit; restart to recover")
			break loop
		case <-ctx.Done():
			break loop
		case err = <-done:
			break loop
		case <-tick.C:
			window := service.Measurements()
			if (cfg.Profile == "e2e" || cfg.Profile == "candidate") && (window.Online > 0 || len(window.Commits) > 0 || len(window.Checkpoints) > 0 || window.Overflow > 0) {
				payload, _ := json.Marshal(window)
				log.Printf("lrmm_sample %s", payload)
			}
			check, cancel := context.WithTimeout(ctx, 2*time.Second)
			err = lock.Ping(check)
			cancel()
			if err != nil {
				break loop
			}
		}
	}
	if stopAdmin != nil {
		stopAdmin()
	}
	if stopPrivate != nil {
		stopPrivate()
	}
	server.SetKeepAlivesEnabled(false)
	service.Close()
	drain, cancel := context.WithTimeout(context.Background(), 8*time.Second)
	defer cancel()
	if shutdownErr := server.Shutdown(drain); shutdownErr != nil {
		server.Close()
		return shutdownErr
	}
	log.Print("S1 stopped")
	return err
}
