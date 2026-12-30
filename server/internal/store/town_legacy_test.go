package store

import (
	stdmaps "maps"
	"testing"

	"lrmm/internal/maps"
)

func TestTownIndexOnlyFromSavedProgress(t *testing.T) {
	n, _ := maps.Town("guide:283")
	d, _ := n.Destination("111")
	from := maps.Position{Map: n.Map, Cell: n.Stand, Layer: 254}
	old := Assets{
		MixSkill: 1, Grants: map[string]bool{"quest:2": true},
		PetDex: map[int]bool{1: true}, RecipeDex: map[string]bool{"208+21": true},
	}
	c := Change{Reason: "journey", TownTarget: n.Target, TownOrigin: from, Assets: old}
	c.Hero.Map, c.Hero.Cell, c.Hero.EntryLayer = d.Map, d.Cell, d.Layer
	c.Hero.PositionRevision, c.Hero.Level, c.Hero.Stats.HP = 2, 1, 1
	valid := func(ch Change) bool { return validTownChange(from, 1, 0, 0, old, ch) }
	if !valid(c) {
		t.Fatal("unchanged book rejected")
	}
	c.Assets.RecipeDex = map[string]bool{"208+21": true, "25+121": true, "193+177": true}
	if !valid(c) {
		t.Fatal("derived book rejected")
	}
	for name, alter := range map[string]func(*Assets){
		"partial":  func(a *Assets) { delete(a.RecipeDex, "25+121") },
		"lost":     func(a *Assets) { delete(a.RecipeDex, "208+21") },
		"extra":    func(a *Assets) { a.RecipeDex["2+85"] = true },
		"reversed": func(a *Assets) { a.RecipeDex["121+25"] = true },
		"parent":   func(a *Assets) { a.PetDex = map[int]bool{1: true, 25: true} },
		"grant":    func(a *Assets) { a.Grants = map[string]bool{"quest:1": true, "quest:2": true} },
		"skill":    func(a *Assets) { a.MixSkill++ },
	} {
		bad := c
		bad.Assets.RecipeDex = stdmaps.Clone(c.Assets.RecipeDex)
		alter(&bad.Assets)
		if valid(bad) {
			t.Errorf("allowed %s", name)
		}
	}
	if len(old.RecipeDex) != 1 || !old.RecipeDex["208+21"] || len(old.PetDex) != 1 {
		t.Fatal("changed locked state")
	}
	old.Grants = nil
	if valid(c) {
		t.Fatal("accepted new grant")
	}
	c.Assets.Grants = nil
	if valid(c) {
		t.Fatal("unearned quest recipe")
	}
	old.MixSkill, c.Assets.MixSkill = 0, 0
	delete(c.Assets.RecipeDex, "193+177")
	if valid(c) {
		t.Fatal("unearned mix recipe")
	}
}
