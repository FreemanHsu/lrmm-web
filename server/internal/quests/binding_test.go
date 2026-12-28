package quests

import (
	"testing"

	"lrmm/internal/economy"
	"lrmm/internal/pets"
)

func TestPersonalRewardBinding(t *testing.T) {
	f := setup(t)
	a := &f.ch.Assets
	f.visit(138)
	f.act(138, "start", "")
	f.act(138, "finish", "")
	if len(a.Bag) != 1 || a.Bag[0].Kind != 4417 || !a.Bag[0].Bound {
		t.Fatal(a.Bag)
	}
	f.visit(139)
	f.act(139, "start", "")
	if !economy.Add(a, 4418, 10) || !pets.PickupCore(a, 101) {
		t.Fatal("missing fixtures")
	}
	f.act(139, "finish", "")
	if len(a.Pets) != 2 || a.Pets[0].Bound || !a.Pets[1].Bound || a.Pets[1].Kind != 101 {
		t.Fatal(a.Pets)
	}
}
