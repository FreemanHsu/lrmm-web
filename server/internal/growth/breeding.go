package growth

// The ordinary, no-material branch of the local 1707 MixSkill table.
// Ranks are one-based. Mastery of the PREVIOUS row discounts this row.
type MixBand struct {
	Basis  int `json:"basis"`
	Start  int `json:"start"`
	Master int `json:"master"`
	Bonus  int `json:"bonus"`
	Cap    int `json:"cap"`
}

const MixMaxXP = 9999

var bands = [...]MixBand{
	{50, 20, 30, 0, 90}, {100, 30, 55, 25, 80}, {200, 48, 60, 50, 70},
	{300, 45, 75, 80, 60}, {800, 80, 88, 200, 45}, {1000, 70, 105, 250, 30},
	{1200, 36, 78, 300, 17}, {1400, 34, 82, 330, 11}, {1600, 26, 86, 360, 10},
	{1800, 30, 82, 380, 9},
}

func MixBands() [10]MixBand { return bands }
func MixTier(kind int) int  { return (Species(kind).Base + 19) / 20 }

type Technique struct {
	Tier   int  `json:"tier"`
	XP     int  `json:"xp"`
	Master int  `json:"master"`
	Boost  bool `json:"boost"`
	Rate   int  `json:"rate_bp"`
	Cap    int  `json:"cap"`
}

func TechniqueAt(tier int, xp map[int]int) Technique {
	b := bands[tier-1]
	boost := tier > 1 && xp[tier-1] >= bands[tier-2].Master
	basis := b.Basis
	if boost {
		basis -= b.Bonus
	}
	return Technique{tier, xp[tier], b.Master, boost, min(100*b.Cap, 10000*(b.Start+xp[tier])/basis), b.Cap}
}

type Inheritance struct {
	Average     int `json:"average"`
	MainPercent int `json:"main_percent"`
	SubPercent  int `json:"sub_percent"`
	Training    int `json:"training"`
	Support     int `json:"support"`
	Limit       int `json:"limit"`
	Level       int `json:"level"`
}

// Each ratio is truncated BEFORE addition. Existing recipes keep a fixed
// shortfall credit measured at untrained parents; it does not shrink as the
// parents level. Cap only the newborn, never a player's existing pet.
func Inherit(main, sub, result, levelA, levelB int) Inheritance {
	a, b, z := Species(main).Base, Species(sub).Base, Species(result).Base
	ratio := func(level, base int) int { return min(100, 100*level/(base+25)) }
	m, n := ratio(levelA, a), ratio(levelB, b)
	avg, training := (levelA+levelB)/2, (m+n)/20
	support := max(0, z-(a+b)/2-(ratio(a, a)+ratio(b, b))/20)
	limit := min(MaxLevel, z+25)
	return Inheritance{avg, m, n, training, support, limit, min(limit, avg+training+support)}
}

// BookRate returns zero when a book must not be spent.
func BookRate(base, misses int) int {
	if base <= 0 || base >= 10000 || misses != 0 {
		return 0
	}
	return min(10000, (base*130+99)/100)
}
