package pets

import (
	"lrmm/internal/maps"
	"lrmm/internal/store"
	"strconv"
	"testing"
)

func TestBookSources(t *testing.T) {
	atlas, err := maps.Load()
	if err != nil {
		t.Fatal(err)
	}
	ch := store.Change{Hero: store.Character{Map: "057", EntryLayer: 254, Cell: [2]int{91, 110}}, Assets: store.Assets{Grants: map[string]bool{}}}
	for i, v := range volumes {
		cmd := Command{Action: "pet_read", Target: strconv.Itoa(v.Quest)}
		if v.Quest != 0 {
			if Apply(atlas, &ch, cmd, nil) != "QUEST_STATE" || len(ch.Assets.RecipeDex) != i {
				t.Fatal(v)
			}
			ch.Assets.Grants["quest:"+cmd.Target] = true
		}
		ch.Hero.Map = "003"
		if Apply(atlas, &ch, cmd, nil) != "TOO_FAR" {
			t.Fatal(v)
		}
		ch.Hero.Map = "057"
		if Apply(atlas, &ch, cmd, nil) != "" || Apply(atlas, &ch, cmd, nil) != "ALREADY_CLAIMED" {
			t.Fatal(v)
		}
		d, names := projectBook(ch.Assets)
		if len(d.Recipes) != i+1 || len(d.Pets) != 0 || names[v.Main] == "" || len(ch.Assets.Pets) > 0 {
			t.Fatal(v, d)
		}
	}
}
