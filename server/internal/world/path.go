// Package world simulates movement on an immutable, published atlas.
package world

import (
	"math"
	"slices"
	"sync"

	"lrmm/internal/maps"
)

// A* uses the same octile metric as web/src/world/navigation.js. The metric selects
// straighter paths. Movement time itself is metered in cells by Motion.Step.
func distance(a, b maps.Cell) float64 {
	dx := math.Abs(float64(a[0] - b[0]))
	dy := math.Abs(float64(a[1] - b[1]))
	return max(dx, dy) + (math.Sqrt2-1)*min(dx, dy)
}

type candidate struct {
	cell  maps.Cell
	score float64
}

type frontier []candidate

// A typed binary heap avoids allocating interface values on every
// expansion. Equal scores follow the same tie order as web/src/world/navigation.js.
func (q *frontier) push(v candidate) {
	h := append(*q, v)
	i := len(h) - 1
	for i > 0 {
		parent := (i - 1) / 2
		if h[parent].score <= v.score {
			break
		}
		h[i] = h[parent]
		i = parent
	}
	h[i] = v
	*q = h
}

func (q *frontier) pop() maps.Cell {
	h := *q
	first := h[0].cell
	last := h[len(h)-1]
	h = h[:len(h)-1]
	*q = h
	if len(h) == 0 {
		return first
	}
	i := 0
	for i*2+1 < len(h) {
		child := i*2 + 1
		if child+1 < len(h) && h[child+1].score < h[child].score {
			child++
		}
		if h[child].score >= last.score {
			break
		}
		h[i] = h[child]
		i = child
	}
	h[i] = last
	return first
}

type visit struct {
	parent maps.Cell
	cost   float64
	closed bool
}

// Reuse the search space across clicks. No returned path aliases this
// scratch memory, even if several sessions are planning concurrently.
type search struct {
	seen  map[maps.Cell]visit
	queue frontier
}

var searches = sync.Pool{New: func() any {
	return &search{seen: make(map[maps.Cell]visit)}
}}

// path excludes the starting cell. An exit is a terminal cell, never a
// shortcut through an obstacle or an implicit detour to another map.
func path(a *maps.Atlas, from maps.Position, target maps.Cell) ([]maps.Cell, error) {
	if !a.Valid(from) || !a.Walkable(from.Map, target) {
		return nil, ErrBlocked
	}
	s := searches.Get().(*search)
	defer searches.Put(s)
	seen := s.seen
	clear(seen)
	seen[from.Cell] = visit{}
	s.queue = append(s.queue[:0], candidate{cell: from.Cell})
	var neighbors [8]maps.Cell
	for len(s.queue) > 0 {
		c := s.queue.pop()
		v := seen[c]
		if v.closed {
			continue
		}
		if c == target {
			var out []maps.Cell
			for c != from.Cell {
				out = append(out, c)
				c = seen[c].parent
			}
			slices.Reverse(out)
			return out, nil
		}
		v.closed = true
		seen[c] = v
		for _, n := range a.AppendSteps(neighbors[:0], from.Map, c) {
			cost := v.cost + distance(c, n)
			if old, ok := seen[n]; ok && (old.closed || old.cost <= cost) {
				continue
			}
			seen[n] = visit{parent: c, cost: cost}
			s.queue.push(candidate{n, cost + distance(n, target)})
		}
	}
	return nil, ErrNoRoute
}

// Exits on each published map are connected to its arrivals. BFS minimizes
// transfers, breaking ties in publication order and never revisiting a map.
func itinerary(a *maps.Atlas, zone, dest string) ([]maps.Gate, error) {
	type link struct {
		from string
		gate maps.Gate
	}
	via := map[string]link{zone: {}}
	queue := []string{zone}
	for i := 0; i < len(queue); i++ {
		current := queue[i]
		if current == dest {
			var route []maps.Gate
			for current != zone {
				prev := via[current]
				route = append(route, prev.gate)
				current = prev.from
			}
			slices.Reverse(route)
			return route, nil
		}
		for _, g := range a.Gates(current) {
			if _, ok := via[g.To]; ok {
				continue
			}
			via[g.To] = link{current, g}
			queue = append(queue, g.To)
		}
	}
	return nil, ErrNoRoute
}
