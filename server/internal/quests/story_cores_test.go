package quests

import (
	"slices"
	"strconv"
	"strings"
	"testing"

	"lrmm/internal/combat"
	"lrmm/internal/maps"
	"lrmm/internal/pets"
	"lrmm/internal/store"
)

func (f *scenario) core(kind int) store.Pet {
	f.Helper()
	a := &f.ch.Assets
	if !pets.PickupCore(a, kind) {
		f.Fatalf("cannot stage core %d", kind)
	}
	return a.Pets[len(a.Pets)-1]
}

func selectPet(person int, p store.Pet) StoryCommand {
	return StoryCommand{Person: person, Key: p.ID, Slot: &p.Slot, Confirm: true}
}

func TestAssemblyGuildExplicitSelection(t *testing.T) {
	f := setup(t)
	a := &f.ch.Assets
	f.post("057", maps.Cell{145, 192})
	issuer := StoryCommand{Person: 248, Confirm: true}
	f.story("start", "144", issuer, "QUEST_PREREQUISITE")
	f.story("start", "143", issuer, "")
	f.story("finish", "143", issuer, "QUEST_PET")
	first, second := f.core(61), f.core(61)
	chosen := selectPet(248, second)
	second.Bound = true
	a.Pets[1] = second
	if f.row(143)["allowed"] != true || !strings.Contains(f.row(143)["objective"].(string), "符合交付条件 2") {
		t.Fatal(f.row(143))
	}
	bad := chosen
	bad.Confirm = false
	f.story("finish", "143", bad, "CONFIRM_QUEST")
	bad = chosen
	bad.Person = 215
	f.story("finish", "143", bad, "INVALID_TARGET")
	for _, id := range []string{"", first.ID, "stale"} {
		bad = chosen
		bad.Key = id
		f.story("finish", "143", bad, "QUEST_PET")
	}
	bad = chosen
	bad.Slot = nil
	f.story("finish", "143", bad, "QUEST_PET")
	for _, slot := range []int{-1, first.Slot, 20} {
		bad.Slot = &slot
		f.story("finish", "143", bad, "QUEST_PET")
	}
	for _, change := range []func(*store.Pet){
		func(p *store.Pet) { p.Place = "team" },
		func(p *store.Pet) { p.Place = "vault" },
		func(p *store.Pet) { p.Origin = "合成" },
		func(p *store.Pet) { p.Petrified = false },
		func(p *store.Pet) { p.Petrified, p.HP = false, 0 },
		func(p *store.Pet) { p.Gear = store.Item{ID: "worn", Kind: 1330} },
		func(p *store.Pet) { p.Slot = 2 },
		func(p *store.Pet) { p.Kind = 29 },
		func(p *store.Pet) { p.Focus = "" },
	} {
		change(&a.Pets[1])
		f.story("finish", "143", chosen, "QUEST_PET")
		a.Pets[1] = second
	}
	a.Pets[0].Slot = second.Slot
	f.story("finish", "143", chosen, "QUEST_PET")
	a.Pets[0] = first
	a.Pets[0].ID = second.ID
	f.story("finish", "143", chosen, "QUEST_PET")
	a.Pets[0] = first
	a.Pets[1].Protected = true
	f.story("finish", "143", chosen, "PET_PROTECTED")
	a.Pets[0].Protected = true
	f.story("finish", "143", chosen, "PET_PROTECTED")
	a.Pets[1] = second
	f.ch.Hero.Experience = "18446744073709551615"
	oldRoster := a.Pets
	f.story("finish", "143", chosen, "QUEST_STATE")
	if a.Flags[317] != 0 || count(*a, 4435) != 0 || a.Pets[1] != second {
		t.Fatal("partial award")
	}
	f.level(1)
	f.rolled("finish", "143", chosen, 0, 0, "")
	f.story("finish", "143", chosen, "ALREADY_CLAIMED")
	if len(a.Pets) != 1 || a.Pets[0].ID != first.ID || !a.Pets[0].Protected || oldRoster[1] != second ||
		!a.PetDex[61] || a.Flags[316] != 1 || a.Flags[317] != 1 || a.Bag[0].Kind != 4435 ||
		!a.Bag[0].Bound || f.ch.Hero.Experience != "600" {
		t.Fatal("wrong surrender or reward")
	}
	f.level(19)
	f.story("start", "144", issuer, "LEVEL_LOW")
	f.level(20)
	f.story("start", "144", issuer, "")
	f.story("finish", "144", issuer, "QUEST_MATERIAL")
	f.add(4436, 1)
	for len(a.Pets) < 20 {
		f.core(1)
	}
	f.story("finish", "144", issuer, "POCKET_FULL")
	a.Pets[1].Place, a.Pets[1].Slot = "vault", 0
	f.story("finish", "144", issuer, "")
	dragon := a.Pets[len(a.Pets)-1]
	if count(*a, 4435) != 1 || count(*a, 4436) != 0 || dragon.Slot != 1 || dragon.Kind != 29 ||
		!dragon.Bound || !dragon.Petrified || dragon.Place != "pocket" || a.Flags[318] != 1 || a.Flags[319] != 1 ||
		f.ch.Hero.Experience != strconv.Itoa(combat.NextXP(19)+8100) {
		t.Fatal("second stage did not produce a bound pocket dragon")
	}
}

func TestBluePriestRollsAndSingleDragon(t *testing.T) {
	f := setup(t)
	f.post("057", maps.Cell{92, 196})
	a := &f.ch.Assets
	issuer := StoryCommand{Person: 215, Confirm: true}
	f.level(19)
	f.story("start", "109", issuer, "LEVEL_LOW")
	f.level(20)
	f.story("start", "109", issuer, "")
	p := f.core(29)
	chosen := selectPet(215, p)
	f.story("start", "109", chosen, "INVALID_TARGET")
	f.story("finish", "109", issuer, "QUEST_PET")
	a.Pets[0].Protected = true
	f.rolled("finish", "109", chosen, 0, 0, "PET_PROTECTED")
	a.Pets[0].Protected = false
	f.core(29)
	f.rolled("finish", "109", chosen, 0, 0, "QUEST_PET_COUNT")
	a.Pets[1].Petrified = false
	f.rolled("finish", "109", chosen, 0, 0, "QUEST_PET_COUNT")
	a.Pets[1].Place = "vault"
	for len(a.Pets) < 21 {
		f.core(1)
	}
	a.Pets[0].Bound = true
	for _, v := range []int{-1, 10000} {
		f.rolled("finish", "109", chosen, 10000, v, "QUEST_STATE")
	}
	base := f.ch
	before := slices.Clone(a.Pets)
	for _, test := range []struct{ value, kind int }{
		{0, 224}, {4999, 224}, {5000, 241}, {8499, 241}, {8500, 212}, {8999, 212},
		{9000, 210}, {9499, 210}, {9500, 251}, {9999, 251},
	} {
		f.ch = base
		f.rolled("finish", "109", chosen, 10000, test.value, "")
		f.rolled("finish", "109", chosen, 0, 0, "ALREADY_CLAIMED")
		baby := a.Pets[len(a.Pets)-1]
		if baby.Kind != test.kind || baby.Slot != 0 || !baby.Bound || !baby.Petrified || !baby.ValidIdentity() ||
			baby.ID == p.ID || !slices.Equal(before[1:], a.Pets[:len(a.Pets)-1]) || !slices.Equal(before, base.Assets.Pets) ||
			!a.PetDex[29] || !a.PetDex[test.kind] || base.Assets.PetDex[test.kind] || a.Flags[47] != 1 ||
			a.Flags[1021] != 1 || !a.Grants["quest:109"] || a.Points != 0 || f.ch.Hero != base.Hero ||
			!strings.Contains(f.ch.Op.Result, pets.Name(test.kind)) {
			t.Fatal("wrong random reward", test)
		}
	}
}

func TestBluePriestLateFailureIsAtomic(t *testing.T) {
	f := setup(t)
	f.post("057", maps.Cell{92, 196})
	f.level(20)
	f.story("start", "109", StoryCommand{Person: 215, Confirm: true}, "")
	p := f.core(29)
	f.core(1)
	f.core(2)
	// The validator for a newly issued core notices the invalid other slot
	// after the selected dragon has been removed from the private roster.
	f.ch.Assets.Pets[2].Slot = 1
	f.rolled("finish", "109", selectPet(215, p), 10000, 0, "POCKET_FULL")
	if f.ch.Assets.Pets[0] != p || f.ch.Assets.PetDex[224] {
		t.Fatal("late core rejection mutated pet collection")
	}
}

func TestPoiOnly(t *testing.T) {
	f := setup(t)
	f.post("057", maps.Cell{128, 86})
	a, h := &f.ch.Assets, &f.ch.Hero
	cmd := StoryCommand{Person: 207, Confirm: true}
	for i := range 3 {
		h.Type = i
		f.story("start", "132", cmd, "QUEST_CLASS")
		f.story("start", "133", cmd, "QUEST_CLASS")
	}
	h.Type = 3
	f.level(1)
	f.story("start", "133", cmd, "QUEST_PREREQUISITE")
	f.story("start", "132", cmd, "")
	f.add(4410, 5)
	f.story("finish", "132", cmd, "QUEST_MATERIAL")
	f.add(4410, 1)
	h.Type = 1
	f.story("finish", "132", cmd, "QUEST_CLASS")
	h.Type = 3
	f.story("finish", "132", cmd, "")
	if count(*a, 4410) != 0 || h.Experience != "600" || a.Flags[268] != 1 || a.Flags[269] != 1 {
		t.Fatal("wrong plates")
	}
	f.level(29)
	f.story("start", "133", cmd, "LEVEL_LOW")
	f.level(30)
	f.story("start", "133", cmd, "")
	f.add(4411, 1)
	f.story("finish", "133", cmd, "QUEST_MATERIAL")
	f.add(4411, 1)
	h.Type = 0
	f.story("finish", "133", cmd, "QUEST_CLASS")
	h.Type = 3
	f.story("finish", "133", cmd, "")
	f.story("finish", "133", cmd, "ALREADY_CLAIMED")
	if count(*a, 4411) != 0 || h.Experience != strconv.Itoa(combat.NextXP(29)+20000) || a.Flags[270] != 1 || a.Flags[271] != 1 {
		t.Fatal("wrong input devices")
	}
}
