package combat

import (
	"reflect"
	"testing"

	"lrmm/internal/maps"
	"lrmm/internal/store"
)

func TestInnateProgression(t *testing.T) {
	table := InnatePublication()
	for race, id := range [...]int{19, 20, 14, 17, 16, 18, 21, 15} {
		for lv := 1; lv <= 200; lv++ {
			r := min(7, lv/15+1)
			wantMP := [...]int{5, 10, 16, 23, 31, 40, 50}[r-1]
			wantCD := 5000
			if id == 15 && r >= 5 {
				wantCD = 5500
			}
			s := Innate(race, lv)
			enemy := id != 14 && id != 17 && id != 18
			if s != table[race][r-1] || s.ID != id || s.Key != "innate" || s.Range != 8 || s.MP != wantMP || s.Level != r || s.CooldownMS != wantCD || s.Enemy != enemy {
				t.Fatal(race, lv, s)
			}
		}
	}
	if Innate(-1, 1).ID != 0 || Innate(8, 1).ID != 0 || Innate(1, 0).ID != 0 {
		t.Fatal("invalid race or level")
	}
}

func innateFixture(t *testing.T, race int) (*Arena, Player, store.Change) {
	t.Helper()
	a, p := fixture(t)
	p.Team = []Companion{{Pet: store.Pet{ID: "caster", Kind: race + 1, Level: 3, Place: "team", HP: 20, MaxHP: 62, MP: 24, MaxMP: 24}, Race: race, Cell: p.Hero.Cell}}
	ch := learned(p)
	ch.Assets.Pets[0].Level = 15 // Actual rank 2, combat strength capped at level 3.
	return a, p, ch
}

func TestInnateEffects(t *testing.T) {
	for race := range innateSchools {
		a, p, ch := innateFixture(t, race)
		m := &a.mobs[0]
		before := m.HP
		s := Innate(race, 15)
		target := ""
		if s.Enemy {
			target = m.ID
		}
		if code := a.Cast(&ch, p, "innate", target, "caster"); code != "" {
			t.Fatal(race, code)
		}
		x := a.casts[p.Hero.ID]
		if x.innate != s || x.rank != 2 || ch.Hero != p.Hero || ch.Assets.Pets[0].MP != 14 || len(ch.Assets.Skills) != 0 {
			t.Fatal(race, x, ch)
		}
		var o Outcome
		a.tick = x.due
		hit := a.resolve(p, x, &o, fixedRoll)
		if (hit != nil) != s.Enemy || len(o.Effects) == 0 || o.Effects[0].Source != "caster" || len(a.casts) != 0 {
			t.Fatal(race, hit, o)
		}
		switch s.ID {
		case 14:
			if a.empoweredActor("a", "caster", attributes{}).base != 1 || a.empoweredActor("a", "other", attributes{}).base != 0 {
				t.Fatal("attack boost must be private")
			}
			a.tick += 3600 * second / 1000
			if a.empoweredActor("a", "caster", attributes{}).base != 0 {
				t.Fatal("expired strike")
			}
		case 17:
			if o.PetHP["caster"] != 33 {
				t.Fatal(o)
			}
		case 18:
			a.protect("a", "caster", "pet_shell", 8, 20, 0)
			if a.reduce("a", "caster", 100) != 60 || a.reduce("a", "other", 100) != 100 {
				t.Fatal("shield")
			}
			a.tick += 5 * second
			if a.reduce("a", "caster", 100) != 80 {
				t.Fatal("weaker shield lost")
			}
		case 15:
			if !m.Stunned || m.stunUntil != a.tick+2500*second/1000 || before != m.HP {
				t.Fatal(m)
			}
		case 16:
			if before <= m.HP || o.PetHP["caster"] != 20+before-m.HP || o.Gold != 0 || len(o.Items) > 0 {
				t.Fatal(o)
			}
		default:
			if before <= m.HP || len(o.PetHP) > 0 {
				t.Fatal(o)
			}
		}
		if !s.Enemy && before != m.HP {
			t.Fatal("ally spell damaged enemy")
		}
	}
}

func TestInnateAdmissionAndCooldown(t *testing.T) {
	a, p, ch := innateFixture(t, 0)
	m := &a.mobs[0]
	if Learn(&ch, "innate") != "INVALID_SKILL" || PetSkillEnabled("innate", 1) {
		t.Fatal("manual talent cannot be purchased or auto cast")
	}
	reject := func(id, target, code string) {
		t.Helper()
		before, pet := a.Clone(), ch.Assets.Pets[0]
		if got := a.Cast(&ch, p, "innate", target, id); got != code || ch.Assets.Pets[0] != pet || !reflect.DeepEqual(before, a) {
			t.Fatal(got, code, ch)
		}
	}
	reject("unknown", m.ID, "INVALID_PET")
	reject("caster", "", "INVALID_TARGET")
	p.Team[0].Cell = maps.Cell{0, 0}
	reject("caster", m.ID, "INVALID_TARGET")
	p.Team[0].Cell = p.Hero.Cell
	v := &ch.Assets.Pets[0]
	v.Place = "pocket"
	reject("caster", m.ID, "INVALID_PET")
	v.Place = "team"
	v.HP = 0
	reject("caster", m.ID, "INVALID_PET")
	v.HP = 20
	v.MP = 9
	reject("caster", m.ID, "INSUFFICIENT_MP")
	v.MP = 24
	p.Team = append(p.Team, p.Team[0])
	p.Team[1].ID = "second"
	p.Team[1].Slot = 1
	ch.Assets.Pets = append(ch.Assets.Pets, p.Team[1].Pet)
	if code := a.Cast(&ch, p, "innate", m.ID, "caster"); code != "" {
		t.Fatal(code)
	}
	reject("second", m.ID, "CAST_BUSY")
	before := m.HP
	p.Team[0].ID = "replacement"
	if o := a.Step([]Player{p}); len(o) != 1 || o[0].Effects[0].Kind != "interrupt" || m.HP != before {
		t.Fatal(o)
	}
	p.Team[0].ID = "caster"
	reject("caster", m.ID, "SKILL_COOLDOWN")
	if code := a.Cast(&ch, p, "innate", m.ID, "second"); code != "" {
		t.Fatal(code)
	}
	cd := a.Skills(ch.Hero, ch.Assets)["innate_ms"].(map[string]int)
	if cd["caster"] != 4950 || cd["second"] != 5000 || ch.Assets.Pets[1].MP != 19 {
		t.Fatal(cd, ch)
	}
}

func TestInnateKillAndAbsorb(t *testing.T) {
	a, p, ch := innateFixture(t, 4)
	m := &a.mobs[0]
	m.HP = 1
	if code := a.Cast(&ch, p, "innate", m.ID, "caster"); code != "" {
		t.Fatal(code)
	}
	copy := a.Clone()
	o := castStep(t, a, p)
	if !reflect.DeepEqual(o, castStep(t, copy, p)) || o.PetHP["caster"] != 21 || o.Kill != m.ID || o.Gold != 10 || o.XP != 2 || !o.Stop {
		t.Fatal(o)
	}
}
