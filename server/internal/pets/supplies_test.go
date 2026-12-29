package pets

import (
	"encoding/json"
	"testing"

	"lrmm/internal/economy"
	"lrmm/internal/store"
)

func (f *fixture) ownerUses(id string, confirm bool, want string) {
	f.Helper()
	before, _ := json.Marshal(f.Change)
	code := economy.Apply(f.Atlas, &f.Change, economy.Command{Action: "use", Target: id, Confirm: confirm})
	after, _ := json.Marshal(f.Change)
	if code != want || code != "" && string(before) != string(after) {
		f.Fatalf("owner got %q want %q: %s -> %s", code, want, before, after)
	}
}

func TestOwnerAndAllTeamPetsShareSelectedMedicineClock(t *testing.T) {
	f := setup(t)
	f.Now = 100_000
	f.Hero.Level = 11
	f.Hero.Stats.HP, f.Hero.Stats.MP = 1, 0
	a := &f.Assets
	for slot := range 3 {
		p := create(197, slot, 11, 0)
		p.Place, p.HP, p.MP = "team", 1, 0
		p.Protected = slot == 0
		a.Pets = append(a.Pets, p)
	}
	if !economy.Add(a, 4368, 4) || !economy.AddBound(a, 4368, 2) || !economy.Add(a, 4376, 4) || !economy.Add(a, 4367, 2) {
		t.Fatal("setup")
	}
	hp, boundHP, mp, otherHP := a.Bag[0].ID, a.Bag[1].ID, a.Bag[2].ID, a.Bag[3].ID
	f.ownerUses(hp, false, "")
	cmd := Command{Action: "pet_hp", Target: a.Pets[0].ID, Other: boundHP}
	f.check(cmd, "ITEM_COOLDOWN")
	clocks := a.MedicineReady
	f.check(Command{Action: "pet_mp", Target: cmd.Target, Other: mp}, "")
	if a.Pets[0].MP != 20 || a.MedicineReady[4376] != f.Now+232 || clocks[4376] != 0 {
		t.Fatal(f.Change)
	}
	f.check(Command{Action: "pet_hp", Target: a.Pets[1].ID, Other: otherHP}, "")
	f.Now += 231
	f.ownerUses(mp, false, "ITEM_COOLDOWN")
	f.Now++
	f.ownerUses(mp, false, "")
	f.Now += 83
	f.check(cmd, "ITEM_COOLDOWN")
	f.Now++
	previous := a.MedicineReady
	f.check(cmd, "")
	if previous[4368] != f.Now || a.MedicineReady[4368] != f.Now+316 || a.Bag[0].Qty != 3 || a.Bag[1].Qty != 1 ||
		a.Pets[0].HP != 61 || a.Pets[0].Bound || !a.Pets[0].Protected || a.Pets[1].HP != 31 ||
		f.Hero.Stats.HP != 61 || f.Hero.Stats.MP != 20 {
		t.Fatal(f.Change)
	}
	f.ownerUses(hp, true, "ITEM_COOLDOWN")
	cmd.Other = hp
	for i := 1; i < 3; i++ {
		cmd.Target = a.Pets[i].ID
		f.Now += 315
		f.check(cmd, "ITEM_COOLDOWN")
		f.Now++
		f.check(cmd, "")
	}
	if a.Pets[1].HP != 91 || a.Pets[2].HP != 61 || a.Bag[0].Qty != 1 || !store.CompatibleInventory(*a) {
		t.Fatal(f.Change)
	}
	// A separate owner at the same time has an independent dose schedule.
	g := setup(t)
	g.Now = f.Now
	g.Hero.Stats.HP = 1
	if !economy.Add(&g.Assets, 4368, 1) {
		t.Fatal("setup")
	}
	g.ownerUses(g.Assets.Bag[0].ID, false, "")
	if g.Hero.Stats.HP != 61 {
		t.Fatal(g.Change)
	}
}

func TestSelectedMedicineTargetsAndLegacyCare(t *testing.T) {
	f := setup(t)
	f.Hero.Stats.HP = 100
	p := create(2, 0, 1, 0)
	a := &f.Assets
	a.Pets = []store.Pet{p}
	for _, kind := range []int{4368, 8344, 4376, 8115, 3705} {
		if !economy.Add(a, kind, 2) {
			t.Fatal(kind)
		}
	}
	cmd := Command{Action: "pet_hp", Target: p.ID, Other: a.Bag[0].ID}
	f.check(cmd, "PET_NOT_TEAM")
	a.Pets[0].Place = "vault"
	f.check(cmd, "PET_STORED")
	a.Pets[0].Place = "team"
	a.Pets[0].HP = 0
	f.check(cmd, "PET_DEAD")
	a.Pets[0].HP = p.MaxHP
	for _, i := range []int{1, 2, 3} {
		wrong := cmd
		wrong.Other = a.Bag[i].ID
		f.check(wrong, "INVALID_TARGET")
	}
	wrong := cmd
	wrong.Other = "missing"
	f.check(wrong, "NO_ITEM")
	wrong.Target = "missing"
	f.check(wrong, "INVALID_TARGET")
	f.check(cmd, "CONFIRM_FULL")
	cmd.Confirm = true
	f.check(cmd, "")
	if a.Pets[0].HP != p.MaxHP || a.Bag[0].Qty != 1 {
		t.Fatal(f.Change)
	}
	cmd.Confirm = false
	f.check(cmd, "ITEM_COOLDOWN")
	cmd.Other = ""
	cmd.Confirm = true
	f.check(cmd, "ALREADY_FULL")
	a.Pets[0].HP = 1
	f.check(cmd, "")
	if a.Pets[0].HP != p.MaxHP || a.Bag[1].Qty != 1 || a.Bag[0].Qty != 1 {
		t.Fatal(f.Change)
	}
	zero := Command{Action: "pet_mp", Target: p.ID, Other: a.Bag[4].ID, Confirm: true}
	f.check(zero, "")
	f.check(zero, "")
	if len(a.Bag) != 4 || len(a.MedicineReady) != 1 || a.MedicineReady[4368] != f.Now+316 {
		t.Fatal(f.Change)
	}
}

func TestConfirmedFullPreservesAHiddenWound(t *testing.T) {
	f := setup(t)
	f.Hero.Level = 20
	f.Hero.Stats.HP = 100
	p := create(2, 0, 115, 4)
	p.Place, p.HP, p.MP, p.XP = "team", p.MaxHP-1, 124, 1033
	f.Assets.Pets = []store.Pet{p}
	if !economy.Add(&f.Assets, 4368, 1) || !economy.Add(&f.Assets, 4376, 1) {
		t.Fatal("setup")
	}
	cmd := Command{Action: "pet_hp", Target: p.ID, Other: f.Assets.Bag[0].ID}
	f.check(cmd, "CONFIRM_FULL")
	cmd.Confirm = true
	f.check(cmd, "")
	if f.Assets.Pets[0] != p || len(f.Assets.Bag) != 1 {
		t.Fatal(f.Change)
	}
	f.check(Command{Action: "pet_mp", Target: p.ID, Other: f.Assets.Bag[0].ID}, "")
	got := f.Assets.Pets[0]
	if got.Level != 115 || got.XP != 1033 || got.HP != 733 || got.MP != 51*248/62 || Effective(got, 20).MP != 51 {
		t.Fatal(got)
	}
}

func TestSelectedRevivalScrollRequiresPetrifiedPocketPet(t *testing.T) {
	f := setup(t)
	f.Hero.Stats.HP = 100
	a := &f.Assets
	if !PickupCore(a, 197) || !economy.Add(a, 434, 1) || !economy.Add(a, 8115, 2) || !economy.AddBound(a, 8115, 3) {
		t.Fatal("setup")
	}
	a.Pets[0].Protected = true
	before := a.Pets[0]
	if before.Alive() || !before.Petrified || before.HP != before.MaxHP || before.MP != before.MaxMP {
		t.Fatal(before)
	}
	cmd := Command{Action: "pet_scroll", Target: before.ID, Other: a.Bag[2].ID}
	a.Pets[0].Place = "vault"
	f.check(cmd, "PET_STORED")
	a.Pets[0].Place = "pocket"
	a.Pets[0].Petrified = false
	f.check(cmd, "PET_ALIVE")
	a.Pets[0].HP = 0
	f.check(cmd, "NOT_PETRIFIED")
	a.Pets[0].Place = "team"
	f.check(cmd, "NOT_PETRIFIED")
	a.Pets[0] = before
	wrong := cmd
	wrong.Other = "missing"
	f.check(wrong, "NO_ITEM")
	wrong.Other = a.Bag[0].ID
	f.check(wrong, "NO_ITEM")
	f.Hero.Map = "006"
	f.check(cmd, "")
	before.Petrified, before.Bound = false, true
	if a.Pets[0] != before || a.Bag[2].Qty != 2 || a.Bag[1].Qty != 2 || a.Bag[0].Qty != 1 || f.Hero.Gold != "1000" || !store.CompatibleInventory(*a) {
		t.Fatal(f.Change)
	}
	f.check(cmd, "PET_ALIVE")
	// An omitted source still uses 434 for a non-petrified fallen pet.
	a.Pets[0].HP, a.Pets[0].MP = 0, 0
	cmd.Other = ""
	f.check(cmd, "")
	if a.Pets[0] != before || len(a.Bag) != 2 || a.Bag[0].Kind != 8115 || a.Bag[1].ID == "" {
		t.Fatal(f.Change)
	}
	a.Pets[0].HP = 0
	f.check(cmd, "NO_ITEM")
}

func TestSelectedScrollNeverUnbindsOrSubstitutes(t *testing.T) {
	f := setup(t)
	a := &f.Assets
	if !PickupCore(a, 2) || !PickupCore(a, 85) || !economy.Add(a, 8115, 2) {
		t.Fatal("setup")
	}
	a.Pets[0].Bound = true
	id := a.Bag[0].ID
	for i := range 2 {
		before := a.Pets[i]
		cmd := Command{Action: "pet_scroll", Target: before.ID, Other: id}
		f.check(cmd, "")
		before.Petrified = false
		if a.Pets[i] != before || !a.Pets[i].Alive() || a.Pets[i].Bound != (i == 0) {
			t.Fatal(f.Change)
		}
	}
	if len(a.Bag) != 0 || !store.CompatibleInventory(*a) {
		t.Fatal(f.Change)
	}
}
