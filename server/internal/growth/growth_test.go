package growth_test

import (
	"math"
	"slices"
	"testing"

	"lrmm/internal/combat"
	"lrmm/internal/growth"
)

func TestEffectiveAndHistorical(t *testing.T) {
	for _, tc := range [][3]int{
		{1, 1, 1}, {1, 3, 3}, {1, 115, 3}, {20, 115, 22}, {21, 115, 23}, {115, 115, 115},
		{197, 200, 199}, {198, 200, 200}, {200, 200, 200}, {200, 1, 1}, {0, 1, 0}, {1, 0, 0},
	} {
		if got := growth.EffectiveLevel(tc[0], tc[1]); got != tc[2] {
			t.Fatal(tc, got)
		}
	}
	for _, p := range [][2]int{{115, 556}, {100, 436}, {115, 1033}, {200, 0}, {1, 0}} {
		l, x := growth.Advance(p[0], p[1], 0, combat.NextXP)
		if l != p[0] || x != p[1] {
			t.Fatal(p, l, x)
		}
	}
}

func TestProjectRoundTrip(t *testing.T) {
	for _, pair := range [][2]int{{734, 176}, {248, 62}, {1244, 62}, {418, 24}, {50, 50}} {
		raw, cap := pair[0], pair[1]
		for current := 0; current <= raw; current++ {
			before := growth.Project(current, raw, cap)
			if (before == 0) != (current == 0) || before > cap {
				t.Fatal(raw, cap, current, before)
			}
			for after := 0; after <= cap; after++ {
				stored := growth.Restore(current, raw, cap, after)
				if growth.Project(stored, raw, cap) != after || (before == after && stored != current) || (before > after && stored >= current) || (before < after && stored <= current) {
					t.Fatal(raw, cap, current, before, after, stored)
				}
			}
		}
	}
	if growth.Restore(8, 0, 0, 0) != 8 {
		t.Fatal("invalid projection changed an asset")
	}
}

func TestAllThresholds(t *testing.T) {
	total := 0
	for l := 1; l < 200; l++ {
		cost := growth.PetNextXP(l, combat.NextXP)
		if cost < 10*l {
			t.Fatal("historical XP invalid", l, cost)
		}
		total += cost
		level, xp := growth.Advance(l, 10*l-1, cost-10*l+1, combat.NextXP)
		if level != l+1 || xp != 0 {
			t.Fatal(l, level, xp)
		}
		level, xp = growth.Advance(1, 0, total-1, combat.NextXP)
		if level != l || xp != cost-1 {
			t.Fatal(l, level, xp, cost)
		}
		if slices.Contains([]int{1, 5, 10, 20, 50, 100, 150, 199}, l) {
			t.Logf("Lv%d → %d cost %d cumulative %d", l, l+1, cost, total)
		}
	}
	for _, l := range []int{-1, 0, 200, 201} {
		if growth.PetNextXP(l, combat.NextXP) != 0 {
			t.Fatal(l)
		}
	}
	for _, award := range []int{total, total + 1, math.MaxInt} {
		if l, x := growth.Advance(1, 0, award, combat.NextXP); l != 200 || x != 0 {
			t.Fatal(l, x)
		}
	}
	if l, x := growth.Advance(1, 10, math.MaxInt, combat.NextXP); l != 1 || x != 10 {
		t.Fatal("invalid progress mutated")
	}
}

func TestPartyAndPetConservation(t *testing.T) {
	for i, percent := range []int{100, 150, 195, 240, 275, 300} {
		count := i + 1
		for xp := 0; xp <= 501; xp++ {
			gp := 501 - xp
			totals := make([]growth.Share, count)
			for cursor := range count {
				shares := growth.SplitParty(xp, gp, count, cursor)
				if len(shares) != count {
					t.Fatal(shares)
				}
				var sum growth.Share
				for j, s := range shares {
					sum.XP += s.XP
					sum.GP += s.GP
					totals[j].XP += s.XP
					totals[j].GP += s.GP
					for n := 0; n <= 3; n++ {
						hero, pets := growth.SplitXP(s.XP, n, cursor)
						if len(pets) != n || (n == 0 && hero != s.XP) || (n > 0 && hero != s.XP-s.XP/4) {
							t.Fatal(s, n, hero, pets)
						}
						for _, pet := range pets {
							hero += pet
						}
						if hero != s.XP {
							t.Fatal(s, n, pets)
						}
					}
				}
				if sum.XP != xp*percent/100 || sum.GP != gp {
					t.Fatal(xp, gp, count, cursor, shares)
				}
			}
			for _, v := range totals {
				if v != totals[0] {
					t.Fatal(totals)
				}
			}
		}
	}
	for _, args := range [][4]int{{1, 1, 0, 0}, {1, 1, 7, 0}, {-1, 1, 1, 0}, {1, -1, 1, 0}, {1, 1, 1, -1}, {math.MaxInt, 0, 2, 0}} {
		if got := growth.SplitParty(args[0], args[1], args[2], args[3]); got != nil {
			t.Fatal(args, got)
		}
	}
	if got := growth.SplitParty(math.MaxInt, math.MaxInt, 1, math.MaxInt); len(got) != 1 || got[0].XP != math.MaxInt || got[0].GP != math.MaxInt {
		t.Fatal(got)
	}
	if h, p := growth.SplitXP(10, 4, 0); h != 0 || p != nil {
		t.Fatal(h, p)
	}
	for cursor := range 3 {
		h, p := growth.SplitXP(7, 3, cursor)
		if h != 6 || p[cursor] != 1 {
			t.Fatal(h, p)
		}
	}
}

func TestTrainingShares(t *testing.T) {
	for _, tc := range []struct{ kind, floor int }{{1, 2}, {208, 182}, {257, 119}, {29, 287}, {0, 0}} {
		if growth.Practice(tc.kind) != tc.floor {
			t.Fatal(tc)
		}
		for _, xp := range []int{0, 1, 3, 4, 8, 12, 251, 4096, math.MaxInt} {
			for count := 0; count <= 3; count++ {
				for cursor := range 6 {
					want, baseline := growth.SplitXP(xp, count, cursor)
					got, trained := growth.KillXP(tc.kind, xp, count, cursor)
					if got != want || len(trained) != count {
						t.Fatal(tc, xp, count, cursor, got, trained)
					}
					for i, part := range baseline {
						if xp > 0 {
							part = max(part, tc.floor)
						}
						if trained[i] != part {
							t.Fatal(tc, xp, trained, baseline)
						}
					}
				}
			}
		}
	}
}
