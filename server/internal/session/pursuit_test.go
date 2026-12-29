package session

import (
	"lrmm/internal/combat"
	"lrmm/internal/maps"
	"lrmm/internal/store"
	"testing"
)

func TestSoloPursuitStopsBeforePriorDestination(t *testing.T) {
	l := contactFixture(t)
	l.actor.Map, l.actor.Cell, l.actor.EntryLayer = "003", maps.Cell{24, 182}, 103
	l.actor.Level, l.actor.Stats.HP = 1, 100
	l.service.arena = combat.New(l.service.atlas)
	l.assets.Pets = []store.Pet{{ID: "lead", Kind: 213, Level: 1, HP: 50, MaxHP: 50, Place: "team"}}
	l.resetTeam()
	for _, v := range l.service.arena.Visible(l.actor) {
		if v.Cell == (maps.Cell{27, 182}) {
			l.target = v.ID
			break
		}
	}
	if l.target == "" {
		t.Fatal("missing patrol")
	}
	l.solo = "lead"
	m := l.trails["lead"]
	m.alone = true
	l.follow()
	if !l.combatant().Pursuing || m.Target != (maps.Cell{27, 182}) {
		t.Fatal(m)
	}
	l.target, l.solo = "", ""
	l.follow()
	if m.Moving || m.chasing || m.Pos.Cell != l.actor.Cell {
		t.Fatal("moved after target lost", m)
	}
	if err := l.directPets([]string{"lead"}, maps.Cell{26, 181}); err != nil {
		t.Fatal(err)
	}
	for range 20 {
		l.follow()
	}
	if m.Pos.Cell != (maps.Cell{26, 181}) || m.chasing {
		t.Fatal("direct order lost", m)
	}
}
