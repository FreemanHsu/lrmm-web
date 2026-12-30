package maps

import (
	"fmt"
	"slices"
)

// Passage is a directed, item-gated NPC trip. These exits must not be used by
// station routing or by automatic map navigation. The visible NPC can stand
// on blocked terrain, so the actual interaction point is stored separately.
type Passage struct {
	ID      int           `json:"id"`
	Foot    Cell          `json:"foot"`
	Point   Cell          `json:"point"`
	Item    int           `json:"item"`
	Cost    int           `json:"cost"`
	Choices []Destination `json:"choices"`
}
type Destination struct {
	Position
	Choice int    `json:"choice"`
	Label  string `json:"label"`
}

var arrivalCells = map[string]Cell{
	"006": {170, 90}, "014": {199, 199}, "033": {135, 99}, "050": {144, 102},
	"057": {156, 101}, "059": {84, 158}, "060": {69, 79}, "063": {124, 68}, "067": {91, 181},
}

// Original D025 choices 2–7 in display order. The five unregistered field
// 070 exceptions are empty, never silently interpreted as paid travel.
var transmitters = map[string]struct {
	id          int
	foot, point Cell
	options     [6]string
}{
	"057": {229, Cell{162, 96}, Cell{162, 94}, [6]string{"060", "063", "059", "067", "", "014"}},
	"059": {230, Cell{91, 153}, Cell{89, 153}, [6]string{"060", "063", "057", "067", "", "050"}},
	"060": {231, Cell{75, 74}, Cell{73, 74}, [6]string{"057", "063", "059", "067", "", "006"}},
	"063": {232, Cell{130, 64}, Cell{128, 64}, [6]string{"060", "057", "059", "067", "", "033"}},
	"067": {233, Cell{93, 169}, Cell{91, 169}, [6]string{"060", "063", "059", "057", "", "050"}},
	"014": {226, Cell{209, 191}, Cell{208, 191}, [6]string{"060", "063", "059", "057", "006", "067"}},
	"033": {227, Cell{147, 94}, Cell{145, 96}, [6]string{"060", "063", "059", "057", "050", "067"}},
	"050": {228, Cell{153, 98}, Cell{150, 98}, [6]string{"060", "063", "059", "057", "033", "067"}},
	"131": {235, Cell{99, 152}, Cell{99, 152}, [6]string{"060", "063", "059", "057", "050", "067"}},
	"111": {281, Cell{133, 89}, Cell{133, 89}, [6]string{"060", "063", "059", "057", "050", "067"}},
}

func (a *Atlas) registerPassages() error {
	a.passages = map[string]Passage{}
	for zone, src := range transmitters {
		p := Passage{ID: src.id, Foot: src.foot, Point: src.point, Item: 170, Cost: 500}
		for i, dest := range src.options {
			if dest == "" {
				continue
			}
			pos := Position{dest, arrivalCells[dest], 253}
			if dest == zone || !a.landing(pos) {
				return fmt.Errorf("invalid ring trip %s/%d", zone, i+2)
			}
			a.zones[dest].entries[253] = true
			p.Choices = append(p.Choices, Destination{pos, i + 2, a.zones[dest].Label})
		}
		a.passages[zone] = p
	}
	// D071 choice 22. Use the registered entrance, never the interior.
	pos := Position{"116", Cell{209, 120}, 254}
	if !a.landing(pos) || !a.Valid(pos) {
		return fmt.Errorf("invalid ruins entrance")
	}
	a.passages["113"] = Passage{300, Cell{63, 41}, Cell{63, 41}, 8178, 0, []Destination{{pos, 22, a.zones["116"].Label}}}
	for zone, p := range a.passages {
		if !a.Walkable(zone, p.Point) || !inBounds(p.Foot) || len(p.Choices) == 0 {
			return fmt.Errorf("invalid passage NPC %d", p.ID)
		}
	}
	return nil
}

func (a *Atlas) Passage(zone string) (Passage, bool) {
	p, ok := a.passages[zone]
	p.Choices = slices.Clone(p.Choices)
	return p, ok
}

// PassageTerms binds a durable trip to an exact origin, arrival and fee.
func PassageTerms(from string, dst Position) (kind, price int, ok bool) {
	if from == "113" && dst == (Position{"116", Cell{209, 120}, 254}) {
		return 8178, 0, true
	}
	p, found := transmitters[from]
	cell, known := arrivalCells[dst.Map]
	if found && known && dst.Layer == 253 && cell == dst.Cell && slices.Contains(p.options[:], dst.Map) {
		return 170, 500, true
	}
	return 0, 0, false
}
