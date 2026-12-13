package session

import (
	"testing"
	"time"

	"lrmm/internal/pets"
	"lrmm/internal/store"
)

func TestPartyDeadlineRaceAndStaleMenus(t *testing.T) {
	ctx, db := t.Context(), database(t)
	now := time.Now()
	s := New(db, world, func() time.Time { return now }, time.Hour)
	defer s.Close()
	a, _, stopA := activePlayer(t, s, db)
	b, _, _ := activePlayer(t, s, db)
	c, _, _ := activePlayer(t, s, db)
	page := func(tok string) socialPage {
		t.Helper()
		res := s.Action(ctx, tok, "/api/social/view", Request{Epoch: 1, EntryGeneration: 1})
		check(t, res, 200, "")
		return res.Body.(socialPage)
	}
	send := func(tok string, r Request) Result { return s.Action(ctx, tok, "/api/party", r) }
	command := func(tok, action, target string) Request {
		v := page(tok).Party
		return Request{Action: action, Key: v.ID, PartyVersion: v.Version, Target: target, RequestID: nonce(), Epoch: 1, EntryGeneration: 1}
	}
	check(t, send(a, command(a, "create", "")), 200, "")
	for _, tok := range []string{b, c} {
		r := command(a, "invite", "")
		r.TargetName = page(tok).Self
		check(t, send(a, r), 200, "")
		reply := command(tok, "accept", "")
		reply.Key = page(tok).Party.Incoming[0].ID
		check(t, send(tok, reply), 200, "")
	}
	old := command(a, "transfer", page(b).Party.Self)
	stopA()
	if m := page(b).Party.Members[0]; m.Online || m.Map != "" || m.Until != now.Add(120*time.Second).UnixMilli() {
		t.Fatal(m)
	}
	now = now.Add(120 * time.Second)
	subscribe(t, s, a)
	if page(a).Team || page(b).Party.Leader != page(b).Party.Self {
		t.Fatal("expired seat or leader")
	}
	check(t, send(a, old), 409, "PARTY_STALE")
	target := page(c).Party.Self
	results := make(chan Result, 2)
	remove, transfer := command(b, "remove", target), command(b, "transfer", target)
	go func() { results <- send(b, remove) }()
	go func() { results <- send(b, transfer) }()
	x, y := <-results, <-results
	if x.Status != 200 {
		x, y = y, x
	}
	check(t, x, 200, "")
	check(t, y, 409, "PARTY_STALE")
}

func TestEffectiveCombatProjectionAndPool(t *testing.T) {
	base := store.Pet{ID: "high", Place: "team", Level: 115, XP: 1033, HP: 734, MP: 248, MaxHP: 734, MaxMP: 248}
	l := lease{actor: store.Character{Level: 20}, assets: store.Assets{Pets: []store.Pet{base}}}
	if p := l.crew()[0]; p.Level != 22 || p.HP != 176 || p.MP != 62 {
		t.Fatal(p)
	}
	l.actor.Level = 21
	if p := l.crew()[0]; p.Level != 23 || p.HP != 182 || l.assets.Pets[0] != base {
		t.Fatal("stored pet changed")
	}
	low := base
	low.ID, low.Slot = "low", 1
	l.assets.Pets = append(l.assets.Pets, low)
	award := store.Settlement{HeroXP: 100, PetCursor: 1}
	divideXP(&l.assets, "", &award)
	if award.HeroXP != 75 || l.assets.Pets[0].XP != 1045 || l.assets.Pets[1].XP != 1046 {
		t.Fatal("split")
	}
	award = store.Settlement{HeroXP: 100}
	divideXP(&l.assets, "low", &award)
	if award.HeroXP != 75 || l.assets.Pets[0].XP != 1045 || l.assets.Pets[1].XP != 1071 {
		t.Fatal("solo")
	}
	if pets.Effective(l.assets.Pets[0], 1).Level != 3 {
		t.Fatal("transfer cap")
	}
}
