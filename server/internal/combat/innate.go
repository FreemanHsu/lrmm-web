package combat

import (
	"fmt"

	"lrmm/internal/store"
)

// PetAttributes is the combat projection before temporary buffs, including
// permanent mix, equipment and individual bonuses. Do not persist it.
type PetAttributes struct {
	Reach      int `json:"reach"`
	Power      int `json:"power"`
	Dex        int `json:"dex"`
	Aim        int `json:"aim"`
	Luck       int `json:"luck"`
	Armor      int `json:"armor"`
	Base       int `json:"base"`
	Spread     int `json:"spread"`
	CooldownMS int `json:"cooldown_ms"`
}

func (v Companion) Attributes() PetAttributes {
	s := ally(v)
	return PetAttributes{PetReach(v.Kind), s.power, s.dex, s.aim, s.luck, s.armor, s.base, s.spread, v.interval(s.dex) * 1000 / second}
}

// InnateSkill is learned by species and actual level. The active pet's
// owner-capped projection still supplies combat stats and spendable mana.
type InnateSkill struct {
	ID          int    `json:"id"`
	Key         string `json:"key"`
	Name        string `json:"name"`
	Description string `json:"description"`
	Level       int    `json:"level"`
	MP          int    `json:"mp"`
	Range       int    `json:"range"`
	Enemy       bool   `json:"enemy"`
	CooldownMS  int    `json:"cooldown_ms"`
	DurationMS  int    `json:"duration_ms"`
}

// The 1707 race dispatch and SkillData rows 14–21 give the schools, costs
// and clocks. Damage and defenses below are local adaptations to ally().
var innateSchools = [...]struct {
	id                int
	name, description string
	enemy             bool
}{
	{19, "火球术", "投出火球，对单个敌人追加力量与攻击底数伤害。", true},
	{20, "虚弱术", "单体打击，降低本次命中的护甲抵扣。", true},
	{14, "强击术", "短时增强自己的攻击底数，至少增加 1 点。", false},
	{17, "治愈术", "用自身力量与攻击底数恢复自己的生命。", false},
	{16, "抢夺术", "汲取目标生命，按本次实际伤害回复自己。", true},
	{18, "遮蔽术", "自己受到的伤害降低 40%，同类减伤取最高值。", false},
	{21, "大地之力", "对单个敌人发动重击，按技能等级追加伤害。", true},
	{15, "昏迷术", "命中后短暂阻止敌人移动与攻击。", true},
}

const InnateRankLevels = 15

func Innate(race, level int) InnateSkill {
	if race < 0 || race >= len(innateSchools) || level < 1 {
		return InnateSkill{}
	}
	s := innateSchools[race]
	r := min(7, 1+level/InnateRankLevels)
	v := InnateSkill{ID: s.id, Key: "innate", Name: s.name, Description: s.description, Enemy: s.enemy,
		Level: r, MP: [...]int{5, 10, 16, 23, 31, 40, 50}[r-1], Range: 8, CooldownMS: 5000}
	switch s.id {
	case 14:
		v.DurationMS = 2000 + 800*r
	case 15:
		v.DurationMS = 1500 + 500*r
		if r >= 5 {
			v.CooldownMS = 5500
		}
	case 18:
		v.DurationMS = 3000 + 1000*r
	}
	return v
}

func InnatePublication() (rows [8][7]InnateSkill) {
	for race := range rows {
		for i := range rows[race] {
			rows[race][i] = Innate(race, max(1, i*InnateRankLevels))
		}
	}
	return rows
}

func innateClock(pet string) cooldownKey { return cooldownKey{"pet:" + pet, "innate"} }

func (a *Arena) innateTimes(assets store.Assets) map[string]int {
	times := map[string]int{}
	for _, v := range assets.Pets {
		if v.Place == "team" {
			times[v.ID] = max(0, a.cooldowns[innateClock(v.ID)]-a.tick) * 1000 / second
		}
	}
	return times
}

func (p Player) activePet(id string) (Companion, bool) {
	for _, v := range p.Team {
		if id != "" && v.ID == id && v.HP > 0 {
			return v, true
		}
	}
	return Companion{}, false
}

const (
	innateStrike = "innate_strike"
	innateShield = "innate_shield"
)

func (a *Arena) empoweredActor(owner, actor string, attr attributes) attributes {
	if w := a.wards[wardKey{owner, actor, innateStrike}]; w.until > a.tick {
		attr.base += w.flat
	}
	return a.empowered(owner, attr)
}

func (a *Arena) innateSupport(p Player, x cast, v Companion, o *Outcome) {
	s := ally(v)
	expires := a.tick + x.innate.DurationMS*second/1000
	switch x.innate.ID {
	case 14:
		a.wards[wardKey{x.owner, v.ID, innateStrike}] = ward{until: expires, flat: max(1, s.base*x.rank/21)}
	case 17:
		o.say(x.name)
		a.mend(p, x, v, 5+(s.power+s.base)*x.rank/2, o)
		return
	case 18:
		a.wards[wardKey{x.owner, v.ID, innateShield}] = ward{until: expires, percent: 40}
	}
	o.emit(x.effect("effect"))
	o.say(fmt.Sprintf("%s生效 %g 秒", x.name, float64(x.innate.DurationMS)/1000))
}
