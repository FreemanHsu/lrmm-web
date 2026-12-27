package combat

import (
	"lrmm/internal/maps"
	"lrmm/internal/store"
	"lrmm/internal/world"
	"testing"
)

func TestFieldRegions(t *testing.T) {
	a, err := maps.Load()
	if err != nil {
		t.Fatal(err)
	}
	seen := map[string]map[maps.Cell]int{}
	kinds := map[string]map[int]int{}
	for i := range fieldSpawns() {
		s := &fieldSpawns()[i]
		if seen[s.zone] == nil {
			seen[s.zone] = map[maps.Cell]int{}
			kinds[s.zone] = map[int]int{}
		}
		if k := seen[s.zone][s.home]; k != 0 {
			t.Fatal("overlap", s.zone, s.home, k, s.kind)
		}
		seen[s.zone][s.home] = s.kind
		kinds[s.zone][s.kind]++
		if !a.Valid(maps.Position{Map: s.zone, Layer: s.layer, Cell: s.home}) {
			t.Fatal("unwalkable", s)
		}
		if _, ok := fieldRule(s); !ok {
			continue
		}
		if s.zone == "057" || s.zone == "084" {
			t.Fatal(s.zone)
		}
	}
	for z, count := range map[string]int{"003": 13, "006": 9, "023": 16, "017": 11, "160": 7, "057": 0, "084": 0} {
		if len(kinds[z]) != count {
			t.Fatal(z, kinds[z])
		}
	}
	if kinds["003"][494] != 1 {
		t.Fatal("rare population")
	}
	for _, w := range []struct {
		zone  string
		cell  maps.Cell
		kinds []int
	}{
		{"003", maps.Cell{57, 211}, []int{1, 2}},
		{"003", maps.Cell{24, 182}, []int{1, 2}},
		{"003", maps.Cell{73, 34}, []int{85, 113}},
		{"006", maps.Cell{226, 187}, []int{213, 216}},
		{"023", maps.Cell{177, 140}, []int{197, 247, 256}},
	} {
		screen := map[int]int{}
		for p, k := range seen[w.zone] {
			dx, dy := p[0]-w.cell[0], p[1]-w.cell[1]
			if distance(p, w.cell) <= world.ViewRange && dx+dy >= -16 && dx+dy < 16 && dy-dx >= -24 && dy-dx < 24 {
				screen[k]++
			}
		}
		for _, k := range w.kinds {
			if screen[k] == 0 {
				t.Fatal(w, screen)
			}
		}
		t.Log(w.zone, w.cell, screen)
	}
}

// Exercise the production movement planner and patrol clock together. One
// continuous walk starts in town. Empty runs include the arrival cell.
func TestFieldWalk(t *testing.T) {
	atlas, err := maps.Load()
	if err != nil {
		t.Fatal(err)
	}
	a := newArena(atlas, Standard, [32]byte{14}, "walk")
	motion := world.Motion{Pos: maps.Position{Map: "057", Layer: 254, Cell: maps.Cell{91, 110}}}
	p := Player{Hero: store.Character{ID: "h", Level: 1, Stats: store.Templates()[0].Stats}}
	for _, dest := range []string{"003", "006", "023", "006", "003", "017", "003", "057", "160", "057"} {
		start := motion.Pos.Map
		if err := motion.Navigate(atlas, dest); err != nil {
			t.Fatal(err)
		}
		total, empty, longest, first, maxVisible := 0, 0, 0, -1, 0
		kinds := map[int]bool{}
		for tick := 0; motion.Moving; tick++ {
			if tick > 2000 {
				t.Fatal(start, dest)
			}
			p.Hero.Map, p.Hero.EntryLayer, p.Hero.Cell = motion.Pos.Map, motion.Pos.Layer, motion.Pos.Cell
			for _, result := range a.Step([]Player{p}) {
				p.Hero.Stats.HP = result.HP
				if result.Dead {
					t.Fatal("fatal crossing", start, dest, p.Hero.Cell)
				}
			}
			if !motion.Step(atlas) {
				continue
			}
			visible := a.Visible(p.Hero)
			if len(visible) > 0 {
				if first < 0 {
					first = total
				}
				empty = 0
				for _, m := range visible {
					kinds[m.Kind] = true
				}
			} else {
				empty++
				longest = max(longest, empty)
			}
			maxVisible = max(maxVisible, len(visible))
			total++
		}
		t.Logf("%s→%s steps=%d first=%d empty=%d peak=%d kinds=%d", start, dest, total, first, longest, maxVisible, len(kinds))
		if motion.Pos.Map != dest || (start == "057" && maxVisible > 0) || (start == "003" && total > 100 && longest >= 99) {
			t.Fatal("crossing", start, dest)
		}
	}
}
