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
		r := Request{Action: action, Target: target, Other: other, Version: 4, EntryGeneration: 1, Epoch: 1, AssetVersion: &v, RequestID: nonce()}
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
