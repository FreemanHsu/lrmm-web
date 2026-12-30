package session

import (
	"testing"
	"time"

	"lrmm/internal/economy"
	"lrmm/internal/maps"
)

func TestTownCounterAndBranchIsolation(t *testing.T) {
	l := contactFixture(t)
	l.actor.Cell = maps.Cell{97, 104}
	l.actor.Gold = "100"
	view := func() map[string]any { return l.gameView()["economy"].(map[string]any) }
	m := openService(t, l, "merchant:90", "")
	if view()["counter"] != nil {
		t.Fatal("counter before a choice")
	}
	m = choosePage(t, l, m, "buy")
	q := view()["counter"].(map[string]any)
	r := Request{Action: "buy", NPC: m.Target, Quote: q["quote"].(string), Price: "35", ContactRevision: m.Revision, Lines: []economy.Line{{Slot: 5, Kind: 4368, Price: "35", Qty: 1}}}
	apply := func(r Request, want string) {
		t.Helper()
		if code := l.checkService(r); code != "" {
			t.Fatal("expected a valid contact", code)
		}
		ch := l.change(l.service.now().UnixMilli(), r.Action)
		if code := l.economy(&ch, r); code != want {
			t.Fatal(code, want)
		}
		if want == "" && (ch.Hero.Gold != "65" || len(ch.Assets.Bag) != 1 || ch.Assets.Bag[0].Kind != 4368) {
			t.Fatal("wrong shelf")
		}
	}
	apply(r, "")
	for _, target := range []string{"shop", "merchant:57", "merchant:80", "merchant:90"} {
		next := openService(t, l, target, "buy")
		if got := l.checkService(r); got != "STALE_NPC" {
			t.Fatal(target, got)
		}
		r.ContactRevision = next.Revision
		if target != "merchant:90" {
			if got := l.checkService(r); got != "NPC_REQUIRED" {
				t.Fatal("mixed contacts", target, got)
			}
		} else {
			apply(r, "STALE_QUOTE")
		}
	}
	r.Quote = view()["counter"].(map[string]any)["quote"].(string)
	apply(r, "")
	r.ContactRevision = choosePage(t, l, *l.contact, "sell").Revision
	if got := l.checkService(r); got != "NPC_REQUIRED" {
		t.Fatal("wrong branch", got)
	}
	placeAtTownNPC(t, l, "maker:48")
	n := openService(t, l, "maker:48", "workshop")
	r = Request{Action: "enhance", NPC: n.Target, ContactRevision: n.Revision}
	if got := l.checkService(r); got != "NPC_REQUIRED" {
		t.Fatal("enhance at maker", got)
	}
	r.Action = "craft"
	if got := l.checkService(r); got != "" {
		t.Fatal("no craft", got)
	}
}

func TestTownMerchantReceiptAndReopen(t *testing.T) {
	ctx, db := t.Context(), database(t)
	s := New(db, world, time.Now, time.Hour)
	defer s.Close()
	account := user(t, db)
	token, _, drop := activeAccount(t, s, account)
	l := s.leases[token]
	play := func(r Request) Result { return s.Action(ctx, token, "/api/game", r) }
	request := func(action, target string) Request {
		v := l.assets.Version
		return Request{Epoch: l.state.Epoch, EntryGeneration: l.state.EntryGeneration, AssetVersion: &v, Version: l.state.Version, RequestID: nonce(), Action: action, Target: target}
	}
	check(t, play(request("grant", "gold")), 200, "")
	walkToService(t, s, token, maps.Cell{100, 105})
	buy := request("buy", "")
	buy.ContactRevision = chooseService(t, s, token, "merchant:90", "buy")
	counter := func() map[string]any { return l.gameView()["economy"].(map[string]any)["counter"].(map[string]any) }
	buy.Quote, buy.NPC, buy.Price = counter()["quote"].(string), "merchant:90", "35"
	buy.Lines = []economy.Line{{Slot: 5, Kind: 4368, Qty: 1, Price: "35"}}
	check(t, s.Workshop(ctx, token), 409, "NPC_REQUIRED")
	drop()
	subscribe(t, s, token)
	check(t, play(buy), 409, "STALE_NPC")
	buy.ContactRevision = chooseService(t, s, token, "merchant:90", "buy")
	check(t, play(buy), 409, "STALE_QUOTE")
	buy.Quote = counter()["quote"].(string)
	results := make(chan Result, 2)
	for range 2 {
		go func() { results <- play(buy) }()
	}
	one, two := <-results, <-results
	check(t, one, 200, "")
	check(t, two, 200, "")
	if one.Replayed() == two.Replayed() || l.actor.Gold != "965" || l.assets.BoundGold != 965 || len(l.assets.Bag) != 1 || !l.assets.Bag[0].Bound || l.assets.Bag[0].Kind != 4368 {
		t.Fatal("missing or duplicated purchase")
	}
	changed := buy
	changed.Lines = []economy.Line{{Slot: 5, Kind: 4376, Qty: 1, Price: "35"}}
	check(t, play(changed), 409, "ID_CONFLICT")
	item := l.assets.Bag[0]
	check(t, s.Action(ctx, token, logout, Request{RequestID: nonce(), Epoch: l.state.Epoch, Version: l.state.Version, EntryGeneration: l.state.EntryGeneration}), 200, "")
	s.Close()
	next := New(db, world, time.Now, time.Hour)
	defer next.Close()
	account.RequestID = nonce()
	newToken, response := next.Login(ctx, account)
	login := snapshot(t, response)
	slot := 0
	selection := Request{RequestID: nonce(), Epoch: login.Epoch, Version: login.Version, SelectionID: login.SelectionID, CharacterID: l.actor.ID, Slot: &slot}
	check(t, next.Action(ctx, newToken, selectPath, selection), 202, "")
	subscribe(t, next, newToken)
	got := next.leases[newToken]
	if got.contact != nil || got.actor.Gold != "965" || got.assets.BoundGold != 965 || len(got.assets.Bag) != 1 || got.assets.Bag[0] != item {
		t.Fatal("reopen changed goods or restored the cart")
	}
	if !next.Action(ctx, newToken, "/api/game", buy).Replayed() {
		t.Fatal("old receipt not recovered")
	}
}
