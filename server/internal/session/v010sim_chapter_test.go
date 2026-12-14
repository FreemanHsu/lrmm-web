//go:build v010sim

package session

import (
	"os"
	"slices"

	"lrmm/internal/combat"
)

func expanded() bool { return os.Getenv("LRMM_SIM_EXPANDED") == "yes" }

// Resolve a multi-hop journey one paid or free station at a time.
func (s *simRun) stopToward(src, dest string) string {
	queue := []string{src}
	first := map[string]string{src: src}
	for len(queue) > 0 {
		at := queue[0]
		queue = queue[1:]
		for _, step := range s.Travel(at) {
			to := step.Map
			if first[to] != "" {
				continue
			}
			first[to] = first[at]
			if at == src {
				first[to] = to
			}
			if to == dest {
				return first[to]
			}
			queue = append(queue, to)
		}
	}
	s.Fatal("no connection", src, dest)
	return ""
}

// Complete each published bounty once. Accept at the quest threshold,
// but defer solo combat until the hero has reached the boss level.
func (s *simRun) chapter(p *simActor, done map[string]bool) (combat.Encounter, bool) {
	for _, id := range s.chapters {
		q := s.goals[id]
		if p.Assets.Quests[id] == 2 || p.Hero.Level < q["level"].(int) {
			continue
		}
		if prev := q["previous"].(int); prev != 0 && p.Assets.Quests[prev] != 2 {
			continue
		}
		zone := q["map"].(string)
		if p.Assets.Quests[id] == 0 {
			s.quest(p, id, "start")
		}
		if boss := q["boss"].(int); boss > 0 && p.Assets.Flags[4000+id] == 0 {
			if s.mob(zone, boss).Level > p.Hero.Level {
				continue
			}
			done[zone] = true
			return s.mob(zone, boss), true
		}
		if kind, _ := q["kill"].(int); kind > 0 && p.Assets.Flags[4000+id] < q["kills"].(int) {
			return s.mob(zone, kind), true
		}
		for _, need := range q["materials"].([][][2]int)[1] {
			total := 0
			for _, x := range p.Assets.Bag {
				if x.Kind == need[0] {
					total += x.Qty
				}
			}
			if total >= need[1] {
				continue
			}
			var source combat.Encounter
			for _, m := range s.mobs {
				if !slices.ContainsFunc(m.Drops, func(d [2]int) bool { return d[0] == need[0] }) {
					continue
				}
				if source.Kind == 0 || source.Zone != zone && m.Zone == zone || m.Zone == source.Zone && m.Level < source.Level {
					source = m
				}
			}
			if source.Kind == 0 {
				s.Fatal("missing material", id, need)
			}
			return source, true
		}
		s.quest(p, id, "finish")
		return combat.Encounter{}, true
	}
	return combat.Encounter{}, false
}
