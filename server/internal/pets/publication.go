package pets

import (
	"fmt"
	"slices"
)

func Publication() (map[string]any, error) {
	entries := map[int]any{}
	for k, d := range species {
		if d.enabled {
			entries[k] = []any{d.name, d.level, d.race}
		}
	}
	directions := [][6]int{}
	for k, cost := range costs {
		r, ok := recipes[k]
		if !ok || cost <= 0 || !species[r.result].enabled || !species[k[0]].enabled || !species[k[1]].enabled {
			return nil, fmt.Errorf("invalid recipe %v", k)
		}
		directions = append(directions, [6]int{k[0], k[1], r.result, r.mainGrade, r.subGrade, cost})
	}
	slices.SortFunc(directions, func(a, b [6]int) int { return slices.Compare(a[:], b[:]) })
	return map[string]any{"pets": entries, "recipes": directions}, nil
}
