package pets

import (
	"fmt"
	"lrmm/internal/growth"
	"lrmm/internal/store"
	"lrmm/internal/tuning"
	"maps"
	"slices"
)

func direction(main, sub int) string { return fmt.Sprintf("%d+%d", main, sub) }

// Discovery follows possession, not speculative client combinations. Pair
// knowledge survives consuming, selling, or storing either parent.
func Discover(a *store.Assets) {
	a.RememberRoster()
	if a.MixSkill > 0 {
		learn(a, 25, 121)
	}
	if a.Grants["quest:2"] {
		learn(a, 193, 177)
	}

}

type discovery struct {
	Kind     int    `json:"kind"`
	Name     string `json:"name"`
	Level    int    `json:"level"`
	Race     int    `json:"race"`
	Role     string `json:"role"`
	Affinity string `json:"affinity"`
	CoreRate int    `json:"core_rate"`
	CorePity int    `json:"core_pity"`
}
type formula struct {
	Race       int  `json:"race"`
	Tier       int  `json:"tier"`
	RetryCost  int  `json:"retry_cost"`
	Misses     int  `json:"misses"`
	PriorBound bool `json:"prior_bound"`
	Main       int  `json:"main"`
	Sub        int  `json:"sub"`
	Kind       int  `json:"kind"`
	MainLevel  int  `json:"main_level"`
	SubLevel   int  `json:"sub_level"`
	Cost       int  `json:"cost"`
}
type clue struct {
	Level int    `json:"level"`
	Text  string `json:"text"`
}
type guide struct {
	Total        int         `json:"total"`
	RecipesTotal int         `json:"recipes_total"`
	Pets         []discovery `json:"pets"`
	Recipes      []formula   `json:"recipes"`
	Hints        []clue      `json:"hints"`
}

func rates(k int) (int, int) {
	rate, pity := CoreOdds(k)
	if rate == 0 {
		return 0, 0
	}
	return min(1000, tuning.Scale(rate, tuning.Current().CorePercent)), pity
}

func projectBook(a store.Assets) (guide, map[int]string) {
	dex := guide{Pets: []discovery{}, Recipes: []formula{}, RecipesTotal: len(costs), Hints: []clue{}}
	names := map[int]string{2: Name(2), 85: Name(85)}
	for k := range a.Pity {
		if species[k].enabled {
			names[k] = Name(k)
		}
	}
	missing := [5]bool{}
	for k, d := range species {
		if !d.enabled {
			continue
		}
		dex.Total++
		if !a.PetDex[k] {
			i := 0
			for _, n := range []int{20, 50, 100, 150} {
				if d.level > n {
					i++
				}
			}
			missing[i] = true
			continue
		}
		r := role(k)
		rate, pity := rates(k)
		names[k] = d.name
		dex.Pets = append(dex.Pets, discovery{k, d.name, d.level, d.race, r.role, r.affinity, rate, pity})
	}
	for key, cost := range costs {
		m, s := key[0], key[1]
		if !a.RecipeDex[direction(m, s)] {
			continue
		}
		r := recipes[key]
		names[m], names[s], names[r.result] = Name(m), Name(s), Name(r.result)
		id := direction(m, s)
		fee, retry := mixFees(cost, a.MixMiss[id])
		dex.Recipes = append(dex.Recipes, formula{Race: Race(r.result), Tier: growth.MixTier(r.result), RetryCost: retry, Misses: a.MixMiss[id], PriorBound: a.MixBound[id], Main: m, Sub: s, Kind: r.result, MainLevel: species[m].level + 2*r.mainGrade, SubLevel: species[s].level + 2*r.subGrade, Cost: fee})
	}
	slices.SortFunc(dex.Pets, func(x, y discovery) int { return x.Kind - y.Kind })
	slices.SortFunc(dex.Recipes, func(x, y formula) int {
		if x.Main != y.Main {
			return x.Main - y.Main
		}
		return x.Sub - y.Sub
	})
	for i, h := range [...]clue{
		{1, "在北郊收集两种初宠，回 057 按主副顺序尝试配对。"},
		{21, "进入森林和试炼场，留意仍未取得核心的同族伙伴。"},
		{51, "雪原和四系地城有新的合成素材，成对收集后可查配方。"},
		{101, "在废墟击败首领，保留核心并训练需要品级的双亲。"},
		{151, "登上天空之城，尝试用早期收藏补全高阶配方。"},
	} {
		if missing[i] {
			dex.Hints = append(dex.Hints, h)
		}
	}
	return dex, names
}

// An ordinary miss advances only this direction. A quarter-price retry
// keeps the entry routes affordable at the lower, table-driven success rates.
const retryPercent = 25

func mixFees(base, misses int) (int, int) {
	cost := tuning.Scale(base, tuning.Current().MixPercent)
	retry := tuning.Scale(cost, retryPercent)
	if misses > 0 {
		return retry, retry
	}
	return cost, retry
}

func quoteMix(main, sub store.Pet, near bool, gold string, a store.Assets) preview {
	v := inspect(main, sub, near, gold, a)
	if v.Kind == 0 {
		return v
	}
	key := direction(main.Kind, sub.Kind)
	v.Misses = a.MixMiss[key]
	v.PriorBound = a.MixBound[key]
	v.Bound = v.Bound || v.PriorBound
	v.Guaranteed = v.Misses >= 2
	if v.Guaranteed {
		v.Chance, v.RateBP = 100, 10000
	}
	return v
}

// A failed attempt buys protection on this exact ordered pair. Bound currency
// or parents cannot finance a subsequently tradeable guaranteed result.
func noteMiss(a *store.Assets, key string, bound bool) {
	if a.MixMiss == nil {
		a.MixMiss = map[string]int{}
	}
	a.MixMiss[key]++
	if bound {
		if a.MixBound == nil {
			a.MixBound = map[string]bool{}
		}
		a.MixBound[key] = true
	}
}

// Work with local map copies in views. Upgrade discovery is deterministic
// before the first durable transaction and cannot mutate a live lease.
func previewBook(a store.Assets) store.Assets {
	a.PetDex = maps.Clone(a.PetDex)
	a.RecipeDex = maps.Clone(a.RecipeDex)
	Discover(&a)
	return a
}
