package pets

import (
	"crypto/sha256"
	"encoding/json"
	"fmt"
	"slices"
	"strconv"
	"testing"

	"lrmm/internal/store"
)

// Exercise all enabled directions through the same quote and mutation code as
// a customer at the assistant. The failures are injected, not sampled rates.
func TestPublishedMixProtection(t *testing.T) {
	f := setup(t)
	if len(costs) != 130 || costs[[2]int{193, 197}] != 0 {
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

func TestPrevious128AndNewRoutes(t *testing.T) {
	pub, err := Publication()
	if err != nil {
		t.Fatal(err)
	}
	var prior [][6]int
	for _, row := range pub["recipes"].([][6]int) {
		switch row {
		case [6]int{208, 21, 269, 0, 0, 260}, [6]int{257, 216, 259, 0, 0, 300}:
			continue
		}
		prior = append(prior, row)
	}
	raw, err := json.Marshal(prior)
	// The reviewed 23b7c319 sorted recipe rows include both grades and price.
	if err != nil || len(prior) != 128 || fmt.Sprintf("%x", sha256.Sum256(raw)) != "5c8d7d2df5b428aa986ac05b06e9a8126897cf793d6210cc170ceb75cf62e7c2" {
		t.Fatal("previous directions changed", err)
	}
	for _, tc := range []struct{ a, b, x, y, product, level, cost, retry, tier, rate int }{
		{208, 21, 16, 9, 269, 26, 260, 65, 2, 3000},
		{257, 216, 13, 13, 259, 25, 300, 75, 2, 3000},
		{1912, 1905, 186, 178, 1268, 200, 2300, 575, 10, 166},
	} {
		main, sub := newborn(tc.a, 0, tc.x, 0), newborn(tc.b, 1, tc.y, 0)
		main.Sex, sub.Sex = "雌", "雌"
		a := store.Assets{Pets: []store.Pet{main, sub}}
		Discover(&a)
		v := quoteMix(main, sub, true, "9000", a)
		if !v.Allowed || !a.RecipeDex[direction(tc.a, tc.b)] || a.RecipeDex[direction(tc.b, tc.a)] || v.Kind != tc.product || v.Level != tc.level || v.Cost != tc.cost || v.RetryCost != tc.retry || v.Tier != tc.tier || v.RateBP != tc.rate {
			t.Fatal(tc, v)
		}
		g := trainingFor(main, sub, v)
		if tc.tier == 10 && (g.OwnerRequired != 198 || g.Rank != 7 || g.NextRank != (trainingSteps{}) || g.NextLevel != (trainingSteps{}) || v.TrainBoth != 200) {
			t.Fatal("cap or owner threshold", g, v)
		}
		if tc.tier == 2 && (g.Rank != 2 || g.NextMP != 16 || g.NextRank.Both == 0) {
			t.Fatal("training benefit", g)
		}
		if r, p := CoreOdds(tc.product); r == 0 || p == 0 {
			t.Fatal("wild alternative lost")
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
