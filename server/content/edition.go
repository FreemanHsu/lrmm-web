// Package content contains the reviewed, data-only extension to v07.
// No file or script is loaded from the working directory at runtime.
package content

import (
	"bytes"
	_ "embed"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"strings"
	"unicode/utf8"
)

const Base = "770a06df8fd284bd01bdccc5e8040a3abaed96f65c06ce9890305230aafb8011"

//go:embed extension.json
var source []byte

//go:embed inventory/assets.json
var assets []byte

//go:embed sprites.json
var extraSprites []byte

func Sprites() (map[string]string, error) {
	var raw struct {
		Atlases map[int]string
		JS      string
	}
	if err := json.Unmarshal(assets, &raw); err != nil {
		return nil, err
	}
	out := map[string]string{"gameplay-assets.js": raw.JS}
	for k, v := range raw.Atlases {
		out[fmt.Sprintf("gameplay/%d.png", k)] = v
	}
	if err := json.Unmarshal(extraSprites, &out); err != nil {
		return nil, err
	}
	return out, nil
}

type Pack struct {
	Format  int
	Base    string
	Items   []Item
	Pets    []Pet
	Spawns  []Spawn
	Recipes [][6]int
	Quests  []Quest
}
type Item struct {
	ID, Limit, Sell, Price int
	Name, Description      string
}
type Pet struct {
	ID, Level, Race int
	Name            string
	Core            bool
}
type Spawn struct {
	Map   string
	Layer int
	Cell  [2]int
	Kind  int
	Boss  bool
	Drops [][2]int
}
type Quest struct {
	Category                                  string
	Repeat                                    bool
	Kill, Kills                               int
	TitleReward                               string `json:"title_reward"`
	ID, Level, Previous, Item, Core, XP, Boss int
	Title, NPC, Map, Dialog, Route            string
	Cell                                      [2]int
	Needs                                     [][2]int
}

// Reject duplicate names, null, trailing values and overlong tuples. Go's
// standard decoder otherwise truncates arrays and accepts case aliases.
func checkJSON(d *json.Decoder, field string, depth int) error {
	if depth > 12 {
		return errors.New("too deeply nested")
	}
	t, err := d.Token()
	if err != nil {
		return err
	}
	switch t {
	case nil:
		return errors.New("null is not a content value")
	case json.Delim('{'):
		seen := map[string]bool{}
		for d.More() {
			k, e := d.Token()
			if e != nil {
				return e
			}
			name, ok := k.(string)
			if !ok || seen[name] || strings.ToLower(name) != name {
				return fmt.Errorf("duplicate or noncanonical key %v", k)
			}
			seen[name] = true
			if err := checkJSON(d, name, depth+1); err != nil {
				return err
			}
		}
		_, err = d.Token()
	case json.Delim('['):
		count := 0
		for d.More() {
			if err := checkJSON(d, field+"[]", depth+1); err != nil {
				return err
			}
			count++
		}
		if (field == "cell" || field == "needs[]" || field == "drops[]") && count != 2 || field == "recipes[]" && count != 6 {
			return fmt.Errorf("bad %s tuple", field)
		}
		_, err = d.Token()
	}
	return err
}

func Parse(raw []byte) (Pack, error) {
	if !utf8.Valid(raw) {
		return Pack{}, errors.New("invalid UTF-8")
	}
	d := json.NewDecoder(bytes.NewReader(raw))
	if err := checkJSON(d, "", 0); err != nil {
		return Pack{}, err
	}
	if _, err := d.Token(); err != io.EOF {
		return Pack{}, errors.New("trailing JSON")
	}
	d = json.NewDecoder(bytes.NewReader(raw))
	d.DisallowUnknownFields()
	var p Pack
	if err := d.Decode(&p); err != nil {
		return Pack{}, err
	}
	if p.Format != 2 || p.Base != Base || p.Items == nil || p.Pets == nil || p.Spawns == nil || p.Quests == nil || p.Recipes == nil {
		return Pack{}, errors.New("expected format 2 over v07 with all sections")
	}
	items, pets, quests := map[int]bool{}, map[int]bool{}, map[int]bool{}
	for _, x := range p.Items {
		if x.ID < 1 || x.ID >= 100000 || items[x.ID] || x.Name == "" || x.Description == "" || x.Limit < 1 || x.Limit > 999 || x.Sell < 0 || x.Sell > 100000 || x.Price < 0 || x.Price > 1000000 || x.Price > 0 && x.Sell*100 >= x.Price*80 {
			return Pack{}, fmt.Errorf("invalid item %d", x.ID)
		}
		items[x.ID] = true
	}
	for _, x := range p.Pets {
		if x.ID < 1 || x.ID >= 100000 || pets[x.ID] || x.Name == "" || x.Level < 1 || x.Level > 200 || x.Race < 0 || x.Race > 7 {
			return Pack{}, fmt.Errorf("invalid pet %d", x.ID)
		}
		pets[x.ID] = true
	}
	sites := map[string]bool{}
	for _, x := range p.Spawns {
		key := fmt.Sprintf("%s/%d", x.Map, x.Kind)
		if len(x.Map) != 3 || x.Layer < 0 || x.Layer > 255 || !pets[x.Kind] || sites[key] {
			return Pack{}, fmt.Errorf("invalid spawn %s", key)
		}
		sites[key] = true
		drops := map[int]bool{}
		for _, r := range x.Drops {
			if drops[r[0]] || r[0] <= 0 || r[1] < 1 || r[1] > 100 {
				return Pack{}, fmt.Errorf("bad drop %v", r)
			}
			drops[r[0]] = true
		}
	}
	directions := map[[2]int]bool{{310, 558}: true, {287, 299}: true, {833, 303}: true}
	for _, r := range p.Recipes {
		key := [2]int{r[0], r[1]}
		if directions[key] || min(r[0], r[1], r[2], r[5]) <= 0 || r[5] > 1000000 || min(r[3], r[4]) < 0 || max(r[3], r[4]) > 99 {
			return Pack{}, fmt.Errorf("invalid recipe %v", r)
		}
		directions[key] = true
	}
	for _, x := range p.Quests {
		if quests[x.ID] || x.ID < 400 || x.ID >= 1000 || x.Level < 1 || x.Level > 200 || x.Title == "" || x.NPC == "" || x.Dialog == "" || x.Route == "" || len(x.Map) != 3 || x.XP < 0 || x.XP > 1000000000000000 || x.Previous >= 400 && !quests[x.Previous] || x.Previous < 0 || x.Boss == 0 && x.Kill == 0 && len(x.Needs) == 0 {
			return Pack{}, fmt.Errorf("unreachable or invalid quest %d", x.ID)
		}
		if (x.Category != "main" && x.Category != "side" && x.Category != "challenge" && x.Category != "bounty" && !(x.ID == 401 && x.Category == "")) || x.Repeat != (x.Category == "bounty") || x.Repeat && (x.Kill == 0 || len(x.Needs) > 0 || x.Core != 0 || x.Item != 0 || x.TitleReward != "") || x.Kill < 0 || x.Boss < 0 || x.Boss != 0 && x.Kill != 0 || x.Kills < 0 || x.Kills > 100 || (x.Kill > 0) != (x.Kills > 0) {
			return Pack{}, fmt.Errorf("invalid objective %d", x.ID)
		}
		quests[x.ID] = true
		used := map[int]bool{}
		for _, r := range x.Needs {
			if used[r[0]] || r[0] < 1 || r[1] < 1 || r[1] > 999 {
				return Pack{}, fmt.Errorf("bad requirement %v", r)
			}
			used[r[0]] = true
		}
	}
	return p, nil
}

// Current is immutable after startup. Publication always checks Err first.
var Current, Err = Parse(source)
