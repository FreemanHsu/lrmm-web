package store

import (
	"reflect"
	"testing"
)

func TestV010PetTrade(t *testing.T) {
	order, states := tradeSample()
	states[1].Assets.Pets[0].IV = -8
	states[1].Assets.Pets[1].IV = 8
	states[1].Assets.PetDex = map[int]bool{2: true}
	states[1].Assets.RecipeDex = map[string]bool{"2+85": true}
	states[1].Assets.MixMiss = map[string]int{"2+85": 1}
	states[1].Assets.MixBound = map[string]bool{"2+85": true}
	out, err := PlanTrade(order, states)
	if err != nil {
		t.Fatal(err)
	}
	retry, err := PlanTrade(order, states)
	if err != nil || !reflect.DeepEqual(out, retry) {
		t.Fatal("replay", err)
	}
	if !reflect.DeepEqual(out[0].Assets.Pets, states[1].Assets.Pets) || !out[0].Assets.PetDex[85] || !out[1].Assets.PetDex[85] || states[1].Assets.PetDex[85] || len(out[0].Assets.MixBound) != 0 || !out[1].Assets.MixBound["2+85"] {
		t.Fatal(out)
	}
	for _, iv := range []int{-9, 9} {
		states[1].Assets.Pets[0].IV = iv
		if _, err = PlanTrade(order, states); err == nil {
			t.Fatal("forged IV")
		}
	}
	states[1].Assets.Pets[0].IV = 0
	states[1].Assets.Pets[0].Bound = true
	if _, err = PlanTrade(order, states); Code(err) != "BOUND_ASSET" {
		t.Fatal(err)
	}
}

func TestV010PetLedger(t *testing.T) {
	a := Assets{PetDex: map[int]bool{2: true, 85: true}, RecipeDex: map[string]bool{"2+85": true}, MixMiss: map[string]int{"2+85": 2}, MixBound: map[string]bool{"2+85": true}}
	b := a
	b.ClonePetBook()
	if !persistentPetBook(a, b) || !validPetBook(b) {
		t.Fatal(b)
	}
	delete(b.MixBound, "2+85")
	if persistentPetBook(a, b) {
		t.Fatal("laundered")
	}
	delete(b.MixMiss, "2+85")
	if persistentPetBook(a, b) {
		t.Fatal("cleared both miss and binding without consuming parents")
	}
	a.Pets = []Pet{{ID: "a", Kind: 2, Level: 1, Place: "pocket", HP: 1}, {ID: "b", Kind: 85, Level: 3, Place: "pocket", Slot: 1, HP: 1}}
	b.PetDex[53] = true
	b.Pets = []Pet{{ID: "c", Kind: 53, Bound: true, Place: "pocket", Level: 5, Bonus: 1, Origin: "合成", MixCount: 1}}
	b.MixSkill = 1
	b.MixXP = map[int]int{1: 2}
	if !persistentMix(a, b, [2]string{"a", "b"}) || persistentMix(a, b, [2]string{"b", "a"}) {
		t.Fatal("incorrect pity reset direction")
	}
	b.Pets[0].Kind = 85
	if persistentMix(a, b, [2]string{"a", "b"}) {
		t.Fatal("wrong product")
	}
	b.Pets[0].Kind = 53
	b.Pets[0].Bound = false
	if persistentMix(a, b, [2]string{"a", "b"}) {
		t.Fatal("bound pity laundered")
	}
	delete(b.PetDex, 2)
	if persistentPetBook(a, b) {
		t.Fatal("forgotten pet")
	}
	for _, s := range []string{"02+85", "2-85", "2+0", "2+85+4", "A+B"} {
		if direction(s) {
			t.Fatal(s)
		}
	}
	p := Pet{Kind: 2, IV: 1, Bound: true}
	q := p
	q.IV = -1
	if immutablePet(p, q) {
		t.Fatal("reroll")
	}
	q = p
	q.Bound = false
	if immutablePet(p, q) {
		t.Fatal("unbind")
	}
}

func TestMixBoundPaidFailure(t *testing.T) {
	a := Assets{Pets: []Pet{{ID: "a", Kind: 2, Level: 1, Place: "pocket", HP: 1}, {ID: "b", Kind: 85, Level: 3, Place: "pocket", Slot: 1, HP: 1}}, BoundGold: 100}
	a.RememberRoster()
	b := a
	b.BoundGold = 0
	b.MixXP = map[int]int{1: 1}
	b.MixMiss = map[string]int{"2+85": 1}
	parents := [2]string{"a", "b"}
	if persistentMix(a, b, parents) {
		t.Fatal("lost bound funding")
	}
	b.MixBound = map[string]bool{"2+85": true}
	if !persistentMix(a, b, parents) {
		t.Fatal("valid paid miss")
	}
	b.BoundGold = 100
	if persistentMix(a, b, parents) {
		t.Fatal("unexplained bound mark")
	}
	a.Pets[0].Bound = true
	if !persistentMix(a, b, parents) {
		t.Fatal("bound parent")
	}
}

func TestMixExperienceIsPersonal(t *testing.T) {
	for _, bad := range []map[int]int{{0: 1}, {11: 1}, {1: 0}, {2: -1}, {3: 10000}} {
		if validPetBook(Assets{MixXP: bad}) {
			t.Fatal("invalid technique", bad)
		}
	}
	a := Assets{Pets: []Pet{{ID: "a", Kind: 197, Place: "pocket", HP: 1, Level: 11}, {ID: "b", Kind: 193, Place: "pocket", HP: 1, Level: 11, Slot: 1}}, MixXP: map[int]int{2: 9998, 3: 1}}
	a.RememberRoster()
	b := a
	b.ClonePetBook()
	b.MixXP[2]++
	b.MixMiss = map[string]int{"197+193": 1}
	keys := [2]string{"a", "b"}
	if a.MixXP[2] != 9998 || !persistentMix(a, b, keys) || persistentPetBook(a, b) {
		t.Fatal("incorrect tier or copy")
	}
	b.MixXP[3]++
	if persistentMix(a, b, keys) {
		t.Fatal("awarded unrelated tier")
	}
	b.MixXP[3]--
	delete(b.MixMiss, "197+193")
	b.MixSkill = 1
	b.PetDex[137] = true
	b.Pets = []Pet{{ID: "c", Kind: 137, Level: 21, Place: "pocket", Origin: "合成", MixCount: 1, Bonus: 1}}
	if !persistentMix(a, b, keys) {
		t.Fatal("capped success")
	}
	b.Pets[0].Level++
	if persistentMix(a, b, keys) {
		t.Fatal("forged level")
	}
	b.Pets[0].Level--
	b.Pets[0].MixCount++
	if persistentMix(a, b, keys) {
		t.Fatal("forged generation")
	}
}
