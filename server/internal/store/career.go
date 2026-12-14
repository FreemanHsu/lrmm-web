package store

import (
	"lrmm/internal/growth"
	"strconv"
)

// CapXP is the cumulative Lv199 -> Lv200 threshold from the frozen catalog.
// Combat tests pin it to NextXP(199). Awards at the cap still accrue as uint64.
const CapXP uint64 = 1965490000000000

func CareerKey(template int) string {
	keys := [...]string{"cleave", "siphon", "pierce", "renewal"}
	if template < 0 || template >= len(keys) {
		return ""
	}
	return keys[template]
}

// SkillRequirement is shared by admission and the durable skill ledger.
func SkillRequirement(key string, template, rank int) int {
	if rank < 1 || rank > 3 || CareerKey(template) == "" {
		return 0
	}
	switch key {
	case "fireball", "heal", "nova", "chorus", "focus", "weaken", "stun", "bite":
		return rank
	case CareerKey(template):
		return [...]int{0, 21, 60, 120}[rank]
	}
	level, _ := AdvancedSkill(key, template, rank)
	return level
}

func validProgress(h Character) bool {
	xp, err := strconv.ParseUint(h.Experience, 10, 64)
	return err == nil && strconv.FormatUint(xp, 10) == h.Experience &&
		h.Level >= 1 && h.Level <= growth.MaxLevel && (h.Level < growth.MaxLevel || xp >= CapXP)
}

func validSkills(h Character, prior, next map[string]int) bool {
	for key, rank := range prior {
		if next[key] < rank {
			return false
		}
	}
	points := h.Level * 2
	for key, rank := range next {
		level := SkillRequirement(key, h.Type, rank)
		if level == 0 || level > h.Level || rank > prior[key]+1 {
			return false
		}
		points -= rank
	}
	return points >= 0
}
