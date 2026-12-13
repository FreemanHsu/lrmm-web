package store

import "testing"

func TestAdventureAtomicity(t *testing.T) {
	ctx := t.Context()
	s := New(testPool(t))
	check(t, Migrate(ctx, s.pool))
	c := newChange(t, s)
	c.Reason = "quest_start"
	c.Assets.Quests[1] = 1
	c.Assets.Flags[1000] = 1
	check(t, s.CommitGame(ctx, []Change{c}))
	n := nextChange(c)
	n.Reason = "quest_finish"
	n.Assets.Quests[1] = 2
	n.Assets.Flags[8] = 1
	n.Assets.Grants["quest:1"] = true
	// An invalid drop fails after granting, journaling and updating progress.
	n.Spawn = []Drop{{ID: "invalid"}}
	if err := s.CommitGame(ctx, []Change{n}); Code(err) != "INVALID_REQUEST" {
		t.Fatal(err)
	}
	a, err := s.Assets(ctx, n.Hero.ID)
	check(t, err)
	if a.Quests[1] != 1 || a.Flags[8] != 0 || a.Grants["quest:1"] {
		t.Fatal("partial quest")
	}
	n.Spawn = nil
	check(t, s.CommitGame(ctx, []Change{n}))
	if err = s.CommitGame(ctx, []Change{n}); Code(err) != "REPLAY" {
		t.Fatal(err)
	}
	k := nextChange(n)
	k.Assets.Quests[1] = 1
	if err = s.CommitGame(ctx, []Change{k}); Code(err) != "INVALID_QUEST" {
		t.Fatal(err)
	}
	k.Assets.Quests[1] = 2
	k.Reason = "learn"
	k.Assets.Skills["heal"] = 2
	if err = s.CommitGame(ctx, []Change{k}); Code(err) != "INVALID_SKILLS" {
		t.Fatal(err)
	}
	k.Assets.Skills["heal"] = 1
	check(t, s.CommitGame(ctx, []Change{k}))
	var rows int
	check(t, s.pool.QueryRow(ctx, "SELECT count(*) FROM adventure_ledger WHERE character_id=$1::text::bigint", k.Hero.ID).Scan(&rows))
	if rows != 3 {
		t.Fatal("unexpected journal size", rows)
	}
}
