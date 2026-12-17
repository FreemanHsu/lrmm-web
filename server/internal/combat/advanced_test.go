package combat

import (
	"lrmm/internal/store"
	"reflect"
	"strconv"
	"testing"
)

func TestAdvancedSkills(t *testing.T) {
	a, p := fixture(t)
	if _, rows, err := Publication(a.atlas); err != nil || len(rows) != 30 {
		t.Fatal("extension")
	}
	seen := map[string]bool{}
	for template := range 4 {
		p.Hero.Type = template
		p.Hero.Level = 200
		p.Hero.Stats.MP = 1000
		p.Hero.Gold = "1000000"
		p.Team = []Companion{{Pet: store.Pet{ID: "p", Kind: 2, Level: 90, Place: "team", HP: 30, MaxHP: 100, MP: 90, MaxMP: 90}, Race: 4, Cell: p.Hero.Cell}}
		ch := learned(p)
		rows := a.Skills(p.Hero, ch.Assets)["rows"].([]map[string]any)
		if len(rows) != 21 || rows[8]["key"] != store.CareerKey(template) {
			t.Fatal(template, rows)
		}
		for _, row := range rows[9:] {
			key := row["key"].(string)
			seen[key] = true
			s, ok := knownSpell(key, template)
			if !ok || row["name"] != s.name || row["mp"] != s.mp {
				t.Fatal(row)
			}
			ch = learned(p)
			for rank := 1; rank <= 3; rank++ {
				before, _ := strconv.Atoi(ch.Hero.Gold)
				_, fee := training(key, template, rank-1)
				if code := Learn(&ch, key); code != "" || ch.Hero.Gold != strconv.Itoa(before-fee) || ch.Assets.Skills[key] != rank {
					t.Fatal(key, rank, code)
				}
			}
			if Learn(&ch, key) != "SKILL_MAX" {
				t.Fatal(key)
			}
			arena := a.Clone()
			m := &arena.mobs[0]
			m.HP, m.MaxHP, m.Level, m.victim = 5000, 10000, 80, p.Hero.ID
			m.Weakened = true
			target, other := "", ""
			if s.enemy {
				target = m.ID
			}
			if s.pet {
				other = "p"
			}
			if code := arena.Cast(&ch, p, key, target, other); code != "" {
				t.Fatal(key, code)
			}
			if s.pet && (ch.Assets.Pets[0].MP != 90-s.mp || ch.Hero.Stats.MP != 1000) || !s.pet && ch.Hero.Stats.MP != 1000-s.mp {
				t.Fatal(key, "payer")
			}
			x := arena.casts[p.Hero.ID]
			arena.tick = x.due
			o := Outcome{HP: p.Hero.Stats.HP}
			arena.resolve(p, x, &o, fixedRoll)
			if o.Message == "" || arena.Cast(&ch, p, key, target, other) != "SKILL_COOLDOWN" {
				t.Fatal(key, o)
			}
			if s.enemy && (arena.fights[m.ID] == nil || m.HP >= 5000 && key != "snare" && key != "silence") {
				t.Fatal(key, "hit")
			}
			switch key {
			case "tide", "rally":
				if o.HP <= p.Hero.Stats.HP || o.PetHP["p"] <= 30 {
					t.Fatal(key, o)
				}
			case "pet_mend":
				if o.PetHP["p"] != 60 {
					t.Fatal(o)
				}
			case "guard", "sanctuary", "barrier":
				if arena.reduce(p.Hero.ID, "", 100) >= 100 {
					t.Fatal(key)
				}
			case "pet_shell":
				if arena.reduce(p.Hero.ID, "p", 100) != 60 {
					t.Fatal(key)
				}
			case "frost_arrow", "snare":
				if m.rootUntil <= arena.tick || m.Stunned {
					t.Fatal(key)
				}
			case "palm_strike", "silence":
				if m.nextHit <= arena.tick {
					t.Fatal(key)
				}
			case "purge":
				if m.Weakened {
					t.Fatal(key)
				}
			}
		}
	}
	if len(seen) != 18 {
		t.Fatal(seen)
	}
}

func TestAdvancedWards(t *testing.T) {
	a, _ := fixture(t)
	a.protect("x", "", "guard", 5, 65, 0)
	a.protect("x", "", "barrier", 8, 0, 10)
	a.protect("x", "", "sanctuary", 6, 45, 0)
	b := a.Clone()
	if a.reduce("y", "", 100) != 100 || a.reduce("x", "pet", 100) != 100 || a.reduce("x", "", 100) != 25 || a.reduce("x", "", 100) != 45 || reflect.DeepEqual(a, b) || b.reduce("x", "", 100) != 25 {
		t.Fatal("ward clone or stack")
	}
	a.tick = 8 * second
	a.expire(nil)
	if len(a.wards) != 0 || a.reduce("x", "", 100) != 100 {
		t.Fatal("expiry")
	}
}
