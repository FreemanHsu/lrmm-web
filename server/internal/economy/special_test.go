package economy

import (
	"slices"
	"testing"

	"lrmm/internal/maps"
	"lrmm/internal/store"
)

func TestReturnScrollTargetConfirmationAndLegacyPolicy(t *testing.T) {
	f := setup(t)
	f.check(Command{Action: "grant", Target: "supplies"}, "")
	f.check(Command{Action: "grant", Target: "expedition"}, "")
	old := Command{Action: "use", Target: f.Assets.Bag[2].ID, Confirm: true}
	event := Command{Action: "use", Target: f.Assets.Bag[4].ID}
	before := f.Hero
	f.check(old, "ALREADY_HOME")
	f.check(event, "CONFIRM_RETURN")
	event.Confirm = true
	f.check(event, "")
	expected := before
	expected.Cell, expected.EntryLayer, expected.PositionRevision = maps.Cell{91, 110}, 254, before.PositionRevision+1
	if f.Hero != expected || f.Assets.Bag[4].Qty != 98 || !f.Assets.Bag[4].Bound || f.Assets.Bag[2].Qty != 1 {
		t.Fatal(f.Change)
	}
	f.check(event, "ALREADY_HOME")
	event.Confirm = false
	f.check(event, "ALREADY_HOME")
	f.Hero.Map, f.Hero.Cell, f.Hero.EntryLayer = "003", maps.Cell{23, 178}, 103
	f.check(event, "CONFIRM_RETURN")
	f.check(Command{Action: "split", Target: event.Target, Amount: 7, Slot: 75}, "")
	split := f.Assets.Bag[len(f.Assets.Bag)-1]
	event.Target, event.Confirm = split.ID, true
	f.check(event, "")
	expected.PositionRevision++
	if f.Hero != expected || f.Assets.Bag[4].Qty != 91 || f.Assets.Bag[6].Qty != 6 || !f.Assets.Bag[6].Bound {
		t.Fatal(f.Change)
	}
	f.Hero.Map, f.Hero.Cell, f.Hero.EntryLayer = "003", maps.Cell{23, 178}, 103
	old.Confirm = false
	f.check(old, "")
	expected.PositionRevision++
	if f.Hero != expected || byID(f.Assets.Bag, old.Target) >= 0 {
		t.Fatal(f.Change)
	}
}

func TestDyeChangesOnlyHeadAndConsumesSelectedBottle(t *testing.T) {
	f := setup(t)
	for _, tmpl := range store.Templates() {
		f.Hero.Template, f.Hero.Type, f.Hero.Head, f.Hero.Stats = tmpl.ID, tmpl.Type, tmpl.Head, tmpl.Stats
		for _, test := range []struct{ kind, color int }{{806, 8569}, {807, 23017}, {808, 22176}} {
			if !Add(&f.Assets, test.kind, 1) || !AddBound(&f.Assets, test.kind, 1) {
				t.Fatal("setup")
			}
			before := f.Hero
			keep := f.Assets.Bag[0]
			dye := Command{Action: "use", Target: f.Assets.Bag[1].ID}
			f.check(dye, "CONFIRM_DYE")
			dye.Confirm = true
			f.check(dye, "")
			before.Head = test.color
			if f.Hero != before || !slices.Equal(f.Assets.Bag, []store.Item{keep}) {
				t.Fatal(tmpl, f.Change)
			}
			f.check(dye, "INVALID_TARGET")
			dye.Target = keep.ID
			dye.Confirm = false
			f.check(dye, "CONFIRM_DYE")
			dye.Confirm = true
			f.check(dye, "")
			if f.Hero != before || len(f.Assets.Bag) != 0 {
				t.Fatal("same color", tmpl, f.Change)
			}
		}
	}
}

func TestPassKeepsIdentityAcrossStorageSortingAndCleanup(t *testing.T) {
	f := setup(t)
	if !AddPass(&f.Assets, f.Now) || !Add(&f.Assets, 170, 1) {
		t.Fatal("setup")
	}
	pass, ring := f.Assets.Bag[0], f.Assets.Bag[1]
	cleanup := Command{Action: "expire_item", Target: pass.ID, Confirm: true}
	f.check(cleanup, "NOT_EXPIRED")
	f.check(Command{Action: "expire_item", Target: ring.ID, Confirm: true}, "INVALID_TARGET")
	f.check(Command{Action: "expire_item", Target: "unknown", Confirm: true}, "INVALID_TARGET")
	f.check(Command{Action: "use", Target: pass.ID, Confirm: true}, "INVALID_TARGET")
	f.check(Command{Action: "split", Target: pass.ID, Slot: 70, Amount: 1}, "INVALID_AMOUNT")
	f.check(Command{Action: "sort"}, "")
	pass.Slot = 1
	if f.Assets.Bag[1] != pass {
		t.Fatal(f.Assets.Bag)
	}
	f.Hero.Cell = storage.cell
	move := func(action string) {
		c := f.order(action)
		c.Target, c.Amount = pass.ID, 1
		f.check(c, "")
	}
	move("deposit")
	pass.Slot = 0
	f.Now = pass.ExpiresAt - 1
	if !slices.Equal(f.Assets.Vault, []store.Item{pass}) || AddPass(&f.Assets, f.Now) {
		t.Fatal(f.Assets)
	}
	f.check(cleanup, "NOT_EXPIRED")
	move("withdraw")
	pass.Slot = 1
	if f.Assets.Bag[1] != pass {
		t.Fatal(f.Assets.Bag)
	}
	move("deposit")
	pass.Slot = 0
	f.Now++
	if !store.CompatibleInventory(f.Assets) || store.HasValidPass(f.Assets, f.Now) || !AddPass(&f.Assets, f.Now) {
		t.Fatal(f.Assets)
	}
	current := f.Assets.Bag[1]
	if current.ID == pass.ID || current.ExpiresAt != pass.ExpiresAt+86400000 {
		t.Fatal(current)
	}
	f.Hero.Cell = maps.Cell{72, 80}
	f.check(cleanup, "TOO_FAR")
	f.Hero.Cell = storage.cell
	cleanup.Confirm = false
	f.check(cleanup, "CONFIRM_EXPIRE")
	cleanup.Confirm = true
	f.check(cleanup, "")
	if len(f.Assets.Vault) != 0 || len(f.Assets.Bag) != 2 || f.Assets.Bag[1] != current {
		t.Fatal(f.Assets)
	}
	f.check(cleanup, "INVALID_TARGET")
	cleanup.Target = current.ID
	f.check(cleanup, "NOT_EXPIRED")
	f.Now = current.ExpiresAt
	f.Hero.Map = "006"
	cleanup.Confirm = false
	f.check(cleanup, "CONFIRM_EXPIRE")
	cleanup.Confirm = true
	f.check(cleanup, "")
	if len(f.Assets.Bag) != 1 || f.Assets.Bag[0].ID != ring.ID || store.HasValidPass(f.Assets, f.Now) {
		t.Fatal(f.Change)
	}
}

func TestRestrictedItemsNeverSellOrActAsHeroConsumables(t *testing.T) {
	f := setup(t)
	for _, kind := range []int{358, 359, 360, 362, 3704, 3705, 3316, 8115, 8593, 170, 806, 807, 808, 8178} {
		f.Assets = store.Assets{}
		if kind == 8178 {
			if !AddPass(&f.Assets, f.Now) {
				t.Fatal(kind)
			}
			f.Now = f.Assets.Bag[0].ExpiresAt
		} else if !Add(&f.Assets, kind, 1) {
			t.Fatal(kind)
		}
		item := f.Assets.Bag[0]
		sell := f.order("sell")
		sell.Price, sell.Confirm = "0", true
		sell.Lines = []Line{{ID: item.ID, Slot: item.Slot, Qty: 1, Price: "0"}}
		f.check(sell, "NOT_FOR_SALE")
		if !items[kind].Usable {
			f.check(Command{Action: "use", Target: item.ID, Confirm: true}, "INVALID_TARGET")
		}
	}
}
