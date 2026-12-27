package economy

import (
	"math"
	"testing"

	"lrmm/internal/store"
)

func TestBoundStacksAndEquipment(t *testing.T) {
	f := setup(t)
	a := &f.Assets
	f.check(Command{Action: "grant", Target: "supplies"}, "")
	f.check(Command{Action: "grant", Target: "equipment"}, "")
	for _, v := range a.Bag {
		if !v.Bound {
			t.Fatal("unbound starter", v)
		}
	}
	potion, weapon := a.Bag[0], a.Bag[3]
	f.check(Command{Action: "equip", Target: weapon.ID}, "")
	if !a.Gear["weapon"].Bound {
		t.Fatal(a.Gear)
	}
	f.check(Command{Action: "unequip", Target: weapon.ID}, "")
	if a.Bag[byID(a.Bag, weapon.ID)] != weapon {
		t.Fatal("starter changed on unequip")
	}
	if !Add(a, 8344, 7) {
		t.Fatal("free potion")
	}
	free := a.Bag[len(a.Bag)-1]
	if free.Bound || free.Qty != 7 {
		t.Fatal("automatic merge across binding", a.Bag)
	}
	f.check(Command{Action: "split", Target: potion.ID, Slot: 79, Amount: 3}, "")
	split := a.Bag[bySlot(a.Bag, 79)]
	if !split.Bound || split.ID == potion.ID {
		t.Fatal(split)
	}
	f.check(Command{Action: "merge", Target: split.ID, Slot: free.Slot}, "BOUND_MISMATCH")
	f.check(Command{Action: "merge", Target: free.ID, Slot: split.Slot}, "BOUND_MISMATCH")
	f.Hero.Cell = storage.cell
	for _, v := range []store.Item{free, split} {
		cmd := f.order("deposit")
		cmd.Target, cmd.Amount = v.ID, 2
		f.check(cmd, "")
	}
	if len(a.Vault) != 2 || a.Vault[0].Bound || !a.Vault[1].Bound {
		t.Fatal(a.Vault)
	}
	for len(a.Vault) > 0 {
		cmd := f.order("withdraw")
		cmd.Target, cmd.Amount = a.Vault[0].ID, 2
		f.check(cmd, "")
	}
	f.check(Command{Action: "sort"}, "")
	if len(a.Bag) != 6 || a.Bag[byID(a.Bag, potion.ID)] != (store.Item{ID: potion.ID, Kind: 8344, Slot: 3, Qty: 10, Bound: true}) || a.Bag[byID(a.Bag, free.ID)].Qty != 7 {
		t.Fatal(a.Bag)
	}
}

func TestShopFundingAndResale(t *testing.T) {
	f := setup(t)
	a := &f.Assets
	a.BoundGold = 960
	buy := f.order("buy")
	buy.Lines = []Line{{Slot: 0, Qty: 2, Price: "20"}}
	buy.Price = "40"
	f.check(buy, "")
	if a.Bag[0].Bound || a.BoundGold != 960 || f.Hero.Gold != "960" {
		t.Fatal(f.Change)
	}
	f.check(buy, "")
	if !a.Bag[1].Bound || a.BoundGold != 920 || f.Hero.Gold != "920" {
		t.Fatal(f.Change)
	}
	sell := f.order("sell")
	sell.Price = "15"
	sell.Lines = []Line{{ID: a.Bag[0].ID, Slot: 0, Qty: 1, Price: "5"}, {ID: a.Bag[1].ID, Slot: 1, Qty: 2, Price: "5"}}
	f.check(sell, "")
	if a.BoundGold != 930 || f.Hero.Gold != "935" {
		t.Fatal("mixed sale changed proceeds", f.Change)
	}
	f.check(buy, "")
	if a.BoundGold != 890 || f.Hero.Gold != "895" || len(a.Bag) != 2 || !a.Bag[1].Bound {
		t.Fatal("resale laundered starter", f.Change)
	}
	f = setup(t)
	f.Hero.Gold = "80"
	f.Assets.BoundGold = 30
	buy = f.order("buy")
	buy.Price = "80"
	buy.Lines = []Line{{Slot: 0, Qty: 1, Price: "20"}, {Slot: 4, Qty: 1, Price: "60"}}
	f.check(buy, "")
	if f.Hero.Gold != "0" || f.Assets.BoundGold != 0 || !f.Assets.Bag[0].Bound || !f.Assets.Bag[1].Bound {
		t.Fatal("partial batch binding", f.Change)
	}
}

func TestBankAndBindingLimits(t *testing.T) {
	f := setup(t)
	f.Hero.Cell = storage.cell
	f.Assets.BoundGold = 600
	for _, step := range []struct {
		action               string
		amount, wallet, bank int
	}{
		{"bank_in", 700, 0, 600}, {"bank_out", 300, 300, 300}, {"bank_out", 400, 600, 0},
	} {
		cmd := f.order(step.action)
		cmd.Amount = step.amount
		f.check(cmd, "")
		if f.Assets.BoundGold != step.wallet || f.Assets.BoundBank != step.bank {
			t.Fatal(f.Change)
		}
	}
	for _, cost := range []int{-1, math.MaxInt} {
		if _, code := Spend(&f.Change, cost); code == "" || f.Assets.BoundGold != 600 || f.Hero.Gold != "1000" {
			t.Fatal(cost, f.Change)
		}
	}
	f.Assets.BoundGold = 1001
	if _, code := Spend(&f.Change, 1); code != "INVALID_AMOUNT" || f.Hero.Gold != "1000" {
		t.Fatal(code, f.Change)
	}
}

func TestDropBinding(t *testing.T) {
	var a store.Assets
	for _, kind := range []int{178, 179, 180, 354, 355, 356, 357, 4417, 4418, 5917} {
		if !Add(&a, kind, 1) || a.Bag[len(a.Bag)-1].Bound != (kind != 5917) {
			t.Fatal(kind, a.Bag)
		}
	}
}
