package session

import (
	"reflect"
	"testing"
	"time"

	"lrmm/internal/pets"
	"lrmm/internal/store"
)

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
	if !pets.Pickup(&fixture.Assets, 85) {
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
		r.Amount = 80
		return r
	}
	check(t, play(attempt()), 409, "NPC_REQUIRED")
	revision = chooseService(t, s, token, "pet", "pet")
	check(t, play(attempt()), 409, "PET_DEAD")
	if l.actor.Gold != "1000" {
		t.Fatal("charged for rejection")
	}
	check(t, play(req("pet_revive", y)), 200, "")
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
	success := attempt()
	check(t, play(success), 200, "")
	s.roll = func(n int) int { t.Fatal("randomness on recovery"); return 0 }
	check(t, s.Operation(ctx, token, success.RequestID), 200, "")
	if !play(success).Replayed() {
		t.Fatal("not recovered")
	}
	result, err := db.Assets(ctx, l.actor.ID)
	if err != nil || !reflect.DeepEqual(result, l.assets) || len(result.Pets) != 1 || l.actor.Gold != "770" || result.MixSkill != 1 {
		t.Fatal("wrong assets", err, result)
	}
	p := result.Pets[0]
	if p.Kind != 53 || p.ID == x || p.ID == y || p.Bonus != 1 || p.HP != p.MaxHP || p.MP != p.MaxMP {
		t.Fatal("product", p)
	}
	check(t, play(req("pet_hp", x)), 409, "INVALID_TARGET")
}
