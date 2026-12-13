package store

import (
	"context"
	"crypto/sha256"
	_ "embed"
	"errors"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
)

//go:embed 001.sql
var initialSchema string

func Migrate(ctx context.Context, pool *pgxpool.Pool) error {
	return pgx.BeginFunc(ctx, pool, func(tx pgx.Tx) error {
		return migrate(ctx, tx, initialSchema)
	})
}

func migrate(ctx context.Context, tx pgx.Tx, sql string) error {
	var database, encoding string
	if err := tx.QueryRow(ctx, `SELECT current_database(),current_setting('server_encoding')`).Scan(&database, &encoding); err != nil {
		return err
	}
	if !allowedDB(database, encoding) {
		return errors.New("S1 requires a dedicated UTF8 database")
	}
	// Serialize startup and account initialization even on a completely empty DB.
	if _, err := tx.Exec(ctx, `SELECT pg_advisory_xact_lock(1739246,1)`); err != nil {
		return err
	}
	if _, err := tx.Exec(ctx, `CREATE TABLE IF NOT EXISTS s1_schema (
  singleton boolean PRIMARY KEY DEFAULT true CHECK(singleton),
  version integer NOT NULL, checksum bytea NOT NULL, environment text NOT NULL)`); err != nil {
		return err
	}
	var valid bool
	digest := sha256.Sum256([]byte(sql))
	err := tx.QueryRow(ctx, `SELECT version=1 AND checksum=$1 AND environment=current_database() FROM s1_schema`, digest[:]).Scan(&valid)
	if errors.Is(err, pgx.ErrNoRows) {
		if _, err = tx.Exec(ctx, sql); err != nil {
			return err
		}
		_, err = tx.Exec(ctx, `INSERT INTO s1_schema(version,checksum,environment) VALUES (1,$1,current_database())`, digest[:])
		return err
	}
	if err != nil {
		return err
	}
	if !valid {
		return errors.New("S1 database version, migration checksum or environment mismatch")
	}
	// Refuse a partially restored database even if its migration marker survived.
	_, err = tx.Exec(ctx, `SELECT a.password_hash,l.epoch,c.revision,g.experience,p.content_version,r.digest
 FROM accounts a,login_leases l,characters c,progress g,positions p,receipts r LIMIT 0`)
	return err
}

func allowedDB(database, encoding string) bool {
	return encoding == "UTF8" && (database == "lrmm_s1_play" || database == "lrmm_s1_e2e" || database == "lrmm_s1_test")
}
