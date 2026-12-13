package session

import (
	"lrmm/internal/store"
	"testing"
)

func TestQuestMaterialLimits(t *testing.T) {
	a := store.Assets{Bag: []store.Item{{Kind: 4418, Qty: 4}}, Vault: []store.Item{{Kind: 178, Qty: 1}, {Kind: 4418, Qty: 5}}}
	if needsMaterial(a, 178) || !needsMaterial(a, 179) || !needsMaterial(a, 4418) {
		t.Fatal("vault or partial count")
	}
	a.Bag[0].Qty++
	if needsMaterial(a, 4418) {
		t.Fatal("surplus skin")
	}
	a.Bag = nil
	a.Quests = map[int]int{139: 2}
	if needsMaterial(a, 4418) || !needsMaterial(a, 357) {
		t.Fatal("post-quest drops")
	}
}
