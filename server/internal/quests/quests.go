// Package quests implements a closed, versioned set of NPC interactions.
// Both the private journal and the command handler read the same stages.
package quests

import (
	"fmt"
	stdmaps "maps"
	"slices"
	"strconv"
	"strings"

	"lrmm/internal/combat"
	"lrmm/internal/economy"
	"lrmm/internal/maps"
	"lrmm/internal/pets"
	"lrmm/internal/store"
	"lrmm/internal/tuning"
)

const RulesVersion = "quests-v2"

type material struct{ kind, count int }
type stage struct {
	needs   []material
	consume bool
	flags   []int
}
type quest struct {
	category, titleReward string
	repeat                bool
	kill, kills           int
	id                    int
	title, npc, zone      string
	cell                  maps.Cell
	dialog, route         string
	level, previous       int
	requires              []int
	start, finish         stage
	item, core, xp, boss  int
	person                int // Nonzero only for story-only issuers.
	handoff               int // Required on delivery, not on enrollment.
	parcel                int // Issued exactly once at the start.
	offer                 int // Species of the explicitly surrendered core.
}

var pearls = []material{{354, 1}, {355, 1}, {356, 1}}
var catalog = append([]quest{
	{id: 1, title: "传说的序章", npc: "德比", zone: "057", cell: maps.Cell{163, 89},
		dialog: "先领新手补给，穿好武器和铠甲。带回三颗声音宝珠，让我看看它们是否完好。",
		route:  "在 003 找天使蜜蜂 (158,28)、刺球 (189,26) 和尖甲虫 (145,156)，各取一珠。",
		start:  stage{flags: []int{1000}}, finish: stage{needs: pearls, flags: []int{7, 8}}},
	{id: 2, title: "繁殖之树", npc: "神树", zone: "017", cell: maps.Cell{33, 134},
		dialog:   "三颗宝珠可以唤醒我。再带来一片恢复之叶，我就能重新生长。",
		route:    "003 收集三珠。恢复之叶来自 023 大头鹰 (178,134) 附近，从 006 前往。",
		previous: 1, requires: []int{8}, start: stage{needs: pearls, consume: true, flags: []int{1001}}, finish: stage{needs: []material{{357, 1}}, consume: true, flags: []int{9}}},
	{id: 138, title: "勇士工会任务第1阶段", npc: "贝乐", zone: "057", cell: maps.Cell{70, 151},
		dialog: "想加入勇士工会？让我看看你的历练。", route: "可到 017 奶嘴鹰 (183,23) 附近练级。",
		level: 10, start: stage{flags: []int{291}}, finish: stage{flags: []int{292}}, item: 4417, xp: 600},
	{id: 139, title: "勇士工会任务第2阶段", npc: "贝乐", zone: "057", cell: maps.Cell{70, 151},
		dialog: "工会需要一批皮革。记得给新伙伴留一个口袋空位。", route: "从 014 前往 025，拳击兔 (134,166) 掉落莱皮恩的皮。",
		level: 15, previous: 138, requires: []int{292}, start: stage{flags: []int{293}}, finish: stage{needs: []material{{4418, 10}}, consume: true, flags: []int{294}}, core: 101, xp: 8000},
	{id: 104, title: "女神的祝福第1阶段", npc: "埃克特", zone: "017", cell: maps.Cell{33, 138},
		dialog: "请出示第一件信物。下一站去湿地寻找凌柏林。", route: "017 奶嘴鹰 (183,23) 掉落。",
		level: 6, start: stage{flags: []int{1015}}, finish: stage{needs: []material{{178, 1}}, flags: []int{3, 1016}}},
	{id: 105, title: "女神的祝福第2阶段", npc: "凌柏林", zone: "014", cell: maps.Cell{149, 220},
		dialog: "请出示第二件信物。最后去黑尔斯波入口寻找洛维德。", route: "014 绿蔬 (154,219) 掉落。",
		level: 6, previous: 104, requires: []int{3}, start: stage{flags: []int{1017}}, finish: stage{needs: []material{{179, 1}}, flags: []int{4, 1018}}},
	{id: 106, title: "女神的祝福第3阶段", npc: "洛维德", zone: "002", cell: maps.Cell{128, 227},
		dialog: "让我看看最后一件信物，见证你的旅途。", route: "002 红眼蓝鲸 (95,99) 掉落。",
		level: 6, previous: 105, requires: []int{3, 4}, start: stage{flags: []int{1019}}, finish: stage{needs: []material{{180, 1}}, flags: []int{5, 1020}}},
}, expedition()...)

// Contact binds the canonical quest identifier to its local issuer.
func Contact(zone, id string) (maps.Cell, bool) {
	for _, q := range catalog {
		if q.zone == zone && strconv.Itoa(q.id) == id {
			return q.cell, true
		}
	}
	return maps.Cell{}, false
}

func (q quest) group() string {
	if q.category != "" {
		return q.category
	}
	if q.boss > 0 {
		return "challenge"
	}
	if q.id <= 2 || q.id >= 201 && q.id <= 209 || q.id == 401 {
		return "main"
	}
	return "side"
}

func (q quest) progress(a store.Assets) int {
	n := a.Flags[4000+q.id]
	if q.repeat && a.Quests[q.id] == 1 {
		n -= a.Flags[3000+q.id] * q.kills
	}
	return max(0, min(n, q.kills))
}

func (q quest) reward() string {
	var parts []string
	if q.titleReward != "" {
		parts = append(parts, "称号「"+q.titleReward+"」")
	}
	binding := ""
	if q.person != 0 {
		binding = "绑定"
	}
	if q.item != 0 {
		parts = append(parts, binding+economy.Name(q.item)+" ×1")
	}
	if q.core != 0 {
		parts = append(parts, binding+pets.Name(q.core)+"核心 ×1（待复活）")
	} else if q.id == 109 {
		parts = append(parts, "随机一枚绑定石化核心（运动猫 50%、木偶人 35%、变异拳击兔 5%、变异博士鹰 5%、亘马立奥 5%）")
	}
	return strings.Join(append(parts, fmt.Sprintf("%d XP · 0 GP", tuning.Scale(q.xp, tuning.Current().QuestPercent))), " · ")
}

func count(a store.Assets, kind int) int {
	total := 0
	for _, v := range a.Bag {
		if v.Kind == kind {
			total += v.Qty
		}
	}
	return total
}

func (q quest) objective(a store.Assets) string {
	var parts []string
	if q.kill > 0 {
		parts = append(parts, fmt.Sprintf("本图击败 %s %d/%d", combat.MobName(q.zone, q.kill), q.progress(a), q.kills))
	}
	if q.repeat {
		parts = append(parts, fmt.Sprintf("已完成 %d 次，可重复接取", a.Flags[3000+q.id]))
	}
	if q.boss > 0 {
		progress := "未讨伐"
		if a.Flags[4000+q.id] == 1 {
			progress = "已讨伐"
		}
		parts = append(parts, progress)
	}
	if q.level > 0 {
		parts = append(parts, fmt.Sprintf("Lv%d", q.level))
	}
	if q.previous != 0 {
		parts = append(parts, fmt.Sprintf("完成任务 %d", q.previous))
	}
	for i, s := range []stage{q.start, q.finish} {
		if len(s.needs) == 0 {
			continue
		}
		label := []string{"接取", "交付"}[i]
		if s.consume {
			label += "扣除"
		} else {
			label += "查验并保留"
		}
		var list []string
		for _, m := range s.needs {
			n := fmt.Sprintf("%s ×%d", economy.Name(m.kind), m.count)
			if a.Quests[q.id] <= i {
				held := count(a, m.kind)
				n += fmt.Sprintf("（持有 %d）", held)
				if q.origin() != "local" {
					n += fmt.Sprintf("（仓库 %d，背包还缺 %d）", stored(a, m.kind), max(0, m.count-held))
				}
			}
			list = append(list, n)
		}
		parts = append(parts, label+strings.Join(list, "、"))
	}
	if q.offer != 0 {
		parts = append(parts, "亲自选交"+pets.Name(q.offer)+"石化核心 ×1（口袋、无装备、未保护，绑定也可交）")
		if a.Quests[q.id] != 2 {
			stock := q.coreStock(a.Pets)
			parts = append(parts, fmt.Sprintf("同种口袋 %d，仓库 %d，符合交付条件 %d", stock.pocket, stock.stored, stock.eligible))
		}
	}
	if q.parcel != 0 {
		parts = append(parts, "接取时领取"+economy.Name(q.parcel)+" ×1（绑定）")
	}
	if q.id == 140 && a.Quests[140] != 0 {
		parts = append(parts, fmt.Sprintf("可归还的错果，背包 %d，仓库 %d", count(a, 4419)+count(a, 4420), stored(a, 4419)+stored(a, 4420)))
	}
	if q.id == 141 && a.Quests[141] != 0 {
		if a.Flags[299] == 1 {
			parts = append(parts, "已读碑，回贝乐处复命")
		} else {
			parts = append(parts, "未确认石碑内容")
		}
	}
	if q.id == 2 && a.Quests[2] == 2 {
		if a.Flags[10] == 1 {
			parts = append(parts, "已听完神树的嘱托，可回 057 找德比代递三果。")
		} else {
			parts = append(parts, "已交叶。请到 017 (125,87) 再问神树，听完嘱托。")
		}
	}
	return strings.Join(append(parts, q.route), " · ")
}

func (q quest) check(c store.Character, a store.Assets, near bool) (string, string) {
	state := a.Quests[q.id]
	if q.repeat && state == 2 {
		state = 0
	}
	if !q.repeat && (state == 2 || a.Grants["quest:"+strconv.Itoa(q.id)]) {
		return "ALREADY_CLAIMED", "已完成"
	}
	if state < 0 || state > 1 {
		return "QUEST_STATE", "任务记录异常"
	}
	if c.Stats.HP <= 0 {
		return "DEAD", "请先复活"
	}
	if (q.id == 132 || q.id == 133) && c.Type != 3 {
		return "QUEST_CLASS", "仅波伊能接受狄默亚的委托"
	}
	if q.previous != 0 && a.Quests[q.previous] != 2 && !a.Grants["quest:"+strconv.Itoa(q.previous)] {
		return "QUEST_PREREQUISITE", fmt.Sprintf("请先完成任务 %d", q.previous)
	}
	for _, flag := range q.requires {
		if a.Flags[flag] != 1 {
			return "QUEST_PREREQUISITE", "前置任务凭据不足"
		}
	}
	if c.Level < q.level {
		return "LEVEL_LOW", fmt.Sprintf("需要 Lv%d", q.level)
	}
	s := q.start
	if state == 1 {
		if q.kill > 0 && q.progress(a) < q.kills {
			return "QUEST_KILL", "接取后在本图参与战斗并取得分配资格"
		}
		if q.boss > 0 && a.Flags[4000+q.id] != 1 {
			return "QUEST_BOSS", "接取后参与击败指定首领"
		}
		s = q.finish
	}
	rounds := 0
	if q.repeat {
		rounds = a.Flags[3000+q.id]
	}
	for _, flag := range q.start.flags {
		if a.Flags[flag] != rounds+state {
			return "QUEST_STATE", "接取记录不符"
		}
	}
	for _, flag := range q.finish.flags {
		if a.Flags[flag] != rounds {
			return "QUEST_STATE", "完成记录不符"
		}
	}
	if q.person != 0 {
		if code, reason := q.checkStory(a, state); code != "" {
			return code, reason
		}
	}
	for _, m := range s.needs {
		if n := count(a, m.kind); n < m.count {
			return "QUEST_MATERIAL", fmt.Sprintf("还缺%s ×%d", economy.Name(m.kind), m.count-n)
		}
	}
	if state == 1 && q.item != 0 && len(a.Bag) >= 80 && !q.freesSlot(a) {
		return "FULL", "请留出一个背包空位"
	}
	if state == 1 && q.core != 0 {
		n := 0
		for _, p := range a.Pets {
			if p.Place == "pocket" {
				n++
			}
		}
		if n >= 20 {
			return "POCKET_FULL", "请留出一个口袋空位"
		}
	}
	if !near {
		return "TOO_FAR", fmt.Sprintf("前往 %s (%d,%d) 找%s", q.zone, q.cell[0], q.cell[1], q.npc)
	}
	return "", ""
}

func View(atlas *maps.Atlas, c store.Character, a store.Assets) map[string]any {
	if a.Quests == nil {
		a.Quests = map[int]int{}
	}
	if a.Flags == nil {
		a.Flags = map[int]int{}
	}
	titles := []string{}
	rows := make([]map[string]any, 0, len(allQuests))
	for _, q := range allQuests {
		if q.titleReward != "" && a.Quests[q.id] == 2 {
			titles = append(titles, q.titleReward)
		}
		if q.parcel != 0 && a.Quests[q.id] > 0 {
			q = q.recipient()
		}
		near := economy.Near(atlas, c, q.zone, q.cell)
		code, reason := q.check(c, a, near)
		rows = append(rows, map[string]any{"origin": q.origin(), "category": q.group(), "repeat": q.repeat, "title_reward": q.titleReward, "rounds": a.Flags[3000+q.id], "id": q.id, "npc": q.npc, "map": q.zone, "cell": q.cell, "near": near, "title": q.title, "dialog": q.dialog, "objective": q.objective(a), "reward": q.reward(), "state": a.Quests[q.id], "allowed": code == "", "reason": reason})
	}
	return map[string]any{"titles": titles, "version": RulesVersion, "states": a.Quests, "flags": a.Flags, "rows": rows}
}

func Apply(atlas *maps.Atlas, ch *store.Change, action, target string) string {
	i := slices.IndexFunc(catalog, func(q quest) bool { return strconv.Itoa(q.id) == target })
	if i < 0 || (action != "quest_start" && action != "quest_finish") {
		return "INVALID_TARGET"
	}
	return apply(atlas, ch, action, target, catalog[i], nil)
}

func apply(atlas *maps.Atlas, ch *store.Change, action, target string, q quest, offer *coreOffer) string {
	next := *ch
	a := &next.Assets
	state := a.Quests[q.id]
	if q.repeat && state == 2 && action == "quest_start" {
		state = 0
	}
	if state == 2 {
		return "ALREADY_CLAIMED"
	}
	if (action == "quest_start" && state != 0) || (action == "quest_finish" && state != 1) {
		return "QUEST_STATE"
	}
	if code, _ := q.check(next.Hero, *a, economy.Near(atlas, next.Hero, q.zone, q.cell)); code != "" {
		return code
	}
	a.Bag = slices.Clone(a.Bag)
	a.Pets = slices.Clone(a.Pets)
	a.ClonePetBook()
	a.Quests = stdmaps.Clone(a.Quests)
	a.Flags = stdmaps.Clone(a.Flags)
	if a.Quests == nil {
		a.Quests = map[int]int{}
	}
	if a.Flags == nil {
		a.Flags = map[int]int{}
	}
	s := q.start
	if state == 1 {
		s = q.finish
		if q.offer != 0 {
			core, code := q.exchangeCore(a, offer)
			if code != "" {
				return code
			}
			q.core = core // Only this transaction knows a random award.
		}
	}
	if s.consume {
		for _, m := range s.needs {
			for range m.count {
				if _, ok := economy.TakeOne(a, m.kind); !ok {
					return "QUEST_MATERIAL"
				}
			}
		}
	}
	for _, flag := range s.flags {
		a.Flags[flag]++
	}
	a.Quests[q.id] = state + 1
	next.Op.Result = "已接取「" + q.title + "」"
	if state == 0 && q.parcel != 0 {
		if !economy.AddBound(a, q.parcel, 1) {
			return "FULL"
		}
		next.Op.Result += " · 已领取" + economy.Name(q.parcel) + " ×1（绑定）"
	}
	if state == 1 {
		if q.item != 0 && !economy.AddBound(a, q.item, 1) {
			return "FULL"
		}
		if q.core != 0 {
			if !pets.PickupCore(a, q.core) {
				return "POCKET_FULL"
			}
			a.Pets[len(a.Pets)-1].Bound = true
		}
		if q.xp > 0 {
			before := next.Hero.Experience
			a.Points += combat.Gain(&next.Hero, tuning.Scale(q.xp, tuning.Current().QuestPercent))
			if before == next.Hero.Experience {
				return "QUEST_STATE"
			}
		}
		a.Grants = stdmaps.Clone(a.Grants)
		if a.Grants == nil {
			a.Grants = map[string]bool{}
		}
		a.Grants["quest:"+target] = true
		pets.Discover(a)
		next.Op.Result = "已完成「" + q.title + "」 · " + q.reward()
	}
	*ch = next
	return ""
}
