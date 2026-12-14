package session

import (
	"lrmm/internal/combat"
	"lrmm/internal/store"
	"strings"
	"testing"
)

func TestAwardRotationAndPersonalProtection(t *testing.T) {
	s := Service{rotations: map[string]rotation{}, roll: func(n int) int { return n - 1 }}
	players := []*lease{{actor: store.Character{ID: "1", Name: "甲"}}, {actor: store.Character{ID: "2", Name: "乙"}}}
	first := combat.Outcome{ID: "1", Kill: "k", Kind: 197, Party: "team", PartyVersion: 3, Mode: "round", XP: 50, Gold: 9, Eligible: []string{"1", "2"}, Items: []int{5905, 5917, 8344, 8344}, Personal: map[string][]int{"1": {4418}}}
	second := first
	second.Kill = "k2"
	second.Mode = "random"
	second.Items = []int{8345, 5905}
	second.Personal = nil
	awards, next := s.payouts(players, []combat.Outcome{first, second})
	if len(s.rotations) != 0 || next["team"] != (rotation{2, 4}) {
		t.Fatal(next)
	}
	for id, rows := range awards {
		if len(rows) != 2 || rows[0].row.HeroXP+rows[1].row.HeroXP != 75 || rows[0].row.GP+rows[1].row.GP != 9 || !strings.Contains(rows[0].notice, "分给乙") {
			t.Fatal(id, rows)
		}
	}
	a, b := awards["1"], awards["2"]
	if len(a[0].row.Drops) != 3 || a[0].row.Drops[0].Kind != 5905 || len(b[0].row.Drops) != 2 || b[0].row.Drops[0].Kind != 5917 || len(a[1].row.Drops) != 0 || len(b[1].row.Drops) != 2 {
		t.Fatal(awards)
	}
	ch := store.Change{Now: 22, Hero: store.Character{ID: "1", Level: 1, Experience: "0", Gold: "0", Map: "023"}, Assets: store.Assets{Pity: map[int]int{197: 24}}}
	s.applyShare(&ch, "", a[0])
	drops := ch.Settlements[0].Drops
	if len(drops) != 4 || drops[3].Kind != 100197 || ch.Assets.Pity[197] != 0 {
		t.Fatal(ch)
	}
	for i, d := range drops {
		if (d.Protected == d.Expires) != (i >= 2) || d.Owner != "1" || d.Expires != 120022 {
			t.Fatal(d)
		}
	}
	s.applyShare(&ch, "", a[1])
	if ch.Hero.Gold != "9" || ch.Hero.Experience != "75" || ch.Assets.Pity[197] != 1 || len(ch.Settlements) != 2 {
		t.Fatal(ch)
	}
}

func TestCappedHeroStillReceivesLootAndPartyRewards(t *testing.T) {
	s := Service{roll: func(n int) int { return n - 1 }}
	ch := store.Change{Hero: store.Character{ID: "1", Level: 200, Experience: "18446744073709551613", Gold: "0", Map: "245"}, Assets: store.Assets{Pity: map[int]int{}}}
	for i, want := range []int{8, 10} {
		s.applyShare(&ch, "", payout{row: store.Settlement{HeroXP: 10, GP: 5, Kind: 2035, Drops: []store.Drop{{Kind: 6301}}}})
		row := ch.Settlements[i]
		if row.ForfeitXP != want || row.HeroXP != 10 || ch.Hero.Experience != "18446744073709551615" || len(row.Drops) != 1 || !strings.Contains(ch.Op.Result, "经验已达上限") {
			t.Fatal(row, ch.Hero)
		}
	}
	if ch.Hero.Gold != "10" {
		t.Fatal(ch.Hero)
	}
}
