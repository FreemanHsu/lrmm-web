package combat

import (
	"math/rand/v2"

	"lrmm/internal/store"
)

const (
	contributionRange  = 16
	contributionWindow = 10 * second
)

// Keep participation separate from Monster, which is also a public projection.
// Only the most recent effective action per owner matters. The party's choice
// is fixed for this encounter even when that action falls out of the window.
type contribution struct {
	tick             int
	party, admission string
}
type encounter struct {
	latest map[string]contribution
	modes  map[string]string
}

func (p Player) present(m *Monster) bool {
	c := p.Hero
	return !p.Paused && !p.Rest && c.Stats.HP > 0 && c.Map == m.zone && distance(c.Cell, m.Cell) <= contributionRange && (p.Party == "" || p.Admission != "")
}

func (a *Arena) credit(m *Monster, p Player) {
	f := a.fights[m.ID]
	if f == nil {
		f = &encounter{latest: make(map[string]contribution), modes: make(map[string]string)}
		a.fights[m.ID] = f
	}
	f.latest[p.Hero.ID] = contribution{a.tick, p.Party, p.Admission}
	if p.Party != "" && f.modes[p.Party] == "" {
		mode := "round"
		if p.Mode == "random" {
			mode = p.Mode
		}
		f.modes[p.Party] = mode
	}
}

// An effective heal counts only for the monster actually targeting the
// recipient. Rest, overhealing and unrelated nearby fights earn no credit.
func (a *Arena) creditHeal(p Player, pet string) {
	group := a.zone(p.Hero.Map)
	for i := range group {
		m := &group[i]
		if m.HP > 0 && m.victim == p.Hero.ID && m.victimPet == pet && p.present(m) {
			a.credit(m, p)
		}
	}
}

// Step passes the full online roster sorted by character ID. Freeze membership
// before retaliation. A lethal pet hit still uses its owner's position and seat.
func (a *Arena) settle(m *Monster, killer Player, players []Player, o *Outcome, r *rand.Rand) {
	f := a.fights[m.ID]
	delete(a.fights, m.ID)
	if f == nil {
		return
	}
	o.Party, o.PartyVersion, o.Mode = killer.Party, killer.PartyVersion, f.modes[killer.Party]
	if o.Mode == "" {
		o.Mode = "round"
	}
	lowest := 0
	for _, p := range players {
		c := p.Hero
		if !p.present(m) {
			continue
		}
		if p.Party != killer.Party || p.Party == "" && c.ID != killer.Hero.ID {
			continue
		}
		if p.Party != "" && p.PartyVersion != killer.PartyVersion {
			continue
		}
		hit, ok := f.latest[c.ID]
		if !ok || hit.party != p.Party || hit.admission != p.Admission || a.tick-hit.tick > contributionWindow {
			continue
		}
		o.Eligible = append(o.Eligible, c.ID)
		if lowest == 0 || c.Level < lowest {
			lowest = c.Level
		}
	}
	if len(o.Eligible) == 0 {
		return
	}
	o.XP, o.Gold = RouteXP(m.xp, m.Level, lowest, a.rates.Experience), m.gold*a.rates.Gold
	if isHunt(m.zone, m.Kind) && m.Level <= 20 && lowest <= 5 {
		o.XP = min(o.XP, [...]int{0, 2, 12, 26, 55, 110}[lowest])
	}
	// Preserve the starter-route limits before the party multiplier is applied.
	switch m.zone {
	case "017", "014", "002", "025":
		if lowest > 0 && lowest <= 5 {
			o.XP = min(o.XP, [...]int{0, 2, 12, 26, 55, 110}[lowest])
		}
	case "003":
		if lowest == 1 {
			o.XP = min(o.XP, 2)
		}
	}
	// Apply once after starter caps, before shared XP and companion pools.
	if !IsBoss(m.zone, m.Kind) {
		o.XP = ordinaryXP(o.XP, lowest, a.rates.Experience, m)
	}
	for i, d := range m.drops {
		table := m.drops[i : i+1]
		if !PersonalMaterial(d.kind) {
			if store.SharedMaterial(d.kind) {
				o.MaterialRolls = append(o.MaterialRolls, d.kind)
			}
			o.Items = append(o.Items, loot(table, a.rates, r)...)
			continue
		}
		o.MaterialRolls = append(o.MaterialRolls, d.kind)
		if o.Personal == nil {
			o.Personal = make(map[string][]int)
		}
		for _, id := range o.Eligible {
			if items := loot(table, a.rates, r); len(items) > 0 {
				o.Personal[id] = append(o.Personal[id], items...)
			}
		}
	}
}

// PersonalMaterial identifies the current quest-only drop table. Inventory,
// quest progress and per-species core pity are checked by the settlement layer.
func PersonalMaterial(kind int) bool {
	if _, count := store.StoryMaterial(kind); count != 0 {
		return true
	}
	switch kind {
	case 178, 179, 180, 354, 355, 356, 357, 358, 359, 360, 362, 4418, 8624, 8627, 8630, 8633:
		return true
	}
	return false
}
