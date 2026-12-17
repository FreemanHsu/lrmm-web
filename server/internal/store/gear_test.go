package store

import (
	"encoding/json"
	"testing"
)

func TestGearIdentityTrade(t *testing.T) {
	order, states := tradeSample()
	original := Item{ID: states[0].Assets.Bag[1].ID, Kind: 230, Qty: 1, Slot: 0, Upgrade: 9, Misses: 4}
	states[0].Assets.Bag[1] = original
	plan, err := planTrade(order, states)
	check(t, err)
	got := plan.after[1].Assets.Bag[1]
	got.Slot = original.Slot
	if got != original || plan.record.Sides[0].Items[1] != original {
		t.Fatal(got)
	}
	states[0].Assets.Bag[1].Bound = true
	if _, err := PlanTrade(order, states); Code(err) != "BOUND_ASSET" {
		t.Fatal(err)
	}
	for _, x := range []Item{
		{ID: "a", Kind: 230, Qty: 1, Upgrade: 11},
		{ID: "a", Kind: 230, Qty: 1, Upgrade: 10, Misses: 1},
		{ID: "a", Kind: 230, Qty: 1, Upgrade: 7, Misses: 5},
		{ID: "a", Kind: 230, Qty: 1, Upgrade: 6, Misses: 1},
		{ID: "a", Kind: 5407, Qty: 1, Upgrade: 1},
		{ID: "a", Kind: 1330, Qty: 1, Upgrade: 1},
	} {
		if validInventory(Assets{Bag: []Item{x}}) || TradeableItem(x) {
			t.Fatal(x)
		}
	}
	old := []byte(`{"id":"helm","kind":230,"qty":1,"slot":0}`)
	var item Item
	check(t, json.Unmarshal(old, &item))
	data, err := json.Marshal(item)
	check(t, err)
	if string(data) != string(old) {
		t.Fatal(string(data))
	}
}

func TestGearSlots(t *testing.T) {
	a := Assets{Gear: map[string]Item{}}
	for _, k := range []int{190, 230, 240, 250, 5905, 6281, 6282} {
		part := EquipmentSlot(k)
		if _, ok := a.Gear[part]; ok || part == "" {
			t.Fatal(part)
		}
		a.Gear[part] = Item{ID: part, Kind: k, Qty: 1, Slot: -1, Upgrade: 7, Misses: 4}
	}
	for k := 1; k < 10000; k++ {
		if EquipmentSlot(k) == "necklace" {
			a.Gear["necklace"] = Item{ID: "necklace", Kind: k, Qty: 1, Slot: -1}
			break
		}
	}
	if len(a.Gear) != 8 || !validInventory(a) {
		t.Fatal(a)
	}
}

// Requires the normal isolated store test DSN. A duplicate submission cannot
// replace an already committed failure, debit the wallet twice or reset pity.
func TestEnhancementCommitReplay(t *testing.T) {
	s := New(testPool(t))
	ctx := t.Context()
	check(t, Migrate(ctx, s.pool))
	c := newChange(t, s)
	c.Reason = "fixture"
	c.Hero.Gold = "1000"
	c.Assets.Bag = []Item{{ID: unique(), Kind: 230, Qty: 1, Upgrade: 7}, {ID: unique(), Kind: 5407, Qty: 3, Slot: 1}}
	check(t, s.CommitGame(ctx, []Change{c}))
	c = nextChange(c)
	c.Reason = "enhance"
	c.Op.Result = "棉质头罩 → +8 · 强化失败，维持 +7，已失败 1 次，第 5 次必成 · 40% · -72 GP · 铁矿石 ×3 · 可交易"
	c.Assets.Bag = c.Assets.Bag[:1]
	c.Assets.Bag[0].Misses = 1
	c.Hero.Gold = "928"
	concurrent(t, "REPLAY", func(int) error { return s.CommitGame(ctx, []Change{c}) })
	op, err := s.Lookup(ctx, c.Account, c.Op.RequestID)
	check(t, err)
	if op == nil || op.Result != c.Op.Result {
		t.Fatal(op)
	}
	a, err := s.Assets(ctx, c.Hero.ID)
	check(t, err)
	if a.Version != 2 || len(a.Bag) != 1 || a.Bag[0] != c.Assets.Bag[0] {
		t.Fatal(a)
	}
	var count int
	check(t, s.pool.QueryRow(ctx, "SELECT count(*) FROM gp_ledger WHERE character_id=$1::text::bigint AND reason='enhance' AND balance_before=1000 AND balance_after=928", c.Hero.ID).Scan(&count))
	if count != 1 {
		t.Fatal(count)
	}
}

func TestGearPityTransition(t *testing.T) {
	old := Item{Upgrade: 7, Misses: 2}
	for _, x := range []Item{{Upgrade: 7, Misses: 0}, {Upgrade: 7, Misses: 4}, {Upgrade: 8, Misses: 1}, {Upgrade: 9}, {Upgrade: 6}} {
		if validUpgradeTransition(old, x) {
			t.Fatal(x)
		}
	}
	for _, x := range []Item{old, {Upgrade: 7, Misses: 3}, {Upgrade: 8}} {
		if !validUpgradeTransition(old, x) {
			t.Fatal(x)
		}
	}
}
