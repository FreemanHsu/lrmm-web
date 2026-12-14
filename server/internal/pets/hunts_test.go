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
	if len(active) != 250 || len(cores) != 248 || len(bossCores) != 15 || len(costs) != 120 || len(recipes) != 714 {
		t.Fatal("counts")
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
		if !Pickup(&a, kind) || a.Pets[0].HP != 0 || a.Pets[0].Level != species[kind].level {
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

func TestHuntRecipesThroughRevival(t *testing.T) {
	f := setup(t)
	f.Hero.Level = 200
	for key, cost := range costs {
		f.Hero.Gold = "1000000"
		f.Assets = store.Assets{}
		r := recipes[key]
		for _, kind := range key {
			if rate, _ := CoreOdds(kind); rate == 0 {
				t.Fatal("test expects eligible parent", kind)
			}
			if !Pickup(&f.Assets, kind) {
				t.Fatal(key)
			}
			id := f.Assets.Pets[len(f.Assets.Pets)-1].ID
			f.check(Command{Action: "pet_revive", Target: id}, "")
		}
		a := &f.Assets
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
		if v := inspect(a.Pets[0], a.Pets[1], true, 0, f.Hero.Gold, 0); !v.Allowed || v.Cost != cost || v.Kind != r.result {
			t.Fatal(key, v)
		}
		f.check(cmd, "", 99)
		if len(a.Pets) != 2 || a.MixSkill != 0 {
			t.Fatal("loss consumed materials")
		}
		a.Pets[1].Bound = true
		f.check(cmd, "", 0)
		if len(a.Pets) != 1 || a.Pets[0].Kind != r.result || !a.Pets[0].Bound || f.Hero.Gold != strconv.Itoa(1000000-60-2*cost) {
			t.Fatal(key, f.Change)
		}
	}
}
