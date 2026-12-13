// Package combat advances an authoritative, in-memory encounter by one world
// tick. The caller owns serialization and commits the returned changes.
package combat

import (
	"math/rand/v2"
	"strconv"

	"lrmm/internal/store"
)

const RulesVersion = "combat-v1"

type Rates struct{ Experience, Gold, DropPercent int }

var (
	Standard = Rates{2, 2, 100}
	Classic  = Rates{1, 1, 50}
)

func MaxHP(c store.Character) int { return 100 + 12*(c.Level-1) }
func MaxMP(c store.Character) int { return 50 + 5*(c.Level-1) }

// NextXP is a cumulative threshold. Zero means the level is capped.
func NextXP(level int) int {
	if level < 1 || level >= len(thresholds) {
		return 0
	}
	return thresholds[level]
}

// Gain applies an award exactly once to the supplied character copy. The
// caller persists returned points alongside it in the same transaction.
func Gain(c *store.Character, xp int) int {
	if xp <= 0 {
		return 0
	}
	total, err := strconv.ParseUint(c.Experience, 10, 64)
	if err != nil || ^uint64(0)-total < uint64(xp) {
		return 0
	}
	total += uint64(xp)
	c.Experience = strconv.FormatUint(total, 10)
	before := c.Level
	for NextXP(c.Level) > 0 && total >= uint64(NextXP(c.Level)) {
		c.Level++
	}
	if before != c.Level && c.Stats.HP > 0 {
		c.Stats.HP, c.Stats.MP = MaxHP(*c), MaxMP(*c)
	}
	return (c.Level - before) * 3
}

// Offense and defense are derived per swing so future equipment, pets and
// temporary modifiers need not change persistent base attributes.
type attributes struct {
	power, dex, aim, luck, armor, base, spread, race int
}

func hero(c store.Character) attributes {
	s := c.Stats
	return attributes{s.Str, s.Dex, s.Aim, s.Luck, c.Level/3 + s.Dex/5, 4 + c.Level/2, 3, 2 * c.Type}
}
func enemy(m *Monster) attributes {
	return enemyStats(m, m.spawn != nil && IsBoss(m.zone, m.Kind))
}
func enemyStats(m *Monster, boss bool) attributes {
	l := m.Level
	base := 2 + l/2
	armor := l / 6
	if l > 20 {
		base += l / 5
		if boss {
			base += l / 3
			armor += l / 10
		}
	}
	if m.Weakened {
		base -= m.penalty
	}
	return attributes{3 + l/2, 4 + l/3, 4 + l/3, 3 + l/3, armor, base, 2, m.race}
}

func cooldown(dex int) int { return max(7, 23-dex/2) }
func diceCount(d int) int {
	switch {
	case d <= -10:
		return -4
	case d <= -8:
		return -3
	case d <= -6:
		return -2
	case d <= -4:
		return -1
	case d <= 2:
		return 0
	case d <= 4:
		return 1
	default:
		return 2
	}
}

// Source formula and local mapping are documented in README.md.
func baseDamage(a, b attributes, roll func(int) int) int {
	value := a.base + roll(a.spread+1) + (2*a.power+a.aim/2-b.aim)/5
	for n := diceCount(a.luck - b.luck); n != 0; {
		if n < 0 {
			value -= 1 + roll(2)
			n++
		} else {
			value += 1 + roll(2)
			n--
		}
	}
	return max(1, min(65535, value))
}

func strike(a, b attributes, roll func(int) int) (damage int, crit bool) {
	if roll(100) >= max(55, min(98, 90+2*(a.aim-b.dex))) {
		return 0, false
	}
	damage = max(1, baseDamage(a, b, roll)-b.armor)
	if (a.race+1)%8 == b.race {
		damage = (damage*6 + 4) / 5
	}
	crit = roll(100) < min(40, 3+a.luck)
	if crit {
		damage += max(1, damage/2)
	}
	return min(65535, damage), crit
}

type drop struct{ kind, percent int }

func loot(table []drop, rates Rates, random *rand.Rand) []int {
	return rollLoot(table, rates, random.IntN)
}

func rollLoot(table []drop, rates Rates, draw func(int) int) []int {
	var items []int
	for _, entry := range table {
		if draw(10000) < entry.percent*rates.DropPercent {
			items = append(items, entry.kind)
		}
	}
	return items
}
