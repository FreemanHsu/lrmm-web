package growth_test

import (
	"math/rand/v2"
	"slices"
	"strconv"
	"testing"

	"lrmm/internal/combat"
	"lrmm/internal/growth"
	"lrmm/internal/maps"
	"lrmm/internal/pets"
	"lrmm/internal/store"
	"lrmm/internal/world"
)

// Observed totals are from the original S6 calibration run. The individual
// windows below are inferred from balances, not a per-kill ledger replay.
func TestS6Calibration(t *testing.T) {
	for _, tc := range [][4]int{{1, 66583, 115, 1033}, {60, 48406, 115, 556}, {18, 48406, 100, 436}} {
		l, x := tc[0], tc[1]
		for l < 200 && x >= l*10 {
			x -= l * 10
			l++
		}
		if l != tc[2] || x != tc[3] {
			t.Fatal(tc, l, x)
		}
	}
	// Hold the S6 total fixed, spread it across 276 synthetic equal-sized
	// kills. This controls for encounter differences between pet counts.
	for n := 0; n <= 3; n++ {
		hero := store.Character{Level: 1, Experience: "0"}
		var progress, level [3]int
		for i := range n {
			level[i] = 1
		}
		for i := range 276 {
			xp := 66789 / 276
			if i < 66789%276 {
				xp++
			}
			h, p := growth.SplitXP(xp, n, i)
			combat.Gain(&hero, h)
			for j, v := range p {
				level[j], progress[j] = growth.Advance(level[j], progress[j], v, combat.NextXP)
			}
		}
		combat.Gain(&hero, 8600)
		t.Logf("pets=%d hero=Lv%d/%s pets=%v remainder=%v", n, hero.Level, hero.Experience, level[:n], progress[:n])
	}
}

// This exercises the actual game arena with production randomness. It
// reports estimates, never asserting a specific random win percentage.
func TestTemplateEncounters(t *testing.T) {
	atlas, err := maps.Load()
	if err != nil {
		t.Fatal(err)
	}
	entries, _, err := combat.Publication(atlas)
	if err != nil {
		t.Fatal(err)
	}
	i := slices.IndexFunc(entries, func(e combat.Encounter) bool { return e.Zone == "023" && e.Kind == 197 })
	if i < 0 {
		t.Fatal("missing published 023/197")
	}
	site := entries[i]
	const trials = 64
	for _, tpl := range store.Templates() {
		for n := 0; n <= 3; n++ {
			wins, ticks := 0, 0
			for range trials {
				a := combat.New(atlas)
				c := store.Character{ID: "hero", Level: 1, Experience: "0", Type: tpl.Type, Stats: tpl.Stats, Map: site.Zone, EntryLayer: site.Layer, Cell: site.Cell}
				u := combat.Player{Hero: c}
				for _, m := range a.Visible(c) {
					if m.Kind == 197 && m.Cell == site.Cell {
						u.Target = m.ID
						break
					}
				}
				if u.Target == "" || !a.CanAttack(c, u.Target) {
					t.Fatal("missing 197 fixture")
				}
				for i := range n {
					l := growth.EffectiveLevel(c.Level, 115)
					hp := 44 + 6*l
					u.Team = append(u.Team, combat.Companion{
						Pet:  store.Pet{ID: strconv.Itoa(i), Kind: 2, Place: "team", Slot: i, Level: l, HP: hp, MaxHP: hp},
						Race: pets.Race(2), Cell: c.Cell,
					})
				}
				for tick := 1; tick <= 60*world.TickRate; tick++ {
					out := a.Step([]combat.Player{u})
					if len(out) == 0 {
						continue
					}
					o := out[0]
					u.Hero.Stats.HP = o.HP
					for i, v := range u.Team {
						if hp, ok := o.PetHP[v.ID]; ok {
							u.Team[i].HP = hp
						}
					}
					if o.Kill != "" {
						wins++
						ticks += tick
						break
					}
					if o.Stop || o.Dead {
						break
					}
				}
			}
			if wins == 0 {
				t.Fatal(tpl.Name, n, "no victories")
			}
			t.Logf("%s pets=%d wins=%d/%d mean win=%.2fs", tpl.Name, n, wins, trials, float64(ticks)/float64(wins*world.TickRate))
		}
	}
}

func TestCoreRouteSensitivity(t *testing.T) {
	// Start with a free 2. Collect an 85 then a second 2 so the player
	// can field three and attempt the first mix without using the starter.
	r := rand.New(rand.NewPCG(701, 702))
	var kills []int
	for range 10000 {
		var a store.Assets
		count := 0
		for _, kind := range []int{85, 2} {
			for {
				count++
				if pets.Roll(&a, kind, r.IntN) {
					break
				}
				if count >= 30 {
					t.Fatal("missing novice pity")
				}
			}
		}
		kills = append(kills, count)
	}
	slices.Sort(kills)
	for _, route := range []struct {
		name                          string
		overhead, cycle, returnToTown int
	}{
		{"direct", 240, 12, 120}, {"exploratory", 900, 24, 600},
	} {
		for _, p := range []int{10, 50, 90} {
			k := kills[len(kills)*p/100]
			team := route.overhead + k*route.cycle
			t.Logf("%s P%d kills=%d trio=%ds first attempt=%ds", route.name, p, k, team, team+route.returnToTown)
		}
	}
}

func TestPartyHourlySensitivity(t *testing.T) {
	// Fixed density vs faster clearing. Count personal cores via the real
	// pity implementation, and model a separate 1% shared rare per kill.
	const hours = 100
	for _, faster := range []bool{false, true} {
		for n := 1; n <= 6; n++ {
			r := rand.New(rand.NewPCG(703, 704))
			accounts := make([]store.Assets, n)
			period := 10
			if faster {
				period = 5 + (5+n-1)/n
			}
			kills := hours * 3600 / period
			xp, gp, cores, rare := 0, 0, 0, 0
			for k := range kills {
				for i, s := range growth.SplitParty(48, 40, n, k) {
					xp += s.XP
					gp += s.GP
					if pets.Roll(&accounts[i], 197, r.IntN) {
						cores++
					}
				}
				if r.IntN(100) == 0 {
					rare++
				}
			}
			t.Logf("faster=%t n=%d kills/h=%.1f XP/h=%.1f GP/h=%.1f cores/h=%.2f shared rare/h=%.2f", faster, n, float64(kills)/hours, float64(xp)/hours, float64(gp)/hours, float64(cores)/hours, float64(rare)/hours)
		}
	}
}

// Compare feeding raw 025 XP to the allocator vs applying the novice
// base cap first. This models a caller policy, not a combat integration.
func TestCarrySensitivity(t *testing.T) {
	for _, n := range []int{2, 3, 6} {
		for _, base := range []int{480, 2} {
			c := store.Character{Level: 1, Experience: "0"}
			for k := 0; k < 7; k++ {
				share := growth.SplitParty(base, 80, n, k)[0]
				combat.Gain(&c, share.XP)
			}
			t.Logf("n=%d base=%d seven kills hero=Lv%d/%s", n, base, c.Level, c.Experience)
			if (base == 2 && c.Level != 1) || (base == 480 && c.Level < 5) {
				t.Fatal(n, base, c)
			}
		}
	}
}
