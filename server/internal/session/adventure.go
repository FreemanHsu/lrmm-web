package session

import (
	"fmt"
	"strconv"

	"lrmm/internal/combat"
	"lrmm/internal/economy"
	"lrmm/internal/maps"
	"lrmm/internal/store"
)

func (l *lease) combatant() combat.Player {
	lead := l.trails[l.solo]
	return combat.Player{Pursuing: lead != nil && lead.chasing && lead.Moving, Team: l.crew(), Solo: l.solo, Members: l.members, Hero: economy.Effective(l.actor, l.assets), Target: l.target, Rest: l.resting, Paused: l.pending != nil}
}

// Movement is not an asset transaction. The cast already charged its resource
// on acceptance. Only cancellation of its remaining effect is needed here.
func (l *lease) interrupt() {
	if l.actor.ID == "" {
		return
	}
	s := l.service
	s.gameMu.Lock()
	defer s.gameMu.Unlock()
	if e, ok := s.arena.Casting(l.actor.ID); ok && s.arena.Interrupt(l.actor.ID) {
		e.Kind = "interrupt"
		l.effects = append(l.effects, e)
		l.message = "施法中断，保留消耗与冷却"
		l.dirty = true
	}
}

func fare(zone string) int {
	if zone == "057" {
		return 40
	}
	return 0
}
func nearStation(a *maps.Atlas, c store.Character) bool {
	stop, ok := a.Stop(c.Map)
	return ok && a.Station(position(c)) && economy.Near(a, c, c.Map, stop.Cell)
}

func (l *lease) travelView() map[string]any {
	a, c := l.service.atlas, l.actor
	stop, ok := a.Stop(c.Map)
	if !ok {
		return nil
	}
	list := []map[string]string{}
	zones := a.Zones()
	for _, dest := range a.Travel(c.Map) {
		for _, row := range zones {
			if row["map"] == dest.Map {
				list = append(list, row)
				break
			}
		}
	}
	return map[string]any{"near": nearStation(a, c), "cell": stop.Cell, "cost": fare(c.Map), "destinations": list}
}

func travel(a *maps.Atlas, ch *store.Change, r Request) string {
	if !nearStation(a, ch.Hero) {
		return "TOO_FAR"
	}
	cost := fare(ch.Hero.Map)
	if r.Price != fmt.Sprint(cost) {
		return "PRICE_CHANGED"
	}
	for _, dst := range a.Travel(ch.Hero.Map) {
		if dst.Map != r.Target || !a.Valid(dst) {
			continue
		}
		if !cash(&ch.Hero, -cost) {
			return "INSUFFICIENT_GOLD"
		}
		ch.Assets.BoundGold -= min(cost, ch.Assets.BoundGold)
		ch.Hero = at(ch.Hero, dst)
		ch.Op.Result = fmt.Sprintf("抵达 %s，旅费 %d GP", dst.Map, cost)
		return ""
	}
	return "INVALID_TARGET"
}

// These quest-only items cannot be sold. Never fill a character's finite
// inventory with surplus copies, including when picking up another's drop.
func needsMaterial(a store.Assets, kind int) bool {
	need := 1
	switch kind {
	case 178, 179, 180:
	case 358, 359, 360:
		if a.Quests[3] == 2 {
			return false
		}
	case 362:
		if a.Quests[4] == 2 {
			return false
		}
	case 8624, 8627, 8630, 8633:
		need = 0
		for i, n := range [...]int{3, 5, 3, 5, 3, 5, 3, 5, 7} {
			if a.Quests[201+i] != 2 && kind == 8624+3*min(3, i/2) {
				need += n
			}
		}
	case 4418:
		if a.Quests[139] == 2 {
			return false
		}
		need = 10
	default:
		quest, limit := store.StoryMaterial(kind)
		if limit == 0 {
			return true
		}
		// The two Poi commissions have no use for the other hero types.
		// Keep them out of unrelated backpacks and personal pity counters.
		if a.Quests[quest] == 2 || a.Grants["quest:"+strconv.Itoa(quest)] ||
			(quest == 132 || quest == 133) && a.Quests[quest] != 1 {
			return false
		}
		need = limit
	}
	for _, items := range [][]store.Item{a.Bag, a.Vault} {
		for _, v := range items {
			if v.Kind == kind {
				need -= v.Qty
			}
		}
	}
	return need > 0
}
