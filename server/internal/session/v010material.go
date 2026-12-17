package session

import (
	"slices"

	"lrmm/content"
	"lrmm/internal/combat"
	"lrmm/internal/store"
)

// Legacy pearls and leaves can still stack, but never accumulate a pity
// counter once their quest requirement is satisfied.
func materialOutstanding(a store.Assets, kind int) bool {
	switch kind {
	case 354, 355, 356, 357:
		if a.Quests[2] == 2 || kind != 357 && a.Quests[2] != 0 {
			return false
		}
		for _, items := range [][]store.Item{a.Bag, a.Vault} {
			for _, x := range items {
				if x.Kind == kind && x.Qty > 0 {
					return false
				}
			}
		}
		return true
	default:
		if !store.SharedMaterial(kind) {
			return combat.PersonalMaterial(kind) && needsMaterial(a, kind)
		}
		need := 0
		for _, q := range content.Current.Quests {
			if a.Quests[q.ID] != 1 {
				continue
			}
			for _, n := range q.Needs {
				if n[0] == kind {
					need += n[1]
				}
			}
		}
		for _, items := range [][]store.Item{a.Bag, a.Vault} {
			for _, x := range items {
				if x.Kind == kind {
					need -= x.Qty
				}
			}
		}
		return need > 0
	}
}

func clearMaterialMiss(a *store.Assets, kind int) {
	delete(a.MaterialMiss, kind)
	if len(a.MaterialMiss) == 0 {
		a.MaterialMiss = nil
	}
}

// Only frozen recipients enter applyShare. Count one opportunity per item
// per death, irrespective of duplicate rows. Keep all existing RNG draws.
// A hit (including the fifth attempt) clears the counter on ground creation.
// Expired or uncollected drops do not count as inventory, so an outstanding
// requirement always gets another chance even after a full bag.
func materialGuarantee(a *store.Assets, award payout, r *store.Settlement) {
	for i, kind := range award.materialRolls {
		if slices.Contains(award.materialRolls[:i], kind) {
			continue
		}
		if !materialOutstanding(*a, kind) || slices.ContainsFunc(r.Drops, func(d store.Drop) bool { return d.Kind == kind }) {
			clearMaterialMiss(a, kind)
			continue
		}
		if a.MaterialMiss[kind] >= 4 {
			r.Drops = append(r.Drops, store.Drop{Kind: kind, Cell: award.cell})
			clearMaterialMiss(a, kind)
			continue
		}
		if a.MaterialMiss == nil {
			a.MaterialMiss = map[int]int{}
		}
		a.MaterialMiss[kind]++
	}
}
