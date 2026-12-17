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
		{"057", Cell{91, 110}, 255}, {"057", Cell{91, 110}, 103}, // no such entry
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
		core := 0
		for _, g := range z.triggers {
			if slices.Contains([]string{"057", "003", "006", "023"}, g.To) {
				core++
			}
		}
		if core != count || len(z.triggers) != map[string]int{"057": 20, "003": 121, "006": 194, "023": 235}[id] {
			t.Fatalf("%s: got %d original and %d total triggers", id, core, len(z.triggers))
		}
		for c, g := range z.triggers {
			actual, ok := a.GateAt(id, c)
			if !ok || g != actual || !a.Walkable(id, c) || len(a.Steps(id, c)) != 0 {
				t.Errorf("%s: invalid trigger %v", id, c)
			}
		}
	}
	for _, id := range []string{"162", "030", "039", "57", ""} {
		if a.Walkable(id, Cell{91, 110}) || len(a.Gates(id)) != 0 || len(a.Steps(id, Cell{91, 110})) != 0 {
			t.Error("unpublished map", id)
		}
	}
}

func TestInvalidPublication(t *testing.T) {
	for from, to := range map[string]string{
		`"version":3`:     `"version":1`,
		`"layer":103`:     `"layer":255`,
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

func TestStations(t *testing.T) {
	a := atlas(t)
	for _, stop := range []Position{
		{"057", Cell{91, 110}, 254}, {"111", Cell{131, 114}, 254}, {"130", Cell{133, 158}, 254},
		{"072", Cell{98, 164}, 254}, {"091", Cell{135, 130}, 254}, {"244", Cell{86, 160}, 254},
	} {
		got, ok := a.Stop(stop.Map)
		if !ok || got != stop || !a.Station(got) {
			t.Fatal("invalid station", stop, got)
		}
		expected := []string{"057"}
		if stop.Map == "057" {
			expected = []string{"111", "130", "072", "091", "244"}
		}
		extra := map[string][]string{"057": {"246", "096", "097", "098", "099"}, "091": {"095", "118", "176", "177", "204", "238", "239", "240"}, "111": {"115", "116", "117", "181", "150", "151", "152", "153"}, "130": {"001", "183", "251", "252"}, "244": {"103", "104", "105", "106", "107", "108", "109", "110", "247"}}
		expected = append(expected, extra[stop.Map]...)
		trips := a.Travel(stop.Map)
		if len(trips) != len(expected) {
			t.Fatal("destinations", stop, trips)
		}
		for i, arrival := range trips {
			if arrival.Map != expected[i] || !a.Station(arrival) || !slices.Contains(a.Travel(arrival.Map), stop) {
				t.Fatal("no return trip", arrival)
			}
		}
		trips[0] = Position{}
		if !a.Station(a.Travel(stop.Map)[0]) {
			t.Fatal("mutable station data")
		}
	}
	if !a.Station(Position{"057", Cell{94, 113}, 101}) || a.Station(Position{"057", Cell{95, 110}, 254}) ||
		a.Station(Position{"057", Cell{91, 110}, 255}) || a.Station(Position{"111", Cell{34, 168}, 254}) {
		t.Fatal("station radius / entry")
	}
	for _, id := range []string{"003", "067", "112", "114", "999"} {
		if _, ok := a.Stop(id); ok || len(a.Travel(id)) != 0 {
			t.Fatal("unexpected station", id)
		}
	}
}

func TestPublishedMapGraph(t *testing.T) {
	a := atlas(t)
	zones := a.Zones()
	if len(zones) != 81 || len(a.MapAssets()) != 3*len(zones)+2 {
		t.Fatal("map count / assets")
	}
	total := 0
	for _, z := range zones {
		id := z["map"]
		gates := a.Gates(id)
		if z["label"] == "" || a.Music(id) == 0 {
			t.Fatal("incomplete map", id)
		}
		start, ok := a.Stop(id)
		if !ok {
			if len(gates) == 0 {
				t.Fatal("isolated map", id)
			}
			start = Position{Map: id, Cell: gates[0].Exit}
			for _, back := range a.Gates(gates[0].To) {
				if back.To == id {
					start = back.Arrival
					break
				}
			}
		}
		if !a.Valid(start) {
			t.Fatal("invalid starting cell", start)
		}
		seen := reached(a, start)
		for _, g := range gates {
			total++
			actual, ok := a.GateAt(id, g.Exit)
			if !ok || actual != g || !seen[g.Exit] || !a.Valid(g.Arrival) || a.zones[g.To].Walk != z["walk"] {
				t.Fatalf("%s: invalid gate %+v", id, g)
			}
			ret := slices.IndexFunc(a.zones[g.To].Portals, func(p portal) bool {
				return p.To == id && p.Attr == g.Arrival.Layer && seen[p.Arrival.Cell]
			})
			if ret < 0 {
				t.Fatalf("%s: missing matching return from %+v", id, g)
			}
		}
	}
	if total != 106 {
		t.Fatal(total)
	}
}

func TestReconciledCollision(t *testing.T) {
	a := atlas(t)
	for _, c := range []Cell{{109, 68}, {109, 69}, {110, 68}, {110, 69}, {112, 68}, {112, 69}, {113, 67}, {113, 68}, {113, 69}, {114, 67}, {114, 68}} {
		if a.Walkable("038", c) {
			t.Fatal("server opened Web obstacle", c)
		}
	}
	if !a.Walkable("038", Cell{111, 68}) || a.Walkable("111", Cell{34, 168}) {
		t.Fatal("changed passage or pet-only area")
	}
}
