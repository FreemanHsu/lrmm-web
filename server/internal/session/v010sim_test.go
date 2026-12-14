package session

import (
	"lrmm/internal/combat"
	"lrmm/internal/store"
	"testing"
)

// Keep one deterministic no-DB check in the normal test suite.
func TestV010SimSettlement(t *testing.T) {
	for _, n := range []int{1, 2, 3, 6} {
		s := Service{rotations: map[string]rotation{}, roll: func(n int) int { return n - 1 }}
		var players []*lease
		var eligible []string
		for i := range n + 1 {
			id := string(rune('a' + i))
			players = append(players, &lease{actor: store.Character{ID: id}})
			if i < n {
				eligible = append(eligible, id)
			}
		}
		o := combat.Outcome{ID: "a", Kill: "1", Kind: 197, Party: "sim", PartyVersion: 1, Mode: "round", XP: 48, Gold: 40, Eligible: eligible, Items: []int{5917}}
		got, _ := s.payouts(players, []combat.Outcome{o})
		gp, drops, xp := 0, 0, 0
		for id, awards := range got {
			if id == players[n].actor.ID || len(awards) != 1 {
				t.Fatal("ineligible", n, id)
			}
			gp += awards[0].row.GP
			xp += awards[0].row.HeroXP
			drops += len(awards[0].row.Drops)
		}
		if len(got) != n || gp != 40 || drops != 1 || xp != map[int]int{1: 48, 2: 72, 3: 93, 6: 144}[n] {
			t.Fatal(n, gp, drops, xp)
		}
	}
}
