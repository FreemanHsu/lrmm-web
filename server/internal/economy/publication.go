package economy

import (
	"fmt"
	"lrmm/content"
	"lrmm/internal/maps"
	"lrmm/internal/store"
	"lrmm/internal/tuning"
	"slices"
)

func shelf() []offer {
	lines := slices.Clone(offers)
	factor := tuning.Current().MarketPercent
	for i, o := range lines {
		lines[i].Price = tuning.Scale(o.Price, factor)
	}
	return lines
}
func SoldHere(kind int) bool {
	return slices.ContainsFunc(offers, func(x offer) bool { return x.Kind == kind })
}
func Publication(a *maps.Atlas) (map[string]any, error) {
	if err := validateGear(); err != nil {
		return nil, err
	}
	if itemCollision != 0 {
		return nil, fmt.Errorf("duplicate item %d", itemCollision)
	}
	counters := map[string]any{}
	for _, z := range a.Zones() {
		c := shopAt(z["map"])
		for _, n := range []counter{c, storage} {
			if !a.Walkable(n.zone, n.cell) {
				return nil, fmt.Errorf("unreachable counter %s", n.id)
			}
			counters[n.id] = []any{n.name, n.zone, n.cell}
		}
	}
	for i, x := range offers {
		d := items[x.Kind]
		if x.Slot != i || d.Limit < 1 || d.Name == "" || d.Sell >= tuning.Scale(x.Price, 80) {
			return nil, fmt.Errorf("invalid shelf %d", i)
		}
	}
	bonuses := map[int]any{}
	for id, d := range items {
		if d.Part != store.EquipmentSlot(id) || (d.Part == "weapon" && d.Template == "") {
			return nil, fmt.Errorf("invalid equipment slot %d", id)
		}
		bonuses[id] = []any{d.bonus, d.restore}
	}
	return map[string]any{"items": items, "effects": bonuses, "shelves": offers, "npcs": counters,
		"gear": content.Gear, "sets": content.Sets, "enhancement": enhancementRules()}, nil
}
