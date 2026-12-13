package store

import (
	"reflect"
	"slices"
	"testing"

	"github.com/jackc/pgx/v5"
)

// Exercise incremental migrations with an existing S1 character. Keep
// the sample and all failure injection in a transaction-local schema.
func TestUpgradeWithHero(t *testing.T) {
	ctx := t.Context()
	tx, err := testPool(t).Begin(ctx)
	check(t, err)
	defer tx.Rollback(ctx)
	schema := pgx.Identifier{"upgrade_" + unique()}.Sanitize()
	_, err = tx.Exec(ctx, "CREATE SCHEMA "+schema+"; SET LOCAL search_path TO "+schema)
	check(t, err)
	check(t, migrate(ctx, tx, initialSchema))
	_, err = tx.Exec(ctx, `INSERT INTO accounts VALUES ('sample','x');
 INSERT INTO characters(account,slot,name,name_key,hero_type,head) VALUES ('sample',0,'星星','星星',0,8569);
 INSERT INTO progress(character_id,str,dex,aim,luck,hp,mp) VALUES (1,6,5,5,5,100,50);
 INSERT INTO positions(character_id) VALUES (1);
 INSERT INTO receipts(account,epoch,request_id,digest,kind,version,selection_id,character_id,slot)
 VALUES ('sample',1,'first','hash','create',2,2,1,0)`)
	check(t, err)
	check(t, upgrade(ctx, tx, []string{positionsSchema}))
	check(t, upgrade(ctx, tx, []string{positionsSchema, assetsSchema}))
	if upgrade(ctx, tx, []string{positionsSchema, assetsSchema + " "}) == nil {
		t.Fatal("accepted modified migration")
	}
	var a Assets
	check(t, tx.QueryRow(ctx, "SELECT state FROM character_assets WHERE character_id=1").Scan(&a))
	h, err := readCharacter(tx.QueryRow(ctx, characterSQL, "sample"))
	check(t, err)
	receipt, err := lookup(ctx, tx, "sample", "first")
	check(t, err)
	if a.Version != 0 || a.Auto || a.Bag == nil || a.Grants == nil || len(a.Grants) != 0 || h.ID != "1" || h.Gold != "0" || h.ContentVersion != 2 || h.Map != "057" || receipt == nil || receipt.Result != "" || receipt.Digest != "hash" {
		t.Fatal("S1 identity, balances or receipt changed")
	}
	// Existing S3 characters retain instance identity and grant markers.
	_, err = tx.Exec(ctx, `UPDATE character_assets SET state=state || '{"version":5,"auto":true,"points":3,"bag":[{"id":"leaf","kind":357,"qty":999,"slot":79}],"grants":{"gold":true}}';
    UPDATE progress SET gold=1000;
    INSERT INTO gp_ledger(character_id,version,reason,balance_before,balance_after) VALUES (1,1,'starter',0,1000);
    INSERT INTO reward_grants VALUES(1,'gold',1)`)
	check(t, err)
	scripts := []string{positionsSchema, assetsSchema, economySchema}
	check(t, upgrade(ctx, tx, scripts))
	check(t, upgrade(ctx, tx, scripts))
	if upgrade(ctx, tx, []string{positionsSchema, assetsSchema, economySchema + " "}) == nil {
		t.Fatal("accepted changed economy migration")
	}
	var restored Assets
	var intact bool
	check(t, tx.QueryRow(ctx, `SELECT a.state, l.balance_after=g.gold AND l.bank_delta=0 AND r.reward='gold'
    AND i.opening AND i.prior IS NULL AND i.item_id='leaf' AND i.version=5 AND i.current_state=(a.state->'bag'->0 || '{"place":"bag"}'::jsonb)
    FROM character_assets a JOIN progress g USING(character_id) JOIN gp_ledger l USING(character_id)
    JOIN reward_grants r USING(character_id) JOIN item_ledger i USING(character_id) WHERE a.character_id=1`).Scan(&restored, &intact))
	if !intact || !reflect.DeepEqual(restored, Assets{Version: 5, Points: 3, Auto: true, Bag: []Item{{ID: "leaf", Kind: 357, Qty: 999, Slot: 79}}, Gear: map[string]Item{}, Vault: []Item{}, Bank: "0", Grants: map[string]bool{"gold": true}}) {
		t.Fatal("S3 upgrade mismatch", restored)
	}
	scripts = append(scripts, petsSchema)
	check(t, upgrade(ctx, tx, scripts))
	check(t, upgrade(ctx, tx, scripts))
	if upgrade(ctx, tx, []string{positionsSchema, assetsSchema, economySchema, petsSchema + " "}) == nil {
		t.Fatal("accepted changed pet migration")
	}
	var upgraded Assets
	check(t, tx.QueryRow(ctx, "SELECT state FROM character_assets WHERE character_id=1").Scan(&upgraded))
	restored.Pets = []Pet{}
	restored.Pity = map[int]int{}
	if !reflect.DeepEqual(upgraded, restored) {
		t.Fatal("S4 upgrade changed existing assets", upgraded)
	}
	scripts = append(scripts, adventureSchema)
	check(t, upgrade(ctx, tx, scripts))
	check(t, upgrade(ctx, tx, scripts))
	var v6 Assets
	check(t, tx.QueryRow(ctx, "SELECT state FROM character_assets WHERE character_id=1").Scan(&v6))
	upgraded.Quests = map[int]int{}
	upgraded.Flags = map[int]int{}
	upgraded.Skills = map[string]int{}
	if !reflect.DeepEqual(v6, upgraded) {
		t.Fatal("S5 upgrade changed assets", v6)
	}
	scripts[4] += " "
	if upgrade(ctx, tx, scripts) == nil {
		t.Fatal("accepted modified quest migration")
	}
}

func newChange(t *testing.T, s *Store) Change {
	t.Helper()
	account := active(t, s)
	h, err := s.Create(t.Context(), account, 1, op("new"), 0, unique(), "0")
	check(t, err)
	a, err := s.Assets(t.Context(), h.ID)
	check(t, err)
	return Change{Account: account, Epoch: 1, Hero: h, Assets: a, Now: now.UnixMilli(),
		Op: Operation{Kind: "game", RequestID: unique(), CharacterID: h.ID, Slot: h.Slot, Digest: unique(), Version: a.Version + 1, Result: "ok"}}
}

func nextChange(c Change) Change {
	c.Assets.Version++
	c.Op.Version++
	c.Op.RequestID = unique()
	c.Op.Digest = unique()
	c.Kill, c.Pickup, c.Spawn = "", "", nil
	return c
}

func TestGameStep(t *testing.T) {
	ctx := t.Context()
	s := New(testPool(t))
	check(t, Migrate(ctx, s.pool))
	c := newChange(t, s)
	c.Hero.Experience = "18446744073709551615"
	c.Hero.Gold = "1000"
	c.Hero.Level++
	c.Hero.Stats.Str++
	c.Hero.Stats.HP--
	c.Hero.PositionRevision++
	c.Hero.Cell[0]++
	c.Assets.Grants["gold"] = true
	c.Assets.Points = 3
	c.Assets.Auto = true
	c.Reason = "starter"
	c.Op.Result = "领取成功"
	concurrent(t, "REPLAY", func(int) error { return s.CommitGame(ctx, []Change{c}) })
	bad := c
	bad.Op.Digest = unique()
	wantCode(t, s.CommitGame(ctx, []Change{bad}), "ID_CONFLICT")
	bad.Op.RequestID = unique()
	wantCode(t, s.CommitGame(ctx, []Change{bad}), "STALE_ASSETS")
	n := nextChange(c)
	bad = n
	bad.Hero.PositionRevision--
	wantCode(t, s.CommitGame(ctx, []Change{bad}), "STALE_POSITION")
	bad = n
	bad.Epoch++
	wantCode(t, s.CommitGame(ctx, []Change{bad}), "SESSION_EXPIRED")
	bad = n
	bad.Assets.Grants = nil
	wantCode(t, s.CommitGame(ctx, []Change{bad}), "ALREADY_GRANTED")
	b := newChange(t, s)
	bad = n
	bad.Account = b.Account
	wantCode(t, s.CommitGame(ctx, []Change{bad}), "NOT_OWNED")
	// Fail the receipt constraint after mutating progress, assets and ledger.
	n.Hero.Gold = "990"
	n.Reason = "buy"
	bad = n
	bad.Op.Digest = ""
	if err := s.CommitGame(ctx, []Change{b, bad}); err == nil || Code(err) != "" {
		t.Fatal("accepted invalid receipt")
	}
	for _, x := range []Change{b, bad} {
		receipt, err := s.Lookup(ctx, x.Account, x.Op.RequestID)
		check(t, err)
		if receipt != nil {
			t.Fatal("partial batch")
		}
	}
	s.pool.Close()
	s = New(testPool(t))
	history, err := s.Recent(ctx, c.Account)
	check(t, err)
	heroes, err := s.List(ctx, c.Account)
	check(t, err)
	a, err := s.Assets(ctx, c.Hero.ID)
	check(t, err)
	if len(history) != 2 || history[0] != c.Op || len(heroes) != 1 || heroes[0] != c.Hero || !reflect.DeepEqual(a, n.Assets) {
		t.Fatal("committed snapshot not restored")
	}
	check(t, s.CommitGame(ctx, []Change{n}))
	var balanced bool
	check(t, s.pool.QueryRow(ctx, `SELECT count(*)=2 AND sum(delta)=990 AND sum(counterpart)=-990 AND
 (SELECT count(*) FROM reward_grants WHERE character_id::text=$1)=1
 FROM gp_ledger WHERE character_id::text=$1`, c.Hero.ID).Scan(&balanced))
	if !balanced {
		t.Fatal("ledger or grant mismatch")
	}
}

func TestDeathAndPickup(t *testing.T) {
	ctx := t.Context()
	s := New(testPool(t))
	check(t, Migrate(ctx, s.pool))
	a, b := newChange(t, s), newChange(t, s)
	d := Drop{ID: unique(), Kind: 357, Qty: 1, Map: a.Hero.Map, Cell: a.Hero.Cell, Owner: a.Hero.ID, Protected: a.Now + 1000, Expires: a.Now + 2000}
	a.Kill = unique()
	a.Spawn = []Drop{d}
	check(t, s.CommitGame(ctx, []Change{a}))
	duplicate := nextChange(a)
	duplicate.Kill = a.Kill
	wantCode(t, s.CommitGame(ctx, []Change{duplicate}), "DUPLICATE_KILL")
	visible := func(at int64) bool {
		drops, err := s.Drops(ctx, at)
		check(t, err)
		return slices.Contains(drops, d)
	}
	if !visible(a.Now) || visible(d.Expires) {
		t.Fatal("wrong expiry")
	}
	a = nextChange(a)
	for _, c := range []*Change{&a, &b} {
		c.Pickup = d.ID
		c.Assets.Bag = []Item{{ID: unique(), Kind: d.Kind, Qty: d.Qty, Slot: 0}}
	}
	wantCode(t, s.CommitGame(ctx, []Change{b}), "DROP_UNAVAILABLE")
	bad := a
	bad.Assets.Bag = nil
	wantCode(t, s.CommitGame(ctx, []Change{bad}), "INVALID_ASSETS")
	if !visible(a.Now) {
		t.Fatal("lost drop on quantity mismatch")
	}
	a.Now = d.Expires
	wantCode(t, s.CommitGame(ctx, []Change{a}), "DROP_UNAVAILABLE")
	a.Now, b.Now = d.Protected, d.Protected
	concurrent(t, "DROP_UNAVAILABLE", func(i int) error { return s.CommitGame(ctx, []Change{[]Change{a, b}[i]}) })
	if visible(a.Now) {
		t.Fatal("picked drop still present")
	}
	winners := 0
	for _, c := range []Change{a, b} {
		assets, err := s.Assets(ctx, c.Hero.ID)
		check(t, err)
		receipt, err := s.Lookup(ctx, c.Account, c.Op.RequestID)
		check(t, err)
		if len(assets.Bag) == 1 {
			winners++
			if receipt == nil || *receipt != c.Op || assets.Bag[0] != c.Assets.Bag[0] {
				t.Fatal("missing pickup receipt")
			}
		} else if receipt != nil || assets.Version != c.Assets.Version {
			t.Fatal("partial pickup")
		}
	}
	if winners != 1 {
		t.Fatal("pickup must settle exactly once")
	}
}

func TestBagInvariants(t *testing.T) {
	a := Assets{}
	for i := range 80 {
		a.Bag = append(a.Bag, Item{ID: unique(), Kind: 357, Qty: 1, Slot: i})
	}
	if !validInventory(a) {
		t.Fatal("rejected full bag")
	}
	for _, bad := range []Item{{ID: unique(), Kind: 357, Qty: 1, Slot: 80}, {ID: unique(), Kind: 357, Qty: 1, Slot: -1}, {ID: unique(), Kind: 357, Qty: 1, Slot: 1}, {ID: a.Bag[1].ID, Kind: 357, Qty: 1, Slot: 0}, {ID: unique(), Kind: 357, Qty: 0, Slot: 0}, {ID: "", Kind: 357, Qty: 1, Slot: 0}} {
		a.Bag[0] = bad
		if validInventory(a) {
			t.Fatal("accepted invalid item", bad)
		}
	}
}
