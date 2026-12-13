package combat

// PlannedXP is the rule-table XP before the server experience multiplier.
// Only for new Lv21+ content. The final tier uses the last real increment.
func PlannedXP(level int) int {
	level = min(199, max(1, level))
	return max(1, (NextXP(level)-NextXP(level-1))/(2*(18+level/5)))
}

// RouteXP preserves the authored base (including boss premium), then applies
// the server rate once. Call before growth.SplitParty with the lowest eligible
// hero. A stale zone cannot grant more than its native budget after 20 levels.
func RouteXP(base, monster, lowest, rate int) int {
	if base <= 0 || rate <= 0 {
		return 0
	}
	if monster <= 20 || lowest <= 0 {
		return base * rate
	}
	owner := min(199, lowest)
	if owner-monster > 20 {
		return base * rate / 5
	}
	percent := 100
	if monster-owner > 5 {
		percent = max(10, 100-6*(monster-owner-5))
	}
	if owner > monster {
		percent = max(20, 100-4*(owner-monster))
	}
	native := PlannedXP(monster)
	// Avoid multiplying the two large absolute XP amounts. Authored premium
	// is quantized to basis points, preserving normal and boss multipliers.
	premium := base * 10000 / native
	adjusted := PlannedXP(owner) * premium / 10000
	if owner < 21 {
		adjusted = min(adjusted, PlannedXP(owner))
		percent = 10
	}
	return max(1, adjusted*rate*percent/100)
}
