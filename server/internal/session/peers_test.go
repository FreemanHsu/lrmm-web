package session

import (
	"encoding/json"
	"testing"
	"time"

	"lrmm/internal/combat"
	"lrmm/internal/maps"
	"lrmm/internal/store"
	sim "lrmm/internal/world"
)

// A changing crowd cannot extend the lifetime of private shop quotes.
func TestPeerOnlyImmutableSnapshot(t *testing.T) {
	a, err := maps.Load()
	if err != nil {
		t.Fatal(err)
	}
	now := time.Unix(1700000000, 0)
	s := &Service{atlas: a, now: func() time.Time { return now }, arena: combat.New(a)}
	c := store.Character{ID: "self", Level: 1, Map: "057", Cell: maps.Cell{100, 105}, EntryLayer: 254, Stats: store.Templates()[0].Stats, Gold: "1000"}
	l := &lease{actor: c, service: s, dirty: true, motion: sim.Motion{Pos: position(c)}}
	l.assets.Version = 1
	l.observe(now.UnixMilli())
	l.syncPeers(map[string]publicActor{})
	first := l.state
	encode := func(v any) string {
		b, e := json.Marshal(v)
		if e != nil {
			t.Fatal(e)
		}
		return string(b)
	}
	original := encode(first)
	quote := func(st Snapshot) string {
		return st.World["game"].(map[string]any)["economy"].(map[string]any)["shop"].(map[string]any)["quote"].(string)
	}
	old := quote(first)
	if old == "" {
		t.Fatal("missing quote")
	}
	for i := 1; i <= 6; i++ {
		now = now.Add(10 * time.Second)
		l.observe(now.UnixMilli())
		l.syncPeers(map[string]publicActor{"other": {actorFacts: actorFacts{ID: "other", Direction: i}}})
		if l.state.LastEventID != first.LastEventID+int64(i) || l.state.World["clock"].(map[string]int64)["server_tick"] != now.UnixMilli() {
			t.Fatal("event ordering")
		}
	}
	if quote(l.state) == old || encode(first) != original {
		t.Fatal("stale quote or mutation")
	}
	l.syncPeers(map[string]publicActor{})
	if len(l.state.World["entities"].(map[string]publicActor)) != 0 {
		t.Fatal("peer left")
	}
	l.contact = &npcContact{Expires: now.UnixMilli()}
	l.observe(now.UnixMilli())
	if l.contact != nil || !l.dirty {
		t.Fatal("idle contact survived its deadline")
	}
	l.assets.Version = 2
	l.actor.Gold = "1"
	l.dirty = true
	l.syncPeers(map[string]publicActor{})
	if l.state.World["game"].(map[string]any)["version"] != int64(2) || l.state.World["player"].(store.Character).Gold != "1" {
		t.Fatal("private refresh")
	}
}

func TestIdlePeerVisibility(t *testing.T) {
	pos := maps.Position{Map: "003", Cell: maps.Cell{30, 30}}
	actor := &lease{actor: store.Character{ID: "owner"}, motion: sim.Motion{Pos: pos}, trails: map[string]*petMotion{"pet": {Motion: sim.Motion{Pos: pos}}}}
	owner := publicActor{actorFacts: actorFacts{ID: "owner"}, Pets: []publicPet{{ID: "pet", Cell: pos.Cell}}}
	viewer := &lease{motion: sim.Motion{Pos: pos}, peers: map[string]publicActor{"owner": owner}}
	visible := func() bool { return viewer.samePeers([]int{0}, []*lease{actor}, []publicActor{owner}) }
	if !visible() {
		t.Fatal("unexpected change")
	}
	actor.trails["pet"].Pos.Cell[0] += sim.ViewRange + 1
	if visible() {
		t.Fatal("hidden pet")
	}
	actor.motion.Pos.Map = "057"
	if visible() {
		t.Fatal("absent owner")
	}
}
