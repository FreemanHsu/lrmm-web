package pets

import (
	"slices"
	"strconv"
	"strings"
	"testing"

	"lrmm/internal/store"
)

func TestOrderedPairReceipt(t *testing.T) {
	for _, route := range []struct{ main, sub, mainLevel, subLevel, kind, cost int }{
		{2, 85, 1, 3, 53, 100}, {268, 264, 70, 71, 281, 800},
	} {
		t.Run(direction(route.main, route.sub), func(t *testing.T) {
			f := setup(t)
			a := &f.Assets
			main, sub := create(route.main, 4, route.mainLevel, 0), create(route.sub, 15, route.subLevel, 0)
			a.Pets = []store.Pet{main, sub}
			f.Hero.Gold = strconv.Itoa(route.cost * 2)
			cmd := Command{Action: "pet_mix", Target: main.ID, Other: sub.ID, Confirm: true, Terms: &MixTerms{Price: strconv.Itoa(route.cost), RateBP: map[int]int{53: 4000, 281: 1500}[route.kind]}}
			f.check(Command{Action: "pet_mix", Target: sub.ID, Other: main.ID, Confirm: true}, "NO_RECIPE")
			if route.main == 268 {
				for i := range a.Pets {
					a.Pets[i].Level--
					f.check(cmd, "LEVEL_LOW")
					a.Pets[i].Level++
				}
			}
			a.Pets[0].Gear = store.Item{ID: "belt", Kind: 1330, Qty: 1, Slot: -1}
			f.check(cmd, "PET_EQUIPPED")
			a.Pets[0] = main
			a.Pets[1].HP = 0
			f.check(cmd, "PET_DEAD")
			a.Pets[1] = sub
			f.Hero.Gold = strconv.Itoa(route.cost - 1)
			f.check(cmd, "INSUFFICIENT_GOLD")
			f.Hero.Gold = strconv.Itoa(route.cost * 2)
			cmd.Terms.RateBP--
			f.check(cmd, "STALE_QUOTE")
			cmd.Terms.RateBP++
			rows := View(f.Atlas, f.Hero, *a)["previews"].([]preview)
			if len(rows) != 1 || !rows[0].Allowed || rows[0].MainLevel != route.mainLevel || rows[0].SubLevel != route.subLevel ||
				rows[0].Kind != route.kind || rows[0].RateBP != cmd.Terms.RateBP || rows[0].Cost != route.cost {
				t.Fatal(rows)
			}
			f.check(cmd, "", cmd.Terms.RateBP)
			key := direction(main.Kind, sub.Kind)
			if f.Hero.Gold != cmd.Terms.Price || a.MixMiss[key] != 1 || a.MixSkill != 0 ||
				!slices.Equal(a.Pets, []store.Pet{main, sub}) || !strings.Contains(f.Op.Result, "失败") {
				t.Fatal("failed roll changed materials or price")
			}
			cmd.Terms.Price = strconv.Itoa(route.cost / 4)
			cmd.Terms.RateBP = map[int]int{53: 4200, 281: 1533}[route.kind]
			f.check(cmd, "", cmd.Terms.RateBP-1)
			if f.Hero.Gold != strconv.Itoa(route.cost*3/4) || len(a.Pets) != 1 || a.Pets[0].Kind != route.kind || a.Pets[0].Slot != main.Slot ||
				a.MixSkill != 1 || a.MixMiss[key] != 0 || !strings.Contains(f.Op.Result, "成功") ||
				f.MixParents != [2]string{main.ID, sub.ID} {
				t.Fatal("wrong result or balance")
			}
			f.check(cmd, "INVALID_TARGET")
		})
	}
}
