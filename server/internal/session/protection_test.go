package session

import (
	"bytes"
	"encoding/json"
	"reflect"
	"testing"
	"time"

	"lrmm/internal/store"
)

func TestProtectionQuotePrivacy(t *testing.T) {
	l, peer := contactFixture(t), contactFixture(t)
	l.actor.Level, l.actor.Gold = 1, "0"
	peer.actor.ID, peer.actor.Gold = "peer", "0"
	p := store.Pet{ID: nonce(), Kind: 2, Place: "pocket", Level: 1, HP: 10, MaxHP: 10, MaxMP: 5}
	l.assets.Pets = []store.Pet{p}
	open := func() *bargain {
		b := &bargain{terms: trading{From: l.actor.ID, Phase: "open", Revision: 1, Sides: make([]quote, 2), Expires: 60000}}
		b.order.ID = nonce()
		for i, side := range []*lease{l, peer} {
			b.order.Sides[i] = store.TradeSide{CharacterID: side.actor.ID, AssetVersion: side.assets.Version, Epoch: side.state.Epoch}
			side.trade = b
		}
		return b
	}
	offer := func(owner, other *lease) Result {
		r := Request{Action: "offer", Offer: &store.TradeOffer{Pets: []string{p.ID}}}
		return l.service.negotiate(t.Context(), owner, other, owner.trade, r, "hash", 1)
	}
	b := open()
	if result := offer(l, peer); result.Status != 0 || len(b.terms.Sides[0].Pets) != 1 {
		t.Fatal("expected a valid opening offer", result)
	}
	r := Request{Action: "pet_protect", Target: p.ID}
	ch := l.change(2, r.Action)
	if l.checkService(r) != "" || l.petCommand(&ch, r) != "" {
		t.Fatal("protection required an NPC")
	}
	l.acceptGame(ch)
	if l.trade != nil || peer.liveTrade(3) != nil || !l.assets.Pets[0].Protected {
		t.Fatal("protection did not withdraw the previous offer")
	}
	b = open()
	check(t, offer(l, peer), 409, "PET_PROTECTED")
	check(t, offer(peer, l), 403, "NOT_OWNED")
	if b.terms.Revision != 1 || !emptyOrder(b.order) || len(b.terms.Sides[0].Pets)+len(b.terms.Sides[1].Pets) != 0 {
		t.Fatal("rejected offer became visible")
	}
	l.assets.Pets[0].Place = "team"
	l.resetTeam()
	public := l.publicPets()
	raw, err := json.Marshal(public)
	if err != nil || len(public) != 1 || bytes.Contains(raw, []byte("protected")) {
		t.Fatal("private flag in public roster", string(raw), err)
	}
}

func TestProtectionReplayPostgres(t *testing.T) {
	ctx, db := t.Context(), database(t)
	s := New(db, world, time.Now, time.Hour)
	defer s.Close()
	token, _, _ := activePlayer(t, s, db)
	other, _, _ := activePlayer(t, s, db)
	l := s.leases[token]
	request := func(action, id string) Request {
		v := l.assets.Version
		return Request{Epoch: 1, Version: 4, EntryGeneration: 1, AssetVersion: &v, RequestID: nonce(), Action: action, Target: id}
	}
	play := func(r Request) Result { return s.Action(ctx, token, "/api/game", r) }
	check(t, play(request("pet_grant", "2")), 200, "")
	id := l.assets.Pets[0].ID
	lock := request("pet_protect", id)
	results := make(chan Result, 2)
	for range 2 {
		go func() { results <- play(lock) }()
	}
	first, second := <-results, <-results
	check(t, first, 200, "")
	check(t, second, 200, "")
	if first.Replayed() == second.Replayed() || l.assets.Version != 2 || !l.assets.Pets[0].Protected {
		t.Fatal("concurrent protection applied twice or lost")
	}
	check(t, s.Operation(ctx, other, lock.RequestID), 404, "NOT_FOUND")
	foreign := lock
	zero := int64(0)
	foreign.AssetVersion = &zero
	check(t, s.Action(ctx, other, "/api/game", foreign), 409, "INVALID_TARGET")
	stale := lock
	stale.Action, stale.Confirm = "pet_unprotect", true
	check(t, play(stale), 409, "ID_CONFLICT")
	stale.RequestID = nonce()
	check(t, play(stale), 409, "STALE_ASSETS")
	unlock := request("pet_unprotect", id)
	check(t, play(unlock), 409, "CONFIRM_UNPROTECT")
	check(t, s.Operation(ctx, token, unlock.RequestID), 404, "NOT_FOUND")
	unlock.Confirm = true
	check(t, play(unlock), 200, "")
	if p := l.assets.Pets[0]; p.Protected || !p.Bound {
		t.Fatal("unlock lost binding", p)
	}
	check(t, play(request("pet_protect", id)), 200, "")
	replayed := play(unlock)
	check(t, replayed, 200, "")
	saved, err := db.Assets(ctx, l.actor.ID)
	if err != nil || !replayed.Replayed() || !reflect.DeepEqual(saved, l.assets) || saved.Version != 4 || !saved.Pets[0].Protected {
		t.Fatal("late unlock superseded a newer lock", err, saved)
	}
}
