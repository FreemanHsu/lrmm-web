package release

import (
	"encoding/json"
	"maps"
	"testing"

	"lrmm/internal/combat"
	terrain "lrmm/internal/maps"
	"lrmm/internal/pets"
	"lrmm/internal/quests"
	"lrmm/internal/store"
)

// Synthetic saves only. Check both partial counters and acquired instances
// against the same target-build index used for a guarded edition change.
func TestHabitatCoreCompatibility(t *testing.T) {
	b, err := Compile()
	if err != nil {
		t.Fatal(err)
	}
	ix, err := b.index()
	if err != nil {
		t.Fatal(err)
	}
	reload := func(a store.Assets) store.Assets {
		t.Helper()
		body, err := json.Marshal(a)
		if err != nil {
			t.Fatal(err)
		}
		var copy store.Assets
		if err = json.Unmarshal(body, &copy); err != nil {
			t.Fatal(err)
		}
		if err = ix.canRead(copy); err != nil {
			t.Fatal(err)
		}
		return copy
	}
	previous := store.Assets{Pity: map[int]int{2: 14, 195: 99}, PetDex: map[int]bool{2: true, 85: true}, RecipeDex: map[string]bool{"2+85": true}}
	all := reload(previous)
	for kind, rates := range ix.cores {
		if !ix.drop(100000+kind, 1) || ix.drop(100000+kind, 2) || rates[1] < 2 {
			t.Fatal("core quantity / guarantee", kind, rates)
		}
		a := reload(previous)
		a.Pity[kind] = rates[1] - 1
		a = reload(a)
		if !pets.Roll(&a, kind, func(n int) int { return n - 1 }) || a.Pity[kind] != 0 || !pets.PickupCore(&a, kind) {
			t.Fatal("core not obtainable through personal pity", kind)
		}
		after := reload(a)
		if len(after.Pets) != 1 || after.Pets[0] != a.Pets[0] || !after.Pets[0].Petrified || after.Pets[0].HP != after.Pets[0].MaxHP || after.Pets[0].Place != "pocket" || !after.PetDex[kind] {
			t.Fatal("lost acquired core", kind)
		}
		all.PetDex[kind] = true
		all.Pity[kind] = rates[1] - 1
		a.Pity[kind] = rates[1]
		if ix.canRead(a) == nil {
			t.Fatal("out-of-range pity accepted", kind)
		}
	}
	if len(all.PetDex) < len(ix.cores) || len(reload(all).Pity) != len(ix.cores) {
		t.Fatal("truncated discovery or counters")
	}
	// Simulate a rollback to a catalog without the newly available kind 1.
	old := *ix
	old.pets, old.cores = maps.Clone(ix.pets), maps.Clone(ix.cores)
	delete(old.pets, 1)
	delete(old.cores, 1)
	a := reload(previous)
	if old.canRead(a) != nil || !ix.drop(100001, 1) || old.drop(100001, 1) {
		t.Fatal("baseline or ground ownership mismatch")
	}
	a.Pity[1] = 1
	if old.canRead(a) == nil {
		t.Fatal("rollback strands a core counter")
	}
	delete(a.Pity, 1)
	if !pets.PickupCore(&a, 1) || old.canRead(reload(a)) == nil {
		t.Fatal("rollback strands a companion")
	}
	a.Pets = nil
	if old.canRead(reload(a)) == nil {
		t.Fatal("rollback strands discovery after consumption")
	}
	t.Logf("%d core kinds verified across counter, pickup, reload and collection", len(ix.cores))
}

// Check every published encounter on the real graph. A valid isolated island
// must not silently become the only source of a quest item or bounty.
func TestHabitatObjectives(t *testing.T) {
	atlas, err := terrain.Load()
	if err != nil {
		t.Fatal(err)
	}
	entries, _, err := combat.Publication(atlas)
	if err != nil {
		t.Fatal(err)
	}
	missions, err := quests.Publication(atlas)
	if err != nil {
		t.Fatal(err)
	}
	roots := map[string]terrain.Cell{"057": {91, 110}}
	for _, z := range atlas.Zones() {
		for _, g := range atlas.Gates(z["map"]) {
			if _, ok := roots[g.To]; !ok {
				roots[g.To] = g.Arrival.Cell
			}
		}
	}
	type source struct {
		zone string
		kind int
		boss bool
	}
	seen := map[source]bool{}
	materials := map[int]bool{}
	for _, z := range atlas.Zones() {
		id := z["map"]
		start, ok := roots[id]
		if stop, station := atlas.Stop(id); !ok && station {
			start, ok = stop.Cell, true
		}
		if !ok {
			t.Fatal("no real arrival", id)
		}
		connected := reachable(atlas, id, start)
		for _, m := range entries {
			if m.Zone != id {
				continue
			}
			if !connected[m.Cell] {
				t.Fatal("unreachable encounter", m)
			}
			seen[source{id, m.Kind, m.Boss}] = true
			for _, d := range m.Drops {
				if d[1] > 0 {
					materials[d[0]] = true
				}
			}
		}
		for _, q := range missions {
			if q["map"] == id && !connected[q["cell"].(terrain.Cell)] {
				t.Fatal("unreachable quest", q["id"], id)
			}
		}
	}
	for _, q := range missions {
		for key, boss := range map[string]bool{"kill": false, "boss": true} {
			if k := q[key].(int); k != 0 && !seen[source{q["map"].(string), k, boss}] {
				t.Fatal("no matching quest target", q["id"], q["map"], k)
			}
		}
	}
	for _, k := range []int{178, 179, 180, 354, 355, 356, 357, 4418, 8624, 8627, 8630, 8633, 363, 365, 367, 4410, 4411, 4436} {
		if !materials[k] {
			t.Fatal("missing personal material", k)
		}
	}
	t.Logf("%d encounters, %d zone/species/boss keys, %d quest contacts", len(entries), len(seen), len(missions))
}
