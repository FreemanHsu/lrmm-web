package store

import (
	"reflect"
	"testing"
)

func samplePet(kind int, place string, slot int) Pet {
	return Pet{ID: unique(), Kind: kind, Place: place, Slot: slot, Level: 1, MaxHP: 30, MaxMP: 10}
}

func TestPetLimits(t *testing.T) {
	a := Assets{}
	for place, limit := range map[string]int{"pocket": 20, "team": 3, "vault": 80} {
		for slot := range limit {
			a.Pets = append(a.Pets, samplePet(2, place, slot))
		}
		if validInventory(Assets{Pets: []Pet{samplePet(2, place, limit)}}) {
			t.Fatal("accepted excess slot", place)
		}
	}
	if !validInventory(a) {
		t.Fatal("rejected full containers")
	}
	p := samplePet(2, "team", 0)
	p.Gear = Item{ID: unique(), Kind: 1330, Qty: 1, Slot: -1}
	q := samplePet(85, "pocket", 0)
	q.Gear = p.Gear
	sameID := p
	sameID.Place = "vault"
	sameID.Gear = Item{}
	for _, bad := range []Assets{
		{Pets: []Pet{p, q}}, {Pets: []Pet{p, sameID}},
		{Pets: []Pet{p, samplePet(85, "team", 0)}},
		{Pets: []Pet{p}, Bag: []Item{{ID: p.Gear.ID, Kind: 1330, Qty: 1, Slot: 0}}},
		{Vault: []Item{{ID: unique(), Kind: 1330, Qty: 2, Slot: 0}}},
		{Pity: map[int]int{0: 1}}, {Pity: map[int]int{2: -1}}, {MixSkill: -1},
	} {
		if validInventory(bad) {
			t.Fatal("accepted invalid assets", bad)
		}
	}
	for _, mutate := range []func(*Pet){
		func(p *Pet) { p.Place = "bag" }, func(p *Pet) { p.Slot = -1 }, func(p *Pet) { p.ID = "" },
		func(p *Pet) { p.Kind = 0 }, func(p *Pet) { p.Level = 0 }, func(p *Pet) { p.XP = -1 }, func(p *Pet) { p.Bonus = -1 },
		func(p *Pet) { p.HP = -1 }, func(p *Pet) { p.HP = 31 }, func(p *Pet) { p.MaxHP = 0 },
		func(p *Pet) { p.MP = -1 }, func(p *Pet) { p.MP = 11 },
		func(p *Pet) { p.Gear.ID = "" }, func(p *Pet) { p.Gear.Slot = 0 }, func(p *Pet) { p.Gear.Kind = 5917 }, func(p *Pet) { p.Gear.Qty = 2 },
	} {
		bad := p
		mutate(&bad)
		if validInventory(Assets{Pets: []Pet{bad}}) {
			t.Fatal("accepted invalid pet", bad)
		}
	}
}

func TestPetCommit(t *testing.T) {
	ctx := t.Context()
	s := New(testPool(t))
	check(t, Migrate(ctx, s.pool))
	commit := func(c Change) error { return s.CommitGame(ctx, []Change{c}) }
	c := newChange(t, s)
	p := samplePet(2, "team", 0)
	p.HP, p.MP = 20, 7
	gear := Item{ID: unique(), Kind: 1330, Qty: 1, Slot: 0}
	c.Assets.Bag = []Item{gear}
	c.Assets.Pets = []Pet{p}
	c.Assets.Pity[85] = 9
	c.Assets.Grants["pet"] = true
	c.Hero.Gold, c.Reason = "1000", "starter"
	check(t, commit(c))
	c = nextChange(c)
	d := Drop{ID: unique(), Kind: 100085, Qty: 1, Map: c.Hero.Map, Cell: c.Hero.Cell, Owner: c.Hero.ID, Protected: c.Now + 1, Expires: c.Now + 2000}
	c.Kill = unique()
	c.Spawn = []Drop{d}
	c.Assets.Pity[85] = 0
	c.Assets.Pity[2] = 3
	check(t, commit(c))
	c = nextChange(c)
	c.Pickup = d.ID
	q := samplePet(85, "pocket", 0)
	q.Origin, q.Focus, q.Sex, q.Petrified = "核心", "力", "雄", true
	q.HP, q.MP = q.MaxHP, q.MaxMP
	live := q
	live.Petrified = false
	for _, pets := range [][]Pet{{p}, {p, live}, {p, samplePet(2, "pocket", 0)}, {p, samplePet(85, "vault", 0)}, {q, samplePet(85, "pocket", 1)}, {p, q, samplePet(85, "pocket", 1)}} {
		c.Assets.Pets = pets
		wantCode(t, commit(c), "INVALID_ASSETS")
	}
	c.Assets.Pets = []Pet{p, q}
	concurrent(t, "REPLAY", func(int) error { return commit(c) })
	c = nextChange(c)
	p.Gear = gear
	p.Gear.Slot = -1
	p.Place, p.Slot = "vault", 79
	c.Assets.Bag = []Item{}
	c.Assets.Pets = []Pet{p, live}
	check(t, commit(c))
	s.pool.Close()
	s = New(testPool(t))
	actual, err := s.Assets(ctx, c.Hero.ID)
	check(t, err)
	if !reflect.DeepEqual(actual, nextChange(c).Assets) {
		t.Fatal("lost pets or pity", actual)
	}
	c = nextChange(c)
	p.Kind = 85
	c.Assets.Pets = []Pet{p, live}
	wantCode(t, commit(c), "INVALID_ASSETS")
	product := samplePet(53, "pocket", 0)
	product.Bonus = 2
	c.Assets.Pets = []Pet{product}
	c.Assets.Bag = []Item{gear}
	c.Assets.MixSkill = 1
	c.Hero.Gold, c.Reason = "900", "mix"
	bad := c
	bad.Op.Digest = ""
	if err := commit(bad); err == nil || Code(err) != "" {
		t.Fatal("expected receipt constraint failure", err)
	}
	after, err := s.Assets(ctx, c.Hero.ID)
	check(t, err)
	if !reflect.DeepEqual(actual, after) {
		t.Fatal("failed mix leaked assets")
	}
	check(t, commit(c))
	var ok bool
	check(t, s.pool.QueryRow(ctx, `SELECT
		(SELECT count(*)=3 AND count(prior)=2 AND count(current_state)=1 FROM pet_ledger WHERE character_id::text=$1 AND version=5)
		AND EXISTS(SELECT FROM pet_ledger t JOIN pickups x ON t.character_id=x.picked_by AND t.version=x.version
			WHERE x.drop_id=$2 AND t.pet_id=$3 AND t.prior IS NULL AND t.current_state->>'kind'='85' AND t.current_state->>'hp'='30' AND t.current_state->>'petrified'='true')
		AND EXISTS(SELECT FROM item_ledger WHERE item_id=$4 AND version=4 AND prior->>'place'='bag' AND current_state->>'place'=$5)
		AND EXISTS(SELECT FROM item_ledger WHERE item_id=$4 AND version=5 AND prior->>'place'=$5 AND current_state->>'place'='bag')
		AND EXISTS(SELECT FROM pet_progress_ledger WHERE character_id::text=$1 AND version=2 AND pity_before->>'85'='9' AND pity_after->>'85'='0')
		AND EXISTS(SELECT FROM pet_progress_ledger JOIN gp_ledger USING(character_id,version) JOIN receipts USING(character_id,version)
			WHERE character_id::text=$1 AND request_id=$6 AND delta=-100 AND mix_before=0 AND mix_after=1)`,
		c.Hero.ID, d.ID, q.ID, gear.ID, "pet:"+p.ID, c.Op.RequestID).Scan(&ok))
	if !ok {
		t.Fatal("pet ledger mismatch")
	}
	other := newChange(t, s)
	for _, pet := range []Pet{q, product} {
		other.Assets.Pets = []Pet{pet}
		wantCode(t, commit(other), "INVALID_ASSETS")
	}
	c = nextChange(c)
	c.Assets.Pets = []Pet{q}
	wantCode(t, commit(c), "INVALID_ASSETS")
}

func TestConcurrentPetOrigin(t *testing.T) {
	ctx := t.Context()
	s := New(testPool(t))
	check(t, Migrate(ctx, s.pool))
	p := samplePet(2, "pocket", 0)
	changes := []Change{newChange(t, s), newChange(t, s)}
	for i := range changes {
		changes[i].Assets.Pets = []Pet{p}
	}
	concurrent(t, "INVALID_ASSETS", func(i int) error { return s.CommitGame(ctx, changes[i:i+1]) })
}

func TestPetIdentityCannotBeRewritten(t *testing.T) {
	p := samplePet(1, "pocket", 0)
	p.HP, p.MP, p.Origin, p.Focus, p.Sex, p.Petrified = p.MaxHP, p.MaxMP, "核心", "敏", "雄", true
	if !p.ValidIdentity() || !pickedCore(nil, []Pet{p}, 1) {
		t.Fatal(p)
	}
	for _, rewrite := range []func(*Pet){
		func(x *Pet) { x.Focus = "力" }, func(x *Pet) { x.Sex = "雌" }, func(x *Pet) { x.Origin = "合成" },
	} {
		q := p
		rewrite(&q)
		if immutablePet(p, q) {
			t.Fatal(q)
		}
	}
	q := p
	q.Petrified = false
	if !immutablePet(p, q) || immutablePet(q, p) || pickedCore(nil, []Pet{q}, 1) {
		t.Fatal(q)
	}
	p.Place = "team"
	if p.ValidIdentity() {
		t.Fatal("petrified pet in team")
	}
}
