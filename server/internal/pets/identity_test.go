package pets

import (
	"encoding/json"
	"testing"

	"lrmm/internal/store"
)

func TestCoreStatusIndependentOfHP(t *testing.T) {
	f := setup(t)
	var old store.Pet
	if err := json.Unmarshal([]byte(`{"id":"prior","kind":1,"place":"pocket","slot":3,"level":31,"xp":7,"iv":-3,"hp":0,"max_hp":224,"mp":18,"max_mp":80,"bonus":2,"bound":true}`), &old); err != nil {
		t.Fatal(err)
	}
	f.Assets.Pets = []store.Pet{old}
	if !PickupCore(&f.Assets, 1) {
		t.Fatal("pickup")
	}
	core := f.Assets.Pets[1]
	view := func() []rosterEntry { return View(f.Atlas, f.Hero, f.Assets)["list"].([]rosterEntry) }
	for range 2 {
		rows := view()
		if rows[0].Pet != old || rows[0].State != "待复活" || rows[0].Sex != "" || rows[0].Focus != "" || rows[0].Level != 31 || rows[0].NextXP == 0 || rows[1].State != "石化" || rows[1].NormalLimit != 26 || core.Alive() || core.HP != core.MaxHP || core.MP != core.MaxMP || !core.ValidIdentity() {
			t.Fatal(rows)
		}
	}
	for _, op := range []string{"pet_team", "pet_hp", "pet_mp", "pet_equip"} {
		f.check(Command{Action: op, Target: core.ID}, "PET_DEAD")
	}
	f.check(revive(core.ID), "")
	core.Petrified = false
	if view()[1].Pet != core || !core.Alive() || view()[1].State != "正常" || f.Assets.Pets[0] != old {
		t.Fatal(view())
	}
	f.Assets.Pets[1].HP = 0
	if view()[1].State != "战死" {
		t.Fatal(view())
	}
	f.check(revive(core.ID), "")
	if view()[1].Pet != core {
		t.Fatal("rerolled")
	}
}
