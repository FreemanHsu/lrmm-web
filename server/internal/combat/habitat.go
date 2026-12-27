package combat

import (
	"iter"
	"math/rand/v2"
	"slices"

	"lrmm/internal/maps"
)

// Only active zones are mutable. A newly active zone is detached from its
// dormant version before writing, even if two candidates wake it in one tick.
func (a *Arena) activate(players []Player) {
	if a.zones == nil {
		return
	}
	var next []string
	for _, p := range players {
		zone := p.Hero.Map
		if len(a.zones[zone]) != 0 && !slices.Contains(next, zone) {
			next = append(next, zone)
		}
	}
	slices.Sort(next)
	if slices.Equal(next, a.active) {
		return
	}
	for _, zone := range a.active {
		if slices.Contains(next, zone) {
			continue
		}
		// A deserted field loses its adversaries but keeps corpses and deadlines.
		for i := range a.zones[zone] {
			m := &a.zones[zone][i]
			if m.HP == 0 {
				continue
			}
			delete(a.fights, m.ID)
			if m.State != "patrol" {
				m.Cell = m.home
			}
			m.victim, m.victimPet, m.State = "", "", "patrol"
			m.HP = m.MaxHP
			m.stunUntil, m.weakUntil, m.rootUntil = 0, 0, 0
			m.Stunned, m.Weakened = false, false
			m.roaming = false
		}
	}
	for _, zone := range next {
		if slices.Contains(a.active, zone) {
			continue
		}
		group := slices.Clone(a.zones[zone])
		a.zones[zone] = group
		for i := range group {
			m := &group[i]
			if m.HP > 0 && m.nextMove <= a.tick {
				m.nextMove = a.tick + 1 + rand.New(&a.patrol).IntN(3*second)
			}
		}
	}
	a.active = next
}

func (a *Arena) zone(zone string) []Monster {
	if a.zones == nil {
		return a.mobs
	}
	return a.zones[zone]
}

func (a *Arena) advancing() iter.Seq[*Monster] {
	return func(yield func(*Monster) bool) {
		for i := range a.mobs {
			if !yield(&a.mobs[i]) {
				return
			}
		}
		for _, zone := range a.active {
			group := a.zones[zone]
			for i := range group {
				if !yield(&group[i]) {
					return
				}
			}
		}
	}
}

// Rules are immutable per site. Return no field profile for isolated
// benchmarks that replay the pre-field tutorial with its historical rates.
func (a *Arena) behavior(m *Monster) (FieldRule, bool) {
	if a.zones == nil {
		return FieldRule{}, false
	}
	return fieldRule(m.spawn)
}

const (
	corpseTicks = 5 * second
	patrolStep  = second * 2 / 5
	patrolRest  = second * 13 / 4
	chaseRadius = 8
)

func (a *Arena) rebirthAt(m *Monster, baseSeconds int) int {
	rule, ok := a.behavior(m)
	if !ok {
		return a.tick + respawnDelay(m, baseSeconds)
	}
	// A corpse persists independently from the replacement. Nonzero waits
	// round strictly forward to the next shared minute, even on a boundary.
	due := a.tick + corpseTicks
	if rule.Interval > 0 {
		minute := 60 * second
		due = ((due+rule.Interval*second)/minute + 1) * minute
	}
	return max(due, a.tick+rule.RareSeconds*second)
}

// Patrol in short bursts along a legal ray. The anchor limits long-run
// drift without requiring a round trip after each individual step.
func (a *Arena) roam(m *Monster, aggressive bool) {
	if !m.roaming {
		radius := 8
		if aggressive {
			radius = 4 // Preserve the allocation margin around arrivals.
		}
		random := rand.New(&a.patrol)
		for range 6 {
			dst := maps.Cell{m.Cell[0] + random.IntN(2*radius+1) - radius, m.Cell[1] + random.IntN(2*radius+1) - radius}
			if dst == m.Cell || distance(dst, m.home) > radius || !a.line(m.zone, m.Cell, dst) {
				continue
			}
			m.roaming, m.waypoint = true, dst
			break
		}
	}
	if m.roaming {
		step := rayStep(m.Cell, m.waypoint, 1, distance(m.Cell, m.waypoint))
		if a.line(m.zone, m.Cell, step) {
			m.Cell = step
			if step != m.waypoint {
				m.nextMove = a.tick + patrolStep
				return
			}
		}
	}
	m.roaming = false
	m.nextMove = a.tick + patrolRest
}

// This is a local adaptation of the old proactive branch. Only alert a
// visible, reachable hero and never write a contribution for mere proximity.
func (a *Arena) acquire(m *Monster, rule FieldRule, players []Player, results []Outcome) bool {
	best, who := min(chaseRadius, rule.Sight)+1, ""
	for i, p := range players {
		if p.Paused || p.Hero.Map != m.zone || results[i].HP <= 0 {
			continue
		}
		d := distance(p.Hero.Cell, m.Cell)
		if d < best && a.line(m.zone, m.Cell, p.Hero.Cell) {
			best, who = d, p.Hero.ID
		}
	}
	if who == "" {
		return false
	}
	a.alert(m, who, "", chaseRadius)
	return true
}

// Compare exactly the public monster state. Private AI deadlines or idle
// random choices alone must not trigger a new snapshot of the entire game.
func SameVisible(a, b Monster) bool {
	return a.ID == b.ID && a.Kind == b.Kind && a.Name == b.Name && a.Cell == b.Cell && a.HP == b.HP &&
		a.MaxHP == b.MaxHP && a.Level == b.Level && a.State == b.State && a.Boss == b.Boss &&
		a.Stunned == b.Stunned && a.Weakened == b.Weakened
}
