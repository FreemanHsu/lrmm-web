package quests

import (
	"math/rand/v2"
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
	return q, q.person
}

func (q quest) origin() string {
	if q.person != 0 {
		return "story"
	}
	if _, person := q.meeting(); person != 0 {
		return "shared"
	}
	return "local"
}

// A parcel changes the journal destination and the permitted counter.
// Work on a copy so another player's unopened quest keeps its issuer.
func (q quest) recipient() quest {
	switch q.id {
	case 142:
		q.person, q.npc, q.zone, q.cell = 311, "媞特", "059", maps.Cell{173, 192}
		q.dialog = "啊~我一直在等你..你带来箱子了吗？"
	case 145:
		q.person, q.npc, q.zone, q.cell = 205, "水果商贩", "063", maps.Cell{189, 80}
		q.dialog = "我订购的水果送来了吗？"
	}
	return q
}

// ApplyStory resolves one confirmed story choice with a server-side roll.
func ApplyStory(atlas *maps.Atlas, ch *store.Change, action, target string, cmd StoryCommand) string {
	return ApplyStoryWithRoll(atlas, ch, action, target, cmd, rand.IntN)
}

// ApplyStoryWithRoll uses the session's roll(n), in [0,n). The caller
// authorizes the conversation page. Recheck person, physical reachability
// and the latest quest state independently of that page and the UI.
func ApplyStoryWithRoll(atlas *maps.Atlas, ch *store.Change, action, target string, cmd StoryCommand, roll func(int) int) string {
	i := slices.IndexFunc(allQuests, func(q quest) bool { return strconv.Itoa(q.id) == target })
	if i < 0 || cmd.Person <= 0 {
		return "INVALID_TARGET"
	}
	q := allQuests[i]
	if action == "quest_step" {
		return q.step(atlas, ch, cmd, roll)
	}
	if action == "quest_finish" && q.parcel != 0 {
		q = q.recipient()
	}
	q, person := q.meeting()
	if person != cmd.Person {
		return "INVALID_TARGET"
	}
	if !cmd.Confirm {
		return "CONFIRM_QUEST"
	}
	if action != "quest_start" && action != "quest_finish" {
		return "INVALID_TARGET"
	}
	var offer *coreOffer
	if action == "quest_finish" && q.offer != 0 {
		if cmd.Key == "" || cmd.Slot == nil || *cmd.Slot < 0 || *cmd.Slot >= 20 {
			return "QUEST_PET"
		}
		offer = &coreOffer{id: cmd.Key, slot: *cmd.Slot, roll: roll}
	} else if cmd.Key != "" || cmd.Slot != nil {
		return "INVALID_TARGET"
	}
	if q.id == 138 && action == "quest_start" {
		q.level = 0 // Only the original counter allows early enrollment.
	}
	return apply(atlas, ch, action, target, q, offer)
}

// A full bag can accept an award if the actual lowest-slot deductions
// release a slot. In particular a partially spent stack does not count.
func (q quest) freesSlot(a store.Assets) bool {
	if q.person == 0 || !q.finish.consume {
		return false
	}
	a.Bag = slices.Clone(a.Bag)
	for _, m := range q.finish.needs {
		for range m.count {
			if _, ok := economy.TakeOne(&a, m.kind); !ok {
				return false
			}
		}
	}
	return len(a.Bag) < 80
}

func (q quest) checkStory(a store.Assets, state int) (string, string) {
	if state == 1 && q.offer != 0 {
		stock := q.coreStock(a.Pets)
		switch {
		case q.id == 109 && stock.pocket > 1:
			return "QUEST_PET_COUNT", "口袋中有多只飞天龙，请先寄存到只剩一只"
		case stock.eligible == 0 && stock.protected:
			return "PET_PROTECTED", "宠物受保护，不能交付"
		case stock.eligible == 0:
			return "QUEST_PET", "口袋中没有符合条件的石化核心"
		}
	}
	if q.parcel != 0 {
		n := count(a, q.parcel) + stored(a, q.parcel)
		if n > state {
			return "QUEST_STATE", "已有委托箱，请核对背包和仓库"
		}
		if state == 0 && len(a.Bag) >= 80 {
			return "FULL", "请留出一个背包空位领取箱子"
		}
	}
	if q.id == 141 && state == 0 && a.Flags[299] != 0 {
		return "QUEST_STATE", "石碑记录异常"
	}
	if state == 1 && q.handoff != 0 && a.Flags[q.handoff] != 1 {
		switch q.handoff {
		case 10:
			return "QUEST_PREREQUISITE", "交叶后到 017 (125,87) 再问神树"
		case 11:
			return "QUEST_PREREQUISITE", "先回 057 找德比交三果"
		case 12:
			return "QUEST_PREREQUISITE", "先去 031 找艾娃换金梳子"
		case 299:
			return "QUEST_PREREQUISITE", "请到 084 (119,124) 读完石碑并确认"
		default:
			return "QUEST_STATE", "任务记录异常"
		}
	}
	if state == 1 && (q.id == 6 || q.id == 7) {
		for _, m := range q.finish.needs {
			if count(a, m.kind)+stored(a, m.kind) > m.count {
				return "QUEST_MATERIAL", economy.Name(m.kind) + "数量异常，未扣除"
			}
		}
	}
	return "", ""
}
