package session

import (
	"encoding/json"
	"lrmm/internal/store"
	"testing"
	"time"
)

func activePlayer(t *testing.T, s *Service, db *store.Store) (string, Request, func()) {
	t.Helper()
	return activeAccount(t, s, user(t, db))
}

func activeAccount(t *testing.T, s *Service, account Request) (string, Request, func()) {
	t.Helper()
	ctx := t.Context()
	tok, res := s.Login(ctx, account)
	slot := 0
	r := Request{Epoch: snapshot(t, res).Epoch, Version: 1, SelectionID: 1, RequestID: "create", Slot: &slot, Template: "0", Name: nonce()}
	check(t, s.Action(ctx, tok, create, r), 201, "")
	r.Version, r.SelectionID, r.RequestID = 2, 2, "select"
	r.CharacterID = snapshot(t, s.State(ctx, tok)).Characters[0].ID
	check(t, s.Action(ctx, tok, selectPath, r), 202, "")
	_, stop := subscribe(t, s, tok)
	return tok, Request{Epoch: r.Epoch, Version: 4, EntryGeneration: 1, InputSeq: 1, Action: "navigate", Destination: "023"}, stop
}

func TestWorldVisibilityCheckpointAndDisconnect(t *testing.T) {
	ctx := t.Context()
	db := database(t)
	now := time.Unix(1000, 0)
	s := New(db, world, func() time.Time { return now }, time.Minute)
	defer s.Close()
	a, r, drop := activePlayer(t, s, db)
	b, _, _ := activePlayer(t, s, db)
	tick := func(n int) {
		for range n {
			now = now.Add(time.Second / 20)
			s.step()
		}
	}
	state := func(tok string) Snapshot { return snapshot(t, s.State(ctx, tok)) }
	tick(1)
	peer := state(b).World["entities"].(map[string]publicActor)
	if len(peer) != 1 {
		t.Fatal("missing peer")
	}
	raw, _ := json.Marshal(peer)
	var fields map[string]map[string]any
	json.Unmarshal(raw, &fields)
	for _, v := range fields {
		for _, k := range []string{"gold", "experience", "target", "slot", "stats", "receipts"} {
			if _, ok := v[k]; ok {
				t.Fatalf("private %s", k)
			}
		}
	}
	move := func(r Request) Result { return s.Action(ctx, a, "/api/move", r) }
	check(t, move(r), 200, "")
	check(t, move(r), 409, "STALE_INPUT")
	tick(10)
	drop()
	now = now.Add(disconnectGrace)
	tick(1)
	stopped := state(a)
	if stopped.World["motion"].(map[string]any)["moving"] != false || len(stopped.World["entities"].(map[string]publicActor)) != 0 || len(state(b).World["entities"].(map[string]publicActor)) != 0 {
		t.Fatal("ghost after disconnect")
	}
	c := stopped.World["player"].(store.Character)
	list, err := db.List(ctx, s.leases[a].account)
	if err != nil || len(list) != 1 || list[0] != c || c.PositionRevision != 4 {
		t.Fatal("position not saved", err, list, c)
	}
	r.InputSeq++
	check(t, move(r), 409, "INVALID_PHASE")
	stream, _ := subscribe(t, s, a)
	check(t, move(r), 200, "")
	// No simulated time passes while waiting for real database I/O.
	for range 225 {
		tick(1)
		if s.leases[a].pending != nil {
			state(a)
		}
		for len(stream) > 0 {
			<-stream
		}
		if s.leases[a].state.EntryGeneration > 1 {
			break
		}
	}
	st := state(a)
	if st.EntryGeneration != 2 || st.World["map"] != "003" || len(st.Receipts) != 2 {
		t.Fatal("entry or movement write")
	}
	check(t, move(r), 409, "STALE_ENTRY")
	list, err = db.List(ctx, s.leases[a].account)
	if err != nil || list[0].Map != "003" || list[0].EntryLayer != 103 {
		t.Fatal("gate not durable")
	}
}
