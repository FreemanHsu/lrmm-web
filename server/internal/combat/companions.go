package combat

import (
	"fmt"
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
	return attributes{3 + l/2 + bonus, 4 + l/3, 5 + l/3, 3 + l/4, l / 6, 3 + l/2, 2, p.Race}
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
	hit := func(actor, kind, label string, attr attributes) {
		id := actor
		if kind == "pet" {
			id = "pet:" + actor
		}
		if a.ready[id] > a.tick || m.HP == 0 {
			return
		}
		a.ready[id] = a.tick + cooldown(attr.dex)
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
		hit(p.Hero.ID, "hero", "", hero(p.Hero))
	}
	for _, pet := range p.Team {
		if pet.HP <= 0 || (p.Solo != "" && p.Solo != pet.ID && !slices.Contains(p.Members, pet.ID)) || distance(pet.Cell, m.Cell) > Reach || !a.line(m.zone, pet.Cell, m.Cell) {
			continue
		}
		hit(pet.ID, "pet", fmt.Sprintf("宠%d · ", pet.Slot+1), ally(pet))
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
