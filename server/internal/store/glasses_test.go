package store

import "testing"

func TestGlassesClockAndProvenance(t *testing.T) {
	g := Item{ID: unique(), Kind: Glasses, Slot: -1, Qty: 1, WornMS: 1234}
	p := samplePet(53, "team", 0)
	p.Origin, p.Sex, p.Focus, p.HP, p.Gear = "合成", "雌", "运", 5, g
	old := Assets{Pets: []Pet{p}}
	if !CompatibleInventory(old) {
		t.Fatal("valid equipment rejected")
	}
	after := func(q Pet, n int) Change {
		ch := Change{Assets: Assets{Pets: []Pet{q}}}
		if n != 0 {
			ch.PetWear = map[string]int{g.ID: n}
		}
		return ch
	}
	for _, bad := range []func(*Pet){
		func(q *Pet) { q.Origin = "初宠" },
		func(q *Pet) { q.Gear.Qty = 2 },
		func(q *Pet) { q.Gear.WornMS = -1 },
		func(q *Pet) { q.Gear.WornMS = GlassesLifeMS },
		func(q *Pet) { q.Gear.Kind = 1330 },
		func(q *Pet) { q.Gear.Upgrade = 1 },
	} {
		q := p
		bad(&q)
		if CompatibleInventory(Assets{Pets: []Pet{q}}) {
			t.Fatal(q)
		}
	}
	charged := p
	charged.Gear.WornMS += 50
	empty := p
	empty.Gear = Item{}
	pause := p
	pause.Place = "pocket"
	if !validGlassesChange(old, after(charged, 50)) || !validGlassesChange(old, after(empty, GlassesLifeMS-g.WornMS)) {
		t.Fatal("valid charge rejected")
	}
	for _, bad := range []Change{after(charged, 0), after(charged, 49), after(empty, 0), after(empty, GlassesLifeMS), after(p, -1), after(p, 10)} {
		if validGlassesChange(old, bad) {
			t.Fatal("undocumented or wrong charge", bad)
		}
	}
	if validGlassesChange(Assets{Pets: []Pet{pause}}, after(charged, 50)) || validGlassesChange(Assets{}, after(p, 0)) {
		t.Fatal("charged a pocket or fabricated gear")
	}
	g.Slot = 3
	ch := after(empty, 0)
	ch.Reason = "pet_unequip"
	ch.Assets.Bag = []Item{g}
	if !validGlassesChange(old, ch) {
		t.Fatal("legitimate return")
	}
	ch.Assets.Bag[0].WornMS = 0
	if validGlassesChange(old, ch) {
		t.Fatal("refreshed on removal")
	}
}

func TestGlassesTradePreservesUse(t *testing.T) {
	order, states := tradeSample()
	x := &states[0].Assets.Bag[1]
	x.Kind, x.WornMS = Glasses, GlassesLifeMS-100
	transferred, err := PlanTrade(order, states)
	check(t, err)
	bag := transferred[1].Assets.Bag
	if len(bag) != 2 || bag[1].WornMS != x.WornMS || bag[1].ID != x.ID {
		t.Fatal(bag)
	}
	x.Bound = true
	if _, err = PlanTrade(order, states); Code(err) != "BOUND_ASSET" {
		t.Fatal(err)
	}
	x.Bound = false
	p := &states[1].Assets.Pets[1]
	p.Gear = *x
	p.Gear.ID, p.Gear.Slot = unique(), -1
	p.Origin, p.Sex, p.Focus = "合成", "雌", "力"
	if _, err = PlanTrade(order, states); Code(err) != "PET_EQUIPPED" {
		t.Fatal(err)
	}
}
