package pets

import (
	"fmt"
	"lrmm/internal/economy"
	"lrmm/internal/maps"
	"lrmm/internal/store"
)

// A bound reference book, not a stackable currency. Each quest unlocks one
// annotated page. Reading the page reveals the direction, never the pets.
type chapter struct {
	Title string `json:"title"`
	Quest int    `json:"quest"`
	Main  int    `json:"main"`
	Sub   int    `json:"sub"`
}

var volumes = []chapter{
	{"初学者的笔记", 0, 2, 85},
	{"修灯人的手稿", 401, 177, 125},
	{"林地调查录", 501, 238, 101},
	{"雪原采集册", 601, 260, 45},
	{"守灯人的拓本", 701, 293, 279},
	{"天空手记", 801, 363, 418},
	// Negative shelf IDs are free field notes, never quest grants.
	{"沙滩寻龙记 · 飞天龙", -1, 194, 213},
	{"沙滩寻龙记 · 年兽", -2, 29, 208},
	{"森林手记 · 博士鹰", -3, 197, 193},
	{"森林手记 · 小魔女", -4, 208, 213},
	{"森林手记 · 恶灵", -5, 69, 137},
	{"森林手记 · 甜心队长", -6, 219, 113},
	{"森林手记 · 大象露比", -7, 222, 137},
	{"年兽后篇 · 拳击兔作主", -8, 101, 33},
	{"年兽后篇 · 年兽作主", -9, 33, 259},
	{"林海拾遗 · 马尔伊诺", -10, 208, 21},
	{"林海拾遗 · 牛牛龟", -11, 257, 216},
}

func learn(a *store.Assets, main, sub int) bool {
	k := direction(main, sub)
	if a.RecipeDex[k] || costs[[2]int{main, sub}] == 0 {
		return false
	}
	if a.RecipeDex == nil {
		a.RecipeDex = map[string]bool{}
	}
	a.RecipeDex[k] = true
	return true
}

func pages(a store.Assets) []map[string]any {
	out := []map[string]any{}
	for _, v := range volumes {
		out = append(out, map[string]any{"title": v.Title, "quest": v.Quest, "ready": v.Quest <= 0 || a.Grants[fmt.Sprintf("quest:%d", v.Quest)], "read": a.RecipeDex[direction(v.Main, v.Sub)]})
	}
	return out
}

func readPage(atlas *maps.Atlas, ch *store.Change, cmd Command) string {
	if !economy.NearPetService(atlas, ch.Hero) {
		return "TOO_FAR"
	}
	for _, v := range volumes {
		if fmt.Sprint(v.Quest) != cmd.Target {
			continue
		}
		if v.Quest > 0 && !ch.Assets.Grants["quest:"+cmd.Target] {
			return "QUEST_STATE"
		}
		if !learn(&ch.Assets, v.Main, v.Sub) {
			return "ALREADY_CLAIMED"
		}
		ch.Op.Result = "读完《" + v.Title + "》，合成图鉴已更新"
		return ""
	}
	return "INVALID_TARGET"
}
