package session

import (
	"lrmm/content"
	"lrmm/internal/maps"
	"lrmm/internal/store"
	"strconv"
	"testing"
)

func TestExpansionReturnAndReentry(t *testing.T) {
	a, err := maps.Load()
	if err != nil {
		t.Fatal(err)
	}
	home, _ := a.Stop("057")
	seen := map[string]bool{}
	for _, v := range content.Current.Spawns {
		if v.Map == "003" || seen[v.Map] {
			continue
		}
		dst, ok := a.Stop(v.Map)
		if !ok {
			t.Fatal(v.Map)
		}
		seen[v.Map] = true
		back := a.Travel(dst.Map)
		if len(back) != 1 {
			t.Fatal(dst, back)
		}
		ch := store.Change{Hero: store.Character{Map: home.Map, Cell: home.Cell, EntryLayer: 254, Level: 200, Stats: store.Templates()[0].Stats, Gold: "300"}}
		trip := func(zone string) {
			t.Helper()
			if code := travel(a, &ch, Request{Target: zone, Price: strconv.Itoa(fare(ch.Hero.Map))}); code != "" || ch.Hero.Map != zone || !a.Station(position(ch.Hero)) {
				t.Fatal(v, zone, code)
			}
		}
		enter := func() {
			if back[0].Map != "057" {
				trip(back[0].Map)
			}
			trip(dst.Map)
		}
		enter()
		trip(back[0].Map)
		if back[0].Map != "057" {
			trip("057")
		}
		enter()
		ch.Hero.Stats.HP = 0
		recoverHero(&ch)
		if ch.Hero.Map != "057" || ch.Hero.Gold != "190" {
			t.Fatal(ch)
		}
		enter()
		if ch.Hero.Gold != "150" || ch.Hero.Stats.HP <= 0 {
			t.Fatal(ch)
		}
	}
	if len(seen) != 34 {
		t.Fatal(len(seen))
	}
}
