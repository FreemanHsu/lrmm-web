package economy

import (
	"fmt"
	"maps"
	"slices"
	"strconv"

	"lrmm/content"
	"lrmm/internal/store"
)

var standardItems map[int]definition

func registerGear() {
	for id, d := range items {
		d.BoundNoSale = store.SharedMaterial(id)
		items[id] = d
		if d.Part == "" {
			continue
		}
		d.Quality = grade(d.Level)
		d.Stats = &[6]int{d.bonus.Str, d.bonus.Dex, d.bonus.Aim, d.bonus.Luck}
		if d.Part == "weapon" {
			typ, _ := strconv.Atoi(d.Template)
			d.Appearance = 5911 + typ
		}
		if d.Part == "armor" {
			d.Appearance = 5905
		}
		items[id] = d
	}
	standardItems = maps.Clone(items)
	for id, g := range content.Gear {
		if _, ok := items[id]; ok {
			itemCollision = id
			continue
		}
		d := definition{Name: g.Name, Level: g.Level, Part: g.Part, Quality: g.Quality, Set: g.Set,
			Appearance: g.Appearance, Limit: 1, Sell: g.Sell, Rare: g.Quality >= 3,
			Description: fmt.Sprintf("%s · 力 +%d 敏 +%d 准 +%d 幸 +%d",
				[...]string{"", "普通", "优秀", "稀有", "史诗", "传说"}[g.Quality], g.Stats[0], g.Stats[1], g.Stats[2], g.Stats[3]),
			bonus: store.Stats{Str: g.Stats[0], Dex: g.Stats[1], Aim: g.Stats[2], Luck: g.Stats[3]}}
		if g.Part == "weapon" {
			d.Template = strconv.Itoa(g.Template)
		}
		stats := [6]int(g.Stats)
		d.Stats = &stats
		names[id], items[id] = g.Name, d
	}
}

func grade(level int) int {
	switch {
	case level <= 20:
		return 1
	case level <= 50:
		return 2
	case level <= 100:
		return 3
	case level <= 150:
		return 4
	default:
		return 5
	}
}

// ValidateWorkshopSources checks the repeatable supply of unbound inputs.
// Quest assistance is bound and cannot be consumed by the workshop.
func ValidateWorkshopSources(ordinary map[int]bool) error {
	for _, g := range content.Gear {
		for _, m := range g.Needs {
			if !ordinary[m[0]] {
				return fmt.Errorf("no ordinary drop for crafting material %d", m[0])
			}
		}
	}
	for _, k := range enhancementMaterial {
		if !ordinary[k] {
			return fmt.Errorf("no ordinary drop for upgrade material %d", k)
		}
	}
	return nil
}

func validateGear() error {
	if content.GearErr != nil {
		return content.GearErr
	}
	for _, g := range content.Gear {
		for _, m := range g.Needs {
			d := items[m[0]]
			if !store.SharedMaterial(m[0]) || d.Part != "" || d.Limit < m[1] {
				return fmt.Errorf("invalid gear material %d/%d", g.ID, m[0])
			}
		}
	}
	for _, k := range enhancementMaterial {
		if !store.SharedMaterial(k) || items[k].Limit < 1 {
			return fmt.Errorf("invalid upgrade material %d", k)
		}
	}
	return nil
}

// Include old catalog entries, non-gear items, owned and currently offered gear.
// Ground drop labels resolve through Name, independent of this projection.
func visibleItems(b store.Assets, rows ...offer) map[int]definition {
	result := standardItems
	copied := false
	add := func(kind int) {
		if _, ok := content.Gear[kind]; !ok {
			return
		}
		if !copied {
			result = maps.Clone(standardItems)
			copied = true
		}
		result[kind] = items[kind]
	}
	for _, x := range b.Bag {
		add(x.Kind)
	}
	for _, x := range b.Vault {
		add(x.Kind)
	}
	for _, x := range b.Gear {
		add(x.Kind)
	}
	for _, row := range rows {
		add(row.Kind)
	}
	return result
}

func boosted(d definition, upgrade int) [6]int {
	s := *d.Stats
	// Strengthen the highest base attribute. Fixed field order resolves ties.
	best := 0
	for i := 1; i < 4; i++ {
		if s[i] > s[best] {
			best = i
		}
	}
	s[best] += upgrade
	return s
}

func outfit(c store.Character, b store.Assets) (store.Character, []content.SetSpec) {
	sets := map[string]int{}
	add := func(s [6]int) {
		c.Stats.Str += s[0]
		c.Stats.Dex += s[1]
		c.Stats.Aim += s[2]
		c.Stats.Luck += s[3]
	}
	for part, x := range b.Gear {
		d := items[x.Kind]
		if d.Part != part || !canWear(c, x.Kind) || !store.ValidEnhancement(x) {
			continue
		}
		add(boosted(d, x.Upgrade))
		if d.Set != "" {
			sets[d.Set]++
		}
	}
	active := []content.SetSpec{}
	if len(sets) == 0 {
		return c, active
	}
	for _, key := range slices.Sorted(maps.Keys(sets)) {
		set := content.Sets[key]
		if sets[key] >= set.Pieces {
			add(set.Stats)
			active = append(active, set)
		}
	}
	return c, active
}

func TradeDescription(kind int) any { return items[kind] }

// replacement shows only attributes affected by gear. HP and MP are live values.
type replacement struct {
	Str  int `json:"str"`
	Dex  int `json:"dex"`
	Aim  int `json:"aim"`
	Luck int `json:"luck"`
}

func replacements(c store.Character, b store.Assets) map[string]replacement {
	if len(b.Gear) == 0 {
		return nil
	}
	var result map[string]replacement
	for _, x := range b.Bag {
		part := items[x.Kind].Part
		old, worn := b.Gear[part]
		if !worn || x.Qty != 1 || !canWear(c, x.Kind) || !store.ValidEnhancement(x) {
			continue
		}
		if result == nil {
			result = make(map[string]replacement)
			b.Gear = maps.Clone(b.Gear)
		}
		x.Slot = -1
		b.Gear[part] = x
		next, _ := outfit(c, b)
		b.Gear[part] = old
		s := next.Stats
		result[x.ID] = replacement{s.Str, s.Dex, s.Aim, s.Luck}
	}
	return result
}
