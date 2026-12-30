package pets

import (
	"lrmm/internal/combat"
	"lrmm/internal/growth"
	"lrmm/internal/store"
	"testing"
)

// Independently scan every reachable increment, including one maxed parent,
// so an off-by-one in the binary search cannot advertise a false milestone.
func TestTrainingMilestones(t *testing.T) {
	for pair, r := range recipes {
		if costs[pair] == 0 {
			continue
		}
		a, b := r.requiredLevels(pair)
		for _, lv := range [][2]int{{a, b}, {200, b}, {a, 200}, {200, 200}, {min(200, a+3), min(200, b+7)}} {
			main, sub := store.Pet{Kind: pair[0], Level: lv[0]}, store.Pet{Kind: pair[1], Level: lv[1]}
			h := growth.Inherit(main.Kind, sub.Kind, r.result, main.Level, sub.Level)
			v := preview{Level: h.Level, Kind: r.result, Heritage: h}
			got := trainingFor(main, sub, v)
			owner := got.OwnerRequired
			actual := combat.Innate(Race(v.Kind), v.Level)
			if growth.EffectiveLevel(owner, v.Level) != v.Level || growth.EffectiveLevel(owner-1, v.Level) == v.Level || got.Rank != actual.Level || got.MP != actual.MP {
				t.Fatal(pair, lv, got)
			}
			for path, want := range [][2]int{{got.NextLevel.Main, got.NextRank.Main}, {got.NextLevel.Sub, got.NextRank.Sub}, {got.NextLevel.Both, got.NextRank.Both}} {
				var first [2]int
				x, y := lv[0], lv[1]
				for i := 1; i < 200; i++ {
					if path != 1 {
						x = min(200, x+1)
					}
					if path != 0 {
						y = min(200, y+1)
					}
					z := growth.Inherit(main.Kind, sub.Kind, r.result, x, y).Level
					if first[0] == 0 && z > v.Level {
						first[0] = i
					}
					if first[1] == 0 && combat.Innate(Race(v.Kind), z).Level > actual.Level {
						first[1] = i
					}
				}
				if first != want {
					t.Fatal(pair, lv, path, want, first)
				}
			}
		}
	}
}

func TestTrainingAtOneParentCap(t *testing.T) {
	for _, tc := range []struct {
		main, sub, result, start, birth int
		mainCapped                      bool
	}{
		{330, 424, 297, 158, 196, false},
		{363, 418, 429, 154, 193, true},
	} {
		for i := 0; i < 4; i++ {
			x, y := tc.start+i, growth.MaxLevel
			if tc.mainCapped {
				x, y = y, x
			}
			main, sub := store.Pet{Kind: tc.main, Level: x}, store.Pet{Kind: tc.sub, Level: y}
			h := growth.Inherit(main.Kind, sub.Kind, tc.result, x, y)
			got := trainingFor(main, sub, preview{Level: h.Level, Kind: tc.result, Heritage: h})
			steps := 2 - i%2
			want := trainingSteps{Main: steps, Both: steps}
			if tc.mainCapped {
				want.Main, want.Sub = 0, steps
			}
			if h.Level != tc.birth+i/2 || h.Limit != tc.birth+2 || got.NextLevel != want {
				t.Fatal(tc, x, y, h, got)
			}
		}
	}
}

func TestYearBeastTrainingPreview(t *testing.T) {
	f := setup(t)
	f.Assets = store.Assets{Pets: []store.Pet{newborn(29, 0, 20, 0), newborn(208, 1, 16, 0)}}
	q := View(f.Atlas, f.Hero, f.Assets)["previews"].([]preview)[0]
	if q.Level != 29 || q.Training.OwnerRequired != 27 || q.Training.Rank != 2 || q.Training.MP != 10 || q.Training.NextMP != 16 ||
		q.Training.NextLevel.Main != 2 || q.Training.NextLevel.Both != 1 || q.Training.NextRank != q.Training.NextLevel {
		t.Fatal(q)
	}
}
