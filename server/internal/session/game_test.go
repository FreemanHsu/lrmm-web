package session

import (
	"reflect"
	"testing"
	"time"

	"lrmm/internal/store"
)

func TestGameOwnershipAndLostReply(t *testing.T) {
	ctx, db := t.Context(), database(t)
	s := New(db, world, time.Now, time.Minute)
	defer s.Close()
	a, _, _ := activePlayer(t, s, db)
	b, _, _ := activePlayer(t, s, db)
	play := func(token string, req Request) Result { return s.Action(ctx, token, "/api/game", req) }
	version := int64(0)
	r := Request{Epoch: 1, EntryGeneration: 1, Version: 4, AssetVersion: &version, RequestID: nonce(), Action: "grant", Target: "gold"}
	results := make(chan Result, 2)
	for range 2 {
		go func() { results <- play(a, r) }()
	}
	first, repeat := <-results, <-results
	check(t, first, 200, "")
	check(t, repeat, 200, "")
	if first.Replayed() == repeat.Replayed() {
		t.Fatal("grant applied twice")
	}
	check(t, s.Operation(ctx, b, r.RequestID), 404, "NOT_FOUND")
	check(t, s.Operation(ctx, a, r.RequestID), 200, "")
	altered := r
	altered.Action = "auto"
	check(t, play(a, altered), 409, "ID_CONFLICT")
	r.RequestID = nonce()
	check(t, play(a, r), 409, "STALE_ASSETS")
	version = 1
	check(t, play(a, r), 409, "ALREADY_CLAIMED")
	r.Action, r.Target = "attack", s.leases[b].actor.ID
	check(t, play(a, r), 409, "INVALID_TARGET")
	r.Action, r.Target, r.Amount = "stat", "str", 1
	check(t, play(a, r), 409, "NO_POINTS")
	l := s.leases[a]
	got, err := db.Assets(ctx, l.actor.ID)
	if err != nil || !reflect.DeepEqual(got, l.assets) || l.actor.Gold != "1000" || s.leases[b].actor.Gold != "0" {
		t.Fatal("grant persistence or isolation", err, got, l.assets)
	}
}

func TestPickupEligibilityAndCapacity(t *testing.T) {
	s := New(nil, world, time.Now, time.Minute)
	defer s.Close()
	c := store.Character{Map: "057", Cell: [2]int{91, 110}, ID: "1"}
	d := store.Drop{Kind: 357, ID: "a", Owner: "1", Cell: c.Cell, Map: c.Map, Qty: 2, Protected: 15000, Expires: 120000}
	ch := store.Change{Hero: c}
	expect := func(auto bool, code string) {
		t.Helper()
		s.drops[d.ID] = d
		prior := copyAssets(ch.Assets)
		if got := s.pickup(&ch, d.ID, auto); got != code {
			t.Fatalf("got %s want %s", got, code)
		}
		if code != "" && (!reflect.DeepEqual(prior.Bag, ch.Assets.Bag) || ch.Pickup != "") {
			t.Fatal("partial pickup")
		}
	}
	d.Owner = "2"
	expect(false, "PROTECTED")
	ch.Now = d.Protected
	expect(true, "PROTECTED")
	d.Owner = "1"
	d.Cell = [2]int{97, 110}
	expect(false, "TOO_FAR")
	d.Cell = c.Cell
	ch.Now = d.Expires
	expect(false, "DROP_GONE")
	ch.Now = 0
	addItem(&ch.Assets, 357, 998)
	addItem(&ch.Assets, 5917, 79)
	expect(false, "FULL")
	ch.Assets.Bag = ch.Assets.Bag[:79]
	expect(true, "")
	if ch.Assets.Bag[0].Qty != 999 || ch.Assets.Bag[79].Qty != 1 || ch.Pickup != d.ID {
		t.Fatal("stack overflow")
	}
}
