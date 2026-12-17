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
		out = append(out, map[string]any{"title": v.Title, "quest": v.Quest, "ready": v.Quest == 0 || a.Grants[fmt.Sprintf("quest:%d", v.Quest)], "read": a.RecipeDex[direction(v.Main, v.Sub)]})
	}
	return out
}

func readPage(atlas *maps.Atlas, ch *store.Change, cmd Command) string {
	if !economy.NearHome(atlas, ch.Hero) {
		return "TOO_FAR"
	}
	for _, v := range volumes {
		if fmt.Sprint(v.Quest) != cmd.Target {
			continue
		}
		if v.Quest != 0 && !ch.Assets.Grants["quest:"+cmd.Target] {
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
