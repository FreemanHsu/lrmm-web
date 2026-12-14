package release

import (
	"lrmm/internal/store"
	"testing"
)

func TestPublishedObjectives(t *testing.T) {
	b, err := Compile()
	if err != nil {
		t.Fatal(err)
	}
	ix, err := b.index()
	if err != nil {
		t.Fatal(err)
	}
	for _, ok := range []store.Assets{
		{},
		{Quests: map[int]int{401: 1}, Flags: map[int]int{2401: 1}},
		{Quests: map[int]int{405: 1}, Flags: map[int]int{2405: 2, 3405: 1, 4405: 5}, Grants: map[string]bool{"quest:405": true}},
	} {
		if err := ix.canRead(ok); err != nil {
			t.Fatal(err)
		}
	}
	for _, invalid := range []store.Assets{
		{Quests: map[int]int{401: 2}, Flags: map[int]int{2401: 1, 3401: 1}},
		{Quests: map[int]int{403: 1}},
		{Quests: map[int]int{407: 1}, Flags: map[int]int{2407: 1}},
		{Skills: map[string]int{"heal": 99}},
	} {
		if ix.canRead(invalid) == nil {
			t.Fatal("incompatible save accepted")
		}
	}
	a := store.Assets{Quests: map[int]int{403: 2, 407: 2}, Flags: map[int]int{2403: 1, 3403: 1, 4403: 3, 2407: 1, 3407: 1, 4407: 2}, Grants: map[string]bool{"quest:403": true, "quest:407": true}}
	if err := ix.canRead(a); err != nil {
		t.Fatal(err)
	}
	q := ix.quests[407]
	q.TitleReward = ""
	ix.quests[407] = q
	if ix.canRead(a) == nil {
		t.Fatal("lost earned title")
	}
	if err := ix.canRead(store.Assets{}); err != nil {
		t.Fatal(err)
	}
	a = store.Assets{Skills: map[string]int{"cleave": 1}}
	if ix.checkHero(a, 0, 21) != nil || ix.checkHero(a, 1, 21) == nil || ix.checkHero(a, 0, 20) == nil {
		t.Fatal("skill class or level")
	}
	a = store.Assets{Gear: map[string]store.Item{"weapon": {Kind: 5911}}}
	if ix.checkHero(a, 0, 1) != nil || ix.checkHero(a, 1, 1) == nil {
		t.Fatal("weapon class")
	}
}
