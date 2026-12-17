package combat

import (
	"encoding/json"
	"math/rand/v2"
	"reflect"
	"slices"
	"strings"
	"testing"

	"lrmm/internal/maps"
	"lrmm/internal/store"
)

func partyFixture(t *testing.T) (*Arena, Player, Player) {
	t.Helper()
	a, p := fixture(t)
	p.Party, p.PartyVersion, p.Admission, p.Mode = "group-private", 2, "seat-a", "round"
	q := p
	q.Hero.ID, q.Admission = "b-private", "seat-b"
	return a, p, q
}

func TestContributionDeathAndRetry(t *testing.T) {
	a, p, q := partyFixture(t)
	m := &a.mobs[0]
	p.Team = []Companion{{Pet: store.Pet{ID: "pet-one", HP: 50, Level: 1}, Cell: p.Hero.Cell}}
	a.swings(p, m, &Outcome{}, fixedRoll)
	if len(a.fights[m.ID].latest) != 1 {
		t.Fatal("hero and pet counted separately")
	}
	p.Mode, q.Mode = "random", "random"
	p.PartyVersion, q.PartyVersion = 3, 3
	q.Target = m.ID
	m.HP = 1
	observer := p
	observer.Hero.ID, observer.Admission = "idle", "seat-idle"
	b := a.Clone()
	out := a.Step([]Player{q, p, observer})
	if len(out) != 1 || out[0].Kill != m.ID || out[0].ID != q.Hero.ID || out[0].Party != p.Party || out[0].Mode != "round" || out[0].PartyVersion != 3 || !slices.Equal(out[0].Eligible, []string{p.Hero.ID, q.Hero.ID}) {
		t.Fatal(out)
	}
	if !reflect.DeepEqual(out, b.Step([]Player{observer, p, q})) || !reflect.DeepEqual(a, b) {
		t.Fatal("retry or input order changed settlement")
	}
	if len(a.fights) != 0 {
		t.Fatal("dead encounter retained")
	}
	for _, o := range a.Step([]Player{p, q}) {
		if o.Kill != "" || len(o.Eligible) != 0 {
			t.Fatal("duplicate death", o)
		}
	}
	raw, err := json.Marshal([]any{a.Visible(observer.Hero), p, out[0].Message})
	if err != nil || strings.Contains(string(raw), "private") || strings.Contains(string(raw), "seat-") {
		t.Fatal(string(raw), err)
	}
	raw, err = json.Marshal(out[0])
	if err != nil || strings.Contains(string(raw), "Eligible") || strings.Contains(string(raw), "group-private") {
		t.Fatal(string(raw), err)
	}
}

func TestContributionEligibilityAndLowestLevel(t *testing.T) {
	a, p, q := partyFixture(t)
	m := &a.mobs[9] // starter cap on 017
	p.Hero.Map, p.Hero.Cell, p.Hero.Level = m.zone, m.Cell, 1
	q.Hero.Map, q.Hero.Cell, q.Hero.Level = m.zone, m.Cell, 10
	a.credit(m, p)
	a.tick = 10 * second
	for _, tc := range []struct {
		name   string
		change func(*Player)
		ok     bool
	}{
		{"inclusive boundary", func(x *Player) { x.Hero.Cell[0] += 16; x.Hero.Cell[1] += 16 }, true},
		{"out of range", func(x *Player) { x.Hero.Cell[1] -= 17 }, false},
		{"other map", func(x *Player) { x.Hero.Map = "003" }, false},
		{"rest", func(x *Player) { x.Rest = true }, false},
		{"paused", func(x *Player) { x.Paused = true }, false},
		{"dead", func(x *Player) { x.Hero.Stats.HP = 0 }, false},
		{"left", func(x *Player) { x.Party = ""; x.Admission = "" }, false},
		{"rejoined", func(x *Player) { x.Admission = "new-seat" }, false},
		{"missing admission", func(x *Player) { x.Admission = "" }, false},
		{"inconsistent version", func(x *Player) { x.PartyVersion++ }, false},
		{"new party", func(x *Player) { x.Party = "other" }, false},
	} {
		t.Run(tc.name, func(t *testing.T) {
			b := a.Clone()
			v := p
			tc.change(&v)
			b.credit(m, q)
			var o Outcome
			b.settle(m, q, []Player{v, q}, &o, rand.New(&b.stream))
			if slices.Contains(o.Eligible, p.Hero.ID) != tc.ok || !slices.Contains(o.Eligible, q.Hero.ID) || o.Gold != 36 || tc.ok && o.XP != 2 || !tc.ok && o.XP != 6 {
				t.Fatal(o)
			}
		})
	}
	for _, offline := range []bool{true, false} {
		b := a.Clone()
		players := []Player{q}
		if !offline {
			b.tick++
			players = []Player{p, q}
		}
		b.credit(m, q)
		var o Outcome
		b.settle(m, q, players, &o, rand.New(&b.stream))
		if !slices.Equal(o.Eligible, []string{q.Hero.ID}) {
			t.Fatal(offline, o)
		}
	}
}

func TestContributionPerMonsterSkillAndHeal(t *testing.T) {
	for _, tc := range []struct {
		key    string
		roll   func(int) int
		credit bool
	}{
		{"stun", fixedRoll, true}, {"weaken", fixedRoll, true}, {"fireball", fixedRoll, true},
		{"stun", func(int) int { return 0 }, false}, {"weaken", func(n int) int { return n - 1 }, false},
		{"nova", fixedRoll, true}, {"bite", fixedRoll, true},
	} {
		a, p, _ := partyFixture(t)
		m, side, empty := &a.mobs[0], &a.mobs[1], &a.mobs[2]
		side.Cell, empty.Cell, empty.HP = m.Cell, m.Cell, 1
		spell, _ := lookupSpell(tc.key)
		x := cast{spell: spell, rank: 1, target: m.ID, origin: p.Hero.Cell, zone: p.Hero.Map}
		if tc.key == "bite" {
			x.petID = "pet"
			p.Team = []Companion{{Pet: store.Pet{ID: "pet", Level: 1, HP: 5}, Cell: p.Hero.Cell}}
		}
		a.resolve(p, x, &Outcome{}, tc.roll)
		if (a.fights[m.ID] != nil) != tc.credit || (a.fights[side.ID] != nil) != (tc.key == "nova") || a.fights[empty.ID] != nil {
			t.Fatal(tc.key, a.fights)
		}
	}
	a, p, q := partyFixture(t)
	m, petMob, other := &a.mobs[0], &a.mobs[1], &a.mobs[2]
	a.swings(p, m, &Outcome{}, func(n int) int { return n - 1 })
	if len(a.fights) != 0 {
		t.Fatal("miss earned credit")
	}
	a.alert(m, p.Hero.ID, "", 7)
	a.alert(petMob, p.Hero.ID, "pet", 7)
	a.alert(other, q.Hero.ID, "", 7)
	p.Team = []Companion{{Pet: store.Pet{ID: "pet", HP: 50, MaxHP: 50}, Cell: p.Hero.Cell}}
	chorus := cast{spell: spells[3], rank: 1}
	a.heal(p, chorus, &Outcome{HP: 100})
	if len(a.fights) != 0 {
		t.Fatal("overheal earned credit")
	}
	a.heal(p, chorus, &Outcome{HP: 90})
	if a.fights[m.ID] == nil || len(a.fights) != 1 {
		t.Fatal("hero heal unrelated credit", a.fights)
	}
	p.Team[0].HP = 40
	a.heal(p, chorus, &Outcome{HP: 100})
	if a.fights[petMob.ID] == nil || len(a.fights) != 2 {
		t.Fatal("pet heal unrelated credit", a.fights)
	}
	a.credit(petMob, q)
	var o Outcome
	a.settle(petMob, q, []Player{p, q}, &o, rand.New(&a.stream))
	if len(o.Eligible) != 2 {
		t.Fatal(o)
	}
}

func TestContributionCloneResetAndPartySwitch(t *testing.T) {
	a, p, q := partyFixture(t)
	m := &a.mobs[0]
	a.credit(m, p)
	b := a.Clone()
	q.Party, q.Admission, q.Mode = "other", "other-seat", "random"
	b.credit(m, q)
	if len(a.fights[m.ID].latest) != 1 || len(a.fights[m.ID].modes) != 1 {
		t.Fatal("mutable fight shared after clone")
	}
	var o Outcome
	b.settle(m, q, []Player{p, q}, &o, rand.New(&b.stream))
	if o.Party != "other" || o.Mode != "random" || !slices.Equal(o.Eligible, []string{q.Hero.ID}) {
		t.Fatal(o)
	}
	m.State, m.nextMove, m.Cell = "return", 0, m.home
	a.Step(nil)
	if len(a.fights) != 0 {
		t.Fatal("returned monster retained previous credit")
	}
	p.Solo = "pet"
	p.Team = []Companion{{Pet: store.Pet{ID: "pet", HP: 10, Level: 1}, Cell: m.Cell}}
	a.swings(p, m, &Outcome{}, fixedRoll)
	if a.fights[m.ID] == nil {
		t.Fatal("solo pet damage missing")
	}
	p.Hero.Cell = maps.Cell{0, 0}
	o = Outcome{}
	a.settle(m, p, []Player{p}, &o, rand.New(&a.stream))
	if len(o.Eligible) > 0 || o.XP != 0 || o.Gold != 0 {
		t.Fatal("distant owner credited", o)
	}
	m.HP = 1
	p.Target = m.ID
	out := a.Step([]Player{p})
	if len(out) != 1 || !out[0].Stop || out[0].Kill != "" || m.HP != 1 {
		t.Fatal("remote solo attack", out)
	}
	p.Team[0].Place, p.Team[0].MP = "team", 10
	ch := learned(p, "bite")
	if code := a.Cast(&ch, p, "bite", m.ID, "pet"); code != "INVALID_TARGET" {
		t.Fatal("remote bite", code)
	}
}

func TestContributionConcurrentDeaths(t *testing.T) {
	a, p, q := partyFixture(t)
	m, n := &a.mobs[0], &a.mobs[1]
	p.Target, q.Target = m.ID, n.ID
	m.HP, n.HP = 1, 1
	a.credit(m, q)
	a.credit(n, p)
	out := a.Step([]Player{q, p})
	if len(out) != 2 || out[0].Kill != m.ID || out[1].Kill != n.ID || len(out[0].Eligible) != 2 || len(out[1].Eligible) != 2 {
		t.Fatal(out)
	}
	out[0].Eligible[0] = "changed"
	if out[1].Eligible[0] != p.Hero.ID {
		t.Fatal("aliased death results")
	}
	b, solo := fixture(t)
	b.mobs[0].HP = 1
	solo.Target = b.mobs[0].ID
	only := b.Step([]Player{solo})
	if len(only) != 1 || only[0].Mode != "round" || !slices.Equal(only[0].Eligible, []string{solo.Hero.ID}) {
		t.Fatal(only)
	}
}

func TestContributionIndependentQuestRolls(t *testing.T) {
	a, p, q := partyFixture(t)
	m := &a.mobs[7] // 357 material and 5917 shared equipment
	p.Hero.Map, p.Hero.Cell = m.zone, m.Cell
	q.Hero.Map, q.Hero.Cell = m.zone, m.Cell
	r := rand.New(rand.NewPCG(7, 13))
	legacy := rand.New(rand.NewPCG(7, 13))
	for range 200 {
		a.credit(m, p)
		var o Outcome
		a.settle(m, p, []Player{p}, &o, r)
		old := loot(m.drops, a.rates, legacy)
		if !slices.Equal(old, append(o.Personal[p.Hero.ID], o.Items...)) {
			t.Fatal("solo roll changed", old, o)
		}
	}
	different := 0
	for range 200 {
		a.credit(m, p)
		a.credit(m, q)
		var o Outcome
		a.settle(m, q, []Player{p, q}, &o, r)
		if len(o.Items) > 1 || slices.Contains(o.Items, 357) || slices.Contains(o.Personal[p.Hero.ID], 5917) || slices.Contains(o.Personal[q.Hero.ID], 5917) {
			t.Fatal("shared and personal mixed", o)
		}
		if !slices.Equal(o.Personal[p.Hero.ID], o.Personal[q.Hero.ID]) {
			different++
		}
	}
	if different < 50 || different > 150 {
		t.Fatal("coupled quest rolls", different)
	}
}

func TestOrdinaryPaceAfterCaps(t *testing.T) {
	a, p, q := partyFixture(t)
	m := &a.mobs[9] // 017: authored 100, default rate 2
	for _, tc := range []struct{ lowest, want int }{{1, 2}, {2, 12}, {3, 26}, {4, 8}, {5, 8}, {6, 8}, {9, 8}, {10, 6}, {11, 5}, {14, 2}, {15, 1}, {20, 1}, {21, 1}, {50, 1}, {51, 1}, {100, 1}, {101, 1}, {200, 1}} {
		p.Hero.Map, p.Hero.Cell, p.Hero.Level = m.zone, m.home, tc.lowest
		q.Hero.Map, q.Hero.Cell, q.Hero.Level = m.zone, m.home, 200
		a.credit(m, p)
		a.credit(m, q)
		var o Outcome
		a.settle(m, q, []Player{p, q}, &o, rand.New(&a.stream))
		if len(o.Eligible) != 2 || o.XP != tc.want || o.Gold != 36 || !slices.Equal(o.MaterialRolls, []int{178}) {
			t.Fatal(tc, o)
		}
	}
}

func TestFirstStrikeRotation(t *testing.T) {
	a, p, _ := partyFixture(t)
	m := &a.mobs[0]
	players := make([]Player, 7)
	for i := range players {
		players[i] = p
		players[i].Hero.ID = string(rune('a' + i))
		players[i].Admission = players[i].Hero.ID
	}
	for n := range 18 {
		if n > 0 {
			*m = a.rebirth(*m)
		}
		for i := 1; i <= 6; i++ {
			players[i].Target = m.ID
		}
		players[0].Target = ""
		order := a.swingOrder(players)
		if n%6 == 0 && order == nil {
			continue
		}
		if order[0] != 0 {
			t.Fatal(order)
		}
		for i := 1; i <= 6; i++ {
			if order[i] != 1+(i-1+n)%6 {
				t.Fatal(n, order)
			}
		}
		if !slices.Equal(a.Clone().swingOrder(players), order) {
			t.Fatal("retry changed rotation")
		}
	}
}
