package store

import "lrmm/internal/tuning"

// Always leave at least half of the wallet. No vault withdrawal or debt.
func RecoveryCost(gold int) int { return min(tuning.Current().ReviveGP, max(0, gold/2)) }

func SharedMaterial(kind int) bool {
	switch kind {
	case 376, 5400, 5401, 5402, 5403, 5405, 5406, 5407, 5414, 5415, 5416:
		return true
	}
	return false
}

func validMaterialMiss(m map[int]int) bool {
	for k, n := range m {
		if n < 1 || n > 4 {
			return false
		}
		switch k {
		case 178, 179, 180, 354, 355, 356, 357, 358, 359, 360, 362, 4418, 8624, 8627, 8630, 8633:
		default:
			if _, need := StoryMaterial(k); need == 0 && !SharedMaterial(k) {
				return false
			}
		}
	}
	return true
}
func boundQuantity(bag []Item, k int) int {
	n := 0
	for _, x := range bag {
		if x.Kind == k && x.Bound {
			n += x.Qty
		}
	}
	return n
}
