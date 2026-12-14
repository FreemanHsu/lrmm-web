package content

import (
	"bytes"
	_ "embed"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"unicode/utf8"
)

//go:embed equipment.json
var equipment []byte

// Gear and Sets are immutable after publication. The item instance stores
// only the stable kind and its mutable upgrade state.
var Gear, Sets, GearErr = ParseGear(equipment)

type GearStats [6]int

func (s *GearStats) UnmarshalJSON(raw []byte) error {
	var v []int
	if json.Unmarshal(raw, &v) != nil || len(v) != 6 {
		return errors.New("expected six equipment stats")
	}
	copy(s[:], v)
	return nil
}
func (s GearStats) valid() bool {
	sum := 0
	for _, v := range s {
		if v < 0 || v > 100 {
			return false
		}
		sum += v
	}
	return sum > 0 && s[4] == 0 && s[5] == 0
}

type GearSpec struct {
	ID         int       `json:"id"`
	Name       string    `json:"name"`
	Level      int       `json:"level"`
	Part       string    `json:"part"`
	Template   int       `json:"template"`
	Quality    int       `json:"quality"`
	Set        string    `json:"set"`
	Stats      GearStats `json:"stats"`
	Fee        int       `json:"fee"`
	Needs      [][2]int  `json:"needs"`
	Sell       int       `json:"sell"`
	Appearance int       `json:"appearance"`
}
type SetSpec struct {
	ID     string    `json:"id"`
	Name   string    `json:"name"`
	Pieces int       `json:"pieces"`
	Stats  GearStats `json:"stats"`
}

func ParseGear(raw []byte) (map[int]GearSpec, map[string]SetSpec, error) {
	if !utf8.Valid(raw) {
		return nil, nil, errors.New("invalid UTF-8")
	}
	d := json.NewDecoder(bytes.NewReader(raw))
	if err := checkJSON(d, "", 0); err != nil {
		return nil, nil, err
	}
	if _, err := d.Token(); err != io.EOF {
		return nil, nil, errors.New("trailing gear data")
	}
	var pack struct {
		Format int
		Gear   []GearSpec
		Sets   []SetSpec
	}
	d = json.NewDecoder(bytes.NewReader(raw))
	d.DisallowUnknownFields()
	if err := d.Decode(&pack); err != nil {
		return nil, nil, err
	}
	if pack.Format != 1 || len(pack.Gear) == 0 || pack.Sets == nil {
		return nil, nil, errors.New("invalid equipment edition")
	}
	gear := map[int]GearSpec{}
	sets := map[string]SetSpec{}
	parts := map[string]map[string]bool{}
	for _, s := range pack.Sets {
		if s.ID == "" || s.Name == "" || sets[s.ID].ID != "" || s.Pieces != 3 || !s.Stats.valid() {
			return nil, nil, fmt.Errorf("bad set %q", s.ID)
		}
		sets[s.ID] = s
		parts[s.ID] = map[string]bool{}
	}
	for _, g := range pack.Gear {
		if g.ID <= 0 || g.ID >= 100000 || gear[g.ID].ID != 0 || g.Name == "" || g.Level < 1 || g.Level > 200 || g.Quality < 1 || g.Quality > 5 || !g.Stats.valid() || g.Fee < 1 || g.Fee > 1000000 || g.Sell < 0 || g.Sell > g.Fee/10 || len(g.Needs) == 0 {
			return nil, nil, fmt.Errorf("bad equipment %d", g.ID)
		}
		appearance := 0
		switch g.Part {
		case "weapon":
			if g.Template < 0 || g.Template > 3 {
				return nil, nil, fmt.Errorf("bad weapon %d", g.ID)
			}
			appearance = 5911 + g.Template
		case "armor":
			appearance = 5905
		case "helmet", "gloves", "boots", "ring", "necklace", "bracelet":
		default:
			return nil, nil, fmt.Errorf("bad equipment slot %s", g.Part)
		}
		if g.Appearance != appearance || g.Part != "weapon" && g.Template != -1 {
			return nil, nil, fmt.Errorf("bad appearance %d", g.ID)
		}
		if g.Set != "" {
			if parts[g.Set] == nil {
				return nil, nil, fmt.Errorf("missing set %s", g.Set)
			}
			parts[g.Set][g.Part] = true
		}
		seen := map[int]bool{}
		for _, r := range g.Needs {
			if r[0] <= 0 || r[0] >= 100000 || seen[r[0]] || r[1] < 1 || r[1] > 999 {
				return nil, nil, fmt.Errorf("bad material for %d", g.ID)
			}
			seen[r[0]] = true
		}
		gear[g.ID] = g
	}
	for id, s := range sets {
		if len(parts[id]) < s.Pieces {
			return nil, nil, fmt.Errorf("unreachable set %s", id)
		}
	}
	return gear, sets, nil
}
