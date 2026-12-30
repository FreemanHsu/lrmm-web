package pets

import (
	"slices"
	"testing"

	"lrmm/internal/economy"
	"lrmm/internal/store"
)

func TestProtectionByInstance(t *testing.T) {
	f := setup(t)
	a := &f.Assets
	first, second := create(2, 0, 1, 0), create(2, 1, 1, 0)
	second.Bound = true
	a.Pets = []store.Pet{first, second}
	f.check(Command{Action: "pet_protect", Target: "2"}, "INVALID_TARGET")
	f.check(Command{Action: "pet_unprotect", Target: "foreign", Confirm: true}, "INVALID_TARGET")
	for _, p := range []store.Pet{first, second} {
		for range 2 {
			f.check(Command{Action: "pet_protect", Target: p.ID}, "")
		}
		want := []store.Pet{first, second}
		want[p.Slot].Protected = true
		if f.ProtectionTarget != p.ID || !slices.Equal(a.Pets, want) || View(f.Atlas, f.Hero, *a)["list"].([]rosterEntry)[p.Slot].Pet != want[p.Slot] {
			t.Fatal("protection changed another field or instance", a.Pets)
		}
		f.check(Command{Action: "pet_unprotect", Target: p.ID}, "CONFIRM_UNPROTECT")
		for range 2 {
			f.check(Command{Action: "pet_unprotect", Target: p.ID, Confirm: true}, "")
		}
		if !slices.Equal(a.Pets, []store.Pet{first, second}) {
			t.Fatal("unlock changed binding or identity", a.Pets)
		}
	}
}

func TestProtectionCareAndMoves(t *testing.T) {
	f := setup(t)
	a := &f.Assets
	PickupCore(a, 2)
	id := a.Pets[0].ID
	lock := Command{Action: "pet_protect", Target: id}
	unlock := Command{Action: "pet_unprotect", Target: id, Confirm: true}
	f.check(lock, "")
	f.check(revive(id), "")
	f.check(Command{Action: "pet_team", Target: id, Slot: 2}, "")
	a.Pets[0].HP = 1
	economy.Add(a, 8344, 1)
	f.check(Command{Action: "pet_hp", Target: id}, "")
	Gain(&a.Pets[0], 33)
	if p := a.Pets[0]; !p.Protected || p.Level < 2 || !p.Alive() || p.Place != "team" || len(a.Bag) != 0 {
		t.Fatal(p)
	}
	f.check(unlock, "")
	f.check(lock, "")
	f.Hero.Cell = [2]int{73, 84}
	f.check(Command{Action: "pet_vault", Target: id, Slot: 79}, "")
	f.Hero.Map = "003"
	f.check(unlock, "")
	f.check(lock, "")
	f.check(Command{Action: "pet_pocket", Target: id, Slot: 1}, "TOO_FAR")
	f.Hero.Map = "057"
	f.check(Command{Action: "pet_pocket", Target: id, Slot: 1}, "")
	if p := a.Pets[0]; !p.Protected || p.Bound || p.ID != id || p.Place != "pocket" || p.Slot != 1 {
		t.Fatal(p)
	}
}

func TestProtectionMix(t *testing.T) {
	f := setup(t)
	main, sub := create(2, 0, 1, 0), create(85, 1, 3, 0)
	f.Assets.Pets = []store.Pet{main, sub}
	mix := Command{Action: "pet_mix", Target: main.ID, Other: sub.ID, Confirm: true}
	for _, id := range []string{main.ID, sub.ID} {
		f.check(Command{Action: "pet_protect", Target: id}, "")
		quotes := View(f.Atlas, f.Hero, f.Assets)["previews"].([]preview)
		if len(quotes) != 1 || quotes[0].Allowed || quotes[0].code != "PET_PROTECTED" || quotes[0].Reason == "" {
			t.Fatal("protected pair offered", quotes)
		}
		f.check(mix, "PET_PROTECTED")
		f.check(Command{Action: "pet_unprotect", Target: id, Confirm: true}, "")
	}
	f.Assets.MixMiss = map[string]int{"2+85": 2}
	f.Assets.MixBound = map[string]bool{"2+85": true}
	f.check(Command{Action: "pet_protect", Target: main.ID}, "")
	f.check(mix, "PET_PROTECTED")
	f.check(Command{Action: "pet_unprotect", Target: main.ID, Confirm: true}, "")
	f.check(mix, "")
	if len(f.Assets.Pets) != 1 || f.Assets.Pets[0].Protected || !f.Assets.Pets[0].Bound || f.Hero.Gold != "975" {
		t.Fatal("unlocked guaranteed result lost bound provenance", f.Change)
	}
}
