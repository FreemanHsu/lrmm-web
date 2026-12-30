package combat

import (
	"fmt"
	"lrmm/internal/growth"
	"lrmm/internal/maps"
	"lrmm/internal/store"
	"slices"
)

// HeroOnly is a transient selection. Persistent pet IDs are hex strings.
const HeroOnly = "hero"

// Companion positions are transient. Only the resulting HP and growth enter
// the owner's durable character transaction.
type Companion struct {
	store.Pet
	Cell      maps.Cell
	Race      int
	GearPower int
}

func ally(p Companion) attributes {
	l := p.Level
	bonus := p.Bonus + p.GearPower
	s := attributes{3 + l/2 + bonus, 4 + l/3, 5 + l/3, 3 + l/4, l / 6, 3 + l/2, 2, p.Race}
	// The legacy IV still affects power and health independently. Only a new
	// individual has a specialty. Growth follows its owner-capped level.
	n := 2 + l/8
	switch p.Focus {
	case "力":
		s.power += n
		s.base += 1 + l/16
	case "敏":
		s.dex += n
	case "准":
		s.aim += n
	case "运":
		s.luck += n
	}
	if p.Gear.Kind == store.Glasses {
		s.aim += 7
	}
	return s
}
func PetReach(kind int) int {
	if r := growth.Species(kind).Reach; r > 0 {
		return r
	}
	return Reach
}

func (p Companion) interval(dex int) int {
	ms := growth.Species(p.Kind).IntervalMS
	if ms == 0 {
		return cooldown(dex)
	}
	// 50 ms ticks. DEX can shorten all eleven base intervals, but the
	// fastest attainable interval still differs at high effective levels.
	floor := 7 + (ms-700)/500
	return max(floor, ms*second/1000-max(0, dex-4))
}

func (p Player) reach() int {
	if p.Solo != "" && p.Solo != HeroOnly {
		for _, pet := range p.Team {
			if pet.ID == p.Solo {
				return PetReach(pet.Kind)
			}
		}
	}
	return Reach
}

func (p Player) origin() store.Character {
	c := p.Hero
	if p.Solo != "" && p.Solo != HeroOnly {
		c.Stats.HP = 0
		for _, pet := range p.Team {
			if pet.ID == p.Solo {
				c.Cell = pet.Cell
				c.Stats.HP = pet.HP
			}
		}
	}
	return c
}

func (a *Arena) swings(p Player, m *Monster, o *Outcome, roll func(int) int) bool {
	swung := false
	hit := func(actor, kind, label string, attr attributes, interval int) {
		id := actor
		if kind == "pet" {
			id = "pet:" + actor
		}
		if a.ready[id] > a.tick || m.HP == 0 {
			return
		}
		a.ready[id] = a.tick + interval
		damage, crit := strike(a.empoweredActor(p.Hero.ID, actor, attr), enemy(m), roll)
		o.strike(Effect{SourceKind: kind, Source: actor, TargetKind: "monster", Target: m.ID}, damage, damage, m.HP, crit)
		if damage > 0 {
			damage = min(m.HP, damage)
			a.credit(m, p)
			m.HP = max(0, m.HP-damage)
		}
		o.say(label + describe(m.Name, damage, crit))
		swung = true
	}
	if p.Solo == "" || p.Solo == HeroOnly {
		s := hero(p.Hero)
		hit(p.Hero.ID, "hero", "", s, cooldown(s.dex))
	}
	for _, pet := range p.Team {
		if pet.HP <= 0 || (p.Solo != "" && p.Solo != pet.ID && !slices.Contains(p.Members, pet.ID)) || distance(pet.Cell, m.Cell) > PetReach(pet.Kind) || !a.line(m.zone, pet.Cell, m.Cell) {
			continue
		}
		s := ally(pet)
		hit(pet.ID, "pet", fmt.Sprintf("宠%d · ", pet.Slot+1), s, pet.interval(s.dex))
	}
	return swung
}

func (a *Arena) retaliate(m *Monster, p Player, o *Outcome, roll func(int) int) bool {
	if m.victimPet == "" {
		return false
	}
	for _, pet := range p.Team {
		if pet.ID != m.victimPet {
			continue
		}
		hp := pet.HP
		if v, ok := o.PetHP[pet.ID]; ok {
			hp = v
		}
		if hp > 0 {
			damage, crit := strike(enemy(m), ally(pet), roll)
			rolled := damage
			damage = min(hp, a.reduce(p.Hero.ID, pet.ID, damage))
			o.strike(Effect{SourceKind: "monster", Source: m.ID, TargetKind: "pet", Target: pet.ID}, rolled, damage, hp, crit)
			hp = max(0, hp-damage)
			o.say(m.Name + "攻击，" + describeDefense(fmt.Sprintf("宠%d", pet.Slot+1), rolled, damage, crit))
			if o.PetHP == nil {
				o.PetHP = map[string]int{}
			}
			o.PetHP[pet.ID] = hp
		}
		if hp == 0 {
			if pet.ID == p.Solo {
				o.Stop = true
			}
			o.say("宠物等待复活")
			m.victim, m.State = "", "return"
		}
		return true
	}
	return false
}
