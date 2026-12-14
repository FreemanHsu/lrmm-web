package quests

import (
	"lrmm/internal/economy"
	"lrmm/internal/maps"
	"testing"
)

func TestFullExpedition(t *testing.T) {
	f := setup(t)
	f.ch.Assets.Quests = map[int]int{2: 2}
	if len(catalog) != 24 {
		t.Fatal(len(catalog))
	}
	for _, q := range catalog[7:23] {
		h := &f.ch.Hero
		h.Map, h.Cell, h.Level = q.zone, q.cell, q.level-1
		h.EntryLayer = map[string]int{"052": 102, "033": 103, "031": 102, "035": 101, "072": 254, "075": 103, "091": 254, "094": 102, "245": 102, "085": 101, "087": 101, "114": 101}[h.Map]
		if !f.atlas.Valid(maps.Position{Map: h.Map, Cell: h.Cell, Layer: h.EntryLayer}) {
			t.Fatal(q)
		}
		f.act(q.id, "start", "LEVEL_LOW")
		h.Level++
		a := &f.ch.Assets
		Credit(a, q.zone, q.boss)
		f.act(q.id, "start", "")
		if q.boss > 0 {
			Credit(a, "057", q.boss)
			Credit(a, q.zone, q.boss+1)
			f.act(q.id, "finish", "QUEST_BOSS")
			Credit(a, q.zone, q.boss)
			Credit(a, q.zone, q.boss)
		} else {
			f.act(q.id, "finish", "QUEST_MATERIAL")
			for _, m := range q.finish.needs {
				if !economy.Add(a, m.kind, m.count) {
					t.Fatal(m)
				}
			}
		}
		f.act(q.id, "finish", "")
		f.act(q.id, "finish", "ALREADY_CLAIMED")
		f.act(q.id, "start", "ALREADY_CLAIMED")
	}
}
