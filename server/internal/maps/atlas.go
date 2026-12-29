// Package maps holds the immutable, published movement grid. The server never
// reads browser assets or research files during gameplay.
package maps

import (
	"crypto/sha256"
	_ "embed"
	"encoding/json"
	"fmt"
	"maps"
	"slices"
)

//go:embed atlas.json
var publication []byte

type Cell = [2]int

// Layer is the last entry layer. Moving out of its rectangle preserves it.
type Position struct {
	Map   string `json:"map"`
	Cell  Cell   `json:"cell"`
	Layer int    `json:"layer"`
}

type Gate struct {
	To      string   `json:"to"`
	Exit    Cell     `json:"exit"` // reachable edge cell for navigation
	Arrival Position `json:"arrival"`
}

type portal struct {
	Gate
	Attr  int
	Cells []Cell
}
type zone struct {
	Label    string
	Walk     string
	BGM      int
	Assets   map[string]string
	Stop     *Position
	Travel   []string
	Ground   []byte // 256 x 256 bits, x-major, least significant bit first
	Layers   map[int][][4]int
	Portals  []portal
	triggers map[Cell]Gate
	entries  map[int]bool
}

type Atlas struct {
	passages  map[string]Passage
	townOnly  map[string]bool // additional layer 254 arrivals, by map
	townReach map[string]map[Cell]bool
	zones     map[string]*zone
}

func Digest() string { return fmt.Sprintf("%x", sha256.Sum256(publication)) }

func Load() (*Atlas, error) { return decode(publication) }

func decode(data []byte) (*Atlas, error) {
	var file struct {
		Version int
		Zones   map[string]*zone
	}
	if err := json.Unmarshal(data, &file); err != nil {
		return nil, err
	}
	a := &Atlas{zones: file.Zones}
	if file.Version != 3 || a.zones["057"] == nil {
		return nil, fmt.Errorf("invalid atlas version or home")
	}
	for id, z := range a.zones {
		if z == nil || z.Label == "" || a.zones[z.Walk] == nil || len(z.Ground) != 256*256/8 {
			return nil, fmt.Errorf("invalid ground on %s", id)
		}
		z.triggers = make(map[Cell]Gate)
		z.entries = make(map[int]bool)
		for layer, bounds := range z.Layers {
			for _, b := range bounds {
				if b[0] < 0 || b[0] > b[1] || b[1] >= 256 || b[2] < 0 || b[2] > b[3] || b[3] >= 256 {
					return nil, fmt.Errorf("invalid bounds on %s/%d", id, layer)
				}
			}
		}
	}
	home := Position{"057", Cell{91, 110}, 254}
	if !a.landing(home) {
		return nil, fmt.Errorf("invalid birth cell")
	}
	a.zones[home.Map].entries[home.Layer] = true
	for id, z := range a.zones {
		if z.Stop != nil {
			if z.Stop.Map != id || z.Walk != id || z.Stop.Layer != 254 || !a.landing(*z.Stop) {
				return nil, fmt.Errorf("invalid station on %s", id)
			}
			z.entries[z.Stop.Layer] = true
		}
		if a.zones[z.Walk].Stop == nil {
			return nil, fmt.Errorf("missing station for %s", id)
		}
		for _, dst := range z.Travel {
			other := a.zones[dst]
			if z.Stop == nil || dst == id || other == nil || other.Stop == nil || !slices.Contains(other.Travel, id) {
				return nil, fmt.Errorf("invalid trip from %s to %s", id, dst)
			}
		}
		for _, p := range z.Portals {
			if p.Attr < 100 || p.To != p.Arrival.Map || !a.landing(p.Arrival) || a.zones[p.To].Walk != z.Walk || !slices.Contains(p.Cells, p.Exit) {
				return nil, fmt.Errorf("invalid gate on %s/%d", id, p.Attr)
			}
			a.zones[p.To].entries[p.Arrival.Layer] = true
			for _, c := range p.Cells {
				if !inBounds(c) || a.Walkable(id, c) {
					return nil, fmt.Errorf("invalid trigger on %s at %v", id, c)
				}
				z.triggers[c] = p.Gate
			}
		}
	}
	if err := a.registerPassages(); err != nil {
		return nil, err
	}
	if err := a.registerTowns(); err != nil {
		return nil, err
	}
	return a, nil
}

func (a *Atlas) landing(p Position) bool {
	z := a.zones[p.Map]
	if z == nil || !z.ground(p.Cell) {
		return false
	}
	for _, b := range z.Layers[p.Layer] {
		if b[0] <= p.Cell[0] && p.Cell[0] <= b[1] && b[2] <= p.Cell[1] && p.Cell[1] <= b[3] {
			return true
		}
	}
	return false
}

func inBounds(c Cell) bool { return uint(c[0]) < 256 && uint(c[1]) < 256 }
func (z *zone) ground(c Cell) bool {
	i := c[0]*256 + c[1]
	return inBounds(c) && z.Ground[i/8]&(1<<(i%8)) != 0
}

// Valid accepts persistent positions only. An exit commits its destination
// immediately and must never be persisted as a local position.
func (a *Atlas) Valid(p Position) bool {
	z := a.zones[p.Map]
	return z != nil && z.entries[p.Layer] && z.ground(p.Cell)
}
func (a *Atlas) Walkable(id string, c Cell) bool {
	z := a.zones[id]
	if z == nil {
		return false
	}
	return z.walkable(c)
}

func (z *zone) walkable(c Cell) bool {
	if z.ground(c) {
		return true
	}
	_, trigger := z.triggers[c]
	return trigger
}

func (a *Atlas) Steps(id string, from Cell) []Cell {
	return a.AppendSteps(nil, id, from)
}

// AppendSteps lets pathfinders reuse a small buffer across expansions.
func (a *Atlas) AppendSteps(out []Cell, id string, from Cell) []Cell {
	z := a.zones[id]
	if z == nil || !z.ground(from) {
		return out
	}
	x, y := from[0], from[1]
	for dx := -1; dx <= 1; dx++ {
		for dy := -1; dy <= 1; dy++ {
			if dx == 0 && dy == 0 {
				continue
			}
			// No corner cutting, including across the edge of a portal.
			if dx != 0 && dy != 0 && (!z.ground(Cell{x + dx, y}) || !z.ground(Cell{x, y + dy})) {
				continue
			}
			to := Cell{x + dx, y + dy}
			if z.walkable(to) {
				out = append(out, to)
			}
		}
	}
	return out
}

func (a *Atlas) Gates(id string) []Gate {
	var out []Gate
	if z := a.zones[id]; z != nil {
		for _, p := range z.Portals {
			out = append(out, p.Gate)
		}
	}
	return out
}

func (a *Atlas) GateAt(id string, c Cell) (Gate, bool) {
	if z := a.zones[id]; z != nil {
		g, ok := z.triggers[c]
		return g, ok
	}
	return Gate{}, false
}

// Zones exposes labels and walking groups without exposing the mutable atlas.
func (a *Atlas) Zones() []map[string]string {
	out := make([]map[string]string, 0, len(a.zones))
	for _, id := range slices.Sorted(maps.Keys(a.zones)) {
		z := a.zones[id]
		out = append(out, map[string]string{"map": id, "label": z.Label, "walk": z.Walk})
	}
	return out
}

// MapAssets returns the hashes of the same Web projections used by the importer.
func (a *Atlas) MapAssets() map[string]string {
	out := map[string]string{}
	for _, z := range a.zones {
		maps.Copy(out, z.Assets)
	}
	return out
}

func (a *Atlas) Music(id string) int {
	if z := a.zones[id]; z != nil {
		return z.BGM
	}
	return 0
}

func (a *Atlas) Stop(id string) (Position, bool) {
	if z := a.zones[id]; z != nil && z.Stop != nil {
		return *z.Stop, true
	}
	return Position{}, false
}

func (a *Atlas) Station(p Position) bool {
	stop, ok := a.Stop(p.Map)
	if !ok || !a.Valid(p) {
		return false
	}
	dx, dy := p.Cell[0]-stop.Cell[0], p.Cell[1]-stop.Cell[1]
	return max(dx, -dx, dy, -dy) <= 3
}

// Travel lists possible arrivals only. The caller checks Station at commit.
func (a *Atlas) Travel(from string) []Position {
	var out []Position
	if z := a.zones[from]; z != nil {
		for _, id := range z.Travel {
			out = append(out, *a.zones[id].Stop)
		}
	}
	return out
}
