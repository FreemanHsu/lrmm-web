package session

import (
	"testing"
	"time"
)

func TestStationPriceAndReceipt(t *testing.T) {
	ctx, db := t.Context(), database(t)
	s := New(db, world, time.Now, time.Minute)
	defer s.Close()
	token, _, drop := activePlayer(t, s, db)
	defer drop()
	play := func(r Request) Result { return s.Action(ctx, token, "/api/game", r) }
	v := int64(0)
	trip := Request{Epoch: 1, Version: 4, EntryGeneration: 1, AssetVersion: &v, Action: "travel", Target: "111", Price: "40", RequestID: nonce()}
	check(t, play(trip), 409, "NPC_REQUIRED")
	trip.ContactRevision = chooseService(t, s, token, "travel", "travel")
	check(t, play(trip), 409, "INSUFFICIENT_GOLD")
	grant := trip
	grant.ContactRevision = 0
	grant.Action, grant.Target, grant.Price, grant.RequestID = "grant", "gold", "", nonce()
	check(t, play(grant), 200, "")
	v++
	trip.RequestID = nonce()
	stale := trip
	stale.Price = "39"
	check(t, play(stale), 409, "PRICE_CHANGED")
	stale.Price, stale.Target, stale.RequestID = "40", "112", nonce()
	check(t, play(stale), 409, "INVALID_TARGET")
	l := s.leases[token]
	verify := func(zone, gold string, version int64) {
		t.Helper()
		dest, ok := s.atlas.Stop(zone)
		list, err := db.List(ctx, l.account)
		if err != nil || !ok || len(list) != 1 || position(list[0]) != dest || list[0].Gold != gold || position(l.actor) != dest || l.actor.Gold != gold || l.assets.Version != version {
			t.Fatalf("station mismatch: %v %v %s %d", err, list, l.actor.Map, l.assets.Version)
		}
	}
	verify("057", "1000", 1)
	check(t, play(trip), 200, "")
	replay := play(trip)
	check(t, replay, 200, "")
	if !replay.Replayed() {
		t.Fatal("missing receipt after changing maps")
	}
	verify("111", "960", 2)
	tampered := trip
	tampered.Target = "130"
	check(t, play(tampered), 409, "ID_CONFLICT")
	trip.RequestID = nonce()
	check(t, play(trip), 409, "STALE_ENTRY")
	v++
	trip.EntryGeneration, trip.Target, trip.Price, trip.RequestID = 2, "057", "0", nonce()
	check(t, play(trip), 409, "STALE_NPC")
	trip.ContactRevision = chooseService(t, s, token, "travel", "travel")
	check(t, play(trip), 200, "")
	verify("057", "960", 3)
}
