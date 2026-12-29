package store

import (
	"lrmm/content"
	"lrmm/internal/growth"
	"lrmm/internal/tuning"
	"maps"
	"slices"
	"strconv"
	"strings"
)

// Copy before modifying a candidate. A rejected operation cannot award discovery.
func (a *Assets) ClonePetBook() {
	a.MixXP = maps.Clone(a.MixXP)
	a.PetDex = maps.Clone(a.PetDex)
	a.RecipeDex = maps.Clone(a.RecipeDex)
	a.MixMiss = maps.Clone(a.MixMiss)
	a.MixBound = maps.Clone(a.MixBound)
	a.RememberRoster()
}

// Old saves can discover existing pets even before their first post-upgrade kill.
// Remember them before a trade or a successful mix removes the last instance.
func (a *Assets) RememberRoster() {
	for _, p := range a.Pets {
		if a.PetDex == nil {
			a.PetDex = map[int]bool{}
		}
		a.PetDex[p.Kind] = true
	}
	if len(a.PetDex) == 0 {
		return
	}
	for pair, key := range content.RecipeDirections {
		if a.PetDex[pair[0]] && a.PetDex[pair[1]] {
			if a.RecipeDex == nil {
				a.RecipeDex = map[string]bool{}
			}
			a.RecipeDex[key] = true
		}
	}
}

// Progress can predate the recipe index. Derive these two unlocks from the
// saved character, without granting either parent or changing trade discovery.
func (a *Assets) RememberProgressRecipes() {
	remember := func(pair [2]int) {
		key, ok := content.RecipeDirections[pair]
		if !ok || content.RecipePrice(pair) == 0 || a.RecipeDex[key] {
			return
		}
		if a.RecipeDex == nil {
			a.RecipeDex = map[string]bool{}
		}
		a.RecipeDex[key] = true
	}
	if a.MixSkill > 0 {
		remember([2]int{25, 121})
	}
	if a.Grants["quest:2"] {
		remember([2]int{193, 177})
	}
}

func direction(key string) bool {
	left, right, ok := strings.Cut(key, "+")
	if !ok {
		return false
	}
	for _, v := range []string{left, right} {
		n, err := strconv.Atoi(v)
		if err != nil || n <= 0 || n >= coreBase || strconv.Itoa(n) != v {
			return false
		}
	}
	return true
}

func CompatibleCollection(a Assets) bool { return validPetBook(a) }

func validPetBook(a Assets) bool {
	for tier, xp := range a.MixXP {
		if tier < 1 || tier > 10 || xp < 1 || xp > growth.MixMaxXP {
			return false
		}
	}
	if len(a.PetDex) > 350 || len(a.RecipeDex) > 180 || len(a.MixMiss) > 180 {
		return false
	}
	for k, v := range a.PetDex {
		if !v || k <= 0 || k >= coreBase {
			return false
		}
	}
	for k, v := range a.RecipeDex {
		if !v || !direction(k) {
			return false
		}
	}
	for k, v := range a.MixMiss {
		if v < 1 || v > 2 || !a.RecipeDex[k] {
			return false
		}
	}
	for k, v := range a.MixBound {
		if !v || a.MixMiss[k] == 0 {
			return false
		}
	}
	return true
}

func persistentPetBook(old, next Assets) bool { return persistentMix(old, next, [2]string{}) }

func persistentMix(old, next Assets, parents [2]string) bool {
	for k := range old.PetDex {
		if !next.PetDex[k] {
			return false
		}
	}
	for k := range old.RecipeDex {
		if !next.RecipeDex[k] {
			return false
		}
	}
	if parents == ([2]string{}) {
		return maps.Equal(old.MixXP, next.MixXP) && maps.Equal(old.MixMiss, next.MixMiss) && maps.Equal(old.MixBound, next.MixBound)
	}
	if parents[0] == "" || parents[1] == "" || parents[0] == parents[1] {
		return false
	}
	var main, sub Pet
	kept := map[string]Pet{}
	for _, p := range old.Pets {
		switch p.ID {
		case parents[0]:
			main = p
		case parents[1]:
			sub = p
		default:
			kept[p.ID] = p
		}
	}
	if main.Protected || sub.Protected || main.Place != "pocket" || sub.Place != "pocket" || !main.Alive() || !sub.Alive() || main.Gear.ID != "" || sub.Gear.ID != "" {
		return false
	}
	kinds := [2]int{main.Kind, sub.Kind}
	key := content.RecipeDirections[kinds]
	if key == "" || !next.RecipeDex[key] {
		return false
	}
	for _, m := range []map[string]int{old.MixMiss, next.MixMiss} {
		for k := range m {
			if k != key && (old.MixMiss[k] != next.MixMiss[k] || old.MixBound[k] != next.MixBound[k]) {
				return false
			}
		}
	}
	product := content.RecipeProduct(kinds)
	tier := growth.MixTier(product)
	gain := 2
	if next.MixMiss[key] > 0 {
		gain = 1
	}
	if tier == 0 || next.MixXP[tier] != min(growth.MixMaxXP, old.MixXP[tier]+gain) {
		return false
	}
	for i := 1; i <= 10; i++ {
		if i != tier && old.MixXP[i] != next.MixXP[i] {
			return false
		}
	}
	bookBound, ok := mixPayment(old, next, key, tier)
	if !ok {
		return false
	}
	bound := bookBound || main.Bound || sub.Bound || old.MixBound[key] || next.BoundGold < old.BoundGold
	if n := next.MixMiss[key]; n > 0 {
		return n <= 2 && n == old.MixMiss[key]+1 && next.MixBound[key] == bound && slices.Equal(old.Pets, next.Pets) && old.MixSkill == next.MixSkill
	}
	// Reset only on the directed success that consumed these exact two parents.
	if len(next.Pets) != len(old.Pets)-1 || next.MixSkill != min(old.MixSkill+1, 10) {
		return false
	}
	for _, p := range next.Pets {
		if p.ID == parents[0] || p.ID == parents[1] {
			return false
		}
		if prior, exists := kept[p.ID]; exists {
			if p != prior {
				return false
			}
			delete(kept, p.ID)
		} else if p.Kind != product || p.Origin != "合成" || p.MixCount != min(65535, main.MixCount+1) ||
			p.Level != growth.Inherit(main.Kind, sub.Kind, product, main.Level, sub.Level).Level ||
			p.XP != 0 || p.Bonus != min(12, 1+(main.Bonus+sub.Bonus)/2) || p.HP != p.MaxHP || p.MP != p.MaxMP || p.Gear.ID != "" || p.Bound != bound || p.Place != "pocket" || p.Slot != main.Slot || !next.PetDex[p.Kind] {
			return false
		}
	}
	return len(kept) == 0
}

func immutablePet(prior, pet Pet) bool {
	return prior.MixCount == pet.MixCount && prior.Origin == pet.Origin && prior.Sex == pet.Sex && prior.Focus == pet.Focus && (!pet.Petrified || prior.Petrified) && prior.Kind == pet.Kind && prior.IV == pet.IV && prior.Bonus == pet.Bonus && (!prior.Bound || pet.Bound)
}

// A mix cannot move, replace or create inventory. The only allowed cost in
// addition to the wallet is one exact book on an eligible first attempt.
func mixPayment(old, next Assets, key string, tier int) (bound, ok bool) {
	if !slices.Equal(old.Vault, next.Vault) || !maps.Equal(old.Gear, next.Gear) {
		return false, false
	}
	if slices.Equal(old.Bag, next.Bag) {
		return false, true
	}
	rate := tuning.Scale(growth.TechniqueAt(tier, old.MixXP).Rate, tuning.Current().FusionPercent)
	book := growth.BookRate(rate, old.MixMiss[key])
	if len(old.Bag) != len(next.Bag)+1 || book == 0 || book == 10000 && next.MixMiss[key] > 0 {
		return false, false
	}
	for i, x := range old.Bag {
		if i < len(next.Bag) && next.Bag[i] == x {
			continue
		}
		return x.Bound, x.Kind == 3316 && x.Qty == 1 && slices.Equal(old.Bag[i+1:], next.Bag[i:])
	}
	return false, false
}

// Recompute the price using the published direction and pre-attempt state.
// The first miss must pay full price; a successful retry still pays 25%.
func validMixCharge(old, next Assets, parents [2]string, wallet, balance int64) bool {
	var kinds [2]int
	for _, p := range old.Pets {
		for i, id := range parents {
			if p.ID == id {
				kinds[i] = p.Kind
			}
		}
	}
	cost := tuning.Scale(content.RecipePrice(kinds), tuning.Current().MixPercent)
	if old.MixMiss[content.RecipeDirections[kinds]] > 0 {
		cost = tuning.Scale(cost, 25)
	}
	bound := old.BoundGold
	if int64(bound) > balance {
		bound -= min(bound, cost)
	}
	return cost > 0 && wallet-balance == int64(cost) && next.BoundGold == bound
}
