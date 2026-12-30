package session

import (
	"lrmm/internal/store"
	"testing"
)

func TestFruitAndHarmonicaOutstanding(t *testing.T) {
	for _, kind := range []int{358, 359, 360, 362} {
		a := store.Assets{}
		p := payout{materialRolls: []int{kind, kind}}
		var row store.Settlement
		for i := 1; i <= 5; i++ {
			materialGuarantee(&a, p, &row)
			if i < 5 && (len(row.Drops) != 0 || a.MaterialMiss[kind] != i) {
				t.Fatal(i, a.MaterialMiss, row.Drops)
			}
		}
		if len(row.Drops) != 1 || row.Drops[0].Kind != kind || a.MaterialMiss != nil {
			t.Fatal(row, a.MaterialMiss)
		}
		a.Vault = []store.Item{{Kind: kind, Qty: 1, Bound: true}}
		if needsMaterial(a, kind) || materialOutstanding(a, kind) {
			t.Fatal("vault", kind)
		}
		a.Bag, a.Vault = a.Vault, nil
		if needsMaterial(a, kind) {
			t.Fatal("bag", kind)
		}
		a.Bag = nil
		q := 3
		if kind == 362 {
			q = 4
		}
		a.Quests = map[int]int{q: 1}
		if !needsMaterial(a, kind) {
			t.Fatal("active", kind)
		}
		a.Quests[q] = 2
		if needsMaterial(a, kind) || materialOutstanding(a, kind) {
			t.Fatal("completed", kind)
		}
	}
}

func TestTicketStartsOnPickup(t *testing.T) {
	s, ch := materialFixture(t)
	ch.Now = 160000
	drop := store.Drop{ID: "pass", Owner: ch.Hero.ID, Map: ch.Hero.Map, Cell: ch.Hero.Cell, Kind: store.PassKind, Qty: 1, Expires: ch.Now + 1, Protected: ch.Now - 1}
	s.drops[drop.ID] = drop
	for i := range 80 {
		ch.Assets.Bag = append(ch.Assets.Bag, store.Item{Slot: i, Kind: 170, Qty: 1})
	}
	if code := s.pickup(&ch, drop.ID, false); code != "FULL" || ch.Pickup != "" {
		t.Fatal(code)
	}
	ch.Assets.Bag = nil
	if code := s.pickup(&ch, drop.ID, false); code != "" {
		t.Fatal(code)
	}
	x := ch.Assets.Bag[0]
	if x.ExpiresAt != ch.Now+86400000 || !x.Bound {
		t.Fatal(x)
	}
	ch.Assets.Vault, ch.Assets.Bag = ch.Assets.Bag, nil
	if code := s.pickup(&ch, drop.ID, true); code != "PASS_HELD" {
		t.Fatal(code)
	}
	if !supplyChanged(ch.Assets, x.ExpiresAt-1, x.ExpiresAt) || supplyChanged(ch.Assets, x.ExpiresAt, x.ExpiresAt+1) {
		t.Fatal("idle expiry")
	}
	ch.Assets.MedicineReady = map[int]int64{4368: ch.Now + 316}
	clone := copyAssets(ch.Assets)
	clone.MedicineReady[4368]++
	if !supplyChanged(ch.Assets, ch.Now, ch.Now+316) || supplyChanged(clone, ch.Now, ch.Now+316) {
		t.Fatal("crossed dose clock")
	}
}
