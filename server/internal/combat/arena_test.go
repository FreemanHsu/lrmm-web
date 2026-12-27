package combat

import (
	"encoding/json"
	"reflect"
	"strings"
	"testing"

	"lrmm/internal/maps"
	"lrmm/internal/store"
)

// Keep the old deterministic tutorial scenarios independent of the live roster.
func legacyArena(atlas *maps.Atlas, rates Rates, seed [32]byte, prefix string) *Arena {
	a := emptyArena(atlas, rates, seed, prefix)
	all := allSpawns()
	for i := range all {
		s := &all[i]
		if !atlas.Valid(maps.Position{Map: s.zone, Cell: s.home, Layer: s.layer}) {
			panic("invalid published combat spawn: " + s.name)
		}
		a.mobs = append(a.mobs, a.birth(s))
	}
	return a
}

func fixture(t *testing.T) (*Arena, Player) {
	t.Helper()
	atlas, err := maps.Load()
	if err != nil {
		t.Fatal(err)
	}
	a := legacyArena(atlas, Standard, [32]byte{1}, "test")
	p := Player{Hero: store.Character{ID: "a", Level: 1, Experience: "0", Map: "003", Cell: maps.Cell{24, 182}, Stats: store.Templates()[0].Stats}}
	return a, p
}

func TestPatrolArrivalAndPrivacy(t *testing.T) {
	a, p := fixture(t)
	for _, v := range []struct {
		zone  string
		cell  maps.Cell
		count int
	}{
		{"003", maps.Cell{24, 182}, 5}, {"006", maps.Cell{56, 217}, 2}, {"023", maps.Cell{31, 172}, 2}, {"057", maps.Cell{91, 110}, 0},
	} {
		p.Hero.Map, p.Hero.Cell = v.zone, v.cell
		moved := false
		for range 200 {
			if len(a.Step([]Player{p})) > 0 {
				t.Fatal("passerby attacked")
			}
			visible := a.Visible(p.Hero)
			// The new amber sphere patrol crosses the 16-cell visibility boundary.
			legacy := len(visible)
			for _, m := range visible {
				if m.Kind == 5 && v.zone == "003" {
					if distance(m.Cell, p.Hero.Cell) > 16 {
						t.Fatal("out-of-range actor")
					}
					legacy--
				}
			}
			if legacy != v.count {
				t.Fatal("wrong visible count", v.zone, len(visible))
			}
			for _, m := range visible {
				if m.Cell != m.home {
					moved = true
				}
				if m.Kind == 5 && v.zone == "003" {
					near := p.Hero
					near.Cell = m.Cell
					if m.State != "patrol" || a.CanAttack(p.Hero, m.ID) || !a.CanAttack(near, m.ID) {
						t.Fatal("amber reach", m)
					}
					continue
				}
				if m.State != "patrol" || !a.CanAttack(p.Hero, m.ID) {
					t.Fatal("unreachable spawn", m)
				}
			}
		}
		if v.count > 0 && !moved {
			t.Fatal("no patrol")
		}
	}
	m := a.mobs[0]
	m.victim = "private-id"
	raw, err := json.Marshal(m)
	var fields map[string]any
	if err != nil || json.Unmarshal(raw, &fields) != nil || len(fields) != 8 || strings.Contains(string(raw), "private-id") {
		t.Fatal(string(raw), err)
	}
}

func TestAimAndStop(t *testing.T) {
	a, p := fixture(t)
	m := &a.mobs[0]
	p.Target = m.ID
	for _, c := range []maps.Cell{{20, 182}, {33, 182}} {
		away := p.Hero
		away.Cell = c
		if a.CanAttack(away, p.Target) {
			t.Fatal(c)
		}
	}
	if a.CanAttack(p.Hero, p.Hero.ID) {
		t.Fatal("PvP")
	}
	// The shoulder near (25,176) is blocked even though both ends are open.
	if a.line("003", maps.Cell{25, 175}, maps.Cell{26, 176}) {
		t.Fatal("cut corner")
	}
	a.Step([]Player{p})
	if m.State != "alert" {
		t.Fatal(m.State)
	}
	p.Target = ""
	hp := m.HP
	for range 10 {
		a.Step([]Player{p})
	}
	if m.State != "chase" || m.Cell == m.home {
		t.Fatal(m)
	}
	for range 11 {
		a.Step([]Player{p})
	}
	if m.State != "attack" || m.HP != hp {
		t.Fatal(m)
	}
	p.Hero.Cell = maps.Cell{38, 182}
	a.Step([]Player{p})
	if m.State != "return" {
		t.Fatal(m)
	}
	for range 16 {
		a.Step([]Player{p})
	}
	if m.State != "patrol" || m.HP != m.MaxHP {
		t.Fatal(m)
	}
	p.Hero.Cell = maps.Cell{24, 182}
	p.Target = m.ID
	a.Step([]Player{p})
	p.Target = a.mobs[1].ID
	if len(a.Step([]Player{p})) != 0 {
		t.Fatal("cooldown bypassed")
	}
	a.Step(nil)
	if m.State != "return" {
		t.Fatal("offline target")
	}
}

func TestOnceAndRollback(t *testing.T) {
	a, p := fixture(t)
	m := &a.mobs[0]
	m.HP = 1
	p.Target = m.ID
	q := p
	q.Hero.ID = "b"
	b := a.Clone()
	got := a.Step([]Player{q, p})
	if b.mobs[0].State != "patrol" || len(b.ready) != 0 {
		t.Fatal("aliased snapshot")
	}
	if !reflect.DeepEqual(got, b.Step([]Player{p, q})) || !reflect.DeepEqual(a, b) {
		t.Fatal("different after retry")
	}
	if len(got) != 2 || got[0].ID != "a" || got[0].Kill != p.Target || got[0].XP != 2 || got[0].Gold != 10 || !got[0].Stop || got[1].Kill != "" || !got[1].Stop {
		t.Fatal(got)
	}
	for range 5*second - 1 {
		if m.State != "dead" || a.CanAttack(p.Hero, m.ID) {
			t.Fatal("death invalid")
		}
		a.Step(nil)
	}
	a.Step(nil)
	if m.ID == p.Target || a.CanAttack(p.Hero, p.Target) || m.State != "patrol" || m.HP != m.MaxHP {
		t.Fatal("stale instance", m)
	}
}

func TestDeathAndRest(t *testing.T) {
	a, p := fixture(t)
	p.Hero.Stats.HP, p.Hero.Stats.MP = 91, 49
	p.Rest = true
	for range second - 1 {
		if len(a.Step([]Player{p})) != 0 {
			t.Fatal("rest too soon")
		}
	}
	result := a.Step([]Player{p})
	if len(result) != 1 || result[0].HP != 100 || result[0].MP != 50 {
		t.Fatal(result)
	}
	p.Rest = false
	p.Hero.Stats.HP = 1
	p.Target = a.mobs[0].ID
	a.Step([]Player{p})
	p.Target = ""
	for range 100 {
		for _, r := range a.Step([]Player{p}) {
			if r.Dead {
				if !r.Stop || r.HP != 0 || r.XP != 0 || r.Gold != 0 || len(r.Items) != 0 {
					t.Fatal(r)
				}
				p.Hero.Stats.HP = 0
				if a.CanAttack(p.Hero, a.mobs[0].ID) {
					t.Fatal("dead actor swung")
				}
				return
			}
		}
	}
	t.Fatal("expected retaliation")
}

func TestGain(t *testing.T) {
	_, p := fixture(t)
	c := p.Hero
	c.Stats.HP = 40
	if Gain(&c, 13) != 0 || c.Level != 1 || Gain(&c, 1) != 3 || c.Level != 2 || c.Stats.HP != 112 || c.Stats.MP != 55 || Gain(&c, 1) != 0 || c.Experience != "15" {
		t.Fatal(c)
	}
	if Gain(&c, 124) != 6 || c.Level != 4 || c.Experience != "139" {
		t.Fatal(c)
	}
	c.Level = 199
	c.Experience = "1965489999999999"
	if Gain(&c, 1) != 3 || NextXP(c.Level) != 0 || Gain(&c, 1) != 0 {
		t.Fatal(c)
	}
	c.Experience = "18446744073709551614"
	Gain(&c, 1)
	Gain(&c, 1)
	if c.Experience != "18446744073709551615" {
		t.Fatal(c)
	}
}

func TestCheckpointAndRest(t *testing.T) {
	a, p := fixture(t)
	p.Rest = true
	for range 2 * second {
		if got := a.Step([]Player{p}); len(got) != 0 {
			t.Fatal("no-op rest changed a full bar", got)
		}
	}
	p.Rest = false
	p.Target = a.mobs[0].ID
	a.Step([]Player{p})
	p.Paused = true
	first := a.mobs[0]
	for range 3 * second {
		if got := a.Step([]Player{p}); len(got) != 0 {
			t.Fatal("checkpoint should freeze combat", got)
		}
	}
	if first != a.mobs[0] {
		t.Fatal("checkpoint reset combat")
	}
	p.Paused, p.Rest, p.Target = false, true, ""
	p.Hero.Stats.HP = 70
	for range 2 * second {
		for _, o := range a.Step([]Player{p}) {
			if o.HP > p.Hero.Stats.HP {
				t.Fatal("healed while under attack", o)
			}
			p.Hero.Stats.HP = o.HP
		}
	}
	if p.Hero.Stats.HP >= 70 {
		t.Fatal("retaliation did not resume")
	}
}

func TestStarterCap(t *testing.T) {
	a, p := fixture(t)
	for _, tc := range []struct{ level, kind, xp, gold int }{
		{1, 2, 2, 10}, {1, 85, 2, 14}, {1, 149, 2, 14}, {1, 201, 2, 14}, {1, 252, 2, 14},
		{2, 85, 4, 14}, {2, 149, 4, 14}, {1, 197, 48, 40},
	} {
		sim := a.Clone()
		p.Hero.Level = tc.level
		for i := range sim.mobs {
			m := &sim.mobs[i]
			if m.Kind != tc.kind {
				continue
			}
			m.HP = 1
			p.Hero.Map, p.Hero.Cell, p.Target = m.zone, m.home, m.ID
		}
		got := sim.Step([]Player{p})
		if len(got) != 1 || got[0].XP != tc.xp || got[0].Gold != tc.gold {
			t.Fatal(tc, got)
		}
	}
}
