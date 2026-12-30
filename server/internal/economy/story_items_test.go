package economy

import (
	"testing"

	"lrmm/internal/store"
)

func TestStoryItemsArePersonal(t *testing.T) {
	want := map[int]int{361: 1, 363: 1, 364: 1, 365: 1, 366: 1, 367: 1, 875: 1, 876: 1,
		4410: 6, 4411: 2, 4419: 100, 4420: 100, 4421: 10, 4422: 1, 4423: 1, 4435: 1, 4436: 1}
	for k := 1; k < 10000; k++ {
		if store.StoryItem(k) != (want[k] != 0) {
			t.Fatal("item set", k)
		}
	}
	for kind, limit := range want {
		d := items[kind]
		if d.Name == "" || d.Name != Name(kind) || d.Usable || d.Sell != 0 || !d.NoTrade || d.Part != "" || d.Limit != limit {
			t.Fatal(kind, d)
		}
		var a store.Assets
		if !Add(&a, kind, limit) || len(a.Bag) != 1 || !a.Bag[0].Bound || a.Bag[0].Qty != limit {
			t.Fatal(kind, a.Bag)
		}
		x := a.Bag[0]
		x.Bound = false
		if store.TradeableItem(x) {
			t.Fatal("unbound import traded", kind)
		}
		for _, line := range offers {
			if line.Kind == kind {
				t.Fatal("story item on old shelf", kind)
			}
		}
	}
}
