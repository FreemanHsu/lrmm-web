// Package growth computes rewards and battle projections without mutating
// persistent characters, pets, or random streams.
package growth

import "math"

const (
	Version        = "growth-v1"
	MaxLevel       = 200
	ownerAllowance = 2
	petPoolDivisor = 4
	curveDivisor   = 8
)

// OwnerRequired is the first owner level that releases the full combat projection.
func OwnerRequired(actual int) int { return max(1, actual-ownerAllowance) }

// EffectiveLevel never changes ownership, actual level or stored XP.
func EffectiveLevel(owner, actual int) int {
	if owner < 1 || actual < 1 {
		return 0
	}
	return min(actual, min(owner, MaxLevel)+ownerAllowance, MaxLevel)
}

// Project rounds positive HP/MP up so a wounded pet remains alive. Its
// arguments are bounded pet stats, with effectiveMax <= actualMax.
func Project(current, actualMax, effectiveMax int) int {
	if current <= 0 || effectiveMax <= 0 || actualMax <= 0 {
		return 0
	}
	return (min(current, actualMax)*effectiveMax-1)/actualMax + 1
}

// Restore converts a changed combat value back to durable units. If no
// damage or healing took place, retain the exact historical fraction.
func Restore(current, actualMax, effectiveMax, after int) int {
	if effectiveMax <= 0 || actualMax <= 0 || after == Project(current, actualMax, effectiveMax) {
		return current
	}
	return min(max(0, after), effectiveMax) * actualMax / effectiveMax
}

// PetNextXP returns the incremental requirement for the current level.
// heroNext supplies the cumulative hero threshold, zero at level 0 and
// the cap. The old 10*level floor keeps every legal v0.3 remainder valid.
func PetNextXP(level int, heroNext func(int) int) int {
	if level < 1 || level >= MaxLevel {
		return 0
	}
	delta := heroNext(level) - heroNext(level-1)
	return max(10*level, 1+(delta-1)/curveDivisor)
}

// Advance consumes XP for one eligible living pet. Subtract each remaining
// threshold before adding to progress so even a MaxInt award is safe.
func Advance(level, progress, award int, heroNext func(int) int) (int, int) {
	if level < 1 || progress < 0 || award <= 0 {
		return level, progress
	}
	for level < MaxLevel {
		needed := PetNextXP(level, heroNext) - progress
		if needed <= 0 {
			return level, progress
		}
		if award < needed {
			return level, progress + award
		}
		award -= needed
		level++
		progress = 0
	}
	return level, progress
}

// SplitXP divides one character's kill share. Pass participating pets in
// stable slot order and advance cursor only on committed kills.
func SplitXP(xp, petCount, cursor int) (hero int, pets []int) {
	if xp < 0 || petCount < 0 || petCount > 3 || cursor < 0 {
		return 0, nil
	}
	if petCount == 0 {
		return xp, nil
	}
	pool := xp / petPoolDivisor
	pets = make([]int, petCount)
	for i := range pets {
		pets[i] = portion(pool, petCount, cursor, i)
	}
	return xp - pool, pets
}

// Practice is a floor per eligible companion on a positive kill share.
// It depends on the quarry, never on the trainee's level. Stop scaling at
// the first fusion tier so the regular XP curve takes over at high levels.
func Practice(kind int) int {
	l := min(20, Species(kind).Base)
	if l < 1 {
		return 0
	}
	return 2 + 3*l*(l-1)/4
}

// KillXP preserves the hero's debited pool and the party's original split.
// A separate training award tops up each participant to the practice floor.
func KillXP(kind, xp, count, cursor int) (int, []int) {
	hero, shares := SplitXP(xp, count, cursor)
	if xp > 0 {
		floor := Practice(kind)
		for i := range shares {
			shares[i] = max(shares[i], floor)
		}
	}
	return hero, shares
}

type Share struct{ XP, GP int }

// SplitParty applies the multiplier once to the eligible group's base XP.
// The caller freezes eligibility, base reward and member order at death.
// GP has no multiplier. Invalid or overflowing settlements return nil.
func SplitParty(xp, gp, count, cursor int) []Share {
	percent := [...]int{0, 100, 150, 195, 240, 275, 300}
	if xp < 0 || gp < 0 || count < 1 || count >= len(percent) || cursor < 0 {
		return nil
	}
	rate := percent[count]
	tail := xp % 100 * rate / 100
	if xp/100 > (math.MaxInt-tail)/rate {
		return nil
	}
	total := xp/100*rate + tail
	shares := make([]Share, count)
	for i := range shares {
		shares[i] = Share{portion(total, count, cursor, i), portion(gp, count, cursor, i)}
	}
	return shares
}

func portion(total, count, cursor, index int) int {
	n := total / count
	if (index+count-cursor%count)%count < total%count {
		n++
	}
	return n
}
