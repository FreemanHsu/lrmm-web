package store_test

import (
	"lrmm/internal/combat"
	"lrmm/internal/economy"
	terrain "lrmm/internal/maps"
	"lrmm/internal/pets"
	"lrmm/internal/quests"
	"lrmm/internal/store"
	"lrmm/internal/story"
	"maps"
	"slices"
	"strconv"
	"testing"
)

// Use the real issuer, inventory, roster and progression code. The store
// reconstructs the entire result from its locked copy, including recipe
// history, lowest slots, one-time parcel IDs and leveling across thresholds.
func TestStoryTransactions(t *testing.T) {
	atlas, err := terrain.Load()
	if err != nil {
		t.Fatal(err)
	}
	hero := store.Character{Type: 3, Template: "3", Head: 605, Level: 45, Experience: "3917808", Gold: "13", Stats: store.Templates()[3].Stats, ContentVersion: 2}
	old := store.Assets{Bank: "0", Quests: map[int]int{1: 2}, Flags: map[int]int{7: 1, 8: 1, 1000: 1}, Grants: map[string]bool{"quest:1": true}}
	for _, id := range []int{354, 355, 356, 357, 358, 359, 360, 362, 363, 365, 367, 178, 179, 180, 4410, 4411, 4418, 4436} {
		if !economy.AddBound(&old, id, economy.StackLimit(id)) {
			t.Fatal(id)
		}
	}
	if !pets.PickupCore(&old, 61) {
		t.Fatal("core")
	}
	old.Pets[0].Bound = true
	seen := 0
	run := func(zone string, id, person int, action, choice string, roll int) {
		t.Helper()
		n := strconv.Itoa(id)
		key := "story:" + n + ":" + strconv.Itoa(person)
		m, ok := story.Find(zone, key, old.Quests, old.Flags)
		if !ok || m.Mode != action {
			t.Fatal(key, action, m)
		}
		hero.Map, hero.Cell = zone, m.Stand
		for layer := range 256 {
			if atlas.Valid(terrain.Position{Map: zone, Cell: m.Stand, Layer: layer}) {
				hero.EntryLayer = layer
				break
			}
		}
		cmd := quests.StoryCommand{Person: person, Key: choice, Confirm: true}
		if k := map[int]int{143: 61, 109: 29}[id]; action == "finish" && k != 0 {
			i := slices.IndexFunc(old.Pets, func(p store.Pet) bool { return p.Kind == k })
			if i < 0 {
				t.Fatal("no hand-in", id)
			}
			slot := old.Pets[i].Slot
			cmd.Key, cmd.Slot = old.Pets[i].ID, &slot
		}
		x := store.StoryExchange{Site: key, Choice: cmd.Key, Slot: cmd.Slot, Confirmed: true, HeroNext: combat.NextXP}
		ch := store.Change{Hero: hero, Assets: old, Reason: "quest_" + action}
		ch.Assets.ClonePetBook()
		pets.Discover(&ch.Assets)
		code := quests.ApplyStoryWithRoll(atlas, &ch, ch.Reason, n, cmd, func(limit int) int { x.Range, x.Draw = limit, roll; return roll })
		ch.Story = &x
		if code != "" || !store.CheckStoryExchange(hero, old, ch) {
			t.Fatalf("legitimate %s %s %s rejected: %s", key, action, choice, code)
		}
		bad := func(test string, c store.Change) {
			t.Helper()
			if store.CheckStoryExchange(hero, old, c) {
				t.Fatal("accepted", test, key, action, choice)
			}
		}
		corrupt := ch
		corrupt.Hero.Stats.HP++
		bad("hp", corrupt)
		corrupt = ch
		corrupt.Hero.Gold = "14"
		bad("gp", corrupt)
		corrupt = ch
		corrupt.Hero.Experience = "1"
		bad("xp", corrupt)
		corrupt = ch
		corrupt.Hero.Cell = terrain.Cell{0, 0}
		bad("cell", corrupt)
		corrupt = ch
		corrupt.Assets.Points++
		bad("points", corrupt)
		corrupt = ch
		corrupt.Assets.Flags = maps.Clone(ch.Assets.Flags)
		corrupt.Assets.Flags[9999] = 1
		bad("flag", corrupt)
		corrupt = ch
		corrupt.Assets.Bag = append(slices.Clone(ch.Assets.Bag), store.Item{ID: "extra", Kind: 361, Qty: 1, Bound: true})
		bad("bag", corrupt)
		corrupt = ch
		corrupt.Assets.RecipeDex = map[string]bool{"bad": true}
		bad("recipe", corrupt)
		corrupt = ch
		corrupt.Assets.Pets = slices.Clone(ch.Assets.Pets)
		if len(corrupt.Assets.Pets) > 0 {
			p := &corrupt.Assets.Pets[len(corrupt.Assets.Pets)-1]
			p.Bound = !p.Bound
			bad("core binding", corrupt)
		}
		if cmd.Slot != nil {
			slot := *cmd.Slot + 1
			stale := x
			stale.Slot = &slot
			corrupt = ch
			corrupt.Story = &stale
			bad("swapped slot", corrupt)
		}
		if x.Range != 0 {
			tamper := x
			tamper.Draw = x.Range
			corrupt = ch
			corrupt.Story = &tamper
			bad("draw", corrupt)
		}
		x.Confirmed = false
		bad("confirmation", ch)
		if !slices.Contains([]int{2, 104, 105, 106, 138, 139}, id) || action == "step" {
			corrupt = ch
			corrupt.Story = nil
			bad("omitted story proof", corrupt)
		}
		old, hero = ch.Assets, ch.Hero
		seen++
	}
	both := func(zone string, id, person int) {
		t.Helper()
		run(zone, id, person, "start", "", 0)
		run(zone, id, person, "finish", "", 0)
	}
	both("017", 2, 251)
	run("017", 2, 251, "step", "ask", 0)
	both("057", 3, 210)
	both("031", 4, 266)
	both("002", 5, 270)
	both("060", 6, 259)
	both("050", 7, 319)
	both("017", 104, 263)
	both("014", 105, 220)
	both("002", 106, 217)
	both("057", 138, 250)
	both("057", 139, 250)
	run("057", 140, 250, "start", "", 0)
	for _, n := range []int{0, 499, 500, 899} {
		run("015", 140, 320, "step", "pick", n)
	}
	run("015", 140, 320, "step", "return", 0)
	for i := range 10 {
		run("015", 140, 320, "step", "pick", 900+i)
	}
	run("057", 140, 250, "finish", "", 0)
	run("057", 141, 250, "start", "", 0)
	run("084", 141, 268, "step", "read", 0)
	run("057", 141, 250, "finish", "", 0)
	run("057", 142, 250, "start", "", 0)
	run("059", 142, 311, "finish", "", 0)
	both("057", 132, 207)
	both("057", 133, 207)
	both("057", 143, 248)
	both("057", 144, 248)
	run("057", 109, 215, "start", "", 0)
	saved, h := old, hero
	for _, r := range []int{0, 4999, 5000, 8499, 8500, 8999, 9000, 9499, 9500, 9999} {
		old, hero = saved, h
		run("057", 109, 215, "finish", "", r)
	}
	hero.Level, hero.Experience = 1, "0"
	run("059", 145, 206, "start", "", 0)
	run("063", 145, 205, "finish", "", 0)
	if seen != 66 || hero.Level != 12 || hero.Experience != "8000" {
		t.Fatal(seen, hero.Level, hero.Experience)
	}
}
