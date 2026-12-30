package store

// Story-only flags and receipts must be visible to compatibility checks
// even when a hand-in left no items and awarded no experience.
var storyOnly = [...]int{3, 4, 5, 6, 7, 109, 132, 133, 140, 141, 142, 143, 144, 145}
var storyKinds = [...]int{361, 363, 364, 365, 366, 367, 875, 876, 4410, 4411, 4419, 4420, 4421, 4422, 4423, 4435, 4436}

func storyLimit(kind int) int {
	switch kind {
	case 4419, 4420:
		return 100
	case 4421:
		return 10
	case 4410:
		return 6
	case 4411:
		return 2
	case 4417:
		return 1
	}
	if StoryItem(kind) {
		return 1
	}
	return 0
}

// StoryProgress excludes the seven shared quests but includes the later
// conversation at the tree. Check presence, not only a nonzero value.
func StoryProgress(a Assets) bool {
	for _, id := range storyOnly {
		if _, ok := a.Quests[id]; ok {
			return true
		}
		if _, ok := a.Grants[storyGrant(id)]; ok {
			return true
		}
		r := storyRules[id]
		if _, ok := a.Flags[r.start]; ok {
			return true
		}
		if _, ok := a.Flags[r.finish]; r.finish != 0 && ok {
			return true
		}
	}
	for _, key := range []int{10, 299} {
		if _, ok := a.Flags[key]; ok {
			return true
		}
	}
	for k := range a.MaterialMiss {
		if StoryItem(k) {
			return true
		}
	}
	for _, bag := range [][]Item{a.Bag, a.Vault} {
		for _, x := range bag {
			if StoryItem(x.Kind) {
				return true
			}
		}
	}
	return false
}

// A ground drop is always private for its entire lifetime. These are the
// only personal story materials; the other eleven items never drop.
func storySource(zone string, mob int) int {
	switch {
	case zone == "002" && mob == 272:
		return 363
	case zone == "052" && mob == 259:
		return 365
	case zone == "050" && mob == 77:
		return 367
	case zone == "161" && mob == 254:
		return 4410
	case zone == "050" && mob == 327:
		return 4411
	case zone == "015" && mob == 497:
		return 4436
	}
	return 0
}
func needsStoryMaterial(old Assets, kind int) bool {
	q, n := StoryMaterial(kind)
	return n > 0 && old.Quests[q] != 2 && !old.Grants[storyGrant(q)] &&
		(q != 132 && q != 133 || old.Quests[q] == 1) && storyCount(old, kind) < int64(n)
}

// Reconstruct the personal misses from the prior state and the player's
// own settlement rows. A concurrent pickup is applied after combat.
func storyField(old Assets, c Change, zone string) bool {
	miss := [6]int{}
	kinds := [...]int{363, 365, 367, 4410, 4411, 4436}
	for i, k := range kinds {
		miss[i] = old.MaterialMiss[k]
	}
	for _, r := range c.Settlements {
		kind := storySource(zone, r.Kind)
		found := false
		for _, d := range r.Drops {
			if !StoryItem(d.Kind) {
				continue
			}
			if found || d.Kind != kind || d.Map != zone || d.Protected != d.Expires || d.Qty != 1 || d.Owner != c.Hero.ID {
				return false
			}
			found = true
		}
		if kind == 0 {
			continue
		}
		if !needsStoryMaterial(old, kind) && found {
			return false
		}
		for i, k := range kinds {
			if k == kind {
				if found || !needsStoryMaterial(old, k) {
					miss[i] = 0
				} else {
					miss[i]++
					if miss[i] > 4 {
						return false
					}
				}
			}
		}
	}
	for i, k := range kinds {
		if c.Pickup != "" && storyCount(c.Assets, k) > storyCount(old, k) && !needsStoryMaterial(c.Assets, k) {
			miss[i] = 0
		}
		if c.Assets.MaterialMiss[k] != miss[i] {
			return false
		}
	}
	return true
}

func ordinaryStoryChange(old Assets, c Change) bool {
	a := c.Assets
	changed := func(k int) bool {
		previous, had := old.Flags[k]
		current, has := a.Flags[k]
		return had != has || previous != current
	}
	if c.Reason == "quest_step" || changed(10) || changed(299) || !sameStoryInstances(old, a) {
		return false
	}
	for _, id := range storyOnly {
		r := storyRules[id]
		if old.Quests[id] != a.Quests[id] || changed(r.start) ||
			r.finish != 0 && changed(r.finish) || a.Grants[storyGrant(id)] != old.Grants[storyGrant(id)] {
			return false
		}
	}
	for _, drop := range c.Spawn {
		if StoryItem(drop.Kind) {
			return false
		}
	}
	for _, k := range storyKinds {
		delta := storyCount(a, k) - storyCount(old, k)
		if delta != 0 && (c.Pickup == "" || delta != 1 || !needsStoryMaterial(old, k)) {
			return false
		}
	}
	return true
}

// A non-stackable delivery must retain its identity across a vault move,
// bag sort or unrelated pickup. Stackable fruit and parts may split or merge.
func sameStoryInstances(old, a Assets) bool {
	for _, before := range [][]Item{old.Bag, old.Vault} {
		for _, item := range before {
			if !StoryItem(item.Kind) || storyLimit(item.Kind) != 1 {
				continue
			}
			found := false
			for _, after := range [][]Item{a.Bag, a.Vault} {
				for _, v := range after {
					if v.ID != item.ID {
						continue
					}
					item.Slot = v.Slot
					if found || v != item {
						return false
					}
					found = true
				}
			}
			if !found {
				return false
			}
		}
	}
	return true
}

// A pickup references a validated, locked ground row. Check it against all
// story deltas before any early return from the generic pet or item path.
func storyPickup(old, a Assets, kind, qty int, personal bool) bool {
	if !sameStoryInstances(old, a) {
		return false
	}
	for _, k := range storyKinds {
		if k == kind {
			if !personal || qty != 1 || !needsStoryMaterial(old, k) || storyCount(a, k) != storyCount(old, k)+1 ||
				boundQuantity(a.Bag, k) != boundQuantity(old.Bag, k)+1 {
				return false
			}
		} else if storyCount(old, k) != storyCount(a, k) {
			return false
		}
	}
	return true
}
