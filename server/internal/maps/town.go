package maps

import (
	"bytes"
	_ "embed"
	"encoding/json"
	"fmt"
	"slices"
	"strconv"
	"strings"
)

// The scene ID and the old Web counter number do not share a namespace.
// Keep original slot numbers, including duplicates and unavailable stock.
type TownLine struct {
	Slot  int  `json:"slot"`
	Kind  int  `json:"kind"`
	Price int  `json:"price"` // zero marks a display-only slot
	Local bool `json:"local,omitempty"`
}

type TownNPC struct {
	Target   string        `json:"target"`
	ID       int           `json:"id"`
	Map      string        `json:"map"`
	Name     string        `json:"name"`
	Foot     Cell          `json:"foot"`  // visible sprite, center of the preview
	Point    Cell          `json:"point"` // reachable side of the counter
	Stand    Cell          `json:"stand"` // navigation hint, never a grant of authority
	Item     int           `json:"item,omitempty"`
	Branches []string      `json:"branches"`
	Lines    []TownLine    `json:"lines,omitempty"`
	Choices  []Destination `json:"choices,omitempty"`
}

func (n TownNPC) Allows(branch string) bool {
	return branch != "" && slices.Contains(n.Branches, branch)
}

func (n TownNPC) Destination(zone string) (Destination, bool) {
	for _, d := range n.Choices {
		if d.Map == zone {
			return d, true
		}
	}
	return Destination{}, false
}

//go:embed town.json
var townData []byte
var towns, townIndex, townErr = readTowns(townData)

func readTowns(src []byte) ([]TownNPC, map[string]int, error) {
	var data []TownNPC
	if err := json.Unmarshal(src, &data); err != nil {
		return nil, nil, err
	}
	packed, _ := json.Marshal(data)
	var compact bytes.Buffer
	if err := json.Compact(&compact, src); err != nil || !bytes.Equal(compact.Bytes(), packed) || len(data) == 0 {
		return nil, nil, fmt.Errorf("noncanonical town data")
	}
	index := make(map[string]int, len(data))
	ids := map[int]bool{}
	for i, n := range data {
		role, suffix, ok := strings.Cut(n.Target, ":")
		if !ok || suffix != strconv.Itoa(n.ID) || n.ID < 1 || ids[n.ID] || n.Name == "" || len(n.Branches) == 0 || !inBounds(n.Foot) || !inBounds(n.Point) || !inBounds(n.Stand) {
			return nil, nil, fmt.Errorf("invalid town contact %d", i)
		}
		ids[n.ID] = true
		index[n.Target] = i
		if (role == "merchant") != (len(n.Lines) > 0) || (role == "guide") != (len(n.Choices) > 0) || n.Item != 0 && (role != "guide" || n.Item != 8178) {
			return nil, nil, fmt.Errorf("invalid contact details %d", n.ID)
		}
		for j, line := range n.Lines {
			if line.Slot != j || line.Kind <= 0 || line.Price < 0 || line.Local && line.Price == 0 {
				return nil, nil, fmt.Errorf("invalid stock %s/%d", n.Target, j)
			}
		}
		for j, b := range n.Branches {
			valid := false
			switch role {
			case "merchant":
				valid = b == "buy" || b == "sell" || b == "workshop"
			case "maker":
				valid = b == "workshop"
			case "clerk":
				valid = b == "storage"
			case "mixer":
				valid = b == "pet"
			case "home":
				valid = b == "home" && Home(n.Map).Map == n.Map
			case "guide":
				if len(n.Choices) == len(n.Branches) {
					d := n.Choices[j]
					valid = b == "to:"+d.Map && d.Map != n.Map && d.Choice > 1 && d.Label != ""
				}
			}
			if !valid || slices.Contains(n.Branches[:j], b) {
				return nil, nil, fmt.Errorf("invalid selection %s/%s", n.Target, b)
			}
		}
	}
	return data, index, nil
}

// Returned slices are immutable published data, shared by all sessions.
func Town(target string) (TownNPC, bool) {
	i, ok := townIndex[target]
	if !ok {
		return TownNPC{}, false
	}
	return towns[i], true
}
func Towns() []TownNPC { return slices.Clone(towns) }

// Home returns the checked public landing, never a player-supplied cell.
// Empty denotes a new or pre-town character. An unknown zone fails closed.
func Home(zone string) Position {
	switch zone {
	case "", "057":
		return Position{"057", Cell{91, 110}, 254}
	case "059":
		return Position{"059", Cell{143, 140}, 254}
	case "060":
		return Position{"060", Cell{87, 127}, 254}
	case "063":
		return Position{"063", Cell{105, 115}, 254}
	case "067":
		return Position{"067", Cell{137, 104}, 254}
	case "111":
		return Position{"111", Cell{131, 112}, 254}
	}
	return Position{}
}
