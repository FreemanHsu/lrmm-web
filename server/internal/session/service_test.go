package session

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"encoding/json"
	"os"
	"path/filepath"
	"strings"
	"sync/atomic"
	"testing"
	"time"

	"github.com/jackc/pgx/v5/pgxpool"
	"golang.org/x/crypto/bcrypt"
	"lrmm/internal/store"
)

const (
	world      = "../../world/057.json"
	create     = "/api/characters/create"
	selectPath = "/api/characters/select"
	logout     = "/api/logout"
	cancelPath = "/api/characters/cancel"
)

func nonce() string {
	var b [6]byte
	rand.Read(b[:])
	return hex.EncodeToString(b[:])
}

func database(t *testing.T) *store.Store {
	t.Helper()
	dsn := os.Getenv("S1_TEST_DSN")
	if dsn == "" {
		t.Skip("set S1_TEST_DSN to run PostgreSQL session tests")
	}
	cfg, err := pgxpool.ParseConfig(dsn)
	if err != nil || cfg.ConnConfig.Database != "lrmm_s1_test" || !filepath.IsAbs(cfg.ConnConfig.Host) || len(cfg.ConnConfig.Fallbacks) != 0 {
		t.Fatal("requires lrmm_s1_test on a single local Unix socket")
	}
	pool, err := pgxpool.NewWithConfig(t.Context(), cfg)
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(pool.Close)
	if err = store.Migrate(t.Context(), pool); err != nil {
		t.Fatal(err)
	}
	return store.New(pool)
}

func user(t *testing.T, db *store.Store) Request {
	r := Request{Account: "session" + nonce(), Password: nonce(), RequestID: "login"}
	hash, err := bcrypt.GenerateFromPassword([]byte(r.Password), bcrypt.MinCost)
	if err != nil {
		t.Fatal(err)
	}
	if err = db.AddAccount(t.Context(), r.Account, hash); err != nil {
		t.Fatal(err)
	}
	return r
}

func check(t *testing.T, r Result, status int, code string) {
	t.Helper()
	if r.Status != status {
		t.Fatalf("status=%d, want %d (%v)", r.Status, status, r.Body)
	}
	if code != "" {
		m := r.Body.(map[string]any)
		if m["code"] != code || m["committed"] != false {
			t.Fatalf("expected rejection %s, got %v", code, m)
		}
	}
}

func snapshot(t *testing.T, r Result) Snapshot {
	t.Helper()
	check(t, r, 200, "")
	return r.Body.(Snapshot)
}

func subscribe(t *testing.T, s *Service, token string) (<-chan Event, func()) {
	stream, cancel, fail := s.Subscribe(t.Context(), token)
	if fail != nil {
		t.Fatal(fail)
	}
	t.Cleanup(cancel)
	return stream, cancel
}

func receive(t *testing.T, stream <-chan Event, id int64, kind string) Event {
	t.Helper()
	select {
	case e, ok := <-stream:
		if (id == 0 && ok) || e.ID != id || e.ID != e.State.LastEventID || e.Version != id || e.Type != kind || e.State.Version != id {
			t.Fatalf("invalid event %v", e)
		}
		return e
	case <-time.After(time.Second):
		t.Fatal("stream timeout")
	}
	return Event{}
}

func TestSessionIsolationReplayAndRecovery(t *testing.T) {
	ctx := t.Context()
	db := database(t)
	a, b := user(t, db), user(t, db)
	s := New(db, world, time.Now, time.Minute)
	defer s.Close()
	bad := a
	bad.Password = b.Password
	_, denied := s.Login(ctx, bad)
	check(t, denied, 401, "AUTH_FAILED")
	bad.Account = nonce()
	_, denied = s.Login(ctx, bad)
	check(t, denied, 401, "AUTH_FAILED")
	type loginResult struct {
		token  string
		result Result
	}
	attempts := make(chan loginResult, 2)
	for range 2 {
		go func() { token, result := s.Login(ctx, a); attempts <- loginResult{token, result} }()
	}
	first, second := <-attempts, <-attempts
	if first.token == "" {
		first, second = second, first
	}
	token := first.token
	st := snapshot(t, first.result)
	check(t, second.result, 409, "ALREADY_ACTIVE")
	other, br := s.Login(ctx, b)
	bst := snapshot(t, br)
	stream, disconnect := subscribe(t, s, token)
	otherStream, _ := subscribe(t, s, other)
	slot := 2
	r := Request{Epoch: st.Epoch, Version: 1, SelectionID: 1, RequestID: "c", Slot: &slot, Template: "3", Name: nonce()}
	check(t, s.Action(ctx, token, "/api/characters/templates", r), 200, "")
	results := make(chan Result, 2)
	for range 2 {
		go func() { results <- s.Action(ctx, token, create, r) }()
	}
	created, repeated := <-results, <-results
	check(t, created, 201, "")
	check(t, repeated, 201, "")
	if created.Replayed() == repeated.Replayed() {
		t.Fatal("expected exactly one receipt replay")
	}
	e := receive(t, stream, 2, "character_selection")
	if len(e.State.Characters) != 1 || len(e.State.Receipts) != 1 || len(st.Characters) != 0 {
		t.Fatal("snapshot not isolated")
	}
	c := e.State.Characters[0]
	if c.Head != 605 || c.Slot != 2 || c.Name != r.Name || c.ID == "" {
		t.Fatal("wrong character")
	}
	if e.State.Receipts[0].CharacterID != c.ID {
		t.Fatal("missing committed ID")
	}
	altered := r
	altered.Name = nonce()
	check(t, s.Action(ctx, token, create, altered), 409, "ID_CONFLICT")
	check(t, s.Action(ctx, token, cancelPath, r), 409, "ID_CONFLICT")
	altered.RequestID = "new"
	check(t, s.Action(ctx, token, create, altered), 409, "STALE_SELECTION")
	altered.Version, altered.SelectionID = 2, 2
	check(t, s.Action(ctx, token, create, altered), 409, "SLOT_TAKEN")
	altered.Slot = nil
	check(t, s.Action(ctx, token, create, altered), 422, "INVALID_SLOT")
	foreign := Request{Epoch: bst.Epoch, SelectionID: 1, Version: 1, RequestID: "pick", Slot: &slot, CharacterID: c.ID}
	check(t, s.Action(ctx, other, selectPath, foreign), 403, "NOT_OWNED")
	check(t, s.Action(ctx, other, create, r), 409, "NAME_TAKEN")
	disconnect()
	receive(t, stream, 0, "")
	stream, _ = subscribe(t, s, token)
	restored := snapshot(t, s.State(ctx, token))
	if restored.Version != 2 || restored.Characters[0] != c {
		t.Fatal("lost commit after reconnect")
	}
	pick := Request{Epoch: st.Epoch, Version: 2, SelectionID: 2, RequestID: "pick", Slot: &slot, CharacterID: c.ID}
	check(t, s.Action(ctx, token, selectPath, pick), 202, "")
	entering := receive(t, stream, 3, "phase")
	if entering.Phase != "entering" || entering.State.World != nil || entering.Ready {
		t.Fatal("premature ready")
	}
	online := receive(t, stream, 4, "snapshot")
	if !online.Ready || online.EntryGeneration != 1 || online.State.World["player"] != c {
		t.Fatal("invalid online state")
	}
	data, err := json.Marshal(online)
	if err != nil || strings.Contains(string(data), a.Password) || strings.Contains(string(data), token) || strings.Contains(string(data), online.State.Receipts[0].Digest) {
		t.Fatal("private metadata leaked")
	}
	check(t, s.Action(ctx, token, selectPath, pick), 202, "")
	check(t, s.Action(ctx, token, "/api/attack", pick), 501, "UNAVAILABLE")
	out := Request{RequestID: "out", Epoch: st.Epoch, Version: 4}
	check(t, s.Action(ctx, token, logout, out), 409, "STALE_ENTRY")
	out.EntryGeneration = 1
	check(t, s.Action(ctx, token, logout, out), 200, "")
	receive(t, stream, 0, "")
	check(t, s.Action(ctx, token, create, r), 401, "SESSION_EXPIRED")
	check(t, s.State(ctx, token), 401, "SESSION_EXPIRED")
	next, nr := s.Login(ctx, a)
	n := snapshot(t, nr)
	if n.Epoch <= st.Epoch || n.Characters[0] != c || len(n.Receipts) != 3 {
		t.Fatal("incomplete relogin")
	}
	for _, p := range []struct {
		path string
		req  Request
	}{{create, r}, {selectPath, pick}, {logout, out}} {
		if !s.Action(ctx, next, p.path, p.req).Replayed() {
			t.Fatal("previous epoch receipt not replayed")
		}
	}
	check(t, s.Action(ctx, next, cancelPath, Request{RequestID: "stale", Epoch: st.Epoch, Version: 1, SelectionID: 1}), 409, "STALE_SESSION")
	if snapshot(t, s.State(ctx, next)).Phase != "selecting" {
		t.Fatal("replay changed lease")
	}
	if len(snapshot(t, s.State(ctx, other)).Characters) != 0 || len(otherStream) != 0 {
		t.Fatal("cross-account projection")
	}
	check(t, s.Action(ctx, other, cancelPath, Request{RequestID: "cancel", Epoch: bst.Epoch, Version: 1, SelectionID: 1}), 200, "")
	receive(t, otherStream, 0, "")
	_, newLogin := s.Login(ctx, b)
	check(t, newLogin, 200, "")
}

func TestMapValidation(t *testing.T) {
	c := store.Character{Map: "057", Cell: [2]int{91, 110}, ContentVersion: 1, EntryLayer: 254}
	if !validSpawn(world, c) {
		t.Fatal("expected 057")
	}
	data, err := os.ReadFile(world)
	if err != nil {
		t.Fatal(err)
	}
	path := filepath.Join(t.TempDir(), "057.json")
	for before, after := range map[string]string{
		`"zone":57`: `"zone":130`, `"layer":254`: `"layer":255`, `"height":256`: `"height":257`, `"width":256`: `"width":257`,
		`[88,94,107,113]`: `[88,95,107,113]`, `[91,110]`: `[91,111]`, `[88,108],`: "", `[94,113]`: `[94,112]`, `8d964d7e`: `9d964d7e`,
	} {
		bad := strings.Replace(string(data), before, after, 1)
		if !json.Valid([]byte(bad)) || bad == string(data) {
			t.Fatalf("invalid test fixture for %s", before)
		}
		if err = os.WriteFile(path, []byte(bad), 0600); err != nil {
			t.Fatal(err)
		}
		if validSpawn(path, c) {
			t.Fatalf("accepted corrupted %s", before)
		}
	}
	c.EntryLayer++
	if validSpawn(world, c) {
		t.Fatal("accepted wrong entry layer")
	}
	c.EntryLayer = 254
	c.ContentVersion++
	if validSpawn(world, c) {
		t.Fatal("accepted unknown revision")
	}
	c.ContentVersion = 1
	c.Cell[0]++
	if validSpawn(world, c) {
		t.Fatal("accepted uncommitted spawn")
	}
}

func TestBadMapSlowReaderAndLeaseExpiry(t *testing.T) {
	ctx := t.Context()
	db := database(t)
	a := user(t, db)
	var seconds atomic.Int64
	now := func() time.Time { return time.Unix(seconds.Load(), 0) }
	s := New(db, filepath.Join(t.TempDir(), "057.json"), now, time.Minute)
	defer s.Close()
	token, r := s.Login(ctx, a)
	st := snapshot(t, r)
	slot := 0
	op := Request{Epoch: st.Epoch, Version: 1, SelectionID: 1, Slot: &slot, Name: nonce(), Template: "1", RequestID: "new"}
	check(t, s.Action(ctx, token, create, op), 201, "")
	slow, _ := subscribe(t, s, token)
	fast, _ := subscribe(t, s, token)
	st = snapshot(t, s.State(ctx, token))
	for range cap(slow)/2 + 1 {
		pick := Request{Epoch: st.Epoch, Version: st.Version, SelectionID: st.SelectionID, RequestID: nonce(), Slot: &slot, CharacterID: st.Characters[0].ID}
		check(t, s.Action(ctx, token, selectPath, pick), 202, "")
		receive(t, fast, st.Version+1, "phase")
		failed := receive(t, fast, st.Version+2, "phase")
		if failed.Phase != "selecting" || failed.Code != "SPAWN_UNAVAILABLE" || failed.State.World != nil || failed.SelectionID != st.SelectionID+1 || failed.EntryGeneration != 0 {
			t.Fatal("invalid fallback")
		}
		st = failed.State
	}
	receive(t, slow, 0, "")
	seconds.Store(60)
	check(t, s.State(ctx, token), 401, "SESSION_EXPIRED")
	receive(t, fast, 0, "")
	_, _, fail := s.Subscribe(ctx, token)
	if fail == nil || fail.Status != 401 {
		t.Fatal("expired stream")
	}
	_, r = s.Login(ctx, a)
	if snapshot(t, r).Epoch <= st.Epoch {
		t.Fatal("lease did not expire")
	}
}

func TestUncertainCommit(t *testing.T) {
	db := database(t)
	a := user(t, db)
	s := New(db, world, time.Now, time.Minute)
	defer s.Close()
	ctx := context.Background()
	token, result := s.Login(ctx, a)
	st := snapshot(t, result)
	// Simulate a lost COMMIT response between durable insert and publication.
	l, fail := s.lock(ctx, token)
	if l == nil {
		t.Fatal(fail)
	}
	op := store.Operation{RequestID: "test", Digest: nonce(), Kind: "create", Version: 2, SelectionID: 2}
	c, err := db.Create(ctx, a.Account, st.Epoch, op, 0, nonce(), "1")
	l.uncertain = op.RequestID
	l.mu.Unlock()
	if err != nil {
		t.Fatal(err)
	}
	for range 2 {
		got := snapshot(t, s.State(ctx, token))
		if got.Version != 2 || len(got.Characters) != 1 || got.Characters[0] != c || len(got.Receipts) != 1 {
			t.Fatal("uncertain create was not reconciled exactly once")
		}
	}
}

func TestHeartbeatAndDisconnect(t *testing.T) {
	db := database(t)
	a := user(t, db)
	var millis atomic.Int64
	s := New(db, world, func() time.Time { return time.UnixMilli(millis.Load()) }, 900*time.Millisecond)
	defer s.Close()
	token, r := s.Login(t.Context(), a)
	check(t, r, 200, "")
	_, disconnect := subscribe(t, s, token)
	millis.Store(600)
	// Wait for the real timer without renewing via an API read.
	s.mu.Lock()
	l := s.leases[token]
	s.mu.Unlock()
	deadline := time.Now().Add(3 * time.Second)
	for {
		l.mu.Lock()
		until := l.expires.UnixMilli()
		l.mu.Unlock()
		if until == 1500 {
			break
		}
		if time.Now().After(deadline) {
			t.Fatal("SSE timer did not extend lease")
		}
		time.Sleep(10 * time.Millisecond)
	}
	millis.Store(950)
	_, duplicate := s.Login(t.Context(), a)
	check(t, duplicate, 409, "ALREADY_ACTIVE")
	disconnect()
	// A disconnected stream must not keep the account alive.
	millis.Store(2000)
	_, again := s.Login(t.Context(), a)
	check(t, again, 200, "")
	check(t, s.State(t.Context(), token), 401, "SESSION_EXPIRED")
}
