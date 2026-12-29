package economy

import (
	"fmt"
	"strconv"

	"lrmm/content"
	"lrmm/internal/store"
)

// Indexed by hero type: Dit, Jin, Fenli, Poi. Early weapon IDs place the
// gun before the bow, so don't infer the wielder by arithmetic.
type tier struct {
	level, armor, gloves, weaponLevel int
	weapons                           [4]int
}

func init() {
	appendOffer := func(id, price int, d definition) {
		items[id] = d
		offers = append(offers, offer{len(offers), id, price})
	}
	appendOffer(4338, 45, potion(names[4338], "HP", 300))
	appendOffer(4339, 45, potion(names[4339], "MP", 150))
	for _, id := range []int{8624, 8627, 8630, 8633} {
		items[id] = definition{Name: names[id], Limit: 999, Description: "进阶任务结晶 · 个人绑定，不可出售"}
	}
	for i, t := range tiers {
		rank := i + 1
		price := 1000 + 250*rank*rank
		dex, aim, luck, power := 5+rank*3, 3+rank*2, 2+rank, 4+rank*4
		appendOffer(t.armor, price, definition{Name: names[t.armor], Level: t.level, Part: "armor", Limit: 1, Sell: price / 40,
			Description: fmt.Sprintf("全职业 · 敏捷 +%d", dex), bonus: store.Stats{Dex: dex}})
		appendOffer(t.gloves, price, definition{Name: names[t.gloves], Level: t.level, Part: "gloves", Limit: 1, Sell: price / 40, Rare: true,
			Description: fmt.Sprintf("全职业 · 准确 +%d，幸运 +%d", aim, luck), bonus: store.Stats{Aim: aim, Luck: luck}})
		for typ, id := range t.weapons {
			appendOffer(id, price, definition{Name: names[id], Level: t.weaponLevel, Part: "weapon", Limit: 1, Sell: price / 40, Rare: true,
				Template: strconv.Itoa(typ), Description: fmt.Sprintf("%s专属 · 力量 +%d", store.Templates()[typ].Name, power), bonus: store.Stats{Str: power}})
		}
	}
}

var itemCollision int

func init() {
	registerSupplies()
	for _, x := range content.Current.Items {
		if _, ok := items[x.ID]; ok {
			itemCollision = x.ID
			continue
		}
		names[x.ID] = x.Name
		items[x.ID] = definition{Name: x.Name, Description: x.Description, Limit: x.Limit, Sell: x.Sell}
		if x.Price > 0 {
			offers = append(offers, offer{len(offers), x.ID, x.Price})
		}
	}
	regional = regionalOffers(len(offers))
	registerGear()
}
