package pets

import (
	"crypto/rand"
	"lrmm/internal/store"
)

type archetype struct {
	role, affinity string
	hp, mp, power  int
}

// Percent weights cap the IV adjustment at eight percent of each baseline.
// The zero value preserves all legacy stat curves.
var roles = [8]archetype{
	{"突击", "焰息", 75, 60, 100},
	{"疗养", "舔伤", 85, 100, 60},
	{"追猎", "焰息", 65, 85, 100},
	{"铁壁", "甲壳", 100, 65, 75},
	{"支援", "舔伤", 75, 100, 70},
	{"爆发", "焰息", 60, 100, 90},
	{"护卫", "甲壳", 100, 80, 60},
	{"强攻", "焰息", 80, 55, 100},
}

func role(kind int) archetype { return roles[Race(kind)] }
func adjust(base, iv, weight int) int {
	return base * iv * weight / 10000
}
func limits(kind, level, iv int) (int, int) {
	r := role(kind)
	hp, mp := maxHP(level), maxMP(level)
	return hp + adjust(hp, iv, r.hp), mp + adjust(mp, iv, r.mp)
}

// Pass the effective, owner-capped pet. Do not change the permanent mix bonus.
func PowerBonus(e store.Pet) int {
	return adjust(3+e.Level/2, e.IV, role(e.Kind).power)
}

func randomIV() int {
	var buf [1]byte
	for {
		rand.Read(buf[:])
		if buf[0] != 255 {
			return int(buf[0])%17 - 8
		}
	}
}

func randomTraits() [2]byte {
	var traits [2]byte
	rand.Read(traits[:])
	return traits
}

func newborn(kind, slot, level, bonus int) store.Pet {
	p := create(kind, slot, level, bonus)
	p.IV = drawIV()
	// These draws are independent of IV. Neither sex nor origin modifies combat.
	traits := drawTraits()
	p.Focus = [...]string{"力", "敏", "准", "运"}[traits[0]%4]
	p.Sex = [...]string{"雄", "雌"}[traits[1]%2]
	// Single-sex rows in the local table. The polarity is a local convention.
	switch kind {
	case 387:
		p.Sex = "雄"
	case 388, 457:
		p.Sex = "雌"
	}
	p.Origin = "合成"
	p.MaxHP, p.MaxMP = limits(kind, level, p.IV)
	p.HP, p.MP = p.MaxHP, p.MaxMP
	return p
}
