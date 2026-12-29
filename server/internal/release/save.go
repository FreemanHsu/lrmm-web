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
	"lrmm/internal/growth"
	"lrmm/internal/maps"
	"lrmm/internal/store"
	"strconv"
)

// Index the target build, not the source. A rollback may remove unreferenced
// content, but never strand a position, paid skill, object or journal entry.
type savedObjective struct {
	ID, Kill, Kills, Boss, Previous int
	TitleReward                     string `json:"title_reward"`
	Repeat                          bool
}
type saveIndex struct {
	atlas       *maps.Atlas
	directions  map[string]bool
	iv          int
	enhancement bool
	techniques  bool
	protection  bool
	timedGear   map[int]int
	items       map[int]struct {
		Limit          int
		Part, Template string
		Level          int
	}
	cores  map[int][2]int
	pets   map[int]json.RawMessage
	quests map[int]savedObjective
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
			Enhancement json.RawMessage
			Items       map[int]struct {
				Limit          int
				Part, Template string
				Level          int
			}
		}
		Companions struct {
			Protection bool        `json:"individual_protection"`
			TimedGear  map[int]int `json:"timed_gear"`
			Techniques []growth.MixBand
			Cores      map[int][2]int
			Pets       map[int]json.RawMessage
			Recipes    [][6]int
			IV         int `json:"iv_bound"`
		}
		Quests []savedObjective
		Skills []struct{ Key string }
		Atlas  string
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
	ix := &saveIndex{techniques: len(c.Companions.Techniques) == 10, atlas: a, items: c.Market.Items, pets: c.Companions.Pets, cores: c.Companions.Cores, quests: map[int]savedObjective{}, skills: map[string]bool{}, directions: map[string]bool{}, iv: c.Companions.IV, enhancement: len(c.Market.Enhancement) > 0}
	ix.protection, ix.timedGear = c.Companions.Protection, c.Companions.TimedGear
	for _, r := range c.Companions.Recipes {
		ix.directions[fmt.Sprintf("%d+%d", r[0], r[1])] = true
	}
	for _, q := range c.Quests {
		ix.quests[q.ID] = q
	}
	for _, s := range c.Skills {
		ix.skills[s.Key] = true
	}
	return ix, nil
}
func (ix *saveIndex) canRead(a store.Assets) error {
	if !ix.techniques && len(a.MixXP) > 0 {
		return errors.New("target lacks synthesis techniques")
	}
	if !store.CompatibleInventory(a) || a.MixSkill > 10 {
		return errors.New("incompatible inventory or roster")
	}
	valid := func(item store.Item, part string) bool {
		if item.Kind == store.Glasses && ix.timedGear[item.Kind] != store.GlassesLifeMS {
			return false
		}
		d, ok := ix.items[item.Kind]
		return ok && store.ValidEnhancement(item) && (item.Upgrade == 0 || ix.enhancement && d.Part != "") && item.Qty > 0 && item.Qty <= d.Limit && (part == "" || d.Part == part)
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
		if p.Protected && !ix.protection {
			return errors.New("target lacks individual protection")
		}
		if (!ix.techniques && p.MixCount != 0) || !p.ValidIdentity() || p.IV < -ix.iv || p.IV > ix.iv || ix.pets[p.Kind] == nil || p.Gear != (store.Item{}) && (!p.CanWear(p.Gear.Kind) || p.Gear.ID == "" || p.Gear.Slot != -1 || !valid(p.Gear, "")) {
			return fmt.Errorf("incompatible companion %d", p.Kind)
		}
	}
	if !store.CompatibleCollection(a) || ix.iv == 0 && (len(a.PetDex) > 0 || len(a.RecipeDex) > 0) {
		return errors.New("incompatible collection")
	}
	for k := range a.PetDex {
		if ix.pets[k] == nil {
			return fmt.Errorf("incompatible discovery %d", k)
		}
	}
	for k := range a.RecipeDex {
		if !ix.directions[k] {
			return fmt.Errorf("incompatible recipe %s", k)
		}
	}
	for k, n := range a.MaterialMiss {
		if ix.items[k].Limit < 1 || n < 1 || n > 4 {
			return fmt.Errorf("incompatible counter %d", k)
		}
	}
	for k, n := range a.Pity {
		if ix.pets[k] == nil || n >= ix.cores[k][1] {
			return fmt.Errorf("incompatible core counter %d", k)
		}
	}
	for k, state := range a.Quests {
		_, ok := ix.quests[k]
		if !ok || state < 1 || state > 2 {
			return fmt.Errorf("incompatible quest %d", k)
		}
	}
	for k, state := range a.Quests {
		q := ix.quests[k]
		if k >= 400 {
			if q.Previous != 0 && a.Quests[q.Previous] != 2 && !a.Grants["quest:"+strconv.Itoa(q.Previous)] {
				return fmt.Errorf("missing prerequisite for quest %d", k)
			}
			if title := earnedTitles[k]; state == 2 && title != "" && q.TitleReward != title {
				return fmt.Errorf("incompatible earned title %d", k)
			}
		}
		if q.Repeat {
			if !store.CompatibleBounty(a, k, q.Kills) {
				return fmt.Errorf("incompatible bounty %d", k)
			}
		} else if k >= 400 {
			count := q.Kills
			if q.Boss > 0 {
				count = 1
			}
			if a.Grants["quest:"+strconv.Itoa(k)] != (state == 2) || a.Flags[k+2000] != 1 || a.Flags[k+3000] != state-1 || a.Flags[k+4000] < 0 || a.Flags[k+4000] > count || state == 2 && a.Flags[k+4000] != count {
				return fmt.Errorf("incompatible chapter progress %d", k)
			}
		}
	}
	for k, rank := range a.Skills {
		if !ix.skills[k] || rank < 1 || rank > 3 {
			return fmt.Errorf("incompatible skill %s", k)
		}
	}
	return nil
}

// Titles are reconstructed from completed quests. Preserve the titles
// granted in v0.10 when validating a new catalog against an existing save.
var earnedTitles = map[int]string{
	407: "牧场守灯人",
	510: "破夜鸣钟者",
	606: "遗址解读者",
	612: "四屋巡礼者",
	711: "渡潮者",
	713: "云路邮差",
	806: "驭风工匠",
	810: "双斧调律师",
	814: "天城报时人",
	815: "万家守灯人",
}

func (ix *saveIndex) checkHero(a store.Assets, class, level int) error {
	if store.CareerKey(class) == "" || level < 1 || level > growth.MaxLevel {
		return errors.New("invalid class or level")
	}
	points := 2 * level
	for key, rank := range a.Skills {
		required := store.SkillRequirement(key, class, rank)
		if required == 0 || required > level {
			return fmt.Errorf("incompatible learned skill %s", key)
		}
		points -= rank
	}
	if points < 0 {
		return errors.New("invalid skill budget")
	}
	for part, item := range a.Gear {
		d := ix.items[item.Kind]
		if d.Level > level || part == "weapon" && d.Template != strconv.Itoa(class) {
			return fmt.Errorf("incompatible worn item %d", item.Kind)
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
		rows, err := tx.Query(ctx, `SELECT p.zone,p.x,p.y,p.entry_layer,a.state,c.hero_type,g.level FROM characters c LEFT JOIN progress g ON g.character_id=c.id LEFT JOIN positions p ON p.character_id=c.id LEFT JOIN character_assets a ON a.character_id=c.id`)
		if err != nil {
			return err
		}
		defer rows.Close()
		for rows.Next() {
			var p maps.Position
			var a *store.Assets
			var class, level int
			if err = rows.Scan(&p.Map, &p.Cell[0], &p.Cell[1], &p.Layer, &a, &class, &level); err != nil {
				return err
			}
			if a == nil || !ix.atlas.Valid(p) {
				return errors.New("missing assets or incompatible saved position")
			}
			if err = ix.checkHero(*a, class, level); err != nil {
				return err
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
	if kind == store.Glasses && ix.timedGear[kind] != store.GlassesLifeMS {
		return false
	}
	if kind > 100000 {
		return qty == 1 && ix.pets[kind-100000] != nil
	}
	return qty >= 1 && qty <= ix.items[kind].Limit
}
