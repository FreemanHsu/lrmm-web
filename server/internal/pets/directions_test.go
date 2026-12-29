package pets

import (
	"slices"
	"strconv"
	"testing"

	"lrmm/internal/store"
)

// Exercise all enabled directions through the same quote and mutation code as
// a customer at the assistant. The failures are injected, not sampled rates.
func TestPublishedMixProtection(t *testing.T) {
	f := setup(t)
	if len(costs) != 128 || costs[[2]int{193, 197}] != 0 {
		t.Fatal("review the published direction set")
	}
	for pair, cost := range costs {
		r := recipes[pair]
		main := newborn(pair[0], 0, species[pair[0]].level+2*r.mainGrade, 2)
		sub := newborn(pair[1], 1, species[pair[1]].level+2*r.subGrade, 4)
		main.Origin, sub.Origin = "核心", "核心"
		key := direction(main.Kind, sub.Kind)
		retry := (cost + 3) / 4
		budget := cost + 2*retry
		f.Change = store.Change{Hero: f.Hero, Assets: store.Assets{Pets: []store.Pet{main, sub}, BoundGold: budget}}
		f.Hero.Gold = strconv.Itoa(budget)
		Discover(&f.Assets)
		cmd := Command{Action: "pet_mix", Target: main.ID, Other: sub.ID, Confirm: true}
		stone := main
		stone.Petrified = true
		f.Assets.Pets[0] = stone
		f.check(cmd, "PET_DEAD")
		f.Assets.Pets[0] = main
		for attempt := 0; attempt < 3; attempt++ {
			price := cost
			if attempt > 0 {
				price = retry
			}
			v := quoteMix(main, sub, true, f.Hero.Gold, f.Assets)
			if !v.Allowed || v.Cost != price || v.RetryCost != retry || v.Kind != r.result || v.Misses != attempt ||
				v.Guaranteed != (attempt == 2) || v.PriorBound != (attempt > 0) || !v.Bound {
				t.Fatal(key, v)
			}
			book, _ := projectBook(f.Assets)
			index := slices.IndexFunc(book.Recipes, func(q formula) bool {
				return q.Main == main.Kind && q.Sub == sub.Kind
			})
			if index < 0 {
				t.Fatal(key, "missing learned direction")
			}
			q := book.Recipes[index]
			if q.Tier != v.Tier || q.Cost != v.Cost || q.RetryCost != v.RetryCost || q.Misses != v.Misses ||
				q.PriorBound != v.PriorBound || q.MainLevel != v.MainLevel || q.SubLevel != v.SubLevel {
				t.Fatal(key, "book and quote disagree", q, v)
			}
			cmd.Terms = &MixTerms{Price: strconv.Itoa(price + 1), RateBP: v.RateBP}
			f.check(cmd, "STALE_QUOTE")
			cmd.Terms.Price = strconv.Itoa(price)
			if attempt < 2 {
				f.check(cmd, "", 9999)
				if !slices.Equal(f.Assets.Pets, []store.Pet{main, sub}) || f.Assets.MixSkill != 0 ||
					f.Hero.Gold != strconv.Itoa((2-attempt)*retry) {
					t.Fatal(key, "failure changed parents, skill or balance")
				}
			} else {
				f.check(cmd, "")
			}
		}
		if len(f.Assets.Pets) != 1 || f.Hero.Gold != "0" || f.Assets.MixSkill != 1 ||
			f.Assets.MixMiss[key] != 0 || f.Assets.MixBound[key] {
			t.Fatal(key, "wrong guaranteed settlement")
		}
		p := f.Assets.Pets[0]
		if p.Origin != "合成" || !p.ValidIdentity() || !p.Alive() || p.ID == main.ID || p.ID == sub.ID ||
			!p.Bound || p.MixCount != 1 || len(f.Assets.MixXP) != 1 || f.Assets.MixXP[(species[r.result].level+19)/20] != 4 || p.Bonus != 4 || p.Kind != r.result || p.Slot != main.Slot {
			t.Fatal(key, p)
		}
	}
}

func TestTechniqueProjectionAndMastery(t *testing.T) {
	f := setup(t)
	f.Assets = store.Assets{MixSkill: 8, Pets: []store.Pet{newborn(197, 0, 11, 0), newborn(193, 1, 11, 0)}}
	f.Assets.Pets[0].MixCount = 3
	read := func() preview { return View(f.Atlas, f.Hero, f.Assets)["previews"].([]preview)[0] }
	if q := read(); q.Tier != 2 || q.RateBP != 3000 || q.MixCount != 4 || q.Level != 21 || q.TrainBoth != 22 || f.Assets.MixXP != nil {
		t.Fatal(q)
	}
	f.Assets.MixXP = map[int]int{1: 29, 2: 2}
	if q := read(); q.RateBP != 3200 {
		t.Fatal(q)
	}
	f.Assets.MixXP[1] = 30
	if q := read(); q.RateBP != 4266 {
		t.Fatal(q)
	}
	cmd := Command{Action: "pet_mix", Target: f.Assets.Pets[0].ID, Other: f.Assets.Pets[1].ID, Confirm: true, Terms: &MixTerms{Price: "200", RateBP: 4200}}
	f.check(cmd, "STALE_QUOTE")
	cmd.Terms.RateBP = 4266
	f.check(cmd, "", 4265)
	if f.Assets.Pets[0].MixCount != 4 || f.Assets.MixXP[2] != 4 || f.Assets.MixXP[1] != 30 {
		t.Fatal(f.Assets)
	}
}
