package maps

import (
	"bytes"
	"math"
	"slices"
	"testing"
)

func atlas(t *testing.T) *Atlas {
	t.Helper()
	a, err := Load()
	if err != nil {
		t.Fatal(err)
	}
	return a
}

func TestPersistentPositions(t *testing.T) {
	a := atlas(t)
	for x := 88; x <= 94; x++ {
		for y := 107; y <= 113; y++ {
			if !a.Valid(Position{"057", Cell{x, y}, 254}) {
				t.Fatal("lost S1 position", x, y)
			}
		}
	}
	for _, p := range []Position{
		{"057", Cell{91, 110}, 255}, {"057", Cell{91, 110}, 102}, // unopened 160
		{"057", Cell{0, 0}, 254},     // disconnected outside the playable region
		{"057", Cell{179, 84}, 254},  // trigger
		{"003", Cell{115, 142}, 103}, // bridge wall
		{"003", Cell{116, 142}, 5},   // spawn area, not a player entry
		{"057", Cell{-1, 0}, 254}, {"057", Cell{256, 0}, 254},
		{"057", Cell{math.MaxInt, math.MinInt}, 254}, {"031", Cell{91, 110}, 254},
	} {
		if a.Valid(p) {
			t.Errorf("accepted invalid save %+v", p)
		}
	}
}

func TestBridgeAndCorners(t *testing.T) {
	a := atlas(t)
	for y := 142; y > 135; y-- {
		from, to := Cell{116, y}, Cell{116, y - 1}
		if !slices.Contains(a.Steps("003", from), to) || !slices.Contains(a.Steps("003", to), from) {
			t.Fatalf("bridge blocked at %v", from)
		}
	}
	from, to := Cell{115, 143}, Cell{116, 142}
	if !a.Walkable("003", from) || !a.Walkable("003", to) || a.Walkable("003", Cell{115, 142}) ||
		slices.Contains(a.Steps("003", from), to) || slices.Contains(a.Steps("003", to), from) {
		t.Fatal("diagonal crossed bridge wall")
	}
	first := Cell{-1, -1}
	buf := make([]Cell, 1, 9)
	buf[0] = first
	got := a.AppendSteps(buf, "003", to)
	if got[0] != first || !slices.Equal(got[1:], a.Steps("003", to)) {
		t.Fatal("AppendSteps changed prefix or order")
	}
	if len(a.AppendSteps(buf, "003", Cell{115, 142})) != 1 {
		t.Fatal("stepped out of wall")
	}
}

// Flood using only the public runtime edge predicate. Never traverse another
// exit to reach a later point on the same map.
func reached(a *Atlas, p Position) map[Cell]bool {
	q := []Cell{p.Cell}
	seen := map[Cell]bool{p.Cell: true}
	var buf [8]Cell
	for i := 0; i < len(q); i++ {
		for _, c := range a.AppendSteps(buf[:0], p.Map, q[i]) {
			if !seen[c] {
				seen[c] = true
				q = append(q, c)
			}
		}
	}
	return seen
}

func TestRoundTrip(t *testing.T) {
	a := atlas(t)
	p := Position{"057", Cell{91, 110}, 254}
	for _, to := range []string{"003", "006", "023", "006", "003", "057"} {
		seen := reached(a, p)
		gates := a.Gates(p.Map)
		idx := slices.IndexFunc(gates, func(g Gate) bool { return g.To == to })
		if idx < 0 {
			t.Fatalf("no exit %s to %s", p.Map, to)
		}
		g := gates[idx]
		actual, ok := a.GateAt(p.Map, g.Exit)
		if !seen[g.Exit] || !ok || g != actual || !a.Valid(g.Arrival) {
			t.Fatalf("invalid route %+v via %+v", p, g)
		}
		if _, bounces := a.GateAt(to, g.Arrival.Cell); bounces {
			t.Fatal("instant bounce", g)
		}
		if p.Map == "003" && (!seen[Cell{116, 142}] || !seen[Cell{116, 135}]) {
			t.Fatal("bridge inaccessible")
		}
		if p.Map == "023" && !seen[Cell{201, 147}] {
			t.Fatal("practice point inaccessible")
		}
		p = g.Arrival
	}
	if !reached(a, p)[Cell{91, 110}] {
		t.Fatal("cannot return to birth area")
	}
}

func TestTriggers(t *testing.T) {
	a := atlas(t)
	for id, count := range map[string]int{"057": 12, "003": 57, "006": 158, "023": 64} {
		z := a.zones[id]
		if len(z.triggers) != count {
			t.Fatalf("%s: got %d triggers", id, len(z.triggers))
		}
		for c, g := range z.triggers {
			actual, ok := a.GateAt(id, c)
			if !ok || g != actual || !a.Walkable(id, c) || len(a.Steps(id, c)) != 0 {
				t.Errorf("%s: invalid trigger %v", id, c)
			}
		}
	}
	for _, id := range []string{"160", "031", "038", "57", ""} {
		if a.Walkable(id, Cell{91, 110}) || len(a.Gates(id)) != 0 || len(a.Steps(id, Cell{91, 110})) != 0 {
			t.Error("unpublished map", id)
		}
	}
}

func TestInvalidPublication(t *testing.T) {
	for from, to := range map[string]string{
		`"version":2`:     `"version":1`,
		`"layer":103`:     `"layer":254`,
		`"cell":[56,217]`: `"cell":[55,220]`,
		`"exit":[73,30]`:  `"exit":[73,31]`,
		`"to":"006"`:      `"to":"031"`,
		`"attr":102`:      `"attr":0`,
	} {
		bad := bytes.Replace(publication, []byte(from), []byte(to), 1)
		if _, err := decode(bad); err == nil {
			t.Errorf("accepted %s", to)
		}
	}
}
