package session

import (
	"testing"
	"time"

	"lrmm/internal/combat"
	"lrmm/internal/store"
)

func TestEventBatchOnlyOnFirstLiveOwnerSnapshot(t *testing.T) {
	stream := make(chan Event, 2)
	l := lease{streams: map[chan Event]struct{}{stream: {}}, state: Snapshot{Ready: true, LastEventID: 7, World: map[string]any{"game": map[string]any{"version": int64(5)}}}}
	l.assets.Version = 5
	l.effects = []combat.Effect{personal("heal", "7", 0), personal("level", "7", 2)}
	l.publish("world", "")
	l.publish("world", "")
	first, second := <-stream, <-stream
	batch := first.State.World["game"].(map[string]any)["combat_events"].([]combatEvent)
	if len(batch) != 2 || batch[0].ID != "8:0" || batch[1].ID != "8:1" || batch[1].Version != 5 {
		t.Fatal(batch)
	}
	for _, s := range []Snapshot{second.State, l.state} {
		if _, found := s.World["game"].(map[string]any)["combat_events"]; found {
			t.Fatal("effects replayed")
		}
	}
	l.effects = []combat.Effect{personal("stop", "7", 0)}
	delete(l.streams, stream)
	l.publish("world", "")
	if len(l.effects) > 0 {
		t.Fatal("events kept while disconnected")
	}
}

func TestEffectsClearOnTravelAndRetainOnlyRevival(t *testing.T) {
	l := lease{actor: store.Character{ID: "1", Map: "003", Level: 1}, service: &Service{drops: map[string]store.Drop{"d": {ID: "d", Qty: 2, Kind: 376}}}}
	ch := store.Change{Hero: l.actor, Pickup: "d"}
	ch.Hero.Level = 3
	ch.Assets.Points = 4
	l.settlementEffects(ch)
	if len(l.effects) != 2 || l.effects[0].Amount != 3 || l.effects[0].Points != 4 || l.effects[1].Resource != 376 || l.effects[1].Amount != 2 {
		t.Fatal(l.effects)
	}
	ch.Hero.Map = "057"
	l.settlementEffects(ch)
	if len(l.effects) != 0 {
		t.Fatal("entry retained old combat")
	}
	ch.Reason, ch.ReviveFee = "revival", 50
	l.settlementEffects(ch)
	if len(l.effects) != 1 || l.effects[0].Kind != "revive" || l.effects[0].Amount != 50 {
		t.Fatal(l.effects)
	}
}

func TestEffectStreamCommittedOnly(t *testing.T) {
	ctx, db := t.Context(), database(t)
	s := New(db, world, time.Now, time.Minute)
	defer s.Close()
	token, _, _ := activePlayer(t, s, db)
	observer, _, _ := activePlayer(t, s, db)
	events, _ := subscribe(t, s, token)
	others, _ := subscribe(t, s, observer)
	l := s.leases[token]
	request := func(action, key, target string) Request {
		version := l.assets.Version
		return Request{Epoch: l.state.Epoch, EntryGeneration: l.state.EntryGeneration, Version: l.state.Version, AssetVersion: &version, RequestID: nonce(), Action: action, Key: key, Target: target}
	}
	play := func(r Request) Result { return s.Action(ctx, token, "/api/game", r) }
	read := func(stream <-chan Event) []combatEvent {
		var out []combatEvent
		for len(stream) > 0 {
			e := <-stream
			batch, _ := e.State.World["game"].(map[string]any)["combat_events"].([]combatEvent)
			out = append(out, batch...)
		}
		return out
	}
	check(t, play(request("cast", "heal", "")), 409, "SKILL_UNLEARNED")
	check(t, play(request("grant", "", "gold")), 200, "")
	check(t, play(request("learn", "heal", "")), 200, "")
	if len(read(events)) != 0 {
		t.Fatal("non-combat receipt counted as effect")
	}
	cast := request("cast", "heal", "")
	check(t, play(cast), 200, "")
	if !play(cast).Replayed() {
		t.Fatal("cast replay")
	}
	accepted := read(events)
	if len(accepted) != 1 || accepted[0].Kind != "cast" || accepted[0].Version != l.assets.Version {
		t.Fatal(accepted)
	}
	for range 12 {
		s.step()
	}
	applied := read(events)
	if len(applied) != 1 || applied[0].Kind != "heal" || applied[0].Amount != 0 || applied[0].Version != l.assets.Version || applied[0].ID == accepted[0].ID {
		t.Fatal(applied)
	}
	if len(read(others)) > 0 {
		t.Fatal("observer got private effects")
	}
	snap := snapshot(t, s.State(ctx, token))
	if _, ok := snap.World["game"].(map[string]any)["combat_events"]; ok {
		t.Fatal("state replayed effect")
	}
}
