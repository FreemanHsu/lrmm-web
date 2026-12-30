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

// A zero maximum means the request must be rejected before any roll.
func (f *scenario) rolled(action, target string, cmd StoryCommand, maximum, value int, want string) {
	f.Helper()
	before, err := json.Marshal(f.ch)
	if err != nil {
		f.Fatal(err)
	}
	calls := 0
	roll := func(n int) int {
		if n != maximum || calls != 0 {
			f.Fatal("wrong roll count or range", calls, n, maximum)
		}
		calls++
		return value
	}
	if got := ApplyStoryWithRoll(f.atlas, &f.ch, "quest_"+action, target, cmd, roll); got != want {
		f.Fatalf("%s %s %d: got %q want %q", action, target, value, got, want)
	}
	if (calls == 1) != (maximum > 0) {
		f.Fatal("roll missing")
	}
	after, err := json.Marshal(f.ch)
	if err != nil || want != "" && string(after) != string(before) {
		f.Fatalf("failed roll mutated state: %v", err)
	}
}

func (f *scenario) level(n int) {
	f.ch.Hero.Level = n
	f.ch.Hero.Experience = strconv.Itoa(combat.NextXP(n - 1))
}

func (f *scenario) beginHarvest() {
	f.Helper()
	f.visit(138)
	bele := StoryCommand{Person: 250, Confirm: true}
	f.story("start", "140", bele, "QUEST_PREREQUISITE")
	f.act(138, "start", "")
	f.act(138, "finish", "")
	f.act(139, "start", "")
	f.add(4418, 10)
	f.act(139, "finish", "")
	f.level(19)
	f.story("start", "140", bele, "LEVEL_LOW")
	f.level(20)
	f.story("start", "140", bele, "")
	f.story("finish", "140", bele, "QUEST_MATERIAL")
	f.post("015", maps.Cell{86, 79})
}

func TestGuildTreeStoneParcel(t *testing.T) {
	f := setup(t)
	a := &f.ch.Assets
	bele := StoryCommand{Person: 250, Confirm: true}
	pick := StoryCommand{Person: 320, Key: "pick", Confirm: true}
	giveBack := StoryCommand{Person: 320, Key: "return", Confirm: true}
	read := StoryCommand{Person: 268, Key: "read", Confirm: true}
	f.level(25)
	f.post("084", maps.Cell{119, 124})
	f.story("step", "141", read, "QUEST_STATE")
	f.post("015", maps.Cell{86, 79})
	f.rolled("step", "140", pick, 0, 0, "QUEST_STATE")
	f.story("step", "140", giveBack, "QUEST_STATE")
	f.beginHarvest()
	f.story("step", "140", giveBack, "QUEST_MATERIAL")
	f.story("step", "140", read, "INVALID_TARGET")
	f.story("step", "140", StoryCommand{Person: 320, Key: "pick"}, "CONFIRM_QUEST")
	f.story("step", "140", StoryCommand{Person: 250, Key: "pick", Confirm: true}, "INVALID_TARGET")
	for _, roll := range []int{-1, 1000} {
		f.rolled("step", "140", pick, 1000, roll, "QUEST_STATE")
	}
	for _, result := range []struct{ roll, fruit int }{{0, 4419}, {499, 4419}, {500, 4420}, {899, 4420}, {900, 4421}, {999, 4421}} {
		n := count(*a, result.fruit)
		f.rolled("step", "140", pick, 1000, result.roll, "")
		if count(*a, result.fruit) != n+1 || !strings.Contains(f.ch.Op.Result, economy.Name(result.fruit)) {
			t.Fatal(result, a.Bag)
		}
	}
	old := slices.Clone(a.Bag)
	before := a.Bag
	f.story("step", "140", giveBack, "")
	if !slices.Equal(before, old) || count(*a, 4421) != 2 || count(*a, 4419)+count(*a, 4420) != 0 {
		t.Fatal("wrong fruit removed or old bag mutated", a.Bag)
	}
	f.rolled("step", "140", pick, 1000, 499, "")
	for range 8 {
		f.rolled("step", "140", pick, 1000, 999, "")
	}
	f.rolled("step", "140", pick, 0, 0, "QUEST_STATE")
	for _, item := range a.Bag {
		if !item.Bound {
			t.Fatal("unbound harvest", item.Kind)
		}
	}
	correct := slices.IndexFunc(a.Bag, func(item store.Item) bool { return item.Kind == 4421 })
	a.Vault = []store.Item{a.Bag[correct]}
	a.Bag = slices.Delete(a.Bag, correct, correct+1)
	f.rolled("step", "140", pick, 0, 0, "QUEST_STATE")
	f.visit(139)
	f.story("step", "140", giveBack, "TOO_FAR")
	f.story("finish", "140", bele, "QUEST_MATERIAL")
	a.Bag, a.Vault = append(a.Bag, a.Vault[0]), nil
	f.add(178, 80-len(a.Bag))
	prior, _ := strconv.Atoi(f.ch.Hero.Experience)
	f.story("finish", "140", bele, "")
	if a.Flags[295] != 1 || a.Flags[296] != 1 || count(*a, 4421) != 0 || count(*a, 876) != 1 ||
		len(a.Bag) != 80 || f.ch.Hero.Experience != strconv.Itoa(prior+23000) {
		t.Fatal("incorrect third stage")
	}
	f.post("015", maps.Cell{86, 79})
	f.rolled("step", "140", pick, 0, 0, "QUEST_STATE")
	f.story("step", "140", giveBack, "")
	f.story("step", "140", giveBack, "QUEST_MATERIAL")
	f.visit(139)
	f.level(24)
	f.story("start", "141", bele, "LEVEL_LOW")
	f.level(25)
	f.story("start", "141", bele, "")
	f.story("finish", "141", bele, "QUEST_PREREQUISITE")
	f.story("step", "141", read, "TOO_FAR")
	f.post("084", maps.Cell{119, 124})
	f.story("step", "141", StoryCommand{Person: 268, Key: "read", Confirm: true, Slot: new(int)}, "INVALID_TARGET")
	f.story("step", "141", read, "")
	f.story("step", "141", read, "ALREADY_CLAIMED")
	if !strings.Contains(f.row(141)["objective"].(string), "已读碑") || a.Flags[299] != 1 || a.Flags[298] != 0 {
		t.Fatal("read did not persist as a separate step")
	}
	f.visit(139)
	f.add(178, 1)
	f.story("finish", "141", bele, "FULL")
	economy.TakeOne(a, 178)
	f.story("finish", "141", bele, "")
	if count(*a, 875) != 1 || a.Flags[298] != 1 || f.ch.Hero.Experience != strconv.Itoa(combat.NextXP(24)+23000) {
		t.Fatal("incorrect fourth stage")
	}
	f.story("start", "142", bele, "FULL")
	economy.TakeOne(a, 178)
	f.story("start", "142", bele, "")
	if a.Flags[300] != 1 || count(*a, 4422) != 1 || !a.Bag[len(a.Bag)-1].Bound || f.row(142)["map"] != "059" {
		t.Fatal("no sealed box or no destination")
	}
	f.story("finish", "142", bele, "INVALID_TARGET")
	tit := StoryCommand{Person: 311, Confirm: true}
	f.story("finish", "142", tit, "TOO_FAR")
	f.post("059", maps.Cell{173, 192})
	f.story("finish", "142", tit, "")
	f.story("finish", "142", tit, "ALREADY_CLAIMED")
	if count(*a, 4422) != 0 || a.Flags[300] != 1 || !a.Grants["quest:142"] ||
		f.ch.Hero.Experience != strconv.Itoa(combat.NextXP(24)+46000) || f.ch.Hero.Gold != "182" {
		t.Fatal("incorrect fifth stage")
	}
}

func TestHarvestAllOutcomesMustFit(t *testing.T) {
	f := setup(t)
	f.beginHarvest()
	pick := StoryCommand{Person: 320, Key: "pick", Confirm: true}
	giveBack := StoryCommand{Person: 320, Key: "return", Confirm: true}
	a := &f.ch.Assets
	f.add(4419, 1)
	f.add(4420, 1)
	f.add(178, 80-len(a.Bag))
	f.rolled("step", "140", pick, 0, 0, "FULL")
	economy.TakeOne(a, 178)
	f.rolled("step", "140", pick, 1000, 900, "")
	f.rolled("step", "140", pick, 1000, 0, "")
	f.add(4419, 98)
	f.rolled("step", "140", pick, 0, 0, "FULL")
	i := slices.IndexFunc(a.Bag, func(it store.Item) bool { return it.Kind == 4419 })
	a.Vault = []store.Item{a.Bag[i]}
	a.Bag = slices.Delete(a.Bag, i, i+1)
	f.rolled("step", "140", pick, 0, 0, "FULL")
	f.story("step", "140", giveBack, "")
	if count(*a, 4420) != 0 || count(*a, 4421) != 1 || stored(*a, 4419) != 100 {
		t.Fatal("return touched storeroom or right fruit")
	}
}

func TestFruitBoxOneIssueAndOneRecipient(t *testing.T) {
	f := setup(t)
	f.level(1)
	a := &f.ch.Assets
	farmer := StoryCommand{Person: 206, Confirm: true}
	vendor := StoryCommand{Person: 205, Confirm: true}
	f.post("059", maps.Cell{91, 112})
	if f.row(145)["npc"] != "农场主" || f.row(145)["allowed"] != true {
		t.Fatal(f.row(145))
	}
	f.add(4423, 1)
	a.Vault, a.Bag = a.Bag, nil
	f.story("start", "145", farmer, "QUEST_STATE")
	a.Vault = nil
	f.add(178, 80)
	f.story("start", "145", farmer, "FULL")
	economy.TakeOne(a, 178)
	f.story("start", "145", farmer, "")
	box := a.Bag[79]
	if box.Kind != 4423 || !box.Bound || box.ID == "" || a.Flags[301] != 1 || f.ch.Hero.Experience != "0" {
		t.Fatal("bad fruit parcel")
	}
	row := f.row(145)
	if row["map"] != "063" || row["npc"] != "水果商贩" || row["cell"] != (maps.Cell{189, 80}) || row["near"] != false {
		t.Fatal(row)
	}
	f.story("finish", "145", vendor, "TOO_FAR")
	a.Vault, a.Bag = []store.Item{box}, a.Bag[:79]
	f.story("start", "145", farmer, "QUEST_STATE")
	f.story("finish", "145", vendor, "QUEST_MATERIAL")
	f.post("059", maps.Cell{183, 34})
	f.story("finish", "145", StoryCommand{Person: 219, Confirm: true}, "INVALID_TARGET")
	f.post("063", maps.Cell{189, 80})
	f.story("finish", "145", vendor, "QUEST_MATERIAL")
	f.add(4422, 1)
	f.story("finish", "145", vendor, "QUEST_MATERIAL")
	economy.TakeOne(a, 4422)
	a.Bag, a.Vault = append(a.Bag, box), nil
	h := &f.ch.Hero
	h.Experience = "18446744073709551614"
	f.story("finish", "145", vendor, "QUEST_STATE")
	if a.Bag[79] != box {
		t.Fatal("late experience rejection removed parcel")
	}
	h.Experience = "0"
	f.story("finish", "145", vendor, "")
	f.story("finish", "145", vendor, "ALREADY_CLAIMED")
	if h.Experience != "8000" || h.Level != 12 || a.Points != 33 || a.Flags[332] != 1 || !a.Grants["quest:145"] ||
		a.Quests[145] != 2 || count(*a, 4423) != 0 || len(a.Bag) != 79 {
		t.Fatal("incorrect delivery", h.Experience, h.Level, a.Points)
	}
	other := setup(t)
	if other.row(145)["map"] != "059" || other.row(145)["npc"] != "农场主" {
		t.Fatal("destination leaked between characters")
	}
}
