package quests

import (
	"encoding/json"
	"reflect"
	"strconv"
	"strings"
	"testing"

	"lrmm/internal/economy"
	"lrmm/internal/maps"
)

func (f *scenario) story(action, target string, cmd StoryCommand, want string) {
	f.Helper()
	before, err := json.Marshal(f.ch)
	if err != nil {
		f.Fatal(err)
	}
	if got := ApplyStory(f.atlas, &f.ch, "quest_"+action, target, cmd); got != want {
		f.Fatalf("%s %s %+v at %s %v: got %q want %q", action, target, cmd, f.ch.Hero.Map, f.ch.Hero.Cell, got, want)
	}
	if want != "" {
		after, err := json.Marshal(f.ch)
		if err != nil || string(before) != string(after) {
			f.Fatalf("%s %s mutated on rejection %s: %v", action, target, want, err)
		}
	}
}

func (f *scenario) post(zone string, cell maps.Cell) {
	f.Helper()
	h := &f.ch.Hero
	for layer := range 256 {
		if f.atlas.Valid(maps.Position{Map: zone, Cell: cell, Layer: layer}) {
			h.Map, h.Cell, h.EntryLayer = zone, cell, layer
			return
		}
	}
	f.Fatalf("unreachable meeting %s %v", zone, cell)
}

func (f *scenario) row(id int) map[string]any {
	f.Helper()
	for _, row := range View(f.atlas, f.ch.Hero, f.ch.Assets)["rows"].([]map[string]any) {
		if row["id"] == id {
			return row
		}
	}
	f.Fatal("missing quest", id)
	return nil
}

func TestSharedMeetings(t *testing.T) {
	f := setup(t)
	a := &f.ch.Assets
	public, err := Publication(f.atlas)
	if err != nil {
		t.Fatal(err)
	}
	for _, post := range []struct {
		id, person int
		zone       string
		cell       maps.Cell
	}{
		{1, 210, "057", maps.Cell{163, 89}},
		{2, 251, "017", maps.Cell{125, 87}},
		{104, 263, "017", maps.Cell{202, 164}},
		{105, 220, "014", maps.Cell{37, 61}},
		{106, 217, "002", maps.Cell{134, 121}},
		{138, 250, "057", maps.Cell{70, 151}},
		{139, 250, "057", maps.Cell{70, 151}},
	} {
		id, target := post.id, strconv.Itoa(post.id)
		cmd := StoryCommand{Person: post.person, Confirm: true}
		f.visit(id)
		row := f.row(id)
		if row["origin"] != "shared" || row["near"] != true {
			t.Fatal(row)
		}
		if id == 2 {
			f.act(id, "start", "")
			if len(a.Bag) != 0 || !economy.AddBound(a, 357, 1) {
				t.Fatal(a.Bag)
			}
			f.story("finish", target, cmd, "TOO_FAR")
		} else if f.ch.Hero.Cell != post.cell {
			f.story("start", target, cmd, "TOO_FAR")
		}
		f.post(post.zone, post.cell)
		if id != 2 {
			f.story("start", target, cmd, "")
			f.story("start", target, cmd, "QUEST_STATE")
		}
		switch id {
		case 1:
			for _, m := range pearls {
				if !economy.AddBound(a, m.kind, 1) {
					t.Fatal(m.kind)
				}
			}
		case 104, 105, 106:
			if !economy.AddBound(a, id+74, 1) {
				t.Fatal(id)
			}
		case 139:
			if !economy.AddBound(a, 4418, 10) {
				t.Fatal(id)
			}
		}
		if id == 105 || id == 138 {
			f.visit(id)
			f.act(id, "finish", "")
			f.post(post.zone, post.cell)
		} else {
			f.story("finish", target, cmd, "")
		}
		if a.Quests[id] != 2 || !a.Grants["quest:"+target] || a.Flags[10] != 0 {
			t.Fatal(id, a.Quests, a.Flags)
		}
		f.story("finish", target, cmd, "ALREADY_CLAIMED")
		f.visit(id)
		f.act(id, "finish", "ALREADY_CLAIMED")
	}
	if count(*a, 178)+count(*a, 179)+count(*a, 180) != 3 || count(*a, 357) != 0 ||
		count(*a, 4417) != 1 || len(a.Pets) != 1 || !a.Pets[0].Bound || f.ch.Hero.Experience != "26357" {
		t.Fatal("changed shared rewards")
	}
	again, err := Publication(f.atlas)
	if err != nil || !reflect.DeepEqual(public, again) {
		t.Fatal("meeting mutated public coordinates", err)
	}
}

func TestTreeRequiresSeparateConfirmation(t *testing.T) {
	f := setup(t)
	tree := StoryCommand{Person: 251, Key: "ask", Confirm: true}
	f.post("017", maps.Cell{125, 87})
	f.story("step", "2", tree, "QUEST_STATE")
	a := &f.ch.Assets
	a.Quests = map[int]int{1: 2, 2: 2}
	a.Flags = map[int]int{1000: 1, 7: 1, 8: 1, 1001: 1, 9: 1}
	a.Grants["quest:1"] = true
	f.story("step", "2", tree, "QUEST_STATE")
	a.Grants["quest:2"] = true
	f.visit(2)
	f.story("step", "2", tree, "TOO_FAR")
	f.post("017", maps.Cell{125, 87})
	f.ch.Hero.Stats.HP = 0
	f.story("step", "2", tree, "DEAD")
	f.ch.Hero.Stats.HP = 1
	f.story("step", "2", StoryCommand{Person: 251, Key: "ask"}, "CONFIRM_QUEST")
	f.story("step", "2", StoryCommand{Person: 251, Key: "read", Confirm: true}, "INVALID_TARGET")
	if Apply(f.atlas, &f.ch, "quest_step", "2") != "INVALID_TARGET" ||
		!strings.Contains(f.row(2)["objective"].(string), "再问") {
		t.Fatal("legacy meeting delegated story step")
	}
	// Flag 61 switches the original tree to a later story. Never route
	// that interview back through the initial gift of the leaf.
	a.Flags[61] = 1
	f.story("step", "2", tree, "QUEST_STATE")
	delete(a.Flags, 61)
	before := a.Flags
	f.story("step", "2", tree, "")
	f.story("step", "2", tree, "ALREADY_CLAIMED")
	if before[10] != 0 || a.Flags[10] != 1 || !strings.Contains(f.row(2)["objective"].(string), "已听完") {
		t.Fatal("ask not isolated", before, a.Flags)
	}
}

func TestStoryIdentityAndLevel(t *testing.T) {
	f := setup(t)
	f.visit(138)
	f.ch.Hero.Level = 1
	cmd := StoryCommand{Person: 250, Confirm: true}
	for _, target := range []string{"", "-138", "0138", "138 ", "201", "107", "146", "1"} {
		f.story("start", target, cmd, "INVALID_TARGET")
	}
	for _, wrong := range []StoryCommand{
		{Person: 0, Confirm: true}, {Person: 210, Confirm: true},
		{Person: 250, Slot: new(int), Confirm: true}, {Person: 250, Key: "x", Confirm: true},
	} {
		f.story("start", "138", wrong, "INVALID_TARGET")
	}
	f.story("start", "138", StoryCommand{Person: 250}, "CONFIRM_QUEST")
	f.story("look", "138", cmd, "INVALID_TARGET")
	f.act(138, "start", "LEVEL_LOW")
	f.story("start", "138", cmd, "")
	f.story("finish", "138", cmd, "LEVEL_LOW")
	f.act(138, "finish", "LEVEL_LOW")
	f.ch.Hero.Level, f.ch.Hero.Experience = 10, "3028"
	f.act(138, "finish", "")
	f.story("finish", "138", cmd, "ALREADY_CLAIMED")
}
