package quests

import (
	"slices"

	"lrmm/internal/maps"
)

// Keep the original 80-row catalog closed to story-only commands. The
// publication and journal append each new quest once, in stable order.
var allQuests = slices.Concat(catalog, storyCatalog)

var storyCatalog = []quest{
	{id: 3, category: "main", title: "树之诅咒", person: 210, npc: "德比", zone: "057", cell: maps.Cell{163, 89},
		dialog: "要想知道如何拯救生命之树，必须向马吉利塔的神星“天鹅座”祈祷，而祈祷时必须使用苹果、梨、葡萄作为供品。",
		route:  "本服改编，德比替占卜师阿内斯代递。交叶后到 017 (125,87) 再问神树。在 006 找小丑怪 (188,58) 或望远镜晃晃 (109,94)，三果各交一个。",
		start:  stage{flags: []int{1002}}, handoff: 10,
		finish: stage{needs: []material{{358, 1}, {359, 1}, {360, 1}}, consume: true, flags: []int{11}}},
	{id: 4, category: "main", title: "天宫之音", person: 266, npc: "艾娃", zone: "031", cell: maps.Cell{96, 191},
		dialog: "我可以用金梳子创造优美动听的音乐，即便是情绪非常不稳定的人听到我的音乐也会安静下来的",
		route:  "交付前先完成「树之诅咒」。在 006 找憨豆龙 (151,116)，带一把口琴来换金梳子。",
		start:  stage{flags: []int{1003}}, handoff: 11,
		finish: stage{needs: []material{{362, 1}}, consume: true, flags: []int{12}}, item: 361},
	{id: 5, category: "main", title: "黄金鸟的秘密", person: 270, npc: "奥丁", zone: "002", cell: maps.Cell{153, 156},
		dialog: "你找到了艾瑞的雕像了吗？",
		route:  "交付前先完成「天宫之音」。在 002 找莫诺阿伊 (188,99)。给奥丁看过雕像后，留给 060 的隋拉。",
		start:  stage{flags: []int{1004}}, handoff: 12,
		finish: stage{needs: []material{{363, 1}}, flags: []int{13}}},
	{id: 6, category: "main", title: "修罗的眼泪", person: 259, npc: "隋拉", zone: "060", cell: maps.Cell{75, 58},
		dialog:   "因为怪物的袭击我的一个很珍贵的戒指丢了，如果你能帮我找到它，这足以让我为之感动。",
		route:    "在 052 找牛牛龟 (196,53)。带上戒指、金梳子和黄金鸟雕像去 060 找隋拉。",
		previous: 5, requires: []int{13}, start: stage{flags: []int{1005}},
		finish: stage{needs: []material{{361, 1}, {363, 1}, {365, 1}}, consume: true, flags: []int{15}}, item: 364},
	{id: 7, category: "main", title: "卡奥斯宝盒", person: 319, npc: "赫理", zone: "050", cell: maps.Cell{138, 98},
		dialog:   "卡奥斯宝盒是一个神奇的宝盒，它能帮你找到丢失的任何东西，但是如果你需要我的宝盒的话你必须用精灵的手套来跟我交换，抓住罗林克斯的恶灵就能得到精灵的手套",
		route:    "在 050 找恶灵 (104,52)，拿精灵的手套向赫理换宝盒。后续寻找高登的任务尚未开放。",
		previous: 6, requires: []int{15}, start: stage{flags: []int{1006}},
		finish: stage{needs: []material{{367, 1}}, consume: true, flags: []int{16}}, item: 366},
}
