package pets

import (
	"slices"
	"testing"

	"lrmm/internal/economy"
	"lrmm/internal/store"
)

func TestStarterRevivalAndEquipmentBinding(t *testing.T) {
	f := setup(t)
	a := &f.Assets
	f.check(Command{Action: "pet_grant", Target: "2"}, "")
	if !a.Pets[0].Bound {
		t.Fatal("unbound starter")
	}
	for i := 1; i <= 4; i++ {
		if !Pickup(a, 2) || a.Pets[i].Bound {
			t.Fatal("wild core", i)
		}
		cmd := Command{Action: "pet_revive", Target: a.Pets[i].ID}
		switch i {
		case 1:
			a.BoundGold = 970
		case 2:
			// First revival used the final 30 free GP.
			if a.BoundGold != 970 || f.Hero.Gold != "970" {
				t.Fatal(f.Change)
			}
		case 3, 4:
			cmd.Action = "pet_scroll"
			if i == 3 {
				economy.Add(a, 434, 1)
			} else {
				economy.AddBound(a, 434, 1)
			}
		}
		f.check(cmd, "")
		if a.Pets[i].Bound != (i%2 == 0) || a.Pets[i].HP == 0 {
			t.Fatal(i, a.Pets[i])
		}
	}
	if f.Hero.Gold != "940" || a.BoundGold != 940 {
		t.Fatal(f.Change)
	}
	economy.AddBound(a, 1330, 1)
	gear := a.Bag[0]
	uid := a.Pets[1].ID
	f.check(Command{Action: "pet_equip", Target: uid}, "")
	if !a.Pets[1].Gear.Bound || a.Pets[1].Bound {
		t.Fatal(a.Pets[1])
	}
	f.Hero.Cell = [2]int{73, 84}
	f.check(Command{Action: "pet_vault", Target: uid, Slot: 4}, "")
	f.check(Command{Action: "pet_pocket", Target: uid, Slot: 1}, "")
	f.check(Command{Action: "pet_unequip", Target: uid}, "")
	if len(a.Bag) != 1 || a.Bag[0] != gear || a.Pets[1].Bound {
		t.Fatal(f.Change)
	}
}

func TestMixSourcesAndFailureBinding(t *testing.T) {
	for _, tc := range []struct {
		main, sub bool
		bound     int
		want      bool
	}{
		{false, false, 900, false}, {true, false, 900, true}, {false, true, 900, true}, {false, false, 901, true},
	} {
		f := setup(t)
		a := &f.Assets
		a.BoundGold = tc.bound
		a.Pets = []store.Pet{create(2, 0, 1, 0), create(85, 1, 3, 0)}
		a.Pets[0].Bound, a.Pets[1].Bound = tc.main, tc.sub
		rows := View(f.Atlas, f.Hero, *a)["previews"].([]preview)
		if len(rows) != 1 || rows[0].Bound != tc.want || !rows[0].Allowed {
			t.Fatal(tc, rows)
		}
		cmd := Command{Action: "pet_mix", Target: a.Pets[0].ID, Other: a.Pets[1].ID, Confirm: true}
		f.check(cmd, "", 0)
		if len(a.Pets) != 1 || a.Pets[0].Bound != tc.want || f.Hero.Gold != "900" {
			t.Fatal(tc, f.Change)
		}
	}
	f := setup(t)
	a := &f.Assets
	a.BoundGold = 1000
	a.Pets = []store.Pet{create(2, 0, 1, 0), create(85, 1, 3, 0)}
	before := slices.Clone(a.Pets)
	cmd := Command{Action: "pet_mix", Target: a.Pets[0].ID, Other: a.Pets[1].ID}
	f.check(cmd, "CONFIRM_MIX")
	cmd.Confirm = true
	f.check(cmd, "", 99)
	if !slices.Equal(before, a.Pets) || f.Hero.Gold != "900" || a.BoundGold != 900 {
		t.Fatal(f.Change)
	}
}
