package economy

import (
	"encoding/json"
	"maps"
	"slices"
	"testing"

	"lrmm/content"
	"lrmm/internal/store"
)

func TestReplacementProjectionMatchesEquipping(t *testing.T) {
	for _, part := range []string{"helmet", "ring", "bracelet"} {
		t.Run(part, func(t *testing.T) {
			f := setup(t)
			f.Hero.Level = 150
			for _, id := range []int{8949, 8952, 8953} {
				if !Add(&f.Assets, id, 1) {
					t.Fatal(id)
				}
				f.check(Command{Action: "equip", Target: f.Assets.Bag[0].ID}, "")
			}
			for _, k := range slices.Sorted(maps.Keys(content.Gear)) {
				g := content.Gear[k]
				if g.Part != part || g.Set == "dragon" || !canWear(f.Hero, k) {
					continue
				}
				if !Add(&f.Assets, k, 1) {
					t.Fatal(k)
				}
				if _, ok := f.Assets.Gear[part]; !ok {
					f.check(Command{Action: "equip", Target: f.Assets.Bag[0].ID}, "")
				}
				if len(f.Assets.Bag) == 2 {
					break
				}
			}
			if len(f.Assets.Bag) != 2 {
				t.Fatal("missing candidates")
			}
			f.Assets.Bag[0].Upgrade = 5
			before, _ := json.Marshal(f.Assets)
			next := View(f.Atlas, f.Hero, f.Assets, f.Now)["replacements"].(map[string]replacement)
			after, _ := json.Marshal(f.Assets)
			if string(before) != string(after) || len(next) != 2 {
				t.Fatal("mutated assets or lost option")
			}
			id := f.Assets.Bag[0].ID
			f.check(Command{Action: "equip", Target: id}, "")
			got, sets := outfit(f.Hero, f.Assets)
			s := got.Stats
			if next[id] != (replacement{s.Str, s.Dex, s.Aim, s.Luck}) || part == "helmet" && len(sets) > 0 {
				t.Fatal(next[id], s, sets)
			}
		})
	}
}

func TestReplacementUnavailable(t *testing.T) {
	f := setup(t)
	f.Hero.Level = 0
	f.Assets.Bag = []store.Item{{Kind: 230, ID: "low", Qty: 1}}
	f.Assets.Gear = map[string]store.Item{"helmet": {Kind: 230, ID: "worn", Qty: 1, Slot: -1}}
	if View(f.Atlas, f.Hero, f.Assets, f.Now)["replacements"] != nil {
		t.Fatal("underlevel")
	}
	f.Hero.Level = 150
	f.Assets.Gear = nil
	if View(f.Atlas, f.Hero, f.Assets, f.Now)["replacements"] != nil {
		t.Fatal("no worn gear")
	}
}
