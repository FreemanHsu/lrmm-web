package quests

import (
	stdmaps "maps"
	"slices"
	"strconv"

	"lrmm/internal/economy"
	"lrmm/internal/maps"
	"lrmm/internal/store"
)

// StoryCommand contains the person authorized by the current meeting and
// the player's explicit choice. A nil slot is distinct from pocket slot 0.
type StoryCommand struct {
	Person  int
	Key     string
	Slot    *int
	Confirm bool
}

func stored(a store.Assets, kind int) int {
	n := 0
	for _, item := range a.Vault {
		if item.Kind == kind {
			n += item.Qty
		}
	}
	return n
}

// The original and local counters share a single quest and grant. Never
// replace the old journal coordinates or the public catalog in place.
func (q quest) meeting() (quest, int) {
	switch q.id {
	case 1:
		return q, 210
	case 2:
		q.cell = maps.Cell{125, 87}
		return q, 251
	case 104:
		q.cell = maps.Cell{202, 164}
		return q, 263
	case 105:
		q.cell = maps.Cell{37, 61}
		return q, 220
	case 106:
		q.cell = maps.Cell{134, 121}
		return q, 217
	case 138, 139:
		return q, 250
	}
	return q, 0
}

func (q quest) origin() string {
	if _, person := q.meeting(); person != 0 {
		return "shared"
	}
	return "local"
}

// ApplyStory is the only entry point for a confirmed story selection.
// The caller validates the conversation page. Recheck person, physical
// reachability and the latest quest state here, independently of the UI.
func ApplyStory(atlas *maps.Atlas, ch *store.Change, action, target string, cmd StoryCommand) string {
	i := slices.IndexFunc(catalog, func(q quest) bool { return strconv.Itoa(q.id) == target })
	if i < 0 || cmd.Person <= 0 {
		return "INVALID_TARGET"
	}
	q, person := catalog[i].meeting()
	if person != cmd.Person || cmd.Slot != nil {
		return "INVALID_TARGET"
	}
	if !cmd.Confirm {
		return "CONFIRM_QUEST"
	}
	if action == "quest_step" {
		if q.id != 2 || cmd.Key != "ask" {
			return "INVALID_TARGET"
		}
		if ch.Hero.Stats.HP <= 0 {
			return "DEAD"
		}
		if !economy.Near(atlas, ch.Hero, q.zone, q.cell) {
			return "TOO_FAR"
		}
		a := &ch.Assets
		if a.Quests[2] != 2 || !a.Grants["quest:2"] || a.Flags[1001] != 1 || a.Flags[9] != 1 {
			return "QUEST_STATE"
		}
		if a.Flags[10] != 0 {
			return "ALREADY_CLAIMED"
		}
		a.Flags = stdmaps.Clone(a.Flags)
		a.Flags[10] = 1
		ch.Op.Result = "已听完神树的嘱托。去 057 (163,89) 找德比代递三果。"
		return ""
	}
	if cmd.Key != "" || (action != "quest_start" && action != "quest_finish") {
		return "INVALID_TARGET"
	}
	if q.id == 138 && action == "quest_start" {
		q.level = 0 // Only the original counter allows early enrollment.
	}
	return apply(atlas, ch, action, target, q)
}
