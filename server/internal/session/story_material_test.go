package session

import (
	"strconv"
	"testing"

	"lrmm/internal/economy"
	"lrmm/internal/store"
)

func TestStoryPersonalLimits(t *testing.T) {
	s, fresh := materialFixture(t)
	for _, tc := range []struct{ kind, quest, cap int }{
		{363, 6, 1}, {365, 6, 1}, {367, 7, 1}, {4410, 132, 6}, {4411, 133, 2}, {4436, 144, 1},
	} {
		k := tc.kind
		ch := fresh
		a := &ch.Assets
		if needsMaterial(*a, k) != (k != 4410 && k != 4411) {
			t.Fatal("before accepting", k)
		}
		a.Quests = map[int]int{tc.quest: 1}
		if k == 363 {
			a.Quests[5] = 2
		}
		if tc.cap > 1 && !economy.Add(a, k, tc.cap-1) {
			t.Fatal("fixture", k)
		}
		a.Vault, a.Bag = a.Bag, nil
		for i := 1; i <= 5; i++ {
			s.applyShare(&ch, "", payout{cell: ch.Hero.Cell, materialRolls: []int{k, k}, row: store.Settlement{Kind: 259}})
			if a.MaterialMiss[k] != i%5 || len(ch.Settlements[i-1].Drops) != i/5 {
				t.Fatal(k, i, a.MaterialMiss)
			}
		}
		d := ch.Settlements[4].Drops[0]
		if d.Kind != k || d.Owner != ch.Hero.ID || d.Protected != d.Expires {
			t.Fatal(k, d)
		}
		s.drops[d.ID] = d
		other := ch
		other.Hero.ID = "2"
		if got := s.pickup(&other, d.ID, false); got != "PROTECTED" {
			t.Fatal("claimed by other", k, got)
		}
		s.applyShare(&ch, "", payout{cell: ch.Hero.Cell, materialRolls: []int{k}, row: store.Settlement{Kind: 259}})
		if a.MaterialMiss[k] != 1 {
			t.Fatal("ground is not bag", k)
		}
		if got := s.pickup(&ch, d.ID, false); got != "" || len(a.Bag) != 1 || !a.Bag[0].Bound || a.MaterialMiss[k] != 0 || needsMaterial(*a, k) {
			t.Fatal(k, got, a.Bag, a.MaterialMiss)
		}
		if got := s.pickup(&ch, d.ID, false); got != "MATERIAL_LIMIT" {
			t.Fatal("second pickup", k, got)
		}
		a.Bag, a.Vault = nil, nil
		a.Quests[tc.quest] = 2
		if materialOutstanding(*a, k) || needsMaterial(*a, k) {
			t.Fatal("after completion", k)
		}
		a.Quests[tc.quest] = 1
		a.Grants = map[string]bool{"quest:" + strconv.Itoa(tc.quest): true}
		if needsMaterial(*a, k) {
			t.Fatal("legacy grant", k)
		}
	}
}

func TestStoryAlongsideExpedition(t *testing.T) {
	s, ch := materialFixture(t)
	ch.Assets.MaterialMiss = map[int]int{8624: 4, 365: 4}
	s.applyShare(&ch, "", payout{cell: ch.Hero.Cell, materialRolls: []int{8624, 365}, row: store.Settlement{Kind: 259}})
	ds := ch.Settlements[0].Drops
	if len(ds) != 2 || ds[0].Kind != 8624 || ds[1].Kind != 365 || ch.Assets.MaterialMiss != nil {
		t.Fatal(ds)
	}
	for _, d := range ds {
		if d.Protected != d.Expires || d.Owner != ch.Hero.ID {
			t.Fatal(d)
		}
	}
}
