package store

import (
	"testing"
)

func TestRecoveryPostgres(t *testing.T) {
	ctx := t.Context()
	s := New(testPool(t))
	check(t, Migrate(ctx, s.pool))
	c := newChange(t, s)
	c.Hero.Gold = "19"
	c.Reason = "combat"
	c.Assets.MaterialMiss = map[int]int{8624: 4, 376: 1}
	check(t, s.CommitGame(ctx, []Change{c}))
	got, err := New(s.pool).Assets(ctx, c.Hero.ID)
	check(t, err)
	if got.MaterialMiss[8624] != 4 || got.MaterialMiss[376] != 1 {
		t.Fatal(got)
	}
	c = nextChange(c)
	c.Reason = "revival"
	c.Hero.Gold = "10"
	c.ReviveFee = 8
	c.Assets.MaterialMiss = nil
	wantCode(t, s.CommitGame(ctx, []Change{c}), "INVALID_SETTLEMENT")
	c.ReviveFee = 9
	concurrent(t, "REPLAY", func(int) error { return s.CommitGame(ctx, []Change{c}) })
	var ok bool
	check(t, s.pool.QueryRow(ctx, `SELECT count(*)=1 AND bool_and(fee=9 AND delta=-9 AND wallet_after=10 AND prior->'material_miss'->>'8624'='4') FROM revival_ledger JOIN gp_ledger USING(character_id,version) JOIN adventure_ledger USING(character_id,version) WHERE character_id::text=$1`, c.Hero.ID).Scan(&ok))
	if !ok {
		t.Fatal("missing or duplicated recovery")
	}
	for _, m := range []map[int]int{{376: 5}, {8624: 0}, {999: 1}, {8627: -1}} {
		d := nextChange(c)
		d.Assets.MaterialMiss = m
		d.Reason = "combat"
		d.ReviveFee = 0
		wantCode(t, s.CommitGame(ctx, []Change{d}), "INVALID_ASSETS")
	}
}
func TestBoundSubsidyPickup(t *testing.T) {
	ctx := t.Context()
	s := New(testPool(t))
	check(t, Migrate(ctx, s.pool))
	c := newChange(t, s)
	c.Kill = unique()
	c.Reason = "combat"
	d := Drop{ID: unique(), Kind: 376, Qty: 1, Map: c.Hero.Map, Cell: c.Hero.Cell, Owner: c.Hero.ID, Protected: c.Now + 120000, Expires: c.Now + 120000}
	c.Spawn = []Drop{d}
	check(t, s.CommitGame(ctx, []Change{c}))
	c = nextChange(c)
	c.Pickup = d.ID
	c.Assets.Bag = []Item{{ID: unique(), Kind: 376, Qty: 1}}
	wantCode(t, s.CommitGame(ctx, []Change{c}), "INVALID_ASSETS")
	c.Assets.Bag[0].Bound = true
	check(t, s.CommitGame(ctx, []Change{c}))
	wantCode(t, s.CommitGame(ctx, []Change{c}), "REPLAY")
}
