package economy

import (
	"lrmm/internal/store"
	"strconv"
	"testing"
)

func TestRecoveryFlows(t *testing.T) {
	f := setup(t)
	f.Hero.Gold = "0"
	f.Assets.Bag = []store.Item{{ID: "assist", Kind: 376, Qty: 1, Bound: true}}
	cmd := f.order("sell")
	cmd.Lines = []Line{{ID: "assist", Slot: 0, Qty: 1, Price: "1"}}
	cmd.Price = "1"
	f.check(cmd, "NOT_FOR_SALE")
	f.Assets.Bag = nil
	for i := range 100 {
		for _, k := range []int{6300, 6301} {
			if !Add(&f.Assets, k, 1) {
				t.Fatal(i)
			}
			x := f.Assets.Bag[0]
			cmd = f.order("sell")
			cmd.Price = strconv.Itoa(items[k].Sell)
			cmd.Lines = []Line{{ID: x.ID, Qty: 1, Slot: x.Slot, Price: cmd.Price}}
			if items[k].Rare {
				f.check(cmd, "CONFIRM_RARE")
			}
			cmd.Confirm = true
			f.check(cmd, "")
		}
	}
	if f.Hero.Gold != "106200" || len(f.Assets.Bag) != 0 {
		t.Fatal(f.Hero.Gold)
	}
}
