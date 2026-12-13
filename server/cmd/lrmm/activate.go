package main

import (
	"context"
	"encoding/hex"
	"errors"
	"fmt"
	"os"
	"time"

	"github.com/jackc/pgx/v5/pgxpool"
	"lrmm/internal/release"
	"lrmm/internal/store"
)

// activate is an offline compare-and-set. Pin both ends after reviewing
// catalog's diff. Even a rollback adds a revision and keeps the journal.
func activate(ctx context.Context, pool *pgxpool.Pool, db *store.Store) error {
	from, to := os.Getenv("LRMM_FROM"), os.Getenv("LRMM_TO")
	build, err := release.Compile()
	if err != nil {
		return err
	}
	if raw, e := hex.DecodeString(from); e != nil || len(raw) != 32 || from == to || to != build.ID {
		return errors.New("pin distinct LRMM_FROM and LRMM_TO fingerprints from catalog diff")
	}
	conn, err := pool.Acquire(ctx)
	if err != nil {
		return err
	}
	defer conn.Release()
	var ok bool
	if err = conn.QueryRow(ctx, "SELECT pg_try_advisory_lock(18801, 57)").Scan(&ok); err != nil || !ok {
		return errors.New("stop this instance before changing its content")
	}
	r, err := db.Rules(ctx)
	if err != nil {
		return err
	}
	prior := release.Build{ID: from}
	v, err := prior.Decode(r.Data)
	if err != nil {
		return err
	}
	raw, err := build.Encode(v)
	if err != nil {
		return err
	}
	_, err = db.Operate(ctx, store.OperatorChange{Operator: "offline", Role: "maintainer", Action: "publish", RequestID: fmt.Sprintf("edition-%d-%s", r.Version, to), Version: r.Version, Data: raw, At: time.Now().UnixMilli()})
	if err == nil {
		fmt.Printf("published revision %d %s\n", r.Version+1, to)
	}
	return err
}
