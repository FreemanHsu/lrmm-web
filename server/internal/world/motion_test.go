package world

import (
	"reflect"
	"slices"
	"testing"

	"lrmm/internal/maps"
)

var spawn = maps.Position{Map: "057", Cell: maps.Cell{91, 110}, Layer: 254}

func atlas(t testing.TB) *maps.Atlas {
	t.Helper()
	a, err := maps.Load()
	if err != nil {
		t.Fatal(err)
	}
	return a
}

func TestFacing(t *testing.T) {
	for i, c := range []maps.Cell{{-1, 1}, {0, 1}, {1, 1}, {1, 0}, {1, -1}, {0, -1}, {-1, -1}, {-1, 0}} {
		if facing(maps.Cell{}, c) != i {
			t.Errorf("wrong direction for %v", c)
		}
	}
}

func TestCornerAndRejection(t *testing.T) {
	a := atlas(t)
	m := Motion{Pos: maps.Position{Map: "057", Cell: maps.Cell{97, 103}, Layer: 254}}
	// A wall at (98,103) forces a detour to (97,104).
	if err := m.Move(a, maps.Cell{98, 104}); err != nil {
		t.Fatal(err)
	}
	want := []maps.Cell{{97, 104}, {98, 104}}
	if !slices.Equal(m.Preview(20), want) {
		t.Fatal(m.Preview(20))
	}
	m.Preview(1)[0] = maps.Cell{}
	if !slices.Equal(m.Preview(2), want) {
		t.Fatal("preview modified authoritative path")
	}
	before := m
	for _, c := range []maps.Cell{{98, 103}, {-1, 11}, {256, 15}, {1 << 30, 0}} {
		if err := m.Move(a, c); err != ErrBlocked {
			t.Fatalf("%v: %v", c, err)
		}
	}
	if err := m.Navigate(a, "999"); err != ErrNoRoute {
		t.Fatal(err)
	}
	if !reflect.DeepEqual(m, before) {
		t.Fatal("rejected commands changed motion")
	}
	for range 5 {
		m.Step(a)
	}
	if m.Pos.Cell != want[1] || m.Moving {
		t.Fatalf("detour failed: %+v", m)
	}
}

func TestRetargetAndStop(t *testing.T) {
	a := atlas(t)
	m := Motion{Pos: spawn}
	if err := m.Navigate(a, "023"); err != nil {
		t.Fatal(err)
	}
	// Retarget every tick. Neither extra budget nor starvation is allowed.
	moves := 0
	for tick := 1; tick <= TickRate; tick++ {
		if err := m.Move(a, maps.Cell{115 + tick%2, 110}); err != nil {
			t.Fatal(err)
		}
		if m.Destination != "" {
			t.Fatal("old itinerary survived")
		}
		if m.Step(a) {
			moves++
		}
		if moves != tick*Speed/TickRate || m.Pos.Cell != (maps.Cell{91 + moves, 110}) {
			t.Fatalf("tick %d: %d moves, %v", tick, moves, m.Pos)
		}
	}
	m.Stop()
	p := m.Pos
	for range TickRate {
		if m.Step(a) || m.Moving || m.Target != p.Cell || m.Pos != p {
			t.Fatal("drift while stopped")
		}
	}
	if err := m.Move(a, spawn.Cell); err != nil || m.Step(a) {
		t.Fatal("banked idle budget", err)
	}
	if err := m.Move(a, m.Pos.Cell); err != nil || m.Moving {
		t.Fatal("same-cell cancellation", err)
	}
}

func TestRoundTrip(t *testing.T) {
	a := atlas(t)
	m := Motion{Pos: spawn}
	// Gate pins match web/daily-route.js. Check both automatic three-leg
	// routes and every individual manual crossing, in both directions.
	pins := []maps.Cell{{179, 84}, {73, 30}, {230, 187}, {26, 173}, {55, 220}, {21, 183}}
	want := []maps.Position{
		{Map: "003", Cell: maps.Cell{24, 182}, Layer: 103},
		{Map: "006", Cell: maps.Cell{56, 217}, Layer: 103},
		{Map: "023", Cell: maps.Cell{31, 172}, Layer: 104},
		{Map: "006", Cell: maps.Cell{226, 187}, Layer: 101},
		{Map: "003", Cell: maps.Cell{73, 34}, Layer: 102},
		{Map: "057", Cell: maps.Cell{175, 85}, Layer: 101},
	}
	for _, auto := range []bool{true, false} {
		m = Motion{Pos: spawn}
		for i, pin := range pins {
			dest := want[i/3*3+2].Map
			if !auto {
				if err := m.Move(a, pin); err != nil {
					t.Fatal(err)
				}
			} else if i%3 == 0 {
				if err := m.Navigate(a, dest); err != nil {
					t.Fatal(err)
				}
			}
			if m.Target != pin || auto && m.Destination != dest {
				t.Fatalf("leg %d: %v / %q", i, m.Target, m.Destination)
			}
			start := m.Pos.Map
			ticks, moves := 0, 0
			for m.Pos.Map == start {
				ticks++
				if ticks > 2000 || !m.Moving {
					t.Fatalf("stalled on %s", start)
				}
				before := m
				if !m.Step(a) {
					continue
				}
				moves++
				if !a.Valid(m.Pos) {
					t.Fatalf("non-persistable position %+v", m.Pos)
				}
				if m.Pos.Map == start {
					if !slices.Contains(a.Steps(start, before.Pos.Cell), m.Pos.Cell) || m.Pos.Layer != before.Pos.Layer {
						t.Fatalf("illegal step %v -> %v", before.Pos, m.Pos)
					}
					continue
				}
				if m.Pos != want[i] || !slices.Contains(a.Steps(start, before.Pos.Cell), pin) {
					t.Fatalf("bad gate %v -> %v", before.Pos, m.Pos)
				}
				// A failed durable handoff can restore the old value and retry.
				retry := before
				if !retry.Step(a) || !reflect.DeepEqual(retry, m) {
					t.Fatal("non-replayable transfer")
				}
				preview := m.Preview(8)
				retry.Stop()
				if !slices.Equal(m.Preview(8), preview) {
					t.Fatal("checkpoint alias")
				}
			}
			t.Logf("auto=%t %s -> %s: %d cells, %d ticks", auto, start, m.Pos.Map, moves, ticks)
			if !auto || i%3 == 2 {
				for range TickRate {
					if m.Step(a) || m.Pos != want[i] || m.Moving || m.Destination != "" || m.Target != m.Pos.Cell {
						t.Fatal("arrival retriggered")
					}
				}
			}
		}
	}
}

func TestVisible(t *testing.T) {
	for _, tc := range []struct {
		zone   string
		dx, dy int
		want   bool
	}{
		{"057", 0, 0, true}, {"057", -16, 16, true}, {"057", 17, 0, false}, {"057", 0, -17, false}, {"003", 0, 0, false},
	} {
		b := maps.Position{Map: tc.zone, Cell: maps.Cell{spawn.Cell[0] + tc.dx, spawn.Cell[1] + tc.dy}, Layer: 101}
		if Visible(spawn, b) != tc.want || Visible(b, spawn) != tc.want {
			t.Errorf("visibility: %+v", tc)
		}
	}
}

func BenchmarkNavigate(b *testing.B) {
	a := atlas(b)
	m := Motion{Pos: spawn}
	for b.Loop() {
		if err := m.Navigate(a, "023"); err != nil {
			b.Fatal(err)
		}
	}
}

func TestConcurrentPlanning(t *testing.T) {
	a := atlas(t)
	m := Motion{Pos: spawn}
	if err := m.Navigate(a, "023"); err != nil {
		t.Fatal(err)
	}
	want := m.Preview(256)
	for range 4 {
		t.Run("independent", func(t *testing.T) {
			t.Parallel()
			copy := m
			for i := 0; i < 2; i++ {
				if err := copy.Move(a, maps.Cell{93 + i, 110}); err != nil {
					t.Fatal(err)
				}
				if err := copy.Navigate(a, "023"); err != nil {
					t.Fatal(err)
				}
				if !slices.Equal(want, copy.Preview(256)) || !reflect.DeepEqual(copy, m) {
					t.Fatal("inconsistent replanning")
				}
			}
		})
	}
}

func TestTriggerAndCancel(t *testing.T) {
	a := atlas(t)
	m := Motion{Pos: spawn}
	// The pin is (179,84), but other accessible lip cells also transfer.
	if err := m.Move(a, maps.Cell{179, 83}); err != nil {
		t.Fatal(err)
	}
	for range 500 {
		if !m.Moving {
			break
		}
		m.Step(a)
	}
	if m.Moving || m.Pos.Map != "003" {
		t.Fatal("manual crossing failed")
	}
	if err := m.Navigate(a, "023"); err != nil {
		t.Fatal(err)
	}
	for range 10 {
		m.Step(a)
	}
	if err := m.Navigate(a, "003"); err != nil || m.Moving || m.Destination != "" {
		t.Fatal("same-map cancellation failed", err)
	}
	m.Pos.Layer = -1
	if err := m.Navigate(a, "057"); err != ErrBlocked {
		t.Fatal("invalid source", err)
	}
}

func TestAtlasNavigation(t *testing.T) {
	a := atlas(t)
	for _, row := range a.Zones() {
		id := row["map"]
		base, ok := a.Stop(row["walk"])
		if !ok {
			t.Fatal("missing hub", id)
		}
		m := Motion{Pos: base}
		if id != base.Map && m.Navigate(a, id) != nil {
			t.Fatal("unreachable", id)
		}
		finish := func(zone string) {
			for i := 0; i < 50000 && m.Moving; i++ {
				m.Step(a)
			}
			if m.Moving || m.Pos.Map != zone || !a.Valid(m.Pos) {
				t.Fatal("stalled", zone, m.Pos)
			}
		}
		finish(id)
		if id == "031" || id == "038" || id == "130" {
			for _, c := range map[string][]maps.Cell{"031": {{58, 122}, {38, 150}}, "038": {{111, 68}}, "130": {{134, 151}}}[id] {
				if err := m.Move(a, c); err != nil {
					t.Fatal(id, c, err)
				}
				finish(id)
			}
		}
		for _, g := range a.Gates(id) {
			before := m
			if err := m.Move(a, g.Exit); err != nil {
				t.Fatal(id, g, err)
			}
			finish(g.To)
			if m.Pos != g.Arrival {
				t.Fatal("wrong arrival", g, m.Pos)
			}
			m = before
		}
		if err := m.Navigate(a, base.Map); err != nil {
			t.Fatal("return", id, err)
		}
		finish(base.Map)
		if err := m.Move(a, base.Cell); err != nil {
			t.Fatal("station", id, err)
		}
		finish(base.Map)
		if !a.Station(m.Pos) {
			t.Fatal("outside station", m.Pos)
		}
	}
	for _, id := range []string{"111", "112", "113", "114", "130"} {
		m := Motion{Pos: spawn}
		if err := m.Navigate(a, id); err != ErrNoRoute {
			t.Fatal("free travel via navigation", id, err)
		}
	}
}
