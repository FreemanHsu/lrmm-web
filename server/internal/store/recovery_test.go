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

func TestConcurrentIncomeRecovery(t *testing.T) {
	ctx := t.Context()
	s := New(testPool(t))
	check(t, Migrate(ctx, s.pool))
	for _, pair := range [][2]int{{100, 70}, {81, 51}, {80, 80}, {0, 0}} {
		c := newChange(t, s)
		c.Hero.Gold = "100"
		c.Assets.BoundGold = pair[0]
		c.Reason = "combat"
		check(t, s.CommitGame(ctx, []Change{c}))
		c = nextChange(c)
		c.Reason = "revival"
		c.Hero.Gold = "80"
		c.Hero.Experience = "2"
		c.ReviveFee = 30
		c.Settlements = []Settlement{{Kill: unique(), Killer: c.Hero.ID, Kind: 2, Mode: "round", Members: []string{c.Hero.ID}, BaseXP: 2, HeroXP: 2, BaseGP: 10, GP: 10}}
		c.Assets.BoundGold = pair[1] ^ 1
		wantCode(t, s.CommitGame(ctx, []Change{c}), "INVALID_ASSETS")
		c.Assets.BoundGold = pair[1]
		check(t, s.CommitGame(ctx, []Change{c}))
		wantCode(t, s.CommitGame(ctx, []Change{c}), "REPLAY")
		var ok bool
		check(t, s.pool.QueryRow(ctx, `SELECT count(*)=1 AND bool_and(fee=30 AND wallet_before=110 AND wallet_after=80 AND delta=-20 AND bound_before=$2 AND bound_after=$3) FROM revival_ledger JOIN gp_ledger USING(character_id,version) WHERE character_id::text=$1`, c.Hero.ID, pair[0], pair[1]).Scan(&ok))
		if !ok {
			t.Fatal(pair)
		}
	}
}
