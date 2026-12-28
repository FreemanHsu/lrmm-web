package combat

import (
	"fmt"
	stdmaps "maps"
	"strconv"

	"lrmm/internal/maps"
	"lrmm/internal/store"
	"lrmm/internal/tuning"
)

const (
	SkillsVersion = "skills-v2"
	maxRank       = 3
	castTicks     = 600 * second / 1000
)

type spell struct {
	key, name, description string
	mp, reach, cooldownMS  int
	enemy, pet             bool
}

var spells = [...]spell{
	{"fireball", "火球术", "单体火焰伤害，每级提高威力。", 15, 8, 5500, true, false},
	{"heal", "治疗术", "为自己恢复 30/45/60 HP。", 6, 0, 3000, false, false},
	{"nova", "烈焰风暴", "以目标为中心，4 格内溅射半伤，次要目标至少保留 1 HP。", 12, 5, 6000, true, false},
	{"chorus", "生命合唱", "为自己与 5 格内存活的出战宠物各恢复 20/30/40 HP。", 10, 5, 5000, false, false},
	{"focus", "战意", "自己与出战宠物的攻击底数增加 3/6/9，持续 10 秒。", 7, 0, 12000, false, false},
	{"weaken", "虚弱术", "目标攻击底数降低 2/4/6，持续 8 秒。", 5, 5, 9000, true, false},
	{"stun", "震慑", "令目标停止移动与攻击 2/3/4 秒。", 6, 5, 8000, true, false},
	{"bite", "宠物猛咬", "指定出战宠物消耗自身 MP 猛咬目标，每级提高威力。", 4, 5, 3500, true, true},
}

var specializations = [...]spell{
	{"cleave", "破阵斩", "迪特专属，斩击追加 60/90/120% 力量与 15 点伤害。", 18, 5, 4500, true, false},
	{"siphon", "回生拳", "简专属，按实际伤害的 40/60/80% 回复自身生命。", 16, 5, 5000, true, false},
	{"pierce", "穿云箭", "芬莉专属，远射追加 50/75/100% 准确与目标护甲值。", 17, 8, 4500, true, false},
	{"renewal", "星泉", "波伊专属，自身和 5 格内存活出战宠物各恢复最大生命的 12/18/24%。", 23, 5, 8500, false, false},
}

func knownSpell(key string, template int) (spell, bool) {
	if key != "" && key == store.CareerKey(template) {
		return specializations[template], true
	}
	if s, ok := lookupSpell(key); ok {
		return s, true
	}
	return advancedSpell(key, template)
}

func lookupSpell(key string) (spell, bool) {
	for _, s := range spells {
		if s.key == key {
			return s, true
		}
	}
	return spell{}, false
}

type cast struct {
	spell
	innate              InnateSkill
	rank, due           int
	target, petID, zone string
	origin              maps.Cell
	owner               string
	maxMP, casterLevel  int
}

type cooldownKey struct{ owner, key string }
type boost struct{ rank, until int }

func points(c store.Character, assets store.Assets) int {
	n := c.Level * 2
	for _, rank := range assets.Skills {
		n -= rank
	}
	return max(0, n)
}

func training(key string, template, rank int) (level, cost int) {
	if rank >= maxRank {
		return 0, 0
	}
	if lv, fee := store.AdvancedSkill(key, template, rank+1); lv > 0 {
		return lv, tuning.Scale(fee, tuning.Current().SkillPercent)
	}
	level = store.SkillRequirement(key, template, rank+1)
	if key == store.CareerKey(template) {
		return level, tuning.Scale([...]int{200, 600, 1200}[rank], tuning.Current().SkillPercent)
	}
	return level, tuning.Scale((rank+1)*10, tuning.Current().SkillPercent)
}

// Learn mutates only the caller's candidate change after all checks pass.
func Learn(ch *store.Change, key string) string {
	s, ok := knownSpell(key, ch.Hero.Type)
	if !ok {
		return "INVALID_SKILL"
	}
	rank := ch.Assets.Skills[key]
	if rank >= maxRank {
		return "SKILL_MAX"
	}
	level, cost := training(s.key, ch.Hero.Type, rank)
	if ch.Hero.Level < level {
		return "LEVEL_LOW"
	}
	if points(ch.Hero, ch.Assets) == 0 {
		return "NO_SKILL_POINTS"
	}
	gold, err := strconv.ParseUint(ch.Hero.Gold, 10, 64)
	if err != nil || gold < uint64(cost) {
		return "INSUFFICIENT_GOLD"
	}
	ch.Hero.Gold = strconv.FormatUint(gold-uint64(cost), 10)
	ch.Assets.BoundGold -= min(cost, ch.Assets.BoundGold)
	if ch.Assets.Skills == nil {
		ch.Assets.Skills = map[string]int{}
	}
	ch.Assets.Skills[key] = rank + 1
	ch.Op.Result = fmt.Sprintf("%s升至 %d 级，消耗 1 技能点、%d GP", s.name, rank+1, cost)
	return ""
}

func ceilSeconds(ticks int) int { return (max(0, ticks) + second - 1) / second }

// Skills is private to the owner. Durations use seconds unless suffixed _ms.
func (a *Arena) Skills(c store.Character, assets store.Assets) map[string]any {
	rows := make([]map[string]any, 0, len(spells))
	levels := stdmaps.Clone(assets.Skills)
	if levels == nil {
		levels = map[string]int{}
	}
	visible := spells[:]
	if store.CareerKey(c.Type) != "" {
		visible = append(visible, specializations[c.Type])
		for _, s := range advancedSpells {
			if store.SkillRequirement(s.key, c.Type, 1) > 0 {
				visible = append(visible, s)
			}
		}
	}
	for _, s := range visible {
		rank := levels[s.key]
		level, cost := training(s.key, c.Type, rank)
		left := max(0, a.cooldowns[cooldownKey{c.ID, s.key}]-a.tick)
		rows = append(rows, map[string]any{
			"key": s.key, "name": s.name, "description": s.description, "level": rank, "max_level": maxRank,
			"required_level": level, "mp": s.mp, "cost": cost, "range": s.reach, "cooldown": float64(s.cooldownMS) / 1000,
			"cooldown_ms": s.cooldownMS, "remaining": ceilSeconds(left), "remaining_ms": left * 1000 / second, "pet": s.pet, "enemy": s.enemy,
		})
	}
	pending := a.casts[c.ID]
	return map[string]any{"version": SkillsVersion, "levels": levels, "points": points(c, assets), "rows": rows,
		"innate_ms": a.innateTimes(assets),
		"casting":   pending.key, "cast_ms": max(0, pending.due-a.tick) * 1000 / second, "buff_seconds": ceilSeconds(a.boosts[c.ID].until - a.tick)}
}

// Cast reserves the single owner channel and spends MP at admission. The
// caller commits this Arena clone together with ch before publishing either.
func (a *Arena) Cast(ch *store.Change, p Player, key, target, petID string) string {
	s, ok := knownSpell(key, ch.Hero.Type)
	if !ok && key != "innate" {
		return "INVALID_SKILL"
	}
	id := ch.Hero.ID
	if id == "" || p.Hero.ID != id || p.Paused || ch.Hero.Stats.HP <= 0 {
		return "INVALID_STATE"
	}
	rank := ch.Assets.Skills[key]
	if key != "innate" && (rank < 1 || rank > maxRank || ch.Hero.Level < store.SkillRequirement(key, ch.Hero.Type, rank)) {
		return "SKILL_UNLEARNED"
	}
	if _, busy := a.casts[id]; busy {
		return "CAST_BUSY"
	}
	cd := cooldownKey{id, key}
	if (s.pet || key == "innate") != (petID != "") {
		return "INVALID_PET"
	}
	var innate InnateSkill
	mp := &ch.Hero.Stats.MP
	p.Hero, p.Solo = ch.Hero, petID
	if petID != "" {
		var caster *store.Pet
		for i := range ch.Assets.Pets {
			v := &ch.Assets.Pets[i]
			if v.ID == petID && v.Place == "team" && v.HP > 0 {
				caster = v
				break
			}
		}
		if caster == nil || p.origin().Stats.HP <= 0 {
			return "INVALID_PET"
		}
		if key == "innate" {
			v, live := p.activePet(petID)
			if !live || v.Kind != caster.Kind || caster.Kind <= 0 {
				return "INVALID_PET"
			}
			innate = Innate(v.Race, caster.Level)
			if innate.ID == 0 {
				return "INVALID_PET"
			}
			rank = innate.Level
			s = spell{key, innate.Name, innate.Description, innate.MP, innate.Range, innate.CooldownMS, innate.Enemy, true}
			cd = innateClock(petID)
		} else if key != "bite" && !PetSkillEnabled(key, caster.Kind) {
			return "INVALID_PET"
		}
		mp = &caster.MP
	}
	if a.cooldowns[cd] > a.tick {
		return "SKILL_COOLDOWN"
	}
	if s.enemy != (target != "") {
		return "INVALID_TARGET"
	}
	if s.enemy {
		m := a.inRange(p.origin(), target, s.reach)
		if m == nil || distance(p.Hero.Cell, m.Cell) > contributionRange {
			return "INVALID_TARGET"
		}
	}
	if *mp < s.mp {
		return "INSUFFICIENT_MP"
	}
	*mp -= s.mp
	a.cooldowns[cd] = a.tick + s.cooldownMS*second/1000
	a.casts[id] = cast{spell: s, innate: innate, rank: rank, due: a.tick + castTicks, target: target, petID: petID, zone: ch.Hero.Map, origin: ch.Hero.Cell, owner: id, maxMP: MaxMP(ch.Hero)}
	ch.Op.Result = fmt.Sprintf("正在施放%s，消耗 %d MP", s.name, s.mp)
	return ""
}

// Interrupt never refunds an accepted cast, and never clears cooldowns.
func (a *Arena) Interrupt(id string) bool {
	_, ok := a.casts[id]
	delete(a.casts, id)
	return ok
}

func (a *Arena) expire(players []Player) {
	for k, w := range a.wards {
		if w.until <= a.tick {
			delete(a.wards, k)
		}
	}
	for k, until := range a.cooldowns {
		if until <= a.tick {
			delete(a.cooldowns, k)
		}
	}
	for id, b := range a.boosts {
		if b.until <= a.tick {
			delete(a.boosts, id)
		}
	}
	for id := range a.casts {
		online := false
		for _, p := range players {
			if p.Hero.ID == id {
				online = true
				break
			}
		}
		if !online {
			a.Interrupt(id)
		}
	}
	for m := range a.advancing() {
		if m.stunUntil <= a.tick {
			m.Stunned = false
		}
		if m.weakUntil <= a.tick {
			m.Weakened = false
		}
	}
}

func (a *Arena) empowered(id string, attr attributes) attributes {
	attr.base += 3 * a.boosts[id].rank
	return attr
}

func (a *Arena) resolve(p Player, x cast, o *Outcome, roll func(int) int) *Monster {
	c := p.Hero
	p.Solo = x.petID
	if c.Map != x.zone || c.Cell != x.origin || c.Stats.HP <= 0 || p.Rest || p.origin().Stats.HP <= 0 {
		a.Interrupt(c.ID)
		o.emit(x.effect("interrupt"))
		o.say(x.name + "施法中断")
		return nil
	}
	if a.tick < x.due {
		return nil
	}
	a.Interrupt(c.ID)
	if x.innate.ID != 0 && !x.enemy {
		if v, ok := p.activePet(x.petID); ok {
			a.innateSupport(p, x, v, o)
		}
		return nil
	}
	if a.support(p, x, o) {
		return nil
	}
	switch x.key {
	case "focus":
		a.boosts[c.ID] = boost{x.rank, a.tick + 10*second}
		o.emit(x.effect("effect"))
		o.say("战意生效 10 秒")
		return nil
	case "heal", "chorus", "renewal":
		a.heal(p, x, o)
		return nil
	}
	m := a.inRange(p.origin(), x.target, x.reach)
	if m == nil || !p.present(m) {
		o.emit(x.effect("interrupt"))
		o.say(x.name + "施法中断，目标失效或超距")
		return nil
	}
	attr := hero(c)
	if x.pet {
		for _, v := range p.Team {
			if v.ID == x.petID {
				attr = ally(v)
				x.casterLevel = v.Level
				break
			}
		}
	}
	attr = a.empoweredActor(c.ID, x.petID, attr)
	before := m.HP
	if a.impact(x, attr, m, o, roll, false) {
		if x.innate.ID == 16 {
			if v, ok := p.activePet(x.petID); ok {
				a.mend(p, x, v, before-m.HP, o)
			}
		}
		if x.key == "tide" {
			n := (before - m.HP) * (1 + x.rank) / 10
			a.healOwner(p, x, o, n)
			a.eachPet(p, 5, func(v Companion) { a.mend(p, x, v, n, o) })
		}
		if x.key == "siphon" {
			a.healOwner(p, x, o, (before-m.HP)*(1+x.rank)/5)
		}
		a.credit(m, p)
	}
	if x.key == "nova" || x.key == "whirlwind" || x.key == "snare" {
		center := splashCenter(x, m)
		group := a.zone(m.zone)
		for i := range group {
			v := &group[i]
			if v == m || v.HP <= 0 || v.zone != m.zone || distance(center, v.Cell) > 4 || !a.line(m.zone, center, v.Cell) {
				continue
			}
			if a.impact(x, attr, v, o, roll, true) {
				a.credit(v, p)
			}
			a.alert(v, c.ID, "", 7)
		}
	}
	return m
}

func (a *Arena) healOwner(p Player, x cast, o *Outcome, n int) {
	before := o.HP
	o.HP = min(MaxHP(p.Hero), before+n)
	if o.HP > before {
		a.creditHeal(p, "")
	}
	o.healing(x, "hero", p.Hero.ID, o.HP-before)
	o.say(fmt.Sprintf("%s · 自身 +%d HP", x.name, o.HP-before))
}

func (a *Arena) heal(p Player, x cast, o *Outcome) {
	n := 15 * (1 + x.rank)
	if x.key == "chorus" {
		n = 10 * (1 + x.rank)
	}
	if x.key == "renewal" {
		n = MaxHP(p.Hero) * 6 * (1 + x.rank) / 100
	}
	a.healOwner(p, x, o, n)
	if x.key != "chorus" && x.key != "renewal" {
		return
	}
	o.PetHP = map[string]int{}
	for _, v := range p.Team {
		if v.HP <= 0 || distance(p.Hero.Cell, v.Cell) > x.reach || !a.line(p.Hero.Map, p.Hero.Cell, v.Cell) {
			continue
		}
		if x.key == "renewal" {
			n = v.MaxHP * 6 * (1 + x.rank) / 100
		}
		hp := min(v.MaxHP, v.HP+n)
		o.PetHP[v.ID] = hp
		if hp > v.HP {
			a.creditHeal(p, v.ID)
		}
		o.healing(x, "pet", v.ID, hp-v.HP)
		o.say(fmt.Sprintf("宠%d +%d HP", v.Slot+1, hp-v.HP))
	}
}

func (a *Arena) impact(x cast, attr attributes, m *Monster, o *Outcome, roll func(int) int, splash bool) bool {
	e := x.effect("effect")
	e.Target = m.ID
	defender := enemy(m)
	if x.innate.ID == 20 {
		defender.armor = max(0, defender.armor-x.rank)
	}
	damage, crit := strike(attr, defender, roll)
	if damage == 0 {
		e.Kind = "miss"
		o.emit(e)
		o.say(x.name + "落空，" + m.Name + "闪避")
		return false
	}
	if roll(100) < 12 {
		e.Kind = "guard"
		o.emit(e)
		o.say(m.Name + "抵挡了" + x.name)
		return false
	}
	switch x.key {
	case "innate":
		switch x.innate.ID {
		case 15:
			m.Stunned = true
			m.stunUntil = max(m.stunUntil, a.tick+x.innate.DurationMS*second/1000)
			o.emit(e)
			o.say(fmt.Sprintf("%s昏迷 %g 秒", m.Name, float64(x.innate.DurationMS)/1000))
			return true
		case 16:
			// Drain replaces the ordinary damage roll, including its critical bonus.
			crit = false
			damage = max(1, (attr.power+attr.base)*x.rank/9)
		case 19, 20, 21:
			damage += (attr.power + attr.base) * x.rank / 6
		}
	case "stun":
		o.emit(e)
		m.Stunned = true
		m.stunUntil = max(m.stunUntil, a.tick+(1+x.rank)*second)
		o.say(fmt.Sprintf("%s被震慑 %d 秒", m.Name, 1+x.rank))
		return true
	case "weaken":
		o.emit(e)
		m.Weakened = true
		m.weakUntil = a.tick + 8*second
		m.penalty = 2 * x.rank
		o.say(m.Name + "陷入虚弱 8 秒")
		return true
	case "cleave":
		damage += 15 + attr.power*3*(1+x.rank)/10
	case "pierce":
		damage += enemy(m).armor + attr.aim*(1+x.rank)/4
	case "fireball":
		damage += 10 * x.rank
	case "nova":
		damage += 5 * x.rank
	case "bite":
		damage += 7 * x.rank
	}
	damage, control := a.advancedImpact(x, attr, m, damage, o)
	if control {
		o.emit(e)
		return true
	}
	if splash {
		damage = min(m.HP-1, damage/2)
		if damage == 0 {
			o.say(m.Name + "溅射保留 1 HP")
			return false
		}
	}
	damage = min(damage, m.HP)
	o.strike(e, damage, damage, m.HP, crit)
	m.HP -= damage
	o.say(fmt.Sprintf("%s · %s", x.name, describe(m.Name, damage, crit)))
	return true
}
