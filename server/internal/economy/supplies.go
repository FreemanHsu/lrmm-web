package economy

import (
	"fmt"
	"strings"

	"lrmm/internal/maps"
	"lrmm/internal/store"
)

// The order of these rows is part of the regional shelf contract. The old
// shared shelves 0–61 are independent, even when their item names match.
var medicineShelf = []struct {
	kind        int
	name        string
	price, sell int
}{
	{4366, "简易药水", 7, 1},
	{4367, "一般药水", 15, 3},
	{4374, "简易魔法药水", 10, 2},
	{4375, "魔法药水", 25, 3},
	{4368, "强力药水", 35, 5},
	{4370, "超级药水", 300, 12},
	{8617, "希南简易药水", 300, 12},
	{8618, "希南一般药水", 450, 18},
	{8620, "希南特殊药水", 650, 26},
	{4376, "强力魔法药水", 50, 5},
	{4379, "奇妙魔法药水", 400, 16},
	{4381, "强力魔力恢复药水", 650, 26},
	{3704, "HP补充药水", 5000, 0},
	{3705, "MP补充药水", 5000, 0},
}

// A fixed iteration order makes a fresh grant and the resulting receipt
// deterministic even when there is just one compatible stack in the bag.
var expedition = [][2]int{{8115, 10}, {8593, 99}, {3316, 1}}

// The shop slot, not the item number, is submitted to the server. The three
// dyes therefore start at different slots in 057 and 111.
func regionalOffers(first int) map[string][]offer {
	lines := map[string][]offer{}
	for _, zone := range []string{"057", "059", "060", "063", "111"} {
		add := func(kind, price int) {
			lines[zone] = append(lines[zone], offer{first + len(lines[zone]), kind, price})
		}
		if zone != "111" {
			for i, row := range medicineShelf {
				if i >= 4 && zone != "057" {
					break
				}
				add(row.kind, row.price)
			}
		}
		if zone == "057" || zone == "111" {
			for kind := 806; kind <= 808; kind++ {
				add(kind, 100)
			}
		}
	}
	return lines
}

func registerSupplies() {
	register := func(kind int, d definition) {
		if _, found := items[kind]; found {
			itemCollision = kind
			return
		}
		d.NoTrade = store.RestrictedKind(kind)
		names[kind], items[kind] = d.Name, d
	}
	registerStoryItems(register)
	for _, row := range medicineShelf {
		m, ok := store.MedicineFor(row.kind)
		if !ok {
			panic("missing medicine rule")
		}
		d := potion(row.name, strings.ToUpper(m.Stat), m.Amount)
		d.Description += " · 主人或出战宠物，满值确认后仍消耗"
		d.Sell, d.Medicine = row.sell, &m
		register(row.kind, d)
	}
	for i, color := range []string{"靛蓝色", "棕色", "橄榄绿"} {
		kind := 806 + i
		register(kind, definition{Name: color + "染色药-头发", Limit: 1, Usable: true, DyeColor: store.DyeColor(kind),
			Description: fmt.Sprintf("将主人的头发染为%s，同色也消耗一瓶", color)})
	}
	register(5910, definition{Name: "奇卡项链", Limit: 1, Part: "necklace", Level: 5, Sell: 16,
		Description: "全职业 · 准确 +6", bonus: store.Stats{Aim: 6}})
	register(5921, definition{Name: "银铃项链", Limit: 1, Part: "necklace", Level: 10, Sell: 25,
		Description: "全职业 · 准确 +8", bonus: store.Stats{Aim: 8}})
	for kind, name := range map[int]string{358: "苹果(水果)", 359: "梨(水果)", 360: "葡萄(水果)", 362: "口琴"} {
		register(kind, definition{Name: name, Limit: 999, Description: "个人任务材料，可存仓，不可出售或交易"})
	}
	register(170, definition{Name: "猎人-传送戒指", Limit: 1, Description: "放在背包中向莫纳斯办理传送，每次 500 GP，保留戒指"})
	register(store.PassKind, definition{Name: "猎人-废墟通行证(1天)", Limit: 1,
		Description: "拾取后 24 小时内有效，存仓和离线期间继续计时。通行时请放在背包中"})
	register(3316, definition{Name: "合成之书1.3倍", Limit: 1,
		Description: "在合成助手处使用，首次合成成功率提高至原来的 1.3 倍，最高 100%"})
	register(8115, definition{Name: "宠物复活卷轴", Limit: 999, Description: "解除口袋宠物的石化，恢复所有 HP 和 MP"})
	register(8593, definition{Name: "回城卷轴(活动)", Limit: 999, Usable: true, Description: "返回已设置的复活位置，在村内也可使用"})
}

// AddPass starts the lifetime only at a successful personal pickup. Neither
// adding a generic item nor moving it between containers can mint a new term.
func AddPass(b *store.Assets, now int64) bool {
	if now < 0 || now > 1<<53-1-store.PassLifetimeMS || store.HasValidPass(*b, now) {
		return false
	}
	x := store.Item{ID: newID(), Kind: store.PassKind, Qty: 1, Bound: true, ExpiresAt: now + store.PassLifetimeMS}
	return insertItem(&b.Bag, x, 1)
}

// Expiration disables passage. Only a confirmed cleanup removes the named
// pass. The session also authenticates the storage contact for vault access.
func expireItem(atlas *maps.Atlas, ch *store.Change, cmd Command) string {
	container := &ch.Assets.Bag
	i := byID(*container, cmd.Target)
	if i < 0 {
		container = &ch.Assets.Vault
		i = byID(*container, cmd.Target)
		if i < 0 {
			return "INVALID_TARGET"
		}
		if !NearVaultAt(atlas, ch.Hero, cmd.NPC) {
			return "TOO_FAR"
		}
	}
	x := (*container)[i]
	if x.Kind != store.PassKind || x.Qty != 1 || !x.Bound || x.ExpiresAt <= 0 {
		return "INVALID_TARGET"
	}
	if ch.Now < x.ExpiresAt {
		return "NOT_EXPIRED"
	}
	if !cmd.Confirm {
		return "CONFIRM_EXPIRE"
	}
	take(container, i, 1)
	ch.Op.Result = "已清理过期的" + Name(x.Kind)
	return ""
}

// TakeRevivalScroll keeps the original lowest-slot selection for an omitted
// ID. A selected 8115 must come from that exact bag stack, including binding.
func TakeRevivalScroll(b *store.Assets, id string) (store.Item, bool) {
	if id == "" {
		return TakeOne(b, 434)
	}
	i := byID(b.Bag, id)
	if i < 0 || b.Bag[i].Kind != 8115 || b.Bag[i].Qty < 1 {
		return store.Item{}, false
	}
	item := b.Bag[i]
	take(&b.Bag, i, 1)
	item.ID, item.Slot, item.Qty = "", -1, 1
	return item, true
}
