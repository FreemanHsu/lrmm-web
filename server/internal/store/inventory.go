package store

import (
	"context"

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
	}
	return ""
}

// EquipmentSlot lets publication verify the same slots used by durable writes.
func EquipmentSlot(kind int) string { return equipmentSlot(kind) }

func validInventory(a Assets) bool {
	if !validMaterialMiss(a.MaterialMiss) || a.Points < 0 || len(a.Bag) > 80 || len(a.Vault) > 80 || len(a.Gear) > 3 {
		return false
	}
	for key, claimed := range a.Grants {
		if key == "" || !claimed {
			return false
		}
	}
	ids := make(map[string]bool, len(a.Bag)+len(a.Vault)+len(a.Gear))
	valid := func(item Item) bool {
		if item.ID == "" || ids[item.ID] || item.Kind <= 0 || item.Kind >= coreBase || item.Qty <= 0 || item.Qty > 999 || ((equipmentSlot(item.Kind) != "" || item.Kind == petGear) && item.Qty != 1) {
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
		case prior.Kind != item.Kind || prior.Bound && !item.Bound:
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
