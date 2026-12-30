package session

import (
	"reflect"
	"testing"

	"lrmm/internal/economy"
	"lrmm/internal/maps"
	"lrmm/internal/store"
)

func TestTownRangeAgreement(t *testing.T) {
	l := contactFixture(t)
	a := l.service.atlas
	for _, n := range maps.Towns() {
		placeAtTownNPC(t, l, n.Target)
		if !a.AtTown(n.Target, position(l.actor)) {
			t.Fatal("stand", n.Target)
		}
		for dx := -4; dx <= 4; dx++ {
			for dy := -4; dy <= 4; dy++ {
				c := l.actor
				c.Cell = maps.Cell{n.Foot[0] + dx, n.Foot[1] + dy}
				if a.AtTown(n.Target, position(c)) != economy.NearTown(a, c, n) {
					t.Fatalf("durable and scene ranges differ at %s %v", n.Target, position(c))
				}
			}
		}
	}
}

func TestTownHomeAndScrolls(t *testing.T) {
	l := contactFixture(t)
	a := l.service.atlas
	count := 0
	for _, n := range maps.Towns() {
		if !n.Allows("home") {
			continue
		}
		count++
		placeAtTownNPC(t, l, n.Target)
		ch := store.Change{Hero: l.actor, Assets: store.Assets{Bank: "876"}}
		ch.Hero.Gold = "125"
		if n.Map == "057" {
			ch.Assets.Home = "059"
		}
		before := ch
		r := Request{NPC: n.Target, Action: "set_home", Target: n.Map}
		if code := townAction(a, &ch, r); code != "CONFIRM_HOME" || !reflect.DeepEqual(ch, before) {
			t.Fatal(n.Target, code)
		}
		r.Confirm = true
		dest := maps.Home(n.Map)
		if code := townAction(a, &ch, r); code != "" || maps.Home(ch.Assets.Home) != dest || !reflect.DeepEqual(ch.Hero, before.Hero) || ch.Assets.Bank != "876" || ch.Assets.Home == "057" {
			t.Fatal(n.Target, code)
		}
		if code := townAction(a, &ch, r); code != "SAME_HOME" {
			t.Fatal(n.Target, code)
		}
		ch.Hero.Map = "003"
		dead := ch
		dead.Hero.Stats.HP = 0
		recoverHero(&dead)
		if position(dead.Hero) != dest || dead.Hero.Stats.HP <= 0 || dead.Assets.Home != ch.Assets.Home {
			t.Fatal(n.Target, "death")
		}
		for _, k := range []int{431, 8593} {
			next := ch
			next.Assets.Bag = []store.Item{{ID: "return", Kind: k, Qty: 1, Bound: true}}
			cmd := economy.Command{Action: "use", Target: "return"}
			if k == 8593 {
				if code := economy.Apply(a, &next, cmd); code != "CONFIRM_RETURN" || len(next.Assets.Bag) != 1 {
					t.Fatal(n.Target, k, code)
				}
				cmd.Confirm = true
			}
			want := dest
			if k == 431 {
				want = maps.Home("")
			}
			if code := economy.Apply(a, &next, cmd); code != "" || position(next.Hero) != want || len(next.Assets.Bag) != 0 || next.Assets.Home != ch.Assets.Home {
				t.Fatal(n.Target, k, code)
			}
		}
	}
	if count != 7 {
		t.Fatal(count)
	}
}

func TestTownAllJourneys(t *testing.T) {
	l := contactFixture(t)
	a := l.service.atlas
	count, paid := 0, 0
	for _, n := range maps.Towns() {
		if len(n.Choices) == 0 {
			continue
		}
		placeAtTownNPC(t, l, n.Target)
		for _, d := range n.Choices {
			count++
			ch := store.Change{Hero: l.actor, Now: 12, Assets: store.Assets{Home: "060", Bank: "15", BoundGold: 2}}
			ch.Hero.Gold = "313"
			ch.Hero.Level = 1
			r := Request{Action: "journey", NPC: n.Target, Target: d.Map}
			reject := func(code string) {
				t.Helper()
				old := ch
				if got := townAction(a, &ch, r); got != code || !reflect.DeepEqual(old, ch) {
					t.Fatalf("%s/%s got %q want %q", n.Target, d.Map, got, code)
				}
			}
			reject("CONFIRM_PASSAGE")
			r.Confirm = true
			reject("PRICE_CHANGED")
			r.Price = "0"
			if n.Item != 0 {
				paid++
				pass := store.Item{ID: "live", Qty: 1, Kind: 8178, Bound: true, ExpiresAt: 13}
				r.Key = pass.ID
				ch.Assets.Vault = []store.Item{pass}
				reject("PASS_REQUIRED")
				ch.Assets.Vault = nil
				ch.Assets.Bag = []store.Item{pass}
				ch.Now = 13
				reject("PASS_EXPIRED")
				ch.Now = 12
				r.Key = "other"
				reject("PASS_REQUIRED")
				r.Key = pass.ID
			} else {
				r.Key = "fake"
				reject("INVALID_TARGET")
				r.Key = ""
			}
			if n.ID == 283 {
				ch.Hero.Level = 201
				reject("INVALID_LEVEL")
				ch.Hero.Level = 200
			}
			before := ch
			if code := townAction(a, &ch, r); code != "" || !reflect.DeepEqual(ch.Hero, at(before.Hero, d.Position)) || !reflect.DeepEqual(ch.Assets, before.Assets) || ch.TownPass != r.Key || ch.TownOrigin != position(before.Hero) || ch.TownTarget != n.Target {
				t.Fatal(n.Target, d.Map, code)
			}
		}
	}
	if count != 70 || paid != 57 {
		t.Fatal(count, paid)
	}
}
