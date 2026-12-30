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
	"reflect"
	"strconv"
)

// Index the target build, not the source. A rollback may remove unreferenced
// content, but never strand a position, paid skill, object or journal entry.
type savedObjective struct {
	ID, Kill, Kills, Boss, Previous int
	TitleReward                     string `json:"title_reward"`
	Repeat                          bool
}
type indexedItem struct {
	Limit          int
	Part, Template string
	Level          int
	DyeColor       int `json:"dye_color"`
	Medicine       *store.Medicine
}
type saveIndex struct {
	profile     string
	absolute    map[int]int64
	expedition  map[int]int
	layers253   map[string]bool
	book        map[string]int
	atlas       *maps.Atlas
	directions  map[string]bool
	iv          int
	enhancement bool
	techniques  bool
	protection  bool
	timedGear   map[int]int
	items       map[int]indexedItem
	cores       map[int][2]int
	pets        map[int]json.RawMessage
	quests      map[int]savedObjective
	skills      map[string]bool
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
		SaveProfile string `json:"save_profile"`
		Story       *storyCatalog
		Town        []maps.TownNPC
		Homes       map[string]maps.Position
		Passages    map[string]maps.Passage
		Market      struct {
			Lifetime    map[int]int64 `json:"absolute_lifetime_ms"`
			Expedition  map[int]int
			Enhancement json.RawMessage
			Items       map[int]indexedItem
		}
		Companions struct {
			Book       map[string]int `json:"mix_book"`
			Protection bool           `json:"individual_protection"`
			TimedGear  map[int]int    `json:"timed_gear"`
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
	if c.SaveProfile != profileFor(b.ID) {
		return nil, errors.New("unrecognized save profile")
	}
	if c.SaveProfile == storyProfile {
		tales, err := storyPublication(a)
		if err != nil || !reflect.DeepEqual(c.Story, tales) {
			return nil, errors.New("incompatible story publication")
		}
	} else if c.Story != nil {
		return nil, errors.New("unexpected story publication")
	}
	if supportsTown(c.SaveProfile) {
		if !reflect.DeepEqual(c.Town, maps.Towns()) || !reflect.DeepEqual(c.Homes, maps.Homes()) {
			return nil, errors.New("incompatible town service or home")
		}
	} else if c.Town != nil || c.Homes != nil {
		return nil, errors.New("unexpected town services in legacy publication")
	}
	ix.profile, ix.absolute, ix.expedition, ix.book = c.SaveProfile, c.Market.Lifetime, c.Market.Expedition, c.Companions.Book
	if len(c.Passages) > 0 {
		ix.layers253 = map[string]bool{}
		for from, p := range c.Passages {
			for _, d := range p.Choices {
				k, fee, ok := maps.PassageTerms(from, d.Position)
				if !ok || k != p.Item || fee != p.Cost || !a.Valid(d.Position) {
					return nil, errors.New("incompatible passage")
				}
				if d.Layer == 253 {
					ix.layers253[d.Map] = true
				}
			}
		}
	}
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
	if ix.profile != storyProfile && store.StoryProgress(a) || ix.profile == storyProfile && !store.CompatibleStory(a) {
		return errors.New("incompatible story progress")
	}
	if a.Home != "" && (!supportsTown(ix.profile) || a.Home == "057" || maps.Home(a.Home).Map != a.Home || !ix.position(maps.Home(a.Home))) {
		return errors.New("incompatible character home")
	}
	if a.Grants["expedition"] && (ix.profile == "" || ix.expedition[8115] != 10 || ix.expedition[8593] != 99 || ix.expedition[3316] != 1) {
		return errors.New("target lacks expedition grant")
	}
	for k := range a.MedicineReady {
		if !ix.supportsItem(k) {
			return fmt.Errorf("incompatible medicine clock %d", k)
		}
	}
	if !ix.techniques && len(a.MixXP) > 0 {
		return errors.New("target lacks synthesis techniques")
	}
	if !store.CompatibleInventory(a) || a.MixSkill > 10 {
		return errors.New("incompatible inventory or roster")
	}
	valid := func(item store.Item, part string) bool {
		if !ix.supportsItem(item.Kind) {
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
	if ix.profile == storyProfile && !store.CompatibleStoryHero(a, class, level) || ix.profile != storyProfile && a.Quests[138] == 1 && level < 10 {
		return errors.New("incompatible story level or class")
	}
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
		rows, err := tx.Query(ctx, `SELECT p.zone,p.x,p.y,p.entry_layer,a.state,c.hero_type,g.level,c.head FROM characters c LEFT JOIN progress g ON g.character_id=c.id LEFT JOIN positions p ON p.character_id=c.id LEFT JOIN character_assets a ON a.character_id=c.id`)
		if err != nil {
			return err
		}
		defer rows.Close()
		for rows.Next() {
			var p maps.Position
			var a *store.Assets
			var class, level, head int
			if err = rows.Scan(&p.Map, &p.Cell[0], &p.Cell[1], &p.Layer, &a, &class, &level, &head); err != nil {
				return err
			}
			if a == nil || !ix.position(p) {
				return errors.New("missing assets or incompatible saved position")
			}
			if !ix.appearance(class, head) {
				return errors.New("incompatible saved hair color")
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
		drops, err := tx.Query(ctx, `SELECT DISTINCT d.zone,d.kind,d.qty,d.x,d.y,coalesce(k.species,0)
		 FROM ground_drops d LEFT JOIN settlement_drops r ON
		 (d.id,d.kill_id,d.owner_id,d.kind,d.qty,d.zone,d.x,d.y,d.protected_until,d.expires)=
		 (r.drop_id,r.kill_id,r.owner_id,r.kind,r.qty,r.zone,r.x,r.y,r.protected_until,r.expires)
		 LEFT JOIN kill_settlements k ON k.kill_id=r.kill_id AND k.character_id=r.owner_id AND r.protected_until=r.expires
		 WHERE d.expires>extract(epoch from now())*1000`)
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
			var k, qty, mob int
			var cell maps.Cell
			if err = drops.Scan(&z, &k, &qty, &cell[0], &cell[1], &mob); err != nil {
				return err
			}
			if !zones[z] || !ix.atlas.Walkable(z, cell) || !ix.drop(k, qty) || store.StoryItem(k) && !store.StoryGround(z, mob, k) {
				return fmt.Errorf("unreadable ground drop %s/%d", z, k)
			}
		}
		return drops.Err()
	})
}

func (ix *saveIndex) drop(kind, qty int) bool {
	if store.StoryItem(kind) {
		_, limit := store.StoryMaterial(kind)
		return limit > 0 && qty == 1 && ix.supportsItem(kind)
	}
	// These are credited only by the one-time expedition grant. A live
	// drop would pass the inventory shape check but could never be picked up.
	switch kind {
	case 3316, 8115, 8593:
		return false
	}
	if !ix.supportsItem(kind) {
		return false
	}
	if kind > 100000 {
		return qty == 1 && ix.pets[kind-100000] != nil
	}
	return qty >= 1 && qty <= ix.items[kind].Limit
}

func (ix *saveIndex) supportsItem(kind int) bool {
	if store.StoryItem(kind) {
		return ix.profile == storyProfile && ix.items[kind].Limit > 0
	}
	if kind == store.Glasses {
		return ix.timedGear[kind] == store.GlassesLifeMS
	}
	if kind == store.PassKind {
		return ix.profile != "" && ix.absolute[kind] == store.PassLifetimeMS
	}
	if kind == 3316 {
		return ix.profile != "" && ix.expedition[kind] == 1 && ix.book["item"] == 3316 && ix.book["percent"] == 130 && ix.book["attempt"] == 1
	}
	if kind == 8115 || kind == 8593 {
		return ix.profile != "" && ix.expedition[kind] > 0
	}
	if kind == 170 {
		return ix.profile != "" && len(ix.layers253) != 0
	}
	if m, ok := store.MedicineFor(kind); ok {
		d := ix.items[kind].Medicine
		return ix.profile != "" && d != nil && *d == m
	}
	if dye := store.DyeColor(kind); dye != 0 {
		return ix.profile != "" && ix.items[kind].DyeColor == dye
	}
	return true
}

func (ix *saveIndex) appearance(class, head int) bool {
	defaults := store.Templates()
	if class < 0 || class >= len(defaults) {
		return false
	}
	if defaults[class].Head == head {
		return true
	}
	for _, kind := range []int{806, 807, 808} {
		if store.DyeColor(kind) == head && ix.supportsItem(kind) {
			return true
		}
	}
	return false
}

func (ix *saveIndex) position(p maps.Position) bool {
	return ix.atlas.Valid(p) && (p.Layer != 253 || ix.layers253[p.Map]) && (!ix.atlas.TownOnly(p) || supportsTown(ix.profile))
}
