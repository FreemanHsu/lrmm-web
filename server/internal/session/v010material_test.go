package session

import (
	"slices"
	"strconv"
	"testing"
	"time"

	"lrmm/internal/combat"
	"lrmm/internal/economy"
	"lrmm/internal/maps"
	"lrmm/internal/quests"
	"lrmm/internal/store"
)

func materialFixture(t *testing.T) (*Service, store.Change) {
	t.Helper()
	a, err := maps.Load()
	if err != nil {
		t.Fatal(err)
	}
	s := &Service{atlas: a, drops: map[string]store.Drop{}, roll: func(n int) int { return n - 1 }}
	ch := store.Change{Now: 1, Hero: store.Character{ID: "1", Level: 21, Experience: "0", Gold: "0", Map: "052", EntryLayer: 102, Cell: maps.Cell{141, 35}, Stats: store.Templates()[0].Stats}}
	return s, ch
}

// No forced contribution. Run an actual attack while another eligible-looking
// player stands nearby without attacking. Zero drop rate forces a missed draw.
func TestV010MaterialCombat(t *testing.T) {
	s, ch := materialFixture(t)
	a := combat.NewWithRates(s.atlas, combat.Rates{Experience: 1, Gold: 1, DropPercent: 0})
	entries, _, err := combat.Publication(s.atlas)
	if err != nil {
		t.Fatal(err)
	}
	for _, site := range entries {
		if site.Zone == ch.Hero.Map && site.Kind == 259 {
			ch.Hero.Cell, ch.Hero.EntryLayer = site.Cell, site.Layer
			break
		}
	}
	p := combat.Player{Hero: ch.Hero, Party: "p", Admission: "one", PartyVersion: 1}
	p.Hero.Stats.Str = 10000
	p.Hero.Stats.Aim = 10000
	other := p
	other.Hero.ID, other.Admission = "2", "two"
	for _, m := range a.Visible(ch.Hero) {
		if m.Kind == 259 && m.Cell == ch.Hero.Cell {
			p.Target = m.ID
		}
	}
	if p.Target == "" {
		t.Fatal("missing red source")
	}
	for range 400 {
		for _, o := range a.Step([]combat.Player{p, other}) {
			if o.Kill == "" {
				continue
			}
			if !slices.Equal(o.MaterialRolls, []int{8624, 365}) || len(o.Personal["1"]) != 0 || !slices.Equal(o.Eligible, []string{"1"}) {
				t.Fatal(o)
			}
			shares, _ := s.payouts(nil, []combat.Outcome{o})
			if len(shares) != 1 || len(shares["1"]) != 1 {
				t.Fatal(shares)
			}
			s.applyShare(&ch, "", shares["1"][0])
			if ch.Assets.MaterialMiss[8624] != 1 || ch.Assets.MaterialMiss[365] != 1 || len(ch.Assets.MaterialMiss) != 2 {
				t.Fatal(ch.Assets.MaterialMiss)
			}
			return
		}
	}
	t.Fatal("no kill")
}

func TestV010MaterialPerRecipient(t *testing.T) {
	s, ch := materialFixture(t)
	o := combat.Outcome{ID: "1", Kill: "k", Kind: 259, Cell: ch.Hero.Cell, Party: "p", PartyVersion: 1, Eligible: []string{"1", "2", "3"},
		MaterialRolls: []int{8624, 8624}, Personal: map[string][]int{"2": {8624}}, Items: []int{5917}}
	a, _ := s.payouts(nil, []combat.Outcome{o})
	for _, id := range o.Eligible {
		c := ch
		c.Hero.ID = id
		c.Assets.MaterialMiss = map[int]int{8624: 4, 8627: 2}
		if id == "3" {
			c.Assets.MaterialMiss[8624] = 1
		}
		before := c.Assets
		c.Assets = copyAssets(before)
		s.applyShare(&c, "", a[id][0])
		if before.MaterialMiss[8624] != map[string]int{"1": 4, "2": 4, "3": 1}[id] || c.Assets.MaterialMiss[8627] != 2 {
			t.Fatal("aliased progress")
		}
		ds := c.Settlements[0].Drops
		if len(ds) != 1 || ds[0].Owner != id {
			t.Fatal(id, ds)
		}
		if id == "3" {
			if ds[0].Kind != 5917 || c.Assets.MaterialMiss[8624] != 2 {
				t.Fatal("gear or duplicate roll", ds)
			}
		} else if ds[0].Kind != 8624 || c.Assets.MaterialMiss[8624] != 0 || ds[0].Protected != ds[0].Expires {
			t.Fatal(id, ds)
		}
	}
}

func TestV010MaterialBlockedPickup(t *testing.T) {
	s, ch := materialFixture(t)
	if !economy.Add(&ch.Assets, 5905, 80) {
		t.Fatal("bag fixture")
	}
	forced := func() store.Drop {
		t.Helper()
		for i := 1; i <= 5; i++ {
			s.applyShare(&ch, "", payout{cell: ch.Hero.Cell, materialRolls: []int{8624}, row: store.Settlement{Kind: 259}})
			ds := ch.Settlements[len(ch.Settlements)-1].Drops
			if i < 5 {
				if len(ds) != 0 || ch.Assets.MaterialMiss[8624] != i {
					t.Fatal(i, ds)
				}
				continue
			}
			if len(ds) != 1 || ds[0].Kind != 8624 || ch.Assets.MaterialMiss[8624] != 0 {
				t.Fatal("missing fifth", ds)
			}
			s.drops[ds[0].ID] = ds[0]
			return ds[0]
		}
		panic("unreachable")
	}
	first := forced()
	if s.pickup(&ch, first.ID, true) != "FULL" || ch.Pickup != "" {
		t.Fatal("full")
	}
	ch.Now = first.Expires
	if s.pickup(&ch, first.ID, false) != "DROP_GONE" {
		t.Fatal("expired")
	}
	next := forced()
	if first.ID == next.ID {
		t.Fatal("reused drop")
	}
	ch.Assets.Bag = ch.Assets.Bag[:79]
	if s.pickup(&ch, next.ID, true) != "" || !ch.Assets.Bag[79].Bound {
		t.Fatal("recovery")
	}
}

func TestV010MaterialExpedition(t *testing.T) {
	s, ch := materialFixture(t)
	ch.Assets.Quests = map[int]int{2: 2}
	for i, site := range []struct {
		zone                            string
		layer, x, y, level, mob, amount int
	}{
		{"052", 102, 151, 25, 21, 259, 3}, {"033", 103, 168, 225, 40, 109, 5}, {"031", 102, 32, 93, 60, 264, 3},
		{"035", 101, 218, 127, 80, 281, 5}, {"072", 254, 98, 164, 100, 374, 3}, {"075", 103, 27, 116, 130, 385, 5},
		{"091", 254, 135, 130, 150, 863, 3}, {"094", 102, 59, 53, 170, 1909, 5}, {"245", 102, 116, 112, 190, 2034, 7},
	} {
		h := &ch.Hero
		h.Map, h.EntryLayer, h.Cell, h.Level = site.zone, site.layer, maps.Cell{site.x, site.y}, site.level
		h.Experience = strconv.Itoa(combat.NextXP(h.Level - 1))
		id := strconv.Itoa(201 + i)
		kind := 8624 + 3*min(3, i/2)
		checkCode := func(got, want string) {
			t.Helper()
			if got != want {
				t.Fatal(id, got, want)
			}
		}
		roll := func() []store.Drop {
			s.applyShare(&ch, "", payout{cell: h.Cell, materialRolls: []int{kind}, row: store.Settlement{Kind: site.mob}})
			var items []store.Drop
			for _, d := range ch.Settlements[len(ch.Settlements)-1].Drops {
				if d.Kind == kind {
					items = append(items, d)
				}
			}
			return items
		}
		// Collect red for 201 and 202 before accepting either. Leave the
		// remaining colors to their individual chapters, with every roll bad.
		count := site.amount
		if i == 0 {
			count = 8
		} else if i == 1 {
			count = 0
		}
		for k := 1; k <= count*5; k++ {
			ds := roll()
			if k%5 != 0 {
				if len(ds) != 0 {
					t.Fatal(id, k)
				}
				continue
			}
			if len(ds) != 1 {
				t.Fatal(id, k, ds)
			}
			s.drops[ds[0].ID] = ds[0]
			checkCode(s.pickup(&ch, ds[0].ID, k%2 == 0), "")
			delete(s.drops, ds[0].ID)
		}
		checkCode(quests.Apply(s.atlas, &ch, "quest_start", id), "")
		if i == 0 {
			here := *h
			bank := func(action, target string) {
				h.Map, h.EntryLayer, h.Cell = "057", 254, maps.Cell{73, 84}
				v := economy.View(s.atlas, *h, ch.Assets, ch.Now)["storage"].(map[string]any)
				checkCode(economy.Apply(s.atlas, &ch, economy.Command{Action: action, Target: target, Amount: 6, NPC: v["npc"].(string), Quote: v["quote"].(string)}), "")
				*h = here
			}
			bank("deposit", ch.Assets.Bag[0].ID)
			for range 6 {
				if len(roll()) != 0 || ch.Assets.MaterialMiss[kind] != 0 {
					t.Fatal("warehouse limit")
				}
			}
			checkCode(quests.Apply(s.atlas, &ch, "quest_finish", id), "QUEST_MATERIAL")
			bank("withdraw", ch.Assets.Vault[0].ID)
		}
		checkCode(quests.Apply(s.atlas, &ch, "quest_finish", id), "")
		checkCode(quests.Apply(s.atlas, &ch, "quest_finish", id), "ALREADY_CLAIMED")
		if i == 0 {
			if len(ch.Assets.Bag) != 1 || ch.Assets.Bag[0].Qty != 5 {
				t.Fatal("wrong red remainder")
			}
		} else if len(ch.Assets.Bag) != 0 {
			t.Fatal("wrong remainder", id)
		}
		if i == 1 || i == 3 || i == 5 || i == 8 {
			for range 6 {
				if len(roll()) != 0 || ch.Assets.MaterialMiss[kind] != 0 {
					t.Fatal("completed", id)
				}
			}
		}
	}
}

func TestV010MaterialPostgres(t *testing.T) {
	ctx, db := t.Context(), database(t)
	s := New(db, world, time.Now, time.Hour)
	defer s.Close()
	token, _, _ := activePlayer(t, s, db)
	l := s.leases[token]
	s.roll = func(n int) int { return n - 1 }
	for i := 1; i <= 5; i++ {
		ch := l.change(s.now().UnixMilli(), "combat")
		ch.Op.RequestID, ch.Op.Digest = nonce(), nonce()
		o := combat.Outcome{ID: l.actor.ID, Kill: nonce(), Kind: 259, Cell: l.actor.Cell, Eligible: []string{l.actor.ID}, MaterialRolls: []int{8624}}
		shares, _ := s.payouts(nil, []combat.Outcome{o})
		s.applyShare(&ch, "", shares[l.actor.ID][0])
		if i == 5 {
			bad := ch
			bad.Pickup = nonce()
			if code := store.Code(s.commit([]store.Change{bad})); code != "DROP_UNAVAILABLE" {
				t.Fatal("late rollback", code)
			}
			a, err := db.Assets(ctx, l.actor.ID)
			if err != nil || a.MaterialMiss[8624] != 4 || l.assets.MaterialMiss[8624] != 4 {
				t.Fatal("progress not rolled back", a.MaterialMiss, err)
			}
		}
		if err := s.commit([]store.Change{ch}); err != nil {
			t.Fatal(i, err)
		}
		l.acceptGame(ch)
		if code := store.Code(s.commit([]store.Change{ch})); code != "REPLAY" {
			t.Fatal("double commit", code)
		}
		a, err := db.Assets(ctx, l.actor.ID)
		if err != nil || a.MaterialMiss[8624] != i%5 {
			t.Fatal(i, err, a.MaterialMiss)
		}
		l.assets = a
	}
	drops, err := db.Drops(ctx, s.now().UnixMilli())
	if err != nil {
		t.Fatal(err)
	}
	count := 0
	for _, d := range drops {
		if d.Owner == l.actor.ID && d.Kind == 8624 {
			count++
		}
	}
	if count != 1 {
		t.Fatal("missing or duplicated guaranteed drop", count)
	}
}

func TestV010MaterialKinds(t *testing.T) {
	// A late pickup can satisfy a requirement after the next kill missed.
	// Keep the legacy stackable items' ordinary pickup behavior intact.
	s, ch := materialFixture(t)
	for _, kind := range []int{178, 179, 180, 354, 355, 356, 357, 4418, 8624, 8627, 8630, 8633} {
		a := store.Assets{}
		for i := 1; i <= 5; i++ {
			row := store.Settlement{}
			materialGuarantee(&a, payout{materialRolls: []int{kind}}, &row)
			if a.MaterialMiss[kind] != i%5 || len(row.Drops) != i/5 {
				t.Fatal(kind, i, row, a.MaterialMiss)
			}
		}
		if a.MaterialMiss != nil {
			t.Fatal("empty counter should round-trip through omitempty")
		}
	}
	prior := store.Assets{MaterialMiss: map[int]int{8624: 2, 354: 1}}
	ch.Assets = copyAssets(prior)
	if !economy.Add(&ch.Assets, 8624, 7) {
		t.Fatal("invalid fixture")
	}
	d := store.Drop{ID: "last", Owner: ch.Hero.ID, Cell: ch.Hero.Cell, Map: ch.Hero.Map, Kind: 8624, Qty: 1, Expires: ch.Now + 120000}
	s.drops[d.ID] = d
	if s.pickup(&ch, d.ID, true) != "" || ch.Assets.MaterialMiss[8624] != 0 || ch.Assets.MaterialMiss[354] != 1 || prior.MaterialMiss[8624] != 2 {
		t.Fatal("late pickup", ch.Assets.MaterialMiss)
	}
	for _, k := range []int{354, 355, 356, 357} {
		if materialOutstanding(store.Assets{Vault: []store.Item{{Kind: k, Qty: 1}}}, k) || materialOutstanding(store.Assets{Quests: map[int]int{2: 2}}, k) {
			t.Fatal("legacy duplicate", k)
		}
	}
	if materialOutstanding(store.Assets{Quests: map[int]int{2: 1}}, 354) || !materialOutstanding(store.Assets{Quests: map[int]int{2: 1}}, 357) {
		t.Fatal("tree stage")
	}
	var a store.Assets
	row := store.Settlement{}
	materialGuarantee(&a, payout{materialRolls: []int{5917, 4338}}, &row)
	if len(a.MaterialMiss) != 0 || len(row.Drops) != 0 {
		t.Fatal("shared loot affected")
	}
}

func TestV010MaterialSharedComponent(t *testing.T) {
	s, ch := materialFixture(t)
	// The normal roll always belongs to seat 1. Seat 2 has a quest. Seat 3
	// has the same quest but has enough in storage. Seat 4 has no quest.
	o := combat.Outcome{ID: "1", Kill: "k", Kind: 5, Cell: ch.Hero.Cell, Party: "p", PartyVersion: 1, Eligible: []string{"1", "2", "3", "4"},
		MaterialRolls: []int{376}, Items: []int{376}}
	a, _ := s.payouts(nil, []combat.Outcome{o})
	var fallback store.Drop
	for _, id := range o.Eligible {
		c := ch
		c.Hero.ID = id
		if id != "4" {
			c.Assets.Quests = map[int]int{401: 1}
		}
		if id == "3" {
			c.Assets.Vault = []store.Item{{Kind: 376, Qty: 1}}
		}
		c.Assets.MaterialMiss = map[int]int{376: 4}
		s.applyShare(&c, "", a[id][0])
		ds := c.Settlements[0].Drops
		if c.Assets.MaterialMiss[376] != 0 {
			t.Fatal(id, "stale counter")
		}
		if id == "3" || id == "4" {
			if len(ds) != 0 {
				t.Fatal("unneeded fallback", id, ds)
			}
			continue
		}
		if len(ds) != 1 || ds[0].Kind != 376 || ds[0].Owner != id {
			t.Fatal(id, ds)
		}
		d := ds[0]
		s.drops[d.ID] = d
		if (id == "2") != (d.Protected == d.Expires) {
			t.Fatal(id, "wrong protection")
		}
		if code := s.pickup(&c, d.ID, true); code != "" || len(c.Assets.Bag) != 1 || c.Assets.Bag[0].Bound != (id == "2") {
			t.Fatal(id, code, c.Assets.Bag)
		}
		if id == "2" {
			fallback = d
		}
	}
	ch.Hero.ID = "2"
	ch.Assets.Quests = map[int]int{401: 2}
	if code := s.pickup(&ch, fallback.ID, false); code != "MATERIAL_LIMIT" {
		t.Fatal("stale fallback", code)
	}
	ch.Assets.Quests[401] = 1
	if !economy.Add(&ch.Assets, 376, 1) {
		t.Fatal("ordinary fixture")
	}
	if code := s.pickup(&ch, fallback.ID, false); code != "MATERIAL_LIMIT" {
		t.Fatal("already replenished", code)
	}
	ch.Assets.Quests[401] = 2
	ordinary := fallback
	ordinary.ID = "next"
	ordinary.Protected = ch.Now + 15000
	s.drops[ordinary.ID] = ordinary
	if code := s.pickup(&ch, ordinary.ID, false); code != "" || ch.Assets.Bag[0].Qty != 2 || ch.Assets.Bag[0].Bound {
		t.Fatal("ordinary drop capped", code)
	}
}
