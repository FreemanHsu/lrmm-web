package pets

import (
	"fmt"
	"slices"

	"lrmm/internal/combat"
	"lrmm/internal/economy"
	"lrmm/internal/growth"
	"lrmm/internal/maps"
	"lrmm/internal/store"
	"lrmm/internal/tuning"
)

type recipe struct{ result, mainGrade, subGrade int }

// Keep the durable fields at the root of each private roster entry.
type rosterEntry struct {
	Race        int                  `json:"race"`
	BaseLevel   int                  `json:"base_level"`
	NormalLimit int                  `json:"normal_limit"`
	State       string               `json:"state"`
	Attributes  combat.PetAttributes `json:"attributes"`
	Innate      combat.InnateSkill   `json:"innate"`
	Role        string               `json:"role"`
	Affinity    string               `json:"affinity"`
	PowerBonus  int                  `json:"power_bonus"`
	CoreRate    int                  `json:"core_rate"`
	CorePity    int                  `json:"core_pity"`
	store.Pet
	EffectiveLevel int `json:"effective_level"`
	EffectiveHP    int `json:"effective_hp"`
	EffectiveMP    int `json:"effective_mp"`
	EffectiveMaxHP int `json:"effective_max_hp"`
	EffectiveMaxMP int `json:"effective_max_mp"`
	NextXP         int `json:"next_xp"`
}

type preview struct {
	Training   trainingGuide      `json:"training"`
	RetryCost  int                `json:"retry_cost"`
	Tier       int                `json:"tier"`
	RateBP     int                `json:"rate_bp"`
	BookRateBP int                `json:"book_rate_bp"`
	MixCount   int                `json:"mix_count"`
	Heritage   growth.Inheritance `json:"heritage"`
	TrainA     int                `json:"train_main"`
	TrainB     int                `json:"train_sub"`
	TrainBoth  int                `json:"train_both"`

	Misses         int  `json:"misses"`
	Guaranteed     bool `json:"guaranteed"`
	PriorBound     bool `json:"prior_bound"`
	MainLevel      int  `json:"main_required_level"`
	SubLevel       int  `json:"sub_required_level"`
	Bound          bool `json:"bound"`
	boundBalance   int
	EffectiveLevel int    `json:"effective_level"`
	Main           string `json:"main"`
	Sub            string `json:"sub"`
	Kind           int    `json:"kind"`
	Allowed        bool   `json:"allowed"`
	Reason         string `json:"reason"`
	Cost           int    `json:"cost"`
	Chance         int    `json:"chance"`
	Level          int    `json:"level"`
	Bonus          int    `json:"bonus"`
	code           string
	balance        string
}

// The generated expansion registers only reviewed, obtainable directions.
var costs = map[[2]int]int{{2, 85}: 100, {197, 193}: 200}

const (
	gradeLevels       = 2
	retryPercent      = 25
	guaranteedAttempt = 3
)

func (r recipe) requiredLevels(key [2]int) (int, int) {
	return species[key[0]].level + gradeLevels*r.mainGrade, species[key[1]].level + gradeLevels*r.subGrade
}

// The field guide and the binding quote must agree even after a failed roll.
func (r recipe) terms(key [2]int, a store.Assets, rates tuning.Values) formula {
	id := direction(key[0], key[1])
	mainLevel, subLevel := r.requiredLevels(key)
	cost := tuning.Scale(costs[key], rates.MixPercent)
	retry := tuning.Scale(cost, retryPercent)
	if a.MixMiss[id] > 0 {
		cost = retry
	}
	return formula{
		Main: key[0], Sub: key[1], Kind: r.result, Race: Race(r.result),
		MainLevel: mainLevel, SubLevel: subLevel, Tier: growth.MixTier(r.result),
		Cost: cost, RetryCost: retry, Misses: a.MixMiss[id], PriorBound: a.MixBound[id],
	}
}

// Never infer the other direction or fall back to an ambiguous key.
func quoteMix(main, sub store.Pet, near bool, gold string, a store.Assets) preview {
	key := [2]int{main.Kind, sub.Kind}
	r, ok := recipes[key]
	if !ok || main.ID == sub.ID || species[r.result].name == "" {
		return preview{code: "NO_RECIPE"}
	}
	rates := tuning.Current()
	q := r.terms(key, a, rates)
	v := preview{
		Main: main.ID, Sub: sub.ID, Kind: q.Kind, Tier: q.Tier,
		MainLevel: q.MainLevel, SubLevel: q.SubLevel, Cost: q.Cost, RetryCost: q.RetryCost,
		Misses: q.Misses, PriorBound: q.PriorBound, Guaranteed: q.Misses >= guaranteedAttempt-1,
		MixCount: min(65535, main.MixCount+1), Bonus: min(12, 1+(main.Bonus+sub.Bonus)/2),
	}
	if v.Cost == 0 || !species[v.Kind].enabled {
		v.code, v.Reason = "NO_RECIPE", "本版尚未开放此配方"
		return v
	}
	inherit := func(m, n int) growth.Inheritance { return growth.Inherit(main.Kind, sub.Kind, v.Kind, m, n) }
	v.Heritage = inherit(main.Level, sub.Level)
	v.Level = v.Heritage.Level
	nextA, nextB := min(200, main.Level+1), min(200, sub.Level+1)
	v.TrainA, v.TrainB = inherit(nextA, sub.Level).Level, inherit(main.Level, nextB).Level
	v.TrainBoth = inherit(nextA, nextB).Level
	v.RateBP = min(10000, tuning.Scale(growth.TechniqueAt(v.Tier, a.MixXP).Rate, rates.FusionPercent))
	if v.Guaranteed {
		v.RateBP = 10000
	}
	v.BookRateBP = growth.BookRate(v.RateBP, v.Misses)
	v.Chance = v.RateBP / 100
	// Price the exact same wallet copy for the preview, a failed roll,
	// and the eventual successful mix. The optional book is priced separately.
	quote := store.Change{Hero: store.Character{Gold: gold}, Assets: store.Assets{BoundGold: a.BoundGold}}
	bound, code := economy.Spend(&quote, v.Cost)
	v.Bound = main.Bound || sub.Bound || bound || v.PriorBound
	v.balance, v.boundBalance = quote.Hero.Gold, quote.Assets.BoundGold
	switch {
	case main.Protected || sub.Protected:
		v.code, v.Reason = "PET_PROTECTED", "请先解除素材宠物的保护"
	case !near:
		v.code, v.Reason = "TOO_FAR", "请走到合成助手或宠物服务处附近"
	case main.Place != "pocket" || sub.Place != "pocket":
		v.code, v.Reason = "NOT_IN_POCKET", "请将两只宠物放入口袋"
	case !main.Alive() || !sub.Alive():
		v.code, v.Reason = "PET_DEAD", "请先复活两只素材宠物"
	case main.Gear.ID != "" || sub.Gear.ID != "":
		v.code, v.Reason = "PET_EQUIPPED", "请先卸下宠物装备"
	case main.Level < v.MainLevel || sub.Level < v.SubLevel:
		v.code, v.Reason = "LEVEL_LOW", fmt.Sprintf("主宠需 Lv.%d，副宠需 Lv.%d（按实际等级）", v.MainLevel, v.SubLevel)
	case code != "":
		v.code, v.Reason = code, "随身金币不足"
	default:
		v.Allowed = true
	}
	return v
}

func View(atlas *maps.Atlas, c store.Character, a store.Assets) map[string]any {
	return ViewAt(atlas, c, a, "")
}

func ViewAt(atlas *maps.Atlas, c store.Character, a store.Assets, service string) map[string]any {
	near := nearAssistant(atlas, c, service)
	mixNear := near
	if n, ok := maps.Town(service); ok {
		mixNear = near && AllowsAssistant(n, "pet_mix")
	}
	list := make([]rosterEntry, len(a.Pets))
	for i, p := range a.Pets {
		e := Effective(p, c.Level)
		r := role(p.Kind)
		rate, pity := rates(p.Kind)
		actor := combat.Companion{Pet: e, Race: Race(p.Kind), GearPower: GearBonus(p) + PowerBonus(e)}
		base := species[p.Kind].level
		state := "正常"
		switch {
		case p.Petrified:
			state = "石化"
		case !p.Alive() && p.Origin == "":
			state = "待复活"
		case !p.Alive():
			state = "战死"
		}
		list[i] = rosterEntry{Race: actor.Race, BaseLevel: base, NormalLimit: min(200, base+25), State: state, Attributes: actor.Attributes(), Innate: combat.Innate(actor.Race, p.Level),
			Role: r.role, Affinity: r.affinity, PowerBonus: PowerBonus(e), CoreRate: rate, CorePity: pity, Pet: p, EffectiveLevel: e.Level, EffectiveHP: e.HP, EffectiveMP: e.MP,
			EffectiveMaxHP: e.MaxHP, EffectiveMaxMP: e.MaxMP, NextXP: growth.PetNextXP(p.Level, combat.NextXP)}
	}
	if a.Pity == nil {
		a.Pity = map[int]int{}
	}
	a = previewBook(a)
	dex, names := projectBook(a)
	previews := []preview{}
	for _, main := range a.Pets {
		if main.Place != "pocket" {
			continue
		}
		for _, sub := range a.Pets {
			if sub.Place != "pocket" {
				continue
			}
			if !a.RecipeDex[direction(main.Kind, sub.Kind)] {
				continue
			}
			if v := quoteMix(main, sub, mixNear, c.Gold, a); v.Kind != 0 {
				v.EffectiveLevel = growth.EffectiveLevel(c.Level, v.Level)
				v.Training = trainingFor(main, sub, v)
				previews = append(previews, v)
			}
		}
	}
	var techniques [10]growth.Technique
	for i := range techniques {
		techniques[i] = growth.TechniqueAt(i+1, a.MixXP)
	}
	return map[string]any{"techniques": techniques, "version": RulesVersion, "list": list, "names": names, "dex": dex, "books": pages(a), "pity": a.Pity, "mix_skill": a.MixSkill, "granted": a.Grants["pet"], "near": near, "vault_near": economy.NearVaultAt(atlas, c, service), "revive_cost": tuning.Current().ReviveGP, "previews": previews}
}

// A failed attempt buys protection on this exact ordered pair. Bound currency
// or parents cannot finance a subsequently tradeable guaranteed result.
func noteMiss(a *store.Assets, key string, bound bool) {
	if a.MixMiss == nil {
		a.MixMiss = map[string]int{}
	}
	a.MixMiss[key]++
	if bound {
		if a.MixBound == nil {
			a.MixBound = map[string]bool{}
		}
		a.MixBound[key] = true
	}
}

func mix(ch *store.Change, i int, cmd Command, near bool, roll func(int) int) string {
	a := &ch.Assets
	j := slices.IndexFunc(a.Pets, func(p store.Pet) bool { return p.ID == cmd.Other })
	if j < 0 || i == j {
		return "INVALID_TARGET"
	}
	main, sub := a.Pets[i], a.Pets[j]
	key := direction(main.Kind, sub.Kind)
	if !a.RecipeDex[key] {
		return "NO_RECIPE"
	}
	v := quoteMix(main, sub, near, ch.Hero.Gold, *a)
	if !v.Allowed {
		return v.code
	}
	if !cmd.Confirm {
		return "CONFIRM_MIX"
	}
	book := -1
	if cmd.Book != "" {
		if v.BookRateBP <= v.RateBP {
			return "MIX_BOOK_UNAVAILABLE"
		}
		book = slices.IndexFunc(a.Bag, func(x store.Item) bool { return x.ID == cmd.Book && x.Kind == 3316 && x.Qty == 1 })
		if book < 0 {
			return "NO_ITEM"
		}
		if cmd.Terms == nil {
			return "STALE_QUOTE"
		}
		v.RateBP = v.BookRateBP
		v.Bound = v.Bound || a.Bag[book].Bound
	}
	if q := cmd.Terms; q != nil && (q.Price != fmt.Sprint(v.Cost) || q.RateBP != v.RateBP) {
		return "STALE_QUOTE"
	}
	if book >= 0 {
		a.Bag = slices.Delete(a.Bag, book, book+1)
	}
	ch.MixParents = [2]string{main.ID, sub.ID}
	ch.Hero.Gold, a.BoundGold = v.balance, v.boundBalance
	success := v.Guaranteed || roll(10000) < v.RateBP
	if a.MixXP == nil {
		a.MixXP = map[int]int{}
	}
	gain := 1
	if success {
		gain = 2
	}
	before := a.MixXP[v.Tier]
	a.MixXP[v.Tier] = min(growth.MixMaxXP, before+gain)
	progress := fmt.Sprintf("合成技艺 %d 经验 %d→%d", v.Tier, before, a.MixXP[v.Tier])
	if book >= 0 {
		progress += "，消耗合成之书 ×1"
	}
	if !success {
		noteMiss(a, key, v.Bound)
		ch.Op.Result = fmt.Sprintf("合成失败，保留两只素材，-%d GP，%s", v.Cost, progress)
		return ""
	}
	delete(a.MixMiss, key)
	delete(a.MixBound, key)
	// Match the omitempty representation after a database round-trip.
	if len(a.MixMiss) == 0 {
		a.MixMiss = nil
	}
	if len(a.MixBound) == 0 {
		a.MixBound = nil
	}
	a.Pets[i] = newborn(v.Kind, main.Slot, v.Level, v.Bonus)
	a.Pets[i].Bound = v.Bound
	a.Pets[i].MixCount = v.MixCount
	a.Pets = slices.Delete(a.Pets, j, j+1)
	a.MixSkill = min(10, a.MixSkill+1)
	Discover(a)
	ch.Op.Result = fmt.Sprintf("合成成功，获得 Lv%d %s，力量 +%d，-%d GP，%s", v.Level, Name(v.Kind), v.Bonus, v.Cost, progress)
	return ""
}
