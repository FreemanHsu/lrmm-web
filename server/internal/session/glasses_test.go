package session

import (
	"testing"
	"time"

	"lrmm/internal/combat"
	"lrmm/internal/store"
)

func glassesPet() store.Pet {
	return store.Pet{ID: nonce(), Kind: 53, Origin: "合成", Focus: "敏", Sex: "雌", Place: "pocket", Level: 5, HP: 9, MaxHP: 50, MP: 5, MaxMP: 12, MixCount: 1}
}

func TestGlassesTicks(t *testing.T) {
	l := contactFixture(t)
	p := glassesPet()
	p.Gear = store.Item{Kind: store.Glasses, ID: nonce(), Qty: 1, Slot: -1, WornMS: store.GlassesLifeMS - 100}
	l.assets.Pets = []store.Pet{p}
	checkIdle := func() {
		t.Helper()
		if l.tickGlasses(1) || len(l.wear) != 0 {
			t.Fatal("idle clock advanced", l.wear)
		}
	}
	checkIdle()
	l.assets.Pets[0].Place = "vault"
	checkIdle()
	l.assets.Pets[0].Place = "team"
	l.assets.Pets[0].HP = 0
	checkIdle()
	l.assets.Pets[0].HP = 1
	l.streams = nil
	checkIdle()
	l.streams = map[chan Event]struct{}{make(chan Event): {}, make(chan Event): {}}
	l.pending = &checkpoint{}
	checkIdle()
	l.pending = nil
	if l.tickGlasses(1) || l.wear[p.Gear.ID] != 50 {
		t.Fatal("double subscriber charge")
	}
	if l.visibleGear(l.assets).Pets[0].Gear.WornMS != store.GlassesLifeMS-50 || l.assets.Pets[0].Gear != p.Gear {
		t.Fatal("projection mutated assets")
	}
	if !l.tickGlasses(51) || !l.tickGlasses(101) || l.wear[p.Gear.ID] != 100 {
		t.Fatal("missed expiry or overcharged on retry")
	}
	ch := l.change(101, "pet_wear")
	l.stageWear(&ch)
	if ch.Assets.Pets[0].Gear != (store.Item{}) || ch.PetWear[p.Gear.ID] != 100 || l.assets.Pets[0].Gear != p.Gear || ch.Op.Result == "" {
		t.Fatal("expiry staging")
	}
	l.acceptGame(ch)
	if len(l.wear) != 0 || l.assets.Pets[0].Gear != (store.Item{}) {
		t.Fatal("expired item still attached")
	}
}

func TestGlassesPeriodicSaveDuringTrade(t *testing.T) {
	l := contactFixture(t)
	p := glassesPet()
	p.Place = "team"
	p.Gear = store.Item{Kind: store.Glasses, ID: nonce(), Qty: 1, Slot: -1}
	l.assets.Pets = []store.Pet{p}
	l.trade = &bargain{terms: trading{Expires: 60000}}
	for i := range 650 {
		if l.tickGlasses(int64(i) * 50) {
			t.Fatal("unrelated periodic checkpoint closed trade", i)
		}
	}
	if !l.tickGlasses(60000) || l.wear[p.Gear.ID] != 32550 {
		t.Fatal("missing delayed save")
	}
}

func TestGlassesProjectionCrossesSecond(t *testing.T) {
	l := contactFixture(t)
	p := glassesPet()
	p.Place = "team"
	p.Gear = store.Item{Kind: store.Glasses, ID: nonce(), Qty: 1, Slot: -1, WornMS: 1234}
	l.assets.Pets = []store.Pet{p}
	for range 15 {
		l.tickGlasses(1)
	}
	if l.dirty {
		t.Fatal("early display tick")
	}
	l.tickGlasses(1)
	if !l.dirty || l.visibleGear(l.assets).Pets[0].Gear.WornMS != 2034 {
		t.Fatal("missed non-aligned second")
	}
}

// This is a database fixture, distinct from the natural Chrome hunt.
// The synthesized pet is supplied, the item uses ordinary loot, pickup,
// instance selection, the normal game endpoint and the actual ledger.
func TestGlassesPostgres(t *testing.T) {
	ctx, db := t.Context(), database(t)
	s := New(db, world, time.Now, time.Hour)
	defer s.Close()
	token, _, dropStream := activePlayer(t, s, db)
	l := s.leases[token]
	commit := func(ch store.Change) {
		t.Helper()
		sealTick(&ch)
		if err := s.commit([]store.Change{ch}); err != nil {
			t.Fatal(ch.Reason, err)
		}
		l.acceptGame(ch)
	}
	p := glassesPet()
	seed := l.change(s.now().UnixMilli(), "fixture")
	seed.Assets.Pets = []store.Pet{p}
	commit(seed)
	s.roll = func(n int) int { return n - 1 }
	ch := l.change(s.now().UnixMilli(), "combat")
	o := combat.Outcome{ID: l.actor.ID, Kill: nonce(), Kind: 231, Cell: l.actor.Cell, Eligible: []string{l.actor.ID}, Items: []int{store.Glasses}}
	shares, _ := s.payouts(nil, []combat.Outcome{o})
	s.applyShare(&ch, "", shares[l.actor.ID][0])
	commit(ch)
	id := ch.Settlements[0].Drops[0].ID
	call := func(action, target, other string) Request {
		t.Helper()
		v := l.assets.Version
		r := Request{Action: action, Target: target, Other: other, Version: l.state.Version, EntryGeneration: l.state.EntryGeneration, Epoch: l.state.Epoch, AssetVersion: &v, RequestID: nonce()}
		if action == "pet_team" || action == "pet_pocket" {
			slot := 0
			r.Slot = &slot
		}
		check(t, s.Action(ctx, token, "/api/game", r), 200, "")
		return r
	}
	call("pickup", id, "")
	x := l.assets.Bag[0]
	wear := call("pet_glasses", p.ID, x.ID)
	if !s.Action(ctx, token, "/api/game", wear).Replayed() || len(l.assets.Bag) != 0 {
		t.Fatal("duplicate wear")
	}
	call("pet_team", p.ID, "")
	for range 31 {
		l.tickGlasses(1)
	}
	bad := l.change(s.now().UnixMilli(), "pet_wear")
	l.stageWear(&bad)
	bad.Pickup = nonce()
	sealTick(&bad)
	if code := store.Code(s.commit([]store.Change{bad})); code != "DROP_UNAVAILABLE" {
		t.Fatal("late failure", code)
	}
	read := func() store.Assets {
		t.Helper()
		a, err := db.Assets(ctx, l.actor.ID)
		if err != nil || a.Version != l.assets.Version {
			t.Fatal("version mismatch", err)
		}
		return a
	}
	if read().Pets[0].Gear.WornMS != 0 || l.wear[x.ID] != 1550 {
		t.Fatal("rolled back wear lost or persisted")
	}
	call("pet_pocket", p.ID, "")
	if used := read().Pets[0].Gear.WornMS; used != 1550 {
		t.Fatal(used)
	}
	call("pet_unequip", p.ID, "")
	x.WornMS = 1550
	if read().Bag[0] != x {
		t.Fatal("item changed on return")
	}
	vaultTradeLens(t, s, token, x)
	call("pet_glasses", p.ID, x.ID)
	call("pet_team", p.ID, "")
	for range 7 {
		l.tickGlasses(1)
	}
	dropStream()
	l.detachedAt = s.now().Add(-disconnectGrace - time.Second)
	s.step()
	if used := read().Pets[0].Gear.WornMS; used != 1900 || len(l.wear) != 0 {
		t.Fatal("detach", used)
	}
	// Fast-forward this controlled fixture to one tick before expiry.
	l.wear = map[string]int{x.ID: store.GlassesLifeMS - 1950}
	if err := l.saveWear(); err != nil {
		t.Fatal(err)
	}
	_, closeStream, err := s.Subscribe(ctx, token)
	if err != nil {
		t.Fatal(err)
	}
	defer closeStream()
	s.step()
	after := read()
	if after.Pets[0].Gear != (store.Item{}) || len(after.Bag) != 0 || after.Pets[0].HP != p.HP || after.Pets[0].MP != p.MP {
		t.Fatal("expiry", after.Pets)
	}
}

// Send the same partially used item through storage and two real trades
// before re-equipping it. A fresh replacement with a matching kind fails.
func vaultTradeLens(t *testing.T, s *Service, token string, item store.Item) {
	t.Helper()
	ctx := t.Context()
	l := s.leases[token]
	walkToService(t, s, token, [2]int{73, 84})
	rev := chooseService(t, s, token, "storage", "storage")
	in := func(owner *lease) store.Assets {
		t.Helper()
		a, err := s.db.Assets(ctx, owner.actor.ID)
		if err != nil || a.Version != owner.assets.Version {
			t.Fatal("durable version", err)
		}
		return a
	}
	for _, action := range []string{"deposit", "withdraw"} {
		v := l.assets.Version
		counter := l.gameView()["economy"].(map[string]any)["storage"].(map[string]any)
		r := Request{Epoch: l.state.Epoch, EntryGeneration: l.state.EntryGeneration, Version: l.state.Version,
			RequestID: nonce(), AssetVersion: &v, Action: action, Target: item.ID, Amount: 1,
			NPC: "84", Quote: counter["quote"].(string), ContactRevision: rev}
		check(t, s.Action(ctx, token, "/api/game", r), 200, "")
		if !s.Action(ctx, token, "/api/game", r).Replayed() {
			t.Fatal("lost storage receipt", action)
		}
		assets := in(l)
		before, after := assets.Bag, assets.Vault
		if action == "withdraw" {
			before, after = after, before
		}
		if len(before) != 0 || len(after) != 1 || after[0] != item {
			t.Fatal("storage changed timed item", action, before, after)
		}
	}
	peer, _, closePeer := activePlayer(t, s, s.db)
	defer closePeer()
	walkToService(t, s, peer, [2]int{72, 85})
	for _, pair := range [][2]string{{token, peer}, {peer, token}} {
		sender, receiver := s.leases[pair[0]], s.leases[pair[1]]
		for _, step := range []struct {
			side   int
			action string
		}{{0, "invite"}, {1, "accept"}, {0, "offer"}, {0, "lock"}, {1, "lock"}, {0, "confirm"}, {1, "confirm"}} {
			tok := pair[step.side]
			owner := s.leases[tok]
			r := Request{Epoch: owner.state.Epoch, EntryGeneration: owner.state.EntryGeneration, Action: step.action, RequestID: nonce()}
			if r.Action == "invite" {
				r.Target = receiver.actor.ID
			} else {
				r.Key, r.TradeVersion = owner.trade.terms.ID, owner.trade.terms.Revision
			}
			if r.Action == "offer" {
				r.Offer = &store.TradeOffer{Items: []store.TradeLine{{ID: item.ID, Qty: 1}}}
			}
			check(t, s.Action(ctx, tok, "/api/trade", r), 200, "")
			if r.Action == "confirm" && step.side == 1 {
				if !s.Action(ctx, tok, "/api/trade", r).Replayed() {
					t.Fatal("lost confirmation receipt")
				}
				for _, participant := range []*lease{sender, receiver} {
					history, err := s.db.TradeHistory(ctx, participant.actor.ID, r.Key)
					if err != nil || len(history) != 1 || len(history[0].Sides[0].Items) != 1 || history[0].Sides[0].Items[0] != item {
						t.Fatal("incorrect trade history", err, history)
					}
				}
			}
		}
		dst := in(receiver)
		if len(in(sender).Bag) != 0 || len(dst.Bag) != 1 || dst.Bag[0] != item {
			t.Fatal("ownership or lifetime changed on trade", dst.Bag)
		}
	}
}
