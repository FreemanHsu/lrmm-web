package pets

import (
	"fmt"
	"lrmm/content"
	"lrmm/internal/combat"
	"slices"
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
	directions := [][6]int{}
	for k, cost := range costs {
		r, ok := recipes[k]
		if !ok || r.mainGrade < 0 || r.subGrade < 0 || species[k[0]].level+2*r.mainGrade > 200 || species[k[1]].level+2*r.subGrade > 200 || cost <= 0 || !species[r.result].enabled || !species[k[0]].enabled || !species[k[1]].enabled {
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
	return map[string]any{"pets": entries, "cores": cores, "grade_levels": 2, "recipes": directions}, nil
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
