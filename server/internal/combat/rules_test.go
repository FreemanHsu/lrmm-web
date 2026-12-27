package combat

import (
	"math"
	"math/rand/v2"
	"slices"
	"testing"

	"lrmm/internal/store"
)

func TestDamage(t *testing.T) {
	a, b := attributes{power: 8, aim: 6, base: 5, spread: 3, race: 1}, attributes{aim: 4, race: 3}
	low := func(n int) int { return 0 }
	high := func(n int) int { return n - 1 }
	if d, c := strike(a, b, high); d != 0 || c {
		t.Fatal("miss")
	}
	if d, c := strike(a, b, low); d != 12 || !c {
		t.Fatal("critical", d, c)
	}
	if baseDamage(a, b, high) != 11 {
		t.Fatal("spread")
	}
	b.race = 2
	if d, _ := strike(a, b, low); d != 15 {
		t.Fatal("race", d)
	}
	b.armor = 10
	if d, _ := strike(a, b, low); d != 3 {
		t.Fatal("armor", d)
	}
	for diff, n := range map[int]int{-11: -4, -10: -4, -9: -3, -8: -3, -7: -2, -6: -2, -5: -1, -4: -1, -3: 0, 2: 0, 3: 1, 4: 1, 5: 2, 6: 2} {
		a.luck, b.luck = diff+20, 20
		if diceCount(diff) != n || baseDamage(a, b, high) != 11+2*n {
			t.Fatal(diff)
		}
	}
	if cooldown(5) != 21 || cooldown(6) != 20 || cooldown(100) != 7 {
		t.Fatal("speed")
	}
}

func verifyRate(t *testing.T, count, n int, p float64) {
	t.Helper()
	if math.Abs(float64(count)-float64(n)*p) > 3*math.Sqrt(float64(n)*p*(1-p)) {
		t.Fatalf("%d/%d deviates from %.4f", count, n, p)
	}
}

func TestRates(t *testing.T) {
	const n = 20000
	a, p := fixture(t)
	// Original v0.3 seeded sample. Expansion tables are tested over
	// every possible draw in TestHuntDropBoundaries.
	for _, m := range a.mobs[:len(spawns)] {
		r := rand.New(rand.NewPCG(uint64(m.Kind), 17))
		triggers := map[int]int{}
		empty := 0
		for range n {
			items := loot(m.drops, Standard, r)
			if len(items) == 0 {
				empty++
			}
			for _, item := range items {
				if item == 9999 {
					t.Fatal(item)
				}
				triggers[item]++
			}
		}
		if len(triggers) != len(m.drops) {
			t.Fatal(triggers)
		}
		for _, entry := range m.drops {
			verifyRate(t, triggers[entry.kind], n, float64(entry.percent)/100)
		}
		if len(m.drops) == 0 && empty != n {
			t.Fatal(m.Name)
		}
		if m.Kind == 197 {
			verifyRate(t, empty, n, .4)
		}
		if m.Kind != 2 && m.Kind != 197 {
			t.Logf("%s n=%d %v empty=%d", m.Name, n, triggers, empty)
			continue
		}
		var damage []int
		crits := 0
		for range n {
			d, c := strike(hero(p.Hero), enemy(&m), r.IntN)
			if d > 0 {
				damage = append(damage, d)
			}
			if c {
				crits++
			}
		}
		slices.Sort(damage)
		expected := map[int]float64{2: .92, 197: .86}[m.Kind]
		verifyRate(t, len(damage), n, expected)
		verifyRate(t, crits, len(damage), .08)
		t.Logf("%s n=%d %v empty=%d hit=%d crit=%d damage p10/50/90=%d/%d/%d interval=%dms", m.Name, n, triggers, empty, len(damage), crits, damage[len(damage)/10], damage[len(damage)/2], damage[len(damage)*9/10], cooldown(p.Hero.Stats.Dex)*50)
	}
}

func TestSolo(t *testing.T) {
	a, p := fixture(t)
	for _, k := range []int{2, 85, 197, 216} {
		for _, tpl := range store.Templates() {
			wins, ticks := 0, 0
			for trial := range 100 {
				sim := legacyArena(a.atlas, Standard, [32]byte{byte(trial)}, "trial")
				u := p
				u.Hero.Type, u.Hero.Stats = tpl.Type, tpl.Stats
				for _, m := range sim.mobs {
					if m.Kind == k {
						u.Hero.Map = m.zone
						u.Hero.Cell = m.home
						u.Hero.Cell[0] -= 3
						u.Target = m.ID
					}
				}
				for range 60 * second {
					result := sim.Step([]Player{u})
					if len(result) == 0 {
						continue
					}
					o := result[0]
					u.Hero.Stats.HP = o.HP
					if o.Kill != "" {
						wins++
						ticks += sim.tick
						break
					}
					if o.Dead {
						break
					}
					if o.Stop {
						t.Fatal(o)
					}
				}
			}
			t.Logf("%s vs %d wins %d/100 avg win %.2fs", tpl.Name, k, wins, float64(ticks)/float64(max(1, wins)*second))
			if k != 216 && wins < 75 {
				t.Errorf("%s vs %d too hard", tpl.Name, k)
			}
		}
	}
}

func TestClassic(t *testing.T) {
	a, p := fixture(t)
	a.rates = Classic
	a.mobs[0].HP = 1
	p.Target = a.mobs[0].ID
	got := a.Step([]Player{p})
	if len(got) != 1 || got[0].XP != 1 || got[0].Gold != 5 {
		t.Fatal(got)
	}
	const n = 20000
	// Original v0.3 seeded sample. Expansion tables are tested over
	// every possible draw in TestHuntDropBoundaries.
	for _, m := range a.mobs[:len(spawns)] {
		if len(m.drops) == 0 {
			continue
		}
		r := rand.New(rand.NewPCG(uint64(m.Kind), 41))
		count := map[int]int{}
		for range n {
			for _, item := range loot(m.drops, Classic, r) {
				count[item]++
			}
		}
		for _, d := range m.drops {
			verifyRate(t, count[d.kind], n, float64(d.percent)/200)
		}
		t.Logf("%s n=%d %v", m.Name, n, count)
	}
}
