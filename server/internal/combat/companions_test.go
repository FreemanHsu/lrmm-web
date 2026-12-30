package combat

import (
	"lrmm/internal/maps"
	"lrmm/internal/store"
	"testing"
)

func TestSoloAndTeam(t *testing.T) {
	a, p := fixture(t)
	p.Target = a.mobs[0].ID
	for i, id := range []string{"one", "two", "three"} {
		p.Team = append(p.Team, Companion{Pet: store.Pet{ID: id, Slot: i, Level: 1, Kind: 2, HP: 1}, Cell: maps.Cell{26, 181}})
	}
	p.Solo = "one"
	for i := 0; i < 200; i++ {
		hit := a.Step([]Player{p})
		if len(hit) > 0 && hit[0].PetHP["one"] == 0 && hit[0].Stop {
			if hit[0].HP != p.Hero.Stats.HP || hit[0].Dead || a.ready[p.Hero.ID] != 0 || a.ready["pet:two"] != 0 {
				t.Fatal("wrong solo victim")
			}
			break
		}
		if i == 199 {
			t.Fatal("expected pet to die")
		}
	}
	b, _ := fixture(t)
	p.Solo = ""
	b.Step([]Player{p})
	for _, id := range []string{p.Hero.ID, "pet:one", "pet:two", "pet:three"} {
		if b.ready[id] <= 0 {
			t.Fatal("swing missing", id)
		}
	}
}

func TestAggroStaysWithAttacker(t *testing.T) {
	a, p := fixture(t)
	pet := Companion{Pet: store.Pet{ID: "one", Level: 1, Kind: 2, HP: 99}, Cell: maps.Cell{26, 181}}
	p.Team = []Companion{pet}
	p.Target = a.mobs[0].ID
	a.Step([]Player{p})
	p.Team[0].Cell = a.mobs[1].Cell
	p.Target, p.Solo = a.mobs[1].ID, "one"
	for range 36 {
		a.Step([]Player{p})
	}
	if a.mobs[0].victimPet != "" || a.mobs[1].victimPet != "one" {
		t.Fatal("different targets share victim")
	}
	p.Solo, p.Target = "", ""
	var owner, ally bool
	for range 120 {
		for _, o := range a.Step([]Player{p}) {
			owner = owner || o.HP < p.Hero.Stats.HP
			ally = ally || len(o.PetHP) > 0
		}
	}
	if !owner || !ally {
		t.Fatal("attack redirected after stop", owner, ally)
	}
	p.Team = nil
	a.Step([]Player{p})
	if a.mobs[1].victim != "" {
		t.Fatal("recalled attacker still targeted")
	}
}

func TestSpeciesReachCadenceAndSpecialty(t *testing.T) {
	for _, tc := range []struct{ kind, reach, ms int }{{213, 2, 1700}, {208, 2, 1200}, {257, 8, 1700}} {
		a, p := fixture(t)
		m := &a.mobs[0]
		p.Solo, p.Target = "one", m.ID
		v := Companion{Pet: store.Pet{ID: "one", Level: 1, Kind: tc.kind, HP: 50}, Cell: p.Hero.Cell}
		p.Team = []Companion{v}
		if v.Attributes().Reach != tc.reach || v.Attributes().CooldownMS != tc.ms || p.reach() != tc.reach {
			t.Fatal(tc, v.Attributes())
		}
		// The hero is three cells away. Only the ranged companion may start here.
		a.Step([]Player{p})
		if (a.ready["pet:one"] != 0) != (tc.reach == 8) || a.ready[p.Hero.ID] != 0 {
			t.Fatal(tc, a.ready)
		}
		p.Team[0].Cell = maps.Cell{26, 181}
		m.HP = 500
		a.tick = 100
		var o Outcome
		if !a.swings(p, m, &o, fixedRoll) || a.ready["pet:one"] != 100+tc.ms/50 {
			t.Fatal(tc, a.ready)
		}
		a.tick += tc.ms/50 - 1
		if a.swings(p, m, &o, fixedRoll) {
			t.Fatal("early swing")
		}
		a.tick++
		if !a.swings(p, m, &o, fixedRoll) {
			t.Fatal("late swing")
		}
		t.Logf("kind %d range %d ticks %d", tc.kind, tc.reach, tc.ms/50)
	}
	hits := map[string]Effect{}
	for _, focus := range []string{"力", "敏", "准", "运"} {
		a, p := fixture(t)
		m := &a.mobs[0]
		v := Companion{Pet: store.Pet{ID: "one", Kind: 1, Level: 1, Focus: focus, HP: 50}, Cell: m.Cell}
		p.Solo = "one"
		p.Team = []Companion{v}
		var o Outcome
		if !a.swings(p, m, &o, func(n int) int { return n / 2 }) || len(o.Effects) != 1 {
			t.Fatal(o)
		}
		hits[focus] = o.Effects[0]
		t.Log(focus, v.Attributes(), hits[focus])
	}
	if hits["力"].Amount <= hits["敏"].Amount {
		t.Fatal(hits)
	}
}

func TestMixedPartyApproachAndIndependentReady(t *testing.T) {
	a, p := fixture(t)
	m := &a.mobs[0]
	m.HP = 500
	p.Solo, p.Target, p.Members = "far", m.ID, []string{"far", "near"}
	for i, kind := range []int{257, 213, 208} {
		v := Companion{Pet: store.Pet{ID: []string{"far", "near", "idle"}[i], Level: 1, Kind: kind, HP: 50, Slot: i}, Cell: p.Hero.Cell}
		p.Team = append(p.Team, v)
	}
	for _, v := range p.Team[:2] {
		dst, ok := a.Approach(p.Hero, v.Cell, p.Target, v.Kind)
		if !ok || v.ID == "far" && dst != v.Cell || v.ID == "near" && dst != m.Cell {
			t.Fatal(v, dst, ok)
		}
	}
	a.Step([]Player{p})
	until := a.ready["pet:far"]
	if until == 0 || a.ready["pet:near"] != 0 {
		t.Fatal(a.ready)
	}
	p.Team[1].Cell, p.Team[2].Cell = m.Cell, m.Cell
	a.Step([]Player{p})
	if a.ready["pet:near"] <= until || a.ready["pet:far"] != until || a.ready["pet:idle"] != 0 || a.ready[p.Hero.ID] != 0 {
		t.Fatal(a.ready)
	}
	p.Target = ""
	a.Step([]Player{p})
	if a.ready["pet:far"] != until {
		t.Fatal("stop reset the active companion cooldown")
	}
	p.Hero.Cell = maps.Cell{0, 0}
	if _, ok := a.Approach(p.Hero, m.Cell, m.ID, 257); ok {
		t.Fatal("chased outside owner leash")
	}
}

func TestCadenceLimits(t *testing.T) {
	for kind, want := range map[int]int{2032: 350, 208: 400, 213: 450, 257: 450} {
		c := Companion{Pet: store.Pet{Kind: kind, Level: 200, Focus: "敏"}}
		if got := c.Attributes().CooldownMS; got != want {
			t.Fatal(kind, got, want)
		}
	}
}

func TestOrderedPetPursuitNeverGrantsAnEarlySwing(t *testing.T) {
	a, p := fixture(t)
	m := &a.mobs[0]
	p.Target, p.Solo, p.Pursuing = m.ID, "lead", true
	p.Team = []Companion{{Pet: store.Pet{ID: p.Solo, Kind: 213, HP: 50, Level: 1}, Cell: p.Hero.Cell}}
	if got := a.Step([]Player{p}); len(got) != 0 || len(a.ready) != 0 || m.victim != "" || len(a.fights) != 0 {
		t.Fatal("premature pursuit", got)
	}
	p.Team[0].Cell = m.Cell
	a.Step([]Player{p})
	until := a.ready["pet:lead"]
	if until == 0 || a.ready[p.Hero.ID] != 0 || m.victimPet != "lead" {
		t.Fatal("first legal swing", a.ready, m.victimPet)
	}
	p.Team[0].Cell = p.Hero.Cell
	a.Step([]Player{p})
	if a.ready["pet:lead"] != until {
		t.Fatal("pursuit altered cooldown")
	}
	for _, mode := range []string{"no path", "dead pet", "lost target", "hero", "outside leash"} {
		q := p
		q.Team = append([]Companion(nil), p.Team...)
		switch mode {
		case "no path":
			q.Pursuing = false
		case "dead pet":
			q.Team[0].HP = 0
		case "lost target":
			q.Target = "replaced"
		case "hero":
			q.Solo = HeroOnly
			q.Hero.Cell = maps.Cell{}
		case "outside leash":
			q.Hero.Cell = maps.Cell{}
		}
		if got := a.Step([]Player{q}); len(got) != 1 || !got[0].Stop {
			t.Fatal(mode, got)
		}
	}
}
