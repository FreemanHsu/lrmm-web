package pets

import (
	"fmt"
	"slices"

	"lrmm/internal/combat"
	"lrmm/internal/economy"
	"lrmm/internal/growth"
	"lrmm/internal/maps"
	"lrmm/internal/store"
)

type recipe struct{ result, mainGrade, subGrade int }

// Keep the durable fields at the root of each private roster entry.
type rosterEntry struct {
	store.Pet
	EffectiveLevel int `json:"effective_level"`
	EffectiveHP    int `json:"effective_hp"`
	EffectiveMP    int `json:"effective_mp"`
	EffectiveMaxHP int `json:"effective_max_hp"`
	EffectiveMaxMP int `json:"effective_max_mp"`
	NextXP         int `json:"next_xp"`
}

type preview struct {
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

// Only reviewed zero-grade directions have a price in this version.
var costs = map[[2]int]int{{2, 85}: 100, {197, 193}: 200}

// Never infer the other direction or fall back to an ambiguous key.
func inspect(main, sub store.Pet, near bool, skill int, gold string) preview {
	key := [2]int{main.Kind, sub.Kind}
	r, ok := recipes[key]
	if !ok || main.ID == sub.ID {
		return preview{code: "NO_RECIPE"}
	}
	v := preview{Main: main.ID, Sub: sub.ID, Kind: r.result, Level: max(species[r.result].level, (main.Level+sub.Level)/2), Bonus: 1 + (main.Bonus+sub.Bonus)/2}
	v.Cost = costs[key]
	if v.Cost == 0 || !species[v.Kind].enabled || r.mainGrade != 0 || r.subGrade != 0 {
		v.code, v.Reason = "NO_RECIPE", "本版尚未开放此配方"
		return v
	}
	v.Chance = 80 + min(skill, 10)
	v.balance, ok = pay(gold, v.Cost)
	switch {
	case !near:
		v.code, v.Reason = "TOO_FAR", "请前往 057 出生点附近"
	case main.Place != "pocket" || sub.Place != "pocket":
		v.code, v.Reason = "NOT_IN_POCKET", "请将两只宠物放入口袋"
	case main.HP <= 0 || sub.HP <= 0:
		v.code, v.Reason = "PET_DEAD", "请先复活两只素材宠物"
	case main.Gear.ID != "" || sub.Gear.ID != "":
		v.code, v.Reason = "PET_EQUIPPED", "请先卸下宠物装备"
	case main.Level < species[main.Kind].level || sub.Level < species[sub.Kind].level:
		v.code, v.Reason = "LEVEL_LOW", "素材低于初始等级"
	case !ok:
		v.code, v.Reason = "INSUFFICIENT_GOLD", "随身金币不足"
	default:
		v.Allowed = true
	}
	return v
}

func View(atlas *maps.Atlas, c store.Character, a store.Assets) map[string]any {
	near := economy.NearHome(atlas, c)
	list := make([]rosterEntry, len(a.Pets))
	for i, p := range a.Pets {
		e := Effective(p, c.Level)
		list[i] = rosterEntry{Pet: p, EffectiveLevel: e.Level, EffectiveHP: e.HP, EffectiveMP: e.MP,
			EffectiveMaxHP: e.MaxHP, EffectiveMaxMP: e.MaxMP, NextXP: growth.PetNextXP(p.Level, combat.NextXP)}
	}
	if a.Pity == nil {
		a.Pity = map[int]int{}
	}
	names := make(map[int]string, len(species))
	for kind, d := range species {
		names[kind] = d.name
	}
	previews := []preview{}
	for _, main := range a.Pets {
		if main.Place != "pocket" {
			continue
		}
		for _, sub := range a.Pets {
			if sub.Place != "pocket" {
				continue
			}
			if v := inspect(main, sub, near, a.MixSkill, c.Gold); v.Kind != 0 {
				v.EffectiveLevel = growth.EffectiveLevel(c.Level, v.Level)
				previews = append(previews, v)
			}
		}
	}
	return map[string]any{"version": RulesVersion, "list": list, "names": names, "pity": a.Pity, "mix_skill": a.MixSkill, "granted": a.Grants["pet"], "near": near, "revive_cost": reviveCost, "previews": previews}
}

func mix(ch *store.Change, i int, cmd Command, near bool, roll func(int) int) string {
	a := &ch.Assets
	j := slices.IndexFunc(a.Pets, func(p store.Pet) bool { return p.ID == cmd.Other })
	if j < 0 || i == j {
		return "INVALID_TARGET"
	}
	main, sub := a.Pets[i], a.Pets[j]
	v := inspect(main, sub, near, a.MixSkill, ch.Hero.Gold)
	if !v.Allowed {
		return v.code
	}
	if !cmd.Confirm {
		return "CONFIRM_MIX"
	}
	ch.Hero.Gold = v.balance
	if roll(100) >= v.Chance {
		ch.Op.Result = fmt.Sprintf("合成失败，保留两只素材，-%d GP，技巧 %d", v.Cost, a.MixSkill)
		return ""
	}
	a.Pets[i] = create(v.Kind, main.Slot, v.Level, v.Bonus)
	a.Pets = slices.Delete(a.Pets, j, j+1)
	a.MixSkill = min(10, a.MixSkill+1)
	ch.Op.Result = fmt.Sprintf("合成成功，获得 Lv%d %s，力量 +%d，-%d GP，技巧 %d", v.Level, Name(v.Kind), v.Bonus, v.Cost, a.MixSkill)
	return ""
}
