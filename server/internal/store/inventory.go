package store

import (
	"context"

	"lrmm/content"
	"lrmm/internal/maps"

	"github.com/jackc/pgx/v5"
)

func equipmentSlot(kind int) string {
	switch kind {
	case 5911, 5912, 5913, 5914,
		8368, 8369, 8371, 8370, 8390, 8391, 8393, 8392, 8412, 8413, 8415, 8414,
		198, 208, 228, 218, 6185, 6186, 6187, 6188, 6251, 6252, 6253, 6254,
		6273, 6274, 6275, 6276, 6284, 6285, 6286, 6287, 6306, 6307, 6308, 6309:
		return "weapon"
	case 5905, 262, 264, 266, 268, 6179, 6245, 6267, 6278, 6300:
		return "armor"
	case 5917, 242, 244, 246, 248, 6180, 6246, 6268, 6279, 6301:
		return "gloves"
	case 5910, 5921:
		return "necklace"
	}
	return content.Gear[kind].Part
}

// StarterGear identifies equipment supplied only by the new character grant.
// Historical snapshots can lack the explicit bound flag.
func StarterGear(kind int) bool {
	return kind == 5905 || kind >= 5911 && kind <= 5914
}

func validUpgradeTransition(a, b Item) bool {
	if a.Upgrade == b.Upgrade {
		return b.Misses == a.Misses || (a.Upgrade >= 7 && a.Upgrade < UpgradeCap && b.Misses == a.Misses+1 && b.Misses < EnhancementPity)
	}
	return a.Upgrade < UpgradeCap && b.Upgrade == a.Upgrade+1 && b.Misses == 0
}

const UpgradeCap = 10
const EnhancementPity = 5

func ValidEnhancement(item Item) bool {
	if item.Upgrade == 0 && item.Misses == 0 {
		return true
	}
	return equipmentSlot(item.Kind) != "" && item.Qty == 1 &&
		item.Upgrade >= 1 && item.Upgrade <= UpgradeCap &&
		(item.Misses == 0 || item.Upgrade >= 7 && item.Upgrade < UpgradeCap && item.Misses > 0 && item.Misses < EnhancementPity)
}

// EquipmentSlot lets publication verify the same slots used by durable writes.
func EquipmentSlot(kind int) string { return equipmentSlot(kind) }

// CompatibleInventory applies the same identity and slot rules before publishing
// over a save as before committing a change.
func CompatibleInventory(a Assets) bool { return validInventory(a) }

func validInventory(a Assets) bool {
	if a.Home != "" && (a.Home == "057" || maps.Home(a.Home).Map != a.Home) {
		return false
	}
	if !validMaterialMiss(a.MaterialMiss) || !validMedicineReady(a.MedicineReady) || a.Points < 0 || len(a.Bag) > 80 || len(a.Vault) > 80 || len(a.Gear) > 8 {
		return false
	}
	for key, claimed := range a.Grants {
		if key == "" || !claimed {
			return false
		}
	}
	ids := make(map[string]bool, len(a.Bag)+len(a.Vault)+len(a.Gear))
	var storyTotals map[int]int
	valid := func(item Item) bool {
		if StoryItem(item.Kind) {
			if storyTotals == nil {
				storyTotals = map[int]int{}
			}
			storyTotals[item.Kind] += item.Qty
			if !item.Bound || storyTotals[item.Kind] > storyLimit(item.Kind) {
				return false
			}
		}
		if !validItemTime(item) {
			return false
		}
		if item.Kind == Glasses {
			if item.Qty != 1 || item.WornMS < 0 || item.WornMS >= GlassesLifeMS {
				return false
			}
		} else if item.WornMS != 0 {
			return false
		}
		single := equipmentSlot(item.Kind) != "" || item.Kind == petGear || item.Kind == 170 || item.Kind == 3316 || DyeColor(item.Kind) != 0
		if !ValidEnhancement(item) || item.ID == "" || ids[item.ID] || item.Kind <= 0 || item.Kind >= coreBase || item.Qty <= 0 || item.Qty > 999 || (single && item.Qty != 1) {
			return false
		}
		ids[item.ID] = true
		return true
	}
	for _, container := range [][]Item{a.Bag, a.Vault} {
		var used [80]bool
		for _, item := range container {
			if item.Slot < 0 || item.Slot >= len(used) || used[item.Slot] || !valid(item) {
				return false
			}
			used[item.Slot] = true
		}
	}
	for place, item := range a.Gear {
		if place == "" || place != equipmentSlot(item.Kind) || item.Slot != -1 || !valid(item) {
			return false
		}
	}
	return validPets(a, valid)
}

type locatedItem struct {
	Item
	Place string `json:"place"`
}

func inventory(a Assets) map[string]locatedItem {
	items := make(map[string]locatedItem, len(a.Bag)+len(a.Vault)+len(a.Gear))
	for _, item := range a.Bag {
		items[item.ID] = locatedItem{item, "bag"}
	}
	for _, item := range a.Vault {
		items[item.ID] = locatedItem{item, "vault"}
	}
	for place, item := range a.Gear {
		items[item.ID] = locatedItem{item, place}
	}
	for _, pet := range a.Pets {
		if pet.Gear.ID != "" {
			items[pet.Gear.ID] = locatedItem{pet.Gear, "pet:" + pet.ID}
		}
	}
	return items
}

// One row per changed instance, including both sides of a container move.
// Sorting new IDs in SQL gives concurrent origin checks a stable lock order.
func recordItems(ctx context.Context, tx pgx.Tx, id, version int64, old, a Assets, incoming map[string]any) error {
	type delta struct {
		ID      string       `json:"id"`
		Prior   any          `json:"prior"`
		Current *locatedItem `json:"current_state"`
	}
	var changes []delta
	before := inventory(old)
	for key, item := range inventory(a) {
		prior, ok := before[key]
		delete(before, key)
		switch {
		case !ok:
			changes = append(changes, delta{key, incoming[key], &item})
		case prior.Kind != item.Kind || prior.ExpiresAt != item.ExpiresAt || prior.Bound && !item.Bound || !validUpgradeTransition(prior.Item, item.Item):
			return rejection("INVALID_ASSETS")
		case prior != item:
			changes = append(changes, delta{key, &prior, &item})
		}
	}
	for key, prior := range before {
		changes = append(changes, delta{key, &prior, nil})
	}
	if len(changes) == 0 {
		return nil
	}
	tag, err := tx.Exec(ctx, `INSERT INTO item_ledger(character_id,version,item_id,prior,current_state)
 SELECT $1,$2,id,prior,current_state FROM jsonb_to_recordset($3::jsonb)
 AS t(id text,prior jsonb,current_state jsonb) ORDER BY id COLLATE "C"
 ON CONFLICT DO NOTHING`, id, version, changes)
	if err != nil {
		return err
	}
	if tag.RowsAffected() != int64(len(changes)) {
		return rejection("INVALID_ASSETS")
	}
	return nil
}
