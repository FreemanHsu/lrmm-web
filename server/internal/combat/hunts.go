package combat

import (
	"lrmm/content"
	"lrmm/internal/maps"
	"lrmm/internal/tuning"
)

//go:generate python3 -B hunts.py --write

type huntSite struct {
	zone         string
	layer        int
	anchor, home maps.Cell
	kind         int
	name         string
	level, race  int
	boss         bool
}
type huntKey struct {
	zone string
	kind int
}

// Build once: sessions and Arena clones share the same immutable spawn data.
var hunting, encounterIndex = compileHunts()

// The ordinary encounter budget uses the monster's level for health and
// the lowest eligible hero level for XP. Bosses have a separate reward table.
var ordinaryPace = [...]struct {
	Through, HPPercent, XPPercent int
}{
	{3, 100, 100}, {9, 200, 32}, {20, 185, 50}, {50, 205, 65},
	{100, 390, 55}, {150, 530, 50}, {200, 550, 50},
}

func ordinaryBudget(level int) (hpPercent, xpPercent int) {
	for _, band := range ordinaryPace {
		if level <= band.Through {
			return band.HPPercent, band.XPPercent
		}
	}
	panic("invalid encounter level")
}

// Original tutorial encounters have much lower health than generated hunts.
// Cap them separately at the same server rate, then discourage camping.
var starterPace = struct {
	From, Through, FirstBandEnd, TutorialCap, HuntCap, TutorialDivisor int
	FreeGap, LossPerLevel, FloorPercent                                int
}{4, 20, 9, 4, 6, 8, 4, 15, 10}

func ordinaryXP(xp, lowest, rate int, m *Monster) int {
	_, percent := ordinaryBudget(lowest)
	xp = tuning.Scale(xp, percent)
	b := starterPace
	if lowest < b.From || m.Level > b.Through {
		return xp
	}
	hunt := isHunt(m.zone, m.Kind)
	if lowest <= b.FirstBandEnd {
		cap := b.TutorialCap
		if hunt {
			cap = b.HuntCap
		}
		xp = min(xp, cap*rate)
	} else if !hunt {
		xp = min(xp, max(1, m.Level*m.Level/b.TutorialDivisor)*rate)
	}
	if excess := lowest - m.Level - b.FreeGap; excess > 0 {
		xp = tuning.Scale(xp, max(b.FloorPercent, 100-b.LossPerLevel*excess))
	}
	return xp
}

// Boss rewards are based on the spawn level, before global rates. Keep
// the guaranteed glove and personal crystal at standard rates. No ownership
// history or persistent per-character cooldown participates in this budget.
type bossBand struct {
	Through, XPPercent, GoldPercent, ArmorChance int
}

var bossPace = [...]bossBand{
	{50, 400, 400, 25},
	{100, 300, 300, 15},
	{150, 220, 175, 10},
	{180, 200, 150, 5},
	{200, 150, 125, 5},
}

func bossBudget(level int) bossBand {
	for _, b := range bossPace {
		if level <= b.Through {
			return b
		}
	}
	panic("invalid encounter level")
}

// PacePublication returns a copy of the active numerical rules for release review.
func PacePublication() map[string]any {
	return map[string]any{"ordinary": ordinaryPace, "starter": starterPace, "boss": bossPace, "habitats": fields.rules}
}

// Apply the same rules to reviewed and data-defined expansion sites. Keep
// the first 21 tutorial spawns intact for new characters without companions.
func huntSpawn(h huntSite) spawn {
	l := h.level
	hp, xp, gp := 100+24*l, PlannedXP(l), 15+l/5
	if l <= 20 {
		hp, xp, gp = 48+8*l, max(1, l*l/2), 5+l
	}
	// Sustain solo potion and equipment costs during the final tiers.
	if !h.boss && l > 100 {
		gp += 3
	}
	if h.boss {
		hp *= 8
		b := bossBudget(l)
		xp = tuning.Scale(xp, b.XPPercent)
		gp = tuning.Scale(gp, b.GoldPercent)
	} else {
		percent, _ := ordinaryBudget(l)
		hp = tuning.Scale(hp, percent)
	}
	return spawn{h.zone, h.layer, h.home, h.kind, h.name, h.race, l, hp, xp, gp, huntDrops(h)}
}

func compileHunts() ([]spawn, map[huntKey]bool) {
	all := append([]spawn(nil), spawns[:]...)
	sites := make(map[huntKey]bool, len(huntSites))
	for _, h := range huntSites {
		key := huntKey{h.zone, h.kind}
		if _, exists := sites[key]; exists {
			panic("duplicate hunt " + h.zone)
		}
		sites[key] = h.boss
		all = append(all, huntSpawn(h))
	}
	for _, site := range content.Current.Spawns {
		for _, p := range content.Current.Pets {
			if site.Kind != p.ID {
				continue
			}
			h := huntSite{zone: site.Map, layer: site.Layer, home: site.Cell, kind: p.ID, name: p.Name, level: p.Level, race: p.Race, boss: site.Boss}
			v := huntSpawn(h)
			for _, d := range site.Drops {
				v.drops = append(v.drops, drop{d[0], d[1]})
			}
			all = append(all, v)
			sites[huntKey{site.Map, p.ID}] = site.Boss
		}
	}
	return all, sites
}

func allSpawns() []spawn                { return hunting }
func IsBoss(zone string, kind int) bool { return encounterIndex[huntKey{zone, kind}] }
func isHunt(zone string, kind int) bool { _, ok := encounterIndex[huntKey{zone, kind}]; return ok }

func respawnDelay(m *Monster, seconds int) int {
	if IsBoss(m.zone, m.Kind) {
		seconds *= 6
	}
	return seconds * second
}

func huntDrops(h huntSite) []drop {
	l := h.level
	if l < 15 {
		return []drop{{8344, 10}}
	}
	armor := [...]int{262, 264, 266, 268, 6179, 6245, 6267, 6278, 6300}
	gloves := [...]int{242, 244, 246, 248, 6180, 6246, 6268, 6279, 6301}
	tier := min(8, max(0, (l+10)/20-1))
	crystal := 0
	switch {
	case l > 150:
		crystal = 8633
	case l > 100:
		crystal = 8630
	case l > 50:
		crystal = 8627
	case l > 20:
		crystal = 8624
	}
	if h.boss {
		return []drop{{crystal, 100}, {gloves[tier], 100}, {armor[tier], bossBudget(l).ArmorChance}}
	}
	out := []drop{{armor[tier], 2}, {gloves[tier], 1}}
	if crystal != 0 {
		out = append(out, drop{crystal, 45})
	}
	if l >= 60 {
		out = append(out, drop{4338, 8}, drop{4339, 5})
	}
	return out
}

func MobName(zone string, kind int) string {
	for _, r := range fieldSpawns() {
		if r.zone == zone && r.kind == kind {
			return r.name
		}
	}
	return ""
}

type CreatureProfile struct {
	Name        string
	Level, Race int
	Boss        bool
}

// The same kind always supplies a single profile for its companion.
func CreatureProfiles() map[int]CreatureProfile {
	out := map[int]CreatureProfile{}
	for _, s := range allSpawns() {
		out[s.kind] = CreatureProfile{s.name, s.level, s.race, IsBoss(s.zone, s.kind)}
	}
	return out
}
