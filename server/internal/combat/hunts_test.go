package combat

import (
	"lrmm/internal/maps"
	"math/rand/v2"
	"reflect"
	"testing"
)

func TestHuntDropBoundaries(t *testing.T) {
	for _, h := range huntSites {
		rows := huntDrops(h)
		for _, scale := range []int{25, 50, 100, 200} {
			hits := map[int]int{}
			draws := 0
			for n := range 10000 {
				for _, k := range rollLoot(rows, Rates{1, 1, scale}, func(limit int) int {
					if limit != 10000 {
						t.Fatal(limit)
					}
					draws++
					return n
				}) {
					hits[k]++
				}
			}
			if draws != len(rows)*10000 || len(hits) != len(rows) {
				t.Fatal(h, hits, draws)
			}
			for _, d := range rows {
				if hits[d.kind] != min(10000, d.percent*scale) {
					t.Fatal(h, d, scale, hits)
				}
			}
		}
	}
}

func TestHuntAtlas(t *testing.T) {
	a, _ := fixture(t)
	rows, skills, err := Publication(a.atlas)
	if err != nil || len(rows) != len(fieldSpawns()) || len(skills) != 30 || len(a.mobs) != 270 {
		t.Fatal(err, len(rows), len(skills))
	}
	if !reflect.DeepEqual(allSpawns()[:len(spawns)], spawns[:]) {
		t.Fatal("v0.3 spawns moved")
	}
	bosses := map[string]int{"035": 287, "075": 423, "085": 265, "087": 218, "094": 1911, "114": 418, "245": 2035}
	wild := map[int]bool{}
	for _, r := range rows {
		wild[r.Kind] = true
	}
	if len(wild) != 320 {
		t.Fatal(len(wild))
	}
	for _, h := range huntSites {
		if !a.atlas.Valid(maps.Position{Map: h.zone, Cell: h.anchor, Layer: h.layer}) || distance(h.anchor, h.home) < 10 {
			t.Fatal(h)
		}
		if h.boss != IsBoss(h.zone, h.kind) || h.boss != (bosses[h.zone] == h.kind) {
			t.Fatal(h)
		}
		if h.boss {
			delete(bosses, h.zone)
		}
		// Recompute walkability using Go's exact no-corner-cutting rules.
		frontier := []maps.Cell{h.anchor}
		seen := map[maps.Cell]bool{h.anchor: true}
		for n := 0; n < 60 && !seen[h.home]; n++ {
			next := []maps.Cell{}
			for _, v := range frontier {
				for _, to := range a.atlas.Steps(h.zone, v) {
					if _, gate := a.atlas.GateAt(h.zone, to); !gate && !seen[to] {
						seen[to] = true
						next = append(next, to)
					}
				}
			}
			frontier = next
		}
		if !seen[h.home] {
			t.Fatal("unreachable", h)
		}
	}
	if len(bosses) != 0 {
		t.Fatal(bosses)
	}
}

func TestHuntPartyAndRespawn(t *testing.T) {
	a, p, q := partyFixture(t)
	for i := range a.mobs {
		m := &a.mobs[i]
		if !IsBoss(m.zone, m.Kind) {
			continue
		}
		if respawnDelay(m, 5) != 30*second {
			t.Fatal(m)
		}
		for _, u := range []*Player{&p, &q} {
			u.Hero.Level = m.Level
			u.Hero.Map = m.zone
			u.Hero.Cell = m.home
			a.credit(m, *u)
		}
		var o Outcome
		a.settle(m, p, []Player{p, q}, &o, rand.New(rand.NewPCG(1, 1)))
		if len(o.Eligible) != 2 || len(o.Items) < 1 || !reflect.DeepEqual(o.Personal[p.Hero.ID], o.Personal[q.Hero.ID]) || len(o.Personal[p.Hero.ID]) != 1 || !PersonalMaterial(o.Personal[p.Hero.ID][0]) {
			t.Fatal(m, o)
		}
		if o.XP != RouteXP(m.xp, m.Level, m.Level, 2) || o.Gold != 2*m.gold {
			t.Fatal(o)
		}
		again := Outcome{}
		a.settle(m, p, []Player{p, q}, &again, rand.New(rand.NewPCG(1, 1)))
		if len(again.Eligible) != 0 || again.XP != 0 || again.Gold != 0 {
			t.Fatal(again)
		}
	}
}

func TestHuntBossDeathAndReentry(t *testing.T) {
	a, p := fixture(t)
	for i := range a.mobs {
		m := &a.mobs[i]
		if !m.Boss || m.zone != "245" {
			continue
		}
		p.Hero.Map, p.Hero.Cell, p.Hero.Level, p.Hero.Stats.Aim = m.zone, m.home, 200, 500
		p.Target = m.ID
		m.HP = 1
		for range 50 {
			a.Step([]Player{p})
			if m.State == "dead" {
				break
			}
		}
		if m.State != "dead" || m.nextMove != a.tick+30*second {
			t.Fatal(m)
		}
		deadID := m.ID
		for range 30*second - 1 {
			a.Step(nil)
		}
		if m.State != "dead" || m.ID != deadID {
			t.Fatal("early respawn")
		}
		a.Step(nil)
		if m.ID == deadID || !m.Boss || m.State != "patrol" || m.HP != m.MaxHP || m.Cell != m.home {
			t.Fatal(m)
		}
		p.Target = deadID
		if got := a.Step([]Player{p}); len(got) != 1 || !got[0].Stop || got[0].Kill != "" {
			t.Fatal(got)
		}
		return
	}
	t.Fatal("245 boss missing")
}

func TestOrdinaryBudget(t *testing.T) {
	for _, b := range []struct{ from, to, hp, xp int }{{1, 3, 100, 100}, {4, 9, 200, 32}, {10, 20, 185, 50}, {21, 50, 205, 65}, {51, 100, 390, 55}, {101, 150, 530, 50}, {151, 200, 550, 50}} {
		for l := b.from; l <= b.to; l++ {
			hp, xp := ordinaryBudget(l)
			if hp != b.hp || xp != b.xp {
				t.Fatal(l, hp, xp)
			}
			base := 100 + 24*l
			if l <= 20 {
				base = 48 + 8*l
			}
			site := huntSite{level: l}
			if got := huntSpawn(site).hp; got != (base*b.hp+99)/100 {
				t.Fatal("ordinary health", l, got)
			}
			if l > 20 {
				site.boss = true
				v := huntSpawn(site)
				b := bossBudget(l)
				if v.hp != base*8 || v.xp != (PlannedXP(l)*b.XPPercent+99)/100 || v.gold != ((15+l/5)*b.GoldPercent+99)/100 {
					t.Fatal("boss budget", l, v)
				}
			}
		}
	}
}

func TestBossBands(t *testing.T) {
	expected := [...]bossBand{{50, 400, 400, 25}, {100, 300, 300, 15}, {150, 220, 175, 10}, {180, 200, 150, 5}, {200, 150, 125, 5}}
	if bossPace != expected || !reflect.DeepEqual(PacePublication()["boss"], expected) {
		t.Fatal("boss publication")
	}
	for _, site := range allSpawns() {
		if !IsBoss(site.zone, site.kind) {
			continue
		}
		var rule bossBand
		for _, row := range expected {
			if site.level <= row.Through {
				rule = row
				break
			}
		}
		base := PlannedXP(site.level)
		if site.xp != (base*rule.XPPercent+99)/100 || site.gold != ((15+site.level/5)*rule.GoldPercent+99)/100 || len(site.drops) < 3 || !PersonalMaterial(site.drops[0].kind) || site.drops[0].percent != 100 || site.drops[1].percent != 100 || site.drops[2].percent != rule.ArmorChance {
			t.Fatal(site.zone, site.kind, rule, site)
		}
	}
}
