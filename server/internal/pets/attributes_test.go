package pets

import (
	"lrmm/internal/store"
	"testing"
)

func TestRosterBattleProjectionAndInnate(t *testing.T) {
	f := setup(t)
	f.Hero.Level = 1
	p := create(2, 0, 15, 2)
	p.Gear = store.Item{ID: "worn", Kind: 1330}
	f.Assets.Pets = []store.Pet{p}
	entry := View(f.Atlas, f.Hero, f.Assets)["list"].([]rosterEntry)[0]
	a := entry.Attributes
	if entry.Pet != p || entry.EffectiveLevel != 3 || entry.Innate.ID != 20 || entry.Innate.Level != 2 || entry.Innate.MP != 10 {
		t.Fatal(entry)
	}
	if a.Power != 9 || a.Dex != 5 || a.Aim != 6 || a.Luck != 3 || a.Armor != 0 || a.Base != 4 || a.Spread != 2 || a.Reach != 2 || a.CooldownMS != 1650 {
		t.Fatal(a)
	}
}

func TestOnlyNaturalLevelUpsRefill(t *testing.T) {
	p := create(2, 0, 1, 0)
	p.Place = "team"
	p.HP, p.MP = 5, 1
	Gain(&p, 9)
	if p.HP != 5 || p.MP != 1 || p.XP != 9 {
		t.Fatal(p)
	}
	Gain(&p, 1)
	if p.Level != 2 || p.HP != p.MaxHP || p.MP != p.MaxMP {
		t.Fatal(p)
	}
	p.HP, p.MP = 1, 1
	Gain(&p, 0)
	if p.HP != 1 || p.MP != 1 {
		t.Fatal(p)
	}
}
