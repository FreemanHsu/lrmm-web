package store

import "testing"

func TestDurableBookPayments(t *testing.T) {
	b := Item{Kind: 3316, Qty: 1, ID: "book", Bound: true}
	h := Item{Kind: 431, Qty: 1, ID: "other", Slot: 1}
	a := Assets{Bag: []Item{b, h}, Pets: []Pet{{ID: "a", Kind: 2, Place: "pocket", Level: 1, HP: 1}, {ID: "b", Kind: 85, Place: "pocket", Level: 3, HP: 1, Slot: 1}}}
	a.RememberRoster()
	next := a
	next.Bag = []Item{h}
	next.MixXP = map[int]int{1: 1}
	next.MixMiss = map[string]int{"2+85": 1}
	keys := [2]string{"a", "b"}
	if persistentMix(a, next, keys) {
		t.Fatal("bound cost lost")
	}
	next.MixBound = map[string]bool{"2+85": true}
	if !persistentMix(a, next, keys) {
		t.Fatal("valid book payment denied")
	}
	for _, bag := range [][]Item{nil, {b}, {b, h}, {h, h}} {
		next.Bag = bag
		if persistentMix(a, next, keys) {
			t.Fatal("invalid payment", bag)
		}
	}
	next.Bag = []Item{h}
	a.MixMiss = map[string]int{"2+85": 1}
	next.MixMiss["2+85"] = 2
	if persistentMix(a, next, keys) {
		t.Fatal("charged book on retry")
	}
}

func TestMixCostAndGuaranteedBook(t *testing.T) {
	old := Assets{Bag: []Item{{ID: "book", Kind: 3316, Qty: 1, Bound: true}}, Pets: []Pet{{ID: "a", Kind: 2}, {ID: "b", Kind: 85}}, MixXP: map[int]int{1: 28}, BoundGold: 100}
	ids := [2]string{"a", "b"}
	next := Assets{MixMiss: map[string]int{"2+85": 1}}
	if _, ok := mixPayment(old, next, "2+85", 1); ok {
		t.Fatal("miss on certain book attempt")
	}
	if validMixCharge(old, next, ids, 100, 1) || !validMixCharge(old, next, ids, 100, 0) {
		t.Fatal("first attempt fee")
	}
	old.MixMiss = next.MixMiss
	next.BoundGold = 75
	if validMixCharge(old, next, ids, 100, 0) || !validMixCharge(old, next, ids, 100, 75) {
		t.Fatal("retry fee")
	}
}
