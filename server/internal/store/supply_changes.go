package store

import (
	"maps"
	"slices"

	world "lrmm/internal/maps"
)

// Resolve a single dose from durable instances instead of trusting a request
// field. A change to another stack, another slot or the vault invalidates it.
func consumedItem(before, after []Item) (Item, bool) {
	for i, x := range before {
		if i < len(after) && x == after[i] {
			continue
		}
		if x.Qty == 1 {
			return x, slices.Equal(before[i+1:], after[i:])
		}
		reduced := x
		reduced.Qty--
		return x, i < len(after) && reduced == after[i] && slices.Equal(before[i+1:], after[i+1:])
	}
	return Item{}, false
}

func validSupplies(old Assets, head int, c Change) bool {
	a := c.Assets
	if (c.Reason == "pet_scroll") != (c.ScrollTarget != "") || !validPassChange(old, c) || !validExpeditionGrant(old, c) {
		return false
	}
	wantHead, ready := head, old.MedicineReady
	switch c.Reason {
	case "use", "pet_hp", "pet_mp", "pet_scroll":
		x, ok := consumedItem(old.Bag, a.Bag)
		if !ok || !slices.Equal(old.Vault, a.Vault) {
			return false
		}
		switch {
		case DyeColor(x.Kind) > 0:
			if c.Reason != "use" {
				return false
			}
			wantHead = DyeColor(x.Kind)
		case x.Kind == 8115 || x.Kind == 434:
			if c.Reason != "pet_scroll" || !validScroll(old.Pets, a.Pets, c.ScrollTarget, x) {
				return false
			}
		case x.Kind == 431 || x.Kind == 8593:
			want := world.Home("")
			if x.Kind == 8593 {
				want = world.Home(old.Home)
			}
			if c.Reason != "use" || want.Map == "" || c.Hero.Map != want.Map || c.Hero.EntryLayer != want.Layer || c.Hero.Cell != want.Cell {
				return false
			}
		case x.Kind == 8344 || x.Kind == 8345 || x.Kind == 4338 || x.Kind == 4339:
			if c.Reason != "use" && !(c.Reason == "pet_hp" && x.Kind == 8344 || c.Reason == "pet_mp" && x.Kind == 8345) {
				return false
			}
		default:
			m, found := MedicineFor(x.Kind)
			if !found || (c.Reason != "use" && c.Reason != "pet_"+m.Stat) || ready[x.Kind] > c.Now {
				return false
			}
			if m.DelayMS > 0 {
				ready = maps.Clone(ready)
				if ready == nil {
					ready = map[int]int64{}
				}
				ready[x.Kind] = c.Now + int64(m.DelayMS) + 1
			}
		}
	}
	return wantHead == c.Hero.Head && maps.Equal(ready, a.MedicineReady)
}

func validExpeditionGrant(old Assets, c Change) bool {
	a := c.Assets
	award := a.Grants["expedition"] && !old.Grants["expedition"]
	if award && (c.Reason != "grant" || !slices.Equal(old.Vault, a.Vault)) {
		return false
	}
	for _, gift := range [...]struct {
		kind, n int
		reason  string
	}{{8115, 10, "pet_scroll"}, {8593, 99, "use"}, {3316, 1, "pet_mix"}} {
		k := gift.kind
		delta := quantity(a.Bag, k) + quantity(a.Vault, k) - quantity(old.Bag, k) - quantity(old.Vault, k)
		if award {
			if delta != int64(gift.n) || boundQuantity(a.Bag, k)-boundQuantity(old.Bag, k) != gift.n {
				return false
			}
		} else if delta != 0 && !(delta == -1 && c.Reason == gift.reason) {
			return false
		}
	}
	return true
}

func validPassChange(old Assets, c Change) bool {
	var prior map[string]Item
	for _, items := range [][]Item{old.Bag, old.Vault} {
		for _, x := range items {
			if x.Kind == PassKind {
				if prior == nil {
					prior = map[string]Item{}
				}
				prior[x.ID] = x
			}
		}
	}
	added := false
	for index, items := range [][]Item{c.Assets.Bag, c.Assets.Vault} {
		for _, x := range items {
			if x.Kind != PassKind {
				continue
			}
			if before, ok := prior[x.ID]; ok {
				before.Slot = x.Slot
				if before != x {
					return false
				}
				delete(prior, x.ID)
				continue
			}
			// A real ground row must still match this type when pickup() executes.
			if index != 0 || added || c.Pickup == "" || HasValidPass(old, c.Now) || x.ExpiresAt != c.Now+PassLifetimeMS || !validItemTime(x) {
				return false
			}
			added = true
		}
	}
	if c.Reason != "expire_item" {
		return len(prior) == 0
	}
	if len(prior) != 1 || added || c.Pickup != "" {
		return false
	}
	for _, x := range prior {
		if x.ExpiresAt > c.Now {
			return false
		}
		fromBag, ok := consumedItem(old.Bag, c.Assets.Bag)
		if ok && fromBag == x && slices.Equal(old.Vault, c.Assets.Vault) {
			return true
		}
		fromVault, ok := consumedItem(old.Vault, c.Assets.Vault)
		return ok && fromVault == x && slices.Equal(old.Bag, c.Assets.Bag)
	}
	return false
}

// Exactly one selected pet changes. A bound scroll must bind even an
// otherwise tradeable core, including on a protected pocket companion.
func validScroll(old, next []Pet, target string, scroll Item) bool {
	if len(old) != len(next) || target == "" {
		return false
	}
	found := false
	for i, p := range old {
		if p.ID == target {
			if found || p.Alive() || p.Place == "vault" || scroll.Kind == 8115 && (p.Place != "pocket" || !p.Petrified) {
				return false
			}
			p.HP, p.MP, p.Petrified = p.MaxHP, p.MaxMP, false
			p.Bound = p.Bound || scroll.Bound
			found = true
		}
		if next[i] != p {
			return false
		}
	}
	return found
}
