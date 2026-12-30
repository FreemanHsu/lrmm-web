package session

import (
	"slices"

	"lrmm/internal/combat"
	"lrmm/internal/economy"
	"lrmm/internal/growth"
	"lrmm/internal/maps"
	"lrmm/internal/pets"
	"lrmm/internal/store"
	sim "lrmm/internal/world"
)

const coreBase = 100000

type petMotion struct {
	sim.Motion
	alone   bool
	chasing bool // moving toward the current combat target, never a manual destination
}

type publicPet struct {
	ID     string    `json:"id"`
	Kind   int       `json:"kind"`
	Slot   int       `json:"slot"`
	Level  int       `json:"level"`
	HP     int       `json:"hp"`
	MaxHP  int       `json:"max_hp"`
	Cell   maps.Cell `json:"cell"`
	Target string    `json:"target"`
	Moving bool      `json:"moving"`
}

func dropName(kind int) string {
	if kind > coreBase {
		return pets.Name(kind-coreBase) + "核心"
	}
	return economy.Name(kind)
}

func (l *lease) crew() []combat.Companion {
	var team []combat.Companion
	for _, v := range l.assets.Pets {
		if v.Place != "team" {
			continue
		}
		m := l.trails[v.ID]
		cell := l.actor.Cell
		if m != nil {
			cell = m.Pos.Cell
		}
		e := pets.Effective(v, l.actor.Level)
		team = append(team, combat.Companion{Pet: e, Cell: cell, Race: pets.Race(v.Kind), GearPower: pets.GearBonus(v) + pets.PowerBonus(e)})
	}
	slices.SortFunc(team, func(a, b combat.Companion) int { return a.Slot - b.Slot })
	return team
}

func (l *lease) companions(viewer maps.Position) []publicPet {
	return (publicActor{Pets: l.publicPets()}).forViewer(viewer, l).Pets
}
func (l *lease) publicPets() []publicPet {
	out := []publicPet{}
	for _, v := range l.crew() {
		m := l.trails[v.ID]
		if m == nil {
			continue
		}
		target := l.target
		if v.HP == 0 || (l.solo != "" && l.solo != v.ID && !slices.Contains(l.members, v.ID)) {
			target = ""
		}
		out = append(out, publicPet{v.ID, v.Kind, v.Slot, v.Level, v.HP, v.MaxHP, v.Cell, target, m.Moving})
	}
	return out
}

func (l *lease) resetTeam() {
	next := map[string]*petMotion{}
	for _, v := range l.assets.Pets {
		if v.Place != "team" {
			continue
		}
		m := l.trails[v.ID]
		if m == nil || m.Pos.Map != l.actor.Map || m.Pos.Layer != l.actor.EntryLayer {
			m = &petMotion{Motion: sim.Motion{Pos: position(l.actor)}}
			m.Stop()
		}
		if v.HP == 0 {
			m.Stop()
			m.alone = false
			if l.solo == v.ID {
				l.solo, l.target, l.members = "", "", nil
			}
		}
		next[v.ID] = m
	}
	l.trails = next
	if len(l.members) > 0 {
		if _, ok := l.groupOrigin(l.members); !ok {
			l.solo, l.target, l.members = "", "", nil
		}
	}
	if l.solo != "" && l.solo != combat.HeroOnly && next[l.solo] == nil {
		l.solo, l.target, l.members = "", "", nil
	}
}

func (l *lease) attackReach(id string) int {
	if id != "" && id != combat.HeroOnly {
		for _, p := range l.assets.Pets {
			if p.ID == id && p.Place == "team" && p.Alive() {
				return combat.PetReach(p.Kind)
			}
		}
		return 0
	}
	return combat.Reach
}

func (l *lease) pet(id string) *petMotion {
	for _, p := range l.assets.Pets {
		if p.ID == id && p.Place == "team" && p.HP > 0 {
			return l.trails[id]
		}
	}
	return nil
}

// Plan the whole selection against one locked roster. A failed path cannot
// mutate a previous route or stop the active solo attacker. Motion copies
// own their cursors and share only immutable steps.
func (l *lease) directPets(ids []string, dst maps.Cell) error {
	if len(ids) < 1 || len(ids) > 3 {
		return sim.ErrBlocked
	}
	a := l.service.atlas
	if !a.Valid(maps.Position{Map: l.actor.Map, Cell: dst, Layer: l.actor.EntryLayer}) || !nearby(a, l.actor, dst, 12) {
		return sim.ErrBlocked
	}
	var plans [3]petMotion
	for i, id := range ids {
		m := l.pet(id)
		if id == "" || m == nil || m.Pos.Map != l.actor.Map || m.Pos.Layer != l.actor.EntryLayer || slices.Contains(ids[:i], id) {
			return sim.ErrBlocked
		}
		plans[i] = *m
		if err := plans[i].Move(a, dst); err != nil {
			return err
		}
		plans[i].alone = true
		plans[i].chasing = false
	}
	for i, id := range ids {
		*l.trails[id] = plans[i]
		if l.petInAttack(id) {
			l.solo, l.target, l.members = "", "", nil
		}
	}
	return nil
}

// An ordinary attack includes all living pets. Cancel that shared order
// on an accepted manual move or recall, otherwise follow() immediately
// overrides the new destination. Commands outside the picked group do not
// interrupt its attack.
func (l *lease) petInAttack(id string) bool {
	return l.target != "" && (l.solo == "" || l.solo == id || slices.Contains(l.members, id))
}

// A hero-only order leaves live companions where they are. The regular
// visibility leash still brings them back after a long walk or map change.
func (l *lease) holdPets() {
	for _, m := range l.trails {
		if m.Moving {
			l.dirty = true
		}
		m.Stop()
		m.alone = true
	}
}

func (l *lease) leash() {
	for _, m := range l.trails {
		if m.Moving || m.alone {
			l.dirty = true
		}
		m.alone = false
		m.Stop()
	}
	l.solo, l.members = "", nil
}

// Followers use the same graph, gates, speed and movement credit as the hero.
// On a committed zone change each starts again at the validated arrival.
func (l *lease) follow() {
	if l.target != "" {
		l.service.gameMu.Lock()
		defer l.service.gameMu.Unlock()
	}
	a := l.service.atlas
	for _, v := range l.assets.Pets {
		if v.Place != "team" || v.HP <= 0 {
			continue
		}
		m := l.trails[v.ID]
		if m == nil || m.Pos.Map != l.actor.Map {
			l.resetTeam()
			m = l.trails[v.ID]
		}
		if m.alone && !sim.Visible(position(l.actor), m.Pos) {
			m.alone = false
		}
		if l.petInAttack(v.ID) && l.service.arena != nil {
			if dst, ok := l.service.arena.Approach(l.actor, m.Pos.Cell, l.target, v.Kind); ok {
				if m.Target != dst {
					if m.Move(a, dst) != nil {
						m.Stop()
					}
					l.dirty = true
				}
				m.chasing = m.Moving
				if m.Step(a) {
					l.dirty = true
				}
				continue
			}
		}
		// A target can die or leave sight while the pet is en route.
		// Do not finish a stale pursuit after stop, recall, or a new order.
		if m.chasing {
			m.Stop()
			m.chasing = false
			l.dirty = true
		}
		if !m.alone {
			dst := l.actor.Cell
			options := a.Steps(l.actor.Map, dst)
			options = slices.DeleteFunc(options, func(c maps.Cell) bool { _, gate := a.GateAt(l.actor.Map, c); return gate })
			if len(options) > 0 {
				dst = options[(v.Slot*max(1, len(options)/3))%len(options)]
			}
			if m.Target != dst {
				if m.Move(a, dst) == nil {
					l.dirty = true
				}
			}
		}
		if m.Step(a) {
			l.dirty = true
		}
	}
}

func (l *lease) petCommand(ch *store.Change, r Request) string {
	slot := -1
	if r.Slot != nil {
		slot = *r.Slot
	}
	return pets.Apply(l.service.atlas, ch, pets.Command{Action: r.Action, Service: l.townServiceFor(r), Book: r.Key, Target: r.Target, Other: r.Other, Slot: slot, Confirm: r.Confirm, Terms: &pets.MixTerms{Price: r.Price, RateBP: r.Amount}}, l.service.roll)
}

// Cast against effective mana without ever replacing the persistent pet.
func (l *lease) castSpell(a *combat.Arena, ch *store.Change, r Request) string {
	if code := l.checkPetAuto(r); code != "" {
		return code
	}
	if r.Mode == "auto" {
		origin := l.actor
		if l.solo != "" && l.solo != combat.HeroOnly {
			m := l.pet(l.solo)
			if m == nil {
				return "INVALID_PET"
			}
			origin.Cell = m.Pos.Cell
		}
		if !a.CanStrike(origin, l.target, l.attackReach(l.solo)) {
			return "INVALID_TARGET"
		}
	}
	if r.Other == "" {
		return a.Cast(ch, l.combatant(), r.Key, r.Target, r.Other)
	}
	for i, p := range ch.Assets.Pets {
		if p.ID != r.Other {
			continue
		}
		visible := pets.Effective(p, l.actor.Level)
		// Rank follows actual level. Damage and MP use the effective companion.
		visible.Level = p.Level
		ch.Assets.Pets[i] = visible
		code := a.Cast(ch, l.combatant(), r.Key, r.Target, r.Other)
		p.MP = growth.Restore(p.MP, p.MaxMP, visible.MaxMP, ch.Assets.Pets[i].MP)
		ch.Assets.Pets[i] = p
		return code
	}
	return "INVALID_PET"
}

// A group follows its first member's reach. Validate every instance before
// changing any motion. Slot occupants can change during an in-flight order.
func (l *lease) groupOrigin(ids []string) (store.Character, bool) {
	origin := l.actor
	if len(ids) < 2 || len(ids) > 4 {
		return origin, false
	}
	for i, id := range ids {
		if i == 0 && id == combat.HeroOnly {
			continue
		}
		m := l.pet(id)
		if id == "" || id == combat.HeroOnly || m == nil || slices.Contains(ids[:i], id) || m.Pos.Map != l.actor.Map || m.Pos.Layer != l.actor.EntryLayer {
			return origin, false
		}
		if i == 0 {
			origin.Cell = m.Pos.Cell
		}
	}
	return origin, true
}
