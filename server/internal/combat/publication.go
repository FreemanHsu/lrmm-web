package combat

import (
	"fmt"
	"lrmm/internal/maps"
	"lrmm/internal/tuning"
)

type Encounter struct {
	Zone                    string
	Layer                   int
	Cell                    maps.Cell
	Kind, Level, HP, XP, GP int
	Drops                   [][2]int
	Boss                    bool
}
type Ability struct {
	Key, Name           string
	MP, Range, Cooldown int
}

func Publication(atlas *maps.Atlas) ([]Encounter, []Ability, error) {
	rows := []Encounter{}
	for _, v := range fieldSpawns() {
		if !atlas.Valid(maps.Position{Map: v.zone, Cell: v.home, Layer: v.layer}) || v.kind <= 0 || v.level < 1 || v.level > 200 || v.hp <= 0 || v.xp < 1 || v.gold < 0 {
			return nil, nil, fmt.Errorf("invalid spawn %s/%d", v.zone, v.kind)
		}
		x := Encounter{v.zone, v.layer, v.home, v.kind, v.level, v.hp, v.xp, v.gold, nil, IsBoss(v.zone, v.kind)}
		for _, d := range v.drops {
			if d.percent < 1 || d.percent > 100 {
				return nil, nil, fmt.Errorf("invalid drop %d", d.kind)
			}
			x.Drops = append(x.Drops, [2]int{d.kind, d.percent})
		}
		rows = append(rows, x)
	}
	skills := []Ability{}
	keys := map[string]bool{}
	for _, s := range append(append(spells[:], specializations[:]...), advancedSpells[:]...) {
		if keys[s.key] || s.key == "" || s.name == "" || s.mp <= 0 || s.cooldownMS <= 0 {
			return nil, nil, fmt.Errorf("invalid skill %s", s.key)
		}
		keys[s.key] = true
		skills = append(skills, Ability{s.key, s.name, s.mp, s.reach, s.cooldownMS})
	}
	return rows, skills, nil
}
func (a *Arena) Configure(v tuning.Values) {
	a.rates = Rates{Experience: v.Experience, Gold: v.Gold, DropPercent: v.DropPercent}
}
