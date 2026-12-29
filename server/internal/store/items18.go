package store

const (
	PassKind       = 8178
	PassLifetimeMS = 24 * 60 * 60 * 1000
	maxItemTime    = 1<<53 - 1
)

// Medicine stores the fixed dose and the original strict interval. Only
// positive intervals require a durable clock. The four legacy potions keep
// their previous behavior, including the independent auto-potion timer.
type Medicine struct {
	Stat    string `json:"stat"`
	Amount  int    `json:"amount"`
	DelayMS int    `json:"delay_ms"`
}

var medicines = map[int]Medicine{
	4366: {"hp", 15, 210},
	4367: {"hp", 30, 252},
	4374: {"mp", 5, 105},
	4375: {"mp", 10, 168},
	4368: {"hp", 60, 315},
	4370: {"hp", 240, 441},
	8617: {"hp", 500, 651},
	8618: {"hp", 1000, 756},
	8620: {"hp", 5000, 966},
	4376: {"mp", 20, 231},
	4379: {"mp", 80, 399},
	4381: {"mp", 120, 483},
	3704: {"hp", 65535, 0},
	3705: {"mp", 65535, 0},
}

func MedicineFor(kind int) (Medicine, bool) {
	m, ok := medicines[kind]
	return m, ok
}

func MedicineDelay(kind int) (int, bool) {
	m, ok := MedicineFor(kind)
	return m.DelayMS, ok
}

// DyeColor is the RGB555 tint of the hair layer, independent of the class.
func DyeColor(kind int) int {
	switch kind {
	case 806:
		return 8569
	case 807:
		return 23017
	case 808:
		return 22176
	}
	return 0
}

// HasValidPass checks both storage and bag to prevent duplicate awards.
// Admission to the ruins separately requires a valid pass in the bag.
func HasValidPass(a Assets, now int64) bool {
	for _, container := range [][]Item{a.Bag, a.Vault} {
		for _, x := range container {
			if x.Kind == PassKind && x.ExpiresAt > now {
				return true
			}
		}
	}
	return false
}

// Expired passes must survive load, restart and storage until their owner
// explicitly clears the instance. Wall-clock time is not a load condition.
func validItemTime(x Item) bool {
	if x.Kind == PassKind {
		return x.Bound && x.Qty == 1 && x.ExpiresAt > 0 && x.ExpiresAt <= maxItemTime
	}
	return x.ExpiresAt == 0
}

func validMedicineReady(ready map[int]int64) bool {
	for kind, t := range ready {
		if delay, ok := MedicineDelay(kind); !ok || delay <= 0 || t <= 0 || t > maxItemTime {
			return false
		}
	}
	return true
}
