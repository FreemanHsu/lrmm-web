package session

import (
	"reflect"
	"testing"
	"time"

	"lrmm/internal/economy"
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
	// Both roles start at the same service with the same epoch and entry.
	firstChoice := chooseService(t, s, a, "pet", "pet")
	secondChoice := chooseService(t, s, b, "pet", "pet")
	foreign := r
	foreign.Action, foreign.Target, foreign.ContactRevision = "pet_read", "0", firstChoice
	check(t, play(b, foreign), 409, "STALE_NPC")
	if l := s.leases[b]; l.contact.Revision != secondChoice || l.assets.Version != 0 {
		t.Fatal("another role affected the selected branch or assets")
	}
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
	economy.Add(&ch.Assets, 357, 998)
	economy.Add(&ch.Assets, 5917, 79)
	expect(false, "FULL")
	ch.Assets.Bag = ch.Assets.Bag[:79]
	expect(true, "")
	if ch.Assets.Bag[0].Qty != 999 || ch.Assets.Bag[79].Qty != 1 || ch.Pickup != d.ID {
		t.Fatal("stack overflow")
	}
}

func TestTradeRecoveryAndConcurrentSort(t *testing.T) {
	ctx, db := t.Context(), database(t)
	now := time.Now()
	s := New(db, world, func() time.Time { return now }, time.Hour)
	defer s.Close()
	tok, _, _ := activePlayer(t, s, db)
	l := s.leases[tok]
	play := func(r Request) Result { return s.Action(ctx, tok, "/api/game", r) }
	req := func(action string) Request {
		v := l.assets.Version
		return Request{Epoch: 1, EntryGeneration: 1, Version: 4, RequestID: nonce(), Action: action, AssetVersion: &v}
	}
	grant := req("grant")
	grant.Target = "gold"
	check(t, play(grant), 200, "")
	walkToService(t, s, tok, [2]int{100, 105})
	purchase := req("buy")
	purchase.NPC = "57"
	purchase.Price = "40"
	purchase.Quote = economy.View(s.atlas, l.actor, l.assets, now.UnixMilli())["shop"].(map[string]any)["quote"].(string)
	purchase.Lines = []economy.Line{{Slot: 0, Qty: 2, Price: "20"}}
	check(t, play(purchase), 409, "NPC_REQUIRED")
	purchase.ContactRevision = chooseService(t, s, tok, "shop", "sell")
	check(t, play(purchase), 409, "NPC_REQUIRED")
	check(t, s.Operation(ctx, tok, purchase.RequestID), 404, "NOT_FOUND")
	purchase.ContactRevision = chooseService(t, s, tok, "shop", "buy")
	check(t, play(purchase), 200, "")
	close := Request{Epoch: 1, EntryGeneration: 1, Target: "shop", Action: "close", ContactRevision: purchase.ContactRevision}
	check(t, s.Action(ctx, tok, "/api/npc", close), 200, "")
	if !play(purchase).Replayed() {
		t.Fatal("lost receipt after cancellation")
	}
	now = now.Add(3 * time.Minute)
	l.observe(now.UnixMilli())
	if !l.dirty {
		t.Fatal("idle quote not refreshed")
	}
	check(t, s.Operation(ctx, tok, purchase.RequestID), 200, "")
	if !play(purchase).Replayed() {
		t.Fatal("purchase not recovered")
	}
	purchase.Lines[0].Qty++
	check(t, play(purchase), 409, "ID_CONFLICT")
	if l.actor.Gold != "960" || len(l.assets.Bag) != 1 || l.assets.Bag[0].Qty != 2 {
		t.Fatal("purchase applied twice")
	}
	type result struct {
		r   Request
		res Result
	}
	done := make(chan result, 2)
	sorts := []Request{req("sort"), req("sort")}
	for _, r := range sorts {
		go func() { done <- result{r, play(r)} }()
	}
	a, b := <-done, <-done
	if b.res.Status == 200 {
		a, b = b, a
	}
	check(t, a.res, 200, "")
	check(t, b.res, 409, "STALE_ASSETS")
	if !play(a.r).Replayed() || l.assets.Version != 3 {
		t.Fatal("duplicate sort")
	}
}
