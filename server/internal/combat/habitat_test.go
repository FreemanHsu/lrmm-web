package combat

import (
	"encoding/json"
	"slices"
	"strconv"
	"testing"

	"lrmm/internal/maps"
	"lrmm/internal/store"
)

// Exercise the full published field, including the same activation path and
// point-specific rule lookup as the running world.
func habitatFixture(t testing.TB, z string, kind int) (*Arena, Player, int) {
	t.Helper()
	atlas, err := maps.Load()
	if err != nil {
		t.Fatal(err)
	}
	a := newArena(atlas, Standard, [32]byte{14}, "field")
	for i, m := range a.zones[z] {
		if m.Kind == kind {
			if _, ok := a.behavior(&m); !ok {
				t.Fatal("missing field rule", z, kind)
			}
			p := Player{Hero: store.Character{ID: "a", Level: 1, Map: z, EntryLayer: m.layer, Cell: m.Cell, Stats: store.Templates()[0].Stats}}
			return a, p, i
		}
	}
	t.Fatal("missing field site", z, kind)
	return nil, Player{}, 0
}

func TestHabitatCheckpoints(t *testing.T) {
	a, p, _ := habitatFixture(t, "003", 1)
	if len(a.active) != 0 {
		t.Fatal(a.active)
	}
	a.Step([]Player{p})
	b := a.Clone()
	if &a.zones["003"][0] == &b.zones["003"][0] || &a.zones["006"][0] != &b.zones["006"][0] {
		t.Fatal("checkpoint must copy active sites and share dormant sites")
	}
	p.Hero.Map, p.Hero.Cell = "006", maps.Cell{56, 217}
	b.Step([]Player{p})
	if &a.zones["006"][0] == &b.zones["006"][0] || !slices.Equal(b.active, []string{"006"}) || !slices.Equal(a.active, []string{"003"}) {
		t.Fatal("activation leaked into the committed state")
	}
	original := slices.Clone(a.zones["006"])
	for range 7 * second {
		b.Step([]Player{p})
	}
	if !slices.Equal(original, a.zones["006"]) || slices.Equal(original, b.zones["006"]) {
		t.Fatal("isolated movement")
	}
	b.Step(nil)
	if len(b.active) != 0 {
		t.Fatal(b.active)
	}
	m := original[0]
	m.nextHit++
	if !SameVisible(m, original[0]) {
		t.Fatal("private clock triggered a publication")
	}
	m.Weakened = !m.Weakened
	if SameVisible(m, original[0]) {
		t.Fatal("public change omitted")
	}
}

func TestHabitatPatrol(t *testing.T) {
	a, p, _ := habitatFixture(t, "003", 1)
	prev := slices.Clone(a.zones["003"])
	last := make([]int, len(prev))
	var strides, pauses int
	for range 15 * second {
		if effects := a.Step([]Player{p}); len(effects) > 0 {
			t.Fatal("passive field engaged a passerby", effects)
		}
		for i, m := range a.zones["003"] {
			if _, field := a.behavior(&m); !field || prev[i].Cell == m.Cell {
				continue
			}
			if distance(prev[i].Cell, m.Cell) != 1 || distance(m.home, m.Cell) > 8 ||
				!a.line(m.zone, prev[i].Cell, m.Cell) || !a.atlas.Valid(maps.Position{Map: m.zone, Layer: m.layer, Cell: m.Cell}) {
				t.Fatal("illegal patrol step", prev[i], m)
			}
			if last[i] != 0 {
				switch gap := a.tick - last[i]; {
				case gap == 8:
					strides++
				case gap == 65:
					pauses++
				case gap < 65:
					t.Fatal("invalid patrol interval", gap)
				}
			}
			last[i], prev[i] = a.tick, m
		}
	}
	if strides == 0 || pauses == 0 {
		t.Fatal("missing walk / pause cycles", strides, pauses)
	}
	t.Logf("003 in 15s: %d steps after 400ms, %d after 3250ms", strides, pauses)
}

func TestHabitatAggression(t *testing.T) {
	a, p, i := habitatFixture(t, "006", 208)
	m := a.zones["006"][i]
	rule, _ := a.behavior(&m)
	if !rule.Aggro || rule.Sight != 5 || rule.AttackMS != 1200 {
		t.Fatal(rule)
	}
	p.Hero.Stats.HP = 9999
	for dx := -5; dx <= 5; dx++ {
		for dy := -5; dy <= 5; dy++ {
			cell := maps.Cell{m.Cell[0] + dx, m.Cell[1] + dy}
			if distance(m.Cell, cell) == 5 && a.line(m.zone, m.Cell, cell) {
				p.Hero.Cell = cell
			}
		}
	}
	if p.Hero.Cell == m.Cell {
		t.Fatal("need an open approach")
	}
	p.Paused = true
	a.Step([]Player{p})
	if a.zones["006"][i].victim != "" {
		t.Fatal("engaged paused player")
	}
	p.Paused = false
	a.Step([]Player{p})
	attacker := &a.zones["006"][i]
	if attacker.victim != p.Hero.ID || attacker.State != "alert" || a.fights[m.ID] != nil {
		t.Fatal("alert must not grant credit", attacker)
	}
	var strikes []int
	for range 4 * second {
		for _, o := range a.Step([]Player{p}) {
			for _, e := range o.Effects {
				if e.Source == m.ID && e.Target == p.Hero.ID {
					strikes = append(strikes, a.tick)
				}
			}
		}
	}
	if attacker.Cell == m.Cell || distance(attacker.Cell, p.Hero.Cell) > rule.Reach || len(strikes) < 2 || strikes[1]-strikes[0] != 24 || a.fights[m.ID] != nil {
		t.Fatal("pursuit / independent attack clock", attacker, strikes)
	}
	p.Hero.Cell = maps.Cell{56, 217}
	a.Step([]Player{p})
	if attacker.victim != "" || attacker.State != "return" {
		t.Fatal("did not disengage", attacker)
	}
	for range 4 * second {
		a.Step([]Player{p})
		if attacker.State == "patrol" && attacker.HP == attacker.MaxHP {
			return
		}
	}
	t.Fatal("did not resume patrol", attacker)
}

func TestHabitatDeathAndReentry(t *testing.T) {
	a, p, i := habitatFixture(t, "003", 1)
	m := a.zones["003"][i]
	p.Hero.Stats.Aim, p.Hero.Stats.Str, p.Target = 10000, 10000, m.ID
	rival := p
	rival.Hero.ID = "b"
	count := 0
	for range 2 * second {
		for _, o := range a.Step([]Player{rival, p}) {
			if o.Kill != "" {
				count++
				if o.Kill != m.ID || !o.Stop || !slices.Equal(o.Eligible, []string{o.ID}) || o.XP <= 0 {
					t.Fatal("wrong beneficiary", o)
				}
			}
		}
		if count > 0 {
			break
		}
	}
	dead := a.zones["003"][i]
	if count != 1 || dead.corpseUntil != a.tick+100 || dead.nextMove != 60*second || a.CanAttack(p.Hero, m.ID) {
		t.Fatal("death schedule", count, dead)
	}
	shown := func() bool {
		return slices.ContainsFunc(a.Visible(p.Hero), func(v Monster) bool { return v.ID == m.ID && v.State == "dead" })
	}
	for a.tick+1 < dead.corpseUntil {
		a.Step(nil)
	}
	if !shown() {
		t.Fatal("corpse disappeared early")
	}
	a.Step(nil)
	if shown() {
		t.Fatal("corpse remained visible")
	}
	for a.tick+1 < dead.nextMove {
		a.Step(nil)
	}
	if a.zones["003"][i].ID != m.ID {
		t.Fatal("dormant replacement before deadline")
	}
	if results := a.Step([]Player{p}); len(results) != 1 || !results[0].Stop || results[0].Kill != "" {
		t.Fatal("stale target granted a kill", results)
	}
	next := a.zones["003"][i]
	if next.ID == m.ID || next.Cell != m.home || next.HP != m.MaxHP || !a.CanAttack(p.Hero, next.ID) || a.CanAttack(p.Hero, m.ID) {
		t.Fatal("reentry", next)
	}
	a.tick = 45 * second
	if due := a.rebirthAt(&m, 5); due != 120*second {
		t.Fatal("exact interval boundary must skip to next minute", due)
	}
	for _, rare := range a.zones["003"] {
		if rare.Kind == 494 {
			if due := a.rebirthAt(&rare, 5); due != a.tick+300*second {
				t.Fatal("rare protection", due)
			}
			return
		}
	}
	t.Fatal("missing rare")
}

func TestHabitatIndependentAttacks(t *testing.T) {
	a, p, i := habitatFixture(t, "003", 494)
	p.Target = a.zones["003"][i].ID
	for slot, id := range []string{"p1", "p2", "p3"} {
		p.Team = append(p.Team, Companion{Pet: store.Pet{ID: id, Slot: slot, Level: 1, HP: 100, MaxHP: 100}, Cell: p.Hero.Cell})
	}
	for _, tc := range []struct {
		solo, victim string
		sources      []string
	}{
		{"", "", []string{"a", "p1", "p2", "p3"}},
		{HeroOnly, "", []string{"a"}},
		{"p2", "p2", []string{"p2"}},
	} {
		b := a.Clone()
		p.Solo = tc.solo
		var sources []string
		for _, o := range b.Step([]Player{p}) {
			for _, e := range o.Effects {
				if e.Target == p.Target {
					sources = append(sources, e.Source)
				}
			}
		}
		if !slices.Equal(sources, tc.sources) || b.zones["003"][i].victimPet != tc.victim {
			t.Fatal(tc, sources, b.zones["003"][i])
		}
	}
	p.Hero.Cell = maps.Cell{24, 182}
	if a.InView(p.Hero, p.Target) || !a.CanAttack(p.origin(), p.Target) {
		t.Fatal("expected pet in range but owner outside view")
	}
	if results := a.Step([]Player{p}); len(results) != 1 || !results[0].Stop || len(results[0].Effects) != 0 {
		t.Fatal("out-of-view pet attack was effective", results)
	}
}

func BenchmarkHabitat(b *testing.B) {
	for _, z := range []string{"057", "003", "023"} {
		b.Run(z, func(b *testing.B) {
			a, p, _ := habitatFixture(b, "003", 1)
			p.Hero.Map = z
			if z == "023" {
				p.Hero.Cell = maps.Cell{177, 140}
			} else if z == "057" {
				p.Hero.Cell = maps.Cell{91, 110}
			} else {
				p.Hero.Cell = maps.Cell{57, 211}
			}
			group := []Player{p}
			a.Step(group)
			wire, err := json.Marshal(a.Visible(p.Hero))
			if err != nil {
				b.Fatal(err)
			}
			b.ReportAllocs()
			b.ResetTimer()
			for range b.N {
				next := a.Clone()
				next.Step(group)
				_ = next.Visible(p.Hero)
				a = next
			}
			b.ReportMetric(float64(len(a.zones[z])), "active")
			b.ReportMetric(float64(len(wire)), "initial-bytes")
		})
	}
}

// Exercise the hot path for the same population in one zone and across all
// combat zones. This excludes network transport, database and browser costs.
func BenchmarkHabitatCrowd(b *testing.B) {
	for _, spread := range []bool{false, true} {
		label := "same"
		if spread {
			label = "spread"
		}
		b.Run(label, func(b *testing.B) {
			a, p, _ := habitatFixture(b, "003", 1)
			zones := []string{"003"}
			if spread {
				for z := range a.zones {
					if z != "003" {
						zones = append(zones, z)
					}
				}
				slices.Sort(zones)
			}
			actors := make([]Player, 100)
			active := 0
			for i := range actors {
				z := zones[i%len(zones)]
				group := a.zones[z]
				m := group[i%len(group)]
				actors[i] = p
				c := &actors[i].Hero
				c.ID, c.Map, c.EntryLayer, c.Cell = strconv.Itoa(i+1), z, m.layer, m.Cell
				if i < len(zones) {
					active += len(group)
				}
			}
			a.Step(actors)
			b.ReportAllocs()
			b.ResetTimer()
			for range b.N {
				next := a.Clone()
				next.Step(actors)
				for i := range actors {
					_ = next.Visible(actors[i].Hero)
				}
				a = next
			}
			b.ReportMetric(float64(active), "active")
			b.ReportMetric(float64(len(a.active)), "zones")
		})
	}
}

func TestSelectedSwings(t *testing.T) {
	a, p, i := habitatFixture(t, "003", 494)
	p.Target = a.zones["003"][i].ID
	for slot, id := range []string{"p1", "p2", "p3"} {
		p.Team = append(p.Team, Companion{Pet: store.Pet{ID: id, Slot: slot, Level: 1, HP: 100, MaxHP: 100}, Cell: p.Hero.Cell})
	}
	for _, tc := range []struct{ ids, want []string }{
		{[]string{HeroOnly, "p2"}, []string{"a", "p2"}},
		{[]string{"p1", "p3"}, []string{"p1", "p3"}},
		{[]string{"p2", "p3", "p1"}, []string{"p1", "p2", "p3"}},
	} {
		p.Solo, p.Members = tc.ids[0], tc.ids
		b := a.Clone()
		var got []string
		for _, o := range b.Step([]Player{p}) {
			for _, e := range o.Effects {
				if e.Target == p.Target {
					got = append(got, e.Source)
				}
			}
		}
		if !slices.Equal(got, tc.want) {
			t.Fatal(tc, got)
		}
	}
}
