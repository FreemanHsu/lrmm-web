package quests

import (
	"crypto/sha256"
	"encoding/json"
	"fmt"
	"strconv"
	"strings"
	"testing"

	"lrmm/internal/economy"
	"lrmm/internal/maps"
	"lrmm/internal/store"
)

func (f *scenario) add(kind, qty int) {
	f.Helper()
	if !economy.AddBound(&f.ch.Assets, kind, qty) {
		f.Fatal("fixture did not fit", kind, qty)
	}
}

func TestLegacyPublicationAndRouteIsolation(t *testing.T) {
	f := setup(t)
	rows, err := Publication(f.atlas)
	if err != nil {
		t.Fatal(err)
	}
	// SHA-256 of the compact catalog.quests in the signed stage 19 v010.
	const signed = "2f3054dc63fe6d411ca97fc80a900611a0790353859441691785f30a26312b63"
	old, err := json.Marshal(rows[:80])
	if err != nil || fmt.Sprintf("%x", sha256.Sum256(old)) != signed {
		t.Fatal("legacy 80 changed", err, fmt.Sprintf("%x", sha256.Sum256(old)))
	}
	journal := View(f.atlas, f.ch.Hero, f.ch.Assets)["rows"].([]map[string]any)
	suffix := []int{3, 4, 5, 6, 7, 109, 132, 133, 140, 141, 142, 143, 144, 145}
	if len(journal) != 94 || len(rows) != len(journal) {
		t.Fatal(len(journal), len(rows))
	}
	for i, q := range rows {
		id := strconv.Itoa(q["id"].(int))
		if journal[i]["id"] != q["id"] {
			t.Fatal("mismatched journal order", i)
		}
		if i < 80 {
			want := "local"
			if i < 7 {
				want = "shared"
			}
			if journal[i]["origin"] != want {
				t.Fatal(i, journal[i])
			}
			continue
		}
		if journal[i]["id"] != suffix[i-80] {
			t.Fatal("wrong story order", i)
		}
		if _, ok := Contact(q["map"].(string), id); ok || journal[i]["origin"] != "story" {
			t.Fatal("legacy contact accepted new quest", id)
		}
		for _, action := range []string{"quest_start", "quest_finish"} {
			if Apply(f.atlas, &f.ch, action, id) != "INVALID_TARGET" {
				t.Fatal("legacy command accepted new quest", id)
			}
		}
	}
}

func TestTreeDeliveryOrderAndNetSlots(t *testing.T) {
	f := setup(t)
	a := &f.ch.Assets
	oldXP, oldGP := f.ch.Hero.Experience, f.ch.Hero.Gold
	deby := StoryCommand{Person: 210, Confirm: true}
	eva := StoryCommand{Person: 266, Confirm: true}
	odin := StoryCommand{Person: 270, Confirm: true}
	suila := StoryCommand{Person: 259, Confirm: true}
	heli := StoryCommand{Person: 319, Confirm: true}
	// Reserve three quests out of order while the tree still needs help.
	f.post("002", maps.Cell{153, 156})
	f.story("start", "5", odin, "")
	f.story("finish", "5", odin, "QUEST_PREREQUISITE")
	f.post("031", maps.Cell{96, 191})
	f.story("start", "4", eva, "")
	f.story("finish", "4", eva, "QUEST_PREREQUISITE")
	f.post("057", maps.Cell{163, 89})
	f.story("start", "3", StoryCommand{Person: 262, Confirm: true}, "INVALID_TARGET")
	f.story("start", "3", deby, "")
	f.story("finish", "3", deby, "QUEST_PREREQUISITE")
	f.post("060", maps.Cell{75, 58})
	f.story("start", "6", suila, "QUEST_PREREQUISITE")
	f.post("050", maps.Cell{138, 98})
	f.story("start", "7", heli, "QUEST_PREREQUISITE")
	f.visit(1)
	f.act(1, "start", "")
	for _, m := range pearls {
		f.add(m.kind, 1)
	}
	f.act(1, "finish", "")
	f.visit(2)
	f.act(2, "start", "")
	f.add(357, 1)
	f.act(2, "finish", "")
	f.post("057", maps.Cell{163, 89})
	f.story("finish", "3", deby, "QUEST_PREREQUISITE")
	f.post("017", maps.Cell{125, 87})
	f.story("step", "2", StoryCommand{Person: 251, Confirm: true, Key: "ask"}, "")
	f.post("057", maps.Cell{163, 89})
	for _, id := range []int{358, 359, 360} {
		f.story("finish", "3", deby, "QUEST_MATERIAL")
		f.add(id, 1)
	}
	f.story("finish", "3", deby, "")
	f.story("finish", "3", deby, "ALREADY_CLAIMED")
	if len(a.Bag) != 0 || a.Flags[11] != 1 || !a.Grants["quest:3"] {
		t.Fatal("bad offer", a.Bag, a.Flags)
	}
	f.post("031", maps.Cell{96, 191})
	f.add(362, 2)
	f.add(178, 79)
	f.story("finish", "4", eva, "FULL")
	if f.row(4)["allowed"] != false {
		t.Fatal("journal ignored full stacks")
	}
	economy.TakeOne(a, 362)
	if f.row(4)["allowed"] != true {
		t.Fatal("journal ignored freed slot")
	}
	f.story("finish", "4", eva, "")
	if len(a.Bag) != 80 || count(*a, 361) != 1 || count(*a, 362) != 0 || !a.Bag[79].Bound {
		t.Fatal("gold comb not exchanged in released slot")
	}
	for range 3 {
		economy.TakeOne(a, 178)
	}
	f.post("002", maps.Cell{153, 156})
	// No comb in the bag. Showing the bird is sufficient.
	comb := a.Bag[len(a.Bag)-1]
	economy.TakeOne(a, 361)
	a.Vault = []store.Item{comb}
	f.story("finish", "5", odin, "QUEST_MATERIAL")
	f.add(363, 1)
	bird := a.Bag[len(a.Bag)-1]
	f.story("finish", "5", odin, "")
	if a.Bag[len(a.Bag)-1] != bird || a.Flags[13] != 1 {
		t.Fatal("lost bird")
	}
	f.post("060", maps.Cell{75, 58})
	f.story("start", "6", suila, "")
	f.add(365, 1)
	f.story("finish", "6", suila, "QUEST_MATERIAL")
	if !strings.Contains(f.row(6)["objective"].(string), "仓库 1，背包还缺 1") {
		t.Fatal(f.row(6))
	}
	comb.Slot = 2
	a.Bag, a.Vault = append(a.Bag, comb), nil
	f.add(365, 1)
	f.story("finish", "6", suila, "QUEST_MATERIAL")
	economy.TakeOne(a, 365)
	f.story("finish", "6", suila, "")
	for _, id := range []int{361, 363, 365} {
		if count(*a, id) != 0 {
			t.Fatal(id)
		}
	}
	f.post("050", maps.Cell{138, 98})
	f.story("start", "7", heli, "")
	f.story("finish", "7", heli, "QUEST_MATERIAL")
	f.add(367, 1)
	f.story("finish", "7", heli, "")
	for _, flag := range []int{1002, 1003, 1004, 1005, 1006, 10, 11, 12, 13, 15, 16} {
		if a.Flags[flag] != 1 {
			t.Fatal("flag", flag)
		}
	}
	for id := 3; id <= 7; id++ {
		if a.Quests[id] != 2 || !a.Grants["quest:"+strconv.Itoa(id)] {
			t.Fatal("no grant", id)
		}
	}
	if count(*a, 364) != 1 || count(*a, 366) != 1 || count(*a, 367) != 0 ||
		f.ch.Hero.Experience != oldXP || f.ch.Hero.Gold != oldGP || a.Points != 0 {
		t.Fatal("incorrect final rewards")
	}
}
