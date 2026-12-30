package quests

import (
	"encoding/json"
	"slices"
	"strconv"
	"strings"
	"testing"

	"lrmm/internal/combat"
	"lrmm/internal/economy"
	"lrmm/internal/maps"
	"lrmm/internal/store"
)

type scenario struct {
	*testing.T
	atlas *maps.Atlas
	ch    store.Change
}

func setup(t *testing.T) *scenario {
	atlas, err := maps.Load()
	if err != nil {
		t.Fatal(err)
	}
	f := &scenario{T: t, atlas: atlas}
	f.ch.Hero = store.Character{ID: "1", Map: "057", Cell: maps.Cell{91, 110}, EntryLayer: 254, Level: 15, Experience: "17757", Gold: "182", Stats: store.Templates()[0].Stats}
	f.ch.Assets.Grants = map[string]bool{"equipment": true}
	return f
}

func (f *scenario) visit(id int) {
	f.Helper()
	for _, q := range catalog {
		if q.id != id {
			continue
		}
		h := &f.ch.Hero
		h.Map, h.Cell, h.EntryLayer = q.zone, q.cell, map[string]int{"057": 254, "017": 102, "014": 103, "002": 103}[q.zone]
		if !f.atlas.Valid(maps.Position{Map: h.Map, Cell: h.Cell, Layer: h.EntryLayer}) {
			f.Fatal("invalid NPC", q)
		}
		return
	}
	f.Fatal(id)
}
func (f *scenario) act(id int, action, want string) {
	f.Helper()
	before, _ := json.Marshal(f.ch)
	target := strconv.Itoa(id)
	rows := View(f.atlas, f.ch.Hero, f.ch.Assets)["rows"].([]map[string]any)
	if len(rows) != 80+len(storyCatalog) || len(catalog) != 80 {
		f.Fatal(rows)
	}
	i := slices.IndexFunc(rows, func(v map[string]any) bool { return v["id"] == id })
	if i < 0 {
		f.Fatal(id)
	}
	row := rows[i]
	if ok := row["allowed"].(bool); ok != (row["reason"] == "") || (want == "" && !ok) {
		f.Fatal(row)
	}
	if got := Apply(f.atlas, &f.ch, "quest_"+action, target); got != want {
		f.Fatalf("%d %s: got %q want %q, %v", id, action, got, want, row)
	}
	if want != "" {
		after, _ := json.Marshal(f.ch)
		if string(after) != string(before) {
			f.Fatal("mutated on rejection", id, want)
		}
		return
	}
	if action == "finish" && (!f.ch.Assets.Grants["quest:"+target] || !strings.Contains(f.ch.Op.Result, row["reward"].(string)) || !strings.Contains(f.ch.Op.Result, "0 GP")) {
		f.Fatal(f.ch)
	}
}

func TestSevenStages(t *testing.T) {
	f := setup(t)
	f.visit(1)
	a := &f.ch.Assets
	prior := a.Grants
	f.act(1, "finish", "QUEST_STATE")
	f.act(1, "start", "")
	f.act(1, "start", "QUEST_STATE")
	for _, k := range []int{354, 355, 356} {
		f.act(1, "finish", "QUEST_MATERIAL")
		economy.Add(a, k, 1)
	}
	old := slices.Clone(a.Bag)
	f.act(1, "finish", "")
	if !slices.Equal(a.Bag, old) || prior["quest:1"] || !a.Grants["equipment"] {
		f.Fatal(a)
	}
	f.act(2, "start", "TOO_FAR")
	f.visit(2)
	economy.TakeOne(a, 356)
	f.act(2, "start", "QUEST_MATERIAL")
	economy.Add(a, 356, 1)
	f.act(2, "start", "")
	if len(a.Bag) != 0 {
		f.Fatal(a)
	}
	f.act(2, "finish", "QUEST_MATERIAL")
	economy.Add(a, 357, 2)
	f.act(2, "finish", "")
	if count(*a, 357) != 1 {
		f.Fatal(a)
	}
	f.visit(138)
	f.act(138, "start", "")
	f.act(138, "finish", "")
	if count(*a, 4417) != 1 || f.ch.Hero.Experience != "18357" {
		f.Fatal(f.ch)
	}
	f.act(139, "start", "")
	economy.Add(a, 4418, 9)
	f.act(139, "finish", "QUEST_MATERIAL")
	economy.Add(a, 4418, 3)
	// Swap the two stacks to require consuming both while retaining the second ID.
	small, large := &a.Bag[len(a.Bag)-1], &a.Bag[len(a.Bag)-2]
	small.Slot, large.Slot = large.Slot, small.Slot
	retained := large.ID
	f.act(139, "finish", "")
	if !slices.ContainsFunc(a.Bag, func(v store.Item) bool { return v.ID == retained && v.Qty == 2 }) {
		f.Fatal("lost partial stack identity", a.Bag)
	}
	if count(*a, 4418) != 2 || len(a.Pets) != 1 || a.Pets[0].Kind != 101 || a.Pets[0].Level != 18 || !a.Pets[0].Petrified || a.Pets[0].HP != a.Pets[0].MaxHP || a.Pets[0].Place != "pocket" || f.ch.Hero.Experience != "26357" || f.ch.Hero.Level != 16 || a.Points != 3 {
		f.Fatal(f.ch)
	}
	for id := 104; id <= 106; id++ {
		f.visit(id)
		f.act(id, "start", "")
		f.act(id, "finish", "QUEST_MATERIAL")
		economy.Add(a, id+74, 1)
		old = slices.Clone(a.Bag)
		f.act(id, "finish", "")
		if !slices.Equal(a.Bag, old) {
			f.Fatal(id)
		}
	}
	for _, q := range catalog[:7] {
		f.visit(q.id)
		f.act(q.id, "finish", "ALREADY_CLAIMED")
		f.act(q.id, "start", "ALREADY_CLAIMED")
		if a.Quests[q.id] != 2 {
			f.Fatal(q.id)
		}
	}
	if f.ch.Hero.Experience != "26357" || f.ch.Hero.Gold != "182" || len(a.Grants) != 8 {
		f.Fatal(f.ch)
	}
	for _, flag := range []int{1000, 7, 8, 1001, 9, 291, 292, 293, 294, 3, 4, 5, 1015, 1016, 1017, 1018, 1019, 1020} {
		if a.Flags[flag] != 1 {
			f.Fatal(flag)
		}
	}
	if len(a.Flags) != 18 {
		f.Fatal(a.Flags)
	}
}

func TestGatesAndRollback(t *testing.T) {
	f := setup(t)
	a := &f.ch.Assets
	for _, id := range []int{2, 139, 105, 106} {
		f.visit(id)
		f.act(id, "start", "QUEST_PREREQUISITE")
	}
	for id, level := range map[int]int{104: 6, 138: 10} {
		f.visit(id)
		f.ch.Hero.Level = level - 1
		f.act(id, "start", "LEVEL_LOW")
	}
	f.visit(138)
	f.ch.Hero.Level = 10
	f.act(138, "start", "")
	f.ch.Hero.Level = 9
	f.act(138, "finish", "LEVEL_LOW")
	f.ch.Hero.Level = 10
	f.ch.Hero.Experience = "3028"
	economy.Add(a, 178, 80)
	f.act(138, "finish", "FULL")
	economy.TakeOne(a, 178)
	f.act(138, "finish", "")
	f.ch.Hero.Level = 14
	f.act(139, "start", "LEVEL_LOW")
	f.ch.Hero.Level = 15
	delete(a.Flags, 292)
	f.act(139, "start", "QUEST_PREREQUISITE")
	a.Flags[292] = 1
	f.act(139, "start", "")
	economy.TakeOne(a, 178)
	economy.Add(a, 4418, 10)
	for i := range 20 {
		a.Pets = append(a.Pets, store.Pet{Place: "pocket", Slot: i})
	}
	f.act(139, "finish", "POCKET_FULL")
	a.Pets = a.Pets[:19]
	f.ch.Hero.Experience = "18446744073709551615"
	f.act(139, "finish", "QUEST_STATE")
	if count(*a, 4418) != 10 || len(a.Pets) != 19 || a.Flags[294] != 0 {
		f.Fatal(a)
	}
	f.ch.Hero.Stats.HP = 0
	f.act(139, "finish", "DEAD")
	for _, target := range []string{"01", "-1", "107", "296", "383", ""} {
		if Apply(f.atlas, &f.ch, "quest_start", target) != "INVALID_TARGET" {
			f.Fatal(target)
		}
	}
}

func TestMaterialPatrols(t *testing.T) {
	f := setup(t)
	arena := combat.New(f.atlas)
	entries, _, err := combat.Publication(f.atlas)
	if err != nil {
		t.Fatal(err)
	}
	for _, m := range []struct {
		zone string
		kind int
	}{
		{"017", 53}, {"014", 203}, {"002", 214}, {"025", 101},
	} {
		c := f.ch.Hero
		// A material can now be gathered on several different patrol routes.
		// Verify distinct reachable sources instead of the old fixed cluster.
		matches := map[string]bool{}
		for _, site := range entries {
			if site.Zone != m.zone || site.Kind != m.kind {
				continue
			}
			c.Map, c.Cell, c.EntryLayer = site.Zone, site.Cell, site.Layer
			found := false
			for _, v := range arena.Visible(c) {
				if v.Kind == m.kind && v.Cell == c.Cell && arena.CanAttack(c, v.ID) {
					matches[v.ID], found = true, true
				}
			}
			if !found {
				f.Fatal("unavailable material patrol", site)
			}
		}
		if len(matches) < 3 {
			f.Fatal(m, matches)
		}
	}
}
