package session

import (
	"testing"
	"time"
)

func TestTownContactStateAfterHTTP(t *testing.T) {
	ctx, db := t.Context(), database(t)
	s := New(db, world, time.Now, time.Hour)
	defer s.Close()
	token, _, drop := activeAccount(t, s, user(t, db))
	defer drop()
	walkToService(t, s, token, [2]int{100, 105})
	l := s.leases[token]
	before := l.assets.Version
	revision := chooseService(t, s, token, "merchant:90", "buy")
	view := func() (map[string]any, map[string]any) {
		state := snapshot(t, s.State(ctx, token))
		g := state.World["game"].(map[string]any)
		return g, g["economy"].(map[string]any)
	}
	g, e := view()
	if g["contact_seq"] != revision || g["contact"].(npcContact).Branch != "buy" || e["counter"].(map[string]any)["quote"] == "" {
		t.Fatal("missing projected quote")
	}
	r := Request{Epoch: l.state.Epoch, EntryGeneration: l.state.EntryGeneration, Action: "close", ContactRevision: revision, Target: "merchant:90"}
	check(t, s.Action(ctx, token, "/api/npc", r), 200, "")
	g, e = view()
	if g["contact_seq"].(int64) <= revision || g["contact"] != nil || e["counter"] != nil || l.assets.Version != before {
		t.Fatal("stale projected contact")
	}
	check(t, s.Action(ctx, token, "/api/npc", r), 409, "STALE_NPC")
}
