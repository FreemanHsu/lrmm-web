package maps

import "testing"

func TestItemPassages(t *testing.T) {
	a := atlas(t)
	groups, paid, free, reverse := 0, 0, 0, 0
	for _, z := range a.Zones() {
		id := z["map"]
		p, ok := a.Passage(id)
		if !ok {
			continue
		}
		groups++
		if !a.Walkable(id, p.Point) {
			t.Fatal(id, p)
		}
		seen := map[string]bool{}
		for _, d := range p.Choices {
			k, fee, ok := PassageTerms(id, d.Position)
			if !ok || !a.Valid(d.Position) || !a.landing(d.Position) || seen[d.Map] || d.Map == "070" || d.Map == id || k != p.Item || fee != p.Cost {
				t.Fatal(id, d)
			}
			seen[d.Map] = true
			if k == 170 && fee == 500 && d.Layer == 253 {
				paid++
			} else if k == 8178 && fee == 0 && d.Map == "116" && d.Layer == 254 && d.Choice == 22 {
				free++
			} else {
				t.Fatal(p, d)
			}
			if back, ok := a.Passage(d.Map); ok {
				for _, r := range back.Choices {
					if r.Map == id {
						reverse++
					}
				}
			}
			wrong := d.Position
			wrong.Cell[0]++
			if _, _, ok := PassageTerms(id, wrong); ok {
				t.Fatal("wrong arrival", id, wrong)
			}
		}
	}
	if groups != 11 || paid != 55 || free != 1 || reverse != 30 {
		t.Fatal(groups, paid, free, reverse)
	}
	if a.Valid(Position{"003", Cell{57, 211}, 253}) {
		t.Fatal("unregistered NPC layer")
	}
}
