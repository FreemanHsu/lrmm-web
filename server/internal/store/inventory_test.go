package store

import (
	"reflect"
	"testing"
)

func TestInventoryLimits(t *testing.T) {
	a := Assets{Gear: map[string]Item{}}
	for i := range 80 {
		a.Vault = append(a.Vault, Item{ID: unique(), Kind: 357, Qty: 999, Slot: i})
		a.Bag = append(a.Bag, Item{ID: unique(), Kind: 8345, Qty: 999, Slot: i})
	}
	for _, kind := range []int{5911, 5912, 5913, 5914, 5905, 5917} {
		place := equipmentSlot(kind)
		a.Gear[place] = Item{ID: unique(), Kind: kind, Qty: 1, Slot: -1}
		if !validInventory(a) {
			t.Fatal("rejected equipped item", kind)
		}
		bad := a
		bad.Vault = []Item{{ID: unique(), Kind: kind, Qty: 2, Slot: 0}}
		if validInventory(bad) {
			t.Fatal("stacked equipment", kind)
		}
	}
	for _, kind := range []int{354, 355, 356, 357, 431, 8344, 8345} {
		bad := a
		bad.Bag = []Item{{ID: unique(), Kind: kind, Qty: 1000, Slot: 0}}
		if validInventory(bad) {
			t.Fatal("overflow", kind)
		}
		bad.Bag[0].Qty--
		if !validInventory(bad) {
			t.Fatal("rejected 999", kind)
		}
	}
	for _, bad := range []Assets{
		{Vault: append(a.Vault, Item{ID: unique(), Kind: 357, Qty: 1, Slot: 80})},
		{Vault: []Item{{ID: unique(), Kind: 357, Qty: 1, Slot: 79}, {ID: unique(), Kind: 431, Qty: 1, Slot: 79}}},
		{Vault: []Item{a.Bag[0]}, Bag: a.Bag},
		{Gear: a.Gear, Bag: []Item{{ID: a.Gear["armor"].ID, Kind: 5905, Qty: 1, Slot: 0}}},
		{Gear: map[string]Item{"armor": a.Gear["weapon"]}},
		{Gear: map[string]Item{"weapon": {ID: unique(), Kind: 5911, Qty: 1, Slot: 0}}},
		{Gear: map[string]Item{"": {ID: unique(), Kind: 357, Qty: 1, Slot: -1}}},
	} {
		if validInventory(bad) {
			t.Fatal("accepted invalid inventory")
		}
	}
}

func TestEconomyCommit(t *testing.T) {
	ctx := t.Context()
	s := New(testPool(t))
	check(t, Migrate(ctx, s.pool))
	c := newChange(t, s)
	c.Hero.Level = 10
	c.Reason = "fixture"
	c.Hero.Gold = "1000"
	c.Assets.Bank = ""
	gloves := Item{ID: unique(), Kind: 5917, Qty: 1, Slot: 12}
	leaf := Item{ID: unique(), Kind: 357, Qty: 999, Slot: 79}
	c.Assets.Bag = []Item{gloves, leaf}
	commit := func(x Change) error { return s.CommitGame(ctx, []Change{x}) }
	check(t, commit(c))
	c = nextChange(c)
	c.Reason = "deposit"
	c.Hero.Gold = "600"
	c.Assets.Bank = "400"
	c.Assets.Bag = []Item{}
	gloves.Slot = -1
	c.Assets.Gear = map[string]Item{"gloves": gloves}
	c.Assets.Vault = []Item{leaf}
	for _, bank := range []string{"-1", "0400", "399", "401", "4294967296"} {
		bad := c
		bad.Assets.Bank = bank
		wantCode(t, commit(bad), "INVALID_ASSETS")
	}
	bad := c
	bad.Assets.Vault = []Item{{ID: leaf.ID, Kind: 354, Qty: 1, Slot: 0}}
	wantCode(t, commit(bad), "INVALID_ASSETS")
	// A late receipt constraint failure must roll back the snapshot,
	// instance changes and both balances, leaving the request retryable.
	bad = c
	bad.Op.Digest = ""
	if err := commit(bad); err == nil || Code(err) != "" {
		t.Fatal("expected failed receipt", err)
	}
	var clean bool
	check(t, s.pool.QueryRow(ctx, `SELECT g.gold=1000 AND a.state->>'bank'='0'
    AND NOT EXISTS(SELECT FROM item_ledger WHERE character_id=g.character_id AND version=2)
    AND NOT EXISTS(SELECT FROM gp_ledger WHERE character_id=g.character_id AND version=2)
    AND NOT EXISTS(SELECT FROM receipts WHERE character_id=g.character_id AND request_id=$2)
    FROM progress g JOIN character_assets a USING(character_id) WHERE g.character_id::text=$1`, c.Hero.ID, c.Op.RequestID).Scan(&clean))
	if !clean {
		t.Fatal("partial commit")
	}
	concurrent(t, "REPLAY", func(int) error { return commit(c) })
	// Discard the response and reconnect by request ID.
	s.pool.Close()
	s = New(testPool(t))
	receipt, err := s.Lookup(ctx, c.Account, c.Op.RequestID)
	check(t, err)
	restored, err := s.Assets(ctx, c.Hero.ID)
	check(t, err)
	if receipt == nil || *receipt != c.Op || !reflect.DeepEqual(restored, nextChange(c).Assets) {
		t.Fatal("failed to recover deposit", restored)
	}
	wantCode(t, commit(c), "REPLAY")
	bad = c
	bad.Op.Digest = unique()
	wantCode(t, commit(bad), "ID_CONFLICT")

	c = nextChange(c)
	c.Reason = "withdraw"
	c.Hero.Gold = "800"
	c.Assets.Bank = "200"
	c.Assets.Vault = []Item{}
	c.Assets.Gear = map[string]Item{}
	loose := gloves
	loose.Slot = 0
	c.Assets.Bag = []Item{leaf, loose}
	check(t, commit(c))
	c = nextChange(c)
	c.Reason = "sell"
	c.Hero.Gold = "2175"
	c.Assets.Bag = []Item{leaf}
	check(t, commit(c))
	var balanced bool
	check(t, s.pool.QueryRow(ctx, `SELECT sum(delta)=2175 AND sum(bank_delta)=200
    AND bool_and(bank_delta=0 OR bank_delta=-delta)
    AND EXISTS(SELECT FROM item_ledger i JOIN gp_ledger l USING(character_id,version) JOIN receipts r USING(character_id,version)
        WHERE i.character_id::text=$1 AND i.item_id=$2 AND i.prior->>'place'='bag' AND i.current_state IS NULL
        AND l.delta=1375 AND l.bank_after=200 AND r.request_id=$3)
    AND EXISTS(SELECT FROM item_ledger WHERE character_id::text=$1 AND item_id=$4 AND version=2
        AND prior->>'place'='bag' AND current_state->>'place'='vault' AND current_state->>'qty'='999')
    FROM gp_ledger WHERE character_id::text=$1`, c.Hero.ID, gloves.ID, c.Op.RequestID, leaf.ID).Scan(&balanced))
	if !balanced {
		t.Fatal("ledger mismatch")
	}
	// Neither retired nor still-owned instances may be issued twice.
	other := newChange(t, s)
	other.Assets.Bag = []Item{leaf}
	wantCode(t, commit(other), "INVALID_ASSETS")
	other.Assets.Gear = map[string]Item{"gloves": gloves}
	other.Assets.Bag = nil
	wantCode(t, commit(other), "INVALID_ASSETS")
}

func TestConcurrentInventory(t *testing.T) {
	ctx := t.Context()
	s := New(testPool(t))
	check(t, Migrate(ctx, s.pool))
	item := Item{ID: unique(), Kind: 357, Qty: 999, Slot: 79}
	a, b := newChange(t, s), newChange(t, s)
	a.Assets.Bag = []Item{item}
	b.Assets.Vault = []Item{item}
	concurrent(t, "INVALID_ASSETS", func(i int) error { return s.CommitGame(ctx, []Change{[]Change{a, b}[i]}) })

	c := newChange(t, s)
	item.ID = unique()
	c.Assets.Bag = []Item{item}
	check(t, s.CommitGame(ctx, []Change{c}))
	moves := []Change{nextChange(c), nextChange(c)}
	for i := range moves {
		item.Slot = i
		moves[i].Assets.Bag = []Item{item}
	}
	concurrent(t, "STALE_ASSETS", func(i int) error { return s.CommitGame(ctx, moves[i:i+1]) })
	actual, err := s.Assets(ctx, c.Hero.ID)
	check(t, err)
	if actual.Version != 2 || len(actual.Bag) != 1 || actual.Bag[0].Slot > 1 || actual.Bag[0].ID != item.ID || actual.Bag[0].Qty != 999 {
		t.Fatal("concurrent move lost inventory", actual)
	}
}

func TestBankBounds(t *testing.T) {
	ctx := t.Context()
	s := New(testPool(t))
	check(t, Migrate(ctx, s.pool))
	c := newChange(t, s)
	c.Reason = "fixture"
	c.Hero.Gold = "4294967295"
	check(t, s.CommitGame(ctx, []Change{c}))
	c = nextChange(c)
	c.Reason = "bank_in"
	c.Hero.Gold, c.Assets.Bank = "0", "4294967295"
	check(t, s.CommitGame(ctx, []Change{c}))
	c = nextChange(c)
	c.Reason = "bank_out"
	c.Hero.Gold, c.Assets.Bank = "4294967295", "0"
	check(t, s.CommitGame(ctx, []Change{c}))
	c = nextChange(c)
	c.Hero.Gold = "4294967296"
	wantCode(t, s.CommitGame(ctx, []Change{c}), "INVALID_ASSETS")
	var balanced bool
	check(t, s.pool.QueryRow(ctx, `SELECT sum(delta)=4294967295 AND sum(bank_delta)=0 AND max(bank_after)=4294967295 AND count(*)=3
    FROM gp_ledger WHERE character_id::text=$1`, c.Hero.ID).Scan(&balanced))
	if !balanced {
		t.Fatal("unbalanced max GP")
	}
}
