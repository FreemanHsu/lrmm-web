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

//go:embed 002.sql
var positionsSchema string

//go:embed 003.sql
var assetsSchema string

//go:embed 004.sql
var economySchema string

//go:embed 005.sql
var petsSchema string

//go:embed 006.sql
var adventureSchema string

//go:embed 007.sql
var socialSchema string

//go:embed 008.sql
var settlementSchema string

//go:embed 009.sql
var tradeSchema string

//go:embed 010.sql
var guildSchema string

//go:embed 011.sql
var operatorSchema string

//go:embed 012.sql
var overflowSchema string

//go:embed 013.sql
var archiveSchema string

//go:embed 014.sql
var recoverySchema string

//go:embed 015.sql
var collectionSchema string

const Schema = 15

func Migrate(ctx context.Context, pool *pgxpool.Pool) error {
	return pgx.BeginFunc(ctx, pool, func(tx pgx.Tx) error {
		if err := migrate(ctx, tx, initialSchema); err != nil {
			return err
		}
		if err := upgrade(ctx, tx, []string{positionsSchema, assetsSchema, economySchema, petsSchema, adventureSchema, socialSchema, settlementSchema, tradeSchema, guildSchema, operatorSchema, overflowSchema, archiveSchema, recoverySchema, collectionSchema}); err != nil {
			return err
		}
		_, err := tx.Exec(ctx, `SELECT cl.current_state,rec.fee,r.result,a.state,g.reward,l.delta,l.bank_delta,i.current_state,k.kill_id,d.protected_until,p.picked_by,t.current_state,m.pity_after, q.current_state,sl.requester,sb.owner,ss.cleared,sr.digest,sm.expires_at,sa.membership,ks.hero_xp,sd.owner_id,ord.record,ts.character_id,tm.source_id,bo.wallet,l.bound_after,gu.leader_id,gm.membership,pend.invited,gr.digest,ll.disabled,rr.digest,oa.version,orr.fingerprint
 FROM collection_ledger cl,revival_ledger rec,login_leases ll,rule_revisions rr,operator_audit oa,operator_requests orr,guilds gu,guild_members gm,guild_pending pend,guild_receipts gr,trade_orders ord,trade_sides ts,trade_moves tm,binding_openings bo,kill_settlements ks,settlement_drops sd,social_links sl,social_blocks sb,social_settings ss,social_receipts sr,social_messages sm,social_audience sa,receipts r,item_ledger i,character_assets a,reward_grants g,gp_ledger l,kill_rewards k,ground_drops d,pickups p,pet_ledger t,pet_progress_ledger m,adventure_ledger q LIMIT 0`)
		return err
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
	return encoding == "UTF8" && (database == "lrmm_s1_play" || database == "lrmm_s1_e2e" || database == "lrmm_s1_test" || database == "lrmm_s1_v03" || database == "lrmm_s1_candidate")
}

// Keep the bootstrap checksum immutable. Later migrations are append-only,
// ordered and checked even when no DDL needs to run.
func upgrade(ctx context.Context, tx pgx.Tx, scripts []string) error {
	if _, err := tx.Exec(ctx, `CREATE TABLE IF NOT EXISTS migrations (
        version integer PRIMARY KEY CHECK(version>=2), checksum bytea NOT NULL)`); err != nil {
		return err
	}
	var count, last int
	if err := tx.QueryRow(ctx, `SELECT count(*),COALESCE(max(version),1) FROM migrations`).Scan(&count, &last); err != nil {
		return err
	}
	if count != last-1 || count > len(scripts) {
		return errors.New("unexpected migration sequence")
	}
	for i, script := range scripts {
		v := i + 2
		hash := sha256.Sum256([]byte(script))
		if v <= last {
			var ok bool
			if err := tx.QueryRow(ctx, `SELECT checksum=$2 FROM migrations WHERE version=$1`, v, hash[:]).Scan(&ok); err != nil {
				return err
			}
			if !ok {
				return errors.New("migration checksum mismatch")
			}
			continue
		}
		if _, err := tx.Exec(ctx, script); err != nil {
			return err
		}
		if _, err := tx.Exec(ctx, `INSERT INTO migrations(version,checksum) VALUES($1,$2)`, v, hash[:]); err != nil {
			return err
		}
	}
	_, err := tx.Exec(ctx, `SELECT position_revision FROM positions LIMIT 0`)
	return err
}
