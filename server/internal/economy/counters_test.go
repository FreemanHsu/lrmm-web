package economy

import (
	"bytes"
	"encoding/json"
	"strconv"
	"testing"

	"lrmm/internal/maps"
	"lrmm/internal/store"
	"lrmm/internal/tuning"
)

func (f *fixture) counterStand(target string) maps.TownNPC {
	f.Helper()
	n, ok := maps.Town(target)
	if !ok {
		f.Fatal("unknown counter", target)
	}
	for layer := range 256 {
		if f.Valid(maps.Position{Map: n.Map, Cell: n.Stand, Layer: layer}) {
			f.Hero.Map, f.Hero.Cell, f.Hero.EntryLayer = n.Map, n.Stand, layer
			return n
		}
	}
	f.Fatal("no service tile", target)
	return n
}

func (f *fixture) townOrder(target, action string, rev int64) Command {
	f.Helper()
	e := ViewAt(f.Atlas, f.Hero, f.Assets, f.Now, target, CounterBranch(action), rev)
	q, ok := e["counter"].(map[string]any)
	if !ok || q["near"] != true || q["revision"] != rev || q["npc"] != target || q["quote"] == "" {
		f.Fatal("no order at", target, action)
	}
	return Command{Action: action, NPC: target, Quote: q["quote"].(string), ContactRevision: rev}
}

func TestTownEveryMerchantSlotAndRate(t *testing.T) {
	f := setup(t)
	stock, _ := json.Marshal(maps.Towns())
	defs, _ := json.Marshal(standardItems)
	v := tuning.Current()
	t.Cleanup(func() {
		if err := tuning.Apply(v); err != nil {
			t.Fatal(err)
		}
	})
	for _, rate := range []int{80, 100, 137, 300} {
		adjusted := v
		adjusted.MarketPercent = rate
		if err := tuning.Apply(adjusted); err != nil {
			t.Fatal(err)
		}
		var merchants, stocked, sold, blocked, local int
		for _, n := range maps.Towns() {
			if !n.Allows("buy") {
				continue
			}
			merchants++
			f.counterStand(n.Target)
			f.Hero.Gold = "1000000"
			f.Assets = store.Assets{Version: 12}
			e := ViewAt(f.Atlas, f.Hero, f.Assets, f.Now, n.Target, "buy", 9)
			q := e["counter"].(map[string]any)
			rows := q["lines"].([]offer)
			if rows == nil || q["near"] != true || q["npc"] != n.Target || q["revision"] != int64(9) || (len(rows) == 0) != (q["quote"] == "") {
				t.Fatal(n.Target, q)
			}
			if len(rows) > 0 {
				stocked++
			}
			j := 0
			base := f.Change
			for _, line := range n.Lines {
				f.Change = base
				price := (line.Price*rate + 99) / 100
				amount := strconv.Itoa(price)
				cmd := Command{Action: "buy", NPC: n.Target, Quote: q["quote"].(string), ContactRevision: 9, Price: amount, Lines: []Line{{Slot: line.Slot, Kind: line.Kind, Qty: 1, Price: amount}}}
				if line.Price == 0 {
					want := "INVALID_SLOT"
					if len(rows) == 0 {
						want = "STALE_QUOTE"
					}
					f.check(cmd, want)
					blocked++
					continue
				}
				if j >= len(rows) || rows[j] != (offer{line.Slot, line.Kind, price}) {
					t.Fatal("lost original position or price", n.Target, rate, line)
				}
				j++
				d := e["items"].(map[int]definition)[line.Kind]
				if d.Limit < 1 || d.Name == "" || d.Sell >= price || !SoldHere(line.Kind) {
					t.Fatal("missing or unsafe pre-purchase definition", n.Target, line)
				}
				cmd.Lines[0].Qty = d.Limit + 1
				f.check(cmd, "INVALID_AMOUNT")
				cmd.Lines[0].Qty = 1
				f.check(cmd, "")
				if f.Hero.Gold != strconv.Itoa(1000000-price) || len(f.Assets.Bag) != 1 || f.Assets.Bag[0].Kind != line.Kind || f.Assets.Bag[0].Qty != 1 || f.Assets.Bag[0].Bound {
					t.Fatal("purchase did not match", n.Target, rate, line)
				}
				if line.Local {
					local++
				} else {
					sold++
				}
			}
			if j != len(rows) {
				t.Fatal("extra row", n.Target, j, len(rows))
			}
		}
		if merchants != 42 || stocked != 34 || sold != 284 || blocked != 1246 || local != 9 {
			t.Fatal(rate, merchants, stocked, sold, blocked, local)
		}
	}
	after, _ := json.Marshal(maps.Towns())
	projected, _ := json.Marshal(standardItems)
	if !bytes.Equal(stock, after) || !bytes.Equal(defs, projected) {
		t.Fatal("a quote changed shared definitions")
	}
}

func TestTownQuoteScopeAndOriginalSlot(t *testing.T) {
	f := setup(t)
	// This single reachable tile lies in the three original service areas.
	f.Hero.Cell = maps.Cell{97, 104}
	cmd := f.townOrder("merchant:90", "buy", 7)
	cmd.Price = "35"
	cmd.Lines = []Line{{Slot: 5, Kind: 4368, Qty: 1, Price: "35"}}
	for _, bad := range []Line{
		{Slot: 0, Kind: 4368, Qty: 1, Price: "35"},
		{Slot: 0, Kind: 170, Qty: 1, Price: "0"},
		{Slot: 5, Qty: 1, Price: "35"},
		{Slot: 5, Kind: 4376, Qty: 1, Price: "35"},
		{Slot: 5, Kind: 4368, ID: "extra", Qty: 1, Price: "35"},
	} {
		invalid := cmd
		invalid.Lines = []Line{bad}
		f.check(invalid, "INVALID_SLOT")
	}
	for _, alias := range []string{"merchant:57", "57"} {
		bad := cmd
		bad.NPC = alias
		f.check(bad, "STALE_QUOTE")
	}
	bad := cmd
	bad.NPC = "merchant:090"
	f.check(bad, "INVALID_TARGET")
	bad = cmd
	bad.ContactRevision++
	f.check(bad, "STALE_QUOTE")
	bad.ContactRevision = 0
	f.check(bad, "INVALID_TARGET")
	bad = cmd
	bad.Action = "sell"
	f.check(bad, "STALE_QUOTE")
	bad = cmd
	bad.Price = "034"
	f.check(bad, "PRICE_CHANGED")
	bad = cmd
	bad.Lines = append(bad.Lines, bad.Lines[0])
	f.check(bad, "INVALID_SLOT")
	bad = f.order("buy")
	bad.Lines = []Line{{Slot: 0, Qty: 1, Price: "20", Kind: 8344}}
	bad.Price = "20"
	f.check(bad, "INVALID_SLOT")
	f.Hero.ID = "other"
	f.check(cmd, "STALE_QUOTE")
	f.Hero.ID = "1"
	f.Assets.Version++
	f.check(cmd, "STALE_QUOTE")
	f.Assets.Version--
	v := tuning.Current()
	changed := v
	changed.MarketPercent = 120
	if err := tuning.Apply(changed); err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { tuning.Apply(v) })
	f.check(cmd, "STALE_QUOTE")
	if err := tuning.Apply(v); err != nil {
		t.Fatal(err)
	}
	f.Hero.Cell = maps.Cell{91, 110}
	f.check(cmd, "TOO_FAR")
	q := ViewAt(f.Atlas, f.Hero, f.Assets, f.Now, cmd.NPC, "buy", cmd.ContactRevision)["counter"].(map[string]any)
	if q["near"] != false || q["quote"] != "" || len(q["lines"].([]offer)) != 14 {
		t.Fatal("remote authority", q)
	}
	f.Hero.Cell = maps.Cell{97, 104}
	f.Now = q["expires"].(int64)
	f.check(cmd, "STALE_QUOTE")
	cmd = f.townOrder("merchant:90", "buy", 8)
	cmd.Price = "200"
	cmd.Lines = []Line{{Slot: 32, Kind: 806, Qty: 1, Price: "100"}, {Slot: 35, Kind: 806, Qty: 1, Price: "100"}}
	f.check(cmd, "")
	if len(f.Assets.Bag) != 2 || f.Assets.Bag[0].Kind != 806 || f.Assets.Bag[1].Kind != 806 || f.Hero.Gold != "800" {
		t.Fatal("distinct original slots collapsed")
	}
}

func TestTownFreeOnlyMixedCartAndFullBag(t *testing.T) {
	f := setup(t)
	f.counterStand("merchant:58")
	cmd := f.townOrder("merchant:58", "buy", 91)
	cmd.Price = "125"
	cmd.Lines = []Line{{Slot: 3, Kind: 806, Qty: 1, Price: "100"}, {Slot: 24, Kind: 5415, Qty: 1, Price: "25"}}
	f.Assets.BoundGold = 876
	f.check(cmd, "INSUFFICIENT_GOLD")
	f.Assets.BoundGold = 875
	for range 79 {
		if !Add(&f.Assets, 5917, 1) {
			t.Fatal("fill")
		}
	}
	f.check(cmd, "FULL")
	f.Assets.Bag = nil
	f.check(cmd, "")
	if f.Hero.Gold != "875" || f.Assets.BoundGold != 875 || len(f.Assets.Bag) != 2 || f.Assets.Bag[0].Bound || f.Assets.Bag[1].Bound || f.Assets.Bag[1].Kind != 5415 {
		t.Fatal("free currency did not cover the entire cart")
	}
	f.Assets.Version++
	cmd = f.townOrder("merchant:58", "buy", 91)
	cmd.Price = "100"
	cmd.Lines = []Line{{Slot: 3, Kind: 806, Qty: 1, Price: "100"}}
	f.check(cmd, "")
	if f.Hero.Gold != "775" || f.Assets.BoundGold != 775 || !f.Assets.Bag[2].Bound {
		t.Fatal("other purchases lost binding")
	}
}

func TestTownResaleIsIndependentOfStock(t *testing.T) {
	f := setup(t)
	var allowed, blocked int
	for _, n := range maps.Towns() {
		if !n.Allows("buy") {
			continue
		}
		f.counterStand(n.Target)
		f.Hero.Gold = "0"
		f.Assets = store.Assets{}
		if !Add(&f.Assets, 8344, 2) {
			t.Fatal("supply")
		}
		x := f.Assets.Bag[0]
		line := Line{ID: x.ID, Slot: x.Slot, Qty: 1, Price: "5"}
		if !n.Allows("sell") {
			if n.ID != 62 && n.ID != 68 {
				t.Fatal(n.Target)
			}
			if v := ViewAt(f.Atlas, f.Hero, f.Assets, f.Now, n.Target, "sell", 1); v["counter"] != nil {
				t.Fatal("unexpected resale", n.Target)
			}
			cmd := f.townOrder(n.Target, "buy", 1)
			cmd.Action, cmd.Price, cmd.Lines = "sell", "5", []Line{line}
			f.check(cmd, "INVALID_TARGET")
			blocked++
			continue
		}
		cmd := f.townOrder(n.Target, "sell", 1)
		cmd.Price, cmd.Lines = "5", []Line{line}
		cmd.Lines[0].Kind = x.Kind
		f.check(cmd, "INVALID_SLOT")
		cmd.Lines[0].Kind = 0
		f.check(cmd, "")
		if f.Hero.Gold != "5" || f.Assets.Bag[0].Qty != 1 {
			t.Fatal(n.Target, "resale")
		}
		allowed++
	}
	if allowed != 40 || blocked != 2 {
		t.Fatal(allowed, blocked)
	}
}
