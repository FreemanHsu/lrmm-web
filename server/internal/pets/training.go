package pets

import (
	"sort"

	"lrmm/internal/combat"
	"lrmm/internal/growth"
	"lrmm/internal/store"
)

type trainingSteps struct {
	Main int `json:"main"`
	Sub  int `json:"sub"`
	Both int `json:"both"`
}

type trainingGuide struct {
	OwnerRequired int           `json:"owner_required"`
	Rank          int           `json:"rank"`
	MP            int           `json:"mp"`
	NextMP        int           `json:"next_mp"`
	NextLevel     trainingSteps `json:"next_level"`
	NextRank      trainingSteps `json:"next_rank"`
}

// The projection is private to an already discovered pair. Never roll an
// individual or use owner-capped levels to estimate a birth. Zero steps
// means the target cannot be reached along that training path.
func trainingFor(main, sub store.Pet, v preview) trainingGuide {
	skill := combat.Innate(Race(v.Kind), v.Level)
	result := trainingGuide{
		OwnerRequired: growth.OwnerRequired(v.Level),
		Rank:          skill.Level, MP: skill.MP,
	}
	if v.Level >= v.Heritage.Limit {
		return result
	}
	// Inherit is monotone in each parent's actual level. Search for the
	// first threshold rather than trying every level in every SSE snapshot.
	a, b := growth.MaxLevel-main.Level, growth.MaxLevel-sub.Level
	steps := func(target int) trainingSteps {
		if target > v.Heritage.Limit {
			return trainingSteps{}
		}
		first := func(x, y int) int {
			n := max(x, y)
			i := sort.Search(n, func(i int) bool {
				m, s := main.Level+min(i+1, x), sub.Level+min(i+1, y)
				return growth.Inherit(main.Kind, sub.Kind, v.Kind, m, s).Level >= target
			})
			if i == n {
				return 0
			}
			return i + 1
		}
		return trainingSteps{first(a, 0), first(0, b), first(a, b)}
	}
	result.NextLevel = steps(v.Level + 1)
	if skill.Level < combat.Innate(Race(v.Kind), growth.MaxLevel).Level {
		level := skill.Level * combat.InnateRankLevels
		result.NextRank = steps(level)
		if result.NextRank.Both != 0 {
			result.NextMP = combat.Innate(Race(v.Kind), level).MP
		}
	}
	return result
}
