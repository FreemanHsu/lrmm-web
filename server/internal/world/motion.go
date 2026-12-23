package world

import (
	"errors"
	"slices"

	"lrmm/internal/maps"
)

const (
	TickRate  = 20
	Speed     = 8 // cells per second
	ViewRange = 16
)

var (
	ErrBlocked = errors.New("invalid position or blocked target")
	ErrNoRoute = errors.New("no route to destination")
)

// Motion is owned by one session. A value copy is a complete checkpoint:
// routes are immutable after planning, and each copy advances its own cursors.
type Motion struct {
	Pos         maps.Position
	Target      maps.Cell
	Moving      bool
	Direction   int
	Destination string

	credit int
	steps  []maps.Cell
	later  [][]maps.Cell
}

// Preview returns up to n upcoming cells on this map, for interpolation.
func (m *Motion) Preview(n int) []maps.Cell {
	return slices.Clone(m.steps[:min(max(n, 0), len(m.steps))])
}

// Direction numbers match nativeDirections in web/src/world/navigation.js.
func facing(from, to maps.Cell) int {
	return [3][3]int{{6, 5, 4}, {7, 0, 3}, {0, 1, 2}}[to[1]-from[1]+1][to[0]-from[0]+1]
}

func (m *Motion) begin(steps []maps.Cell) {
	m.steps = steps
	m.Moving = true
	m.Target = steps[len(steps)-1]
	m.Direction = facing(m.Pos.Cell, steps[0])
}

// Move supersedes any outstanding navigation only after a successful plan.
func (m *Motion) Move(a *maps.Atlas, cell maps.Cell) error {
	steps, err := path(a, m.Pos, cell)
	if err != nil {
		return err
	}
	if len(steps) == 0 {
		m.Stop()
		return nil
	}
	m.Destination = ""
	m.later = nil
	m.begin(steps)
	return nil
}

// Navigate validates all legs before replacing the current route.
func (m *Motion) Navigate(a *maps.Atlas, zone string) error {
	if !a.Valid(m.Pos) {
		return ErrBlocked
	}
	gates, err := itinerary(a, m.Pos.Map, zone)
	if err != nil {
		return err
	}
	if len(gates) == 0 {
		m.Stop()
		return nil
	}
	legs := make([][]maps.Cell, 0, len(gates))
	from := m.Pos
	for _, g := range gates {
		steps, err := path(a, from, g.Exit)
		if err != nil {
			return err
		}
		if len(steps) == 0 || !a.Valid(g.Arrival) {
			return ErrNoRoute
		}
		legs = append(legs, steps)
		from = g.Arrival
	}
	m.Destination = zone
	m.later = legs[1:]
	m.begin(legs[0])
	return nil
}

func (m *Motion) Stop() {
	*m = Motion{Pos: m.Pos, Target: m.Pos.Cell, Direction: m.Direction}
}

// Step advances one fixed tick and reports externally observable changes.
// Credit cannot accumulate at rest or be obtained by issuing more commands.
func (m *Motion) Step(a *maps.Atlas) bool {
	if !m.Moving {
		return false
	}
	m.credit += Speed
	if m.credit < TickRate {
		return false
	}
	m.credit -= TickRate
	next := m.steps[0]
	if !slices.Contains(a.Steps(m.Pos.Map, m.Pos.Cell), next) {
		m.Stop()
		return true
	}
	m.Direction = facing(m.Pos.Cell, next)
	if gate, ok := a.GateAt(m.Pos.Map, next); ok {
		// Never publish a position on an exit. Only entering a gate by
		// walking can trigger it, and at most one transfer fits in a tick.
		if !a.Valid(gate.Arrival) {
			m.Stop()
			return true
		}
		m.Pos = gate.Arrival
		if len(m.later) == 0 {
			m.Stop()
		} else {
			m.begin(m.later[0])
			m.later = m.later[1:]
		}
		return true
	}
	m.Pos.Cell = next
	m.steps = m.steps[1:]
	if len(m.steps) == 0 {
		m.Stop()
	}
	return true
}

// Visible assumes valid positions. Layer identifies an arrival, not a
// separate instance of the map.
func Visible(a, b maps.Position) bool {
	return a.Map != "" && a.Map == b.Map &&
		max(a.Cell[0]-b.Cell[0], b.Cell[0]-a.Cell[0], a.Cell[1]-b.Cell[1], b.Cell[1]-a.Cell[1]) <= ViewRange
}
