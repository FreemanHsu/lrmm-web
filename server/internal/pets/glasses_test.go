package pets

import (
	"lrmm/internal/economy"
	"lrmm/internal/store"
	"testing"
)

func TestGlassesSelectionAndRemoval(t *testing.T) {
	f := setup(t)
	p := create(53, 0, 15, 1)
	p.HP, p.MP, p.Protected = 5, 1, true
	a := &f.Assets
	a.Pets = []store.Pet{p}
	if !economy.Add(a, store.Glasses, 2) || !economy.Add(a, 1330, 1) {
		t.Fatal("fixture")
	}
	a.Bag[1].WornMS = 10123
	a.Bag[1].Bound = true
	selected := a.Bag[1]
	equip := Command{Action: "pet_glasses", Target: p.ID, Other: selected.ID}
	f.check(equip, "NO_GLASSES_SLOT")
	for _, origin := range []string{"初宠", "核心", "合成"} {
		a.Pets[0].Origin = origin
		a.Pets[0].Focus, a.Pets[0].Sex = "敏", "雌"
		if origin != "合成" {
			f.check(equip, "NO_GLASSES_SLOT")
		}
	}
	a.Pets[0].HP = 0
	f.check(equip, "PET_DEAD")
	a.Pets[0].HP = p.HP
	a.Pets[0].Place = "team"
	f.check(equip, "NO_GLASSES_SLOT")
	a.Pets[0].Place = "vault"
	f.check(equip, "PET_STORED")
	a.Pets[0].Place = "pocket"
	for _, id := range []string{"", "stale", a.Bag[2].ID} {
		f.check(Command{Action: "pet_glasses", Target: p.ID, Other: id}, "NO_ITEM")
	}
	view := func() rosterEntry { return View(f.Atlas, f.Hero, *a)["list"].([]rosterEntry)[0] }
	before := view()
	f.check(equip, "")
	expected := before.Attributes
	expected.Aim += 7
	selected.Slot = -1
	if len(a.Bag) != 2 || a.Bag[0].ID == selected.ID || a.Pets[0].Gear != selected || view().Attributes != expected {
		t.Fatal(a.Bag, a.Pets, view().Attributes)
	}
	f.check(equip, "PET_EQUIPPED")
	f.check(Command{Action: "pet_equip", Target: p.ID}, "PET_EQUIPPED")
	if !economy.Add(a, 5917, 78) {
		t.Fatal("fill")
	}
	f.check(Command{Action: "pet_unequip", Target: p.ID}, "FULL")
	a.Bag = a.Bag[1:]
	f.check(Command{Action: "pet_unequip", Target: p.ID}, "")
	selected.Slot = 0
	if a.Bag[79] != selected || a.Pets[0] != before.Pet || view().Attributes != before.Attributes {
		t.Fatal("identity, current HP/MP or statistics changed")
	}
	f.check(Command{Action: "pet_equip", Target: p.ID}, "")
	f.check(equip, "PET_EQUIPPED")
}
