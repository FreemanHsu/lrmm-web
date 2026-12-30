package release

import (
	"fmt"
	"lrmm/content"
	"lrmm/internal/combat"
	"lrmm/internal/economy"
	"lrmm/internal/maps"
)

func (b *Build) Changes() map[string]int {
	prior := map[string]int{"maps": 47, "gates": 106, "encounters": 102, "monsters": 81, "quests": 23, "skills": 12, "recipes": 22, "pets": 75, "items": 80}
	out := map[string]int{}
	for k, v := range b.Counts {
		out[k] = v - prior[k]
	}
	return out
}

// Trace ordinary cells from a real arrival. A portal trigger is a transfer,
// never a bridge between disconnected parts of the same map.
func reachable(a *maps.Atlas, zone string, from maps.Cell) map[maps.Cell]bool {
	seen := map[maps.Cell]bool{from: true}
	queue := []maps.Cell{from}
	var buf [8]maps.Cell
	for i := 0; i < len(queue); i++ {
		for _, v := range a.AppendSteps(buf[:0], zone, queue[i]) {
			if _, gate := a.GateAt(zone, v); !gate && !seen[v] {
				seen[v] = true
				queue = append(queue, v)
			}
		}
	}
	return seen
}

func validateGraph(a *maps.Atlas, encounters []combat.Encounter, companions map[string]any, missions []map[string]any, tales *storyCatalog) error {
	roots := map[string]maps.Cell{"057": {91, 110}}
	for _, z := range a.Zones() {
		id := z["map"]
		for _, g := range a.Gates(id) {
			if _, ok := roots[g.To]; !ok {
				roots[g.To] = g.Arrival.Cell
			}
		}
	}
	for _, z := range a.Zones() {
		id := z["map"]
		if stop, ok := a.Stop(id); ok {
			roots[id] = stop.Cell
		}
	}
	walks := map[string]map[maps.Cell]bool{}
	verify := func(zone string, cell maps.Cell) error {
		start, ok := roots[zone]
		if !ok {
			return fmt.Errorf("no entry into %s", zone)
		}
		if walks[zone] == nil {
			walks[zone] = reachable(a, zone, start)
		}
		if !walks[zone][cell] {
			return fmt.Errorf("unreachable cell %s %v", zone, cell)
		}
		return nil
	}
	for _, zone := range a.Zones() {
		id := zone["map"]
		if p, ok := a.Passage(id); ok {
			if err := verify(id, p.Point); err != nil {
				return err
			}
			for _, dest := range p.Choices {
				item, fee, ok := maps.PassageTerms(id, dest.Position)
				if !ok || item != p.Item || fee != p.Cost {
					return fmt.Errorf("invalid trip %s/%d", id, dest.Choice)
				}
				if err := verify(dest.Map, dest.Cell); err != nil {
					return err
				}
			}
		}
	}
	wild, items, used := map[int]bool{}, map[int]bool{}, map[int]bool{}
	for _, r := range encounters {
		if err := verify(r.Zone, r.Cell); err != nil {
			return fmt.Errorf("encounter %d: %w", r.Kind, err)
		}
		wild[r.Kind] = true
		for _, d := range r.Drops {
			items[d[0]] = true
		}
	}
	ordinary := map[int]bool{}
	for _, e := range encounters {
		if !e.Boss {
			for _, d := range e.Drops {
				if d[1] > 0 {
					ordinary[d[0]] = true
				}
			}
		}
	}
	if err := economy.ValidateWorkshopSources(ordinary); err != nil {
		return err
	}
	for _, r := range content.Current.Spawns {
		if err := verify(r.Map, r.Cell); err != nil {
			return err
		}
	}
	for k := range companions["cores"].(map[int][2]int) {
		if !wild[k] {
			return fmt.Errorf("core %d has no encounter", k)
		}
	}
	active := companions["pets"].(map[int]any)
	for _, x := range content.Current.Items {
		if x.Price > 0 {
			items[x.ID] = true
		}
	}
	if err := tales.sources(verify, missions, companions, items); err != nil {
		return err
	}
	once := map[int]int{}
	for _, q := range missions {
		if k := tales.Parcels[q["id"].(int)]; k != 0 {
			once[k]++
		}
		if q["id"].(int) >= 400 {
			if err := verify(q["map"].(string), q["cell"].(maps.Cell)); err != nil {
				return err
			}
		}
		for i, s := range q["materials"].([][][2]int) {
			slots := 0
			for _, r := range s {
				limit := economy.StackLimit(r[0])
				if limit < 1 {
					return fmt.Errorf("unknown material %d", r[0])
				}
				slots += (r[1] + limit - 1) / limit
				if economy.SoldHere(r[0]) {
					items[r[0]] = true
				}
				if (!items[r[0]] && once[r[0]] < r[1]) || slots > 80 {
					return fmt.Errorf("quest %d cannot obtain or carry %d", q["id"], r[0])
				}
				if !items[r[0]] && q["consume"].([]bool)[i] {
					once[r[0]] -= r[1]
				}
				used[r[0]] = true
			}
		}
		if k := q["core"].(int); k != 0 && active[k] == nil {
			return fmt.Errorf("quest %d unknown reward pet %d", q["id"], k)
		}
		if k := q["item"].(int); k != 0 {
			once[k]++
		}
	}
	for _, x := range content.Current.Items {
		if !used[x.ID] && ((!items[x.ID] && once[x.ID] == 0) || x.Sell == 0) {
			return fmt.Errorf("item %d lacks a source or use", x.ID)
		}
	}
	return nil
}
