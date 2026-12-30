package store

import (
	"bytes"
	"encoding/json"
	"testing"
)

func TestSupplySaveCompatibility(t *testing.T) {
	var a Assets
	if err := json.Unmarshal([]byte(`{"bag":[{"id":"old","kind":431,"qty":1,"slot":0}]}`), &a); err != nil || !CompatibleInventory(a) {
		t.Fatal(err, a)
	}
	raw, err := json.Marshal(a)
	if err != nil || bytes.Contains(raw, []byte("expires_at")) || bytes.Contains(raw, []byte("medicine_ready")) {
		t.Fatal("legacy assets unexpectedly require clocks", err, string(raw))
	}
	a.Vault = []Item{{ID: "ticket", Kind: PassKind, Bound: true, Qty: 1, Slot: 79, ExpiresAt: 1234}}
	a.MedicineReady = map[int]int64{4368: 716}
	raw, err = json.Marshal(a)
	var back Assets
	if err != nil || json.Unmarshal(raw, &back) != nil || !CompatibleInventory(back) || back.MedicineReady[4368] != 716 ||
		!HasValidPass(back, 1233) || HasValidPass(back, 1234) || back.Vault[0] != a.Vault[0] {
		t.Fatal("clock round trip", err, string(raw))
	}
	for _, bad := range []map[int]int64{{8344: 1}, {3704: 3}, {4368: 0}, {4376: -1}, {4376: 1 << 53}} {
		back.MedicineReady = bad
		if CompatibleInventory(back) {
			t.Error("unexpected timer", bad)
		}
	}
}

func TestSupplyInstanceRules(t *testing.T) {
	for _, x := range []Item{
		{Kind: PassKind, Qty: 1, Bound: true}, {Kind: PassKind, Qty: 1, ExpiresAt: 1},
		{Kind: PassKind, Qty: 2, Bound: true, ExpiresAt: 1}, {Kind: PassKind, Qty: 1, Bound: true, ExpiresAt: 1 << 53},
		{Kind: PassKind, Qty: 1, Bound: true, ExpiresAt: 1, WornMS: 1}, {Kind: 4368, Qty: 1, ExpiresAt: 1},
		{Kind: 806, Qty: 2}, {Kind: 3316, Qty: 2}, {Kind: 170, Qty: 2}, {Kind: 5910, Qty: 2},
	} {
		x.ID = "x"
		if CompatibleInventory(Assets{Bag: []Item{x}}) || CompatibleInventory(Assets{Vault: []Item{x}}) {
			t.Error("bad instance", x)
		}
	}
	for _, kind := range []int{358, 359, 360, 362, 3704, 3705, 8115, 3316, PassKind} {
		if TradeableItem(Item{ID: "x", Kind: kind, Qty: 1}) {
			t.Error("tradeable despite restriction", kind)
		}
	}
	for _, kind := range []int{4368, 4376, 8593, 806, 5910, 5921, 170} {
		x := Item{ID: "x", Kind: kind, Qty: 1}
		if !TradeableItem(x) {
			t.Error("ordinary transferable item", kind)
		}
		x.Bound = true
		if TradeableItem(x) {
			t.Error("bound transfer", kind)
		}
	}
}

func TestSupplyTradePreservesOwnersClock(t *testing.T) {
	order, before := tradeSample()
	before[0].Assets.Bag[0].Kind = 4368
	before[0].Assets.MedicineReady = map[int]int64{4368: 1550}
	before[1].Assets.MedicineReady = map[int]int64{4368: 1298}
	after, err := PlanTrade(order, before)
	if err != nil || after[0].Assets.MedicineReady[4368] != 1550 || after[1].Assets.MedicineReady[4368] != 1298 ||
		after[1].Assets.Bag[0].Kind != 4368 {
		t.Fatal("stack split moved the clock", err)
	}
	after[0].Assets.MedicineReady[4368]++
	after[1].Assets.MedicineReady[4368]++
	if before[0].Assets.MedicineReady[4368] != 1550 || before[1].Assets.MedicineReady[4368] != 1298 {
		t.Fatal("trade result mutates prior clocks")
	}
	for _, kind := range []int{358, 359, 360, 362, 3704, 3705, 8115, 3316, PassKind} {
		x := &before[0].Assets.Bag[0]
		x.Kind = kind
		x.Qty = 1
		if kind == PassKind {
			x.Bound = true
			x.ExpiresAt = 1
		}
		order.Sides[0].Offer.Items[0].Qty = 1
		if _, err = PlanTrade(order, before); Code(err) != "BOUND_ASSET" {
			t.Error(kind, err)
		}
	}
}
