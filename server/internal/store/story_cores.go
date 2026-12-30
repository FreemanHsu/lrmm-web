package store

import "slices"

// Selection requires both the instance and its pocket slot. Even an
// ineligible second dragon counts towards the priest's single-dragon rule.
func exchangeStoryCore(w *Assets, quest int, x *StoryExchange, after []Pet) bool {
	input, output := 0, 0
	switch quest {
	case 143:
		input = 61
	case 144:
		output = 29
	case 139:
		output = 101
	case 109:
		input = 29
		if x.Range != 10000 || x.Draw < 0 || x.Draw >= 10000 {
			return false
		}
		switch {
		case x.Draw < 5000:
			output = 224
		case x.Draw < 8500:
			output = 241
		case x.Draw < 9000:
			output = 212
		case x.Draw < 9500:
			output = 210
		default:
			output = 251
		}
	default:
		return true
	}
	if input != 0 {
		if x.Choice == "" || x.Slot == nil || uint(*x.Slot) >= 20 {
			return false
		}
		take, count := -1, 0
		for i, p := range w.Pets {
			if p.Place == "pocket" && p.Kind == input {
				count++
			}
			if p.ID != x.Choice {
				continue
			}
			if take != -1 || p.Place != "pocket" || p.Slot != *x.Slot || p.Kind != input || p.Protected || p.Gear != (Item{}) ||
				!p.Petrified || p.Origin != "核心" || !p.ValidIdentity() || p.MaxHP <= 0 {
				return false
			}
			take = i
		}
		if take < 0 || quest == 109 && count != 1 {
			return false
		}
		w.Pets = slices.Delete(w.Pets, take, take+1)
	}
	if output == 0 {
		return true
	}
	if len(after) != len(w.Pets)+1 {
		return false
	}
	p := after[len(w.Pets)]
	if p.ID == "" || p.ID == x.Choice || p.Kind != output || p.Place != "pocket" || !p.Bound || !p.Petrified || p.Origin != "核心" ||
		p.Protected || p.XP != 0 || p.Bonus != 0 || p.MixCount != 0 || p.Gear != (Item{}) || !p.ValidIdentity() || !storyCoreVitals(p) {
		return false
	}
	var occupied [20]bool
	for _, old := range w.Pets {
		if old.ID == p.ID {
			return false
		}
		if old.Place == "pocket" {
			if uint(old.Slot) >= 20 || occupied[old.Slot] {
				return false
			}
			occupied[old.Slot] = true
		}
	}
	if uint(p.Slot) >= 20 || slices.Index(occupied[:], false) != p.Slot {
		return false
	}
	w.Pets = append(w.Pets, p)
	return true
}

// Birth levels and race weights of the seven possible awards. An earned
// core may have any valid personal traits, never a boosted level or bonus.
func storyCoreVitals(p Pet) bool {
	var level, hp, mp int
	switch p.Kind {
	case 29:
		level, hp, mp = 20, 75, 60
	case 101:
		level, hp, mp = 18, 65, 85
	case 224:
		level, hp, mp = 43, 65, 85
	case 241:
		level, hp, mp = 43, 60, 100
	case 212:
		level, hp, mp = 28, 65, 85
	case 210:
		level, hp, mp = 31, 100, 65
	case 251:
		level, hp, mp = 45, 100, 80
	default:
		return false
	}
	baseHP, baseMP := 44+6*level, 18+2*level
	return p.IV >= -8 && p.IV <= 8 && p.Level == level &&
		p.MaxHP == baseHP+baseHP*p.IV*hp/10000 && p.MaxMP == baseMP+baseMP*p.IV*mp/10000
}
