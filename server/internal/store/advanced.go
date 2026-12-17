package store

type skillTier struct {
	template int
	levels   [3]int
	cost     int
}

// AdvancedSkill returns zeroes for unknown keys, invalid ranks or another class.
func AdvancedSkill(key string, template, rank int) (level, cost int) {
	spec, ok := advanced[key]
	if !ok || CareerKey(template) == "" || rank < 1 || rank > len(spec.levels) || spec.template >= 0 && spec.template != template {
		return 0, 0
	}
	return spec.levels[rank-1], spec.cost * rank
}
