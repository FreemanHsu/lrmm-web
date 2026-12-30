package store

import (
	"bytes"
	"encoding/json"
	"slices"
	"testing"
)

func TestProtectionLegacyAndTransitions(t *testing.T) {
	var p Pet
	check(t, json.Unmarshal([]byte(`{"id":"legacy","kind":2,"place":"team","slot":1,"level":1,"hp":5,"max_hp":30,"max_mp":10,"bound":true}`), &p))
	raw, err := json.Marshal(p)
	check(t, err)
	if p.Protected || !p.Bound || bytes.Contains(raw, []byte("protected")) || !validInventory(Assets{Pets: []Pet{p}}) {
		t.Fatal("old save changed", string(raw))
	}
	q := samplePet(2, "pocket", 0)
	locked := p
	locked.Protected = true
	c := Change{Reason: "pet_protect", ProtectionTarget: p.ID, Assets: Assets{Pets: []Pet{locked, q}}}
	check(t, validatePetProtection([]Pet{p, q}, c))
	check(t, validatePetProtection(c.Assets.Pets, c))
	old := slices.Clone(c.Assets.Pets)
	c.Reason = "pet_unprotect"
	c.Assets.Pets[0] = p
	check(t, validatePetProtection(old, c))
	c.ProtectionTarget = q.ID
	wantCode(t, validatePetProtection(old, c), "INVALID_ASSETS")
	c.ProtectionTarget = p.ID
	c.Assets.Pets[0].Bound = false
	wantCode(t, validatePetProtection(old, c), "INVALID_ASSETS")
	c.Reason, c.ProtectionTarget, c.Assets.Pets = "battle", "", []Pet{p, q}
	wantCode(t, validatePetProtection(old, c), "PET_PROTECTED")
	c.Assets.Pets = []Pet{q}
	wantCode(t, validatePetProtection(old, c), "PET_PROTECTED")
	locked.HP--
	c.Assets.Pets = []Pet{q, locked}
	check(t, validatePetProtection(old, c))
}

func TestProtectionMixCommit(t *testing.T) {
	a := Assets{Pets: []Pet{{ID: "a", Kind: 2, Place: "pocket", Level: 1, HP: 1}, {ID: "b", Kind: 85, Place: "pocket", Slot: 1, Level: 3, HP: 1}}}
	a.RememberRoster()
	keys := [2]string{"a", "b"}
	miss := a
	miss.MixXP, miss.MixMiss = map[int]int{1: 1}, map[string]int{"2+85": 1}
	success := a
	success.ClonePetBook()
	success.PetDex[53] = true
	success.Pets = []Pet{{ID: "c", Kind: 53, Place: "pocket", Level: 5, Origin: "合成", MixCount: 1, Bonus: 1}}
	success.MixXP, success.MixSkill = map[int]int{1: 2}, 1
	for _, next := range []Assets{miss, success} {
		if !persistentMix(a, next, keys) {
			t.Fatal("invalid fixture")
		}
		for i := range a.Pets {
			a.Pets[i].Protected = true
			c := Change{Reason: "pet_mix", Assets: next, MixParents: keys}
			wantCode(t, validatePetProtection(a.Pets, c), "PET_PROTECTED")
			if persistentMix(a, next, keys) {
				t.Fatal("durable mix accepted a protected parent")
			}
			a.Pets[i].Protected = false
		}
	}
}

func TestProtectionTradeQuote(t *testing.T) {
	o, states := tradeSample()
	p := &states[1].Assets.Pets[1]
	reject := func(code string) {
		t.Helper()
		before, err := json.Marshal(states)
		check(t, err)
		_, err = PlanTrade(o, states)
		wantCode(t, err, code)
		after, err := json.Marshal(states)
		check(t, err)
		if !bytes.Equal(before, after) {
			t.Fatal("rejected quote mutated assets")
		}
	}
	p.Protected = true
	reject("PET_PROTECTED")
	o.Sides[0].Offer.Pets = []string{p.ID}
	reject("NOT_OWNED")
	o.Sides[0].Offer.Pets = nil
	p.Bound = true
	reject("PET_PROTECTED")
	p.Protected = false
	reject("BOUND_ASSET")
	p.Protected = true
	o.Sides[1].Offer.Pets = o.Sides[1].Offer.Pets[:1]
	out, err := PlanTrade(o, states)
	check(t, err)
	if !slices.Equal(out[1].Assets.Pets, []Pet{*p}) || len(out[0].Assets.Pets) != 1 || out[0].Assets.Pets[0].Protected {
		t.Fatal("unoffered protected pet moved")
	}
}

func TestProtectionTradePostgres(t *testing.T) {
	ctx := t.Context()
	s := New(testPool(t))
	check(t, Migrate(ctx, s.pool))
	o, states := tradeSample()
	changes := []Change{newChange(t, s), newChange(t, s)}
	for i := range changes {
		c := &changes[i]
		c.Reason, c.Hero.Gold = "fixture", states[i].Hero.Gold
		c.Assets.Bag, c.Assets.Pets = states[i].Assets.Bag, states[i].Assets.Pets
		o.Sides[i].Account, o.Sides[i].CharacterID = c.Account, c.Hero.ID
	}
	check(t, s.CommitGame(ctx, changes))
	c := nextChange(changes[1])
	c.Assets.Pets = slices.Clone(c.Assets.Pets)
	c.Reason, c.ProtectionTarget = "pet_protect", c.Assets.Pets[1].ID
	c.Assets.Pets[1].Protected = true
	check(t, s.CommitGame(ctx, []Change{c}))
	changes[1] = c
	_, err := s.CommitTrade(ctx, o)
	wantCode(t, err, "STALE_ASSETS")
	o.Sides[1].AssetVersion++
	_, err = s.CommitTrade(ctx, o)
	wantCode(t, err, "PET_PROTECTED")
	forged := nextChange(c)
	forged.Reason, forged.ProtectionTarget = "pet_mix", ""
	forged.MixParents = [2]string{c.Assets.Pets[0].ID, c.Assets.Pets[1].ID}
	forged.Hero.Gold = "0"
	wantCode(t, s.CommitGame(ctx, []Change{forged}), "PET_PROTECTED")
	for i, side := range o.Sides {
		op, err := s.Lookup(ctx, side.Account, side.RequestID)
		check(t, err)
		a, err := s.Assets(ctx, side.CharacterID)
		check(t, err)
		heroes, err := s.List(ctx, side.Account)
		check(t, err)
		if op != nil || a.Version != side.AssetVersion || !slices.Equal(a.Pets, changes[i].Assets.Pets) || !slices.Equal(a.Bag, changes[i].Assets.Bag) || heroes[0].Gold != "100" {
			t.Fatal("failed commit changed inventory, receipt or wallet", i)
		}
	}
}
