package pets

import (
	"reflect"
	"testing"

	"lrmm/internal/economy"
	"lrmm/internal/store"
)

func TestDragonAssetBoundaryTrade(t *testing.T) {
	for _, bound := range []bool{false, true} {
		f := setup(t)
		f.huntParent(194)
		if bound {
			// Only the first sub-parent uses a bound scroll. Both mixes and
			// all other revivals spend unrestricted GP.
			if !PickupCore(&f.Assets, 213) || !economy.AddBound(&f.Assets, 434, 1) {
				t.Fatal("bound revival fixture")
			}
			f.check(Command{Action: "pet_scroll", Target: f.Assets.Pets[1].ID}, "")
		} else {
			f.huntParent(213)
		}
		f.huntParent(208)
		for _, kind := range []int{29, 33} {
			p := f.Assets.Pets
			cmd := Command{Action: "pet_mix", Target: p[0].ID, Other: p[1].ID, Confirm: true}
			f.check(cmd, "", 0)
			f.check(cmd, "INVALID_TARGET")
			x := f.Assets.Pets[0]
			if x.Kind != kind || x.Bound != bound {
				t.Fatal("binding lost across mixes", x)
			}
			order := store.TradeOrder{ID: "exchange", Revision: 1}
			order.Sides[0] = store.TradeSide{CharacterID: "1", Offer: store.TradeOffer{Pets: []string{x.ID}}}
			order.Sides[1] = store.TradeSide{CharacterID: "2"}
			f.Hero.ID = "1"
			before := [2]store.TradeState{{Hero: f.Hero, Assets: f.Assets}, {Hero: store.Character{ID: "2", Gold: "0"}}}
			after, err := store.PlanTrade(order, before)
			if bound {
				if store.Code(err) != "BOUND_ASSET" {
					t.Fatal("accepted bound descendant", kind, err)
				}
				continue
			}
			if err != nil || len(after[1].Assets.Pets) != 1 || after[1].Assets.Pets[0] != x ||
				len(after[0].Assets.Pets) != len(f.Assets.Pets)-1 || after[0].Hero.Gold != f.Hero.Gold ||
				after[1].Hero.Gold != "0" || !after[1].Assets.PetDex[kind] || !after[0].Assets.PetDex[kind] {
				t.Fatal("trade changed identity, balance, or discovery", kind, err)
			}
			if _, err = store.PlanTrade(order, after); store.Code(err) != "STALE_ASSETS" {
				t.Fatal("replayed old offer", err)
			}
			if again, err := store.PlanTrade(order, before); err != nil || !reflect.DeepEqual(after, again) {
				t.Fatal("preview altered original parents or rerolled a pet", err)
			}
		}
	}
}

func TestDragonAssetBoundaryFullVault(t *testing.T) {
	f := setup(t)
	f.Hero.Cell = [2]int{73, 84}
	active := create(29, 0, 20, 1)
	active.Place, active.Bound = "team", true
	f.Assets.Pets = []store.Pet{active}
	for slot := range 80 {
		p := create(213, slot, 13, 0)
		p.Place, p.HP, p.MP = "vault", 0, 0
		f.Assets.Pets = append(f.Assets.Pets, p)
	}
	// An explicit occupied slot is a swap. No stored core can enter the
	// vacated team slot, and there is no 81st slot to use as a fallback.
	for _, slot := range []int{-1, 80} {
		f.check(Command{Action: "pet_vault", Target: active.ID, Slot: slot}, "INVALID_SLOT")
	}
	for slot := range 80 {
		f.check(Command{Action: "pet_vault", Target: active.ID, Slot: slot}, "PET_DEAD")
	}
	if f.Assets.Pets[0] != active || len(f.Assets.Pets) != 81 || !store.CompatibleInventory(f.Assets) {
		t.Fatal("rejection lost an instance")
	}
}
