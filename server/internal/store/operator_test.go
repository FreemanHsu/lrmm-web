package store

import (
	"context"
	"encoding/json"
	"strings"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"golang.org/x/crypto/bcrypt"
)

func opsCommand(action string) OperatorChange {
	return OperatorChange{Operator: "tester", Role: "maintainer", RequestID: unique(), Action: action, At: now.UnixMilli()}
}

func TestOperatorValidation(t *testing.T) {
	for _, action := range []string{"create", "disable", "enable", "announce", "publish", "rollback", "backup", "restore", "unknown"} {
		op := opsCommand(action)
		op.Role = "viewer"
		wantCode(t, op.validate(), "OPERATOR_DENIED")
		op.Role = "operator"
		if action == "publish" || action == "rollback" || action == "backup" || action == "restore" || action == "unknown" {
			wantCode(t, op.validate(), "OPERATOR_DENIED")
		}
	}
	op := opsCommand("publish")
	for _, bad := range []string{"", "null", "[1]", "{", "xxx", "1"} {
		op.Data = json.RawMessage(bad)
		wantCode(t, op.validate(), "INVALID_REQUEST")
	}
	op = opsCommand("restore")
	op.Text = "unexpected text"
	wantCode(t, op.validate(), "INVALID_REQUEST")
	op.Text = "failure"
	check(t, op.validate())
	op = opsCommand("create")
	op.Account = "abc"
	op.PasswordHash = []byte("not-a-hash")
	wantCode(t, op.validate(), "INVALID_REQUEST")
	hash, err := bcrypt.GenerateFromPassword([]byte(unique()), bcrypt.MinCost)
	check(t, err)
	op.PasswordHash = hash
	check(t, op.validate())
	first := op.fingerprint()
	op.PasswordHash, err = bcrypt.GenerateFromPassword([]byte(unique()), bcrypt.MinCost)
	check(t, err)
	op.At++
	if first != op.fingerprint() {
		t.Fatal("password or timestamp in request key")
	}
	op.Account = "ab"
	wantCode(t, op.validate(), "INVALID_REQUEST")
}

func operatorTestStore(t *testing.T) *Store {
	t.Helper()
	ctx := t.Context()
	cfg := testPool(t).Config()
	name := "operator_" + unique() + unique()
	cfg.ConnConfig.RuntimeParams = map[string]string{"search_path": name}
	pool, err := pgxpool.NewWithConfig(ctx, cfg)
	check(t, err)
	t.Cleanup(pool.Close)
	schema := pgx.Identifier{name}.Sanitize()
	_, err = pool.Exec(ctx, "CREATE SCHEMA "+schema)
	check(t, err)
	t.Cleanup(func() {
		ctx, cancel := context.WithTimeout(context.Background(), 15*time.Second)
		defer cancel()
		_, err := pool.Exec(ctx, "DROP SCHEMA "+schema+" CASCADE")
		check(t, err)
	})
	check(t, Migrate(ctx, pool))
	return New(pool)
}

func TestOperatorRules(t *testing.T) {
	s := operatorTestStore(t)
	ctx := t.Context()
	r, err := s.Rules(ctx)
	check(t, err)
	if r.Version != 0 || r.Data != nil {
		t.Fatal("unexpected default revision")
	}
	op := opsCommand("publish")
	op.Data = json.RawMessage(`{"level": 1}`)
	concurrent(t, "", func(int) error { _, err := s.Operate(ctx, op); return err })
	first, err := s.Rules(ctx)
	check(t, err)
	if first.Version != 1 || string(first.Data) != string(op.Data) || len(first.Digest) != 64 || first.Author != op.Operator {
		t.Fatal(first)
	}
	concurrent(t, "STALE_RULES", func(i int) error {
		p := opsCommand("publish")
		p.Data = json.RawMessage([]string{`{"level":2}`, `{"level":3}`}[i])
		p.Version = 1
		_, err := s.Operate(ctx, p)
		return err
	})
	back := opsCommand("rollback")
	back.Version = 2
	back.Data = json.RawMessage(`{"level": 99}`)
	_, err = s.Operate(ctx, back)
	wantCode(t, err, "RULE_NOT_FOUND")
	back.Data = first.Data
	v, err := s.Operate(ctx, back)
	check(t, err)
	if v != 3 {
		t.Fatal(v)
	}
	v, err = s.Operate(ctx, op)
	check(t, err)
	if v != 1 {
		t.Fatal("receipt returned wrong version")
	}
	op.Data = json.RawMessage(`{"level": 4}`)
	_, err = s.Operate(ctx, op)
	wantCode(t, err, "ID_CONFLICT")
	for _, action := range []string{"backup", "restore"} {
		p := opsCommand(action)
		p.Text = "success"
		if action == "restore" {
			p.Text = "failure"
		}
		_, err = s.Operate(ctx, p)
		check(t, err)
	}
	snap, err := s.OperatorRead(ctx, "")
	check(t, err)
	if len(snap.Audit) != 5 || snap.Audit[0].Status != "failure" || snap.Audit[1].Status != "success" || len(snap.Rules) != 3 || snap.Rules[0].Digest != first.Digest || snap.Rules[1].Version != 2 || snap.Rules[2].Version != 1 {
		t.Fatal("rule or audit history lost")
	}
}

func TestOperatorLease(t *testing.T) {
	s := operatorTestStore(t)
	ctx := t.Context()
	op := opsCommand("create")
	op.Role = "operator"
	op.Account = "acct_" + unique()
	hash, err := bcrypt.GenerateFromPassword([]byte(unique()), bcrypt.MinCost)
	check(t, err)
	op.PasswordHash = hash
	concurrent(t, "", func(int) error { _, err := s.Operate(ctx, op); return err })
	op.RequestID = unique()
	_, err = s.Operate(ctx, op)
	wantCode(t, err, "ACCOUNT_EXISTS")
	epoch, err := s.Acquire(ctx, op.Account, now, now.Add(time.Minute))
	check(t, err)
	disable := opsCommand("disable")
	disable.Account = op.Account
	disable.Role = "operator"
	_, err = s.Operate(ctx, disable)
	check(t, err)
	_, err = s.Password(ctx, op.Account)
	wantCode(t, err, "AUTH_FAILED")
	if _, err = s.Acquire(ctx, op.Account, now, now.Add(time.Minute)); err == nil {
		t.Fatal("disabled account acquired lease")
	}
	wantCode(t, s.Renew(ctx, op.Account, epoch, now, now.Add(time.Hour)), "SESSION_EXPIRED")
	snap, err := s.OperatorRead(ctx, "")
	check(t, err)
	if snap.Stats.Disabled != 1 || snap.Stats.Accounts != 1 || !snap.Accounts[0].Disabled || len(snap.Audit) != 2 {
		t.Fatal("missing disable audit")
	}
	enable := opsCommand("enable")
	enable.Account = op.Account
	_, err = s.Operate(ctx, enable)
	check(t, err)
	_, err = s.Operate(ctx, disable)
	check(t, err) // replay must not disable again
	wantCode(t, s.Renew(ctx, op.Account, epoch, now, now.Add(time.Hour)), "SESSION_EXPIRED")
	newEpoch, err := s.Acquire(ctx, op.Account, now, now.Add(time.Minute))
	check(t, err)
	if newEpoch <= epoch {
		t.Fatal("revoked lease restored")
	}
	b, err := s.Password(ctx, op.Account)
	check(t, err)
	if string(b) != string(hash) {
		t.Fatal("account credential changed")
	}
}

func TestOperatorSnapshot(t *testing.T) {
	s := operatorTestStore(t)
	ctx := t.Context()
	a, b := newChange(t, s), newChange(t, s)
	a.Assets.Bag = []Item{{ID: unique(), Kind: 1330, Qty: 1, Slot: 0, Bound: true}}
	a.Assets.Pets = []Pet{samplePet(2, "team", 0)}
	a.Assets.BoundGold = 30
	a.Hero.Gold, a.Reason = "1000", "starter"
	check(t, s.CommitGame(ctx, []Change{a}))
	check(t, s.SocialWrite(ctx, a.Hero.ID, SocialCommand{Action: "send", Channel: "private", Target: b.Hero.Name, Text: "secret-chat", RequestID: unique()}, nil, now))
	op := opsCommand("announce")
	op.Role = "operator"
	op.Text = "public-announcement"
	concurrent(t, "", func(int) error { _, err := s.Operate(ctx, op); return err })
	var n int
	check(t, s.pool.QueryRow(ctx, `SELECT count(*) FROM social_messages WHERE channel='announcement'`).Scan(&n))
	if n != 1 {
		t.Fatal("announcement replayed")
	}
	snap, err := s.OperatorRead(ctx, "")
	check(t, err)
	if len(snap.Characters) != 0 || snap.Stats.Characters != 2 || snap.Stats.Gold != 1000 || snap.Stats.BoundGold != 30 || snap.Stats.Items != 1 || snap.Stats.Pets != 1 || len(snap.Audit) != 1 {
		t.Fatal(snap.Stats)
	}
	for _, q := range []string{a.Account, a.Hero.Name, a.Hero.ID} {
		snap, err = s.OperatorRead(ctx, q)
		check(t, err)
		if len(snap.Characters) != 1 {
			t.Fatal("unexpected result count")
		}
		c := snap.Characters[0]
		if c.Account != a.Account || c.Hero.ID != a.Hero.ID || c.Hero.Cell != a.Hero.Cell || !c.Assets.Bag[0].Bound || len(c.GP) != 1 || len(c.Items) != 1 || len(c.Pets) != 1 {
			t.Fatal("incomplete snapshot")
		}
		raw, err := json.Marshal(snap)
		check(t, err)
		for _, forbidden := range []string{"secret-chat", "public-announcement", "password", "fingerprint", "epoch", "expires_at"} {
			if strings.Contains(string(raw), forbidden) {
				t.Fatal("sensitive field in operator projection", forbidden)
			}
		}
	}
}

const operatorArchiveExample = "b-20261214T120000Z-0123456789abcdef"

func TestArchiveValidation(t *testing.T) {
	op := opsCommand("restore")
	for _, role := range []string{"viewer", "operator", "unknown"} {
		op.Role = role
		wantCode(t, archiveIntent(op, operatorArchiveExample), "OPERATOR_DENIED")
	}
	op.Role = "maintainer"
	for _, name := range []string{"", "../bad", "/private/data", operatorArchiveExample + "\n"} {
		wantCode(t, archiveIntent(op, name), "INVALID_REQUEST")
	}
	check(t, archiveIntent(op, operatorArchiveExample))
	op.Action = "backup"
	wantCode(t, archiveIntent(op, operatorArchiveExample), "INVALID_REQUEST")
	check(t, archiveIntent(op, ""))
	op.PasswordHash = []byte("forbidden")
	wantCode(t, archiveIntent(op, ""), "INVALID_REQUEST")
}

func TestArchiveAudit(t *testing.T) {
	s := operatorTestStore(t)
	ctx := t.Context()
	op := opsCommand("restore")
	concurrent(t, "ID_CONFLICT", func(int) error { return s.BeginArchive(ctx, op, operatorArchiveExample) })
	read := func() OperatorAudit {
		snap, err := s.OperatorRead(ctx, "")
		check(t, err)
		if len(snap.Audit) != 1 {
			t.Fatal("expected one archive operation")
		}
		return snap.Audit[0]
	}
	r := read()
	if r.Status != "pending" || r.Archive != operatorArchiveExample || r.Operator != op.Operator || r.FinishedAt != 0 {
		t.Fatal(r)
	}
	forged := op
	forged.Operator = "other"
	wantCode(t, s.FinishArchive(ctx, forged, operatorArchiveExample, "r12345678", true, op.At+1), "ID_CONFLICT")
	wantCode(t, s.FinishArchive(ctx, op, "b-20261214T120000Z-0123456789abcdee", "r12345678", true, op.At+1), "ID_CONFLICT")
	wantCode(t, s.FinishArchive(ctx, op, operatorArchiveExample, "../wrong", true, op.At+1), "INVALID_REQUEST")
	for i := int64(1); i <= 2; i++ {
		check(t, s.FinishArchive(ctx, op, operatorArchiveExample, "r12345678", true, op.At+i))
	}
	wantCode(t, s.FinishArchive(ctx, op, operatorArchiveExample, "", false, op.At+3), "ID_CONFLICT")
	wantCode(t, s.BeginArchive(ctx, op, operatorArchiveExample), "ID_CONFLICT")
	r = read()
	if r.Status != "success" || r.FinishedAt != op.At+1 || r.Destination != "r12345678" || r.Archive != operatorArchiveExample {
		t.Fatal(r)
	}
	backup := opsCommand("backup")
	check(t, s.BeginArchive(ctx, backup, ""))
	check(t, s.FinishArchive(ctx, backup, operatorArchiveExample, "", true, backup.At+5))
	snap, err := s.OperatorRead(ctx, "")
	check(t, err)
	if len(snap.Audit) != 2 || snap.Audit[0].Archive != operatorArchiveExample || snap.Audit[0].Action != "backup" {
		t.Fatal("missing backup output")
	}
}
