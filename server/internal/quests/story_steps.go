package quests

import (
	"fmt"
	stdmaps "maps"
	"slices"

	"lrmm/internal/economy"
	"lrmm/internal/maps"
	"lrmm/internal/store"
)

// Looking at a tree or stone never calls step. Only the final answer of
// the corresponding meeting may record a reply or move a single harvest.
func (q quest) step(atlas *maps.Atlas, ch *store.Change, cmd StoryCommand, roll func(int) int) string {
	q, person := q.meeting()
	switch {
	case q.id == 2 && cmd.Key == "ask":
		// The follow-up belongs to the original tree, not its local proxy.
	case q.id == 140 && (cmd.Key == "pick" || cmd.Key == "return"):
		person, q.zone, q.cell = 320, "015", maps.Cell{86, 79}
	case q.id == 141 && cmd.Key == "read":
		person, q.zone, q.cell = 268, "084", maps.Cell{119, 124}
	default:
		return "INVALID_TARGET"
	}
	if cmd.Person != person || cmd.Slot != nil {
		return "INVALID_TARGET"
	}
	if !cmd.Confirm {
		return "CONFIRM_QUEST"
	}
	if ch.Hero.Stats.HP <= 0 {
		return "DEAD"
	}
	if !economy.Near(atlas, ch.Hero, q.zone, q.cell) {
		return "TOO_FAR"
	}
	a := &ch.Assets
	switch cmd.Key {
	case "ask":
		if a.Quests[2] != 2 || !a.Grants["quest:2"] || a.Flags[1001] != 1 || a.Flags[9] != 1 || a.Flags[61] != 0 {
			return "QUEST_STATE"
		}
		return markReply(ch, 10, "已听完神树的嘱托。去 057 (163,89) 找德比代递三果。")
	case "return":
		if a.Flags[295] != 1 || !(a.Quests[140] == 1 && !a.Grants["quest:140"] && a.Flags[296] == 0 ||
			a.Quests[140] == 2 && a.Grants["quest:140"] && a.Flags[296] == 1) {
			return "QUEST_STATE"
		}
		green, overripe := count(*a, 4419), count(*a, 4420)
		if green+overripe == 0 {
			return "QUEST_MATERIAL"
		}
		a.Bag = slices.DeleteFunc(slices.Clone(a.Bag), func(item store.Item) bool {
			return item.Kind == 4419 || item.Kind == 4420
		})
		ch.Op.Result = fmt.Sprintf("已归还未熟的香柚 ×%d、熟透的香柚 ×%d · 无补偿", green, overripe)
		return ""
	}
	if ch.Hero.Level < q.level {
		return "LEVEL_LOW"
	}
	switch cmd.Key {
	case "pick":
		if a.Quests[140] != 1 || a.Flags[295] != 1 || a.Flags[296] != 0 || a.Grants["quest:140"] {
			return "QUEST_STATE"
		}
		return pickFruit(ch, roll)
	case "read":
		if a.Quests[141] != 1 || a.Flags[297] != 1 || a.Flags[298] != 0 || a.Grants["quest:141"] {
			return "QUEST_STATE"
		}
		return markReply(ch, 299, "已读久远的石碑。回 057 (70,151) 向贝乐复命。")
	}
	return "INVALID_TARGET"
}

func markReply(ch *store.Change, flag int, result string) string {
	if ch.Assets.Flags[flag] != 0 {
		return "ALREADY_CLAIMED"
	}
	ch.Assets.Flags = stdmaps.Clone(ch.Assets.Flags)
	ch.Assets.Flags[flag] = 1
	ch.Op.Result = result
	return ""
}

func pickFruit(ch *store.Change, roll func(int) int) string {
	a := &ch.Assets
	if count(*a, 4421)+stored(*a, 4421) >= 10 {
		return "QUEST_STATE"
	}
	// Check all outcomes before rolling. A full backpack must never
	// filter the distribution by accepting only a particular fruit.
	for _, kind := range []int{4419, 4420, 4421} {
		limit := economy.StackLimit(kind)
		if count(*a, kind)+stored(*a, kind) >= limit {
			return "FULL"
		}
		if len(a.Bag) >= 80 && !slices.ContainsFunc(a.Bag, func(item store.Item) bool {
			return item.Kind == kind && item.Bound && item.Qty < limit
		}) {
			return "FULL"
		}
	}
	if roll == nil {
		return "QUEST_STATE"
	}
	n := roll(1000)
	var kind int
	switch {
	case n < 0 || n >= 1000:
		return "QUEST_STATE"
	case n < 500:
		kind = 4419
	case n < 900:
		kind = 4420
	default:
		kind = 4421
	}
	if !economy.AddBound(a, kind, 1) {
		return "FULL"
	}
	ch.Op.Result = "摘到" + economy.Name(kind) + " ×1（绑定）"
	return ""
}
