package session

import (
	"encoding/json"
	"testing"
	"time"

	"lrmm/internal/combat"
	"lrmm/internal/maps"
	"lrmm/internal/pets"
	"lrmm/internal/store"
)

func TestHabitatOwnerCommands(t *testing.T) {
	l := contactFixture(t)
	s := l.service
	l.actor.Level = 1
	l.expires = s.now().Add(time.Hour)
	l.timer = time.NewTimer(time.Hour)
	defer l.timer.Stop()
	l.state.Version = 1
	s.leases = map[string]*lease{"owner": l}
	s.arena = combat.New(s.atlas)
	for i, id := range []string{"p0", "p1", "p2"} {
		l.assets.Pets = append(l.assets.Pets, store.Pet{ID: id, Kind: 2, Level: 1, Place: "team", Slot: i, HP: 50, MaxHP: 50, MP: 20, MaxMP: 20})
	}
	l.resetTeam()
	if err := l.directPets([]string{"p1"}, maps.Cell{90, 109}); err != nil {
		t.Fatal(err)
	}
	x, y := 92, 110
	r := Request{Epoch: l.state.Epoch, EntryGeneration: l.state.EntryGeneration, Version: 1, InputSeq: 1, Action: "hero_move", X: &x, Y: &y}
	send := func() Result { return s.Action(t.Context(), "owner", "/api/move", r) }
	check(t, send(), 200, "")
	check(t, send(), 409, "STALE_INPUT")
	for l.motion.Moving {
		l.motion.Step(s.atlas)
		l.actor.Cell = l.motion.Pos.Cell
		l.follow()
	}
	for _, m := range l.trails {
		if !m.alone || m.Moving || m.Pos.Cell != (maps.Cell{91, 110}) {
			t.Fatal("pet followed owner-only walk", m)
		}
	}
	l.solo, l.target = combat.HeroOnly, "wild"
	l.resetTeam()
	r.Action = "move"
	r.InputSeq++
	check(t, send(), 200, "")
	v := l.public()
	if l.solo != combat.HeroOnly || v.TargetID != "wild" || len(v.Pets) != 3 {
		t.Fatal("no-op walk changed active scope", v)
	}
	for _, p := range v.Pets {
		if p.Target != "" {
			t.Fatal("spectator sees an unselected attacker", p)
		}
	}
	if code := l.checkPetAuto(Request{Mode: "auto", Other: "p1", Target: "wild", Key: "pet_flame"}); code != "INVALID_STATE" {
		t.Fatal("automatic pet joined hero", code)
	}
	for _, tc := range []struct {
		solo        string
		count, hero int
	}{{combat.HeroOnly, 0, 120}, {"p1", 1, 90}, {"", 3, 90}} {
		row := store.Settlement{HeroXP: 120}
		a := copyAssets(l.assets)
		divideXP(&a, tc.solo, &row)
		if len(row.PetXP) != tc.count || row.HeroXP != tc.hero || tc.solo == "p1" && row.PetXP[tc.solo] != 30 {
			t.Fatal(tc, row)
		}
	}
	x = 91
	r.InputSeq++
	check(t, send(), 200, "")
	if l.solo != "" || l.target != "" || !l.motion.Moving {
		t.Fatal("ordinary walk did not end the prior attack")
	}
	for _, m := range l.trails {
		if m.alone {
			t.Fatal("ordinary walk did not restore follow")
		}
	}
}

func TestHabitatDropRaceAndRecovery(t *testing.T) {
	l := contactFixture(t)
	s := l.service
	s.drops = map[string]store.Drop{}
	s.roll = func(n int) int { return n - 1 }
	l.actor.Map, l.actor.Cell, l.actor.EntryLayer = "003", maps.Cell{24, 182}, 103
	l.actor.Level, l.actor.Experience, l.actor.Gold = 1, "0", "90"
	l.motion.Pos = position(l.actor)
	_, pity := pets.CoreOdds(1)
	l.assets.Pity = map[int]int{1: pity - 1}
	ch := l.change(5000, "combat")
	tile := maps.Cell{27, 182}
	award := payout{cell: tile, row: store.Settlement{Kind: 1, Drops: []store.Drop{{Kind: 8344, Cell: tile}}}}
	s.applyShare(&ch, combat.HeroOnly, award)
	drops := ch.Settlements[0].Drops
	if len(drops) != 2 || drops[0].Protected != 35000 || drops[1].Kind != 100001 || drops[1].Protected != 125000 || drops[1].Expires != 125000 || drops[1].ID == drops[0].ID || l.assets.Pity[1] != pity-1 {
		t.Fatal("owner protection or candidate alias", drops)
	}
	l.acceptGame(ch)
	ordinary, core := drops[0], drops[1]
	attempt := func(who string, at maps.Cell, now int64, d store.Drop, auto bool, expected string) store.Change {
		t.Helper()
		copy := l.change(now, "pickup")
		copy.Hero.ID, copy.Hero.Cell = who, at
		if code := s.pickup(&copy, d.ID, auto); code != expected || (copy.Pickup != "") != (expected == "") {
			t.Fatal(who, at, now, d.Kind, auto, code, expected)
		}
		return copy
	}
	attempt("visitor", tile, 34999, ordinary, false, "PROTECTED")
	attempt("visitor", tile, 35000, ordinary, true, "PROTECTED")
	attempt("visitor", tile, 35000, ordinary, false, "")
	attempt("visitor", tile, 124999, core, false, "PROTECTED")
	attempt(l.actor.ID, tile, 125000, core, false, "DROP_GONE")
	attempt(l.actor.ID, l.actor.Cell, 6000, core, false, "TOO_FAR")
	attempt(l.actor.ID, maps.Cell{26, 182}, 6000, core, false, "")
	picked := attempt(l.actor.ID, l.actor.Cell, 6000, core, true, "")
	if len(l.assets.Pets) != 0 || len(picked.Assets.Pets) != 1 || picked.Assets.Pets[0].Kind != 1 || !picked.Assets.Pets[0].Petrified || picked.Assets.Pets[0].Alive() {
		t.Fatal("core ownership", picked.Assets.Pets)
	}
	l.acceptGame(picked)
	attempt(l.actor.ID, tile, 6100, core, false, "DROP_GONE")

	l.target, l.solo = "old-instance", combat.HeroOnly
	prior := l.state.EntryGeneration
	revival := l.change(6200, "combat")
	revival.Hero.Stats.HP = 0
	recoverHero(&revival)
	l.acceptGame(revival)
	if l.target != "" || l.solo != "" || l.state.EntryGeneration != prior+1 || l.actor.Map != "057" || l.actor.Gold != "60" || l.actor.Stats.HP != 100 {
		t.Fatal("stale attack after revival", l.actor)
	}
	attempt(l.actor.ID, tile, 6300, ordinary, false, "DROP_GONE")
	raw, err := json.Marshal(l.assets)
	if err != nil {
		t.Fatal(err)
	}
	var restored store.Assets
	if err = json.Unmarshal(raw, &restored); err != nil || !store.CompatibleInventory(restored) || !restored.PetDex[1] || len(restored.Pets) != 1 || restored.Pets[0] != picked.Assets.Pets[0] {
		t.Fatal("lost core on save round-trip", err, restored.Pets)
	}
}

func TestGroupOrderByInstance(t *testing.T) {
	l := contactFixture(t)
	l.actor.Level = 1
	for i, id := range []string{"a", "b", "c"} {
		l.assets.Pets = append(l.assets.Pets, store.Pet{ID: id, Kind: 2, Level: 1, HP: 50, MaxHP: 50, MP: 20, MaxMP: 20, Place: "team", Slot: i})
	}
	l.resetTeam()
	l.target, l.solo, l.members = "monster", "a", []string{"a", "c"}
	if _, ok := l.groupOrigin(l.members); !ok {
		t.Fatal("live group rejected")
	}
	for _, ids := range [][]string{{"a", "b", "b"}, {"hero", "x"}, {"a", "hero"}, {"a"}} {
		if _, ok := l.groupOrigin(ids); ok {
			t.Fatal("accepted", ids)
		}
	}
	public := l.public()
	if public.TargetID != "" || public.Pets[1].Target != "" || public.Pets[0].Target != "monster" || public.Pets[2].Target != "monster" {
		t.Fatal(public)
	}
	row := store.Settlement{HeroXP: 120}
	divideXP(&l.assets, l.solo, &row, l.members...)
	if row.HeroXP != 90 || len(row.PetXP) != 2 || row.PetXP["a"] != 15 || row.PetXP["c"] != 15 {
		t.Fatal(row)
	}
	l.assets.Pets[2].ID = "replacement"
	l.resetTeam()
	if l.target != "" || l.solo != "" || len(l.members) != 0 {
		t.Fatal("replacement inherited attack")
	}
}
