package economy

import (
	"crypto/rand"
	"encoding/hex"
	"fmt"
	stdmaps "maps"
	"slices"

	"lrmm/internal/combat"
	"lrmm/internal/maps"
	"lrmm/internal/store"
)

const capacity = 80

type Command struct {
	ContactRevision int64  `json:"contact_revision,omitempty"`
	Action          string `json:"action"`
	Target          string `json:"target"`
	NPC             string `json:"npc"`
	Quote           string `json:"quote"`
	Price           string `json:"price"`
	Amount          int    `json:"amount"`
	Slot            int    `json:"slot"`
	Confirm         bool   `json:"confirm"`
	Lines           []Line `json:"lines"`
}
type Line struct {
	// Required for an original merchant. Keep older receipt digests intact.
	Kind  int    `json:"kind,omitempty"`
	ID    string `json:"id"`
	Slot  int    `json:"slot"`
	Qty   int    `json:"qty"`
	Price string `json:"price"`
}

func newID() string {
	var id [16]byte
	rand.Read(id[:])
	return hex.EncodeToString(id[:])
}

func byID(bag []store.Item, id string) int {
	return slices.IndexFunc(bag, func(x store.Item) bool { return x.ID == id })
}
func bySlot(bag []store.Item, slot int) int {
	return slices.IndexFunc(bag, func(x store.Item) bool { return x.Slot == slot })
}

// insert is called only on a private working copy. Preserve the source ID
// when transferring a whole stack unless all units merge into existing stacks.
func insert(bag *[]store.Item, kind, qty int, id string, bound bool) bool {
	limit := StackLimit(kind)
	if qty <= 0 || qty > capacity*limit {
		return false
	}
	var used [capacity]bool
	for i, v := range *bag {
		used[v.Slot] = true
		if v.Kind == kind && v.Bound == bound && v.Qty < limit {
			n := min(qty, limit-v.Qty)
			(*bag)[i].Qty += n
			qty -= n
		}
	}
	for slot, taken := range used {
		if qty == 0 {
			break
		}
		if taken {
			continue
		}
		if id == "" {
			id = newID()
		}
		n := min(qty, limit)
		*bag = append(*bag, store.Item{ID: id, Kind: kind, Qty: n, Slot: slot, Bound: bound})
		id = ""
		qty -= n
	}
	return qty == 0
}

// Gear transfers retain the entire instance; only stackable items can split.
func insertItem(to *[]store.Item, x store.Item, qty int) bool {
	if StackLimit(x.Kind) == 1 {
		if x.ID == "" || x.Qty != 1 || qty != 1 || !store.ValidEnhancement(x) {
			return false
		}
		for slot := range capacity {
			if bySlot(*to, slot) < 0 {
				x.Slot = slot
				*to = append(*to, x)
				return true
			}
		}
		return false
	}
	id := ""
	if qty == x.Qty {
		id = x.ID
	}
	return insert(to, x.Kind, qty, id, x.Bound)
}

func Add(b *store.Assets, kind, qty int) bool {
	if store.StoryItem(kind) {
		return AddBound(b, kind, qty)
	}
	switch kind {
	case 178, 179, 180, 354, 355, 356, 357, 358, 359, 360, 362, 4417, 4418, 8624, 8627, 8630, 8633:
		return AddBound(b, kind, qty)
	}
	return add(b, kind, qty, false)
}

// AddBound gives quest and other non-transferable rewards a separate stack.
func AddBound(b *store.Assets, kind, qty int) bool {
	return add(b, kind, qty, true)
}

func add(b *store.Assets, kind, qty int, bound bool) bool {
	if kind == store.PassKind {
		return false // Only AddPass can assign a lifetime at pickup.
	}
	next := slices.Clone(b.Bag)
	if !insert(&next, kind, qty, "", bound) {
		return false
	}
	b.Bag = next
	return true
}

func take(bag *[]store.Item, i, qty int) {
	(*bag)[i].Qty -= qty
	if (*bag)[i].Qty == 0 {
		*bag = slices.Delete(*bag, i, i+1)
	}
}

// Apply publishes no mutation at all on rejection, even for a late failure
// in a batch or for a caller sharing the original slices with a live lease.
func Apply(a *maps.Atlas, ch *store.Change, cmd Command) string {
	return ApplyWithRoll(a, ch, cmd, nil)
}

func ApplyWithRoll(a *maps.Atlas, ch *store.Change, cmd Command, roll func(int) int) string {
	next := *ch
	b := &next.Assets
	b.Bag = slices.Clone(b.Bag)
	b.Vault = slices.Clone(b.Vault)
	b.Gear = stdmaps.Clone(b.Gear)
	b.Grants = stdmaps.Clone(b.Grants)
	b.MedicineReady = stdmaps.Clone(b.MedicineReady)
	var code string
	if cmd.Action == "craft" || cmd.Action == "enhance" {
		code = work(a, &next, cmd, roll)
	} else {
		code = apply(a, &next, cmd)
	}
	if code != "" {
		return code
	}
	*ch = next
	return ""
}

func apply(a *maps.Atlas, ch *store.Change, cmd Command) string {
	b, c := &ch.Assets, &ch.Hero
	switch cmd.Action {
	case "grant":
		if b.Grants[cmd.Target] {
			return "ALREADY_CLAIMED"
		}
		switch cmd.Target {
		case "equipment":
			if c.Type < 0 || c.Type > 3 {
				return "INVALID_TARGET"
			}
			if !insert(&b.Bag, 5911+c.Type, 1, "", true) || !insert(&b.Bag, 5905, 1, "", true) {
				return "FULL"
			}
			ch.Op.Result = "领取" + Name(5911+c.Type) + "与奇卡铠甲"
		case "supplies":
			if !insert(&b.Bag, 8344, 10, "", true) || !insert(&b.Bag, 8345, 10, "", true) || !insert(&b.Bag, 431, 1, "", true) {
				return "FULL"
			}
			ch.Op.Result = "领取 HP、MP 药水各 10 瓶及回城卷轴 1 张"
		case "expedition":
			for _, item := range expedition {
				if !insert(&b.Bag, item[0], item[1], "", true) {
					return "FULL"
				}
			}
			ch.Op.Result = "领取绑定的宠物复活卷轴 10 张、活动回城卷轴 99 张及本服体验合成之书 1 本"
		default:
			return "INVALID_TARGET"
		}
		if b.Grants == nil {
			b.Grants = map[string]bool{}
		}
		b.Grants[cmd.Target] = true
	case "sort":
		slices.SortFunc(b.Bag, func(x, y store.Item) int {
			if x.Kind != y.Kind {
				return x.Kind - y.Kind
			}
			return x.Slot - y.Slot
		})
		var sorted []store.Item
		for _, v := range b.Bag {
			if !insertItem(&sorted, v, v.Qty) {
				return "FULL"
			}
		}
		b.Bag = sorted
		ch.Op.Result = "背包已整理"
	case "split", "merge", "move":
		return rearrange(ch, cmd)
	case "equip", "unequip":
		return equip(ch, cmd)
	case "use":
		return use(a, ch, cmd)
	case "expire_item":
		return expireItem(a, ch, cmd)
	case "buy", "sell", "deposit", "withdraw", "bank_in", "bank_out":
		return trade(a, ch, cmd)
	default:
		return "INVALID_ACTION"
	}
	return ""
}

func rearrange(ch *store.Change, cmd Command) string {
	bag := ch.Assets.Bag
	i, j := byID(bag, cmd.Target), bySlot(bag, cmd.Slot)
	if i < 0 {
		return "INVALID_TARGET"
	}
	if cmd.Slot < 0 || cmd.Slot >= capacity || i == j {
		return "INVALID_SLOT"
	}
	x := bag[i]
	n := cmd.Amount
	switch cmd.Action {
	case "split":
		if j >= 0 {
			return "INVALID_SLOT"
		}
		if n <= 0 || n >= x.Qty {
			return "INVALID_AMOUNT"
		}
		bag[i].Qty -= n
		ch.Assets.Bag = append(bag, store.Item{ID: newID(), Kind: x.Kind, Qty: n, Slot: cmd.Slot, Bound: x.Bound})
		ch.Op.Result = "已拆分" + Name(x.Kind)
	case "merge":
		if j < 0 || x.Kind != bag[j].Kind || StackLimit(x.Kind) == 1 {
			return "INVALID_SLOT"
		}
		if x.Bound != bag[j].Bound {
			return "BOUND_MISMATCH"
		}
		room := StackLimit(x.Kind) - bag[j].Qty
		if room == 0 {
			return "FULL"
		}
		if n == 0 {
			n = min(x.Qty, room)
		}
		if n < 1 || n > x.Qty || n > room {
			return "INVALID_AMOUNT"
		}
		bag[j].Qty += n
		take(&ch.Assets.Bag, i, n)
		ch.Op.Result = "已合并" + Name(x.Kind)
	case "move":
		if n != 0 && n != x.Qty {
			return "INVALID_AMOUNT"
		}
		if j >= 0 {
			bag[j].Slot = x.Slot
		}
		bag[i].Slot = cmd.Slot
		ch.Op.Result = "已移动" + Name(x.Kind)
	}
	return ""
}

func equip(ch *store.Change, cmd Command) string {
	b := &ch.Assets
	if cmd.Action == "unequip" {
		for part, x := range b.Gear {
			if x.ID != cmd.Target {
				continue
			}
			if !insertItem(&b.Bag, x, 1) {
				return "FULL"
			}
			delete(b.Gear, part)
			ch.Op.Result = "已卸下" + Name(x.Kind)
			return ""
		}
		return "INVALID_TARGET"
	}
	i := byID(b.Bag, cmd.Target)
	if i < 0 {
		return "INVALID_TARGET"
	}
	x := b.Bag[i]
	d := items[x.Kind]
	if d.Part == "" || x.Qty != 1 {
		return "INVALID_TARGET"
	}
	if ch.Hero.Level < d.Level {
		return "LEVEL_LOW"
	}
	if !canWear(ch.Hero, x.Kind) {
		return "WRONG_TEMPLATE"
	}
	if b.Gear == nil {
		b.Gear = map[string]store.Item{}
	}
	if old, ok := b.Gear[d.Part]; ok {
		old.Slot = x.Slot
		b.Bag[i] = old
	} else {
		take(&b.Bag, i, 1)
	}
	x.Slot = -1
	b.Gear[d.Part] = x
	ch.Op.Result = "已装备" + d.Name
	return ""
}

func use(a *maps.Atlas, ch *store.Change, cmd Command) string {
	b, c := &ch.Assets, &ch.Hero
	i := byID(b.Bag, cmd.Target)
	if i < 0 || b.Bag[i].Qty <= 0 || c.Stats.HP <= 0 {
		return "INVALID_TARGET"
	}
	kind := b.Bag[i].Kind
	if medicine, ok := store.MedicineFor(kind); ok {
		value, limit, label := &c.Stats.HP, combat.MaxHP(*c), "HP"
		if medicine.Stat == "mp" {
			value, limit, label = &c.Stats.MP, combat.MaxMP(*c), "MP"
		}
		n, code := ConsumeMedicine(ch, cmd.Target, medicine.Stat, *value, limit, cmd.Confirm)
		if code != "" {
			return code
		}
		*value += n
		ch.Op.Result = fmt.Sprintf("使用%s，恢复 %d %s", Name(kind), n, label)
		return ""
	}
	switch kind {
	case 8344, 8345, 4338, 4339:
		value, limit, label := &c.Stats.HP, combat.MaxHP(*c), "HP"
		if kind == 8345 || kind == 4339 {
			value, limit, label = &c.Stats.MP, combat.MaxMP(*c), "MP"
		}
		if *value >= limit {
			return "ALREADY_FULL"
		}
		n := min(limit-*value, items[kind].restore)
		*value += n
		ch.Op.Result = fmt.Sprintf("恢复 %d %s", n, label)
	case 806, 807, 808:
		if b.Bag[i].Qty != 1 {
			return "INVALID_TARGET"
		}
		if !cmd.Confirm {
			return "CONFIRM_DYE"
		}
		c.Head = store.DyeColor(kind)
		ch.Op.Result = "已使用" + Name(kind)
	case 431, 8593:
		home := maps.Home("")
		if kind == 8593 {
			home = maps.Home(b.Home)
		}
		if c.Map == home.Map && (kind == 431 || c.Cell == home.Cell) {
			return "ALREADY_HOME"
		}
		if kind == 8593 && !cmd.Confirm {
			return "CONFIRM_RETURN"
		}
		if !a.Valid(home) {
			return "INVALID_TARGET"
		}
		c.Map, c.Cell, c.EntryLayer = home.Map, home.Cell, home.Layer
		c.PositionRevision++
		ch.Op.Result = "已返回" + a.Label(home.Map)
	default:
		return "INVALID_TARGET"
	}
	take(&b.Bag, i, 1)
	return ""
}

// TakeOne removes one unit from the lowest matching slot. Only a single
// non-stackable item retains its instance ID when moved to a pet.
func TakeOne(b *store.Assets, kind int) (store.Item, bool) {
	i := -1
	for j, x := range b.Bag {
		if x.Kind == kind && (i < 0 || x.Slot < b.Bag[i].Slot) {
			i = j
		}
	}
	if i < 0 {
		return store.Item{}, false
	}
	item := b.Bag[i]
	take(&b.Bag, i, 1)
	if StackLimit(kind) > 1 {
		item.ID = ""
	}
	item.Qty = 1
	item.Slot = -1
	return item, true
}

// TakeSingle moves the exact non-stackable instance the player selected.
// Timed items of the same kind are not interchangeable.
func TakeSingle(b *store.Assets, kind int, id string) (store.Item, bool) {
	i := byID(b.Bag, id)
	if id == "" || i < 0 || b.Bag[i].Kind != kind || b.Bag[i].Qty != 1 || StackLimit(kind) != 1 {
		return store.Item{}, false
	}
	item := b.Bag[i]
	take(&b.Bag, i, 1)
	item.Slot = -1
	return item, true
}

// ReturnSingle returns unequipped gear with its original identity.
func ReturnSingle(b *store.Assets, item store.Item) bool {
	return item.ID != "" && item.Qty == 1 && StackLimit(item.Kind) == 1 && insertItem(&b.Bag, item, 1)
}

func RestoreAmount(kind int) int { return items[kind].restore }
