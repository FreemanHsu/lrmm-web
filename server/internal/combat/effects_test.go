package combat

import (
	"reflect"
	"testing"

	"lrmm/internal/store"
)

func TestEffectsTrackIndividualSwingsAndOverkill(t *testing.T) {
	a, p := fixture(t)
	m := &a.mobs[0]
	m.HP = 200
	p.Team = []Companion{{Pet: store.Pet{ID: "p", HP: 1, Level: 1}, Cell: p.Hero.Cell}}
	o := Outcome{}
	critical := func(int) int { return 0 }
	if !a.swings(p, m, &o, critical) || len(o.Effects) != 2 {
		t.Fatal(o)
	}
	if o.Effects[0].Source != p.Hero.ID || o.Effects[1].Source != "p" || o.Effects[1].SourceKind != "pet" || !o.Effects[1].Critical {
		t.Fatal(o)
	}
	if o.Effects[0].Amount+o.Effects[1].Amount != 200-m.HP {
		t.Fatal(o)
	}
	a.tick += 1000
	m.HP = 1
	o = Outcome{}
	a.swings(p, m, &o, critical)
	if len(o.Effects) != 1 || o.Effects[0].Amount != 1 || !o.Effects[0].Dead || o.Effects[0].Target != m.ID {
		t.Fatal(o)
	}
}

func TestEffectsMissAndShieldAreDistinct(t *testing.T) {
	a, p := fixture(t)
	p.Team = []Companion{{Pet: store.Pet{ID: "p", HP: 1, Level: 1}, Cell: p.Hero.Cell}}
	m := &a.mobs[0]
	m.victimPet = "p"
	o := Outcome{}
	a.retaliate(m, p, &o, func(n int) int { return n - 1 })
	if len(o.Effects) != 1 || o.Effects[0].Kind != "miss" {
		t.Fatal(o)
	}
	a.protect(p.Hero.ID, "p", "barrier", 2, 0, 65535)
	a.retaliate(m, p, &o, func(int) int { return 0 })
	if len(o.Effects) != 2 || o.Effects[1].Kind != "guard" || o.Effects[1].Critical || o.Effects[1].Dead {
		t.Fatal(o)
	}
	a.tick += 3 * second
	a.retaliate(m, p, &o, func(int) int { return 0 })
	if len(o.Effects) != 3 || !o.Effects[2].Dead || o.Effects[2].Amount != 1 || o.Effects[2].Source != m.ID {
		t.Fatal(o)
	}
}

func TestEffectsHealingCastAndReplay(t *testing.T) {
	a, p := fixture(t)
	p.Hero.Stats.HP = MaxHP(p.Hero)
	ch := learned(p, "heal")
	if code := a.Cast(&ch, p, "heal", "", ""); code != "" {
		t.Fatal(code)
	}
	e, ok := a.Casting(p.Hero.ID)
	if !ok || e.Kind != "cast" || e.Skill != "heal" || e.Amount != 0 {
		t.Fatal(e)
	}
	copy := a.Clone()
	o := castStep(t, a, p)
	if len(o.Effects) != 1 || o.Effects[0].Kind != "heal" || o.Effects[0].Amount != 0 {
		t.Fatal(o)
	}
	if !reflect.DeepEqual(o, castStep(t, copy, p)) {
		t.Fatal("repeated checkpoint differs")
	}
	b, p := fixture(t)
	ch = learned(p, "fireball")
	if code := b.Cast(&ch, p, "fireball", b.mobs[0].ID, ""); code != "" {
		t.Fatal(code)
	}
	p.Hero.Cell[0]++
	out := b.Step([]Player{p})
	if len(out) != 1 || len(out[0].Effects) != 1 || out[0].Effects[0].Kind != "interrupt" {
		t.Fatal(out)
	}
}
