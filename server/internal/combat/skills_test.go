package combat

import (
	"reflect"
	"strings"
	"testing"

	"lrmm/internal/maps"
	"lrmm/internal/store"
)

func learned(p Player, keys ...string) store.Change {
	ch := store.Change{Hero: p.Hero}
	ch.Assets.Skills = map[string]int{}
	for _, key := range keys {
		ch.Assets.Skills[key] = 1
	}
	for _, v := range p.Team {
		ch.Assets.Pets = append(ch.Assets.Pets, v.Pet)
	}
	return ch
}

func TestStudyAndPreview(t *testing.T) {
	a, p := fixture(t)
	ch := store.Change{Hero: p.Hero}
	check := func(key, code string) {
		t.Helper()
		before := a.Skills(ch.Hero, ch.Assets)
		gold := ch.Hero.Gold
		if got := Learn(&ch, key); got != code {
			t.Fatal(key, got, code)
		}
		if code != "" && (gold != ch.Hero.Gold || !reflect.DeepEqual(before, a.Skills(ch.Hero, ch.Assets))) {
			t.Fatal("charged for rejection")
		}
	}
	ch.Hero.Gold = "9"
	check("unknown", "INVALID_SKILL")
	check("fireball", "INSUFFICIENT_GOLD")
	ch.Hero.Gold = "1000"
	check("fireball", "")
	check("fireball", "LEVEL_LOW")
	check("heal", "")
	check("bite", "NO_SKILL_POINTS")
	ch.Hero.Level = 4
	for _, s := range spells[2:] {
		check(s.key, "")
	}
	if ch.Hero.Gold != "920" || a.Skills(ch.Hero, ch.Assets)["points"] != 0 {
		t.Fatal(ch)
	}
	ch.Hero.Level = 12
	for _, s := range spells {
		check(s.key, "")
		check(s.key, "")
		check(s.key, "SKILL_MAX")
	}
	state := a.Skills(ch.Hero, ch.Assets)
	if state["points"] != 0 || ch.Hero.Gold != "520" || ch.Op.Result == "" {
		t.Fatal(state, ch)
	}
	for _, row := range state["rows"].([]map[string]any) {
		if _, advanced := advancedSpell(row["key"].(string), ch.Hero.Type); advanced || row["key"] == store.CareerKey(ch.Hero.Type) {
			continue
		}
		if row["level"] != maxRank || row["cost"] != 0 {
			t.Fatal(row)
		}
	}
}

func TestFireballAdmissionAndInterrupt(t *testing.T) {
	a, p := fixture(t)
	ch := learned(p, "fireball", "heal")
	target := a.mobs[0].ID
	reject := func(key, id, code string) {
		t.Helper()
		prev := a.Clone()
		before := ch.Hero
		if got := a.Cast(&ch, p, key, id, ""); got != code || before != ch.Hero || !reflect.DeepEqual(prev, a) {
			t.Fatal(got, code, ch)
		}
	}
	reject("unknown", target, "INVALID_SKILL")
	reject("nova", target, "SKILL_UNLEARNED")
	reject("heal", target, "INVALID_TARGET")
	reject("fireball", p.Hero.ID, "INVALID_TARGET")
	ch.Hero.Stats.MP = 14
	reject("fireball", target, "INSUFFICIENT_MP")
	ch.Hero.Stats.MP = 50
	ch.Hero.Cell = maps.Cell{18, 182}
	reject("fireball", target, "INVALID_TARGET")
	// Find a legal ray on the exact 8-cell perimeter.
	m := a.mobs[0]
	for dx := -8; dx <= 8; dx++ {
		for dy := -8; dy <= 8; dy++ {
			c := maps.Cell{m.Cell[0] + dx, m.Cell[1] + dy}
			if distance(c, m.Cell) == 8 && a.line(m.zone, c, m.Cell) {
				ch.Hero.Cell = c
			}
		}
	}
	if code := a.Cast(&ch, p, "fireball", target, ""); code != "" || ch.Hero.Stats.MP != 35 {
		t.Fatal(code, ch)
	}
	state := a.Skills(ch.Hero, ch.Assets)
	first := state["rows"].([]map[string]any)[0]
	if state["casting"] != "fireball" || state["cast_ms"] != 600 || first["range"] != 8 || first["remaining_ms"] != 5500 {
		t.Fatal(state)
	}
	reject("heal", "", "CAST_BUSY")
	b := a.Clone()
	if !a.Interrupt(p.Hero.ID) || a.Interrupt(p.Hero.ID) || len(b.casts) != 1 {
		t.Fatal("cast checkpoint")
	}
	for range 109 {
		a.Step([]Player{p})
	}
	reject("fireball", target, "SKILL_COOLDOWN")
	a.Step([]Player{p})
	ch.Hero.Cell = p.Hero.Cell
	if code := a.Cast(&ch, p, "fireball", target, ""); code != "" || ch.Hero.Stats.MP != 20 {
		t.Fatal(code, ch)
	}
	p.Hero.Cell[0]++
	if out := a.Step([]Player{p}); len(out) != 1 || !strings.Contains(out[0].Message, "中断") || len(a.casts) != 0 {
		t.Fatal(out)
	}
	b.Step(nil)
	if len(b.casts) != 0 || len(b.cooldowns) != 1 {
		t.Fatal("offline cast")
	}
}

func castStep(t *testing.T, a *Arena, p Player) Outcome {
	t.Helper()
	for i := 1; i <= castTicks; i++ {
		out := a.Step([]Player{p})
		if i < castTicks && len(out) > 0 {
			t.Fatal("before completion", out)
		}
		if i == castTicks && len(out) == 1 {
			return out[0]
		}
	}
	t.Fatal("no cast result")
	return Outcome{}
}

func TestSkillKillAndRetry(t *testing.T) {
	a, p := fixture(t)
	m := &a.mobs[0]
	m.HP = 1
	p.Target = m.ID
	ch := learned(p, "fireball")
	if code := a.Cast(&ch, p, "fireball", m.ID, ""); code != "" {
		t.Fatal(code)
	}
	p.Hero = ch.Hero
	b := a.Clone()
	o := castStep(t, a, p)
	if !reflect.DeepEqual(o, castStep(t, b, p)) || !reflect.DeepEqual(a, b) || o.Kill != m.ID || o.Gold != 10 || o.XP != 2 || o.MP != 35 || !o.Stop {
		t.Fatal(o)
	}
	if got := a.Step([]Player{p}); len(got) != 1 || got[0].Kill != "" {
		t.Fatal(got)
	}
}

func TestHealingAndFocus(t *testing.T) {
	a, p := fixture(t)
	p.Hero.Stats.HP = 67
	for i, id := range []string{"well", "far", "dead"} {
		p.Team = append(p.Team, Companion{Pet: store.Pet{ID: id, Slot: i, HP: 40, MaxHP: 50, Place: "team"}, Cell: p.Hero.Cell})
	}
	p.Team[1].Cell[0] += 6
	p.Team[2].HP = 0
	for _, key := range []string{"heal", "chorus", "focus"} {
		ch := learned(p, key)
		if code := a.Cast(&ch, p, key, "", ""); code != "" {
			t.Fatal(code)
		}
		o := castStep(t, a, p)
		switch key {
		case "heal":
			if o.HP != 97 || len(o.PetHP) > 0 {
				t.Fatal(o)
			}
		case "chorus":
			if o.HP != 87 || !reflect.DeepEqual(o.PetHP, map[string]int{"well": 50}) {
				t.Fatal(o)
			}
		case "focus":
			if a.empowered(p.Hero.ID, attributes{}).base != 3 || a.empowered("other", attributes{}).base != 0 {
				t.Fatal(o)
			}
			for range 10*second - 1 {
				a.Step([]Player{p})
			}
			if a.Skills(p.Hero, ch.Assets)["buff_seconds"] != 1 {
				t.Fatal("ended early")
			}
			a.Step([]Player{p})
			if a.empowered(p.Hero.ID, attributes{}).base != 0 {
				t.Fatal("permanent buff")
			}
		}
	}
}

func fixedRoll(n int) int { return n / 2 }

func TestAreaResistAndStatus(t *testing.T) {
	a, p := fixture(t)
	m, side, far := &a.mobs[0], &a.mobs[1], &a.mobs[2]
	side.Cell = m.Cell
	side.HP = 2
	far.Cell = maps.Cell{35, 182}
	for _, tc := range []struct {
		word string
		roll func(int) int
	}{
		{"落空", func(n int) int { return n - 1 }},
		{"抵挡", func(n int) int { return 0 }},
	} {
		var o Outcome
		a.impact(cast{spell: spells[0], rank: 1}, hero(p.Hero), m, &o, tc.roll, false)
		if m.HP != m.MaxHP || !strings.Contains(o.Message, tc.word) {
			t.Fatal(o)
		}
	}
	var o Outcome
	a.resolve(p, cast{spell: spells[2], rank: 1, target: m.ID, origin: p.Hero.Cell, zone: p.Hero.Map}, &o, fixedRoll)
	if m.HP == m.MaxHP || side.HP != 1 || side.victim != p.Hero.ID || far.HP != far.MaxHP {
		t.Fatal(o, m, side, far)
	}
	before := enemy(m)
	a.impact(cast{spell: spells[5], rank: 1}, hero(p.Hero), m, &o, fixedRoll, false)
	a.impact(cast{spell: spells[6], rank: 1}, hero(p.Hero), m, &o, fixedRoll, false)
	if !m.Weakened || !m.Stunned || enemy(m).base != before.base-2 {
		t.Fatal(m, o)
	}
	a.alert(m, p.Hero.ID, "", 7)
	for range 2*second - 1 {
		a.Step([]Player{p})
	}
	if m.Cell != m.home || !m.Stunned {
		t.Fatal(m)
	}
	a.Step([]Player{p})
	if m.Stunned || m.Cell == m.home {
		t.Fatal(m)
	}
	for range 6 * second {
		a.Step([]Player{p})
	}
	if m.Weakened || enemy(m) != before {
		t.Fatal(m)
	}
}

func TestPetCast(t *testing.T) {
	a, p := fixture(t)
	p.Team = []Companion{{Pet: store.Pet{ID: "pet", Level: 1, Place: "team", HP: 40, MP: 10}, Cell: p.Hero.Cell}}
	ch := learned(p, "bite")
	target := a.mobs[0].ID
	for _, id := range []string{"", "other"} {
		if code := a.Cast(&ch, p, "bite", target, id); code != "INVALID_PET" {
			t.Fatal(code)
		}
	}
	ch.Assets.Pets[0].MP = 3
	if code := a.Cast(&ch, p, "bite", target, "pet"); code != "INSUFFICIENT_MP" {
		t.Fatal(code)
	}
	ch.Assets.Pets[0].MP = 10
	if code := a.Cast(&ch, p, "bite", target, "pet"); code != "" || ch.Assets.Pets[0].MP != 6 || ch.Hero.Stats.MP != 50 {
		t.Fatal(code, ch)
	}
	b := a.Clone()
	o := castStep(t, a, p)
	if a.mobs[0].victimPet != "pet" || a.mobs[0].HP >= a.mobs[0].MaxHP {
		t.Fatal(o)
	}
	p.Team = nil
	if out := b.Step([]Player{p}); len(out) != 1 || !strings.Contains(out[0].Message, "中断") || b.mobs[0].victim != "" {
		t.Fatal(out)
	}
}

func TestCastOutcomesCostAndRangeRecheck(t *testing.T) {
	base, p := fixture(t)
	seen := map[string]bool{}
	for i := 0; i < 200 && len(seen) < 3; i++ {
		a := base.Clone()
		base.stream.Uint64()
		ch := learned(p, "fireball")
		m := &a.mobs[0]
		if code := a.Cast(&ch, p, "fireball", m.ID, ""); code != "" {
			t.Fatal(code)
		}
		payer := Player{Hero: ch.Hero}
		o := castStep(t, a, payer)
		if o.MP != 35 || a.Cast(&ch, payer, "fireball", m.ID, "") != "SKILL_COOLDOWN" || ch.Hero.Stats.MP != 35 {
			t.Fatal(o, ch)
		}
		switch {
		case m.HP < m.MaxHP:
			seen["hit"] = true
		case strings.Contains(o.Message, "抵挡"):
			seen["resist"] = true
		case strings.Contains(o.Message, "落空"):
			seen["miss"] = true
		default:
			t.Fatal(o)
		}
	}
	if len(seen) != 3 {
		t.Fatal(seen)
	}
	ch := learned(p, "fireball")
	m := &base.mobs[0]
	if code := base.Cast(&ch, p, "fireball", m.ID, ""); code != "" {
		t.Fatal(code)
	}
	m.Cell[0] += 10
	o := castStep(t, base, Player{Hero: ch.Hero})
	if o.MP != 35 || m.HP != m.MaxHP || !strings.Contains(o.Message, "中断") || m.victim != "" {
		t.Fatal(o, m)
	}
}

func TestPatrolDoesNotChangeCombatStream(t *testing.T) {
	a, p := fixture(t)
	b := a.Clone()
	b.mobs = b.mobs[:1]
	for range 5 * second {
		a.Step(nil)
		b.Step(nil)
	}
	if !reflect.DeepEqual(a.stream, b.stream) {
		t.Fatal("unused zones perturbed spell RNG")
	}
	p.Target = a.mobs[0].ID
	if !reflect.DeepEqual(a.Step([]Player{p}), b.Step([]Player{p})) {
		t.Fatal("different combat result")
	}
}
