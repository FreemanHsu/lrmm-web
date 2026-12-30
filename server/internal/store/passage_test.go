package store

import "testing"

func TestPassageFeeReplay(t *testing.T) {
	ctx := t.Context()
	s := New(testPool(t))
	check(t, Migrate(ctx, s.pool))
	c := newChange(t, s)
	c.Reason = "fixture"
	c.Hero.Gold = "999"
	c.Assets.BoundGold = 500
	ring := Item{ID: unique(), Kind: 170, Qty: 1}
	c.Assets.Bag = []Item{ring}
	check(t, s.CommitGame(ctx, []Change{c}))
	c = nextChange(c)
	c.Reason = "passage"
	c.PassageID = ring.ID
	c.Hero.Map = "060"
	c.Hero.Cell = [2]int{69, 79}
	c.Hero.EntryLayer = 253
	c.Hero.PositionRevision++
	c.Hero.Gold = "500"
	c.Assets.BoundGold = 0
	wantCode(t, s.CommitGame(ctx, []Change{c}), "INVALID_ASSETS")
	c.Hero.Gold = "499"
	c.Assets.Bag = nil
	wantCode(t, s.CommitGame(ctx, []Change{c}), "INVALID_ASSETS")
	c.Assets.Bag = []Item{ring}
	c.Hero.Cell[0]++
	wantCode(t, s.CommitGame(ctx, []Change{c}), "INVALID_ASSETS")
	c.Hero.Cell[0]--
	c.PassageID = unique()
	wantCode(t, s.CommitGame(ctx, []Change{c}), "INVALID_ASSETS")
	c.PassageID = ring.ID
	concurrent(t, "REPLAY", func(int) error { return s.CommitGame(ctx, []Change{c}) })
	a, err := s.Assets(ctx, c.Hero.ID)
	check(t, err)
	h, err := readCharacter(s.pool.QueryRow(ctx, characterSQL, c.Account))
	check(t, err)
	if len(a.Bag) != 1 || a.Bag[0] != ring || a.BoundGold != 0 || h.Gold != "499" || h.Map != "060" || h.EntryLayer != 253 || h.Cell != c.Hero.Cell {
		t.Fatal(a, h)
	}
	var n int
	check(t, s.pool.QueryRow(ctx, `SELECT count(*) FROM adventure_ledger a JOIN gp_ledger g USING(character_id,version)
 WHERE a.character_id=$1::text::bigint AND a.reason='passage' AND g.delta=-500 AND a.origin='057' AND a.destination='060'`, h.ID).Scan(&n))
	if n != 1 {
		t.Fatal("duplicate payment", n)
	}
}
