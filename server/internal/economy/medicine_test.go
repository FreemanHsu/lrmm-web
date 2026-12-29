package economy

import (
	"testing"

	"lrmm/internal/combat"
	"lrmm/internal/store"
)

func TestSelectedMedicineDosesAndStrictClock(t *testing.T) {
	f := setup(t)
	f.Hero.Level = 200
	for _, test := range []struct {
		kind, amount, delay int
		stat                string
	}{
		{4366, 15, 210, "hp"}, {4367, 30, 252, "hp"}, {4374, 5, 105, "mp"}, {4375, 10, 168, "mp"},
		{4368, 60, 315, "hp"}, {4370, 240, 441, "hp"}, {8617, 500, 651, "hp"}, {8618, 1000, 756, "hp"},
		{8620, 5000, 966, "hp"}, {4376, 20, 231, "mp"}, {4379, 80, 399, "mp"}, {4381, 120, 483, "mp"},
		{3704, 65535, 0, "hp"}, {3705, 65535, 0, "mp"},
	} {
		f.Assets = store.Assets{}
		f.Hero.Stats.HP, f.Hero.Stats.MP = 1, 0
		if !Add(&f.Assets, test.kind, 2) || !AddBound(&f.Assets, test.kind, 3) {
			t.Fatal(test)
		}
		old := f.Assets.Bag
		use := Command{Action: "use", Target: old[1].ID}
		f.check(use, "")
		wantHP, wantMP := 1, 0
		if test.stat == "hp" {
			wantHP = min(1+test.amount, combat.MaxHP(f.Hero))
		} else {
			wantMP = min(test.amount, combat.MaxMP(f.Hero))
		}
		if f.Hero.Stats.HP != wantHP || f.Hero.Stats.MP != wantMP || old[1].Qty != 3 || f.Assets.Bag[0] != old[0] || f.Assets.Bag[1].Qty != 2 {
			t.Fatal(test, f.Change)
		}
		clocks := f.Assets.MedicineReady
		if test.delay > 0 {
			ready := f.Now + int64(test.delay) + 1
			if len(clocks) != 1 || clocks[test.kind] != ready {
				t.Fatal(test, clocks)
			}
			f.Now = ready - 1
			use.Confirm = true
			f.check(use, "ITEM_COOLDOWN")
			f.Now++
		} else if len(clocks) != 0 {
			t.Fatal(test, clocks)
		}
		f.Hero.Stats.HP, f.Hero.Stats.MP = combat.MaxHP(f.Hero), combat.MaxMP(f.Hero)
		before := f.Hero.Stats
		use.Confirm = false
		f.check(use, "CONFIRM_FULL")
		use.Confirm = true
		f.check(use, "")
		if f.Hero.Stats != before || f.Assets.Bag[1].Qty != 1 || !store.CompatibleInventory(f.Assets) {
			t.Fatal(test, f.Change)
		}
		if test.delay > 0 {
			if clocks[test.kind] != f.Now || f.Assets.MedicineReady[test.kind] != f.Now+int64(test.delay)+1 {
				t.Fatal("clock leaked into previous assets", test, clocks)
			}
		} else if len(f.Assets.MedicineReady) != 0 {
			t.Fatal(test, f.Assets)
		}
	}
}

func TestLastDoseVisibleAwayFromTown(t *testing.T) {
	f := setup(t)
	f.Hero.Map = "006"
	f.Hero.Stats.HP = 1
	if HasShop(f.Hero.Map) || !Add(&f.Assets, 4368, 1) {
		t.Fatal("setup")
	}
	use := Command{Action: "use", Target: f.Assets.Bag[0].ID}
	f.check(use, "")
	ready := f.Now + 316
	if len(f.Assets.Bag) != 0 || f.Hero.Stats.HP != 61 {
		t.Fatal(f.Change)
	}
	f.check(use, "INVALID_TARGET")
	for _, now := range []int64{f.Now, ready - 1, ready, ready + 60000} {
		v := View(f.Atlas, f.Hero, f.Assets, now)
		if v["now_ms"] != now || v["medicine_ready"].(map[int]int64)[4368] != ready {
			t.Fatal(now, v["medicine_ready"])
		}
		d := v["items"].(map[int]definition)[4368]
		if d.Medicine == nil || d.Medicine.Stat != "hp" || d.Medicine.Amount != 60 || d.Medicine.DelayMS != 315 {
			t.Fatal(now, d)
		}
	}
}

func TestZeroDelayAndOldPotionsKeepSeparateBehavior(t *testing.T) {
	f := setup(t)
	for _, kind := range []int{8344, 8345, 4338, 4339, 4368, 3704} {
		if !Add(&f.Assets, kind, 2) {
			t.Fatal(kind)
		}
	}
	f.Hero.Stats.HP, f.Hero.Stats.MP = 100, 50
	for _, item := range f.Assets.Bag[:4] {
		f.check(Command{Action: "use", Target: item.ID, Confirm: true}, "ALREADY_FULL")
	}
	f.Hero.Stats.HP = 1
	f.check(Command{Action: "use", Target: f.Assets.Bag[4].ID}, "")
	f.check(Command{Action: "use", Target: f.Assets.Bag[0].ID}, "")
	if f.Hero.Stats.HP != 100 || f.Assets.Bag[0].Qty != 1 {
		t.Fatal(f.Change)
	}
	f.check(Command{Action: "use", Target: f.Assets.Bag[5].ID, Confirm: true}, "")
	if len(f.Assets.MedicineReady) != 1 || f.Assets.MedicineReady[4368] != f.Now+316 {
		t.Fatal(f.Change)
	}
	f.Now = 1<<53 - 1
	f.check(Command{Action: "use", Target: f.Assets.Bag[4].ID, Confirm: true}, "INVALID_TARGET")
}
