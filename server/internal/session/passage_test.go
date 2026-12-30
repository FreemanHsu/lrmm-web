package session

import (
	"lrmm/internal/maps"
	"lrmm/internal/store"
	"reflect"
	"testing"
	"time"
)

func TestSpareRingRequiresManualPickup(t *testing.T) {
	s := New(nil, world, time.Now, time.Minute)
	defer s.Close()
	c := store.Character{Map: "023", Cell: maps.Cell{222, 64}, ID: "1"}
	ground := store.Drop{Kind: 170, ID: "first", Owner: "1", Cell: c.Cell, Map: c.Map, Qty: 1, Protected: 30000, Expires: 120000}
	s.drops[ground.ID] = ground
	ch := store.Change{Hero: c}
	if got := s.pickup(&ch, ground.ID, true); got != "" || len(ch.Assets.Bag) != 1 {
		t.Fatal("first ring", got)
	}
	kept := ch.Assets.Bag[0]
	ground.ID = "second"
	s.drops[ground.ID] = ground
	for _, inVault := range []bool{false, true} {
		ch = store.Change{Hero: c}
		if inVault {
			ch.Assets.Vault = []store.Item{kept}
		} else {
			ch.Assets.Bag = []store.Item{kept}
		}
		before := copyAssets(ch.Assets)
		ch.Assets = copyAssets(ch.Assets)
		if got := s.pickup(&ch, ground.ID, true); got != "RING_HELD" || ch.Pickup != "" || !reflect.DeepEqual(before, ch.Assets) {
			t.Fatal("took a duplicate automatically", got)
		}
		if got := s.pickup(&ch, ground.ID, false); got != "" || ch.Pickup != ground.ID ||
			len(ch.Assets.Bag)+len(ch.Assets.Vault) != 2 || ch.Assets.Bag[len(ch.Assets.Bag)-1].ID == kept.ID {
			t.Fatal("intended spare", got)
		}
	}
}

func TestRingContactScope(t *testing.T) {
	l := contactFixture(t)
	stand := func(cell maps.Cell) { l.actor.Cell = cell; l.motion.Pos = position(l.actor); l.refreshContact() }
	stand(maps.Cell{146, 93})
	n := openService(t, l, "passage:229", "to:060")
	r := Request{Action: "passage", Target: "060", NPC: n.Target, Key: "id", Confirm: true, Price: "500", ContactRevision: n.Revision}
	if l.checkService(r) != "TOO_FAR" {
		t.Fatal("remote trip")
	}
	stand(maps.Cell{159, 95})
	if l.checkService(r) != "TOO_FAR" {
		t.Fatal("through wall")
	}
	stand(maps.Cell{159, 93})
	if code := l.checkService(r); code != "" {
		t.Fatal(code)
	}
	for _, bad := range []Request{{Action: "travel"}, {Action: "passage", NPC: n.Target, Target: "063"}, {Action: "passage", NPC: "passage:230", Target: "060"}} {
		bad.ContactRevision = r.ContactRevision
		if l.checkService(bad) == "" {
			t.Fatal("cross-menu", bad.Action)
		}
	}
	stand(maps.Cell{159, 95})
	stand(maps.Cell{159, 93})
	if l.checkService(r) != "STALE_NPC" {
		t.Fatal("returned stale contact")
	}
	r.ContactRevision = openService(t, l, n.Target, "to:060").Revision
	l.service.now = func() time.Time { return time.Unix(1000, 0).Add(contactTTL) }
	if l.checkService(r) != "STALE_NPC" {
		t.Fatal("contact past TTL")
	}
}

func TestPassageAuthority(t *testing.T) {
	l := contactFixture(t)
	a := l.service.atlas
	for _, ticket := range []bool{false, true} {
		now := int64(123456)
		r := Request{Action: "passage", NPC: "passage:229", Target: "060", Price: "500", Key: "show", Confirm: true}
		c := store.Change{Now: now, Hero: l.actor}
		c.Hero.Cell, c.Hero.Gold = maps.Cell{160, 93}, "500"
		x := store.Item{Kind: 170, ID: "show", Qty: 1}
		missing := "RING_REQUIRED"
		if ticket {
			r.NPC, r.Target, r.Price = "passage:300", "116", "0"
			c.Hero.Map, c.Hero.EntryLayer, c.Hero.Cell = "113", 151, maps.Cell{65, 43}
			x.Kind, x.ExpiresAt, x.Bound = 8178, now+1, true
			missing = "PASS_REQUIRED"
		}
		c.Assets.BoundGold = 200
		c.Assets.Vault = []store.Item{x}
		reject := func(input Request, want string) {
			t.Helper()
			copy := c
			if code := passage(a, &copy, input); code != want || !reflect.DeepEqual(c, copy) {
				t.Fatal(want, code, c, copy)
			}
		}
		reject(r, missing)
		c.Assets.Bag, c.Assets.Vault = c.Assets.Vault, nil
		bad := r
		bad.Confirm = false
		reject(bad, "CONFIRM_PASSAGE")
		bad = r
		bad.Key = "wrong"
		reject(bad, missing)
		bad = r
		bad.Price = "1"
		reject(bad, "PRICE_CHANGED")
		bad = r
		bad.Target = "070"
		reject(bad, "INVALID_TARGET")
		if ticket {
			c.Now++
			reject(r, "PASS_EXPIRED")
			c.Now--
		} else {
			c.Hero.Gold = "499"
			reject(r, "INSUFFICIENT_GOLD")
			c.Hero.Gold = "500"
		}
		if code := passage(a, &c, r); code != "" {
			t.Fatal(code)
		}
		if c.Hero.Map != r.Target || c.Assets.Bag[0] != x || c.Hero.PositionRevision != 1 {
			t.Fatal(c)
		}
		if ticket {
			if c.Hero.Gold != "500" || c.Hero.Cell != [2]int{209, 120} || c.Hero.EntryLayer != 254 || c.Assets.BoundGold != 200 {
				t.Fatal(c)
			}
		} else if c.Hero.Gold != "0" || c.Hero.Cell != [2]int{69, 79} || c.Hero.EntryLayer != 253 || c.Assets.BoundGold != 0 {
			t.Fatal(c)
		}
	}
}
