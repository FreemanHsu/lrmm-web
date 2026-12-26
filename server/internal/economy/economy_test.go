package economy

import (
	"encoding/json"
	"math"
	"reflect"
	"slices"
	"testing"

	"lrmm/internal/maps"
	"lrmm/internal/store"
)

type fixture struct {
	*testing.T
	*maps.Atlas
	store.Change
}

func setup(t *testing.T) *fixture {
	t.Helper()
	a, err := maps.Load()
	if err != nil {
		t.Fatal(err)
	}
	c := store.Character{ID: "1", Type: 0, Gold: "1000", Level: 1, Stats: store.Templates()[0].Stats, Map: "057", Cell: maps.Cell{100, 105}, EntryLayer: 254}
	return &fixture{t, a, store.Change{Hero: c, Now: 60123}}
}

func (f *fixture) check(cmd Command, want string) {
	f.Helper()
	before, _ := json.Marshal(f.Change)
	if got := Apply(f.Atlas, &f.Change, cmd); got != want {
		f.Fatalf("%+v: got %s want %s", cmd, got, want)
	}
	after, _ := json.Marshal(f.Change)
	if want != "" && string(before) != string(after) {
		f.Fatalf("%s mutated on rejection: %s -> %s", cmd.Action, before, after)
	}
	if want == "" && f.Op.Result == "" {
		f.Fatal("missing result")
	}
}

func (f *fixture) order(action string) Command {
	key := "storage"
	if action == "buy" || action == "sell" {
		key = "shop"
	}
	n := View(f.Atlas, f.Hero, f.Assets, f.Now)[key].(map[string]any)
	return Command{Action: action, NPC: n["npc"].(string), Quote: n["quote"].(string)}
}

func TestStackBoundariesAndSort(t *testing.T) {
	f := setup(t)
	b := &f.Assets
	if Add(b, 9999, 1) || Add(b, 357, 0) || Add(b, 357, math.MaxInt) || !Add(b, 357, 998) || !Add(b, 357, 1) || len(b.Bag) != 1 || b.Bag[0].Qty != 999 || !Add(b, 357, 1) || len(b.Bag) != 2 || b.Bag[1].Qty != 1 {
		t.Fatal(b)
	}
	first, second := b.Bag[0], b.Bag[1]
	f.check(Command{Action: "split", Target: first.ID, Amount: 4, Slot: 79}, "")
	if b.Bag[2].ID == first.ID || b.Bag[0].Qty != 995 {
		t.Fatal(b)
	}
	f.check(Command{Action: "split", Target: first.ID, Amount: 995, Slot: 77}, "INVALID_AMOUNT")
	f.check(Command{Action: "split", Target: first.ID, Amount: 4, Slot: 79}, "INVALID_SLOT")
	f.check(Command{Action: "merge", Target: second.ID, Slot: 0, Amount: 2}, "INVALID_AMOUNT")
	f.check(Command{Action: "merge", Target: second.ID, Slot: 0, Amount: 1}, "")
	f.check(Command{Action: "merge", Target: b.Bag[1].ID, Slot: 0}, "")
	if b.Bag[0] != first || b.Bag[1].Qty != 1 {
		t.Fatal(b)
	}
	f.check(Command{Action: "move", Target: first.ID, Slot: 79}, "")
	if b.Bag[0].Slot != 79 || b.Bag[1].Slot != 0 {
		t.Fatal(b)
	}
	f.check(Command{Action: "move", Target: first.ID, Slot: 80}, "INVALID_SLOT")
	f.check(Command{Action: "move", Target: first.ID, Slot: 2}, "")
	Add(b, 354, 1)
	Add(b, 5917, 2)
	f.check(Command{Action: "sort"}, "")
	sorted := slices.Clone(b.Bag)
	f.check(Command{Action: "sort"}, "")
	if !slices.Equal(sorted, b.Bag) || len(sorted) != 5 || sorted[0].Kind != 354 || sorted[1].Qty != 999 || sorted[2].Qty != 1 || sorted[3].ID == sorted[4].ID {
		t.Fatal(sorted)
	}
}

func TestFullAtomic(t *testing.T) {
	f := setup(t)
	b := &f.Assets
	Add(b, 357, 998)
	Add(b, 5917, 78)
	f.check(Command{Action: "grant", Target: "equipment"}, "FULL")
	f.check(Command{Action: "grant", Target: "supplies"}, "FULL")
	Add(b, 5917, 1)
	if Add(b, 357, 2) || b.Bag[0].Qty != 998 {
		t.Fatal("partial pickup")
	}
	buy := f.order("buy")
	buy.Lines = []Line{{Slot: 0, Qty: 1, Price: "20"}}
	buy.Price = "20"
	f.check(buy, "FULL")
	f.Hero.Level = 10
	f.check(Command{Action: "equip", Target: b.Bag[1].ID}, "")
	Add(b, 5917, 1)
	id := b.Gear["gloves"].ID
	f.check(Command{Action: "unequip", Target: id}, "FULL")
	f.check(Command{Action: "equip", Target: b.Bag[1].ID}, "")
	if b.Bag[1].ID != id || b.Gear["gloves"].ID == id {
		t.Fatal("gear swap lost identity")
	}
	b.Vault = slices.Clone(b.Bag)
	for i := range b.Vault {
		b.Vault[i].ID = newID()
	}
	f.Hero.Cell = storage.cell
	for _, action := range []string{"deposit", "withdraw"} {
		cmd := f.order(action)
		cmd.Amount = 2
		cmd.Target = b.Bag[0].ID
		code := "VAULT_FULL"
		if action == "withdraw" {
			cmd.Target = b.Vault[0].ID
			code = "FULL"
		}
		f.check(cmd, code)
	}
}

func TestEquipment(t *testing.T) {
	for _, template := range store.Templates() {
		f := setup(t)
		f.Hero.Type = template.Type
		f.Hero.Stats = template.Stats
		b := &f.Assets
		g := Command{Action: "grant", Target: "equipment"}
		f.check(g, "")
		f.check(g, "ALREADY_CLAIMED")
		if b.Bag[0].Kind != 5911+template.Type || b.Bag[1].Kind != 5905 {
			t.Fatal(b)
		}
		base := f.Hero
		for _, v := range b.Bag {
			f.check(Command{Action: "equip", Target: v.ID}, "")
		}
		e := Effective(base, *b)
		if e.Stats.Str != base.Stats.Str+4 || e.Stats.Dex != base.Stats.Dex+5 || e.Stats.HP != base.Stats.HP || e.Stats.MP != base.Stats.MP || f.Hero != base {
			t.Fatal(e)
		}
		for _, v := range b.Gear {
			if v.Slot != -1 {
				t.Fatal(v)
			}
			f.check(Command{Action: "unequip", Target: v.ID}, "")
		}
		if Effective(base, *b) != base {
			t.Fatal("bonus leaked")
		}
		Add(b, 5911+(template.Type+1)%4, 1)
		f.check(Command{Action: "equip", Target: b.Bag[2].ID}, "WRONG_TEMPLATE")
		Add(b, 5917, 1)
		f.check(Command{Action: "equip", Target: b.Bag[3].ID}, "LEVEL_LOW")
	}
}

func TestSupplies(t *testing.T) {
	f := setup(t)
	g := Command{Action: "grant", Target: "supplies"}
	f.check(g, "")
	f.check(g, "ALREADY_CLAIMED")
	b := &f.Assets
	for i := 0; i < 2; i++ {
		f.check(Command{Action: "use", Target: b.Bag[i].ID}, "ALREADY_FULL")
	}
	f.Hero.Stats.HP, f.Hero.Stats.MP = 1, 40
	for i := 0; i < 2; i++ {
		f.check(Command{Action: "use", Target: b.Bag[i].ID}, "")
	}
	if f.Hero.Stats.HP != 61 || f.Hero.Stats.MP != 50 || b.Bag[0].Qty != 9 || b.Bag[1].Qty != 9 {
		t.Fatal(f.Change)
	}
	scroll := Command{Action: "use", Target: b.Bag[2].ID}
	f.check(scroll, "ALREADY_HOME")
	f.Hero.Map, f.Hero.Cell, f.Hero.EntryLayer = "003", maps.Cell{23, 178}, 103
	f.check(scroll, "")
	if f.Hero.Map != "057" || f.Hero.PositionRevision != 1 || f.Hero.Cell != (maps.Cell{91, 110}) || shop.near(f.Atlas, f.Hero) || storage.near(f.Atlas, f.Hero) {
		t.Fatal(f.Hero)
	}
	f.check(scroll, "INVALID_TARGET")
}

func TestClerkCounterReach(t *testing.T) {
	f := setup(t)
	if f.Walkable(storage.zone, storageFoot) {
		t.Fatal("the clerk needs a separate approach tile on this atlas")
	}
	for _, tc := range []struct {
		cell maps.Cell
		near bool
	}{
		{maps.Cell{73, 84}, true}, {maps.Cell{72, 85}, true}, {maps.Cell{71, 85}, true},
		// Close to the clerk but on the wrong side of the counter.
		{maps.Cell{72, 80}, false}, {maps.Cell{69, 83}, false}, {maps.Cell{70, 85}, false},
	} {
		f.Hero.Cell = tc.cell
		if !f.Walkable(storage.zone, tc.cell) || !Within(tc.cell, storageFoot, 3) {
			t.Fatal("invalid counter sample", tc.cell)
		}
		if NearVault(f.Atlas, f.Hero) != tc.near || (f.order("deposit").Quote != "") != tc.near {
			t.Fatal("vault and bank reach must agree", tc.cell)
		}
	}
}

func TestQuoteScope(t *testing.T) {
	f := setup(t)
	shopQuote := f.order("buy").Quote
	for _, n := range []counter{shop, storage} {
		f.Hero.Cell = n.cell
		if !n.near(f.Atlas, f.Hero) || !f.Valid(maps.Position{Map: "057", Cell: n.cell, Layer: 254}) {
			t.Fatal("unreachable", n)
		}
	}
	cmd := f.order("bank_in")
	cmd.Amount = 20
	cmd.Quote = shopQuote
	f.check(cmd, "STALE_QUOTE")
	cmd = f.order("bank_in")
	cmd.Amount = 20
	f.Assets.Version++
	f.check(cmd, "STALE_QUOTE")
	f.Assets.Version--
	f.Hero.ID = "2"
	f.check(cmd, "STALE_QUOTE")
	f.Hero.ID = "1"
	f.Hero.Cell = shop.cell
	f.check(cmd, "TOO_FAR")
	f.Hero.Cell = storage.cell
	f.Now = 180000
	f.check(cmd, "STALE_QUOTE")
	f.Now--
	f.check(cmd, "")
	if f.Hero.Gold != "980" || f.Assets.Bank != "20" {
		t.Fatal(f.Change)
	}
}

func TestBatchAndRare(t *testing.T) {
	f := setup(t)
	b := &f.Assets
	buy := f.order("buy")
	buy.Lines = []Line{{Slot: 0, Qty: 2, Price: "20"}, {Slot: 3, Qty: 1, Price: "20"}}
	buy.Price = "65"
	f.check(buy, "PRICE_CHANGED")
	buy.Lines[1].Price = "25"
	buy.Lines[1].Qty = 2
	f.check(buy, "PRICE_CHANGED")
	buy.Lines[1].Qty = 1
	f.Hero.Gold = "64"
	f.check(buy, "INSUFFICIENT_GOLD")
	f.Hero.Gold = "65"
	f.check(buy, "")
	if f.Hero.Gold != "0" || len(b.Bag) != 1 || b.Bag[0].Qty != 3 {
		t.Fatal(f.Change)
	}
	Add(b, 5917, 1)
	sell := f.order("sell")
	sell.Lines = []Line{{ID: b.Bag[0].ID, Slot: 0, Qty: 2, Price: "5"}, {ID: b.Bag[1].ID, Slot: 1, Qty: 2, Price: "55"}}
	sell.Price = "65"
	f.check(sell, "INVALID_AMOUNT")
	sell.Lines[1].Qty = 1
	f.check(sell, "CONFIRM_RARE")
	sell.Confirm = true
	f.Hero.Gold = "4294967295"
	f.check(sell, "GOLD_OVERFLOW")
	f.Hero.Gold = "0"
	f.check(sell, "")
	if f.Hero.Gold != "65" || len(b.Bag) != 1 || b.Bag[0].Qty != 1 {
		t.Fatal(f.Change)
	}
}

func TestVaultIdentity(t *testing.T) {
	f := setup(t)
	f.Hero.Cell = storage.cell
	b := &f.Assets
	Add(b, 5917, 1)
	Add(b, 357, 999)
	before := slices.Clone(b.Bag)
	for _, v := range before {
		cmd := f.order("deposit")
		cmd.Target, cmd.Amount = v.ID, 1
		f.check(cmd, "")
	}
	if b.Vault[0] != before[0] || b.Vault[1].ID == before[1].ID || b.Bag[0].Qty != 998 {
		t.Fatal(b)
	}
	for _, v := range b.Vault {
		cmd := f.order("withdraw")
		cmd.Target, cmd.Amount = v.ID, 1
		f.check(cmd, "")
	}
	f.check(Command{Action: "sort"}, "")
	if len(b.Vault) != 0 || len(b.Bag) != 2 || b.Bag[0].Qty != 999 || b.Bag[0].ID != before[1].ID || b.Bag[1].ID != before[0].ID {
		t.Fatal(b)
	}
}

func TestBankBoundsAndView(t *testing.T) {
	f := setup(t)
	f.Hero.Cell = storage.cell
	original := View(f.Atlas, f.Hero, f.Assets, f.Now)
	cmd := f.order("bank_in")
	cmd.Amount = math.MaxInt
	f.check(cmd, "INVALID_AMOUNT")
	cmd.Amount = 1001
	f.check(cmd, "INSUFFICIENT_GOLD")
	cmd.Amount = 1000
	f.check(cmd, "")
	cmd.Action = "bank_out"
	f.check(cmd, "")
	if !reflect.DeepEqual(original, View(f.Atlas, f.Hero, f.Assets, f.Now)) || f.Hero.Gold != "1000" {
		t.Fatal(f.Change)
	}
	f.Assets.Bank = "4294967295"
	cmd.Action = "bank_in"
	f.check(cmd, "GOLD_OVERFLOW")
}

func TestPublishedCatalog(t *testing.T) {
	if len(names) != len(items) {
		t.Fatal("unpublished item")
	}
	for kind, name := range names {
		if Name(kind) != name || StackLimit(kind) < 1 {
			t.Fatal(kind, name)
		}
	}
	for i, o := range offers {
		d := items[o.Kind]
		if o.Slot != i || d.Name == "" || d.Sell >= o.Price {
			t.Fatal(o)
		}
	}
	f := setup(t)
	data, err := json.Marshal(View(f.Atlas, f.Hero, f.Assets, f.Now))
	if err != nil {
		t.Fatal(err)
	}
	var view struct {
		Items map[int]struct{ Sell string }
		Shop  struct{ Lines []struct{ Price string } }
	}
	if err := json.Unmarshal(data, &view); err != nil || view.Items[5917].Sell != "55" || view.Shop.Lines[0].Price != "20" {
		t.Fatal(err, string(data))
	}
}

func TestRejectedOrders(t *testing.T) {
	f := setup(t)
	Add(&f.Assets, 357, 1)
	cmd := f.order("sell")
	cmd.Lines = []Line{{Slot: 0, ID: f.Assets.Bag[0].ID, Qty: 1, Price: "0"}}
	cmd.Price = "0"
	f.check(cmd, "NOT_FOR_SALE")
	cmd.Lines[0].Slot = 1
	f.check(cmd, "INVALID_TARGET")
	cmd = f.order("buy")
	cmd.Lines = []Line{{Slot: 0, Qty: 1, Price: "20"}, {Slot: 0, Qty: 1, Price: "20"}}
	cmd.Price = "40"
	f.check(cmd, "INVALID_SLOT")
	cmd.Lines[1].Slot = 2
	cmd.Lines[1].Qty = math.MaxInt
	f.check(cmd, "INVALID_AMOUNT")
	cmd.NPC = "84"
	f.check(cmd, "INVALID_TARGET")
	cmd.NPC = "57"
	cmd.Quote += "a"
	f.check(cmd, "STALE_QUOTE")
}

func TestPetOffers(t *testing.T) {
	f := setup(t)
	order := f.order("buy")
	order.Price = "320"
	order.Lines = []Line{{Slot: 4, Qty: 2, Price: "60"}, {Slot: 5, Qty: 2, Price: "100"}}
	f.check(order, "")
	bag := f.Assets.Bag
	if f.Hero.Gold != "680" || len(bag) != 3 || bag[0].Kind != 434 || bag[0].Qty != 2 || bag[1].Kind != 1330 || bag[2].Kind != 1330 || bag[1].ID == bag[2].ID {
		t.Fatal(f.Change)
	}
	f.check(Command{Action: "equip", Target: bag[1].ID}, "INVALID_TARGET")
	f.check(Command{Action: "use", Target: bag[0].ID}, "INVALID_TARGET")
}

func TestRoadsideShopsAndQuestStacks(t *testing.T) {
	f := setup(t)
	for _, k := range []int{178, 179, 180, 4417, 4418} {
		limit := 1
		if k == 4418 {
			limit = 10
		}
		if StackLimit(k) != limit || items[k].Sell != 0 || !Add(&f.Assets, k, limit+1) {
			t.Fatal(k)
		}
	}
	if len(f.Assets.Bag) != 10 {
		t.Fatal(f.Assets)
	}
	home := f.order("buy")
	for _, place := range []struct {
		zone, id string
		layer    int
		cell     maps.Cell
	}{
		{"059", "58", 102, maps.Cell{74, 229}}, {"063", "60", 104, maps.Cell{44, 191}},
	} {
		f.Hero.Map, f.Hero.Cell, f.Hero.EntryLayer = place.zone, place.cell, place.layer
		order := f.order("buy")
		if order.NPC != place.id || order.Quote == "" || f.order("deposit").Quote != "" {
			t.Fatal(place)
		}
		f.check(home, "INVALID_TARGET")
		home.NPC = place.id
		f.check(home, "STALE_QUOTE")
		order.Price = "20"
		order.Lines = []Line{{Slot: 0, Price: "20", Qty: 1}}
		f.check(order, "")
	}
	if f.Hero.Gold != "960" {
		t.Fatal(f.Hero.Gold)
	}
}

func TestUpgradedOrdinarySale(t *testing.T) {
	f := setup(t)
	f.Assets.Bag = []store.Item{{ID: "hat", Kind: 201, Upgrade: 10, Qty: 1}}
	cmd := f.order("sell")
	cmd.Lines = []Line{{ID: "hat", Qty: 1, Price: "10"}}
	cmd.Price = "10"
	if items[201].Rare || !visibleItems(f.Assets)[5407].BoundNoSale {
		t.Fatal("sale fixture")
	}
	f.check(cmd, "CONFIRM_RARE")
	cmd.Confirm = true
	f.check(cmd, "")
	if f.Hero.Gold != "1010" || len(f.Assets.Bag) > 0 {
		t.Fatal("sale receipt")
	}
}
