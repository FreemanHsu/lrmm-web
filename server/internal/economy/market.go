package economy

import (
	"crypto/hmac"
	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"fmt"
	"lrmm/internal/tuning"
	"strconv"
	"strings"

	"lrmm/internal/maps"
	"lrmm/internal/store"
)

type counter struct {
	id, name, zone string
	cell           maps.Cell
}

var (
	shop    = counter{"57", "普通道具商人", "057", maps.Cell{100, 104}}
	storage = counter{"84", "仓库管理员", "057", maps.Cell{73, 84}}
	// The clerk stands on a blocked tile behind the counter.
	storageFoot = maps.Cell{72, 82}
	// Restart invalidates open pages. Already committed operations are
	// recovered by request ID in the session layer before checking a quote.
	quoteKey = []byte(rand.Text())
)

type offer struct {
	Slot  int `json:"slot"`
	Kind  int `json:"kind"`
	Price int `json:"price,string"`
}

// Offers are keyed by shelf, including two prices for the same kind.
var offers = []offer{{0, 8344, 20}, {1, 8345, 20}, {2, 431, 30}, {3, 8344, 25}, {4, 434, 60}, {5, 1330, 100}}

func HasShop(zone string) bool { return shopAt(zone).zone == zone }

func shopAt(zone string) counter {
	switch zone {
	case "060":
		return counter{"8060", "贝赫鲁军需官", "060", maps.Cell{98, 36}}
	case "067":
		return counter{"8067", "鲁狄斯军需官", "067", maps.Cell{33, 175}}
	case "111":
		return counter{"8111", "布迈军需官", "111", maps.Cell{133, 114}}
	case "072":
		return counter{"8072", "森林补给员", "072", maps.Cell{100, 164}}
	case "091":
		return counter{"8091", "鲁那特补给员", "091", maps.Cell{137, 130}}
	case "244":
		return counter{"8244", "劳吉塔补给员", "244", maps.Cell{88, 160}}
	case "059":
		return counter{"58", "米格瑞塔补给商人", "059", maps.Cell{74, 227}}
	case "063":
		return counter{"60", "黑尔斯波补给商人", "063", maps.Cell{46, 191}}
	}
	return shop
}

func (n counter) near(a *maps.Atlas, c store.Character) bool {
	return (n != storage || Within(c.Cell, storageFoot, 3)) && Near(a, c, n.zone, n.cell)
}

// Counter returns the visible foot and the stricter transaction reach.
// The storage approach tile must be reachable even when the foot is close.
func Counter(a *maps.Atlas, c store.Character, target string) (foot maps.Cell, near, found bool) {
	switch target {
	case "shop":
		n := shopAt(c.Map)
		return n.cell, n.near(a, c), n.zone == c.Map
	case "storage":
		return storageFoot, storage.near(a, c), storage.zone == c.Map
	}
	return maps.Cell{}, false, false
}

func NearVault(a *maps.Atlas, c store.Character) bool {
	return storage.near(a, c)
}

// Town service points can lie on the walkable side of a blocked sprite.
// Require both the visible foot and an actual path to the published point.
func NearTown(a *maps.Atlas, c store.Character, n maps.TownNPC) bool {
	return Within(c.Cell, n.Foot, 3) && Near(a, c, n.Map, n.Point)
}

func Within(from, to maps.Cell, steps int) bool {
	for axis, v := range to {
		if delta := v - from[axis]; delta < -steps || delta > steps {
			return false
		}
	}
	return true
}

// Near requires a valid starting position and at most three legal steps to the NPC.
func Near(a *maps.Atlas, c store.Character, zone string, target maps.Cell) bool {
	if c.Map != zone || !a.Valid(maps.Position{Map: c.Map, Cell: c.Cell, Layer: c.EntryLayer}) {
		return false
	}
	if !Within(c.Cell, target, 3) {
		return false
	}
	// Follow legal steps, not straight-line distance through walls.
	// At most 49 cells are reachable in three king steps. Keep the
	// original legal-step graph including gate and corner checks.
	var seen [7][7]bool
	var queue [49]maps.Cell
	var neighbors [8]maps.Cell
	seen[3][3] = true
	queue[0] = c.Cell
	start, end := 0, 1
	if c.Cell == target {
		return true
	}
	for range 3 {
		limit := end
		for ; start < limit; start++ {
			for _, to := range a.AppendSteps(neighbors[:0], c.Map, queue[start]) {
				if to == target {
					return true
				}
				x, y := to[0]-c.Cell[0]+3, to[1]-c.Cell[1]+3
				if !seen[x][y] {
					seen[x][y] = true
					queue[end] = to
					end++
				}
			}
		}
	}
	return false
}

func (q quoteScope) token(c store.Character, version, expires int64, percent int) string {
	mac := hmac.New(sha256.New, quoteKey)
	fmt.Fprintf(mac, "%s/%s/%s/%s/%d/%d/%d%s", RulesVersion, q.npc, c.Map, c.ID, version, expires, percent, q.suffix())
	return strconv.FormatInt(expires, 10) + "." + hex.EncodeToString(mac.Sum(nil))
}

func (n counter) view(a *maps.Atlas, c store.Character, version, now int64) map[string]any {
	near := n.near(a, c)
	expires := quoteExpiry(now)
	token := ""
	if near {
		token = quoteScope{npc: n.id}.token(c, version, expires, tuning.Current().MarketPercent)
	}
	return map[string]any{"npc": n.id, "name": n.name, "map": n.zone, "cell": n.cell, "near": near, "expires": expires, "quote": token}
}

func View(a *maps.Atlas, c store.Character, b store.Assets, now int64) map[string]any {
	return ViewAt(a, c, b, now, "", "", 0)
}

// ViewAt adds only the selected counter, preserving the old public shelves.
func ViewAt(a *maps.Atlas, c store.Character, b store.Assets, now int64, target, branch string, revision int64) map[string]any {
	if b.Gear == nil {
		b.Gear = map[string]store.Item{}
	}
	if b.Vault == nil {
		b.Vault = []store.Item{}
	}
	if b.Bank == "" {
		b.Bank = "0"
	}
	s := shopAt(c.Map).view(a, c, b.Version, now)
	s["lines"] = shelf(c.Map)
	if b.MedicineReady == nil {
		b.MedicineReady = map[int]int64{}
	}
	current, active := outfit(c, b)
	selected, rows := townView(a, c, b.Version, now, target, branch, revision)
	out := map[string]any{"version": RulesVersion, "shop": s, "storage": storage.view(a, c, b.Version, now),
		"now_ms": now, "medicine_ready": b.MedicineReady,
		"bound_gold": b.BoundGold, "bound_bank": b.BoundBank, "items": visibleItems(b, rows...), "gear": b.Gear, "vault": b.Vault, "bank": b.Bank, "effective": current.Stats, "sets": active}
	if selected != nil {
		out["counter"] = selected
	}
	if choices := replacements(c, b); len(choices) > 0 {
		out["replacements"] = choices
	}
	if s["near"] == true {
		out["workshop"] = map[string]any{"version": b.Version, "expires": s["expires"], "npc": s["npc"], "quote": s["quote"]}
	}
	return out
}

func trade(a *maps.Atlas, ch *store.Change, cmd Command) string {
	percent := tuning.Current().MarketPercent
	if code := checkQuote(a, ch, cmd, percent); code != "" {
		return code
	}
	switch cmd.Action {
	case "buy", "sell":
		return exchange(ch, cmd, percent)
	case "deposit", "withdraw":
		return transfer(ch, cmd)
	default:
		return bank(ch, cmd)
	}
}

func checkQuote(a *maps.Atlas, ch *store.Change, cmd Command, percent int) string {
	q, code := counterScope(a, ch.Hero, cmd)
	if code != "" {
		return code
	}
	raw, _, _ := strings.Cut(cmd.Quote, ".")
	expires, err := strconv.ParseInt(raw, 10, 64)
	if err != nil || ch.Now >= expires || !hmac.Equal([]byte(cmd.Quote), []byte(q.token(ch.Hero, ch.Assets.Version, expires, percent))) {
		return "STALE_QUOTE"
	}
	return ""
}

// Both wallet balances are unsigned 32-bit GP represented as decimal strings.
// Bound each term before adding, including native-int input from JSON.
func balance(value string, delta int) (string, string) {
	v, err := strconv.ParseUint(value, 10, 32)
	if err != nil {
		return "", "INVALID_AMOUNT"
	}
	if delta < -int(v) {
		return "", "INSUFFICIENT_GOLD"
	}
	if delta > 4294967295-int(v) {
		return "", "GOLD_OVERFLOW"
	}
	return strconv.Itoa(int(v) + delta), ""
}

// Spend charges a production cost. A fully transferable payment is
// preferred. Otherwise use bound funds first and bind the entire output.
func Spend(ch *store.Change, cost int) (bool, string) {
	return spend(ch, cost, false)
}

// A tradeable test tube requires free GP for the whole cart. Reject it
// before changing either balance, even if a mixed payment would fit.
func spend(ch *store.Change, cost int, freeOnly bool) (bool, string) {
	if cost < 0 {
		return false, "INVALID_AMOUNT"
	}
	left, code := balance(ch.Hero.Gold, -cost)
	if code != "" {
		return false, code
	}
	remaining, _ := strconv.Atoi(left)
	bound := ch.Assets.BoundGold
	if bound < 0 || bound > remaining+cost {
		return false, "INVALID_AMOUNT"
	}
	usesBound := bound > remaining
	if usesBound {
		if freeOnly {
			return false, "INSUFFICIENT_GOLD"
		}
		ch.Assets.BoundGold -= min(bound, cost)
	}
	ch.Hero.Gold = left
	return usesBound, ""
}

func exchange(ch *store.Change, cmd Command, percent int) string {
	if len(cmd.Lines) == 0 || len(cmd.Lines) > capacity {
		return "INVALID_AMOUNT"
	}
	b := &ch.Assets
	var lines map[int]offer
	var town, freeOnly bool
	if cmd.Action == "buy" {
		lines, town = buyLines(ch.Hero.Map, cmd.NPC, percent)
	}
	seen := map[int]bool{}
	total, count, boundProceeds := 0, 0, 0
	for _, l := range cmd.Lines {
		if l.Qty < 1 || l.Qty > 999 {
			return "INVALID_AMOUNT"
		}
		if seen[l.Slot] {
			return "INVALID_SLOT"
		}
		seen[l.Slot] = true
		if cmd.Action == "buy" {
			o, ok := lines[l.Slot]
			if l.ID != "" || !ok || town && (l.Kind <= 0 || l.Kind != o.Kind) || !town && l.Kind != 0 {
				return "INVALID_SLOT"
			}
			if (town || l.Slot >= len(offers)) && l.Qty > StackLimit(o.Kind) {
				return "INVALID_AMOUNT"
			}
			if l.Price != strconv.Itoa(o.Price) {
				return "PRICE_CHANGED"
			}
			total += l.Qty * o.Price
			freeOnly = freeOnly || o.Kind == 5415
		} else {
			if l.Kind != 0 {
				return "INVALID_SLOT"
			}
			i := byID(b.Bag, l.ID)
			if i < 0 || b.Bag[i].Slot != l.Slot {
				return "INVALID_TARGET"
			}
			if l.Qty > b.Bag[i].Qty {
				return "INVALID_AMOUNT"
			}
			d := items[b.Bag[i].Kind]
			if d.Sell <= 0 || b.Bag[i].Bound && store.SharedMaterial(b.Bag[i].Kind) {
				return "NOT_FOR_SALE"
			}
			if l.Price != strconv.Itoa(d.Sell) {
				return "PRICE_CHANGED"
			}
			if (d.Rare || b.Bag[i].Upgrade > 0 || b.Bag[i].Misses > 0) && !cmd.Confirm {
				return "CONFIRM_RARE"
			}
			if b.Bag[i].Bound {
				boundProceeds += l.Qty * d.Sell
			}
			take(&b.Bag, i, l.Qty)
			total += l.Qty * d.Sell
		}
		count += l.Qty
	}
	if cmd.Price != strconv.Itoa(total) {
		return "PRICE_CHANGED"
	}
	label, delta := "出售", total
	if cmd.Action == "buy" {
		label, delta = "购买", -total

		bound, code := spend(ch, total, freeOnly)
		if code != "" {
			return code
		}
		for _, l := range cmd.Lines {
			if !insert(&b.Bag, lines[l.Slot].Kind, l.Qty, "", bound) {
				return "FULL"
			}
		}
	} else {
		value, code := balance(ch.Hero.Gold, total)
		if code != "" {
			return code
		}
		ch.Hero.Gold = value
		b.BoundGold += boundProceeds
	}
	ch.Op.Result = fmt.Sprintf("%s %d 件物品，%+d GP", label, count, delta)
	return ""
}

func transfer(ch *store.Change, cmd Command) string {
	from, to := &ch.Assets.Bag, &ch.Assets.Vault
	label, full := "存入", "VAULT_FULL"
	if cmd.Action == "withdraw" {
		from, to = to, from
		label, full = "取出", "FULL"
	}
	i := byID(*from, cmd.Target)
	if i < 0 {
		return "INVALID_TARGET"
	}
	x := (*from)[i]
	if cmd.Amount <= 0 || cmd.Amount > x.Qty {
		return "INVALID_AMOUNT"
	}
	if !insertItem(to, x, cmd.Amount) {
		return full
	}
	take(from, i, cmd.Amount)
	ch.Op.Result = fmt.Sprintf("%s%s ×%d", label, Name(x.Kind), cmd.Amount)
	return ""
}

func bank(ch *store.Change, cmd Command) string {
	if cmd.Amount <= 0 || cmd.Amount > 4294967295 {
		return "INVALID_AMOUNT"
	}
	if ch.Assets.Bank == "" {
		ch.Assets.Bank = "0"
	}
	from, to := &ch.Hero.Gold, &ch.Assets.Bank
	sourceBound, targetBound := &ch.Assets.BoundGold, &ch.Assets.BoundBank
	label := "存入"
	if cmd.Action == "bank_out" {
		from, to = to, from
		sourceBound, targetBound = targetBound, sourceBound
		label = "取出"
	}
	left, code := balance(*from, -cmd.Amount)
	if code != "" {
		return code
	}
	right, code := balance(*to, cmd.Amount)
	if code != "" {
		return code
	}
	// Move bound units first. Storage never changes the combined bound total.
	moved := min(cmd.Amount, *sourceBound)
	*sourceBound -= moved
	*targetBound += moved
	*from, *to = left, right
	ch.Op.Result = fmt.Sprintf("%s %d GP", label, cmd.Amount)
	return ""
}

// NearHome checks the same legal three-step reach as other local NPCs.
func NearHome(a *maps.Atlas, c store.Character) bool {
	return Near(a, c, "057", maps.Cell{91, 110})
}

// Pet care is also available from N0028 in the town square.
func NearPetService(a *maps.Atlas, c store.Character) bool {
	return NearHome(a, c) || Near(a, c, "057", maps.Cell{119, 108})
}
