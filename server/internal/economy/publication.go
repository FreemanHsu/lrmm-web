package economy

import (
	"fmt"
	"lrmm/content"
	"lrmm/internal/maps"
	"lrmm/internal/store"
	"lrmm/internal/tuning"
	"slices"
)

var regional map[string][]offer

func shelf(zone string) []offer {
	return scaledShelf(zone, tuning.Current().MarketPercent)
}

func scaledShelf(zone string, factor int) []offer {
	lines := slices.Concat(offers, regional[zone])
	for i, o := range lines {
		lines[i].Price = tuning.Scale(o.Price, factor)
	}
	return lines
}
func SoldHere(kind int) bool {
	found := func(x offer) bool { return x.Kind == kind }
	if slices.ContainsFunc(offers, found) {
		return true
	}
	for _, rows := range regional {
		if slices.ContainsFunc(rows, found) {
			return true
		}
	}
	for _, n := range maps.Towns() {
		for _, line := range n.Lines {
			if line.Kind == kind && line.Price > 0 && n.Allows("buy") {
				return true
			}
		}
	}
	return false
}

func validatePrices(lines []offer, first int) error {
	for i, x := range lines {
		d := items[x.Kind]
		if x.Slot != first+i || d.Limit < 1 || d.Name == "" || d.Sell < 0 || d.Sell >= tuning.Scale(x.Price, 80) {
			return fmt.Errorf("invalid shelf %d", first+i)
		}
	}
	return nil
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
	if err := validatePrices(offers, 0); err != nil {
		return nil, err
	}
	for _, n := range maps.Towns() {
		for _, row := range townShelf(n, 100) {
			if !n.Allows("buy") || validatePrices([]offer{row}, row.Slot) != nil {
				return nil, fmt.Errorf("invalid town price %s/%d", n.Target, row.Slot)
			}
		}
	}
	for zone, lines := range regional {
		if !HasShop(zone) || counters[shopAt(zone).id] == nil {
			return nil, fmt.Errorf("no regional shop in %s", zone)
		}
		if err := validatePrices(lines, len(offers)); err != nil {
			return nil, fmt.Errorf("shop %s: %w", zone, err)
		}
	}
	grant := map[int]int{}
	for _, item := range expedition {
		grant[item[0]] = item[1]
	}
	bonuses := map[int]any{}
	for id, d := range items {
		if d.Part != store.EquipmentSlot(id) || (d.Part == "weapon" && d.Template == "") {
			return nil, fmt.Errorf("invalid equipment slot %d", id)
		}
		bonuses[id] = []any{d.bonus, d.restore}
	}
	return map[string]any{"items": items, "effects": bonuses, "shelves": offers, "npcs": counters,
		"regional": regional, "expedition": grant, "absolute_lifetime_ms": map[int]int{store.PassKind: store.PassLifetimeMS},
		"gear": content.Gear, "sets": content.Sets, "enhancement": enhancementRules()}, nil
}
