package store

import (
	"math"
	"slices"
	"testing"
)

func TestSettlementEligibilityAndSplit(t *testing.T) {
	// 2 participants, 26 base XP -> 39. Cursor 1 gives the second 20,
	// split into 15 for the hero, 2 and 3 for its two participating pets.
	r := Settlement{Kill: "kill", Killer: "1", Kind: 2, Team: "team", Version: 4, Mode: "round", Members: []string{"1", "2"}, Cursor: 1, BaseXP: 26, BaseGP: 7, HeroXP: 15, GP: 4,
		PetCursor: 1, PetXP: map[string]int{"left": 2, "right": 3}, HeroNext: func(level int) int { return 8 * level },
		Drops: []Drop{{ID: "core", Owner: "2", Kind: coreBase + 2, Qty: 1, Map: "003", Protected: 11, Expires: 12}}}
	old := []Pet{{ID: "right", Place: "team", Slot: 2, Level: 1, XP: 9, HP: 3}, {ID: "left", Place: "team", Slot: 0, Level: 1, XP: 1, HP: 1}}
	c := Change{Now: 10, Hero: Character{ID: "2", Gold: "11", Experience: "115"}, Assets: Assets{Pets: slices.Clone(old)}, Settlements: []Settlement{r}}
	c.Assets.Pets[0].Level, c.Assets.Pets[0].XP, c.Assets.Pets[1].XP = 2, 2, 3
	check(t, validateSettlementBalance(c, c.Settlements, 100, 7, old))
	missing := c
	missing.Assets.Pets = slices.Clone(c.Assets.Pets)
	missing.Assets.Pets[0].XP++
	wantCode(t, validateSettlementBalance(missing, c.Settlements, 100, 7, old), "INVALID_SETTLEMENT")
	wantCode(t, validateSettlementBalance(c, c.Settlements, 100, 7, old[:1]), "INVALID_SETTLEMENT")
	wantCode(t, validateSettlementBalance(c, c.Settlements, math.MaxUint64, 7, old), "INVALID_SETTLEMENT")
	d := death{r, 10, map[string]bool{}}
	check(t, d.add(r, c, map[string]bool{}))
	wantCode(t, d.add(r, c, map[string]bool{}), "DUPLICATE_KILL")
	wantCode(t, persistSettlements(t.Context(), nil, []Change{c}), "INVALID_SETTLEMENT")
	for name, mutate := range map[string]func(*Settlement){
		"changed roster":  func(s *Settlement) { s.Members = []string{"2", "1"} },
		"stale version":   func(s *Settlement) { s.Version-- },
		"mode":            func(s *Settlement) { s.Mode = "random" },
		"killer":          func(s *Settlement) { s.Killer = "foreign" },
		"xp":              func(s *Settlement) { s.HeroXP++ },
		"gp":              func(s *Settlement) { s.GP++ },
		"wrong remainder": func(s *Settlement) { s.PetCursor = 0 },
		"foreign pet":     func(s *Settlement) { s.PetXP = map[string]int{"left": 2, "foreign": 3} },
		"wrong recipient": func(s *Settlement) { s.Drops[0].Owner = "1" },
		"wrong core":      func(s *Settlement) { s.Drops[0].Kind++ },
		"expired":         func(s *Settlement) { s.Drops[0].Expires = 10 },
	} {
		t.Run(name, func(t *testing.T) {
			bad := r
			bad.Drops = slices.Clone(r.Drops)
			mutate(&bad)
			other := death{r, 10, map[string]bool{}}
			wantCode(t, other.add(bad, c, map[string]bool{}), "INVALID_SETTLEMENT")
		})
	}
}

func TestSettlementWalletBoundary(t *testing.T) {
	c := Change{Hero: Character{Gold: "4294967295", Experience: "0"}}
	// The first award would overflow, the second still fits in full.
	rows := []Settlement{{GP: 3, ForfeitGP: 3}, {GP: 2}}
	check(t, validateSettlementBalance(c, rows, 0, math.MaxUint32-2, nil))
	for _, n := range []int{0, 1, 2} {
		rows[0].ForfeitGP = n
		wantCode(t, validateSettlementBalance(c, rows, 0, math.MaxUint32-2, nil), "INVALID_SETTLEMENT")
	}
	wantCode(t, validateSettlementBalance(c, []Settlement{{GP: 1, ForfeitGP: 1}}, 0, math.MaxUint32-1, nil), "INVALID_SETTLEMENT")
}

func TestSettlementPostgres(t *testing.T) {
	ctx := t.Context()
	s := New(testPool(t))
	check(t, Migrate(ctx, s.pool))
	a, b := newChange(t, s), newChange(t, s)
	a.Reason, b.Reason = "combat", "combat"
	a.Hero.Experience, b.Hero.Experience = "14", "13"
	a.Hero.Gold, b.Hero.Gold = "5", "5"
	first := Settlement{Kill: unique(), Killer: a.Hero.ID, Kind: 2, Team: unique(), Version: 3, Mode: "random",
		Members: []string{a.Hero.ID, b.Hero.ID}, BaseXP: 10, BaseGP: 5, HeroXP: 8, GP: 3}
	second := first
	second.Kill, second.Killer, second.Cursor, second.BaseXP, second.HeroXP, second.GP = unique(), b.Hero.ID, 1, 8, 6, 2
	a.Settlements = []Settlement{first, second}
	b.Settlements = []Settlement{first, second}
	b.Settlements[0].HeroXP, b.Settlements[0].GP, b.Settlements[1].GP = 7, 2, 3
	d := Drop{ID: unique(), Kind: 357, Qty: 1, Map: b.Hero.Map, Cell: b.Hero.Cell, Owner: b.Hero.ID, Protected: b.Now + 1, Expires: b.Now + 1000}
	b.Settlements[0].Drops = []Drop{d}
	// A late failure must roll back headers, audit, deposits and every receipt.
	bad := b
	bad.Hero.Experience = "14"
	wantCode(t, s.CommitGame(ctx, []Change{a, bad}), "INVALID_SETTLEMENT")
	bad = b
	bad.Settlements = slices.Clone(b.Settlements)
	bad.Settlements[0].Members = []string{b.Hero.ID, b.Hero.ID}
	wantCode(t, s.CommitGame(ctx, []Change{a, bad}), "INVALID_SETTLEMENT")
	forged := d
	forged.Owner = a.Hero.ID
	bad.Settlements[0] = b.Settlements[0]
	bad.Settlements[0].Drops = []Drop{forged}
	wantCode(t, s.CommitGame(ctx, []Change{a, bad}), "INVALID_SETTLEMENT")
	wantCode(t, s.CommitGame(ctx, []Change{a}), "INVALID_SETTLEMENT")
	b.Pickup = d.ID
	b.Assets.Bag = []Item{{ID: unique(), Kind: d.Kind, Qty: 1, Slot: 0}}
	concurrent(t, "REPLAY", func(i int) error { return s.CommitGame(ctx, [][]Change{{a, b}, {b, a}}[i]) })
	againA, againB := nextChange(a), nextChange(b)
	againA.Settlements, againB.Settlements = a.Settlements, b.Settlements
	wantCode(t, s.CommitGame(ctx, []Change{againA, againB}), "DUPLICATE_KILL")
	var ok bool
	check(t, s.pool.QueryRow(ctx, `SELECT count(*)=4 AND sum(hero_xp)=27 AND sum(gp)=10 AND
		count(*) FILTER(WHERE k.character_id=s.character_id)=2 AND count(distinct k.kill_id)=2
		FROM kill_settlements s JOIN kill_rewards k USING(kill_id) WHERE kill_id IN ($1,$2)`, first.Kill, second.Kill).Scan(&ok))
	if !ok {
		t.Fatal("inconsistent shares or primary kill credit")
	}
	check(t, s.pool.QueryRow(ctx, `SELECT d.owner_id::text=$2 AND p.picked_by=d.owner_id AND d.kill_id=$3
		AND NOT EXISTS(SELECT FROM ground_drops WHERE id=d.drop_id)
		FROM settlement_drops d JOIN pickups p USING(drop_id) WHERE d.drop_id=$1`, d.ID, b.Hero.ID, first.Kill).Scan(&ok))
	if !ok {
		t.Fatal("assignment lost after pickup")
	}
	for _, c := range []Change{a, b} {
		list, err := s.List(ctx, c.Account)
		check(t, err)
		if len(list) != 1 || list[0] != c.Hero {
			t.Fatal("balance or experience mismatch")
		}
	}
}

func TestSettlementCapacity(t *testing.T) {
	c := Change{Hero: Character{Level: 200, Experience: "18446744073709551615", Gold: "10"}}
	rows := []Settlement{{HeroXP: 10, ForfeitXP: 8, GP: 5}, {HeroXP: 10, ForfeitXP: 10, GP: 5}}
	check(t, validateSettlementBalance(c, rows, math.MaxUint64-2, 0, nil))
	for _, n := range []int{-1, 0, 7, 9, 11} {
		rows[0].ForfeitXP = n
		wantCode(t, validateSettlementBalance(c, rows, math.MaxUint64-2, 0, nil), "INVALID_SETTLEMENT")
	}
}

func TestSettlementVerifiesTrainingPerInstance(t *testing.T) {
	r := Settlement{Kill: "practice", Killer: "1", Kind: 208, Mode: "round", Members: []string{"1"},
		BaseXP: 8, HeroXP: 6, PetXP: map[string]int{"dragon": 182, "ally": 182}}
	c := Change{Now: 10, Hero: Character{ID: "1"}, Assets: Assets{Pets: []Pet{
		{ID: "ally", Place: "team", Slot: 2}, {ID: "dragon", Place: "team", Slot: 0},
	}}}
	add := func(row Settlement) error {
		d := death{r, c.Now, map[string]bool{}}
		return d.add(row, c, map[string]bool{})
	}
	check(t, add(r))
	for _, delta := range []int{-181, -1, 1, 181} {
		row := r
		row.PetXP = map[string]int{"dragon": 182 + delta, "ally": 182 - delta}
		wantCode(t, add(row), "INVALID_SETTLEMENT")
	}
	r.HeroXP++
	wantCode(t, add(r), "INVALID_SETTLEMENT")
}
