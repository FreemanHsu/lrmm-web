package session

import (
	"lrmm/internal/store"
	"testing"
)

func TestFruitAndHarmonicaOutstanding(t *testing.T) {
	for _, kind := range []int{358, 359, 360, 362} {
		a := store.Assets{}
		p := payout{materialRolls: []int{kind, kind}}
		var row store.Settlement
		for i := 1; i <= 5; i++ {
			materialGuarantee(&a, p, &row)
			if i < 5 && (len(row.Drops) != 0 || a.MaterialMiss[kind] != i) {
				t.Fatal(i, a.MaterialMiss, row.Drops)
			}
		}
		if len(row.Drops) != 1 || row.Drops[0].Kind != kind || a.MaterialMiss != nil {
			t.Fatal(row, a.MaterialMiss)
		}
		a.Vault = []store.Item{{Kind: kind, Qty: 1, Bound: true}}
		if needsMaterial(a, kind) || materialOutstanding(a, kind) {
			t.Fatal("vault", kind)
		}
		a.Bag, a.Vault = a.Vault, nil
		if needsMaterial(a, kind) {
			t.Fatal("bag", kind)
		}
		a.Bag = nil
		q := 3
		if kind == 362 {
			q = 4
		}
		a.Quests = map[int]int{q: 1}
		if !needsMaterial(a, kind) {
			t.Fatal("active", kind)
		}
		a.Quests[q] = 2
		if needsMaterial(a, kind) || materialOutstanding(a, kind) {
			t.Fatal("completed", kind)
		}
	}
}
