package session

import (
	"lrmm/internal/maps"
	sim "lrmm/internal/world"
	"testing"
)

func TestSharedProjectionFiltersEachViewer(t *testing.T) {
	left := maps.Position{Map: "003", Cell: maps.Cell{10, 10}}
	right := left
	right.Cell[0] += sim.ViewRange + 1
	owner := &lease{trails: map[string]*petMotion{
		"a": {Motion: sim.Motion{Pos: left}},
		"b": {Motion: sim.Motion{Pos: right}},
	}}
	frame := publicActor{Pets: []publicPet{{ID: "a", Cell: left.Cell}, {ID: "b", Cell: right.Cell}}}
	l, r := frame.forViewer(left, owner), frame.forViewer(right, owner)
	if len(l.Pets) != 1 || len(r.Pets) != 1 || l.Pets[0].ID != "a" || r.Pets[0].ID != "b" || sameActor(l, r) || len(frame.Pets) != 2 {
		t.Fatal(l, r)
	}
	if len(frame.forViewer(maps.Position{Map: "057", Cell: left.Cell}, owner).Pets) > 0 {
		t.Fatal("other map")
	}
	near := left
	near.Cell[0]++
	if !sameActor(frame, frame.forViewer(near, owner)) {
		t.Fatal("visible roster changed")
	}
}
