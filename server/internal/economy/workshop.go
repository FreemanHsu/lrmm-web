package economy

import (
	"fmt"
	"slices"
	"strconv"
	"strings"

	"lrmm/content"
	"lrmm/internal/maps"
	"lrmm/internal/store"
	"lrmm/internal/tuning"
)

// The published rule table is also the source for preview and execution.
var enhancementChance = [store.UpgradeCap]int{100, 100, 100, 85, 75, 65, 55, 40, 30, 20}
var enhancementMaterial = [5]int{5407, 5401, 5403, 5400, 5414}

const pityStep = 10

func enhancementRules() map[string]any {
	table := map[int][]Preview{}
	for kind, d := range items {
		if d.Part == "" {
			continue
		}
		for up := range store.UpgradeCap {
			table[kind] = append(table[kind], enhancement(store.Item{Kind: kind, Qty: 1, Upgrade: up}))
		}
	}
	return map[string]any{"steps": table, "pity_step": pityStep, "pity": store.EnhancementPity}
}

type Preview struct {
	Kind   int      `json:"kind"`
	Fee    int      `json:"fee"`
	Needs  [][2]int `json:"needs"`
	Chance int      `json:"chance"`
	Next   int      `json:"next"`
	Misses int      `json:"misses"`
	Pity   int      `json:"pity"`
	Bound  bool     `json:"bound"`
	Stats  [6]int   `json:"stats"`
	Code   string   `json:"code"`
}

func recipe(g content.GearSpec) Preview {
	return Preview{Kind: g.ID, Fee: g.Fee, Needs: slices.Clone(g.Needs), Chance: 100, Stats: g.Stats}
}

func enhancement(x store.Item) Preview {
	d := items[x.Kind]
	p := Preview{Kind: x.Kind, Misses: x.Misses, Bound: x.Bound || store.StarterGear(x.Kind), Needs: [][2]int{}}
	if d.Part == "" || x.Qty != 1 || !store.ValidEnhancement(x) {
		p.Code = "INVALID_TARGET"
		return p
	}
	if x.Upgrade == store.UpgradeCap {
		p.Code = "UPGRADE_MAX"
		p.Stats = boosted(d, x.Upgrade)
		return p
	}
	rank := grade(d.Level)
	p.Next = x.Upgrade + 1
	p.Fee = (8*d.Quality*rank + d.Level/3) * p.Next
	p.Needs = [][2]int{{enhancementMaterial[rank-1], d.Quality + (rank-1)/2 + x.Upgrade/3}}
	p.Chance = enhancementChance[x.Upgrade]
	if p.Next >= 8 {
		p.Pity = store.EnhancementPity
		p.Chance += x.Misses * pityStep
		if x.Misses+1 >= p.Pity {
			p.Chance = 100
		}
	}
	p.Stats = boosted(d, p.Next)
	return p
}

// Only free stacks in the bag can fund the workshop. Always take smaller
// stacks first, so space released by the order counts for its output.
type supply struct {
	wallet   int
	bound    int
	free     int
	stock    map[int]int
	smallest map[int]int
}

func inventoryForWork(c store.Character, b store.Assets) supply {
	total, err := strconv.ParseUint(c.Gold, 10, 32)
	if err != nil {
		total = 0
	}
	s := supply{int(total), b.BoundGold, capacity - len(b.Bag), map[int]int{}, map[int]int{}}
	for _, x := range b.Bag {
		if !x.Bound && store.SharedMaterial(x.Kind) {
			s.stock[x.Kind] += x.Qty
			if s.smallest[x.Kind] == 0 || x.Qty < s.smallest[x.Kind] {
				s.smallest[x.Kind] = x.Qty
			}
		}
	}
	return s
}
func (s supply) check(p Preview) Preview {
	if p.Code != "" {
		return p
	}
	space := p.Next > 0 || s.free > 0
	p.Bound = p.Bound || s.wallet-s.bound < p.Fee
	for _, m := range p.Needs {
		if s.stock[m[0]] < m[1] {
			p.Code = "MATERIAL_REQUIRED"
			return p
		}
		space = space || s.smallest[m[0]] <= m[1]
	}
	if !space {
		p.Code = "FULL"
	} else if s.wallet < p.Fee {
		p.Code = "INSUFFICIENT_GOLD"
	}
	return p
}

// Workshop is fetched only when opening / refreshing the authenticated
// player's workshop panel. Never include the full list in every world step.
func Workshop(a *maps.Atlas, c store.Character, b store.Assets, now int64) map[string]any {
	return WorkshopAt(a, c, b, now, "shop", 0)
}

func WorkshopAt(a *maps.Atlas, c store.Character, b store.Assets, now int64, target string, revision int64) map[string]any {
	var out map[string]any
	if target == "shop" {
		out = shopAt(c.Map).view(a, c, b.Version, now)
		if revision > 0 {
			out["revision"] = revision
		}
	} else {
		out, _ = townView(a, c, b.Version, now, target, "workshop", revision)
		if out == nil {
			return nil
		}
	}
	out["version"] = b.Version
	if out["near"] != true {
		return out
	}
	supply := inventoryForWork(c, b)
	craft, enhance := map[int]Preview{}, map[string]Preview{}
	for k, g := range content.Gear {
		craft[k] = supply.check(recipe(g))
	}
	if !strings.HasPrefix(target, "maker:") {
		for _, x := range b.Bag {
			if items[x.Kind].Part != "" {
				enhance[x.ID] = supply.check(enhancement(x))
			}
		}
	}
	out["craft"], out["enhance"], out["available"] = craft, enhance, supply.stock
	out["items"], out["sets"] = items, content.Sets
	return out
}

func consume(b *store.Assets, needs [][2]int) bool {
	for _, m := range needs {
		if !store.SharedMaterial(m[0]) {
			return false
		}
		for left := m[1]; left > 0; {
			index := -1
			for i, v := range b.Bag {
				if v.Kind != m[0] || v.Bound {
					continue
				}
				if index < 0 || v.Qty < b.Bag[index].Qty || v.Qty == b.Bag[index].Qty && v.Slot < b.Bag[index].Slot {
					index = i
				}
			}
			if index < 0 {
				return false
			}
			n := min(left, b.Bag[index].Qty)
			take(&b.Bag, index, n)
			left -= n
		}
	}
	return true
}

// Called on a private candidate after session receipt lookup. Admission
// failures never consume a roll. A failed enhancement is a committed result.
func work(a *maps.Atlas, ch *store.Change, cmd Command, roll func(int) int) string {
	if code := checkQuote(a, ch, cmd, tuning.Current().MarketPercent); code != "" {
		return code
	}
	if !cmd.Confirm {
		return "CONFIRM_WORKSHOP"
	}
	if len(cmd.Lines) > 0 {
		return "INVALID_AMOUNT"
	}
	b := &ch.Assets
	var p Preview
	if cmd.Action == "craft" {
		id, err := strconv.Atoi(cmd.Target)
		g, ok := content.Gear[id]
		if err != nil || !ok || strconv.Itoa(id) != cmd.Target {
			return "INVALID_TARGET"
		}
		p = recipe(g)
	} else {
		i := byID(b.Bag, cmd.Target)
		if i < 0 {
			return "INVALID_TARGET"
		}
		p = enhancement(b.Bag[i])
	}
	p = inventoryForWork(ch.Hero, *b).check(p)
	if p.Code != "" {
		return p.Code
	}
	if cmd.Amount != p.Next {
		return "INVALID_AMOUNT"
	}
	if cmd.Price != strconv.Itoa(p.Fee) {
		return "PRICE_CHANGED"
	}
	if p.Chance < 100 && roll == nil {
		return "INVALID_ACTION"
	}
	if _, code := Spend(ch, p.Fee); code != "" {
		return code
	}
	if !consume(b, p.Needs) {
		return "MATERIAL_REQUIRED"
	}
	label := Name(p.Kind)
	result := "制作成功"
	if cmd.Action == "craft" {
		if !insert(&b.Bag, p.Kind, 1, "", p.Bound) {
			return "FULL"
		}
	} else {
		i := byID(b.Bag, cmd.Target)
		if i < 0 {
			return "INVALID_TARGET"
		}
		item := &b.Bag[i]
		item.Bound = p.Bound
		label += fmt.Sprintf(" → +%d", p.Next)
		if p.Chance == 100 || roll(100) < p.Chance {
			item.Upgrade = p.Next
			item.Misses = 0
			result = "强化成功"
		} else {
			result = fmt.Sprintf("强化失败，维持 +%d", item.Upgrade)
			if p.Pity > 0 {
				item.Misses++
				result += fmt.Sprintf("，已失败 %d 次，第 %d 次必成", item.Misses, p.Pity)
			}
		}
	}
	materials := make([]string, 0, len(p.Needs))
	for _, m := range p.Needs {
		materials = append(materials, fmt.Sprintf("%s ×%d", Name(m[0]), m[1]))
	}
	status := "可交易"
	if p.Bound {
		status = "绑定"
	}
	ch.Op.Result = fmt.Sprintf("%s · %s · %d%% · -%d GP · %s · %s", label, result, p.Chance, p.Fee, strings.Join(materials, "、"), status)
	return ""
}
