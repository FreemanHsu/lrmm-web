package quests

import (
	"lrmm/internal/economy"
	"lrmm/internal/maps"
	"slices"
	"testing"
)

func TestEachPublishedChapter(t *testing.T) {
	f := setup(t)
	a, h := &f.ch.Assets, &f.ch.Hero
	repeats, challenges, turns := 0, 0, 0
	for _, q := range catalog[23:] {
		h.Level, h.Map, h.Cell, h.EntryLayer = 200, q.zone, q.cell, 254
		if !f.atlas.Valid(maps.Position{Map: h.Map, Cell: h.Cell, Layer: h.EntryLayer}) {
			t.Fatal(q)
		}
		rounds := 1
		if q.repeat {
			rounds = 3
			repeats++
		}
		if q.boss != 0 {
			challenges++
		}
		for n := range rounds {
			f.act(q.id, "start", "")
			f.act(q.id, "start", "QUEST_STATE")
			if q.kill != 0 {
				Credit(a, "000", q.kill)
				Credit(a, q.zone, q.kill+9999)
				for i := range q.kills {
					if q.progress(*a) != i {
						t.Fatal(q.id, n, i, q.progress(*a))
					}
					f.act(q.id, "finish", "QUEST_KILL")
					Credit(a, q.zone, q.kill)
				}
				Credit(a, q.zone, q.kill)
				if q.progress(*a) != q.kills {
					t.Fatal(q.id)
				}
			}
			if q.boss > 0 {
				f.act(q.id, "finish", "QUEST_BOSS")
				Credit(a, q.zone, q.boss)
			}
			for _, m := range q.finish.needs {
				f.act(q.id, "finish", "QUEST_MATERIAL")
				if !economy.AddBound(a, m.kind, m.count) {
					t.Fatal(q)
				}
			}
			f.act(q.id, "finish", "")
			turns++
			if a.Flags[3000+q.id] != n+1 {
				t.Fatal("round", q.id, n)
			}
			f.act(q.id, "finish", "ALREADY_CLAIMED")
			for _, m := range q.finish.needs {
				if count(*a, m.kind) != 0 {
					t.Fatal("not spent", q.id)
				}
			}
			if q.titleReward != "" && !slices.Contains(View(f.atlas, *h, *a)["titles"].([]string), q.titleReward) {
				t.Fatal(q.id)
			}
		}
	}
	if repeats != 9 || challenges != 8 || turns != 75 || a.Quests[815] != 2 {
		t.Fatal(repeats, challenges, turns)
	}
}
