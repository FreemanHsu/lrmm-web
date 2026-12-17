package store

import "testing"

func TestBountyTransactions(t *testing.T) {
	ctx := t.Context()
	s := New(testPool(t))
	check(t, Migrate(ctx, s.pool))
	c := newChange(t, s)
	c.Hero.PositionRevision++
	c.Hero.Map, c.Hero.Cell = "251", [2]int{100, 105}
	for n := range 3 {
		c.Reason = "quest_start"
		c.Assets.Quests[405] = 1
		c.Assets.Flags[2405] = n + 1
		check(t, s.CommitGame(ctx, []Change{c}))
		c = nextChange(c)
		c.Assets.Quests[405] = 2
		c.Assets.Flags[3405] = n + 1
		c.Assets.Grants["quest:405"] = true
		c.Reason = "quest_finish"
		wantCode(t, s.CommitGame(ctx, []Change{c}), "INVALID_QUEST")
		c.Assets.Flags[4405] = 4 * (n + 1)
		wantCode(t, s.CommitGame(ctx, []Change{c}), "INVALID_QUEST")
		c.Assets.Flags[4405] = 4 * n
		c.Assets.Quests[405] = 1
		if n == 0 {
			delete(c.Assets.Grants, "quest:405")
			delete(c.Assets.Flags, 3405)
		} else {
			c.Assets.Flags[3405] = n
		}
		for i := range 4 {
			c.Reason = "combat"
			c.Assets.Flags[4405] = 4*n + i + 1
			wantCode(t, s.CommitGame(ctx, []Change{c}), "INVALID_QUEST")
			c.Settlements = []Settlement{{Kill: unique(), Killer: c.Hero.ID, Kind: 226, Mode: "round", Members: []string{c.Hero.ID}}}
			wantCode(t, s.CommitGame(ctx, []Change{c}), "INVALID_QUEST")
			c.Settlements[0].Kind = 225
			check(t, s.CommitGame(ctx, []Change{c}))
			c.Settlements = nil
			c = nextChange(c)
		}
		c.Reason = "quest_finish"
		c.Assets.Quests[405] = 2
		c.Assets.Flags[3405] = n + 1
		c.Assets.Grants["quest:405"] = true
		concurrent(t, "REPLAY", func(int) error { return s.CommitGame(ctx, []Change{c}) })
		c = nextChange(c)
	}
	var ok bool
	check(t, s.pool.QueryRow(ctx, `SELECT count(*) FILTER(WHERE reason='quest_finish')=3 AND count(*)=18 AND
 (SELECT count(*) FROM reward_grants WHERE character_id::text=$1 AND reward='quest:405')=1
 FROM adventure_ledger WHERE character_id::text=$1`, c.Hero.ID).Scan(&ok))
	if !ok {
		t.Fatal("lost or duplicated round")
	}
}
