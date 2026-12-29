package store

// CanWear checks persistent slot eligibility. Old pets keep the belt slot
// even when no origin was saved. Never infer a synthesis from an old level.
func (p Pet) CanWear(kind int) bool {
	return kind == petGear || kind == Glasses && p.Origin == "合成"
}

type lens struct {
	item  Item
	pet   string
	place string
	alive bool
}

func lenses(a Assets) map[string]lens {
	var result map[string]lens
	add := func(x Item, pet, place string, alive bool) {
		if x.Kind == Glasses {
			if result == nil {
				result = make(map[string]lens)
			}
			result[x.ID] = lens{x, pet, place, alive}
		}
	}
	for _, x := range a.Bag {
		add(x, "", "bag", false)
	}
	for _, x := range a.Vault {
		add(x, "", "vault", false)
	}
	for _, p := range a.Pets {
		add(p.Gear, p.ID, p.Place, p.Alive())
	}
	return result
}

// Game changes cannot refresh, create or silently consume a timed item.
// Trade transfers the whole instance directly under the two owner locks.
func validGlassesChange(old Assets, c Change) bool {
	before, after := lenses(old), lenses(c.Assets)
	charged := 0
	for id, x := range before {
		y, exists := after[id]
		delete(after, id)
		add, ok := c.PetWear[id]
		if ok {
			if !x.alive || x.place != "team" || add <= 0 || add > GlassesLifeMS-x.item.WornMS {
				return false
			}
			charged++
		}
		used := x.item.WornMS + add
		if !exists {
			if used != GlassesLifeMS {
				return false
			}
			continue
		}
		if y.item.WornMS != used || x.item.Bound != y.item.Bound {
			return false
		}
		if x.pet != y.pet {
			switch c.Reason {
			case "pet_glasses":
				if x.place != "bag" || y.place != "pocket" || !y.alive {
					return false
				}
			case "pet_unequip":
				if x.pet == "" || x.place == "vault" || y.place != "bag" {
					return false
				}
			default:
				return false
			}
		}
	}
	if charged != len(c.PetWear) || len(after) > 1 {
		return false
	}
	for _, added := range after {
		if c.Pickup == "" || added.place != "bag" || added.item.WornMS != 0 {
			return false
		}
	}
	return true
}
