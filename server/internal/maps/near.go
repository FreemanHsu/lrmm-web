package maps

// Near requires a valid actor tile and a path of at most three legal
// steps. The locked ledger and lease must agree even at corners and gates.
func (a *Atlas) Near(p Position, target Cell) bool {
	if !a.Valid(p) {
		return false
	}
	for i, v := range target {
		if d := v - p.Cell[i]; d < -3 || d > 3 {
			return false
		}
	}
	// Follow legal steps, not straight-line distance through walls.
	// At most 49 cells are reachable in three king steps. Keep the
	// original legal-step graph including gate and corner checks.
	var seen [7][7]bool
	var queue [49]Cell
	var neighbors [8]Cell
	seen[3][3] = true
	queue[0] = p.Cell
	start, end := 0, 1
	if p.Cell == target {
		return true
	}
	for range 3 {
		limit := end
		for ; start < limit; start++ {
			for _, to := range a.AppendSteps(neighbors[:0], p.Map, queue[start]) {
				if to == target {
					return true
				}
				x, y := to[0]-p.Cell[0]+3, to[1]-p.Cell[1]+3
				if !seen[x][y] {
					seen[x][y] = true
					queue[end] = to
					end++
				}
			}
		}
	}
	return false
}
