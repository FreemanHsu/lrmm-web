package store

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"regexp"
	"strings"
	"time"
	"unicode/utf8"

	"github.com/jackc/pgx/v5"
	"golang.org/x/crypto/bcrypt"
)

type RuleRevision struct {
	Version int64           `json:"version"`
	Data    json.RawMessage `json:"data"`
	Digest  string          `json:"digest"`
	At      int64           `json:"at"`
	Author  string          `json:"author"`
}

// Operator and Role come from the authenticated control-plane session.
// Publish/rollback Data must pass the domain validator before entering the store.
type OperatorChange struct {
	Operator, Role, Action, RequestID, Account, Text string
	PasswordHash                                     []byte `json:"-"`
	Data                                             json.RawMessage
	Version, At                                      int64
}

type OperatorSnapshot struct {
	Stats      OperatorStats       `json:"stats"`
	Accounts   []OperatorAccount   `json:"accounts"`
	Characters []OperatorCharacter `json:"characters"`
	Audit      []OperatorAudit     `json:"audit"`
	Rules      []RuleRevision      `json:"rules"`
}
type OperatorStats struct {
	Accounts   int64 `json:"accounts"`
	Disabled   int64 `json:"disabled"`
	Characters int64 `json:"characters"`
	Guilds     int64 `json:"guilds"`
	Trades     int64 `json:"trades"`
	Kills      int64 `json:"kills"`
	Items      int64 `json:"items"`
	Pets       int64 `json:"pets"`
	Gold       int64 `json:"gold"`
	Bank       int64 `json:"bank"`
	BoundGold  int64 `json:"bound_gold"`
	BoundBank  int64 `json:"bound_bank"`
}
type OperatorAccount struct {
	Account  string   `json:"account"`
	Disabled bool     `json:"disabled"`
	Names    []string `json:"names"`
}
type OperatorCharacter struct {
	Account  string            `json:"account"`
	Hero     Character         `json:"hero"`
	Assets   Assets            `json:"assets"`
	GP       []json.RawMessage `json:"gp"`
	Revivals []json.RawMessage `json:"revivals"`
	Items    []json.RawMessage `json:"items"`
	Pets     []json.RawMessage `json:"pets"`
}
type OperatorAudit struct {
	Operator    string `json:"operator"`
	Role        string `json:"role"`
	Action      string `json:"action"`
	RequestID   string `json:"request_id"`
	Account     string `json:"account"`
	Version     int64  `json:"version"`
	At          int64  `json:"at"`
	Status      string `json:"status"`
	Archive     string `json:"archive,omitempty"`
	Destination string `json:"destination,omitempty"`
	FinishedAt  int64  `json:"finished_at,omitempty"`
}

const ruleQuery = `SELECT version,data,digest,at_ms,author FROM rule_revisions ORDER BY version DESC`

func scanRule(row pgx.Row) (RuleRevision, error) {
	var r RuleRevision
	var data string
	err := row.Scan(&r.Version, &data, &r.Digest, &r.At, &r.Author)
	r.Data = json.RawMessage(data)
	return r, err
}

func (s *Store) Rules(ctx context.Context) (RuleRevision, error) {
	r, err := scanRule(s.pool.QueryRow(ctx, ruleQuery+" LIMIT 1"))
	if errors.Is(err, pgx.ErrNoRows) {
		return RuleRevision{}, nil
	}
	return r, err
}

var operatorAccount = regexp.MustCompile("^[A-Za-z0-9_-]{3,32}$")
var operatorRequest = regexp.MustCompile("^[A-Za-z0-9_.:-]{1,100}$")

func (op OperatorChange) validate() error {
	if op.Role != "operator" && op.Role != "maintainer" {
		return rejection("OPERATOR_DENIED")
	}
	switch op.Action {
	case "create", "enable", "disable", "announce":
	case "publish", "rollback", "backup", "restore":
		if op.Role != "maintainer" {
			return rejection("OPERATOR_DENIED")
		}
	default:
		return rejection("OPERATOR_DENIED")
	}
	invalid := rejection("INVALID_REQUEST")
	if !socialText(op.Operator) || !operatorRequest.MatchString(op.RequestID) || op.Version < 0 || op.At <= 0 {
		return invalid
	}
	if op.Action != "create" && len(op.PasswordHash) != 0 {
		return invalid
	}
	switch op.Action {
	case "create", "disable", "enable":
		if !operatorAccount.MatchString(op.Account) || op.Text != "" || len(op.Data) != 0 {
			return invalid
		}
		if op.Action == "create" {
			if _, err := bcrypt.Cost(op.PasswordHash); err != nil || len(op.PasswordHash) != 60 {
				return invalid
			}
		}
	case "announce":
		if op.Account != "" || len(op.Data) != 0 || !socialText(op.Text) {
			return invalid
		}
	case "publish", "rollback":
		if op.Account != "" || op.Text != "" || !utf8.Valid(op.Data) || !json.Valid(op.Data) || bytes.TrimSpace(op.Data)[0] != '{' || bytes.IndexByte(op.Data, 0) >= 0 {
			return invalid
		}
	case "backup", "restore":
		if op.Account != "" || len(op.Data) != 0 || (op.Text != "success" && op.Text != "failure") {
			return invalid
		}
	}
	return nil
}

// Exclude arrival time and password material. Preserve exact JSON bytes even
// when clients use different encodings of otherwise equal JSON objects.
func (op OperatorChange) fingerprint() [32]byte {
	b, _ := json.Marshal([]any{op.Role, op.Action, op.Account, op.Text, op.Version, string(op.Data)})
	return sha256.Sum256(b)
}

func (s *Store) Operate(ctx context.Context, op OperatorChange) (int64, error) {
	if err := op.validate(); err != nil {
		return 0, err
	}
	var version int64
	err := pgx.BeginFunc(ctx, s.pool, func(tx pgx.Tx) error {
		if _, err := tx.Exec(ctx, `SELECT pg_advisory_xact_lock(1739246,11)`); err != nil {
			return err
		}
		fp := op.fingerprint()
		var old []byte
		err := tx.QueryRow(ctx, `SELECT fingerprint,version FROM operator_requests JOIN operator_audit USING(operator_name,request_id)
WHERE operator_name=$1 AND request_id=$2`, op.Operator, op.RequestID).Scan(&old, &version)
		if err == nil {
			if !bytes.Equal(old, fp[:]) {
				return rejection("ID_CONFLICT")
			}
			return nil
		}
		if !errors.Is(err, pgx.ErrNoRows) {
			return err
		}
		if err := tx.QueryRow(ctx, `SELECT coalesce(max(version),0) FROM rule_revisions`).Scan(&version); err != nil {
			return err
		}
		var status string
		switch op.Action {
		case "create":
			tag, err := tx.Exec(ctx, `WITH added AS (
INSERT INTO accounts(account,password_hash) VALUES($1,$2)
ON CONFLICT(account) DO NOTHING RETURNING account)
INSERT INTO login_leases(account) SELECT account FROM added`, op.Account, op.PasswordHash)
			if err != nil {
				return err
			}
			if tag.RowsAffected() == 0 {
				return rejection("ACCOUNT_EXISTS")
			}
		case "disable", "enable":
			var disabled bool
			err := tx.QueryRow(ctx, `SELECT disabled FROM login_leases WHERE account=$1 FOR UPDATE`, op.Account).Scan(&disabled)
			if errors.Is(err, pgx.ErrNoRows) {
				return rejection("ACCOUNT_NOT_FOUND")
			}
			if err != nil {
				return err
			}
			if disabled == (op.Action == "disable") {
				return rejection("ACCOUNT_STATE")
			}
			if _, err := tx.Exec(ctx, `UPDATE login_leases SET disabled=$2,expires_at=NULL WHERE account=$1`, op.Account, !disabled); err != nil {
				return err
			}
		case "announce":
			if err := AnnounceTx(ctx, tx, op.Text, time.UnixMilli(op.At)); err != nil {
				return err
			}
		case "publish", "rollback":
			if version != op.Version {
				return rejection("STALE_RULES")
			}
			digest := sha256.Sum256(op.Data)
			hexDigest := hex.EncodeToString(digest[:])
			if op.Action == "rollback" {
				var exists bool
				if err := tx.QueryRow(ctx, `SELECT EXISTS(SELECT FROM rule_revisions WHERE digest=$1 AND data=$2)`, hexDigest, string(op.Data)).Scan(&exists); err != nil {
					return err
				}
				if !exists {
					return rejection("RULE_NOT_FOUND")
				}
			}
			version++
			if _, err := tx.Exec(ctx, `INSERT INTO rule_revisions(version,data,digest,author,at_ms) VALUES($1,$2,$3,$4,$5)`,
				version, string(op.Data), hexDigest, op.Operator, op.At); err != nil {
				return err
			}
		case "backup", "restore":
			status = op.Text
		}
		if _, err := tx.Exec(ctx, `INSERT INTO operator_audit(operator_name,request_id,role_name,action,account,version,at_ms,status)
VALUES($1,$2,$3,$4,$5,$6,$7,$8)`, op.Operator, op.RequestID, op.Role, op.Action, op.Account, version, op.At, status); err != nil {
			return err
		}
		_, err = tx.Exec(ctx, `INSERT INTO operator_requests(operator_name,request_id,fingerprint) VALUES($1,$2,$3)`, op.Operator, op.RequestID, fp[:])
		return err
	})
	if err != nil {
		return 0, err
	}
	return version, nil
}

// Inventory totals count item units, including equipped and stored gear.
const operatorTotals = `SELECT
(SELECT count(*) FROM accounts),(SELECT count(*) FROM login_leases WHERE disabled),
(SELECT count(*) FROM characters),(SELECT count(*) FROM guilds),
(SELECT count(*) FROM trade_orders),(SELECT count(*) FROM kill_rewards),
coalesce(sum((SELECT sum((v->>'qty')::bigint) FROM (
SELECT value AS v FROM jsonb_array_elements(state->'bag')
UNION ALL SELECT value FROM jsonb_array_elements(state->'vault')
UNION ALL SELECT value FROM jsonb_each(state->'gear')
UNION ALL SELECT value->'gear' FROM jsonb_array_elements(state->'pets')
) inventory)),0)::bigint,
coalesce(sum(jsonb_array_length(state->'pets')),0),
coalesce(sum(gold),0)::bigint,coalesce(sum((state->>'bank')::bigint),0)::bigint,
coalesce(sum((state->>'bound_gold')::bigint),0)::bigint,coalesce(sum((state->>'bound_bank')::bigint),0)::bigint
FROM character_assets JOIN progress USING(character_id)`

func operatorRows[T any](ctx context.Context, tx pgx.Tx, sql string, scan pgx.RowToFunc[T], args ...any) ([]T, error) {
	rows, err := tx.Query(ctx, sql, args...)
	if err != nil {
		return nil, err
	}
	return pgx.CollectRows(rows, scan)
}

// Use a single snapshot so balances and ledger tails agree even during a trade.
// No session records, password fields, chat or account receipts are queried.
func (s *Store) OperatorRead(ctx context.Context, query string) (OperatorSnapshot, error) {
	var out OperatorSnapshot
	query = strings.TrimSpace(query)
	if !utf8.ValidString(query) || len(query) > 200 || strings.IndexByte(query, 0) >= 0 {
		return out, rejection("INVALID_REQUEST")
	}
	err := pgx.BeginTxFunc(ctx, s.pool, pgx.TxOptions{IsoLevel: pgx.RepeatableRead, AccessMode: pgx.ReadOnly}, func(tx pgx.Tx) error {
		st := &out.Stats
		if err := tx.QueryRow(ctx, operatorTotals).Scan(&st.Accounts, &st.Disabled, &st.Characters, &st.Guilds, &st.Trades, &st.Kills, &st.Items, &st.Pets, &st.Gold, &st.Bank, &st.BoundGold, &st.BoundBank); err != nil {
			return err
		}
		var err error
		out.Accounts, err = operatorRows(ctx, tx, `SELECT a.account,l.disabled,coalesce(array_agg(c.name ORDER BY c.slot) FILTER(WHERE c.id IS NOT NULL),'{}'::text[])
FROM accounts a JOIN login_leases l USING(account) LEFT JOIN characters c USING(account)
GROUP BY a.account,l.disabled ORDER BY a.account`, pgx.RowToStructByPos[OperatorAccount])
		if err != nil {
			return err
		}
		out.Audit, err = operatorRows(ctx, tx, `SELECT operator_name,role_name,action,request_id,account,version,at_ms,status,archive,destination,finished_at
FROM operator_audit ORDER BY sequence_no DESC LIMIT 100`, pgx.RowToStructByPos[OperatorAudit])
		if err != nil {
			return err
		}
		out.Rules, err = operatorRows(ctx, tx, ruleQuery, func(row pgx.CollectableRow) (RuleRevision, error) { return scanRule(row) })
		if err != nil {
			return err
		}
		out.Characters = []OperatorCharacter{}
		if query == "" {
			return nil
		}
		type match struct{ Account, ID string }
		matches, err := operatorRows(ctx, tx, `SELECT account,id::text FROM characters WHERE account=$1 OR name=$1 OR id::text=$1 ORDER BY account,slot`, pgx.RowToStructByPos[match], query)
		if err != nil {
			return err
		}
		for _, m := range matches {
			c := OperatorCharacter{Account: m.Account}
			c.Hero, err = readCharacter(tx.QueryRow(ctx, characterSQL+" AND c.id::text=$2", m.Account, m.ID))
			if err != nil {
				return err
			}
			if err := tx.QueryRow(ctx, `SELECT state FROM character_assets WHERE character_id=$1::text::bigint`, m.ID).Scan(&c.Assets); err != nil {
				return err
			}
			for _, ledger := range []struct {
				target *[]json.RawMessage
				sql    string
			}{
				{&c.GP, `SELECT version,reason,balance_before,balance_after,delta,counterpart,bank_before,bank_after,bank_delta,
bound_before,bound_after,bound_bank_before,bound_bank_after FROM gp_ledger WHERE character_id=$1::text::bigint ORDER BY version DESC`},
				{&c.Revivals, `SELECT version,fee,wallet_before,wallet_after FROM revival_ledger WHERE character_id=$1::text::bigint ORDER BY version DESC`},
				{&c.Items, `SELECT version,item_id,prior,current_state,opening FROM item_ledger WHERE character_id=$1::text::bigint ORDER BY version DESC,item_id`},
				{&c.Pets, `SELECT version,pet_id,prior,current_state FROM pet_ledger WHERE character_id=$1::text::bigint ORDER BY version DESC,pet_id`},
			} {
				*ledger.target, err = operatorRows(ctx, tx, "SELECT to_jsonb(rec) FROM ("+ledger.sql+" LIMIT 50) rec", pgx.RowTo[json.RawMessage], m.ID)
				if err != nil {
					return err
				}
			}
			out.Characters = append(out.Characters, c)
		}
		return nil
	})
	if err != nil {
		return OperatorSnapshot{}, err
	}
	return out, nil
}

var archiveName = regexp.MustCompile(`^b-[0-9]{8}T[0-9]{6}Z-[0-9a-f]{16}$`)
var restoreName = regexp.MustCompile(`^r[0-9a-f]{8}$`)

func archiveIntent(op OperatorChange, name string) error {
	if op.Role != "maintainer" || (op.Action != "backup" && op.Action != "restore") {
		return rejection("OPERATOR_DENIED")
	}
	if !socialText(op.Operator) || !operatorRequest.MatchString(op.RequestID) || op.At <= 0 || op.Version < 0 ||
		op.Text != "" || op.Account != "" || len(op.PasswordHash) != 0 || len(op.Data) != 0 ||
		(op.Action == "backup" && name != "") || (op.Action == "restore" && !archiveName.MatchString(name)) {
		return rejection("INVALID_REQUEST")
	}
	return nil
}

// BeginArchive is an execution claim, not an idempotent command acknowledgement.
// A repeated request must never authorize another external side effect.
func (s *Store) BeginArchive(ctx context.Context, op OperatorChange, name string) error {
	if err := archiveIntent(op, name); err != nil {
		return err
	}
	op.Text = name
	fp := op.fingerprint()
	tag, err := s.pool.Exec(ctx, `WITH claimed AS (
INSERT INTO operator_audit(operator_name,request_id,role_name,action,account,version,at_ms,status,archive)
VALUES ($1,$2,'maintainer',$3,'',(SELECT coalesce(max(version),0) FROM rule_revisions),$4,'pending',$5)
ON CONFLICT(operator_name,request_id) DO NOTHING RETURNING operator_name,request_id)
INSERT INTO operator_requests(operator_name,request_id,fingerprint)
SELECT operator_name,request_id,$6 FROM claimed`, op.Operator, op.RequestID, op.Action, op.At, name, fp[:])
	if err == nil && tag.RowsAffected() != 1 {
		return rejection("ID_CONFLICT")
	}
	return err
}

// FinishArchive cannot change the actor, the original restore source or an
// already recorded outcome. A retry of the exact same result is harmless.
func (s *Store) FinishArchive(ctx context.Context, op OperatorChange, archive, destination string, success bool, at int64) error {
	source := ""
	if op.Action == "restore" {
		source = archive
	}
	if err := archiveIntent(op, source); err != nil {
		return err
	}
	if at <= 0 || (archive != "" && !archiveName.MatchString(archive)) ||
		(destination != "" && (op.Action != "restore" || !restoreName.MatchString(destination))) {
		return rejection("INVALID_REQUEST")
	}
	status := "failure"
	if success {
		status = "success"
	}
	tag, err := s.pool.Exec(ctx, `UPDATE operator_audit SET
status=$5,archive=$6,destination=$7,finished_at=CASE WHEN status='pending' THEN greatest(at_ms,$8) ELSE finished_at END
WHERE operator_name=$1 AND request_id=$2 AND action=$3 AND at_ms=$4 AND role_name='maintainer'
AND (action='backup' OR archive=$6)
AND (status='pending' OR (finished_at>0 AND status=$5 AND archive=$6 AND destination=$7))`,
		op.Operator, op.RequestID, op.Action, op.At, status, archive, destination, at)
	if err == nil && tag.RowsAffected() != 1 {
		return rejection("ID_CONFLICT")
	}
	return err
}
