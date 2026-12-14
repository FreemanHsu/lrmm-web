//go:build v010receipt

// Replays the original operation identity at the store boundary after upgrade.
// Built separately from the candidate, only for upgrade.py's disposable cluster.
package main

import (
	"context"
	"fmt"
	"os"
	"path/filepath"
	"regexp"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"lrmm/internal/store"
)

func require(ok bool, stage string) {
	if !ok {
		fmt.Fprintln(os.Stderr, "receipt audit:", stage)
		os.Exit(1)
	}
}

type saved struct {
	account string
	op      store.Operation
}

func main() {
	root, err := os.Getwd()
	require(err == nil && regexp.MustCompile(`^/private/tmp/lrmm-v010-up\.[a-zA-Z0-9_-]{8}$`).MatchString(root) && len(os.Args) == 2, "scratch root")
	info, err := os.Lstat(root)
	require(err == nil && info.IsDir() && info.Mode().Perm() == 0700, "private root")
	base := filepath.Join(root, "var/s1/e2e")
	sock := filepath.Join(base, "socket")
	path, err := filepath.EvalSymlinks(sock)
	require(err == nil && path == sock, "socket")
	ctx, cancel := context.WithTimeout(context.Background(), 45*time.Second)
	defer cancel()
	pool, err := pgxpool.New(ctx, "host="+sock+" port=55437 database=lrmm_s1_e2e user=lrmm_s1 sslmode=disable")
	require(err == nil, "connect")
	defer pool.Close()
	var ready bool
	err = pool.QueryRow(ctx, `SELECT current_database()='lrmm_s1_e2e' AND inet_client_addr() IS NULL AND
 current_setting('listen_addresses')='' AND current_setting('data_directory')=$1 AND
 current_setting('unix_socket_directories')=$2 AND (SELECT system_identifier::text FROM pg_control_system())=$3 AND
 (SELECT max(version) FROM migrations)=15 AND (SELECT count(*) FROM characters)=6 AND
 (SELECT count(*) FROM receipts)=30 AND (SELECT count(*) FROM receipts WHERE kind='game')=9 AND
 NOT EXISTS(SELECT FROM login_leases WHERE expires_at>now())`, filepath.Join(base, "data"), sock, os.Args[1]).Scan(&ready)
	require(err == nil && ready, "fixture")
	rows, err := pool.Query(ctx, `SELECT account,request_id,digest,kind,version,selection_id,
 coalesce(character_id::text,''),slot,result FROM receipts`)
	require(err == nil, "history")
	history, err := pgx.CollectRows(rows, func(row pgx.CollectableRow) (saved, error) {
		var s saved
		op := &s.op
		err := row.Scan(&s.account, &op.RequestID, &op.Digest, &op.Kind, &op.Version, &op.SelectionID, &op.CharacterID, &op.Slot, &op.Result)
		return s, err
	})
	require(err == nil && len(history) == 30, "decode")
	db := store.New(pool)
	games := 0
	for _, s := range history {
		prior, err := db.Lookup(ctx, s.account, s.op.RequestID)
		require(err == nil && prior != nil && *prior == s.op, "lookup")
		if s.op.Kind != "game" {
			continue
		}
		now := time.Now()
		epoch, err := db.Acquire(ctx, s.account, now, now.Add(time.Minute))
		require(err == nil, "acquire")
		c := store.Change{Account: s.account, Epoch: epoch, Op: s.op}
		replay := store.Code(db.CommitGame(ctx, []store.Change{c}))
		c.Op.Digest += "!"
		conflict := store.Code(db.CommitGame(ctx, []store.Change{c}))
		require(db.Release(ctx, s.account, epoch, store.Operation{}) == nil, "release")
		require(replay == "REPLAY" && conflict == "ID_CONFLICT", "duplicate or conflict")
		games++
	}
	fmt.Printf("{\"lookups\":%d,\"replayed\":%d,\"conflicts\":%d}\n", len(history), games, games)
}
