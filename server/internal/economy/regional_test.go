package economy

import (
	"encoding/json"
	"reflect"
	"slices"
	"strconv"
	"strings"
	"testing"

	"lrmm/internal/maps"
	"lrmm/internal/store"
	"lrmm/internal/tuning"
)

func TestRegionalShelfPublication(t *testing.T) {
	f := setup(t)
	pub, err := Publication(f.Atlas)
	if err != nil {
		t.Fatal(err)
	}
	byZone := pub["regional"].(map[string][]offer)
	if len(byZone) != 5 || len(pub["shelves"].([]offer)) != 62 ||
		!reflect.DeepEqual(pub["expedition"], map[int]int{8115: 10, 8593: 99, 3316: 1}) ||
		!reflect.DeepEqual(pub["absolute_lifetime_ms"], map[int]int{8178: 86400000}) {
		t.Fatal("unexpected market publication")
	}
	medicine := []offer{
		{62, 4366, 7}, {63, 4367, 15}, {64, 4374, 10}, {65, 4375, 25}, {66, 4368, 35},
		{67, 4370, 300}, {68, 8617, 300}, {69, 8618, 450}, {70, 8620, 650}, {71, 4376, 50},
		{72, 4379, 400}, {73, 4381, 650}, {74, 3704, 5000}, {75, 3705, 5000},
	}
	for i, price := range []int{1, 3, 2, 3, 5, 12, 12, 18, 26, 5, 16, 26, 0, 0} {
		if items[medicine[i].Kind].Sell != price {
			t.Fatal(i, price)
		}
	}
	for zone, expected := range map[string][]offer{
		"057": slices.Concat(medicine, []offer{{76, 806, 100}, {77, 807, 100}, {78, 808, 100}}),
		"059": medicine[:4], "060": medicine[:4], "063": medicine[:4],
		"111": {{62, 806, 100}, {63, 807, 100}, {64, 808, 100}},
		"067": nil, "091": nil, "006": nil,
	} {
		f.Hero.Map = zone
		v := View(f.Atlas, f.Hero, f.Assets, f.Now)
		lines := v["shop"].(map[string]any)["lines"].([]offer)
		if !slices.Equal(byZone[zone], expected) || !slices.Equal(lines, slices.Concat(offers, expected)) {
			t.Fatal(zone, lines)
		}
		for _, row := range expected {
			if !SoldHere(row.Kind) || items[row.Kind].Sell >= tuning.Scale(row.Price, 80) {
				t.Fatal(zone, row)
			}
		}
		if v["now_ms"] != f.Now || !reflect.DeepEqual(v["medicine_ready"], map[int]int64{}) {
			t.Fatal("missing clock defaults", zone)
		}
	}
	for _, kind := range []int{3704, 3705} {
		data, err := json.Marshal(visibleItems(store.Assets{})[kind])
		if err != nil || !strings.Contains(string(data), `"delay_ms":0`) || !strings.Contains(string(data), `"sell":"0"`) || !strings.Contains(string(data), `"no_trade":true`) {
			t.Fatal(err, string(data))
		}
	}
}

func TestRegionalPurchaseAndQuote(t *testing.T) {
	f := setup(t)
	c := f.order("buy")
	c.Lines = []Line{{Slot: 66, Qty: 2, Price: "35"}, {Slot: 71, Qty: 1, Price: "50"}, {Slot: 76, Qty: 1, Price: "100"}}
	c.Price = "220"
	f.check(c, "")
	if f.Hero.Gold != "780" || len(f.Assets.Bag) != 3 || f.Assets.Bag[0].Kind != 4368 || f.Assets.Bag[0].Qty != 2 ||
		f.Assets.Bag[1].Kind != 4376 || f.Assets.Bag[2].Kind != 806 {
		t.Fatal(f.Assets.Bag, f.Hero.Gold)
	}
	c.Lines[2].Qty = 2
	c.Price = "320"
	f.check(c, "INVALID_AMOUNT")
	c.Lines[2].Qty = 1
	c.Lines[0].Price = "34"
	c.Price = "218"
	f.check(c, "PRICE_CHANGED")
	dye := f.Assets.Bag[2]
	sell := f.order("sell")
	sell.Lines = []Line{{ID: dye.ID, Slot: dye.Slot, Qty: 1, Price: "0"}}
	sell.Price = "0"
	f.check(sell, "NOT_FOR_SALE")
	f.Hero.Map, f.Hero.Cell, f.Hero.EntryLayer = "111", maps.Cell{131, 114}, 254
	f.check(c, "INVALID_TARGET")
	c.NPC = shopAt("111").id
	f.check(c, "STALE_QUOTE")
	buyUnits(t, f, 808, 1)
	if f.Hero.Gold != "680" || f.Assets.Bag[3].Kind != 808 {
		t.Fatal(f.Hero.Gold, f.Assets.Bag)
	}
	f.Hero.Map, f.Hero.Cell, f.Hero.EntryLayer = "060", maps.Cell{96, 36}, 101
	c = f.order("buy")
	c.Price = "35"
	c.Lines = []Line{{Slot: 66, Qty: 1, Price: "35"}}
	f.check(c, "INVALID_SLOT")
	buyUnits(t, f, 4375, 1)
	if f.Hero.Gold != "655" || f.Assets.Bag[4].Kind != 4375 {
		t.Fatal(f.Hero.Gold, f.Assets.Bag)
	}
	f.Hero.Map, f.Hero.Cell, f.Hero.EntryLayer = "067", maps.Cell{31, 175}, 101
	c = f.order("buy")
	c.Price = "7"
	c.Lines = []Line{{Slot: 62, Qty: 1, Price: "7"}}
	f.check(c, "INVALID_SLOT")
}

func TestRegionalScaleKeepsBasePriceAndInvalidatesQuote(t *testing.T) {
	f := setup(t)
	initial := tuning.Current()
	defer tuning.Apply(initial)
	old := f.order("buy")
	old.Price = "7"
	old.Lines = []Line{{Slot: 62, Qty: 1, Price: "7"}}
	next := initial
	next.MarketPercent = 80
	if err := tuning.Apply(next); err != nil {
		t.Fatal(err)
	}
	f.check(old, "STALE_QUOTE")
	buyUnits(t, f, 4366, 2)
	if f.Hero.Gold != "988" || regional["057"][0].Price != 7 || shelf("057")[62].Price != 6 {
		t.Fatal(f.Hero.Gold)
	}
}

func TestExpeditionIsIndependentAtomicAndBound(t *testing.T) {
	f := setup(t)
	grant := Command{Action: "grant", Target: "expedition"}
	if !Add(&f.Assets, 5917, 78) {
		t.Fatal("setup")
	}
	f.check(grant, "FULL")
	f.Assets.Bag = nil
	f.check(Command{Action: "grant", Target: "supplies"}, "")
	if !Add(&f.Assets, 8593, 1) {
		t.Fatal("setup")
	}
	prior := f.Assets.Grants
	f.check(grant, "")
	if len(f.Assets.Bag) != 7 || prior["expedition"] || !f.Assets.Grants["supplies"] || !f.Assets.Grants["expedition"] ||
		f.Assets.Bag[3].Bound || f.Assets.Bag[3].Qty != 1 {
		t.Fatal(f.Assets)
	}
	for i, expected := range [][2]int{{8115, 10}, {8593, 99}, {3316, 1}} {
		item := f.Assets.Bag[4+i]
		if [2]int{item.Kind, item.Qty} != expected || !item.Bound || store.TradeableItem(item) {
			t.Fatal(item)
		}
	}
	f.check(grant, "ALREADY_CLAIMED")
	f.Assets.Bag = nil
	f.check(grant, "ALREADY_CLAIMED")
	f.check(Command{Action: "grant", Target: "supplies"}, "ALREADY_CLAIMED")
}

func TestNecklaceWorkshopAndPublishedStats(t *testing.T) {
	f := setup(t)
	pub, err := Publication(f.Atlas)
	if err != nil {
		t.Fatal(err)
	}
	steps := pub["enhancement"].(map[string]any)["steps"].(map[int][]Preview)
	for _, x := range []struct{ kind, aim, fee int }{{5910, 6, 9}, {5921, 8, 11}} {
		f.Assets = store.Assets{}
		f.Hero.Gold = "1000"
		f.Hero.Level = 10
		if !Add(&f.Assets, x.kind, 1) || !Add(&f.Assets, 5407, 1) {
			t.Fatal("setup")
		}
		original := f.Assets.Bag[0]
		p := Workshop(f.Atlas, f.Hero, f.Assets, f.Now)["enhance"].(map[string]Preview)[original.ID]
		d := pub["items"].(map[int]definition)[x.kind]
		if d.Stats == nil || *d.Stats != [6]int{0, 0, x.aim} || len(steps[x.kind]) != store.UpgradeCap ||
			!reflect.DeepEqual(p, steps[x.kind][0]) || p.Fee != x.fee || p.Next != 1 || p.Chance != 100 || p.Code != "" ||
			!slices.Equal(p.Needs, [][2]int{{5407, 1}}) || p.Stats != [6]int{0, 0, x.aim + 1} {
			t.Fatal(x, p)
		}
		c := f.order("buy")
		c.Action, c.Target, c.Amount, c.Price, c.Confirm = "enhance", original.ID, p.Next, strconv.Itoa(x.fee), true
		f.check(c, "")
		if len(f.Assets.Bag) != 1 || f.Assets.Bag[0].ID != original.ID || f.Assets.Bag[0].Upgrade != 1 ||
			!store.TradeableItem(f.Assets.Bag[0]) || f.Hero.Gold != strconv.Itoa(1000-x.fee) {
			t.Fatal(f.Assets, f.Hero.Gold)
		}
		f.check(Command{Action: "equip", Target: original.ID}, "")
		if Effective(f.Hero, f.Assets).Stats.Aim != f.Hero.Stats.Aim+x.aim+1 || !store.CompatibleInventory(f.Assets) {
			t.Fatal(f.Assets.Gear)
		}
	}
}
