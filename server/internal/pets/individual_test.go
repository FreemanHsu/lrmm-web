package pets

import (
	"encoding/json"
	"math"
	"reflect"
	"slices"
	"testing"

	"lrmm/internal/store"
)

func TestV010PetAllCurves(t *testing.T) {
	count := 0
	for k, d := range species {
		if !d.enabled {
			continue
		}
		count++
		for iv := -8; iv <= 8; iv++ {
			for lv := 1; lv <= 200; lv++ {
				hp, mp := limits(k, lv, iv)
				if hp < maxHP(lv)*92/100 || hp > maxHP(lv)*108/100 || mp < maxMP(lv)*92/100 || mp > maxMP(lv)*108/100 {
					t.Fatal(k, lv, iv, hp, mp)
				}
				if iv == 0 && (hp != maxHP(lv) || mp != maxMP(lv)) {
					t.Fatal("legacy curve")
				}
			}
		}
	}
	if count != 250 {
		t.Fatal(count)
	}
}

func TestV010PetGrowthAndStorage(t *testing.T) {
	f := setup(t)
	if !Pickup(&f.Assets, 2) {
		t.Fatal("pickup")
	}
	p := &f.Assets.Pets[0]
	prior := *p
	f.check(Command{Action: "pet_revive", Target: p.ID}, "")
	f.Hero.Cell = [2]int{73, 84}
	f.check(Command{Action: "pet_vault", Target: p.ID, Slot: 1}, "")
	f.check(Command{Action: "pet_pocket", Target: p.ID, Slot: 2}, "")
	f.check(Command{Action: "pet_team", Target: p.ID, Slot: 0}, "")
	p = &f.Assets.Pets[0]
	p.HP -= 5
	p.MP -= 3
	Gain(p, math.MaxInt)
	hp, mp := limits(p.Kind, 200, prior.IV)
	if p.Level != 200 || p.IV != prior.IV || hp-p.HP != 5 || mp-p.MP != 3 {
		t.Fatal(p)
	}
	e := Effective(*p, 1)
	hp, mp = limits(p.Kind, 3, p.IV)
	if e.Level != 3 || e.MaxHP != hp || e.MaxMP != mp || PowerBonus(e) != 0 {
		t.Fatal(e)
	}
	data, err := json.Marshal(f.Assets)
	if err != nil {
		t.Fatal(err)
	}
	var back store.Assets
	if err = json.Unmarshal(data, &back); err != nil || back.Pets[0] != *p || !back.PetDex[p.Kind] {
		t.Fatal(err, back)
	}
}

func TestV010PetDexPrivacyAndBackfill(t *testing.T) {
	f := setup(t)
	view := func() (guide, map[int]string, []preview) {
		raw := View(f.Atlas, f.Hero, f.Assets)
		return raw["dex"].(guide), raw["names"].(map[int]string), raw["previews"].([]preview)
	}
	dex, names, rows := view()
	if len(dex.Pets) != 0 || len(dex.Recipes) != 0 || dex.Total != 250 || dex.RecipesTotal != 120 || len(dex.Hints) != 5 || len(names) != 2 || len(rows) != 0 {
		t.Fatal(dex, names)
	}
	f.Assets.Pets = []store.Pet{create(2, 0, 1, 0), create(85, 1, 3, 0)}
	f.Assets.Pets[1].Place = "vault"
	dex, names, rows = view()
	if len(dex.Pets) != 2 || len(dex.Recipes) != 1 || dex.Recipes[0].Kind != 53 || names[53] == "" || len(rows) != 0 || f.Assets.PetDex != nil {
		t.Fatal(dex, rows)
	}
	f.Hero.Cell = [2]int{73, 84}
	f.check(Command{Action: "pet_pocket", Target: f.Assets.Pets[1].ID, Slot: 1}, "")
	if !f.Assets.RecipeDex["2+85"] || !f.Assets.PetDex[85] {
		t.Fatal(f.Assets)
	}
	dex, _, rows = view()
	if len(rows) != 1 || rows[0].Kind != 53 || len(dex.Pets) != 2 {
		t.Fatal(rows)
	}
	f.Assets.Pets = nil
	dex, _, rows = view()
	if len(dex.Recipes) != 1 || len(dex.Pets) != 2 || len(rows) != 0 {
		t.Fatal(dex, rows)
	}
}

func TestV010PetMixPityBoundAndRetry(t *testing.T) {
	f := setup(t)
	a := &f.Assets
	a.Pets = []store.Pet{create(2, 0, 1, 12), create(85, 1, 3, 12)}
	a.Pets[0].Bound = true
	cmd := Command{Action: "pet_mix", Target: a.Pets[0].ID, Other: a.Pets[1].ID, Confirm: true}
	first := slices.Clone(a.Pets)
	f.check(cmd, "", 99)
	if !slices.Equal(a.Pets, first) || a.MixMiss["2+85"] != 1 || !a.MixBound["2+85"] || a.MixSkill != 0 {
		t.Fatal(f.Change)
	}
	// Replacing both parents cannot launder prior bound protection.
	a.Pets = []store.Pet{create(2, 0, 1, 12), create(85, 1, 3, 12)}
	cmd.Target, cmd.Other = a.Pets[0].ID, a.Pets[1].ID
	f.check(cmd, "", 99)
	data, err := json.Marshal(*a)
	if err != nil {
		t.Fatal(err)
	}
	*a = store.Assets{}
	if err = json.Unmarshal(data, a); err != nil {
		t.Fatal(err)
	}
	v := View(f.Atlas, f.Hero, *a)["previews"].([]preview)[0]
	if !v.Allowed || v.Misses != 2 || !v.PriorBound || !v.Bound || v.Chance != 100 || !v.Guaranteed || v.Bonus != 12 {
		t.Fatal(v)
	}
	cmd.Confirm = false
	f.check(cmd, "CONFIRM_MIX")
	cmd.Confirm = true
	f.check(cmd, "")
	if len(a.Pets) != 1 || a.Pets[0].Kind != 53 || !a.Pets[0].Bound || a.Pets[0].Bonus != 12 || len(a.MixMiss) != 0 || len(a.MixBound) != 0 || a.MixSkill != 1 || f.Hero.Gold != "700" || !a.PetDex[53] {
		t.Fatal(f.Change)
	}
	saved := a.Pets[0]
	f.check(cmd, "INVALID_TARGET")
	if !reflect.DeepEqual(a.Pets[0], saved) {
		t.Fatal("re-roll")
	}
}

func TestV010PetCorePity(t *testing.T) {
	n := 0
	for kind := range bossCores {
		n++
		if rate, pity := CoreOdds(kind); rate != 15 || pity != 45 {
			t.Fatal(kind, rate, pity)
		}
	}
	if n != 15 {
		t.Fatal(n)
	}
	if rate, pity := CoreOdds(195); rate != 5 || pity != 100 {
		t.Fatal(rate, pity)
	}
}

func TestV010PetFullCollection(t *testing.T) {
	f := setup(t)
	for k, d := range species {
		if d.enabled {
			if !Pickup(&f.Assets, k) {
				t.Fatal(k)
			}
			f.Assets.Pets = nil
		}
	}
	dex := View(f.Atlas, f.Hero, f.Assets)["dex"].(guide)
	if len(dex.Pets) != 250 || len(dex.Recipes) != 120 || len(dex.Hints) != 0 {
		t.Fatal(len(dex.Pets), len(dex.Recipes))
	}
	for i, r := range dex.Recipes {
		key := [2]int{r.Main, r.Sub}
		if r.Cost <= 0 || r.Kind != recipes[key].result || i > 0 && dex.Recipes[i-1].Main > r.Main {
			t.Fatal(r)
		}
	}
}
