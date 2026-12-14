package store

import (
	"encoding/json"
	"os"
	"reflect"
	"slices"
	"strconv"
	"strings"
	"testing"

	"github.com/jackc/pgx/v5"
)

func tradeSample() (TradeOrder, [2]TradeState) {
	var states [2]TradeState
	order := TradeOrder{ID: unique(), Revision: 3, At: now.UnixMilli()}
	for i := range states {
		id := strconv.Itoa(i + 1)
		states[i] = TradeState{Hero: Character{ID: id, Name: "角色" + id, Gold: "100"}, Assets: Assets{Version: 1, Bank: "25", BoundGold: 60, BoundBank: 10}}
		order.Sides[i] = TradeSide{Account: unique(), CharacterID: id, Epoch: 1, RequestID: unique(), Digest: unique(), AssetVersion: 1}
	}
	states[0].Assets.Bag = []Item{{ID: unique(), Kind: 8344, Qty: 7, Slot: 3}, {ID: unique(), Kind: 5917, Qty: 1, Slot: 0}}
	states[1].Assets.Pets = []Pet{{ID: unique(), Kind: 2, Place: "pocket", Level: 115, XP: 1033, MaxHP: 734, MaxMP: 248, Slot: 0},
		{ID: unique(), Kind: 85, Place: "pocket", Level: 3, HP: 62, MaxHP: 62, MP: 24, MaxMP: 24, Slot: 1}}
	order.Sides[0].Offer = TradeOffer{GP: 35, Items: []TradeLine{{states[0].Assets.Bag[0].ID, 3}, {states[0].Assets.Bag[1].ID, 1}}}
	order.Sides[1].Offer = TradeOffer{GP: 10, Pets: []string{states[1].Assets.Pets[0].ID, states[1].Assets.Pets[1].ID}}
	return order, states
}

func TestTradePlan(t *testing.T) {
	order, states := tradeSample()
	raw, _ := json.Marshal(states)
	out, err := PlanTrade(order, states)
	check(t, err)
	for _, state := range out {
		if !state.Assets.RecipeDex["2+85"] || state.Assets.RecipeDex["85+2"] {
			t.Fatal("missing or reversed trade discovery")
		}
	}
	checkOriginal, _ := json.Marshal(states)
	if string(checkOriginal) != string(raw) {
		t.Fatal("mutated input")
	}
	again, err := PlanTrade(order, states)
	check(t, err)
	if !reflect.DeepEqual(out, again) {
		t.Fatal("nondeterministic split")
	}
	x, y := out[0], out[1]
	if x.Hero.Gold != "75" || y.Hero.Gold != "125" || x.Assets.BoundGold != 60 || y.Assets.BoundBank != 10 ||
		len(x.Assets.Bag) != 1 || x.Assets.Bag[0].Qty != 4 || x.Assets.Bag[0].ID != states[0].Assets.Bag[0].ID ||
		len(y.Assets.Bag) != 2 || y.Assets.Bag[0].ID == x.Assets.Bag[0].ID || y.Assets.Bag[0].Qty != 3 ||
		y.Assets.Bag[1].ID != states[0].Assets.Bag[1].ID || !slices.Equal(x.Assets.Pets, states[1].Assets.Pets) || len(y.Assets.Pets) != 0 ||
		x.Assets.Version != 2 || y.Receipt.Version != 2 {
		t.Fatal("nonconserving trade")
	}
	for _, kind := range []int{178, 179, 180, 354, 355, 356, 357, 4417, 4418, 8624, 8627, 8630, 8633} {
		if TradeableItem(Item{Kind: kind}) {
			t.Fatal("quest item tradeable", kind)
		}
	}
}

func TestTradePlanReject(t *testing.T) {
	for name, code := range map[string]string{
		"empty": "INVALID_TRADE", "stale": "STALE_ASSETS", "duplicate": "INVALID_TRADE", "foreign": "NOT_OWNED",
		"overdraw": "INSUFFICIENT_GOLD", "overflow": "GOLD_OVERFLOW", "zero": "INVALID_AMOUNT", "overstack": "INVALID_AMOUNT",
		"bound": "BOUND_ASSET", "starter": "BOUND_ASSET", "deployed": "NOT_IN_POCKET", "gear": "PET_EQUIPPED",
		"full": "FULL", "pocket": "POCKET_FULL",
	} {
		t.Run(name, func(t *testing.T) {
			o, b := tradeSample()
			s := &o.Sides[0]
			switch name {
			case "empty":
				s.Offer = TradeOffer{}
				o.Sides[1].Offer = TradeOffer{}
			case "stale":
				s.AssetVersion++
			case "duplicate":
				s.Offer.Items[1] = s.Offer.Items[0]
			case "foreign":
				s.Offer.Items[0].ID = "missing"
			case "overdraw":
				s.Offer.GP = 41
			case "overflow":
				b[1].Hero.Gold = "4294967295"
			case "zero":
				s.Offer.Items[0].Qty = 0
			case "overstack":
				s.Offer.Items[0].Qty = 8
			case "bound":
				b[0].Assets.Bag[0].Bound = true
			case "starter":
				b[1].Assets.Pets[0].Bound = true
			case "deployed":
				b[1].Assets.Pets[0].Place = "team"
			case "gear":
				b[1].Assets.Pets[0].Gear = Item{ID: unique(), Kind: 1330, Slot: -1, Qty: 1}
			case "full":
				for i := range 79 {
					b[1].Assets.Bag = append(b[1].Assets.Bag, Item{ID: unique(), Kind: 8344, Qty: 1, Slot: i})
				}
			case "pocket":
				for i := range 19 {
					b[0].Assets.Pets = append(b[0].Assets.Pets, Pet{ID: unique(), Kind: 2, Level: 1, Place: "pocket", Slot: i, MaxHP: 50})
				}
			}
			raw, _ := json.Marshal(b)
			_, err := PlanTrade(o, b)
			wantCode(t, err, code)
			after, _ := json.Marshal(b)
			if string(after) != string(raw) {
				t.Fatal("rejected order mutated state")
			}
		})
	}
}

func TestTradeFullSwapAndBinding(t *testing.T) {
	o, b := tradeSample()
	for i := range b {
		b[i].Assets.Bag = nil
		for slot := range 80 {
			b[i].Assets.Bag = append(b[i].Assets.Bag, Item{ID: unique(), Kind: 8344, Qty: 3, Slot: slot})
		}
		o.Sides[i].Offer = TradeOffer{Items: []TradeLine{{b[i].Assets.Bag[5].ID, 3}}}
	}
	out, err := PlanTrade(o, b)
	check(t, err)
	for i := range out {
		if len(out[i].Assets.Bag) != 80 || out[i].Assets.Bag[79].ID != b[1-i].Assets.Bag[5].ID || out[i].Assets.Bag[79].Slot != 5 {
			t.Fatal("freed slot not reused")
		}
	}
	o.Sides[0].Offer.Items[0].Qty = 2
	_, err = PlanTrade(o, b)
	wantCode(t, err, "FULL")
	old := Assets{BoundGold: 50, BoundBank: 10}
	if !validBoundChange(old, Assets{BoundGold: 20, BoundBank: 40}, 100, 60, 10, 50) ||
		validBoundChange(old, Assets{BoundGold: 20, BoundBank: 10}, 100, 60, 10, 50) ||
		validBoundChange(old, Assets{BoundGold: 20, BoundBank: 10}, 100, 100, 10, 10) ||
		validBoundChange(old, Assets{BoundGold: 51, BoundBank: 10}, 100, 90, 10, 10) {
		t.Fatal("bound reclassification")
	}
}

func TestTradePostgres(t *testing.T) {
	ctx := t.Context()
	s := New(testPool(t))
	check(t, Migrate(ctx, s.pool))
	o, b := tradeSample()
	var changes []Change
	for i := range o.Sides {
		c := newChange(t, s)
		c.Hero.Gold = b[i].Hero.Gold
		c.Assets.Bag = b[i].Assets.Bag
		c.Assets.Pets = b[i].Assets.Pets
		c.Assets.BoundGold = 60
		c.Reason = "fixture"
		changes = append(changes, c)
		o.Sides[i].Account, o.Sides[i].CharacterID = c.Account, c.Hero.ID
	}
	check(t, s.CommitGame(ctx, changes))
	commit := func(q TradeOrder) error { _, err := s.CommitTrade(ctx, q); return err }
	// A late failure after writing the first side must not leak any changes.
	bad := o
	_, index := tradeDigest(o)
	bad.Sides[index[1]].RequestID = "invalid!"
	if err := commit(bad); err == nil {
		t.Fatal("bad receipt accepted")
	}
	for _, side := range o.Sides {
		receipt, err := s.Lookup(ctx, side.Account, side.RequestID)
		check(t, err)
		if receipt != nil {
			t.Fatal("partial receipt")
		}
	}
	concurrent(t, "REPLAY", func(i int) error {
		q := o
		if i == 1 {
			q.Sides[0], q.Sides[1] = q.Sides[1], q.Sides[0]
		}
		return commit(q)
	})
	s.pool.Reset()
	wantCode(t, commit(o), "REPLAY")
	bad = o
	bad.Sides[0].Offer.GP++
	wantCode(t, commit(bad), "ID_CONFLICT")
	history, err := s.TradeHistory(ctx, newChange(t, s).Hero.ID, o.ID)
	check(t, err)
	if len(history) != 0 {
		t.Fatal("third-party history leak")
	}
	for i, side := range o.Sides {
		history, err := s.TradeHistory(ctx, side.CharacterID, "")
		check(t, err)
		if len(history) != 1 || history[0].ID != o.ID || history[0].Revision != o.Revision {
			t.Fatal("history missing")
		}
		wire, _ := json.Marshal(history)
		if strings.Contains(string(wire), side.Account) || strings.Contains(string(wire), side.Digest) {
			t.Fatal("private credentials in receipt")
		}
		op, err := s.Lookup(ctx, side.Account, side.RequestID)
		check(t, err)
		if op == nil || op.CharacterID != side.CharacterID || op.Version != 2 || op.Digest != side.Digest {
			t.Fatal("missing confirmation")
		}
		heroes, err := s.List(ctx, side.Account)
		check(t, err)
		a, err := s.Assets(ctx, side.CharacterID)
		check(t, err)
		if a.Version != 2 || a.BoundGold != 60 || heroes[0].Gold != []string{"75", "125"}[i] {
			t.Fatal("wallet or asset version mismatch")
		}
		if i == 0 && (!slices.Equal(a.Pets, b[1].Assets.Pets) || len(a.Bag) != 1 || a.Bag[0].Qty != 4) {
			t.Fatal("wrong first side")
		}
		if i == 1 && (len(a.Pets) != 0 || len(a.Bag) != 2 || a.Bag[1].ID != b[0].Assets.Bag[1].ID) {
			t.Fatal("wrong second side")
		}
	}
	var ok bool
	check(t, s.pool.QueryRow(ctx, `SELECT count(*)=4 AND count(*) FILTER(WHERE source_id=destination_id)=3
	    AND (SELECT count(*)=1 FROM item_ledger WHERE item_id=$2 AND prior IS NULL)
	    AND (SELECT count(*)=1 FROM pet_ledger WHERE pet_id=$3 AND prior IS NULL)
	    AND (SELECT count(*)=1 FROM item_ledger WHERE item_id=$2 AND prior->>'trade_id'=$1)
	    AND (SELECT count(*)=1 FROM pet_ledger WHERE pet_id=$3 AND prior->>'trade_id'=$1)
	    AND (SELECT count(*)=2 AND sum(delta)=0 AND bool_and(bound_before=bound_after)
	        FROM gp_ledger JOIN trade_sides USING(character_id,version) WHERE trade_id=$1)
	    FROM trade_moves WHERE trade_id=$1`, o.ID, b[0].Assets.Bag[1].ID, b[1].Assets.Pets[0].ID).Scan(&ok))
	if !ok {
		t.Fatal("origin or trade ledger mismatch")
	}
	// Two competing, independently confirmed orders for the same versions.
	q := o
	for i := range q.Sides {
		q.Sides[i].AssetVersion = 2
		q.Sides[i].Offer = TradeOffer{}
	}
	q.Sides[0].Offer.Pets = []string{b[1].Assets.Pets[0].ID}
	q.Sides[1].Offer.Items = []TradeLine{{b[0].Assets.Bag[1].ID, 1}}
	concurrent(t, "STALE_ASSETS", func(i int) error {
		r := q
		r.ID = unique()
		for j := range r.Sides {
			r.Sides[j].Digest = unique()
			r.Sides[j].RequestID = unique()
		}
		return commit(r)
	})
}

func TestTradeUpgrade(t *testing.T) {
	ctx := t.Context()
	tx, err := testPool(t).Begin(ctx)
	check(t, err)
	defer tx.Rollback(ctx)
	schema := pgx.Identifier{"trade_" + unique()}.Sanitize()
	_, err = tx.Exec(ctx, "CREATE SCHEMA "+schema+"; SET LOCAL search_path TO "+schema)
	check(t, err)
	check(t, migrate(ctx, tx, initialSchema))
	check(t, upgrade(ctx, tx, []string{positionsSchema, assetsSchema, economySchema, petsSchema, adventureSchema}))
	_, err = tx.Exec(ctx, `INSERT INTO accounts VALUES ('old','x');
	INSERT INTO characters(account,slot,name,name_key,hero_type,head) VALUES('old',0,'旧档','旧档',0,8569);
	INSERT INTO progress(character_id,str,dex,aim,luck,hp,mp,gold) VALUES(1,6,5,5,5,100,50,101);
	INSERT INTO character_assets(character_id) VALUES(1);
	UPDATE character_assets SET state=state||'{"version":8,"bank":"99","bag":[{"id":"med","kind":8344,"qty":5,"slot":4}],
	"vault":[{"id":"other","kind":431,"qty":1,"slot":3}],"gear":{"gloves":{"id":"g","kind":5917,"qty":1,"slot":-1}},
	"pets":[{"id":"pet","level":115,"xp":1033,"gear":{"id":"belt","kind":1330,"qty":1,"slot":-1}},{"id":"core","gear":{"id":""}}]}'::jsonb`)
	check(t, err)
	sql, err := os.ReadFile("009.sql")
	check(t, err)
	_, err = tx.Exec(ctx, string(sql))
	check(t, err)
	var a Assets
	check(t, tx.QueryRow(ctx, "SELECT state FROM character_assets WHERE character_id=1").Scan(&a))
	if a.Version != 8 || a.BoundBank != 99 || a.BoundGold != 101 || !a.Bag[0].Bound || a.Bag[0].Qty != 5 || !a.Vault[0].Bound ||
		!a.Gear["gloves"].Bound || !a.Pets[0].Bound || !a.Pets[0].Gear.Bound || a.Pets[0].XP != 1033 ||
		!a.Pets[1].Bound || a.Pets[1].Gear != (Item{}) {
		t.Fatal("legacy assets lost or transferable", a)
	}
	var ok bool
	check(t, tx.QueryRow(ctx, `SELECT wallet=101 AND version=8 AND prior#>>'{bag,0,id}'='med'
	    AND NOT (prior#>'{bag,0}' ? 'bound') FROM binding_openings WHERE character_id=1`).Scan(&ok))
	if !ok {
		t.Fatal("missing migration opening")
	}
}

func TestTradeOriginMarkers(t *testing.T) {
	o, b := tradeSample()
	p, err := planTrade(o, b)
	check(t, err)
	if len(p.items[1]) != 1 || len(p.pets[0]) != 2 {
		t.Fatal("split stack must be a new issuance")
	}
	for id, prior := range map[string]any{
		b[0].Assets.Bag[1].ID:  p.items[1][b[0].Assets.Bag[1].ID],
		b[1].Assets.Pets[0].ID: p.pets[0][b[1].Assets.Pets[0].ID],
	} {
		raw, err := json.Marshal(prior)
		check(t, err)
		var fields map[string]any
		check(t, json.Unmarshal(raw, &fields))
		if fields["id"] != id || fields["trade_id"] != o.ID || fields["transfer_from"] == nil || fields["kind"] == nil {
			t.Fatalf("invalid prior %s", raw)
		}
	}
}
