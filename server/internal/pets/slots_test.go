package pets

import (
	"encoding/json"
	"testing"

	"lrmm/internal/store"
)

func TestFullRosterExchangeRetainsInstances(t *testing.T) {
	f := setup(t)
	f.Hero.Cell = [2]int{73, 84}
	for _, area := range []struct {
		place string
		count int
	}{{"team", 3}, {"pocket", 20}, {"vault", 80}} {
		for slot := range area.count {
			p := create(2, slot, 5, 1)
			p.Place = area.place
			f.Assets.Pets = append(f.Assets.Pets, p)
		}
	}
	list := f.Assets.Pets
	if PickupCore(&f.Assets, 85) {
		t.Fatal("unexpected pickup")
	}
	first, last := list[2], list[len(list)-1]
	first.Gear = store.Item{ID: "belt", Kind: 1330, Qty: 1, Slot: -1, Bound: true}
	first.Bound = true
	list[2] = first
	cmd := Command{Action: "pet_vault", Target: first.ID, Slot: 80}
	f.check(cmd, "INVALID_SLOT")
	cmd.Slot = 79
	f.check(cmd, "")
	f.check(cmd, "INVALID_SLOT")
	first.Place, first.Slot, last.Place, last.Slot = last.Place, last.Slot, first.Place, first.Slot
	raw, err := json.Marshal(f.Assets)
	if err != nil {
		t.Fatal(err)
	}
	var again store.Assets
	if err := json.Unmarshal(raw, &again); err != nil {
		t.Fatal(err)
	}
	if len(again.Pets) != 103 || again.Pets[2] != first || again.Pets[102] != last {
		t.Fatal("incorrect exchange")
	}
	ids := map[string]bool{}
	occupied := map[string]map[int]bool{"team": {}, "pocket": {}, "vault": {}}
	for _, p := range again.Pets {
		if p.ID == "" || ids[p.ID] || occupied[p.Place][p.Slot] {
			t.Fatal("duplicate pet or slot")
		}
		ids[p.ID] = true
		occupied[p.Place][p.Slot] = true
	}
}
