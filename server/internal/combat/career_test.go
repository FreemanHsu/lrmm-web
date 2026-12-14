package combat

import (
	"lrmm/internal/store"
	"strconv"
	"testing"
)

func TestSpecializations(t *testing.T) {
	for typ, s := range specializations {
		a, p := fixture(t)
		p.Hero.Type = typ
		p.Hero.Level = 20
		p.Hero.Gold = "2000"
		ch := store.Change{Hero: p.Hero}
		rows := a.Skills(ch.Hero, ch.Assets)["rows"].([]map[string]any)
		if len(rows) != 21 || rows[8]["key"] != s.key || rows[8]["required_level"] != 21 {
			t.Fatal(rows)
		}
		foreign := specializations[(typ+1)%4].key
		if Learn(&ch, foreign) != "INVALID_SKILL" {
			t.Fatal("foreign")
		}
		for i, lv := range []int{21, 60, 120} {
			ch.Hero.Level = lv - 1
			if Learn(&ch, s.key) != "LEVEL_LOW" {
				t.Fatal("level")
			}
			ch.Hero.Level = lv
			if Learn(&ch, s.key) != "" || ch.Assets.Skills[s.key] != i+1 {
				t.Fatal("rank")
			}
		}
		if ch.Hero.Gold != "0" || Learn(&ch, s.key) != "SKILL_MAX" {
			t.Fatal("cost")
		}
		p.Hero = ch.Hero
		m := &a.mobs[0]
		m.HP, m.MaxHP = 1000, 1000
		m.victim = p.Hero.ID
		target := m.ID
		if !s.enemy {
			target = ""
		}
		if a.Cast(&ch, p, foreign, target, "") != "INVALID_SKILL" || a.Cast(&ch, p, s.key, target, "") != "" || ch.Hero.Stats.MP != 50-s.mp {
			t.Fatal(s)
		}
		out := Outcome{HP: p.Hero.Stats.HP}
		x := a.casts[p.Hero.ID]
		a.tick = x.due - 1
		a.resolve(p, x, &out, fixedRoll)
		if m.HP != 1000 || out.HP != 100 {
			t.Fatal("early")
		}
		a.tick++
		a.resolve(p, x, &out, fixedRoll)
		if a.fights[m.ID] == nil || a.fights[m.ID].latest[p.Hero.ID].tick != x.due {
			t.Fatal("no credit", s)
		}
		damage, _ := strike(hero(p.Hero), enemy(m), fixedRoll)
		switch s.key {
		case "cleave":
			if m.HP != 1000-damage-15-p.Hero.Stats.Str*12/10 {
				t.Fatal(out)
			}
		case "pierce":
			if m.HP != 1000-damage-enemy(m).armor-p.Hero.Stats.Aim {
				t.Fatal(out)
			}
		case "siphon":
			if out.HP != 100+damage*4/5 {
				t.Fatal(out)
			}
		case "renewal":
			if m.HP != 1000 || out.HP != 100+MaxHP(p.Hero)*24/100 {
				t.Fatal(out)
			}
		}
		if a.Cast(&ch, p, s.key, target, "") != "SKILL_COOLDOWN" {
			t.Fatal("cooldown")
		}
	}
}

func TestSpecializationActualHealing(t *testing.T) {
	a, p := fixture(t)
	m := &a.mobs[0]
	m.HP = 1
	p.Hero.Level = 120
	s := specializations[1]
	o := Outcome{HP: 1}
	a.resolve(p, cast{spell: s, rank: 3, origin: p.Hero.Cell, zone: p.Hero.Map, target: m.ID}, &o, fixedRoll)
	if o.HP != 1 || m.HP != 0 {
		t.Fatal("overkill drained excess", o)
	}
	a, p = fixture(t)
	m = &a.mobs[0]
	m.victim, m.victimPet = p.Hero.ID, "pet"
	p.Team = []Companion{{Pet: store.Pet{ID: "pet", MaxHP: 100, HP: 100}, Cell: p.Hero.Cell}}
	o = Outcome{HP: MaxHP(p.Hero)}
	x := cast{spell: specializations[3], rank: 3}
	a.heal(p, x, &o)
	if a.fights[m.ID] != nil {
		t.Fatal("overheal")
	}
	p.Team[0].HP = 1
	a.heal(p, x, &o)
	if a.fights[m.ID] == nil || o.PetHP["pet"] != 25 {
		t.Fatal("pet heal")
	}
}

func TestLevel200Boundary(t *testing.T) {
	if uint64(NextXP(199)) != store.CapXP || NextXP(200) != 0 {
		t.Fatal("cap threshold")
	}
	h := store.Character{Level: 199, Experience: strconv.Itoa(NextXP(199) - 1), Stats: store.Stats{HP: 1}}
	if Gain(&h, 1) != 3 || h.Level != 200 || h.Stats.HP != MaxHP(h) || Gain(&h, 100) != 0 || h.Experience != strconv.Itoa(NextXP(199)+100) {
		t.Fatal(h)
	}
}
