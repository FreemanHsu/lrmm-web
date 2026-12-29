package combat

import (
	_ "embed"
	"encoding/json"
	"fmt"
	"math/rand/v2"
	"slices"
	"strconv"

	"lrmm/internal/maps"
)

//go:embed habitats.json
var habitatsJSON []byte

// Each row is one local species in an activity region. Attempts bounds
// allocation, never a population guarantee. The same species may behave
// differently elsewhere. Only sampled maps have historical arrival observations.
type FieldRule struct {
	Zone                                          string
	Region, Kind                                  int
	Name                                          string
	Level, Race, Attempts                         int
	Aggro                                         bool
	Sight, Reach, AttackMS, Interval, RareSeconds int
	Core                                          bool
}

type fieldIndex struct {
	sites   []spawn
	rules   []FieldRule
	bySpawn map[*spawn]int
}

var fields = buildFields()

func fieldSpawns() []spawn { return fields.sites }
func fieldRule(s *spawn) (FieldRule, bool) {
	if i, ok := fields.bySpawn[s]; ok {
		return fields.rules[i], true
	}
	return FieldRule{}, false
}

// FieldCores lists collectible species only. Keep no-egg field sightings
// out of the durable companion catalog.
func FieldCores() map[int]CreatureProfile {
	out := map[int]CreatureProfile{}
	for _, r := range fields.rules {
		if r.Core {
			out[r.Kind] = CreatureProfile{r.Name, r.Level, r.Race, false}
		}
	}
	return out
}

// Mobile populations are sampled from traversable distance fields. Include
// observed corridors beyond the source rectangles, especially the south lake
// and the west bridge. The server starts with an already dispersed population.
var corridors = map[string]map[int][]maps.Cell{
	"003": {
		1: {{27, 182}, {42, 198}, {57, 211}, {97, 150}},
		2: {{105, 126}, {97, 95}, {120, 78}},
		3: {{216, 98}},
		4: {{73, 36}, {70, 89}},
		5: {{211, 45}},
	},
	"006": {2: {{105, 206}}, 3: {{198, 193}, {218, 186}}},
	"023": {1: {{49, 187}}, 2: {{34, 150}}, 4: {{177, 140}, {206, 115}}},
}

// Reviewed witness cells for the common species in recordings and historical
// border samples. These are patrol origins, never stationary loot dispensers.
var landmarks = map[huntKey][]maps.Cell{
	{"003", 2}:   {{27, 182}, {64, 199}, {47, 210}, {35, 174}, {41, 194}},
	{"003", 1}:   {{31, 179}, {66, 203}, {63, 210}, {51, 208}, {33, 170}, {44, 190}},
	{"003", 494}: {{53, 199}},
	{"003", 85}:  {{74, 43}, {65, 39}},
	{"003", 113}: {{80, 39}},
	{"006", 213}: {{220, 184}, {216, 188}},
	{"006", 216}: {{220, 191}},
	{"023", 61}:  {{36, 166}},
	{"023", 197}: {{178, 134}, {183, 146}, {186, 137}},
	{"023", 247}: {{178, 143}, {182, 131}},
	{"023", 256}: {{185, 145}, {187, 126}},
}

func buildFields() fieldIndex {
	a, err := maps.Load()
	if err != nil {
		panic(err)
	}
	var f fieldIndex
	if err = json.Unmarshal(habitatsJSON, &f.rules); err != nil {
		panic(err)
	}
	covered := map[huntKey]bool{}
	seen := map[[3]int]bool{}
	for i, r := range f.rules {
		z, err := strconv.Atoi(r.Zone)
		key := [3]int{z, r.Region, r.Kind}
		if err != nil || z < 1 || fmt.Sprintf("%03d", z) != r.Zone || z == 57 || z == 84 ||
			(i > 0 && r.Zone < f.rules[i-1].Zone) || seen[key] || r.Region < 1 || r.Kind < 1 ||
			r.Name == "" || r.Attempts < 1 || r.Level < 1 || r.Level > 200 || r.Race < 0 || r.Race > 7 ||
			r.Interval < 0 || r.RareSeconds < 0 || r.Reach < 1 || r.Sight < 0 || r.AttackMS < 1 {
			panic(fmt.Sprintf("invalid habitat row %d: %v", i, key))
		}
		seen[key] = true
		covered[huntKey{r.Zone, r.Kind}] = true
	}
	models := map[huntKey]spawn{}
	entries := map[string]maps.Position{}
	reserved := map[string]map[maps.Cell]bool{}
	for _, s := range allSpawns() {
		key := huntKey{s.zone, s.kind}
		models[key] = s
		if reserved[s.zone] == nil {
			reserved[s.zone] = map[maps.Cell]bool{}
		}
		if _, ok := entries[s.zone]; !ok {
			entries[s.zone] = maps.Position{Map: s.zone, Layer: s.layer, Cell: s.home}
		}
		// Retain authored bounties, chapter encounters and their material
		// sources. A matching wild slot supersedes the old fixed encounter.
		if covered[key] || s.zone == "084" {
			continue
		}
		f.sites = append(f.sites, s)
		reserved[s.zone][s.home] = true
	}
	start := len(f.sites)
	var ruleIDs []int
	for i := 0; i < len(f.rules); {
		z := f.rules[i].Zone
		end := i + 1
		for end < len(f.rules) && f.rules[end].Zone == z {
			end++
		}
		field := newTerrain(a, entries[z], reserved[z])
		for j := i; j < end; j++ {
			r := f.rules[j]
			key := huntKey{z, r.Kind}
			model, ok := models[key]
			if !ok {
				model = huntSpawn(huntSite{zone: z, layer: entries[z].Layer, kind: r.Kind, name: r.Name, level: r.Level, race: r.Race})
			}
			if model.level != r.Level || model.race != r.Race || IsBoss(z, r.Kind) {
				panic(fmt.Sprintf("field conflict %s/%d", z, r.Kind))
			}
			// The original group identifies the source, not the probability.
			// Use a separate local roll and keep the inherited drops intact.
			if z == "015" && r.Kind == 231 {
				model.drops = append(slices.Clone(model.drops), drop{3306, 5})
			}
			cells := field.allocate(r)
			if len(cells) == 0 {
				panic(fmt.Sprintf("empty field %s/%d/%d", z, r.Region, r.Kind))
			}
			for _, cell := range cells {
				s := model
				s.home = cell
				calibrate(&s)
				f.sites = append(f.sites, s)
				ruleIDs = append(ruleIDs, j)
			}
		}
		i = end
	}
	for i := range f.sites {
		fieldSupplies(&f.sites[i])
	}
	f.bySpawn = make(map[*spawn]int, len(ruleIDs))
	for i, id := range ruleIDs {
		f.bySpawn[&f.sites[start+i]] = id
	}
	return f
}

// Interpolate only inside observed early level bands. Preserve tutorial
// material sources and the local GP / XP economy, including anti-camping.
func calibrate(s *spawn) {
	switch s.zone {
	case "003", "017", "160", "006", "023":
		offset := s.home[0] + 3*s.home[1]
		switch s.level {
		case 1:
			s.hp = 17
		case 3:
			s.hp = 19 + offset%2
		case 5:
			s.hp = 25 + offset%4
		case 7:
			s.hp = 32 + offset%5
		case 9:
			s.hp = 41 + offset%8
		case 11:
			s.hp = 52 + offset%13
		case 13:
			s.hp = 66 + offset%17
		case 14, 15, 16:
			s.hp = 74 + (s.level-14)*9 + offset%17
		}
		if s.level <= 20 {
			s.xp = max(1, (s.level*s.level+4)/5)
			s.gold = 4 + s.level
		}
		if s.kind == 494 {
			s.hp = 9620
		}
	}
}

type terrain struct {
	atlas          *maps.Atlas
	entry          maps.Position
	ground         []maps.Cell
	walkable, used [65536]bool
	centers        []maps.Cell
	distances      map[int][]int
}

func index(c maps.Cell) int { return 256*c[0] + c[1] }
func newTerrain(a *maps.Atlas, e maps.Position, reserved map[maps.Cell]bool) *terrain {
	if !a.Valid(e) {
		panic("missing field entry " + e.Map)
	}
	t := &terrain{atlas: a, entry: e, distances: map[int][]int{}}
	for c := range reserved {
		t.centers = append(t.centers, c)
		t.used[index(c)] = true
	}
	t.ground = append(t.ground, e.Cell)
	t.walkable[index(e.Cell)] = true
	var buf [8]maps.Cell
	for i := 0; i < len(t.ground); i++ {
		for _, v := range a.AppendSteps(buf[:0], e.Map, t.ground[i]) {
			if n := index(v); !t.walkable[n] && a.Valid(maps.Position{Map: e.Map, Layer: e.Layer, Cell: v}) {
				t.walkable[n] = true
				t.ground = append(t.ground, v)
			}
		}
	}
	if s, ok := a.Stop(e.Map); ok {
		t.centers = append(t.centers, s.Cell)
	}
	for _, entry := range a.Zones() {
		for _, g := range a.Gates(entry["map"]) {
			if g.To == e.Map {
				t.centers = append(t.centers, g.Arrival.Cell)
			}
		}
	}
	return t
}
func (t *terrain) distancesFrom(region int) []int {
	if d := t.distances[region]; d != nil {
		return d
	}
	z := t.entry.Map
	d := make([]int, 65536)
	q := make([]maps.Cell, 0, len(t.ground))
	add := func(c maps.Cell, n int) {
		if i := index(c); t.walkable[i] && d[i] == 0 {
			d[i] = n
			q = append(q, c)
		}
	}
	for _, b := range t.atlas.Regions(z, region) {
		for x := b[0]; x <= b[1]; x++ {
			for y := b[2]; y <= b[3]; y++ {
				add(maps.Cell{x, y}, 1)
			}
		}
	}
	for _, c := range corridors[z][region] {
		add(c, 1)
	}
	// Some older authoring rectangles are on a component that cannot be
	// reached in this edition. Use a stable, distinct accessible refuge.
	if len(q) == 0 {
		add(t.ground[(region*7919)%len(t.ground)], 1)
	}
	var buf [8]maps.Cell
	for i := 0; i < len(q); i++ {
		for _, c := range t.atlas.AppendSteps(buf[:0], z, q[i]) {
			add(c, d[index(q[i])]+1)
		}
	}
	t.distances[region] = d
	return d
}

func (t *terrain) allocate(r FieldRule) []maps.Cell {
	z, _ := strconv.Atoi(r.Zone)
	rng := rand.New(rand.NewPCG(uint64(z*256+r.Region), uint64(r.Kind)))
	d := t.distancesFrom(r.Region)
	var out []maps.Cell
	record := func(c maps.Cell) {
		out = append(out, c)
		t.used[index(c)] = true
	}
	legal := func(c maps.Cell) bool {
		if !t.walkable[index(c)] || t.used[index(c)] {
			return false
		}
		for _, e := range t.centers {
			if distance(c, e) < 3 || (r.Aggro && distance(c, e) <= r.Sight+4) {
				return false
			}
		}
		// West coast: the beach at the southern arrival was usually empty.
		if z == 6 && distance(c, maps.Cell{56, 217}) <= 21 {
			return false
		}
		return true
	}
	n := min(r.Attempts, max(1, len(t.ground)/65))
	// On constrained maps, reserve room for other species in this
	// region. Failed placements never migrate into a different region.
	for _, c := range landmarks[huntKey{r.Zone, r.Kind}] {
		if len(out) < n && legal(c) {
			record(c)
		}
	}
	if len(out) == n {
		return out
	}
	// Sample without replacement in expanding bands of walking distance.
	// Reject close neighbours instead of stacking on a constrained shore.
	choices := slices.Clone(t.ground)
	rng.Shuffle(len(choices), func(i, j int) { choices[i], choices[j] = choices[j], choices[i] })
	for _, radius := range []int{42, 66, 256, 65536} {
		for _, c := range choices {
			if d[index(c)] > radius || !legal(c) {
				continue
			}
			// Leave the sampled approaches sparse around the known groups.
			if z == 3 && (distance(c, maps.Cell{24, 182}) <= 14 || distance(c, maps.Cell{57, 211}) <= 12) ||
				z == 6 && distance(c, maps.Cell{226, 187}) <= 13 ||
				z == 23 && distance(c, maps.Cell{31, 172}) <= 13 {
				continue
			}
			if radius <= 66 && t.crowded(c, 3) {
				continue
			}
			if radius > 66 && len(out) > 0 {
				return out
			}
			if radius <= 42 && d[index(c)] > 28 && rng.IntN(3) == 0 {
				continue
			}
			record(c)
			if len(out) >= n {
				return out
			}
		}
	}
	return out
}
func (t *terrain) crowded(c maps.Cell, gap int) bool {
	for x := max(0, c[0]-gap); x <= min(255, c[0]+gap); x++ {
		for y := max(0, c[1]-gap); y <= min(255, c[1]+gap); y++ {
			if t.used[256*x+y] {
				return true
			}
		}
	}
	return false
}
