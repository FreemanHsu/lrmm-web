package economy

import (
	"strconv"
	"testing"

	"lrmm/content"
	"lrmm/internal/maps"
	"lrmm/internal/store"
)

func buyUnits(t *testing.T, f *fixture, kind, qty int) {
	t.Helper()
	for _, x := range shelf(f.Hero.Map) {
		if x.Kind != kind {
			continue
		}
		cmd := f.order("buy")
		cmd.Lines = []Line{{Slot: x.Slot, Qty: qty, Price: strconv.Itoa(x.Price)}}
		cmd.Price = strconv.Itoa(qty * x.Price)
		f.check(cmd, "")
		return
	}
	t.Fatal("missing offer", kind)
}

func TestProgressionGear(t *testing.T) {
	f := setup(t)
	if _, err := Publication(f.Atlas); err != nil {
		t.Fatal(err)
	}
	story := 0
	for kind := range items {
		if store.StoryItem(kind) {
			story++
		}
	}
	if len(offers) != 62 || story != 17 || len(items)-story != 81+28+len(content.Current.Items)+len(content.Gear) {
		t.Fatal("catalog sizes")
	}
	g := items[store.Glasses]
	if gear, rare := DropPolicy(store.Glasses); !gear || rare || g.Limit != 1 || g.Sell != 0 || g.Part != "" || g.Usable {
		t.Fatal("glasses must be single pet equipment without a GP sink or hero effect", g)
	}
	for typ := range 4 {
		f.Hero.Type = typ
		f.Hero.Gold = "500000"
		f.Assets = store.Assets{}
		for _, tier := range tiers {
			for _, kind := range []int{tier.weapons[typ], tier.armor, tier.gloves} {
				d := items[kind]
				buyUnits(t, f, kind, 1)
				item := f.Assets.Bag[len(f.Assets.Bag)-1]
				if !store.TradeableItem(item) || d.Sell <= 0 || item.Kind != kind {
					t.Fatal(item)
				}
				f.Hero.Level = d.Level - 1
				cmd := Command{Action: "equip", Target: item.ID}
				f.check(cmd, "LEVEL_LOW")
				f.Hero.Level = d.Level
				if d.Part == "weapon" {
					f.Hero.Type = (typ + 1) % 4
					f.check(cmd, "WRONG_TEMPLATE")
					f.Hero.Type = typ
				}
				old := f.Assets.Gear[d.Part]
				f.check(cmd, "")
				if f.Assets.Gear[d.Part].ID != item.ID || f.Assets.Gear[d.Part].Slot != -1 {
					t.Fatal(kind)
				}
				if old.ID != "" && byID(f.Assets.Bag, old.ID) < 0 {
					t.Fatal("lost previous gear")
				}
				if equip, rare := DropPolicy(kind); !equip || rare != (d.Part != "armor") {
					t.Fatal(kind)
				}
			}
			f.Hero.Level = tier.weaponLevel
			e := Effective(f.Hero, f.Assets)
			s := f.Hero.Stats
			if e.Stats.Str <= s.Str+4 || e.Stats.Dex <= s.Dex+5 || e.Stats.Aim <= s.Aim+3 || e.Stats.Luck <= s.Luck+2 {
				t.Fatal(e)
			}
		}
		for _, i := range f.Assets.Gear {
			f.check(Command{Action: "unequip", Target: i.ID}, "")
		}
		if len(f.Assets.Bag) != 27 {
			t.Fatal("gear count")
		}
	}
}

func TestTierTradeAndResale(t *testing.T) {
	f := setup(t)
	f.Hero.Gold = "100000"
	buyUnits(t, f, 6306, 1)
	x := f.Assets.Bag[0]
	before := [2]store.TradeState{{Hero: f.Hero, Assets: f.Assets}, {Hero: store.Character{ID: "2", Gold: "1", Level: 200}}}
	order := store.TradeOrder{ID: "order", Revision: 1, Sides: [2]store.TradeSide{
		{CharacterID: "1", Offer: store.TradeOffer{Items: []store.TradeLine{{ID: x.ID, Qty: 1}}}},
		{CharacterID: "2", Offer: store.TradeOffer{GP: 1}},
	}}
	after, err := store.PlanTrade(order, before)
	if err != nil || len(after[0].Assets.Bag) != 0 || after[1].Assets.Bag[0].ID != x.ID {
		t.Fatal(err, after)
	}
	f.Assets = after[1].Assets
	f.Hero.Level = 200
	f.check(Command{Action: "equip", Target: x.ID}, "")
	f.check(Command{Action: "unequip", Target: x.ID}, "")
	price := strconv.Itoa(items[x.Kind].Sell)
	sell := f.order("sell")
	sell.Price = price
	sell.Lines = []Line{{ID: x.ID, Slot: 0, Qty: 1, Price: price}}
	f.check(sell, "CONFIRM_RARE")
	sell.Confirm = true
	f.check(sell, "")
	if len(f.Assets.Bag) != 0 {
		t.Fatal("not sold")
	}
}

func TestTierSuppliesAndCrystals(t *testing.T) {
	f := setup(t)
	f.Hero.Level = 100
	f.Hero.Stats.HP, f.Hero.Stats.MP = 1, 1
	for _, k := range []int{4338, 4339} {
		buyUnits(t, f, k, 1)
		f.check(Command{Action: "use", Target: f.Assets.Bag[0].ID}, "")
	}
	if f.Hero.Stats.HP != 301 || f.Hero.Stats.MP != 151 || f.Hero.Gold != "910" {
		t.Fatal(f.Hero)
	}
	for _, k := range []int{8624, 8627, 8630, 8633} {
		if !Add(&f.Assets, k, 999) || StackLimit(k) != 999 || items[k].Sell != 0 || store.TradeableItem(f.Assets.Bag[len(f.Assets.Bag)-1]) {
			t.Fatal(k)
		}
	}
}

func TestTierRoadsideQuotes(t *testing.T) {
	f := setup(t)
	for _, pos := range []maps.Position{
		{Map: "060", Cell: maps.Cell{96, 36}, Layer: 101}, {Map: "067", Cell: maps.Cell{31, 175}, Layer: 101},
		{Map: "111", Cell: maps.Cell{131, 114}, Layer: 254}, {Map: "072", Cell: maps.Cell{98, 164}, Layer: 254},
		{Map: "091", Cell: maps.Cell{135, 130}, Layer: 254}, {Map: "244", Cell: maps.Cell{86, 160}, Layer: 254},
	} {
		if !f.Atlas.Valid(pos) {
			t.Fatal(pos)
		}
		f.Hero.Map, f.Hero.Cell, f.Hero.EntryLayer = pos.Map, pos.Cell, pos.Layer
		n := shopAt(pos.Map)
		if n.zone != pos.Map || !n.near(f.Atlas, f.Hero) {
			t.Fatal(n)
		}
		buyUnits(t, f, 4338, 1)
	}
}
