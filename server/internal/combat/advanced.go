package combat

import (
	"fmt"
	"lrmm/internal/maps"
	"lrmm/internal/store"
)

func advancedSpell(key string, template int) (spell, bool) {
	if store.SkillRequirement(key, template, 1) > 0 {
		for _, s := range advancedSpells {
			if s.key == key {
				return s, true
			}
		}
	}
	return spell{}, false
}

// The roster is authoritative. Eligibility does not require a rare species.
func PetSkillEnabled(key string, species int) bool {
	switch key {
	case "bite", "pet_mend", "pet_shell", "pet_flame":
		return species > 0
	}
	return false
}

type wardKey struct{ owner, pet, skill string }
type ward struct{ until, percent, flat int }

func (a *Arena) protect(owner, pet, key string, seconds, percent, flat int) {
	a.wards[wardKey{owner, pet, key}] = ward{a.tick + seconds*second, percent, flat}
}

// Overlapping percentage reductions never add. Guard is spent on the next hit.
func (a *Arena) reduce(owner, pet string, damage int) int {
	if damage <= 0 || len(a.wards) == 0 {
		return damage
	}
	pct, flat := 0, 0
	for _, key := range [...]string{"guard", "pet_shell", "sanctuary", "barrier", innateShield} {
		k := wardKey{owner, pet, key}
		if w, ok := a.wards[k]; ok && w.until > a.tick {
			pct = max(pct, w.percent)
			flat = max(flat, w.flat)
			if key == "guard" {
				delete(a.wards, k)
			}
		}
	}
	return max(0, damage-damage*pct/100-flat)
}

func (a *Arena) eachPet(p Player, reach int, fn func(Companion)) {
	for _, v := range p.Team {
		if v.HP > 0 && distance(p.Hero.Cell, v.Cell) <= reach && a.line(p.Hero.Map, p.Hero.Cell, v.Cell) {
			fn(v)
		}
	}
}
func (a *Arena) mend(p Player, x cast, v Companion, n int, o *Outcome) {
	if o.PetHP == nil {
		o.PetHP = map[string]int{}
	}
	hp := min(v.MaxHP, v.HP+n)
	o.PetHP[v.ID] = hp
	if hp > v.HP {
		a.creditHeal(p, v.ID)
	}
	o.healing(x, "pet", v.ID, hp-v.HP)
	o.say(fmt.Sprintf("宠%d +%d HP", v.Slot+1, hp-v.HP))
}

func (a *Arena) support(p Player, x cast, o *Outcome) bool {
	id, r := p.Hero.ID, x.rank
	switch x.key {
	case "guard":
		a.protect(id, "", x.key, 5, 20+15*r, 0)
	case "barrier":
		a.protect(id, "", x.key, 8, 0, MaxHP(p.Hero)*r/100)
	case "sanctuary":
		a.protect(id, "", x.key, 6, 15+10*r, 0)
		a.eachPet(p, x.reach, func(v Companion) { a.protect(id, v.ID, x.key, 6, 15+10*r, 0) })
	case "rally":
		a.healOwner(p, x, o, (MaxHP(p.Hero)-o.HP)*(r+1)/10)
		a.eachPet(p, x.reach, func(v Companion) { a.mend(p, x, v, (v.MaxHP-v.HP)*(r+1)/10, o) })
		return true
	case "pet_mend", "pet_shell":
		for _, v := range p.Team {
			if v.ID != x.petID || v.HP <= 0 {
				continue
			}
			if x.key == "pet_mend" {
				pct := 10 + 5*r
				if v.Race == 1 || v.Race == 4 {
					pct += 5
				}
				o.say(x.name)
				a.mend(p, x, v, v.MaxHP*pct/100, o)
				return true
			}
			pct := 10 + 10*r
			if v.Race == 3 || v.Race == 6 {
				pct += 10
			}
			a.protect(id, v.ID, x.key, 8, pct, 0)
		}
	default:
		return false
	}
	o.emit(x.effect("effect"))
	o.say(x.name + "生效")
	return true
}

// A single resolved hit still uses the normal resistance, credit and reward paths.
func (a *Arena) advancedImpact(x cast, attr attributes, m *Monster, damage int, o *Outcome) (int, bool) {
	r := x.rank
	switch x.key {
	case "twin_slash":
		bonus := damage * 15 * (r + 1) / 100
		if m.Weakened {
			bonus *= 2
		}
		damage += bonus
	case "palm_strike":
		m.nextHit = max(m.nextHit, a.tick+(1+r)*second)
	case "frost_arrow", "snare":
		m.rootUntil = max(m.rootUntil, a.tick+(1+r)*second)
		if x.key == "snare" {
			o.say(m.Name + "被绊索定身")
			return 0, true
		}
	case "silence":
		m.Weakened = true
		m.weakUntil = a.tick + 6*second
		m.penalty = max(1, m.Level*(1+r)/20)
		m.nextHit = max(m.nextHit, a.tick+2*second)
		o.say(m.Name + "被封喉")
		return 0, true
	case "pet_flame":
		factor := 2
		switch attr.race {
		case 0, 2, 5, 7:
			factor = 3
		}
		damage += x.casterLevel * factor * (r + 1) / 10
	case "purge":
		if m.Weakened {
			damage += m.Level * (1 + r) / 2
			m.Weakened = false
			m.weakUntil = 0
			m.penalty = 0
		}
	case "rupture":
		damage += min((m.MaxHP-m.HP)*r/20, attr.power*r)
	case "whirlwind":
		damage += attr.power * (1 + r) / 4
	case "countershot":
		if m.victim == x.owner {
			damage += attr.aim * (1 + r) / 2
		}
	case "comet":
		bonus := x.maxMP * (1 + r) / 20
		if m.HP == m.MaxHP {
			bonus *= 2
		}
		damage += bonus
	}
	return damage, false
}

func splashCenter(x cast, m *Monster) maps.Cell {
	if x.key == "whirlwind" {
		return x.origin
	}
	return m.Cell
}
