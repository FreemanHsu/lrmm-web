package session

import (
	"reflect"
	"testing"
	"time"

	"lrmm/internal/maps"
	"lrmm/internal/store"
)

func TestGroupMoveAllOrNothing(t *testing.T) {
	a, err := maps.Load()
	if err != nil {
		t.Fatal(err)
	}
	l := lease{actor: store.Character{ID: "owner", Map: "057", EntryLayer: 254, Cell: maps.Cell{91, 110}}, service: &Service{atlas: a}, target: "m", solo: "a"}
	for i, id := range []string{"a", "b", "c"} {
		l.assets.Pets = append(l.assets.Pets, store.Pet{ID: id, Place: "team", Slot: i, HP: 5})
	}
	l.resetTeam()
	dst := maps.Cell{92, 110}
	if err := l.directPets([]string{"b"}, maps.Cell{90, 109}); err != nil {
		t.Fatal(err)
	}
	before := [3]petMotion{*l.trails["a"], *l.trails["b"], *l.trails["c"]}
	unchanged := func() {
		if l.solo != "a" || l.target != "m" || !reflect.DeepEqual(before, [3]petMotion{*l.trails["a"], *l.trails["b"], *l.trails["c"]}) {
			t.Fatal("partial motion or attack change")
		}
	}
	for _, ids := range [][]string{nil, {"a", "a"}, {"a", "foreign"}, {"a", "b", "c", "a"}, {"owner"}} {
		if l.directPets(ids, dst) == nil {
			t.Fatal(ids)
		}
		unchanged()
	}
	for _, cell := range []maps.Cell{{-1, 0}, {256, 0}, {179, 84}, {20, 20}} {
		if l.directPets([]string{"a", "b"}, cell) == nil {
			t.Fatal(cell)
		}
		unchanged()
	}
	l.assets.Pets[1].HP = 0
	if l.directPets([]string{"a", "b"}, dst) == nil {
		t.Fatal("dead")
	}
	unchanged()
	l.assets.Pets[1].HP = 2
	l.trails["b"].Pos.Cell = maps.Cell{-1, 0}
	if l.directPets([]string{"a", "b"}, dst) == nil {
		t.Fatal("unreachable")
	}
	l.trails["b"].Pos = before[1].Pos
	unchanged()
	if err := l.directPets([]string{"a", "b"}, dst); err != nil {
		t.Fatal(err)
	}
	if l.solo != "" || l.target != "" || l.trails["a"].Target != dst || l.trails["b"].Target != dst || !reflect.DeepEqual(*l.trails["c"], before[2]) {
		t.Fatal("bad selection")
	}
	if err := l.directPets([]string{"a", "b", "c"}, dst); err != nil || l.trails["c"].Target != dst {
		t.Fatal("three pets", err)
	}
}

func TestGroupMoveInputAndOwnership(t *testing.T) {
	ctx, db := t.Context(), database(t)
	s := New(db, world, time.Now, time.Minute)
	defer s.Close()
	token, _, _ := activePlayer(t, s, db)
	second, _, _ := activePlayer(t, s, db)
	deploy := func(owner string) string {
		l := s.leases[owner]
		play := func(action, target string, slot *int) {
			v := l.assets.Version
			r := Request{Epoch: l.state.Epoch, Version: l.state.Version, EntryGeneration: l.state.EntryGeneration, AssetVersion: &v, RequestID: nonce(), Action: action, Target: target, Slot: slot}
			check(t, s.Action(ctx, owner, "/api/game", r), 200, "")
		}
		play("pet_grant", "2", nil)
		id := l.assets.Pets[0].ID
		slot := 0
		play("pet_team", id, &slot)
		return id
	}
	mine, foreign := deploy(token), deploy(second)
	l := s.leases[token]
	x, y := 92, 110
	r := Request{Epoch: l.state.Epoch, Version: l.state.Version, EntryGeneration: l.state.EntryGeneration, InputSeq: 1, Action: "pet_group_move", Members: []string{mine, foreign}, X: &x, Y: &y}
	send := func() Result { return s.Action(ctx, token, "/api/move", r) }
	check(t, send(), 422, "BLOCKED")
	if l.pet(mine).Moving || s.leases[second].pet(foreign).Moving {
		t.Fatal("unauthorized move")
	}
	r.Members = []string{mine}
	check(t, send(), 409, "STALE_INPUT")
	r.InputSeq++
	r.EntryGeneration++
	check(t, send(), 409, "STALE_ENTRY")
	r.EntryGeneration--
	check(t, send(), 200, "")
	check(t, send(), 409, "STALE_INPUT")
	if !l.pet(mine).Moving || l.motion.Moving || s.leases[second].pet(foreign).Moving {
		t.Fatal("incorrect team")
	}
}
