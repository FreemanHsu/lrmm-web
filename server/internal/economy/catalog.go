// Package economy applies versioned inventory and market rules to a private
// character snapshot. Only the caller can commit a successful change.
package economy

import (
	"fmt"
	"strconv"

	"lrmm/internal/store"
)

const RulesVersion = "economy-v5"

type definition struct {
	BoundNoSale bool    `json:"bound_no_sale,omitempty"`
	Quality     int     `json:"quality,omitempty"`
	Set         string  `json:"set,omitempty"`
	Appearance  int     `json:"appearance,omitempty"`
	Stats       *[6]int `json:"stats,omitempty"`
	Name        string  `json:"name"`
	Limit       int     `json:"limit"`
	Part        string  `json:"part"`
	Level       int     `json:"level"`
	Description string  `json:"description"`
	Sell        int     `json:"sell,string"`
	Rare        bool    `json:"rare"`
	Usable      bool    `json:"usable"`
	Template    string  `json:"template,omitempty"`
	bonus       store.Stats
	restore     int

	Medicine *store.Medicine `json:"medicine,omitempty"`
	DyeColor int             `json:"dye_color,omitempty"`
	NoTrade  bool            `json:"no_trade,omitempty"`
}

func weapon(name string, template int) definition {
	return definition{Name: name, Template: strconv.Itoa(template), Limit: 1, Part: "weapon", Level: 1, Description: "专属武器 · 力量 +4", bonus: store.Stats{Str: 4}}
}

func potion(name, stat string, amount int) definition {
	return definition{Name: name, Limit: 999, Description: fmt.Sprintf("恢复 %d %s", amount, stat), Usable: true, Sell: 5, restore: amount}
}

var items = map[int]definition{
	178:  {Name: names[178], Limit: 1, Description: "女神的祝福 · 第一件信物，提交后保留"},
	179:  {Name: names[179], Limit: 1, Description: "女神的祝福 · 第二件信物，提交后保留"},
	180:  {Name: names[180], Limit: 1, Description: "女神的祝福 · 第三件信物，提交后保留"},
	4417: {Name: names[4417], Limit: 1, Description: "勇士工会认证凭据"},
	4418: {Name: names[4418], Limit: 10, Description: "勇士工会材料 · 收集十张交给贝乐"},
	354:  {Name: names[354], Limit: 999, Description: "任务材料"},
	355:  {Name: names[355], Limit: 999, Description: "任务材料"},
	356:  {Name: names[356], Limit: 999, Description: "任务材料"},
	357:  {Name: names[357], Limit: 999, Description: "任务材料"},
	431:  {Name: names[431], Limit: 999, Description: "返回马吉利塔出生点", Sell: 8, Usable: true},
	434:  {Name: names[434], Limit: 999, Description: "宠物面板使用，复活并恢复全部 HP、MP"},
	1330: {Name: names[1330], Limit: 1, Description: "宠物面板穿戴，力量 +3"},
	3306: {Name: names[3306], Limit: 1, Description: "合成宠在口袋穿戴，准确 +7。出战计时 15 小时，与腰带互斥"},
	5905: {Name: names[5905], Limit: 1, Part: "armor", Level: 1, Description: "敏捷 +5", bonus: store.Stats{Dex: 5}},
	5911: weapon(names[5911], 0), 5912: weapon(names[5912], 1), 5913: weapon(names[5913], 2), 5914: weapon(names[5914], 3),
	5917: {Name: names[5917], Limit: 1, Part: "gloves", Level: 10, Description: "准确 +3，幸运 +2", Sell: gloveSale / 25, Rare: true, bonus: store.Stats{Aim: 3, Luck: 2}},
	8344: potion(names[8344], "HP", 60),
	8345: potion(names[8345], "MP", 30),
}

func Name(kind int) string {
	if d, ok := items[kind]; ok {
		return d.Name
	}
	return "物品 " + strconv.Itoa(kind)
}

func StackLimit(kind int) int {
	if d, ok := items[kind]; ok {
		return d.Limit
	}
	return 0
}

// Effective never writes derived values into the persistent base attributes.
func Effective(c store.Character, b store.Assets) store.Character {
	result, _ := outfit(c, b)
	return result
}

func canWear(c store.Character, kind int) bool {
	d := items[kind]
	return d.Part != "" && c.Level >= d.Level && (d.Part != "weapon" || d.Template == strconv.Itoa(c.Type))
}

// DropPolicy returns whether an item is equipment and whether its award
// must use a public roll instead of the captain's distribution setting.
func DropPolicy(kind int) (bool, bool) {
	d := items[kind]
	return d.Part != "" || kind == 1330 || kind == store.Glasses, d.Rare
}
