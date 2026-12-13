package combat

import (
	"encoding/json"
	"math/rand/v2"
	"os"
	"strconv"
	"testing"

	"lrmm/internal/growth"
	"lrmm/internal/store"
)

// Planning sample, not the published campaign or a recorded player run.
type routeIndex struct {
	Monsters []struct{ ID, Level, Race int }
	Stages   []struct {
		Min, Max   int
		Encounters []struct {
			Map         string
			Level, Kind int
			Boss        bool
		}
		Recipes [][2]int
	}
	Recipes []struct{ Main, Sub, Result int }
}

func routeSource(t *testing.T) routeIndex {
	t.Helper()
	b, err := os.ReadFile("../../content/inventory/index.json")
	if err != nil {
		t.Fatal(err)
	}
	var src routeIndex
	if err = json.Unmarshal(b, &src); err != nil || len(src.Stages) != 5 {
		t.Fatal(err)
	}
	return src
}

func routeHero(typ, level int, gear bool) store.Character {
	h := store.Character{Type: typ, Level: level, Stats: store.Templates()[typ].Stats}
	h.Stats.Str += level - 1
	h.Stats.Dex += level - 1
	h.Stats.Aim += level - 1
	if gear {
		h.Stats.Str += 4
		h.Stats.Dex += 5
		if level >= 10 {
			h.Stats.Aim += 3
			h.Stats.Luck += 2
		}
	}
	h.Stats.HP = MaxHP(h)
	h.Stats.MP = MaxMP(h)
	return h
}

// The simulator assumes all attackers are in range, the lead hero tanks and
// no player casts. Real hit rolls, armor, pet cap and swing delays are reused.
func routeFight(r *rand.Rand, h store.Character, petLevels []int, owners int, m Monster, boss bool) (ticks, loss int) {
	atk := []attributes{hero(h)}
	for i, l := range petLevels {
		atk = append(atk, ally(Companion{Pet: store.Pet{Level: growth.EffectiveLevel(h.Level, l)}, Race: i}))
	}
	foe := enemyStats(&m, boss)
	for tick := 0; tick < 300*second; tick++ {
		for range owners {
			for _, a := range atk {
				if tick%cooldown(a.dex) == 0 {
					d, _ := strike(a, foe, r.IntN)
					m.HP -= d
					if m.HP <= 0 {
						return tick + 1, loss
					}
				}
			}
		}
		if tick%(2*second) == second {
			d, _ := strike(foe, atk[0], r.IntN)
			loss += d
		}
	}
	return 0, loss
}

func routeMob(level, race int, boss bool) Monster {
	hp := 100 + 24*level
	xp, gp := PlannedXP(level), 15+level/5
	if boss {
		hp *= 8
		xp *= 4
		gp *= 4
	}
	return Monster{HP: hp, Level: level, spawn: &spawn{race: race, xp: xp, gold: gp}}
}

func TestRouteRewardLimits(t *testing.T) {
	for n := 21; n <= 200; n++ {
		for lv := 1; lv <= 200; lv++ {
			for _, mult := range []int{1, 4} {
				base := mult * PlannedXP(n)
				xp := RouteXP(base, n, lv, 2)
				if xp <= 0 || xp > 8*PlannedXP(lv) {
					t.Fatal(n, lv, mult, xp)
				}
				if lv == n && xp != 2*base {
					t.Fatal("same-level", lv, xp)
				}
				if lv <= 20 && xp > max(1, PlannedXP(lv)/5) {
					t.Fatal("boost", lv, xp)
				}
				for count := 1; count <= 6; count++ {
					shares := growth.SplitParty(xp, 100, count, 0)
					if len(shares) != count || shares[0].XP > xp {
						t.Fatal("party", n, lv, xp)
					}
				}
			}
		}
	}
}

func TestRouteForecast(t *testing.T) {
	src := routeSource(t)
	races, levels := map[int]int{}, map[int]int{}
	for _, r := range src.Monsters {
		races[r.ID] = r.Race
		levels[r.ID] = r.Level
	}
	recipes := map[[2]int]int{}
	for _, p := range src.Recipes {
		recipes[[2]int{p.Main, p.Sub}] = p.Result
	}
	// Reserve two revivals plus one expected fee at the lowest 80% success.
	var reserve int
	for _, stage := range src.Stages {
		for _, pair := range stage.Recipes {
			fee := max(200, 10*levels[recipes[pair]])
			if pair == [2]int{2, 85} {
				fee = 100
			}
			reserve += 60 + (fee*5+3)/4
		}
	}
	for typ := range 4 {
		for _, pets := range [][]int{nil, {1}, {1, 1, 1}, {115, 115, 115}} {
			r := rand.New(rand.NewPCG(uint64(typ+1), uint64(len(pets)+1)))
			actual := append([]int(nil), pets...)
			rem := make([]int, len(actual))
			h := store.Character{Level: 1, Experience: "0"}
			kills, ticks, potions, gp := 0, 0, 0, 0
			var segments [5]int
			for index, s := range src.Stages {
				for h.Level <= s.Max && h.Level < 200 {
					lv := h.Level
					hero := routeHero(typ, lv, true)
					var m Monster
					if lv <= 20 {
						for i := range spawns {
							v := &spawns[i]
							if v.level <= lv && v.level > m.Level && v.level <= 18 && v.zone != "057" {
								m = Monster{Level: v.level, HP: v.hp, spawn: v}
							}
						}
					} else {
						diff := 201
						for _, e := range s.Encounters {
							d := max(lv-e.Level, e.Level-lv)
							if !e.Boss && d < diff {
								diff = d
								m = routeMob(e.Level, races[e.Kind], false)
							}
						}
					}
					if m.Level == 0 || kills > 50000 {
						t.Fatal("stalled", lv, m.Level)
					}
					dt, loss := routeFight(r, hero, actual, 1, m, false)
					if dt == 0 || loss >= MaxHP(hero) {
						t.Fatal("unsafe fight", typ, lv, actual, loss)
					}
					ticks += dt
					potions += (loss + 59) / 60
					gp += 2 * m.gold
					xp := RouteXP(m.xp, m.Level, lv, 2)
					if m.zone == "003" && lv == 1 {
						xp = min(xp, 2)
					}
					if m.zone == "017" && lv <= 5 {
						xp = min(xp, 110)
					}
					var eligible []int
					for i, l := range actual {
						if l < 200 {
							eligible = append(eligible, i)
						}
					}
					owner, shares := growth.SplitXP(xp, len(eligible), kills)
					Gain(&h, owner)
					for j, i := range eligible {
						actual[i], rem[i] = growth.Advance(actual[i], rem[i], shares[j], NextXP)
					}
					if h.Level > lv+1 {
						t.Fatal("skipped", lv, h.Level)
					}
					kills++
					segments[index]++
				}
			}
			xp, err := strconv.ParseUint(h.Experience, 10, 64)
			net := gp - 20*potions - reserve - 2480
			if err != nil || h.Level != 200 || xp < store.CapXP || net <= 0 {
				t.Fatal("bad finish", h, net)
			}
			t.Logf("type=%d pets=%v→%v kills=%v total=%d combat_min=%.1f +5s_min=%.1f hp_bottles=%d GP=%d mix_reserve=%d net=%d", typ, pets, actual, segments, kills, float64(ticks)/second/60, float64(ticks+5*second*kills)/second/60, potions, gp, reserve, net)
		}
	}
}

func TestRouteBossSamples(t *testing.T) {
	r := rand.New(rand.NewPCG(19, 83))
	for _, lv := range []int{49, 65, 93, 150, 200} {
		for _, n := range []int{1, 3} {
			for _, gear := range []bool{false, true} {
				var total, damage, fatal int
				for typ := range 4 {
					h := routeHero(typ, lv, gear)
					for range 100 {
						d, loss := routeFight(r, h, []int{lv, lv, lv}, n, routeMob(lv, 2, true), true)
						if d == 0 {
							t.Fatal("timeout")
						}
						if loss >= MaxHP(h) {
							fatal++
						}
						total += d
						damage += loss
					}
				}
				if n == 3 && fatal != 0 {
					t.Fatal("party wipe", lv)
				}
				t.Logf("boss=%d owners=%d gear=%t seconds=%.2f mean_loss=%d lethal=%d/400", lv, n, gear, float64(total)/400/second, damage/400, fatal)
			}
		}
	}
}

// Budget stress test. HP, GP and elapsed time extrapolate raw swings only.
// A loss beyond max HP requires healing or a different build, not a real kill.
func TestRouteBuildSensitivity(t *testing.T) {
	for _, lv := range []int{21, 50, 100, 150, 200} {
		for _, build := range []string{"none", "strength", "dexterity", "accuracy", "luck", "balanced", "hybrid"} {
			for _, pets := range [][]int{nil, {lv, lv, lv}} {
				r := rand.New(rand.NewPCG(uint64(lv), 302))
				var elapsed, damage, potions, lethal int
				for typ := range 4 {
					h := routeHero(typ, lv, true)
					s := &h.Stats
					n := lv - 1
					s.Str -= n
					s.Aim -= n
					s.Dex -= n
					switch build {
					case "strength":
						s.Str += 3 * n
					case "dexterity":
						s.Dex += 3 * n
					case "accuracy":
						s.Aim += 3 * n
					case "luck":
						s.Luck += 3 * n
					case "balanced":
						s.Str += n
						s.Aim += n
						s.Dex += n
					case "hybrid":
						a := n / 2
						s.Str += 2 * n
						s.Aim += a
						s.Dex += n - a
					}
					for i := range 100 {
						dt, hp := routeFight(r, h, pets, 1, routeMob(lv, i%8, false), false)
						if dt == 0 || hp >= MaxHP(h) {
							lethal++
						}
						damage += hp
						elapsed += dt
						potions += (hp + 59) / 60
					}
				}
				if build == "balanced" && lethal > 0 {
					t.Fatal("balanced lethal", lv, lethal)
				}
				t.Logf("level=%d build=%s pets=%d seconds=%.1f loss=%d lethal=%d/400 bottles=%.2f gp_after=%.1f", lv, build, len(pets), float64(elapsed)/second/400, damage/400, lethal, float64(potions)/400, float64(2*(15+lv/5))-float64(potions)/20)
			}
		}
	}
}
