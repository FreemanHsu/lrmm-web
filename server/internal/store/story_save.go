package store

// CompatibleStory checks only durable progress. Profiles that predate the
// journal may contain a grant alone for one of the original seven. Preserve
// these, never manufacture a fresh entry or pay the same reward twice.
func CompatibleStory(a Assets) bool {
	for _, key := range []int{10, 299} {
		if v, ok := a.Flags[key]; ok && v != 1 {
			return false
		}
	}
	for _, id := range storyOnly {
		r := storyRules[id]
		for _, key := range []int{r.start, r.finish} {
			if v, ok := a.Flags[key]; key != 0 && ok && v != 1 {
				return false
			}
		}
		state := a.Quests[id]
		if state < 0 || state > 2 || a.Grants[storyGrant(id)] != (state == 2) ||
			a.Flags[r.start] != boolInt(state > 0) || r.finish != 0 && a.Flags[r.finish] != boolInt(state == 2) {
			return false
		}
		if r.parcel != 0 && storyCount(a, r.parcel) != int64(boolInt(state == 1)) {
			return false
		}
		if state == 2 && r.handoff != 0 && a.Flags[r.handoff] != 1 {
			return false
		}
		if p := r.previous; state != 0 && p > 0 {
			if !a.Grants[storyGrant(p)] || a.Flags[storyRules[p].finish] != 1 {
				return false
			}
		}
	}
	if a.Flags[10] != 0 && (a.Flags[10] != 1 || a.Quests[2] != 2 || a.Flags[9] != 1) {
		return false
	}
	if a.Flags[299] != 0 && (a.Flags[299] != 1 || a.Quests[141] == 0) {
		return false
	}
	for _, id := range []int{1, 2, 104, 105, 106, 138, 139} {
		state := a.Quests[id]
		if state == 0 {
			continue
		}
		r := storyRules[id]
		if id == 1 {
			r = storyRule{start: 1000, finish: 7, extra: 8}
		}
		if state < 1 || state > 2 || a.Grants[storyGrant(id)] != (state == 2) || a.Flags[r.start] != 1 ||
			a.Flags[r.finish] != boolInt(state == 2) || r.extra > 0 && a.Flags[r.extra] != boolInt(state == 2) {
			return false
		}
	}
	// Check unique items while allowing a personal field drop to predate
	// acceptance. A locked box must still be in the bag or vault above.
	for k, q := range map[int]int{364: 6, 366: 7, 876: 140, 875: 141, 4435: 143} {
		if storyCount(a, k) != int64(boolInt(a.Quests[q] == 2)) {
			return false
		}
	}
	if storyCount(a, 361) != int64(boolInt(a.Quests[4] == 2 && a.Quests[6] != 2)) {
		return false
	}
	if storyCount(a, 4421) > 0 && a.Quests[140] != 1 {
		return false
	}
	if storyCount(a, 4419)+storyCount(a, 4420) > 0 && a.Quests[140] == 0 {
		return false
	}
	for _, k := range []int{363, 365, 367, 4410, 4411, 4436} {
		q, _ := StoryMaterial(k)
		if storyCount(a, k) > 0 && (a.Quests[q] == 2 || (q == 132 || q == 133) && a.Quests[q] != 1) {
			return false
		}
	}
	return true
}

func CompatibleStoryHero(a Assets, class, level int) bool {
	if (a.Quests[132] != 0 || a.Quests[133] != 0) && class != 3 {
		return false
	}
	for _, id := range storyOnly {
		if a.Quests[id] > 0 && level < storyRules[id].level {
			return false
		}
	}
	return true
}

// StoryGround requires the matching private settlement, even on recovery.
func StoryGround(zone string, mob, kind int) bool { return kind > 0 && storySource(zone, mob) == kind }
