package store

import (
	"lrmm/internal/maps"
	"testing"
)

func TestTownCheckpointPostgres(t *testing.T) {
	ctx := t.Context()
	s := New(testPool(t))
	check(t, Migrate(ctx, s.pool))
	c := newChange(t, s)
	// A legacy field was retained but never used by the Web game. It must
	// neither grant a destination nor be overwritten by the new ability.
	_, err := s.pool.Exec(ctx, "UPDATE positions SET revive_zone='130' WHERE character_id::text=$1", c.Hero.ID)
	check(t, err)
	p := maps.Position{Map: "111", Cell: maps.Cell{136, 89}, Layer: 254}
	c.Hero.Map, c.Hero.Cell, c.Hero.EntryLayer = p.Map, p.Cell, p.Layer
	c.Hero.PositionRevision++
	check(t, s.Checkpoint(ctx, c.Account, c.Epoch, c.Hero))
	c.Reason = "set_home"
	c.TownTarget, c.TownOrigin = "home:75", p
	c.Assets.Home = "111"
	for _, alter := range []func(*Change){
		func(r *Change) { r.Assets.Home = "130" },
		func(r *Change) { r.Assets.Home = "059" },
		func(r *Change) { r.TownOrigin.Cell[0]++ },
		func(r *Change) { r.TownTarget = "home:3" },
		func(r *Change) { r.TownPass = "stale" },
		func(r *Change) { r.Reason = "combat" },
		func(r *Change) { r.Hero.Gold = "5" },
		func(r *Change) { r.Assets.Bag = []Item{{Kind: 431, ID: "unexpected", Qty: 1}} },
	} {
		fake := c
		alter(&fake)
		wantCode(t, s.CommitGame(ctx, []Change{fake}), "INVALID_ASSETS")
	}
	concurrent(t, "REPLAY", func(int) error { return s.CommitGame(ctx, []Change{c}) })
	a, err := s.Assets(ctx, c.Hero.ID)
	check(t, err)
	if a.Home != "111" || a.Version != c.Op.Version {
		t.Fatal("checkpoint missing", a)
	}
	d := nextChange(c)
	d.TownTarget, d.TownOrigin = "", maps.Position{}
	d.Hero.PositionRevision++
	d.Reason = "revival"
	d.Hero.Map, d.Hero.Cell = "057", maps.Cell{91, 110}
	wantCode(t, s.CommitGame(ctx, []Change{d}), "INVALID_SETTLEMENT")
	d.Hero.Map, d.Hero.Cell = "111", maps.Home("111").Cell
	d.Hero.EntryLayer = 151
	wantCode(t, s.CommitGame(ctx, []Change{d}), "INVALID_SETTLEMENT")
	d.Hero.EntryLayer = 254
	check(t, s.CommitGame(ctx, []Change{d}))
	e := nextChange(d)
	e.Reason = "set_home"
	e.TownOrigin = maps.Position{Map: "057", Cell: maps.Cell{178, 129}, Layer: 254}
	e.Hero.Map, e.Hero.Cell = e.TownOrigin.Map, e.TownOrigin.Cell
	e.Hero.PositionRevision++
	check(t, s.Checkpoint(ctx, e.Account, e.Epoch, e.Hero))
	e.TownTarget, e.Assets.Home = "home:2", ""
	check(t, s.CommitGame(ctx, []Change{e}))
	var ok bool
	check(t, s.pool.QueryRow(ctx, "SELECT p.revive_zone='130' AND NOT (a.state ? 'home') FROM positions p JOIN character_assets a USING(character_id) WHERE p.character_id::text=$1", e.Hero.ID).Scan(&ok))
	if !ok {
		t.Fatal("legacy value modified or home not cleared")
	}
}

func TestTownTravelPostgres(t *testing.T) {
	ctx := t.Context()
	s := New(testPool(t))
	check(t, Migrate(ctx, s.pool))
	c := newChange(t, s)
	n, _ := maps.Town("guide:283")
	c.Reason = "journey"
	c.TownTarget, c.TownOrigin = n.Target, maps.Position{Map: n.Map, Cell: n.Stand, Layer: 254}
	dest, _ := n.Destination("111")
	c.Hero.Map, c.Hero.Cell, c.Hero.EntryLayer = dest.Map, dest.Cell, dest.Layer
	c.Hero.PositionRevision += 2 // includes the last uncheckpointed step
	for _, alter := range []func(*Change){
		func(r *Change) { r.Hero.Cell = maps.Home("111").Cell },
		func(r *Change) { r.Hero.EntryLayer = 253 },
		func(r *Change) { r.TownTarget = "guide:282" },
		func(r *Change) { r.TownOrigin.Cell = maps.Cell{91, 110} },
		func(r *Change) { r.TownOrigin.Layer = 253 },
		func(r *Change) { r.Assets.MixSkill++ },
		func(r *Change) { r.Assets.MaterialMiss = map[int]int{376: 1} },
		func(r *Change) { r.Assets.Pity = map[int]int{1: 1} },
		func(r *Change) { r.Assets.PetDex = map[int]bool{300: true} },
		func(r *Change) { r.Assets.PetCursor++ },
		func(r *Change) { r.Hero.Stats.HP-- },
		func(r *Change) { r.Hero.Stats.Aim++ },
		func(r *Change) { r.Hero.Experience = "1" },
		func(r *Change) { r.Hero.Level++ },
		func(r *Change) { r.Assets.Home = "111" },
		func(r *Change) { r.Hero.PositionRevision-- },
	} {
		other := c
		alter(&other)
		wantCode(t, s.CommitGame(ctx, []Change{other}), "INVALID_ASSETS")
	}
	concurrent(t, "REPLAY", func(int) error { return s.CommitGame(ctx, []Change{c}) })
	a, err := s.Assets(ctx, c.Hero.ID)
	check(t, err)
	if a.Home != "" || a.Version != c.Op.Version {
		t.Fatal("free travel changed checkpoint", a)
	}
	var trips int
	check(t, s.pool.QueryRow(ctx, `SELECT count(*) FROM adventure_ledger WHERE character_id::text=$1 AND version=$2
 AND reason='journey' AND origin='057' AND destination='111' AND cell_x=$3 AND cell_y=$4 AND prior=current_state`,
		c.Hero.ID, c.Op.Version, dest.Cell[0], dest.Cell[1]).Scan(&trips))
	if trips != 1 {
		t.Fatal("journey ledger", trips)
	}
}

func TestTownPassRetention(t *testing.T) {
	accepted := 0
	for _, n := range maps.Towns() {
		if n.Item != PassKind {
			continue
		}
		for _, d := range n.Choices {
			from := maps.Position{Map: n.Map, Cell: n.Stand, Layer: 254}
			if n.Map == "035" {
				from.Layer = 101
			}
			a := Assets{Bag: []Item{{ID: "pass", Kind: PassKind, Qty: 1, Bound: true, ExpiresAt: 101}}}
			c := Change{Assets: a, Reason: "journey", TownTarget: n.Target, TownOrigin: from, TownPass: "pass", Now: 100,
				Hero: Character{Level: 1, Stats: Stats{HP: 1}, Map: d.Map, Cell: d.Cell, EntryLayer: d.Layer, PositionRevision: 2}}
			if !validTownChange(from, 1, 7, 7, a, c) {
				t.Fatal("live", n.Target, d.Map)
			}
			accepted++
			for _, alter := range []func(*Change){
				func(r *Change) { r.TownPass = "other" },
				func(r *Change) { r.Now++ },
				func(r *Change) { r.Assets.Bag = nil },
				func(r *Change) { r.Assets.Vault = r.Assets.Bag },
				func(r *Change) { r.Hero.Cell[1]++ },
				func(r *Change) { r.TownOrigin.Cell = [2]int{0, 0} },
			} {
				other := c
				alter(&other)
				if validTownChange(from, 1, 7, 7, a, other) {
					t.Fatal("accepted stale trip", n.Target)
				}
			}
		}
	}
	if accepted != 57 {
		t.Fatal(accepted)
	}
}
