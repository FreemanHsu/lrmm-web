package release

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/json"
	"errors"
	"fmt"
	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"lrmm/internal/maps"
	"lrmm/internal/store"
)

// Index the target build, not the source. A rollback may remove unreferenced
// content, but never strand a position, paid skill, object or journal entry.
type saveIndex struct {
	atlas *maps.Atlas
	items map[int]struct {
		Limit int
		Part  string
	}
	pets   map[int]json.RawMessage
	quests map[int]bool
	skills map[string]bool
}

func (b *Build) Verify() error {
	var buf bytes.Buffer
	if err := json.Compact(&buf, b.Catalog); err != nil {
		return err
	}
	if fmt.Sprintf("%x", sha256.Sum256(buf.Bytes())) != b.ID {
		return errors.New("catalog checksum mismatch")
	}
	return nil
}

func (b *Build) index() (*saveIndex, error) {
	if err := b.Verify(); err != nil {
		return nil, err
	}
	var c struct {
		Market struct {
			Items map[int]struct {
				Limit int
				Part  string
			}
		}
		Companions struct{ Pets map[int]json.RawMessage }
		Quests     []struct{ ID int }
		Skills     []struct{ Key string }
		Atlas      string
	}
	if err := json.Unmarshal(b.Catalog, &c); err != nil {
		return nil, err
	}
	if c.Atlas != maps.Digest() {
		return nil, errors.New("atlas mismatch")
	}
	a, err := maps.Load()
	if err != nil {
		return nil, err
	}
	ix := &saveIndex{a, c.Market.Items, c.Companions.Pets, map[int]bool{}, map[string]bool{}}
	for _, q := range c.Quests {
		ix.quests[q.ID] = true
	}
	for _, s := range c.Skills {
		ix.skills[s.Key] = true
	}
	return ix, nil
}
func (ix *saveIndex) canRead(a store.Assets) error {
	valid := func(item store.Item, part string) bool {
		d, ok := ix.items[item.Kind]
		return ok && item.Qty > 0 && item.Qty <= d.Limit && (part == "" || d.Part == part)
	}
	for _, bag := range [][]store.Item{a.Bag, a.Vault} {
		for _, item := range bag {
			if !valid(item, "") {
				return fmt.Errorf("incompatible inventory item %d", item.Kind)
			}
		}
	}
	for part, item := range a.Gear {
		if !valid(item, part) {
			return fmt.Errorf("incompatible equipped item %d", item.Kind)
		}
	}
	for _, p := range a.Pets {
		if ix.pets[p.Kind] == nil || p.Gear != (store.Item{}) && (p.Gear.Kind != 1330 || p.Gear.ID == "" || p.Gear.Slot != -1 || !valid(p.Gear, "")) {
			return fmt.Errorf("incompatible companion %d", p.Kind)
		}
	}
	for k, n := range a.MaterialMiss {
		if ix.items[k].Limit < 1 || n < 1 || n > 4 {
			return fmt.Errorf("incompatible counter %d", k)
		}
	}
	for k := range a.Pity {
		if ix.pets[k] == nil {
			return fmt.Errorf("incompatible core counter %d", k)
		}
	}
	for k := range a.Quests {
		if !ix.quests[k] {
			return fmt.Errorf("incompatible quest %d", k)
		}
	}
	for k := range a.Skills {
		if !ix.skills[k] {
			return fmt.Errorf("incompatible skill %s", k)
		}
	}
	return nil
}

// The caller holds the same exclusive advisory lock as the world process.
func (b *Build) CheckSave(ctx context.Context, conn *pgxpool.Conn) error {
	ix, err := b.index()
	if err != nil {
		return err
	}
	return pgx.BeginTxFunc(ctx, conn, pgx.TxOptions{IsoLevel: pgx.RepeatableRead, AccessMode: pgx.ReadOnly}, func(tx pgx.Tx) error {
		rows, err := tx.Query(ctx, `SELECT p.zone,p.x,p.y,p.entry_layer,a.state FROM characters c LEFT JOIN positions p ON p.character_id=c.id LEFT JOIN character_assets a ON a.character_id=c.id`)
		if err != nil {
			return err
		}
		defer rows.Close()
		for rows.Next() {
			var p maps.Position
			var a *store.Assets
			if err = rows.Scan(&p.Map, &p.Cell[0], &p.Cell[1], &p.Layer, &a); err != nil {
				return err
			}
			if a == nil || !ix.atlas.Valid(p) {
				return errors.New("missing assets or incompatible saved position")
			}
			if err = ix.canRead(*a); err != nil {
				return err
			}
		}
		if err = rows.Err(); err != nil {
			return err
		}
		drops, err := tx.Query(ctx, `SELECT DISTINCT zone,kind,qty,x,y FROM ground_drops WHERE expires>extract(epoch from now())*1000`)
		if err != nil {
			return err
		}
		defer drops.Close()
		zones := map[string]bool{}
		for _, z := range ix.atlas.Zones() {
			zones[z["map"]] = true
		}
		for drops.Next() {
			var z string
			var k, qty int
			var cell maps.Cell
			if err = drops.Scan(&z, &k, &qty, &cell[0], &cell[1]); err != nil {
				return err
			}
			if !zones[z] || !ix.atlas.Walkable(z, cell) || !ix.drop(k, qty) {
				return fmt.Errorf("unreadable ground drop %s/%d", z, k)
			}
		}
		return drops.Err()
	})
}

func (ix *saveIndex) drop(kind, qty int) bool {
	if kind > 100000 {
		return qty == 1 && ix.pets[kind-100000] != nil
	}
	return qty >= 1 && qty <= ix.items[kind].Limit
}
