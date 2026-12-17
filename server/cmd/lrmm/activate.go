package main

import (
	"context"
	"encoding/hex"
	"errors"
	"fmt"
	"lrmm/internal/config"
	"lrmm/internal/httpapi"
	"os"
	"path/filepath"
	"time"

	"github.com/jackc/pgx/v5/pgxpool"
	"lrmm/internal/release"
	"lrmm/internal/store"
)

// activate is an offline compare-and-set. Pin both ends after reviewing
// catalog's diff. Even a rollback adds a revision and keeps the journal.
func activate(ctx context.Context, pool *pgxpool.Pool, db *store.Store, cfg config.Config, mode string) error {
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
	build.TestWorld = cfg.Profile == "e2e"
	prior := release.Build{ID: from, TestWorld: build.TestWorld}
	v, err := prior.UpgradeValues(r.Data)
	if err != nil {
		return err
	}
	site, err := httpapi.Assets(filepath.Join(cfg.Root, "web"))
	if err != nil {
		return err
	}
	defer site.Close()
	if err = build.CheckSave(ctx, conn); err != nil {
		return err
	}
	if mode == "inspect" {
		fmt.Printf("compatible %d %s -> %s, %d files verified\n", r.Version, from, to, len(site.Files()))
		return nil
	}
	raw, err := build.Encode(v)
	if err != nil {
		return err
	}
	action := "publish"
	if mode == "rollback" {
		action = "rollback"
		// A genuine rollback restores an audited prior configuration verbatim.
		var historical string
		if err = conn.QueryRow(ctx, `SELECT data FROM rule_revisions WHERE data::json->>'manifest'=$1 AND version<$2 ORDER BY version DESC LIMIT 1`, to, r.Version).Scan(&historical); err != nil {
			return fmt.Errorf("no compatible historical target: %w", err)
		}
		raw = []byte(historical)
		if _, err = build.Decode(raw); err != nil {
			return err
		}
	}
	// Never run DDL on a live, unpinned or incompatible world.
	if err = store.Migrate(ctx, pool); err != nil {
		return err
	}
	_, err = db.Operate(ctx, store.OperatorChange{Operator: "offline", Role: "maintainer", Action: action, RequestID: fmt.Sprintf("ed-%d-%.48s", r.Version, to), Version: r.Version, Data: raw, At: time.Now().UnixMilli()})
	if err == nil {
		fmt.Printf("published revision %d %s\n", r.Version+1, to)
	}
	return err
}
