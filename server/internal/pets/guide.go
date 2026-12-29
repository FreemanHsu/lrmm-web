package pets

import (
	"cmp"
	"slices"
	"sync"

	"lrmm/internal/combat"
	"lrmm/internal/growth"
	"lrmm/internal/maps"
)

type huntingSite struct {
	Map   string    `json:"map"`
	Cell  maps.Cell `json:"cell"`
	Count int       `json:"count"`
	Boss  bool      `json:"boss"`
}

type guideEntry struct {
	discovery
	Reach    int           `json:"pet_reach"`
	Interval int           `json:"pet_interval_ms"`
	Practice int           `json:"practice_xp"`
	Sites    []huntingSite `json:"sites"`
}

// Build once per server, from the same validated spawns as the release.
// Only the locations are immutable. Re-quote the rates for each request.
type FieldGuide struct {
	once  sync.Once
	sites map[int][]huntingSite
	err   error
}

func (g *FieldGuide) Read(atlas *maps.Atlas) ([]guideEntry, error) {
	g.once.Do(func() {
		var rows []combat.Encounter
		rows, _, g.err = combat.Publication(atlas)
		if g.err != nil {
			return
		}
		type source struct {
			kind  int
			zone  string
			layer int
			boss  bool
		}
		groups := map[source][]maps.Cell{}
		for _, r := range rows {
			if n, _ := CoreOdds(r.Kind); n == 0 {
				continue
			}
			k := source{r.Kind, r.Zone, r.Layer, r.Boss}
			groups[k] = append(groups[k], r.Cell)
		}
		g.sites = map[int][]huntingSite{}
		for k, cells := range groups {
			// Prefer a real patrol anchor with the most nearby starts. A centroid
			// could land in water, or between two distant populations.
			best, score := cells[0], 0
			for _, c := range cells {
				n := 0
				for _, v := range cells {
					if v[0] >= c[0]-8 && v[0] <= c[0]+8 && v[1] >= c[1]-8 && v[1] <= c[1]+8 {
						n++
					}
				}
				if n > score || n == score && slices.Compare(c[:], best[:]) < 0 {
					best, score = c, n
				}
			}
			g.sites[k.kind] = append(g.sites[k.kind], huntingSite{k.zone, best, len(cells), k.boss})
		}
		for k, v := range species {
			if !v.enabled {
				continue
			}
			if g.sites[k] == nil {
				g.sites[k] = []huntingSite{}
			}
			slices.SortFunc(g.sites[k], func(a, b huntingSite) int {
				return cmp.Or(cmp.Compare(a.Map, b.Map), slices.Compare(a.Cell[:], b.Cell[:]))
			})
		}
	})
	if g.err != nil {
		return nil, g.err
	}
	rows := make([]guideEntry, 0, len(g.sites))
	for k, sites := range g.sites {
		d := species[k]
		r := role(k)
		rate, pity := rates(k)
		profile := growth.Species(k)
		rows = append(rows, guideEntry{
			discovery: discovery{k, d.name, d.level, d.race, r.role, r.affinity, rate, pity},
			Reach:     profile.Reach, Interval: profile.IntervalMS, Practice: growth.Practice(k), Sites: sites,
		})
	}
	slices.SortFunc(rows, func(a, b guideEntry) int { return a.Kind - b.Kind })
	return rows, nil
}
