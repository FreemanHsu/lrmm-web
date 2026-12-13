package store

import (
	"crypto/rand"
	"encoding/hex"
	"encoding/json"
	"os"
	"strings"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
)

func TestLocalRules(t *testing.T) {
	for _, name := range []string{"", "甲", "甲\n乙", "甲乙\t", "\r甲乙", "甲 乙", "甲-乙", "甲💡", "1234567890123", "甲\u200b乙"} {
		if _, _, err := normalizeName(name); Code(err) != "INVALID_NAME" {
			t.Errorf("accepted %q", name)
		}
	}
	for input, want := range map[string]string{"  XÉ  ": "xé", "Xe\u0301": "xé", "甲９": "甲９", "Straße": "strasse", "123456789012": "123456789012"} {
		_, key, err := normalizeName(input)
		if key != want || err != nil {
			t.Errorf("normalize %q got %q: %v", input, key, err)
		}
	}
	b, err := json.Marshal(Operation{Digest: "private"})
	if err != nil || strings.Contains(string(b), "private") {
		t.Fatal("digest exposed")
	}
	if allowedDB("postgres", "UTF8") || allowedDB("lrmm_s1_test", "SQL_ASCII") || allowedDB("lrmm_s1_prod", "UTF8") {
		t.Fatal("unsafe DB")
	}
}

func check(t *testing.T, err error) {
	t.Helper()
	if err != nil {
		t.Fatal(err)
	}
}
func wantCode(t *testing.T, err error, code string) {
	t.Helper()
	if Code(err) != code {
		t.Fatalf("want %s, got %v", code, err)
	}
}
func unique() string {
	var b [5]byte
	if _, err := rand.Read(b[:]); err != nil {
		panic(err)
	}
	return hex.EncodeToString(b[:])
}

func testPool(t *testing.T) *pgxpool.Pool {
	t.Helper()
	dsn := os.Getenv("S1_TEST_DSN")
	if dsn == "" {
		t.Skip("set S1_TEST_DSN to run PostgreSQL tests")
	}
	cfg, err := pgxpool.ParseConfig(dsn)
	check(t, err)
	if cfg.ConnConfig.Database != "lrmm_s1_test" || len(cfg.ConnConfig.Fallbacks) != 0 || !strings.HasPrefix(cfg.ConnConfig.Host, "/") {
		t.Fatal("expected S1 test DB on local Unix socket")
	}
	pool, err := pgxpool.NewWithConfig(t.Context(), cfg)
	check(t, err)
	t.Cleanup(pool.Close)
	return pool
}

func TestMigration(t *testing.T) {
	ctx := t.Context()
	pool := testPool(t)
	concurrent(t, "", func(i int) error { return Migrate(ctx, pool) })
	tx, err := pool.Begin(ctx)
	check(t, err)
	defer tx.Rollback(ctx)
	// Disposable DDL stays inside a rolled-back transaction. No shared tables
	// are modified by failure injection or schema version tests.
	schema := pgx.Identifier{"test_" + unique()}.Sanitize()
	_, err = tx.Exec(ctx, "CREATE SCHEMA "+schema+"; SET LOCAL search_path TO "+schema)
	check(t, err)
	if err = pgx.BeginFunc(ctx, tx, func(inner pgx.Tx) error { return migrate(ctx, inner, initialSchema+";SELECT 1/0") }); err == nil {
		t.Fatal("faulty migration accepted")
	}
	var empty bool
	check(t, tx.QueryRow(ctx, "SELECT to_regclass('accounts') IS NULL AND to_regclass('s1_schema') IS NULL").Scan(&empty))
	if !empty {
		t.Fatal("migration leaked DDL")
	}
	check(t, migrate(ctx, tx, initialSchema))
	check(t, migrate(ctx, tx, initialSchema))
	if migrate(ctx, tx, initialSchema+" ") == nil {
		t.Fatal("checksum mismatch accepted")
	}
	for _, stmt := range []string{"UPDATE s1_schema SET version=2", "UPDATE s1_schema SET version=1,environment='foreign'"} {
		_, err = tx.Exec(ctx, stmt)
		check(t, err)
		if migrate(ctx, tx, initialSchema) == nil {
			t.Fatal("invalid schema accepted")
		}
	}
}

func concurrent(t *testing.T, loser string, fn func(int) error) {
	t.Helper()
	start := make(chan struct{})
	results := make(chan error, 2)
	for i := range 2 {
		go func() { <-start; results <- fn(i) }()
	}
	close(start)
	a, b := <-results, <-results
	if a != nil {
		a, b = b, a
	}
	check(t, a)
	if loser == "" {
		check(t, b)
	} else {
		wantCode(t, b, loser)
	}
}

var now = time.Unix(1700000000, 0)

func account(t *testing.T, s *Store) string {
	t.Helper()
	id := "store_" + unique()
	check(t, s.AddAccount(t.Context(), id, []byte{1, 2, 3}))
	return id
}
func active(t *testing.T, s *Store) string {
	t.Helper()
	id := account(t, s)
	epoch, err := s.Acquire(t.Context(), id, now, now.Add(time.Minute))
	check(t, err)
	if epoch != 1 {
		t.Fatalf("epoch %d", epoch)
	}
	return id
}

func op(id string) Operation {
	return Operation{RequestID: id, Digest: "d" + id, Kind: "create", Version: 2, SelectionID: 2}
}

func TestLease(t *testing.T) {
	ctx := t.Context()
	s := New(testPool(t))
	check(t, Migrate(ctx, s.pool))
	a := account(t, s)
	wantCode(t, s.AddAccount(ctx, a, []byte{4}), "ACCOUNT_EXISTS")
	hash, err := s.Password(ctx, a)
	check(t, err)
	if string(hash) != "\x01\x02\x03" {
		t.Fatal("account overwritten")
	}
	_, err = s.Password(ctx, "missing_"+unique())
	wantCode(t, err, "AUTH_FAILED")
	_, err = s.Password(ctx, a+"\x00")
	wantCode(t, err, "AUTH_FAILED")
	end := now.Add(time.Minute)
	concurrent(t, "ALREADY_ACTIVE", func(i int) error { _, err := s.Acquire(ctx, a, now, end); return err })
	wantCode(t, s.Renew(ctx, a, 1, end, end.Add(time.Minute)), "SESSION_EXPIRED")
	epoch, err := s.Acquire(ctx, a, end, end.Add(time.Minute))
	check(t, err)
	if epoch != 2 {
		t.Fatal("epoch did not advance")
	}
	wantCode(t, s.Release(ctx, a, 1, Operation{}), "SESSION_EXPIRED")
	_, err = s.Create(ctx, a, 1, op("stale"), 0, unique(), "0")
	wantCode(t, err, "SESSION_EXPIRED")
	check(t, s.Renew(ctx, a, 2, end, end.Add(time.Hour)))
	bad := Operation{Kind: "logout", RequestID: "bad", Version: 3}
	if s.Release(ctx, a, 2, bad) == nil {
		t.Fatal("release committed without a valid receipt")
	}
	check(t, s.Renew(ctx, a, 2, end, end.Add(time.Hour)))
	release := Operation{Kind: "logout", RequestID: "end", Digest: "d", Version: 3}
	check(t, s.Release(ctx, a, 2, release))
	got, err := s.Lookup(ctx, a, "end")
	check(t, err)
	if got == nil || *got != release {
		t.Fatal("missing logout receipt")
	}
	wantCode(t, s.Renew(ctx, a, 2, end, end.Add(time.Hour)), "SESSION_EXPIRED")
	epoch, err = s.Acquire(ctx, a, end, end.Add(time.Minute))
	check(t, err)
	wantCode(t, s.Release(ctx, a, epoch, release), "ID_CONFLICT")
	check(t, s.Renew(ctx, a, epoch, end, end.Add(time.Hour)))
	check(t, s.Release(ctx, a, epoch, Operation{}))
}

func TestProgressBounds(t *testing.T) {
	ctx := t.Context()
	s := New(testPool(t))
	check(t, Migrate(ctx, s.pool))
	a := active(t, s)
	c, err := s.Create(ctx, a, 1, op("bounds"), 0, unique(), "2")
	check(t, err)
	const change = "UPDATE progress SET experience = $1::text::numeric, gold = $2 WHERE character_id::text = $3"
	for _, invalid := range []struct {
		exp  string
		gold int64
	}{{"-1", 0}, {"0", -1}, {"18446744073709551616", 0}, {"0", 4294967296}} {
		if _, err := s.pool.Exec(ctx, change, invalid.exp, invalid.gold, c.ID); err == nil {
			t.Fatal("invalid progress accepted")
		}
	}
	_, err = s.pool.Exec(ctx, change, "18446744073709551615", int64(4294967295), c.ID)
	check(t, err)
	list, err := s.List(ctx, a)
	check(t, err)
	if len(list) != 1 || list[0].Experience != "18446744073709551615" || list[0].Gold != "4294967295" {
		t.Fatal("lossy progress readback")
	}
}

func TestCreateReload(t *testing.T) {
	ctx := t.Context()
	s := New(testPool(t))
	check(t, Migrate(ctx, s.pool))
	accounts := []string{active(t, s), active(t, s)}
	var saved []Character
	for i, preset := range Templates() {
		a := accounts[i/3]
		slot := i % 3
		name := "星" + unique()
		req := op(unique())
		c, err := s.Create(ctx, a, 1, req, slot, " "+name+" ", preset.ID)
		check(t, err)
		want := Character{ID: c.ID, Slot: slot, Name: name, Level: 1, Experience: "0", Gold: "0", Map: "057", Cell: [2]int{91, 110}, Template: preset.ID, Type: i, Head: []int{8569, 10719, 5624, 605}[i], Stats: preset.Stats, EntryLayer: 254, ContentVersion: 2}
		if c != want || c.ID == "" {
			t.Fatalf("bad spawn %+v", c)
		}
		saved = append(saved, c)
		again, err := s.Create(ctx, a, 1, req, slot, " "+name+" ", preset.ID)
		check(t, err)
		if again != c {
			t.Fatal("replay changed character")
		}
		req.Digest = "changed"
		_, err = s.Create(ctx, a, 1, req, slot, name, preset.ID)
		wantCode(t, err, "ID_CONFLICT")
	}
	s.pool.Close()
	s = New(testPool(t))
	check(t, Migrate(ctx, s.pool))
	for i, a := range accounts {
		list, err := s.List(ctx, a)
		check(t, err)
		ops, err := s.Recent(ctx, a)
		check(t, err)
		if len(list) != []int{3, 1}[i] || len(ops) != len(list) {
			t.Fatal("wrong roster or receipt count")
		}
		for j, c := range list {
			receipt := ops[len(list)-1-j]
			if c != saved[i*3+j] || receipt.CharacterID != c.ID || receipt.Slot != j {
				t.Fatal("reload mismatch")
			}
			other, err := s.Lookup(ctx, accounts[1-i], receipt.RequestID)
			check(t, err)
			if other != nil {
				t.Fatal("cross-account receipt")
			}
		}
	}
	selectOp := Operation{Kind: "select", RequestID: "sel", Digest: "d", CharacterID: saved[0].ID, Slot: 0}
	wantCode(t, s.Record(ctx, accounts[1], 1, selectOp), "NOT_OWNED")
	check(t, s.Record(ctx, accounts[0], 1, selectOp))
}

func TestRollbackAndRaces(t *testing.T) {
	ctx := t.Context()
	s := New(testPool(t))
	check(t, Migrate(ctx, s.pool))
	a, b := active(t, s), active(t, s)
	name := "回" + unique()
	// Fail the final INSERT, after the character, progress and position writes.
	bad := op("bad")
	bad.Digest = ""
	_, err := s.Create(ctx, a, 1, bad, 0, name, "0")
	if err == nil || Code(err) != "" {
		t.Fatal("missing receipt constraint failure")
	}
	list, err := s.List(ctx, a)
	check(t, err)
	if len(list) != 0 {
		t.Fatal("partial creation")
	}
	got, err := s.Lookup(ctx, a, "bad")
	check(t, err)
	if got != nil {
		t.Fatal("orphan receipt")
	}
	_, err = s.Create(ctx, a, 1, op("slot"), 3, name, "0")
	wantCode(t, err, "INVALID_SLOT")
	_, err = s.Create(ctx, a, 1, op("template"), 0, name, "00")
	wantCode(t, err, "INVALID_TEMPLATE")
	replay := op("again")
	concurrent(t, "", func(i int) error { _, err := s.Create(ctx, a, 1, replay, 0, name, "0"); return err })
	check(t, s.Release(ctx, a, 1, Operation{}))
	epoch, err := s.Acquire(ctx, a, now, now.Add(time.Minute))
	check(t, err)
	again, err := s.Create(ctx, a, epoch, replay, 0, name, "0")
	check(t, err)
	if again.Name != name {
		t.Fatal("missing replay after new epoch")
	}
	_, err = s.Create(ctx, a, epoch, op("taken"), 0, unique(), "1")
	wantCode(t, err, "SLOT_TAKEN")
	_, err = s.Create(ctx, a, epoch, op("second"), 1, unique(), "1")
	check(t, err)
	concurrent(t, "FULL", func(i int) error { _, err := s.Create(ctx, a, epoch, op(unique()), 2, unique(), "2"); return err })
	c := active(t, s)
	suffix := unique()
	concurrent(t, "NAME_TAKEN", func(i int) error {
		_, err := s.Create(ctx, []string{b, c}[i], 1, op("same"), 0, []string{"É", "e\u0301"}[i]+suffix, "1")
		return err
	})
	for _, id := range []string{a, b, c} {
		list, err := s.List(ctx, id)
		check(t, err)
		ops, err := s.Recent(ctx, id)
		check(t, err)
		if len(list) != len(ops) || id == a && len(list) != 3 {
			t.Fatal("race leaked partial writes")
		}
	}
}

func TestPositionFences(t *testing.T) {
	ctx := t.Context()
	s := New(testPool(t))
	check(t, Migrate(ctx, s.pool))
	a, b := active(t, s), active(t, s)
	c, err := s.Create(ctx, a, 1, op("create"), 0, unique(), "1")
	check(t, err)
	old := c
	c.Cell[0]++
	c.PositionRevision++
	wantCode(t, s.Checkpoint(ctx, b, 1, c), "STALE_POSITION")
	wantCode(t, s.Checkpoint(ctx, a, 2, c), "SESSION_EXPIRED")
	check(t, s.Checkpoint(ctx, a, 1, c))
	check(t, s.Checkpoint(ctx, a, 1, c))
	wantCode(t, s.Checkpoint(ctx, a, 1, old), "STALE_POSITION")
	old.PositionRevision++
	wantCode(t, s.ReleaseAt(ctx, a, 1, Operation{}, &old), "STALE_POSITION")
	check(t, s.Renew(ctx, a, 1, now, now.Add(time.Minute)))
	c.Cell[1]++
	c.PositionRevision++
	check(t, s.ReleaseAt(ctx, a, 1, Operation{}, &c))
	wantCode(t, s.Checkpoint(ctx, a, 1, c), "SESSION_EXPIRED")
	rows, err := s.List(ctx, a)
	check(t, err)
	if len(rows) != 1 || rows[0] != c {
		t.Fatal("lost final position")
	}
}
