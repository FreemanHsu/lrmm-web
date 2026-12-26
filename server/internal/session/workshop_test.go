package session

import (
	"lrmm/internal/economy"
	"lrmm/internal/store"
	"strconv"
	"testing"
	"time"
)

func TestWorkshopReceipt(t *testing.T) {
	ctx, db := t.Context(), database(t)
	s := New(db, world, time.Now, time.Hour)
	defer s.Close()
	token, _, _ := activePlayer(t, s, db)
	l := s.leases[token]
	ch := l.change(s.now().UnixMilli(), "controlled_workshop")
	ch.Op.RequestID, ch.Op.Digest = nonce(), nonce()
	ch.Hero.Gold = "10000"
	ch.Assets.Bag = []store.Item{{Kind: 5407, Qty: 90, ID: nonce(), Slot: 0}}
	if err := s.commit([]store.Change{ch}); err != nil {
		t.Fatal(err)
	}
	l.acceptGame(ch)
	play := func(r Request) Result { return s.Action(ctx, token, "/api/game", r) }
	walkToService(t, s, token, [2]int{100, 105})
	check(t, s.Workshop(ctx, token), 409, "NPC_REQUIRED")
	revision := chooseService(t, s, token, "shop", "workshop")
	var id string
	quote := func(action, target string) Request {
		res := s.Workshop(ctx, token)
		check(t, res, 200, "")
		q := res.Body.(map[string]any)
		if q["near"] != true {
			t.Fatal(q["near"])
		}
		v := q["version"].(int64)
		var cost economy.Preview
		if action == "craft" {
			cost = q["craft"].(map[int]economy.Preview)[230]
		} else {
			cost = q["enhance"].(map[string]economy.Preview)[id]
		}
		if cost.Kind != 230 || cost.Code != "" {
			t.Fatal(cost)
		}
		return Request{Epoch: 1, Version: 4, EntryGeneration: 1, ContactRevision: revision, AssetVersion: &v, RequestID: nonce(), Action: action, Target: target, Quote: q["quote"].(string), NPC: q["npc"].(string), Price: strconv.Itoa(cost.Fee), Amount: cost.Next, Confirm: true}
	}
	craft := quote("craft", "230")
	bad := craft
	bad.Price = "1"
	check(t, play(bad), 409, "PRICE_CHANGED")
	check(t, play(craft), 200, "")
	if !play(craft).Replayed() || l.actor.Gold != "9949" {
		t.Fatal("duplicate craft")
	}
	id = l.assets.Bag[1].ID
	s.roll = func(n int) int { return 0 }
	for range 7 {
		check(t, play(quote("enhance", id)), 200, "")
	}
	rolls := 0
	s.roll = func(n int) int { rolls++; return n - 1 }
	for i := 1; i <= 5; i++ {
		r := quote("enhance", id)
		before := l.actor.Gold
		result := make(chan Result, 2)
		for range 2 {
			go func() { result <- play(r) }()
		}
		a, b := <-result, <-result
		check(t, a, 200, "")
		check(t, b, 200, "")
		if a.Replayed() == b.Replayed() || rolls != min(i, 4) || l.actor.Gold == before {
			t.Fatal(i, rolls, before, l.actor.Gold)
		}
		check(t, s.Operation(ctx, token, r.RequestID), 200, "")
		saved, err := db.Assets(ctx, l.actor.ID)
		if err != nil {
			t.Fatal(err)
		}
		x := saved.Bag[1]
		if x.ID != id || x.Misses != i%5 || x.Upgrade != 7+i/5 {
			t.Fatal(x)
		}
	}
}
