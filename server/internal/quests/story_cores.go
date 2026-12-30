package quests

import (
	"slices"

	"lrmm/internal/store"
)

type coreOffer struct {
	id   string
	slot int
	roll func(int) int
}

type stock struct {
	pocket, stored, eligible int
	protected                bool
}

func (q quest) offerable(p store.Pet) bool {
	return p.Kind == q.offer && p.ID != "" && p.Place == "pocket" && p.Slot >= 0 && p.Slot < 20 &&
		p.Origin == "核心" && p.Petrified && p.ValidIdentity() && p.MaxHP > 0 && p.Gear == (store.Item{})
}

// The test at the blue priest counts every pocket dragon, even live
// companions or protected duplicates. A stored dragon never counts.
func (q quest) coreStock(roster []store.Pet) stock {
	var s stock
	for _, p := range roster {
		if p.Kind != q.offer {
			continue
		}
		switch p.Place {
		case "vault":
			s.stored++
		case "pocket":
			s.pocket++
			if q.offerable(p) {
				if p.Protected {
					s.protected = true
				} else {
					s.eligible++
				}
			}
		}
	}
	return s
}

// Only called after q.check and on a private roster with a cloned pet book.
// Reject a stale ID even if a suitable replacement occupies its old slot.
func (q quest) exchangeCore(a *store.Assets, chosen *coreOffer) (int, string) {
	if chosen == nil {
		return 0, "QUEST_PET"
	}
	found := -1
	for i, p := range a.Pets {
		sameID, sameSlot := p.ID == chosen.id, p.Place == "pocket" && p.Slot == chosen.slot
		if sameID != sameSlot || sameID && (found >= 0 || !q.offerable(p)) {
			return 0, "QUEST_PET"
		}
		if sameID {
			found = i
		}
	}
	if found < 0 {
		return 0, "QUEST_PET"
	}
	if a.Pets[found].Protected {
		return 0, "PET_PROTECTED"
	}
	core := q.core
	if q.id == 109 {
		if chosen.roll == nil {
			return 0, "QUEST_STATE"
		}
		n := chosen.roll(10000)
		switch {
		case n < 0 || n >= 10000:
			return 0, "QUEST_STATE"
		case n < 5000:
			core = 224
		case n < 8500:
			core = 241
		case n < 9000:
			core = 212
		case n < 9500:
			core = 210
		default:
			core = 251
		}
	}
	a.Pets = slices.Delete(a.Pets, found, found+1)
	return core, ""
}
