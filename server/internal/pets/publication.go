package pets

import (
	"fmt"
	"slices"

	"lrmm/content"
	"lrmm/internal/combat"
	"lrmm/internal/growth"
	"lrmm/internal/store"
)

func Publication() (map[string]any, error) {
	if extensionErr != nil {
		return nil, extensionErr
	}
	entries := map[int]any{}
	cores := map[int][2]int{}
	for k, d := range species {
		if d.enabled {
			entries[k] = []any{d.name, d.level, d.race}
			if rate, pity := CoreOdds(k); rate > 0 {
				cores[k] = [2]int{rate, pity}
			}
		}
	}
	if len(entries) > 350 || len(costs) > 180 {
		return nil, fmt.Errorf("discovery capacity exceeded")
	}
	if len(content.RecipeDirections) != len(costs) {
		return nil, fmt.Errorf("published recipe count mismatch")
	}
	directions := [][6]int{}
	for k, cost := range costs {
		r, ok := recipes[k]
		mainLevel, subLevel := r.requiredLevels(k)
		if !ok || content.RecipeDirections[k] == "" || r.mainGrade < 0 || r.subGrade < 0 || mainLevel > growth.MaxLevel || subLevel > growth.MaxLevel || cost <= 0 || !species[r.result].enabled || !species[k[0]].enabled || !species[k[1]].enabled {
			return nil, fmt.Errorf("invalid recipe %v", k)
		}
		directions = append(directions, [6]int{k[0], k[1], r.result, r.mainGrade, r.subGrade, cost})
	}
	slices.SortFunc(directions, func(a, b [6]int) int { return slices.Compare(a[:], b[:]) })
	available := map[int]bool{}
	for k := range cores {
		available[k] = true
	}
	for changed := true; changed; {
		changed = false
		for _, row := range directions {
			if available[row[0]] && available[row[1]] && !available[row[2]] {
				available[row[2]] = true
				changed = true
			}
		}
	}
	if len(entries) != len(available) {
		return nil, fmt.Errorf("unobtainable species")
	}
	for _, v := range volumes {
		if costs[[2]int{v.Main, v.Sub}] <= 0 {
			return nil, fmt.Errorf("missing chapter direction %s", v.Title)
		}
		if v.Quest > 0 && !slices.ContainsFunc(content.Current.Quests, func(q content.Quest) bool { return q.ID == v.Quest }) {
			return nil, fmt.Errorf("missing chapter quest %d", v.Quest)
		}
	}
	profiles := map[int]any{}
	combatRows := map[int][3]int{}
	for k := range entries {
		p := growth.Species(k)
		if p.Base != species[k].level || (p.Reach != 2 && p.Reach != 8) || p.IntervalMS < 700 || p.IntervalMS > 1700 || p.IntervalMS%100 != 0 {
			return nil, fmt.Errorf("invalid companion profile %d", k)
		}
		combatRows[k] = [3]int{p.Reach, p.IntervalMS, growth.Practice(k)}
		a := role(k)
		profiles[k] = []any{a.role, a.affinity, a.hp, a.mp, a.power}
	}
	return map[string]any{
		"individual_protection": true,
		"timed_gear":            map[int]int{store.Glasses: store.GlassesLifeMS},
		"techniques":            growth.MixBands(), "mix_max_xp": growth.MixMaxXP, "mix_retry_percent": retryPercent,
		"inheritance": "training-v1", "combat": combatRows, "books": volumes, "innate": combat.InnatePublication(),
		"growth": profiles, "iv_bound": 8, "mix_pity": guaranteedAttempt, "pets": entries,
		"cores": cores, "grade_levels": gradeLevels, "recipes": directions,
	}, nil
}

var extensionErr error
var bossCores = map[int]bool{}

func init() {
	for _, x := range content.Current.Pets {
		if species[x.ID].enabled {
			extensionErr = fmt.Errorf("duplicate pet %d", x.ID)
			return
		}
		species[x.ID] = definition{x.Name, x.Race, x.Level, true}
		newCores[x.ID] = x.Core
	}
	for k, v := range combat.CreatureProfiles() {
		if v.Boss || k == 203 || k == 214 {
			if !species[k].enabled {
				species[k] = definition{v.Name, v.Race, v.Level, true}
			}
			newCores[k] = true
			if v.Boss {
				bossCores[k] = true
			}
		}
	}
	// Existing companions keep their growth curves, original acquisition
	// gates and pity counters. Only newly collectible species are added.
	for k, v := range combat.FieldCores() {
		if !species[k].enabled {
			species[k] = definition{v.Name, v.Race, v.Level, true}
			newCores[k] = true
		}
	}
	for _, x := range content.Current.Recipes {
		k := [2]int{x[0], x[1]}
		r := recipe{x[2], x[3], x[4]}
		if old, ok := recipes[k]; costs[k] != 0 || ok && old != r {
			extensionErr = fmt.Errorf("conflicting direction %v", k)
			return
		}
		recipes[k] = r
		costs[k] = x[5]
	}
}
