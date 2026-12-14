package combat

import (
	"lrmm/content"
	"lrmm/internal/maps"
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

func compileHunts() ([]spawn, map[huntKey]bool) {
	all := append([]spawn(nil), spawns[:]...)
	sites := make(map[huntKey]bool, len(huntSites))
	for _, h := range huntSites {
		key := huntKey{h.zone, h.kind}
		if _, exists := sites[key]; exists {
			panic("duplicate hunt " + h.zone)
		}
		sites[key] = h.boss
		l := h.level
		hp, xp, gp := 100+24*l, PlannedXP(l), 15+l/5
		if l <= 20 {
			hp, xp, gp = 48+8*l, max(1, l*l/2), 5+l
		}
		if h.boss {
			hp *= 8
			xp *= 4
			gp *= 4
		}
		all = append(all, spawn{h.zone, h.layer, h.home, h.kind, h.name, h.race, l, hp, xp, gp, huntDrops(h)})
	}
	for _, site := range content.Current.Spawns {
		for _, p := range content.Current.Pets {
			if site.Kind != p.ID {
				continue
			}
			h := huntSite{zone: site.Map, layer: site.Layer, home: site.Cell, kind: p.ID, name: p.Name, level: p.Level, race: p.Race, boss: site.Boss}
			hp, xp, gp := 100+24*p.Level, PlannedXP(p.Level), 15+p.Level/5
			if p.Level <= 20 {
				hp, xp, gp = 48+8*p.Level, max(1, p.Level*p.Level/2), 5+p.Level
			}
			if site.Boss {
				hp *= 8
				xp *= 4
				gp *= 4
			}
			loot := huntDrops(h)
			for _, d := range site.Drops {
				loot = append(loot, drop{d[0], d[1]})
			}
			all = append(all, spawn{site.Map, site.Layer, site.Cell, p.ID, p.Name, p.Race, p.Level, hp, xp, gp, loot})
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
		return []drop{{crystal, 100}, {gloves[tier], 100}, {armor[tier], 25}}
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
