package session

import (
	"lrmm/internal/store"
	"testing"
	"time"
)

func TestTradeBoundaries(t *testing.T) {
	ctx, db := t.Context(), database(t)
	now := time.Now()
	s := New(db, world, func() time.Time { return now }, time.Hour)
	defer s.Close()
	a, motion, stop := activePlayer(t, s, db)
	b, _, _ := activePlayer(t, s, db)
	c, _, _ := activePlayer(t, s, db)
	view := func(token string) trading {
		t.Helper()
		r := s.Action(ctx, token, "/api/social/view", Request{Epoch: 1, EntryGeneration: 1})
		check(t, r, 200, "")
		return r.Body.(socialPage).Trade
	}
	send := func(token string, r Request) Result { return s.Action(ctx, token, "/api/trade", r) }
	command := func(action string, v trading) Request {
		return Request{Action: action, Epoch: 1, EntryGeneration: 1, RequestID: nonce(), TradeVersion: v.Revision, Key: v.ID}
	}
	invite := func() {
		t.Helper()
		r := command("invite", trading{})
		r.Target = view(b).Self
		check(t, send(a, r), 200, "")
		check(t, send(a, r), 200, "")
		r.Target = view(c).Self
		check(t, send(a, r), 409, "ID_CONFLICT")
		check(t, send(c, command("accept", view(b))), 409, "TRADE_STALE")
	}
	invite()
	accept := command("accept", view(b))
	now = now.Add(60 * time.Second)
	check(t, send(b, accept), 409, "TRADE_STALE")
	invite()
	check(t, send(b, command("accept", view(b))), 200, "")
	check(t, send(a, command("lock", view(a))), 409, "INVALID_TRADE")
	now = now.Add(180 * time.Second)
	if view(a).Phase != "idle" || view(b).ID != "" {
		t.Fatal("expiry")
	}
	invite()
	stop()
	subscribe(t, s, a)
	if view(b).Phase != "idle" {
		t.Fatal("held across last-stream disconnect")
	}
	invite()
	check(t, send(b, command("accept", view(b))), 200, "")
	v := view(a)
	r := command("offer", v)
	r.Offer = &store.TradeOffer{GP: 1}
	check(t, send(a, r), 409, "INSUFFICIENT_GOLD")
	check(t, s.Action(ctx, a, "/api/move", motion), 200, "")
	for range 10 {
		now = now.Add(time.Second / 20)
		s.step()
	}
	check(t, send(b, command("confirm", v)), 409, "TRADE_STALE")
	if view(b).ID != "" || len(view(a).History) != 0 {
		t.Fatal("movement kept the quote")
	}
}
