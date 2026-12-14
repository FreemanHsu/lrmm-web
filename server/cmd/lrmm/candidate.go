package main

import (
	"context"
	"crypto/rand"
	"errors"
	"fmt"
	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"lrmm/internal/archives"
	"lrmm/internal/config"
	"lrmm/internal/private"
	"lrmm/internal/store"
	"os"
	"os/signal"
	"path/filepath"
	"syscall"
	"time"
)

func candidateTask(args []string) error {
	if len(args) < 2 || args[1] != "candidate" {
		return errors.New("candidate only")
	}
	root, err := os.Getwd()
	if err != nil {
		return err
	}
	if args[0] == "cert" && len(args) == 2 {
		return private.Generate(filepath.Join(root, "var", "s1", "candidate"))
	}
	a, err := archives.New(root, os.Getenv("LRMM_PGBIN"), "lrmm_s1_candidate")
	if err != nil {
		return err
	}
	ctx, cancel := context.WithTimeout(context.Background(), 20*time.Minute)
	defer cancel()
	cfg, err := config.Local(root, "candidate")
	if err != nil {
		return err
	}
	pc, err := pgxpool.ParseConfig(cfg.DSN)
	if err != nil {
		return err
	}
	if pc.ConnConfig.Host != cfg.Socket || pc.ConnConfig.Database != cfg.Database || pc.ConnConfig.Port != 55437 || pc.ConnConfig.User != "lrmm_s1" || pc.ConnConfig.TLSConfig != nil || len(pc.ConnConfig.Fallbacks) > 0 {
		return errors.New("unexpected backup endpoint")
	}
	pc.AfterConnect = func(c context.Context, p *pgx.Conn) error { return archives.CheckIdentity(c, p, root) }
	pool, err := pgxpool.NewWithConfig(ctx, pc)
	if err != nil {
		return err
	}
	defer pool.Close()
	db := store.New(pool)
	op := store.OperatorChange{Action: args[0], Operator: "local-cli", Role: "maintainer", At: time.Now().UnixMilli(), RequestID: rand.Text()}
	var name, dest, result string
	if args[0] == "restore" && len(args) == 3 {
		name = args[2]
	} else if args[0] != "backup" || len(args) != 2 {
		return errors.New("expected backup candidate or restore candidate <archive>")
	}
	if err = db.BeginArchive(ctx, op, name); err != nil {
		return err
	}
	ctx, stop := signal.NotifyContext(ctx, os.Interrupt, syscall.SIGTERM)
	defer stop()
	switch {
	case args[0] == "backup" && len(args) == 2:
		result, err = a.Save(ctx)
	case args[0] == "restore" && len(args) == 3:
		result, err = a.Restore(ctx, args[2])
	default:
		return errors.New("expected backup candidate or restore candidate <archive>")
	}
	if err == nil {
		if op.Action == "backup" {
			name = result
		} else {
			dest = filepath.Base(result)
		}
	}
	finish, release := context.WithTimeout(context.Background(), 10*time.Second)
	defer release()
	if e := db.FinishArchive(finish, op, name, dest, err == nil, time.Now().UnixMilli()); e != nil {
		return e
	}
	if err == nil {
		fmt.Println(result)
	}
	return err
}
