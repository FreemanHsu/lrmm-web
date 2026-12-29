package store

import (
	"slices"
	"testing"
)

func TestMedicineClockAndRewards(t *testing.T) {
	x := Item{ID: "red", Kind: 4368, Qty: 2}
	y := x
	y.Qty--
	old := Assets{Bag: []Item{x}, MedicineReady: map[int]int64{4368: 100}}
	c := Change{Reason: "use", Now: 100, Assets: Assets{Bag: []Item{y}, MedicineReady: map[int]int64{4368: 416}}}
	for _, action := range []string{"use", "pet_hp"} {
		c.Reason = action
		if !validSupplies(old, 0, c) {
			t.Fatal(action)
		}
	}
	c.Now = 99
	c.Assets.MedicineReady[4368] = 415
	if validSupplies(old, 0, c) {
		t.Fatal("early dose")
	}
	c.Now = 100
	if validSupplies(old, 0, c) {
		t.Fatal("forged clock")
	}
	c.Assets.MedicineReady[4368] = 416
	c.Reason = "pet_mp"
	if validSupplies(old, 0, c) {
		t.Fatal("wrong resource")
	}
	c = Change{Reason: "grant", Assets: Assets{Grants: map[string]bool{"expedition": true}, Bag: []Item{
		{ID: "book", Kind: 3316, Qty: 1, Bound: true}, {ID: "home", Kind: 8593, Qty: 99, Bound: true, Slot: 1}, {ID: "revive", Kind: 8115, Qty: 10, Bound: true, Slot: 2},
	}}}
	if !validSupplies(Assets{}, 0, c) {
		t.Fatal("gift denied")
	}
	for i := range c.Assets.Bag {
		c.Assets.Bag[i].Bound = false
		if validSupplies(Assets{}, 0, c) {
			t.Fatal("unbound gift", i)
		}
		c.Assets.Bag[i].Bound = true
	}
	if validSupplies(Assets{Grants: c.Assets.Grants}, 0, c) {
		t.Fatal("repeat gift")
	}
}

func TestDyeAndPassAtomic(t *testing.T) {
	ctx := t.Context()
	s := New(testPool(t))
	check(t, Migrate(ctx, s.pool))
	c := newChange(t, s)
	dye := Item{ID: unique(), Kind: 807, Qty: 1}
	c.Assets.Bag = []Item{dye}
	c.Reason = "buy"
	check(t, s.CommitGame(ctx, []Change{c}))
	c = nextChange(c)
	c.Reason = "use"
	c.Assets.Bag = nil
	c.Hero.Head = 22176
	wantCode(t, s.CommitGame(ctx, []Change{c}), "INVALID_ASSETS")
	c.Hero.Head = 23017
	// Reject a later stage of the same transaction and check both durable values.
	c.Kill = unique()
	c.Spawn = []Drop{{ID: unique(), Kind: 4366, Owner: c.Hero.ID, Map: c.Hero.Map, Cell: c.Hero.Cell, Qty: 1, Protected: c.Now + 30000, Expires: c.Now + 120000}}
	c.Pickup = unique()
	wantCode(t, s.CommitGame(ctx, []Change{c}), "DROP_UNAVAILABLE")
	verify := func(head int, held bool) {
		t.Helper()
		h, err := readCharacter(s.pool.QueryRow(ctx, characterSQL, c.Account))
		check(t, err)
		a, err := s.Assets(ctx, c.Hero.ID)
		check(t, err)
		if h.Head != head || slices.Contains(a.Bag, dye) != held {
			t.Fatal("torn dye", h.Head, held)
		}
	}
	verify(8569, true)
	c.Pickup, c.Kill, c.Spawn = "", "", nil
	check(t, s.CommitGame(ctx, []Change{c}))
	verify(23017, false)
	wantCode(t, s.CommitGame(ctx, []Change{c}), "REPLAY")
	c = nextChange(c)
	c.Reason = "battle"
	c.Kill = unique()
	d := Drop{ID: unique(), Kind: PassKind, Owner: c.Hero.ID, Map: c.Hero.Map, Cell: c.Hero.Cell, Qty: 1, Protected: c.Now + 30000, Expires: c.Now + 120000}
	other := d
	other.ID = unique()
	other.Kind = 4366
	c.Spawn = []Drop{d, other}
	check(t, s.CommitGame(ctx, []Change{c}))
	c = nextChange(c)
	c.Reason = "pickup"
	c.Pickup = other.ID
	pass := Item{ID: unique(), Kind: PassKind, Qty: 1, Bound: true, ExpiresAt: c.Now + PassLifetimeMS}
	c.Assets.Bag = []Item{pass, {ID: unique(), Kind: 4366, Qty: 1, Slot: 1}}
	wantCode(t, s.CommitGame(ctx, []Change{c}), "INVALID_ASSETS")
	c.Pickup = d.ID
	c.Assets.Bag = []Item{pass}
	c.Assets.Bag[0].ExpiresAt++
	wantCode(t, s.CommitGame(ctx, []Change{c}), "INVALID_ASSETS")
	c.Assets.Bag[0] = pass
	check(t, s.CommitGame(ctx, []Change{c}))
	wantCode(t, s.CommitGame(ctx, []Change{c}), "REPLAY")
	c = nextChange(c)
	c.Reason = "deposit"
	c.Assets.Vault, c.Assets.Bag = c.Assets.Bag, nil
	c.Assets.Vault[0].ExpiresAt++
	wantCode(t, s.CommitGame(ctx, []Change{c}), "INVALID_ASSETS")
	c.Assets.Vault[0] = pass
	check(t, s.CommitGame(ctx, []Change{c}))
	c = nextChange(c)
	c.Reason = "expire_item"
	c.Assets.Vault = nil
	c.Now = pass.ExpiresAt - 1
	wantCode(t, s.CommitGame(ctx, []Change{c}), "INVALID_ASSETS")
	c.Now++
	check(t, s.CommitGame(ctx, []Change{c}))
	a, err := s.Assets(ctx, c.Hero.ID)
	check(t, err)
	if len(a.Bag)+len(a.Vault) != 0 {
		t.Fatal("expired pass not cleared")
	}
}

func TestScrollRequiresExactPetAndBinding(t *testing.T) {
	first := Pet{ID: "first", Place: "pocket", Petrified: true, Protected: true, HP: 15, MaxHP: 15, MP: 4, MaxMP: 4}
	second := first
	second.ID = "second"
	second.Slot = 1
	old := []Pet{first, second}
	scroll := Item{ID: "scroll", Kind: 8115, Bound: true}
	next := slices.Clone(old)
	if validScroll(old, next, "first", scroll) {
		t.Fatal("nothing revived")
	}
	next[0].Petrified = false
	if validScroll(old, next, "first", scroll) {
		t.Fatal("lost binding")
	}
	next[0].Bound = true
	if validScroll(old, next, "second", scroll) || !validScroll(old, next, "first", scroll) {
		t.Fatal("wrong beneficiary")
	}
	next[0].Protected = false
	if validScroll(old, next, "first", scroll) {
		t.Fatal("lost protection")
	}
}
