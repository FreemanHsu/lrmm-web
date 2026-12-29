package pets

import (
	"strconv"
	"testing"

	"lrmm/internal/combat"
	"lrmm/internal/growth"
	"lrmm/internal/store"
)

func TestHuntCoreSources(t *testing.T) {
	f := setup(t)
	p, err := Publication()
	if err != nil {
		t.Fatal(err)
	}
	active := p["pets"].(map[int]any)
	cores := p["cores"].(map[int][2]int)
	if len(active) != 298 || len(cores) != 293 || len(bossCores) != 15 || len(costs) != 130 || len(recipes) != 714 {
		t.Fatal("counts")
	}
	for _, kind := range []int{53, 137, 302, 312, 315} {
		if active[kind] == nil || cores[kind] != [2]int{} || Roll(&store.Assets{}, kind, nil) {
			t.Fatal("expected fusion-only companion", kind)
		}
	}
	for _, k := range [][2]int{{310, 558}, {287, 299}, {833, 303}} {
		if _, ok := recipes[k]; ok || costs[k] != 0 {
			t.Fatal(k)
		}
	}
	wild, _, err := combat.Publication(f.Atlas)
	if err != nil {
		t.Fatal(err)
	}
	sources := map[int]bool{}
	for _, site := range wild {
		if site.Boss && (!bossCores[site.Kind] || cores[site.Kind][0] == 0) {
			t.Fatal("boss core", site)
		}
		if !site.Boss || newCores[site.Kind] {
			sources[site.Kind] = true
		}
	}
	for kind, odds := range cores {
		if !sources[kind] {
			t.Fatal("missing source", kind)
		}
		var a store.Assets
		if !PickupCore(&a, kind) || !a.Pets[0].Petrified || a.Pets[0].HP != a.Pets[0].MaxHP || a.Pets[0].Level != species[kind].level {
			t.Fatal(kind)
		}
		for i := 1; i < odds[1]; i++ {
			if Roll(&a, kind, func(int) int { return 999 }) {
				t.Fatal("early", kind, i)
			}
		}
		if odds[1] > 0 && (!Roll(&a, kind, nil) || a.Pity[kind] != 0) {
			t.Fatal("no pity", kind)
		}
		if !Roll(&a, kind, func(int) int { return odds[0] - 1 }) || Roll(&a, kind, func(int) int { return odds[0] }) {
			t.Fatal("probability", kind)
		}
	}
}

// Doctor Owl is a fusion-only ingredient, even on maps with wild sightings.
func (f *fixture) huntParent(kind int) {
	f.Helper()
	if kind == 137 {
		i := len(f.Assets.Pets)
		f.huntParent(197)
		f.huntParent(193)
		f.check(Command{Action: "pet_mix", Target: f.Assets.Pets[i].ID, Other: f.Assets.Pets[i+1].ID, Confirm: true}, "", 0)
		if len(f.Assets.Pets) != i+1 || f.Assets.Pets[i].Kind != kind {
			f.Fatal("missing crafted ingredient", kind)
		}
		return
	}
	if rate, _ := CoreOdds(kind); rate <= 0 || !PickupCore(&f.Assets, kind) {
		f.Fatal("no core source", kind)
	}
	f.check(revive(f.Assets.Pets[len(f.Assets.Pets)-1].ID), "")
}

func TestDragonChainThroughRevival(t *testing.T) {
	f := setup(t)
	f.huntParent(194)
	f.huntParent(213)
	mix := func(want, level, chance int, price string) {
		t.Helper()
		a := f.Assets.Pets
		parents := [2]string{a[0].ID, a[1].ID}
		f.check(Command{Action: "pet_mix", Target: parents[1], Other: parents[0], Confirm: true}, "NO_RECIPE")
		cmd := Command{Action: "pet_mix", Target: parents[0], Other: parents[1], Confirm: true, Terms: &MixTerms{Price: price, RateBP: chance}}
		f.check(cmd, "", 0)
		if f.MixParents != parents || len(f.Assets.Pets) != 1 {
			t.Fatal("wrong parents", f.Change)
		}
		p := f.Assets.Pets[0]
		if p.ID == parents[0] || p.ID == parents[1] || p.Kind != want || p.Level != level || p.HP <= 0 || p.Slot != 0 {
			t.Fatal(p)
		}
		f.check(cmd, "INVALID_TARGET")
	}
	mix(29, 20, 4000, "200")
	f.huntParent(208)
	mix(33, 29, 3000, "290")
	if f.Hero.Gold != "420" || f.Assets.MixSkill != 2 || !f.Assets.PetDex[29] || !f.Assets.PetDex[33] {
		t.Fatal(f.Change)
	}
}

func TestHuntRecipesThroughRevival(t *testing.T) {
	f := setup(t)
	f.Hero.Level = 200
	for key, cost := range costs {
		f.Hero.Gold = "1000000"
		f.Assets = store.Assets{}
		r := recipes[key]
		for _, kind := range key {
			f.huntParent(kind)
		}
		a := &f.Assets
		before, skill := 1000000-60, 0
		if key[1] == 137 {
			before -= 30 + 200 // Third revival and 197 + 193.
			skill = 1
		}
		if f.Hero.Gold != strconv.Itoa(before) || a.MixSkill != skill {
			t.Fatal("parent acquisition", key, f.Change)
		}
		cmd := Command{Action: "pet_mix", Target: a.Pets[0].ID, Other: a.Pets[1].ID, Confirm: true}
		if r.mainGrade+r.subGrade > 0 {
			f.check(cmd, "LEVEL_LOW")
		}
		for i, grade := range []int{r.mainGrade, r.subGrade} {
			if grade == 0 {
				continue
			}
			id := a.Pets[i].ID
			f.check(Command{Action: "pet_team", Target: id, Slot: i}, "")
			for range 2 * grade {
				p := &a.Pets[i]
				before := p.Level
				Gain(p, growth.PetNextXP(before, combat.NextXP))
				if p.Level != before+1 {
					t.Fatal(key, p)
				}
			}
			f.check(Command{Action: "pet_pocket", Target: id, Slot: i}, "")
		}
		v := quoteMix(a.Pets[0], a.Pets[1], true, f.Hero.Gold, *a)
		if !v.Allowed || v.Cost != cost || v.Kind != r.result || v.MainLevel != species[key[0]].level+2*r.mainGrade || v.SubLevel != species[key[1]].level+2*r.subGrade {
			t.Fatal(key, v)
		}
		if costs[[2]int{key[1], key[0]}] == 0 {
			f.check(Command{Action: "pet_mix", Target: cmd.Other, Other: cmd.Target, Confirm: true}, "NO_RECIPE")
		}
		a.Pets[1].Bound = true
		cmd.Confirm = false
		f.check(cmd, "CONFIRM_MIX")
		cmd.Confirm = true
		retry := (cost + 3) / 4
		for miss := range 3 {
			price := cost
			if miss > 0 {
				price = retry
			}
			q := quoteMix(a.Pets[0], a.Pets[1], true, f.Hero.Gold, *a)
			if !q.Allowed || q.Cost != price || !q.Bound || q.Misses != miss || q.Guaranteed != (miss == 2) {
				t.Fatal(key, q)
			}
			cmd.Terms = &MixTerms{Price: strconv.Itoa(price + 1), RateBP: q.RateBP}
			f.check(cmd, "STALE_QUOTE")
			cmd.Terms.Price = strconv.Itoa(price)
			if miss == 2 {
				if q.Chance != 100 {
					t.Fatal(key, q)
				}
				f.check(cmd, "")
				break
			}
			f.check(cmd, "", 9999)
			if len(a.Pets) != 2 || a.Pets[0].ID != cmd.Target || a.Pets[1].ID != cmd.Other || a.MixSkill != skill || f.Hero.Gold != strconv.Itoa(before-cost-miss*retry) {
				t.Fatal("loss changed materials or wrong charge", key, f.Change)
			}
		}
		if len(a.Pets) != 1 || a.Pets[0].Kind != r.result || !a.Pets[0].Bound || a.Pets[0].Level != v.Level || a.Pets[0].Bonus != v.Bonus ||
			f.Hero.Gold != strconv.Itoa(before-cost-2*retry) || a.MixSkill != skill+1 || len(a.MixMiss) != 0 || len(a.MixBound) != 0 {
			t.Fatal(key, f.Change)
		}
		t.Logf("direction=%d+%d result=%d grades=%d,%d price=%d", key[0], key[1], r.result, r.mainGrade, r.subGrade, cost)
	}
}
