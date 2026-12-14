package economy

import (
	"lrmm/internal/maps"
	"lrmm/internal/store"
	"testing"
)

func TestThreeStepNeighborhood(t *testing.T) {
	a, e := maps.Load()
	if e != nil {
		t.Fatal(e)
	}
	for _, z := range a.Zones() {
		id := z["map"]
		positions := []maps.Position{}
		if p, ok := a.Stop(id); ok {
			positions = append(positions, p)
		}
		for _, g := range a.Gates(id) {
			positions = append(positions, g.Arrival)
		}
		for _, p := range positions {
			c := store.Character{Map: p.Map, Cell: p.Cell, EntryLayer: p.Layer}
			reached := map[maps.Cell]bool{p.Cell: true}
			q := []maps.Cell{p.Cell}
			for range 3 {
				next := []maps.Cell{}
				for _, x := range q {
					for _, v := range a.Steps(p.Map, x) {
						if !reached[v] {
							reached[v] = true
							next = append(next, v)
						}
					}
				}
				q = next
			}
			for dx := -4; dx <= 4; dx++ {
				for dy := -4; dy <= 4; dy++ {
					goal := maps.Cell{p.Cell[0] + dx, p.Cell[1] + dy}
					if Near(a, c, p.Map, goal) != reached[goal] {
						t.Fatal(p, goal)
					}
				}
			}
			if Near(a, c, "999", p.Cell) {
				t.Fatal("cross zone")
			}
		}
	}
}
