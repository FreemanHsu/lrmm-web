package store

import (
	"context"
	"errors"
	"strings"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
	"github.com/jackc/pgx/v5/pgxpool"
)

type Store struct{ pool *pgxpool.Pool }

func New(pool *pgxpool.Pool) *Store { return &Store{pool} }

func (s *Store) AddAccount(ctx context.Context, account string, hash []byte) error {
	tag, err := s.pool.Exec(ctx, `WITH added AS (
  INSERT INTO accounts(account,password_hash) VALUES($1,$2)
  ON CONFLICT(account) DO NOTHING RETURNING account)
  INSERT INTO login_leases(account) SELECT account FROM added`, account, hash)
	if err == nil && tag.RowsAffected() == 0 {
		return rejection("ACCOUNT_EXISTS")
	}
	return err
}

func (s *Store) Password(ctx context.Context, account string) ([]byte, error) {
	if strings.IndexByte(account, 0) >= 0 {
		return nil, rejection("AUTH_FAILED")
	}
	var hash []byte
	err := s.pool.QueryRow(ctx, `SELECT password_hash FROM accounts WHERE account=$1 AND EXISTS(SELECT FROM login_leases l WHERE l.account=accounts.account AND NOT l.disabled)`, account).Scan(&hash)
	if errors.Is(err, pgx.ErrNoRows) {
		return nil, rejection("AUTH_FAILED")
	}
	return hash, err
}

// ResetLeases must run under the server's exclusive process lock.
func (s *Store) ResetLeases(ctx context.Context) error {
	_, err := s.pool.Exec(ctx, `UPDATE login_leases SET expires_at=NULL WHERE expires_at IS NOT NULL`)
	return err
}

func (s *Store) Acquire(ctx context.Context, account string, now, expires time.Time) (int64, error) {
	if !expires.After(now) {
		return 0, rejection("SESSION_EXPIRED")
	}
	var epoch int64
	err := s.pool.QueryRow(ctx, `UPDATE login_leases SET epoch=epoch+1,expires_at=$3
  WHERE account=$1 AND NOT disabled AND (expires_at IS NULL OR expires_at <= $2) RETURNING epoch`, account, now, expires).Scan(&epoch)
	if errors.Is(err, pgx.ErrNoRows) {
		return 0, rejection("ALREADY_ACTIVE")
	}
	return epoch, err
}

func (s *Store) Renew(ctx context.Context, account string, epoch int64, now, expires time.Time) error {
	if !expires.After(now) {
		return rejection("SESSION_EXPIRED")
	}
	tag, err := s.pool.Exec(ctx, `UPDATE login_leases SET expires_at=GREATEST(expires_at,$4)
  WHERE account=$1 AND NOT disabled AND epoch=$2 AND expires_at > $3`, account, epoch, now, expires)
	if err == nil && tag.RowsAffected() == 0 {
		return rejection("SESSION_EXPIRED")
	}
	return err
}

const characterSQL = `SELECT c.id::text,c.slot,c.name,g.level,g.experience::text,g.gold::text,p.zone,p.x,p.y,
 c.hero_type::text,c.hero_type,c.head,g.str,g.dex,g.aim,g.luck,g.hp,g.mp,p.entry_layer,p.content_version,p.position_revision
 FROM characters c LEFT JOIN progress g ON g.character_id=c.id LEFT JOIN positions p ON p.character_id=c.id
 WHERE c.account=$1`

func readCharacter(row pgx.Row) (Character, error) {
	var c Character
	err := row.Scan(&c.ID, &c.Slot, &c.Name, &c.Level, &c.Experience, &c.Gold, &c.Map, &c.Cell[0], &c.Cell[1],
		&c.Template, &c.Type, &c.Head, &c.Stats.Str, &c.Stats.Dex, &c.Stats.Aim, &c.Stats.Luck, &c.Stats.HP, &c.Stats.MP, &c.EntryLayer, &c.ContentVersion, &c.PositionRevision)
	return c, err
}

func (s *Store) List(ctx context.Context, account string) ([]Character, error) {
	rows, err := s.pool.Query(ctx, characterSQL+" ORDER BY c.slot", account)
	if err != nil {
		return nil, err
	}
	return pgx.CollectRows(rows, func(row pgx.CollectableRow) (Character, error) { return readCharacter(row) })
}

const receiptSQL = `SELECT request_id,digest,kind,version,selection_id,COALESCE(character_id::text,''),slot,result
 FROM receipts WHERE account=$1`

func readOperation(row pgx.Row) (Operation, error) {
	var op Operation
	err := row.Scan(&op.RequestID, &op.Digest, &op.Kind, &op.Version, &op.SelectionID, &op.CharacterID, &op.Slot, &op.Result)
	return op, err
}

type querier interface {
	QueryRow(context.Context, string, ...any) pgx.Row
}

func lookup(ctx context.Context, q querier, account, requestID string) (*Operation, error) {
	op, err := readOperation(q.QueryRow(ctx, receiptSQL+" AND request_id=$2", account, requestID))
	if errors.Is(err, pgx.ErrNoRows) {
		return nil, nil
	}
	if err != nil {
		return nil, err
	}
	return &op, nil
}

func (s *Store) Lookup(ctx context.Context, account, requestID string) (*Operation, error) {
	return lookup(ctx, s.pool, account, requestID)
}

func (s *Store) Recent(ctx context.Context, account string) ([]Operation, error) {
	rows, err := s.pool.Query(ctx, receiptSQL+" ORDER BY sequence_no DESC LIMIT 32", account)
	if err != nil {
		return nil, err
	}
	return pgx.CollectRows(rows, func(row pgx.CollectableRow) (Operation, error) { return readOperation(row) })
}

// The session checks time with its injected clock. Locking this row also fences
// stale writers if another login acquires a new epoch before the write starts.
func (s *Store) write(ctx context.Context, account string, epoch int64, op *Operation, apply func(pgx.Tx, *Operation) error) error {
	return pgx.BeginFunc(ctx, s.pool, func(tx pgx.Tx) error {
		if err := lockLease(ctx, tx, account, epoch); err != nil {
			return err
		}
		if *op == (Operation{}) {
			return apply(tx, nil)
		}
		prior, err := lookup(ctx, tx, account, op.RequestID)
		if err != nil {
			return err
		}
		if prior != nil {
			if prior.Digest != op.Digest || prior.Kind != op.Kind {
				return rejection("ID_CONFLICT")
			}
			return apply(tx, prior)
		}
		if err = apply(tx, nil); err != nil {
			return err
		}
		return insertReceipt(ctx, tx, account, epoch, *op)
	})
}

func lockLease(ctx context.Context, tx pgx.Tx, account string, epoch int64) error {
	var valid bool
	err := tx.QueryRow(ctx, `SELECT epoch=$2 AND expires_at IS NOT NULL AND NOT disabled FROM login_leases WHERE account=$1 FOR UPDATE`, account, epoch).Scan(&valid)
	if errors.Is(err, pgx.ErrNoRows) || (err == nil && !valid) {
		return rejection("SESSION_EXPIRED")
	}
	if err != nil {
		return err
	}
	return nil
}

func insertReceipt(ctx context.Context, tx pgx.Tx, account string, epoch int64, op Operation) error {
	_, err := tx.Exec(ctx, `INSERT INTO receipts(account,epoch,request_id,digest,kind,version,selection_id,character_id,slot,result)
  VALUES ($1,$2,$3,$4,$5,$6,$7,NULLIF($8,'')::bigint,$9,$10)`, account, epoch, op.RequestID, op.Digest, op.Kind, op.Version, op.SelectionID, op.CharacterID, op.Slot, op.Result)
	return err
}

func (s *Store) Release(ctx context.Context, account string, epoch int64, op Operation) error {
	return s.ReleaseAt(ctx, account, epoch, op, nil)
}

func (s *Store) ReleaseAt(ctx context.Context, account string, epoch int64, op Operation, c *Character) error {
	if op != (Operation{}) && op.Kind != "logout" && op.Kind != "cancel" {
		return rejection("INVALID_REQUEST")
	}
	return s.write(ctx, account, epoch, &op, func(tx pgx.Tx, prior *Operation) error {
		// A previous epoch's receipt can never release the current lease.
		if prior != nil {
			return rejection("ID_CONFLICT")
		}
		if c != nil {
			if err := savePosition(ctx, tx, account, *c); err != nil {
				return err
			}
		}
		_, err := tx.Exec(ctx, `UPDATE login_leases SET expires_at=NULL WHERE account=$1`, account)
		return err
	})
}

func (s *Store) Record(ctx context.Context, account string, epoch int64, op Operation) error {
	if op.Kind != "select" {
		return rejection("INVALID_REQUEST")
	}
	return s.write(ctx, account, epoch, &op, func(tx pgx.Tx, prior *Operation) error {
		if prior != nil {
			return nil
		}
		var owned bool
		err := tx.QueryRow(ctx, `SELECT EXISTS (SELECT 1 FROM characters WHERE account=$1 AND slot=$2 AND id::text=$3)`,
			account, op.Slot, op.CharacterID).Scan(&owned)
		if err != nil {
			return err
		}
		if !owned {
			return rejection("NOT_OWNED")
		}
		return nil
	})
}

func (s *Store) Create(ctx context.Context, account string, epoch int64, op Operation, slot int, name, template string) (Character, error) {
	if op.Kind != "create" {
		return Character{}, rejection("INVALID_REQUEST")
	}
	var result Character
	err := s.write(ctx, account, epoch, &op, func(tx pgx.Tx, prior *Operation) error {
		var err error
		if prior != nil {
			result, err = readCharacter(tx.QueryRow(ctx, characterSQL+" AND c.id::text=$2", account, prior.CharacterID))
			return err
		}
		result, err = create(ctx, tx, account, slot, name, template)
		op.CharacterID = result.ID
		op.Slot = slot
		return err
	})
	if err != nil {
		return Character{}, err
	}
	return result, nil
}

func create(ctx context.Context, tx pgx.Tx, account string, slot int, name, template string) (Character, error) {
	if slot < 0 || slot > 2 {
		return Character{}, rejection("INVALID_SLOT")
	}
	var preset Template
	for _, t := range Templates() {
		if t.ID == template {
			preset = t
			break
		}
	}
	if preset.ID == "" {
		return Character{}, rejection("INVALID_TEMPLATE")
	}
	name, key, err := normalizeName(name)
	if err != nil {
		return Character{}, err
	}
	var total int
	var taken bool
	err = tx.QueryRow(ctx, `SELECT count(*),count(*) FILTER (WHERE slot=$2)>0 FROM characters WHERE account=$1`, account, slot).Scan(&total, &taken)
	if err != nil {
		return Character{}, err
	}
	if total >= 3 {
		return Character{}, rejection("FULL")
	}
	if taken {
		return Character{}, rejection("SLOT_TAKEN")
	}
	var id int64
	err = tx.QueryRow(ctx, `INSERT INTO characters(account,slot,name,name_key,hero_type,head) VALUES ($1,$2,$3,$4,$5,$6) RETURNING id`,
		account, slot, name, key, preset.Type, preset.Head).Scan(&id)
	if err != nil {
		var pgErr *pgconn.PgError
		if errors.As(err, &pgErr) && pgErr.Code == "23505" && pgErr.ConstraintName == "characters_name_key_key" {
			return Character{}, rejection("NAME_TAKEN")
		}
		return Character{}, err
	}
	stats := preset.Stats
	if _, err = tx.Exec(ctx, `INSERT INTO progress(character_id,str,dex,aim,luck,hp,mp) VALUES ($1,$2,$3,$4,$5,$6,$7)`,
		id, stats.Str, stats.Dex, stats.Aim, stats.Luck, stats.HP, stats.MP); err != nil {
		return Character{}, err
	}
	if _, err = tx.Exec(ctx, `INSERT INTO character_assets(character_id) VALUES ($1)`, id); err != nil {
		return Character{}, err
	}
	if _, err = tx.Exec(ctx, `INSERT INTO positions(character_id) VALUES ($1)`, id); err != nil {
		return Character{}, err
	}
	return readCharacter(tx.QueryRow(ctx, characterSQL+" AND c.id=$2", account, id))
}
