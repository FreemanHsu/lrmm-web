package session

import (
	"lrmm/internal/combat"
	"lrmm/internal/store"
	"strconv"
	"testing"
)

func TestHeroRecovery(t *testing.T) {
	for _, v := range [][3]int{{0, 0, 0}, {1, 1, 0}, {9, 9, 4}, {60, 0, 30}, {1000, 999, 30}} {
		ch := store.Change{Hero: store.Character{Level: 20, Experience: "75389", Gold: strconv.Itoa(v[0]), Map: "003", Stats: store.Templates()[0].Stats}, Assets: store.Assets{Bank: "90", BoundGold: v[1], Bag: []store.Item{{Kind: 5917, ID: "pair", Qty: 1}}, Pets: []store.Pet{{ID: "jewel"}}}}
		recoverHero(&ch)
		if ch.Hero.Map != "057" || ch.Hero.Stats.HP != combat.MaxHP(ch.Hero) || ch.Hero.Level != 20 || ch.Hero.Experience != "75389" || ch.Assets.Bank != "90" || ch.Assets.Pets[0].ID != "jewel" || ch.Assets.Bag[0].ID != "pair" || ch.Hero.Gold != strconv.Itoa(v[0]-v[2]) || ch.ReviveFee != v[2] || ch.Assets.BoundGold != max(0, v[1]-v[2]) {
			t.Fatal(v, ch)
		}
	}
}
