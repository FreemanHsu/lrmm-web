package economy

import (
	"lrmm/internal/store"
	"testing"
)

func TestPassOnlyStartsOnPickup(t *testing.T) {
	f := setup(t)
	a := &f.Assets
	if Add(a, store.PassKind, 1) || AddBound(a, store.PassKind, 1) || AddPass(a, 1<<53) || !AddPass(a, f.Now) {
		t.Fatal("pass acquisition", a.Bag)
	}
	ticket := a.Bag[0]
	if ticket.Kind != 8178 || !ticket.Bound || ticket.ID == "" || ticket.Qty != 1 || ticket.ExpiresAt != f.Now+86400000 ||
		AddPass(a, ticket.ExpiresAt-1) {
		t.Fatal(ticket)
	}
	a.Bag, a.Vault = nil, a.Bag
	if AddPass(a, ticket.ExpiresAt-1) || !AddPass(a, ticket.ExpiresAt) || a.Vault[0] != ticket ||
		a.Bag[0].ID == ticket.ID || a.Bag[0].ExpiresAt != ticket.ExpiresAt+86400000 || !store.CompatibleInventory(*a) {
		t.Fatal("stored and new pass lifetimes differ", *a)
	}
}

func TestRegionalMaterialAndNecklaceDefinitions(t *testing.T) {
	f := setup(t)
	for _, k := range []int{358, 359, 360, 362} {
		if !Add(&f.Assets, k, 1) {
			t.Fatal(k)
		}
		item := f.Assets.Bag[len(f.Assets.Bag)-1]
		if !item.Bound || !items[k].NoTrade || items[k].Sell != 0 || StackLimit(k) != 999 {
			t.Fatal(k, item)
		}
	}
	for _, x := range []struct{ kind, level, aim, sell int }{{5910, 5, 6, 16}, {5921, 10, 8, 25}} {
		d := items[x.kind]
		if d.Part != "necklace" || d.Limit != 1 || d.Level != x.level || d.Sell != x.sell || d.Stats == nil || d.Stats[2] != x.aim {
			t.Fatal(x, d)
		}
		if !Add(&f.Assets, x.kind, 1) {
			t.Fatal(x)
		}
		item := f.Assets.Bag[len(f.Assets.Bag)-1]
		cmd := Command{Action: "equip", Target: item.ID}
		f.Hero.Level = x.level - 1
		f.check(cmd, "LEVEL_LOW")
		f.Hero.Level = x.level
		f.check(cmd, "")
		if Effective(f.Hero, f.Assets).Stats.Aim-f.Hero.Stats.Aim != x.aim || !store.CompatibleInventory(f.Assets) {
			t.Fatal("necklace bonus", x)
		}
		p := enhancement(item)
		if p.Code != "" || p.Next != 1 || p.Stats[2] != x.aim+1 {
			t.Fatal(p)
		}
	}
}
