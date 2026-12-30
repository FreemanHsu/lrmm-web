package economy

import "lrmm/internal/store"

// ConsumeMedicine applies one selected dose to a private candidate. The
// owner's bag, bound and unbound stacks, and all three deployed pets share
// the same per-kind clock. A confirmation never bypasses the interval.
func ConsumeMedicine(ch *store.Change, id, stat string, current, limit int, confirm bool) (int, string) {
	a := &ch.Assets
	i := byID(a.Bag, id)
	if id == "" || i < 0 || a.Bag[i].Qty < 1 {
		return 0, "NO_ITEM"
	}
	kind := a.Bag[i].Kind
	m, ok := store.MedicineFor(kind)
	if !ok || m.Stat != stat || current < 0 || limit <= 0 || current > limit {
		return 0, "INVALID_TARGET"
	}
	if ch.Now < 0 || ch.Now > (1<<53-1)-int64(m.DelayMS)-1 {
		return 0, "INVALID_TARGET"
	}
	if m.DelayMS > 0 && a.MedicineReady[kind] > ch.Now {
		return 0, "ITEM_COOLDOWN"
	}
	if current == limit && !confirm {
		return 0, "CONFIRM_FULL"
	}
	take(&a.Bag, i, 1)
	if m.DelayMS > 0 {
		if a.MedicineReady == nil {
			a.MedicineReady = map[int]int64{}
		}
		// The original comparator requires elapsed > delay.
		a.MedicineReady[kind] = ch.Now + int64(m.DelayMS) + 1
	}
	return min(m.Amount, limit-current), ""
}
