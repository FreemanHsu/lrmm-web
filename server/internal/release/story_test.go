package release

import (
	"bytes"
	"maps"
	"testing"

	"lrmm/internal/store"
	"lrmm/internal/tuning"
)

func TestStoryProfileAndOldTree(t *testing.T) {
	b, err := Compile()
	if err != nil {
		t.Fatal(err)
	}
	if b.Counts["quests"] != 94 || b.Counts["items"] != 447 {
		t.Fatal(b.Counts)
	}
	v := tuning.Defaults()
	current, err := b.Encode(v)
	if err != nil || !bytes.HasPrefix(current, []byte(`{"save_profile":"story20-v1",`)) {
		t.Fatal(err)
	}
	old := Build{ID: phase19}
	previous, err := old.Encode(v)
	if err != nil || !bytes.Equal(previous, bytes.Replace(bytes.Replace(current, []byte(b.ID), []byte(phase19), 1), []byte(storyProfile), []byte(townProfile), 1)) {
		t.Fatal("phase 19 bytes changed")
	}
	for _, edition := range []*Build{b, &old} {
		good, _ := edition.Encode(v)
		if values, err := edition.UpgradeValues(good); err != nil || values != v {
			t.Fatal(err)
		}
		for _, other := range []string{"", itemProfile, townProfile, storyProfile, "unknown"} {
			if other == profileFor(edition.ID) {
				continue
			}
			if _, err := edition.UpgradeValues(bytes.Replace(good, []byte(profileFor(edition.ID)), []byte(other), 1)); err == nil {
				t.Fatal("mixed revision", edition.ID, other)
			}
		}
	}
	ix, err := b.index()
	if err != nil {
		t.Fatal(err)
	}
	prior := *ix
	prior.profile = townProfile
	a := store.Assets{Home: "059", Quests: map[int]int{1: 2, 2: 2}, Flags: map[int]int{1000: 1, 7: 1, 8: 1, 1001: 1, 9: 1}, Grants: map[string]bool{"quest:1": true, "quest:2": true}, MaterialMiss: map[int]int{358: 1, 362: 4}}
	if ix.canRead(a) != nil || prior.canRead(a) != nil || len(a.RecipeDex) != 0 {
		t.Fatal("old paid tree")
	}
	a.Flags[10] = 1
	if ix.canRead(a) != nil || prior.canRead(a) == nil {
		t.Fatal("empty bag with second conversation")
	}
	a.Quests[3], a.Flags[1002] = 1, 1
	if ix.canRead(a) != nil || prior.canRead(a) == nil {
		t.Fatal("awaiting fruit")
	}
	a.Flags[11], a.Quests[3], a.Grants["quest:3"] = 1, 2, true
	if ix.canRead(a) != nil || prior.canRead(a) == nil {
		t.Fatal("zero reward")
	}
	delete(a.Flags, 10)
	if ix.canRead(a) == nil {
		t.Fatal("missing tree reply")
	}
	a.Flags[10] = 1
	malformed := a
	malformed.Grants = maps.Clone(a.Grants)
	delete(malformed.Grants, "quest:2")
	if ix.canRead(malformed) == nil {
		t.Fatal("missing grant")
	}
	for _, a := range []store.Assets{
		{Grants: map[string]bool{"quest:145": true}}, {Flags: map[int]int{299: 1}}, {Flags: map[int]int{10: 1}},
		{Flags: map[int]int{1002: 0}}, {Quests: map[int]int{145: 1}, Flags: map[int]int{301: 1}},
		{Vault: []store.Item{{ID: "orphan", Kind: 4423, Qty: 1, Bound: true}}},
		{Bag: []store.Item{{ID: "unbound", Kind: 363, Qty: 1}}},
	} {
		if ix.canRead(a) == nil || prior.canRead(a) == nil {
			t.Fatal("partial progress", a)
		}
	}
	parcel := store.Assets{Quests: map[int]int{145: 1}, Flags: map[int]int{301: 1}, Vault: []store.Item{{ID: "real", Kind: 4423, Qty: 1, Bound: true}}}
	if ix.canRead(parcel) != nil || prior.canRead(parcel) == nil {
		t.Fatal("in-flight parcel")
	}
	poi := store.Assets{Quests: map[int]int{132: 1}, Flags: map[int]int{268: 1}}
	if ix.checkHero(poi, 3, 1) != nil || ix.checkHero(poi, 2, 20) == nil {
		t.Fatal("class gate")
	}
	low := store.Assets{Quests: map[int]int{138: 1}, Flags: map[int]int{291: 1}}
	if ix.checkHero(low, 0, 1) != nil || prior.checkHero(low, 0, 1) == nil {
		t.Fatal("early enrollment")
	}
	for _, key := range []int{363, 365, 367, 4410, 4411, 4436} {
		counter := store.Assets{MaterialMiss: map[int]int{key: 4}}
		if ix.canRead(counter) != nil || prior.canRead(counter) == nil || !ix.drop(key, 1) || prior.drop(key, 1) || ix.drop(key, 2) {
			t.Fatal("incompatible personal material", key)
		}
	}
	for _, key := range []int{361, 364, 366, 875, 876, 4419, 4420, 4421, 4422, 4423, 4435} {
		if ix.drop(key, 1) || prior.drop(key, 1) {
			t.Fatal("non-drop", key)
		}
	}
}
