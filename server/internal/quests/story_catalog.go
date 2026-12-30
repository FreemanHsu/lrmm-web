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
	{id: 140, title: "勇士工会任务第3阶段", person: 250, npc: "贝乐", zone: "057", cell: maps.Cell{70, 151},
		dialog: "马吉利塔杂货商人需要一种材料制作药水。水果名称叫香柚。只能从欧文草原的香柚树上得到。",
		route:  "到 015 (86,79) 找香气之树，每次亲手摘一颗。带十颗「熟的香柚」回 057 交给贝乐，未熟和熟透的都不收。错果可在树前归还。",
		level:  20, previous: 139, requires: []int{294}, start: stage{flags: []int{295}},
		finish: stage{needs: []material{{4421, 10}}, consume: true, flags: []int{296}}, item: 876, xp: 23000},
	{id: 141, title: "勇士工会任务第4阶段", person: 250, npc: "贝乐", zone: "057", cell: maps.Cell{70, 151},
		dialog: "黑尔斯波警卫队委托我们到劳吉塔地下4层去确认一下古老石碑上面的内容。",
		route:  "接取后到 084 (119,124) 找久远的石碑，读完亲自确认，再回 057 找贝乐。",
		level:  25, previous: 140, requires: []int{296}, start: stage{flags: []int{297}}, handoff: 299,
		finish: stage{flags: []int{298}}, item: 875, xp: 23000},
	{id: 142, title: "勇士工会任务第5阶段", person: 250, npc: "贝乐", zone: "057", cell: maps.Cell{70, 151},
		dialog: "嗯..这个箱子散发着恶臭...虽然如此，但是你还是要帮我把它转交给米格瑞塔的媞特吧",
		route:  "在 057 领箱后送给 059 (173,192) 的媞特。若存入仓库，请先取回原箱。",
		level:  25, previous: 141, requires: []int{298}, start: stage{flags: []int{300}}, parcel: 4422,
		finish: stage{needs: []material{{4422, 1}}, consume: true}, xp: 23000},
	{id: 145, title: "水果外卖", person: 206, npc: "农场主", zone: "059", cell: maps.Cell{91, 112},
		dialog: "这是一箱水果，你帮我送到黑尔斯波的水果商贩那里吧。要注意安全哦，这天真够热的",
		route:  "在 059 领箱，经 023、014、025，送给 063 (189,80) 的水果商贩。若存入仓库，请先取回原箱。",
		start:  stage{flags: []int{301}}, parcel: 4423,
		finish: stage{needs: []material{{4423, 1}}, consume: true, flags: []int{332}}, xp: 8000},
}
