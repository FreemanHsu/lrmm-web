package session

import (
	"encoding/json"
	"strconv"
	"testing"

	"lrmm/internal/maps"
	"lrmm/internal/quests"
	"lrmm/internal/store"
	"lrmm/internal/story"
	sim "lrmm/internal/world"
)

func TestTransferRoutes(t *testing.T) {
	a, err := maps.Load()
	if err != nil {
		t.Fatal(err)
	}
	index := planTransfers(a)
	zones := a.Zones()
	if len(zones) != 81 {
		t.Fatalf("review route coverage for %d zones", len(zones))
	}
	anchors := map[string]string{}
	arrivals := map[string]maps.Position{}
	advance := func(m *sim.Motion, e error) {
		t.Helper()
		if e != nil {
			t.Fatal(m.Pos, e)
		}
		for i := 0; m.Moving && i < 50000; i++ {
			m.Step(a)
		}
		if m.Moving || !a.Valid(m.Pos) {
			t.Fatal(m.Pos)
		}
	}
	// The walks at both ends use actual movement cells and gate arrivals.
	for _, row := range zones {
		zone, src := row["map"], row["walk"]
		anchors[zone] = src
		origin, ok := a.Stop(src)
		if !ok {
			t.Fatal(zone)
		}
		m := sim.Motion{Pos: origin}
		advance(&m, m.Navigate(a, zone))
		if m.Pos.Map != zone {
			t.Fatal(m.Pos, zone)
		}
		arrivals[zone] = m.Pos
		advance(&m, m.Navigate(a, src))
		advance(&m, m.Move(a, origin.Cell))
		if !a.Station(m.Pos) {
			t.Fatal(zone, m.Pos)
		}
	}
	maxBytes := 0
	for src, row := range index {
		data, e := json.Marshal(row)
		if e != nil || len(data) > 400 {
			t.Fatal(src, len(data), e)
		}
		maxBytes = max(maxBytes, len(data))
	}
	for from, src := range anchors {
		for to, dest := range anchors {
			current := src
			seen := map[string]bool{}
			for current != dest {
				if seen[current] {
					t.Fatal("loop", from, to, current)
				}
				seen[current] = true
				next := ""
				for leg, list := range index[current] {
					for _, candidate := range list {
						if candidate == dest {
							if next != "" {
								t.Fatal("ambiguous", from, to)
							}
							next = leg
						}
					}
				}
				if next == "" {
					t.Fatal("missing next ride", from, to, current)
				}
				stop, _ := a.Stop(current)
				ch := store.Change{Hero: store.Character{Map: current, Cell: stop.Cell, EntryLayer: stop.Layer, Gold: "100"}}
				if code := travel(a, &ch, Request{Target: next, Price: "-1"}); code != "PRICE_CHANGED" || ch.Hero.Gold != "100" {
					t.Fatal(code)
				}
				if code := travel(a, &ch, Request{Target: next, Price: strconv.Itoa(fare(current))}); code != "" || ch.Hero.Map != next || !a.Station(position(ch.Hero)) {
					t.Fatal(code, current, next)
				}
				current = next
			}
		}
	}
	rows, e := quests.Publication(a)
	if e != nil || len(rows) != 80+14 {
		t.Fatal(len(rows), e)
	}
	newIDs := []int{3, 4, 5, 6, 7, 109, 132, 133, 140, 141, 142, 143, 144, 145}
	for i, id := range newIDs {
		if rows[80+i]["id"] != id {
			t.Fatal("misplaced extension", id)
		}
	}
	for _, q := range rows {
		m := sim.Motion{Pos: arrivals[q["map"].(string)]}
		cell := q["cell"].(maps.Cell)
		advance(&m, m.Move(a, cell))
		if m.Pos.Cell != cell || m.Pos.Map != q["map"] {
			t.Fatal(q["id"], m.Pos)
		}
	}
	stations, e := story.Publication(a)
	if e != nil || len(stations) != 20 {
		t.Fatal(len(stations), e)
	}
	for _, s := range stations {
		m := sim.Motion{Pos: arrivals[s.Map]}
		advance(&m, m.Move(a, s.Stand))
		if m.Pos.Cell != s.Stand || m.Pos.Map != s.Map {
			t.Fatal(s.Person, m.Pos)
		}
	}
	t.Logf("%d ordered pairs, %d NPC routes plus %d meetings, at most %d extra bytes at stations", len(zones)*len(zones), len(rows), len(stations), maxBytes)
}
