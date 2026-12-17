package session

import (
	"lrmm/internal/combat"
	"lrmm/internal/store"
	"testing"
)

func TestAutoPotion(t *testing.T) {
	ch := store.Change{Hero: store.Character{Level: 1, Stats: store.Templates()[0].Stats}, Now: 4100}
	ch.Assets.Bag = []store.Item{{ID: "s", Kind: 8344, Qty: 1}, {ID: "b", Kind: 4338, Qty: 1}}
	ch.Hero.Stats.HP = combat.MaxHP(ch.Hero) * 2 / 5
	if autoPotion(ch, "b", 0) != "INVALID_STATE" {
		t.Fatal("threshold")
	}
	ch.Hero.Stats.HP--
	if autoPotion(ch, "b", 4100) != "" || autoPotion(ch, "b", 4101) != "ITEM_COOLDOWN" || autoPotion(ch, "s", 0) != "INVALID_TARGET" || autoPotion(ch, "foreign", 0) != "INVALID_TARGET" {
		t.Fatal("priority or cooldown")
	}
	ch.Assets.Bag = ch.Assets.Bag[:1]
	if autoPotion(ch, "s", 0) != "" {
		t.Fatal("fallback")
	}
}
