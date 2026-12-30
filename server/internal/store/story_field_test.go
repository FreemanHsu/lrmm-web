package store

import (
	"maps"
	"slices"
	"testing"
)

func TestStoryFieldSettlement(t *testing.T) {
	for _, site := range []struct {
		zone                string
		mob, kind, quest, n int
	}{
		{"002", 272, 363, 6, 1}, {"052", 259, 365, 6, 1}, {"050", 77, 367, 7, 1},
		{"161", 254, 4410, 132, 6}, {"050", 327, 4411, 133, 2}, {"015", 497, 4436, 144, 1},
	} {
		k := site.kind
		old := Assets{Quests: map[int]int{site.quest: 1}, MaterialMiss: map[int]int{k: 4}}
		d := Drop{Kind: k, Qty: 1, Map: site.zone, Protected: 111, Expires: 111, Owner: "a"}
		c := Change{Hero: Character{ID: "a"}, Reason: "combat", Assets: old, Settlements: []Settlement{{Kind: site.mob}}}
		if storyField(old, c, site.zone) {
			t.Fatal(k, "fifth opportunity lost")
		}
		c.Assets.MaterialMiss = nil
		c.Settlements[0].Drops = []Drop{d}
		if !storyField(old, c, site.zone) || storyField(old, c, "000") {
			t.Fatal(k, "owner and map")
		}
		for _, edit := range []func(*Drop){
			func(x *Drop) { x.Owner = "b" }, func(x *Drop) { x.Qty++ }, func(x *Drop) { x.Map = "057" },
			func(x *Drop) { x.Protected-- }, func(x *Drop) { x.Kind = 4423 },
		} {
			fake := d
			edit(&fake)
			c.Settlements[0].Drops = []Drop{fake}
			if storyField(old, c, site.zone) {
				t.Fatal(k, "foreign or forged drop")
			}
		}
		c.Settlements[0].Drops = []Drop{d, d}
		if storyField(old, c, site.zone) {
			t.Fatal(k, "two from one kill")
		}
		c.Settlements[0].Drops = []Drop{d}
		c.Pickup = "personal"
		next := c.Assets
		next.Bag = []Item{{ID: "one", Kind: k, Qty: 1, Bound: true}}
		c.Assets = next
		if !validInventory(next) || !storyField(old, c, site.zone) || !ordinaryStoryChange(old, c) || !storyPickup(old, next, k, 1, true) {
			t.Fatal(k, "valid private pickup")
		}
		if storyPickup(old, next, k, 1, false) || storyPickup(old, next, coreBase+1, 1, true) || storyPickup(old, next, 4422, 1, true) {
			t.Fatal(k, "substitution")
		}
		alt := next
		alt.Bag = slices.Clone(next.Bag)
		alt.Bag[0].Bound = false
		if validInventory(alt) || storyPickup(old, alt, k, 1, true) {
			t.Fatal(k, "unbound")
		}
		alt = next
		alt.Vault = []Item{{ID: "two", Kind: k, Qty: site.n, Bound: true}}
		if validInventory(alt) || needsStoryMaterial(alt, k) {
			t.Fatal(k, "cap across vault")
		}
		alt = old
		alt.Quests = maps.Clone(old.Quests)
		alt.Quests[site.quest] = 2
		if needsStoryMaterial(alt, k) || storyField(alt, c, site.zone) {
			t.Fatal(k, "already used")
		}
		c.Pickup = ""
		if ordinaryStoryChange(old, c) {
			t.Fatal(k, "free creation")
		}
	}
}

func TestStoryCannotEnterViaAnotherCommand(t *testing.T) {
	for _, id := range storyOnly {
		r := storyRules[id]
		for _, a := range []Assets{{Flags: map[int]int{r.start: 1}}, {Grants: map[string]bool{storyGrant(id): true}}, {Quests: map[int]int{id: 1}}} {
			if !StoryProgress(a) || ordinaryStoryChange(Assets{}, Change{Reason: "quest_start", Assets: a}) || ordinaryStoryChange(a, Change{Reason: "sort"}) {
				t.Fatal(id, a.Flags)
			}
		}
	}
	for _, flag := range []int{10, 299} {
		a := Assets{Flags: map[int]int{flag: 1}}
		if !StoryProgress(a) || ordinaryStoryChange(Assets{}, Change{Assets: a}) {
			t.Fatal(flag)
		}
	}
	for _, k := range storyKinds {
		a := Assets{Bag: []Item{{ID: "x", Kind: k, Qty: 1, Bound: true}}}
		if !StoryItem(k) || !StoryProgress(a) || ordinaryStoryChange(Assets{}, Change{Reason: "grant", Assets: a}) || !validInventory(a) {
			t.Fatal(k)
		}
	}
	legacy := Assets{Quests: map[int]int{2: 2, 104: 1}, Flags: map[int]int{9: 1}, MaterialMiss: map[int]int{358: 2, 362: 4}}
	if StoryProgress(legacy) {
		t.Fatal("misclassified old tree materials")
	}
}

func TestStoryInstanceContinuity(t *testing.T) {
	for _, kind := range []int{4422, 4423, 363, 361, 875} {
		item := Item{ID: "original", Kind: kind, Bound: true, Qty: 1}
		old := Assets{Bag: []Item{item}}
		item.Slot = 77
		c := Change{Reason: "deposit", Assets: Assets{Vault: []Item{item}}}
		if !ordinaryStoryChange(old, c) {
			t.Fatal("vault move", kind)
		}
		c.Assets.Vault[0].ID = "replacement"
		if ordinaryStoryChange(old, c) {
			t.Fatal("replaced instance", kind)
		}
		c.Pickup = "other"
		c.Assets.Bag = []Item{{ID: "other", Kind: 4436, Qty: 1, Bound: true}}
		if ordinaryStoryChange(old, c) || storyPickup(old, c.Assets, 4436, 1, true) {
			t.Fatal("laundered through unrelated drop", kind)
		}
	}
	for _, k := range []int{10, 299, 1002, 301, 332} {
		z := Assets{Flags: map[int]int{k: 0}}
		if ordinaryStoryChange(Assets{}, Change{Reason: "sort", Assets: z}) || CompatibleStory(z) {
			t.Fatal("spurious flag", k)
		}
	}
}
