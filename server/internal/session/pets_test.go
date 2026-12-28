package session

import (
	"reflect"
	"testing"
	"time"

	"lrmm/internal/pets"
	"lrmm/internal/store"
	"lrmm/internal/tuning"
)

func TestPetReviveAfterPriceChange(t *testing.T) {
	l := contactFixture(t)
	l.actor.Gold, l.actor.Level = "1000", 1
	l.assets.BoundGold = 1000
	if !pets.PickupCore(&l.assets, 2) {
		t.Fatal("missing core")
	}
	n := openService(t, l, "pet", "pet")
	r := Request{Action: "pet_revive", Target: l.assets.Pets[0].ID, ContactRevision: n.Revision}
	price := func() int {
		return pets.View(l.service.atlas, l.actor, l.assets)["revive_cost"].(int)
	}
	if price() != 30 {
		t.Fatal("unexpected default price")
	}
	before := tuning.Current()
	after := before
	after.ReviveGP = 55
	if err := tuning.Apply(after); err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() {
		if err := tuning.Apply(before); err != nil {
			t.Fatal(err)
		}
	})
	if price() != 55 {
		t.Fatal("price change not projected")
	}
	ch := l.change(l.service.now().UnixMilli(), r.Action)
	original := l.change(ch.Now, r.Action)
	for _, posted := range []string{"", "30", "055", "56"} {
		r.Price = posted
		if code := l.checkService(r); code != "" {
			t.Fatal(code)
		}
		if code := l.petCommand(&ch, r); code != "PRICE_CHANGED" || !reflect.DeepEqual(ch, original) {
			t.Fatal("stale price accepted or assets changed", r.Price, code)
		}
	}
	r.Price = "55"
	if code := l.petCommand(&ch, r); code != "" || ch.Hero.Gold != "945" || ch.Assets.BoundGold != 945 ||
		!ch.Assets.Pets[0].Bound || ch.Assets.Pets[0].HP == 0 || ch.Op.Result != "复活"+pets.Name(2)+"，-55 GP" {
		t.Fatal("revival must settle and report the same price", code, ch.Op.Result)
	}
}

func TestControlledMixAndPity(t *testing.T) {
	ctx, db := t.Context(), database(t)
	s := New(db, world, time.Now, time.Hour)
	defer s.Close()
	token, _, _ := activePlayer(t, s, db)
	l := s.leases[token]
	var revision int64
	req := func(action, target string) Request {
		v := l.assets.Version
		r := Request{Epoch: 1, Version: 4, EntryGeneration: 1, AssetVersion: &v, RequestID: nonce(), Action: action, Target: target}
		if action == "pet_mix" || action == "pet_revive" {
			r.ContactRevision = revision
		}
		return r
	}
	play := func(r Request) Result { return s.Action(ctx, token, "/api/game", r) }
	check(t, play(req("grant", "gold")), 200, "")
	check(t, play(req("pet_grant", "2")), 200, "")
	check(t, play(req("pet_grant", "85")), 409, "ALREADY_CLAIMED")
	// Isolated store fixture, never used by the browser or a running service.
	fixture := l.change(s.now().UnixMilli(), "controlled_core")
	fixture.Op.RequestID, fixture.Op.Digest = nonce(), digest("/api/game", req("controlled", "85"))
	if !pets.PickupCore(&fixture.Assets, 85) {
		t.Fatal("core fixture")
	}
	miss := func(n int) int { return n - 1 }
	for range 14 {
		if pets.Roll(&fixture.Assets, 2, miss) {
			t.Fatal("early pity")
		}
	}
	if err := s.commit([]store.Change{fixture}); err != nil {
		t.Fatal(err)
	}
	l.acceptGame(fixture)
	saved, err := db.Assets(ctx, l.actor.ID)
	if err != nil || saved.Pity[2] != 14 || !pets.Roll(&saved, 2, miss) || len(saved.Pity) != 0 {
		t.Fatal("pity after reload", err)
	}
	x, y := l.assets.Pets[0].ID, l.assets.Pets[1].ID
	attempt := func() Request {
		r := req("pet_mix", x)
		r.Other = y
		r.Confirm = true
		r.Price = "100"
		r.Amount = 4000
		return r
	}
	check(t, play(attempt()), 409, "NPC_REQUIRED")
	revision = chooseService(t, s, token, "pet", "pet")
	check(t, play(attempt()), 409, "PET_DEAD")
	if l.actor.Gold != "1000" {
		t.Fatal("charged for rejection")
	}
	for _, price := range []string{"", "29"} {
		stale := req("pet_revive", y)
		stale.Price = price
		check(t, play(stale), 409, "PRICE_CHANGED")
		if l.actor.Gold != "1000" || l.assets.Version != saved.Version || !l.assets.Pets[1].Petrified || l.assets.Pets[1] != saved.Pets[1] {
			t.Fatal("stale revival changed assets")
		}
	}
	revive := req("pet_revive", y)
	revive.Price = "30"
	check(t, play(revive), 200, "")
	revision = chooseService(t, s, token, "pet", "pet")
	if !play(revive).Replayed() || l.actor.Gold != "970" || l.assets.Version != saved.Version+1 {
		t.Fatal("revival receipt lost or charged twice after reopening")
	}
	changed := revive
	changed.Price = "31"
	check(t, play(changed), 409, "ID_CONFLICT")
	original := copyAssets(l.assets)
	s.roll = func(int) int { t.Fatal("stale preview drew a result"); return 0 }
	for _, q := range []struct {
		price  string
		chance int
	}{{"", 0}, {"101", 80}, {"100", 79}} {
		stale := attempt()
		stale.Price, stale.Amount = q.price, q.chance
		check(t, play(stale), 409, "STALE_QUOTE")
		if l.actor.Gold != "970" || !reflect.DeepEqual(l.assets, original) {
			t.Fatal("stale preview charged or changed assets")
		}
	}
	s.roll = miss
	failed := attempt()
	check(t, play(failed), 200, "")
	if !reflect.DeepEqual(l.assets.Pets, original.Pets) || l.assets.MixSkill != 0 || l.actor.Gold != "870" {
		t.Fatal("failure changed materials")
	}
	s.roll = func(n int) int { return 0 }
	if !play(failed).Replayed() || l.actor.Gold != "870" {
		t.Fatal("redrawn on retry")
	}
	check(t, play(attempt()), 409, "STALE_QUOTE")
	if !reflect.DeepEqual(l.assets.MixXP, map[int]int{1: 1}) {
		t.Fatal("retry changed experience")
	}
	success := attempt()
	success.Amount = 4200
	success.Price = "25"
	check(t, play(success), 200, "")
	s.roll = func(n int) int { t.Fatal("randomness on recovery"); return 0 }
	check(t, s.Operation(ctx, token, success.RequestID), 200, "")
	if !play(success).Replayed() {
		t.Fatal("not recovered")
	}
	result, err := db.Assets(ctx, l.actor.ID)
	if err != nil || !reflect.DeepEqual(result, l.assets) || len(result.Pets) != 1 || l.actor.Gold != "845" || result.MixSkill != 1 || !reflect.DeepEqual(result.MixXP, map[int]int{1: 3}) {
		t.Fatal("wrong assets", err, result)
	}
	p := result.Pets[0]
	if p.Kind != 53 || p.ID == x || p.ID == y || p.Bonus != 1 || p.HP != p.MaxHP || p.MP != p.MaxMP {
		t.Fatal("product", p)
	}
	check(t, play(req("pet_hp", x)), 409, "INVALID_TARGET")
}
