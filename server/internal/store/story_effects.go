package store

import (
	"slices"

	"lrmm/internal/story"
)

// Compute the expected post-transaction inventory on a private copy of
// the locked prior row. Nothing is inferred from a claimed total or reward.
func storyEffects(w *Assets, m story.Meeting, r storyRule, x *StoryExchange, proposed Assets, level int) bool {
	id := m.ID
	state := w.Quests[id]
	petChoice := m.Mode == "finish" && (id == 143 || id == 109)
	if !petChoice && (x.Slot != nil || m.Mode != "step" && x.Choice != "") {
		return false
	}
	if x.Range != 0 || x.Draw != 0 {
		if !((id == 109 && m.Mode == "finish") || (m.Step == "pick" && x.Choice == "pick")) {
			return false
		}
	}
	if state < 0 || state > 2 || w.Grants[storyGrant(id)] != (state == 2) || w.Flags[r.start] != boolInt(state > 0) ||
		r.finish != 0 && w.Flags[r.finish] != boolInt(state == 2) || r.extra != 0 && w.Flags[r.extra] != boolInt(state == 2) {
		return false
	}
	if m.Mode == "step" {
		return storyStep(w, m, x, proposed.Bag)
	}
	if p := r.previous; p > 0 {
		mark := storyRules[p].finish
		if p == 1 {
			mark = 8
		}
		if w.Quests[p] != 2 && !w.Grants[storyGrant(p)] || w.Flags[mark] != 1 {
			return false
		}
	}
	if id == 106 && w.Flags[3] != 1 {
		return false
	}
	if r.parcel != 0 && storyCount(*w, r.parcel) != int64(state) {
		return false
	}
	switch m.Mode {
	case "start":
		if state != 0 || id == 141 && w.Flags[299] != 0 {
			return false
		}
		if id == 2 && !takeStory(w, []int{354, 355, 356}) {
			return false
		}
		w.Quests[id], w.Flags[r.start] = 1, 1
		return r.parcel == 0 || giveStory(w, r.parcel, proposed.Bag)
	case "finish":
		if state != 1 || id == 138 && level < 10 || r.handoff != 0 && w.Flags[r.handoff] != 1 {
			return false
		}
		for _, kind := range r.show {
			if quantity(w.Bag, kind) < 1 {
				return false
			}
		}
		if !takeStory(w, r.take) {
			return false
		}
		if r.reward != 0 && !giveStory(w, r.reward, proposed.Bag) {
			return false
		}
		if !exchangeStoryCore(w, id, x, proposed.Pets) {
			return false
		}
		w.Quests[id], w.Grants[storyGrant(id)] = 2, true
		if r.finish != 0 {
			w.Flags[r.finish] = 1
		}
		if r.extra != 0 {
			w.Flags[r.extra] = 1
		}
		return true
	}
	return false
}

func storyStep(w *Assets, m story.Meeting, x *StoryExchange, bag []Item) bool {
	if m.Step != x.Choice && !(m.Step == "pick" && x.Choice == "return") {
		return false
	}
	switch x.Choice {
	case "ask":
		if m.ID != 2 || w.Quests[2] != 2 || w.Flags[10] != 0 || w.Flags[61] != 0 {
			return false
		}
		w.Flags[10] = 1
	case "read":
		if m.ID != 141 || w.Quests[141] != 1 || w.Flags[299] != 0 {
			return false
		}
		w.Flags[299] = 1
	case "return":
		if m.ID != 140 || w.Quests[140] < 1 {
			return false
		}
		b := len(w.Bag)
		w.Bag = slices.DeleteFunc(w.Bag, func(i Item) bool { return i.Kind == 4419 || i.Kind == 4420 })
		return b > len(w.Bag)
	case "pick":
		if m.ID != 140 || w.Quests[140] != 1 || x.Range != 1000 || x.Draw < 0 || x.Draw >= 1000 {
			return false
		}
		for k := 4419; k <= 4421; k++ {
			if storyCount(*w, k) >= int64(storyLimit(k)) || len(w.Bag) >= 80 && quantity(w.Bag, k) == 0 {
				return false
			}
		}
		k := 4419
		if x.Draw >= 900 {
			k = 4421
		} else if x.Draw >= 500 {
			k = 4420
		}
		return giveStory(w, k, bag)
	default:
		return false
	}
	return true
}

func storyCount(a Assets, kind int) int64 { return quantity(a.Bag, kind) + quantity(a.Vault, kind) }

// Take from the lowest slot. Do not substitute goods in the vault.
func takeStory(w *Assets, take []int) bool {
	for _, k := range take {
		at := -1
		for i, item := range w.Bag {
			if item.Kind == k && (at < 0 || item.Slot < w.Bag[at].Slot) {
				at = i
			}
		}
		if at < 0 {
			return false
		}
		w.Bag[at].Qty--
		if w.Bag[at].Qty == 0 {
			w.Bag = slices.Delete(w.Bag, at, at+1)
		}
	}
	return true
}

func giveStory(w *Assets, kind int, proposed []Item) bool {
	limit := storyLimit(kind)
	if limit == 0 || storyCount(*w, kind) >= int64(limit) {
		return false
	}
	var used [80]bool
	for i, item := range w.Bag {
		if item.Kind == kind && item.Bound && item.Qty < limit {
			w.Bag[i].Qty++
			return true
		}
		if uint(item.Slot) >= uint(len(used)) {
			return false
		}
		used[item.Slot] = true
	}
	if len(proposed) != len(w.Bag)+1 {
		return false
	}
	id := proposed[len(w.Bag)].ID
	if id == "" || slices.ContainsFunc(w.Bag, func(item Item) bool { return item.ID == id }) {
		return false
	}
	for slot, taken := range used {
		if !taken {
			w.Bag = append(w.Bag, Item{ID: id, Kind: kind, Bound: true, Qty: 1, Slot: slot})
			return true
		}
	}
	return false
}
