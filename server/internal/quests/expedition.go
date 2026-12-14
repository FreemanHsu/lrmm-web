package quests

import (
	"fmt"
	"lrmm/content"
	"lrmm/internal/combat"
	"lrmm/internal/maps"
	"lrmm/internal/store"
)

// The next chapter follows the restored tree. Crystals are personal drops.
// Independent bounties can be accepted without completing earlier chapters.
func expedition() []quest {
	out := []quest{}
	for i, r := range []struct {
		zone                      string
		cell                      maps.Cell
		level, kind, qty          int
		title, npc, dialog, route string
	}{
		{"052", maps.Cell{151, 25}, 21, 8624, 3, "年兽的蹄印", "采样员阿秀", "神树刚刚复苏，年兽走过的地方又长出了红色结晶。请帮我采三块。", "052 年兽 (141,29)；下一站 033。"},
		{"033", maps.Cell{168, 225}, 40, 8624, 5, "北风中的雪橇", "驯犬人老卫", "护送队在山口失散了。用结晶点亮沿途的路标吧。", "033 雪橇狗 (166,215)；下一站 031。"},
		{"031", maps.Cell{32, 93}, 60, 8627, 3, "守护犬的灰晶", "探路者伊娜", "山路尽头有守护犬出没。带回灰晶，我来比对足迹。", "031 黑暗守护犬 (34,103)；下一站 035。"},
		{"035", maps.Cell{218, 127}, 80, 8627, 5, "龙骨的回声", "勘探员诺尔", "洞口的灰晶受到龙息侵蚀，我需要五枚样本。", "035 伊夫来克 (208,117)；回 057 乘车到 072。"},
		{"072", maps.Cell{98, 164}, 100, 8630, 3, "雪线来信", "雪原信使", "蓝晶能让信标在风雪里亮起来。沿雪线收集三枚。", "072 超级呀呀鸟 (88,154)；经 073、074 到 075。"},
		{"075", maps.Cell{27, 116}, 130, 8630, 5, "狮王的领地", "巡山人阿洛", "狮王守着北坡。带五枚蓝晶回来修好最后一座信标。", "075 超级生化赛普 (25,106)；回 057 乘车到 091。"},
		{"091", maps.Cell{135, 130}, 150, 8633, 3, "陌生的光", "观星人瑟拉", "这里的光和山脚下不同，我想看看土黄色的结晶。", "091 黄女仆 (125,120)；经 092、093 到 094。"},
		{"094", maps.Cell{59, 53}, 170, 8633, 5, "沙耶的影子", "夜巡队长", "通道里有两道相似的人影。带回结晶，帮我分辨她们的足迹。", "094 米雅莉 (52,63)；回 057 乘车到 244。"},
		{"245", maps.Cell{116, 112}, 190, 8633, 7, "归途的坐标", "守门人西恩", "把沿途的光汇到一起，就能告诉神树你平安抵达了。", "245 异次元波伊 (109,122)；经 244 返回 057。"},
	} {
		id, prior := 201+i, 200+i
		if i == 0 {
			prior = 2
		}
		out = append(out, quest{id: id, title: r.title, npc: r.npc, zone: r.zone, cell: r.cell, level: r.level, previous: prior, dialog: r.dialog, route: r.route,
			start: stage{flags: []int{2000 + id}}, finish: stage{needs: []material{{r.kind, r.qty}}, consume: true, flags: []int{3000 + id}}, xp: combat.PlannedXP(r.level) * 4})
	}
	for i, r := range []struct {
		zone        string
		cell, home  maps.Cell
		level, kind int
		name        string
	}{
		{"085", maps.Cell{147, 29}, maps.Cell{138, 39}, 40, 265, "暗恶灵"},
		{"087", maps.Cell{104, 83}, maps.Cell{94, 78}, 55, 218, "巨灵恶魔"},
		{"035", maps.Cell{218, 127}, maps.Cell{208, 123}, 80, 287, "毒骨龙"},
		{"075", maps.Cell{27, 116}, maps.Cell{31, 106}, 125, 423, "雪地狮王"},
		{"114", maps.Cell{31, 200}, maps.Cell{41, 202}, 140, 418, "死神"},
		{"094", maps.Cell{59, 53}, maps.Cell{59, 63}, 170, 1911, "沙耶少女"},
		{"245", maps.Cell{116, 112}, maps.Cell{115, 122}, 190, 2035, "异次元简"},
	} {
		id := 301 + i
		out = append(out, quest{id: id, title: "讨伐·" + r.name, npc: "悬赏官", zone: r.zone, cell: r.cell, level: r.level, boss: r.kind,
			dialog: "接取后参与本地首领战并取得分配资格。独自或组队均可，完成后回来领取一次奖励。",
			route:  fmt.Sprintf("%s %s (%d,%d)，默认击败后 30 秒重现。", r.zone, r.name, r.home[0], r.home[1]),
			start:  stage{flags: []int{2000 + id}}, finish: stage{flags: []int{3000 + id}}, xp: combat.PlannedXP(r.level) * 8})
	}
	for _, x := range content.Current.Quests {
		q := quest{category: x.Category, repeat: x.Repeat, kill: x.Kill, kills: x.Kills, titleReward: x.TitleReward, id: x.ID, title: x.Title, npc: x.NPC, zone: x.Map, cell: x.Cell, level: x.Level, previous: x.Previous, dialog: x.Dialog, route: x.Route,
			start: stage{flags: []int{2000 + x.ID}}, finish: stage{flags: []int{3000 + x.ID}, consume: true}, item: x.Item, core: x.Core, boss: x.Boss, xp: x.XP}
		for _, need := range x.Needs {
			q.finish.needs = append(q.finish.needs, material{need[0], need[1]})
		}
		out = append(out, q)
	}
	return out
}

// Credit is called in the settlement transaction for each frozen recipient.
func Credit(a *store.Assets, zone string, kind int) {
	for _, q := range catalog {
		if q.zone != zone || a.Quests[q.id] != 1 || a.Flags[2000+q.id] == 0 {
			continue
		}
		if q.boss > 0 && q.boss == kind && combat.IsBoss(zone, kind) {
			a.Flags[4000+q.id] = 1
		}
		if q.kill > 0 && q.kill == kind && a.Flags[4000+q.id] < q.kills*a.Flags[2000+q.id] {
			a.Flags[4000+q.id]++
		}
	}
}
