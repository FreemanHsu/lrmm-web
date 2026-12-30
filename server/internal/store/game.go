package store

import (
	"context"
	"errors"
	"slices"
	"strconv"
	"strings"

	"lrmm/internal/maps"

	"github.com/jackc/pgx/v5"
)

func (s *Store) Assets(ctx context.Context, id string) (Assets, error) {
	var a Assets
	err := s.pool.QueryRow(ctx, `SELECT state FROM character_assets WHERE character_id=$1::text::bigint`, id).Scan(&a)
	if err == nil && !validInventory(a) {
		return Assets{}, errors.New("invalid stored inventory")
	}
	return a, err
}

func (s *Store) Drops(ctx context.Context, now int64) ([]Drop, error) {
	rows, err := s.pool.Query(ctx, `SELECT id,kind,qty,owner_id::text,zone,x,y,protected_until,expires
 FROM ground_drops WHERE expires>$1 ORDER BY id`, now)
	if err != nil {
		return nil, err
	}
	return pgx.CollectRows(rows, func(row pgx.CollectableRow) (Drop, error) {
		var d Drop
		err := row.Scan(&d.ID, &d.Kind, &d.Qty, &d.Owner, &d.Map, &d.Cell[0], &d.Cell[1], &d.Protected, &d.Expires)
		return d, err
	})
}

// CommitGame atomically applies one world step. Lock every participating
// lease in the same order, and resolve replays before testing state versions.
func (s *Store) CommitGame(ctx context.Context, changes []Change) error {
	if len(changes) == 0 {
		return nil
	}
	batch := slices.Clone(changes)
	slices.SortFunc(batch, func(a, b Change) int { return strings.Compare(a.Account, b.Account) })
	return pgx.BeginFunc(ctx, s.pool, func(tx pgx.Tx) error {
		for i, c := range batch {
			if i > 0 && c.Account == batch[i-1].Account {
				return rejection("INVALID_REQUEST")
			}
			if err := lockLease(ctx, tx, c.Account, c.Epoch); err != nil {
				return err
			}
		}
		for _, c := range batch {
			prior, err := lookup(ctx, tx, c.Account, c.Op.RequestID)
			if err != nil {
				return err
			}
			if prior != nil {
				if prior.Kind != "game" || prior.Kind != c.Op.Kind || prior.Digest != c.Op.Digest {
					return rejection("ID_CONFLICT")
				}
				return rejection("REPLAY")
			}
		}
		if err := persistSettlements(ctx, tx, batch); err != nil {
			return err
		}
		before := make(map[string]Assets)
		for _, c := range batch {
			if err := saveGame(ctx, tx, c, before); err != nil {
				return err
			}
		}
		// All deaths in this step are registered before any auto-pickup.
		for _, c := range batch {
			if c.Pickup != "" {
				if err := pickup(ctx, tx, c, before[c.Account]); err != nil {
					return err
				}
			}
		}
		return nil
	})
}

func saveGame(ctx context.Context, tx pgx.Tx, c Change, before map[string]Assets) error {
	h, a, op := c.Hero, c.Assets, c.Op
	if op.Kind != "game" || op.CharacterID != h.ID || op.Slot != h.Slot || op.Version != a.Version+1 {
		return rejection("INVALID_REQUEST")
	}
	if a.Bank == "" {
		a.Bank = "0"
	}
	if a.Gear == nil {
		a.Gear = map[string]Item{}
	}
	if a.Vault == nil {
		a.Vault = []Item{}
	}
	if a.Pets == nil {
		a.Pets = []Pet{}
	}
	if a.Pity == nil {
		a.Pity = map[int]int{}
	}
	if a.Quests == nil {
		a.Quests = map[int]int{}
	}
	if a.Flags == nil {
		a.Flags = map[int]int{}
	}
	if a.Skills == nil {
		a.Skills = map[string]int{}
	}
	if !validInventory(a) {
		return rejection("INVALID_ASSETS")
	}
	gold, err := strconv.ParseUint(h.Gold, 10, 32)
	if err != nil {
		return rejection("INVALID_ASSETS")
	}
	if !validProgress(h) {
		return rejection("INVALID_ASSETS")
	}

	var old Assets
	var id, previous, revision int64
	var zone string
	var cell [2]int
	var layer, content, template, head int
	var saved Character
	err = tx.QueryRow(ctx, `SELECT c.id,a.state,g.gold,p.position_revision,p.zone,p.x,p.y,p.entry_layer,p.content_version,c.hero_type,c.head,
 g.level,g.experience::text,g.str,g.dex,g.aim,g.luck,g.hp,g.mp
 FROM characters c JOIN character_assets a ON a.character_id=c.id
 JOIN progress g ON g.character_id=c.id JOIN positions p ON p.character_id=c.id
 WHERE c.account=$1 AND c.slot=$2 AND c.id::text=$3 FOR UPDATE OF a,g,p,c`, c.Account, h.Slot, h.ID).
		Scan(&id, &old, &previous, &revision, &zone, &cell[0], &cell[1], &layer, &content, &template, &head,
			&saved.Level, &saved.Experience, &saved.Stats.Str, &saved.Stats.Dex, &saved.Stats.Aim, &saved.Stats.Luck, &saved.Stats.HP, &saved.Stats.MP)
	if errors.Is(err, pgx.ErrNoRows) {
		return rejection("NOT_OWNED")
	}
	if err != nil {
		return err
	}
	if template != h.Type {
		return rejection("INVALID_ASSETS")
	}
	if old.Version != a.Version {
		return rejection("STALE_ASSETS")
	}
	saved.Map, saved.Cell, saved.EntryLayer, saved.PositionRevision = zone, cell, layer, revision
	saved.Gold, saved.Type, saved.Head, saved.ContentVersion = strconv.FormatInt(previous, 10), template, head, content
	if !validStoryChange(saved, old, c) || !storyField(old, c, zone) {
		return rejection("INVALID_QUEST")
	}
	if (c.Reason == "journey" || c.Reason == "set_home") &&
		(h.Level != saved.Level || h.Experience != saved.Experience || h.Stats != saved.Stats || h.Head != head) {
		return rejection("INVALID_ASSETS")
	}
	if err := validatePetProtection(old.Pets, c); err != nil {
		return err
	}
	if !validGlassesChange(old, c) || !validSupplies(old, head, c) {
		return rejection("INVALID_ASSETS")
	}
	if !validTownChange(maps.Position{Map: zone, Cell: cell, Layer: layer}, revision, previous, int64(gold), old, c) {
		return rejection("INVALID_ASSETS")
	}
	if (c.Reason == "passage") != (c.PassageID != "") || c.Reason == "passage" && !validPassage(zone, previous, int64(gold), old, c) {
		return rejection("INVALID_ASSETS")
	}
	if c.Pickup != "" {
		before[c.Account] = old
	}
	if revision != h.PositionRevision || zone != h.Map || cell != h.Cell || layer != h.EntryLayer || content != h.ContentVersion {
		if err := savePosition(ctx, tx, c.Account, h); err != nil {
			return err
		}
	}
	for key := range old.Grants {
		if !a.Grants[key] {
			return rejection("ALREADY_GRANTED")
		}
	}
	for key := range a.Grants {
		if !old.Grants[key] {
			if _, err := tx.Exec(ctx, `INSERT INTO reward_grants(character_id,reward,version) VALUES ($1,$2,$3)`, id, key, op.Version); err != nil {
				return err
			}
		}
	}
	if err := recordItems(ctx, tx, id, op.Version, old, a, nil); err != nil {
		return err
	}
	if (c.Reason == "pet_mix") != (c.MixParents != [2]string{}) || !persistentMix(old, a, c.MixParents) ||
		c.Reason == "pet_mix" && !validMixCharge(old, a, c.MixParents, previous, int64(gold)) {
		return rejection("INVALID_ASSETS")
	}
	if err := recordPets(ctx, tx, id, op.Version, old, a, nil); err != nil {
		return err
	}
	if err := journal(ctx, tx, id, zone, c, old, a); err != nil {
		return err
	}
	bank, err := strconv.ParseUint(a.Bank, 10, 32)
	if err != nil || strconv.FormatUint(bank, 10) != a.Bank {
		return rejection("INVALID_ASSETS")
	}
	priorBank, err := strconv.ParseUint(old.Bank, 10, 32)
	if err != nil || (bank != priorBank && int64(bank)-int64(priorBank) != previous-int64(gold)) {
		return rejection("INVALID_ASSETS")
	}
	// Combat credits are free GP. A simultaneous revival spends against
	// the post-award wallet, even when the net debit is smaller than the fee.
	beforeDebit := previous
	if c.Reason == "revival" {
		beforeDebit = int64(gold) + int64(c.ReviveFee)
		want := old.BoundGold
		if want > int(gold) {
			want -= min(want, c.ReviveFee)
		}
		if a.BoundGold != want || bank != priorBank || int64(old.BoundGold) > previous {
			return rejection("INVALID_ASSETS")
		}
	}
	if !validBoundChange(old, a, beforeDebit, int64(gold), int64(priorBank), int64(bank)) {
		return rejection("INVALID_ASSETS")
	}
	if c.Reason == "revival" {
		home := maps.Home(old.Home)
		if home.Map == "" || h.Map != home.Map || h.Cell != home.Cell || h.EntryLayer != home.Layer || c.ReviveFee != RecoveryCost(int(gold)+c.ReviveFee) || (len(c.Settlements) == 0 && previous != int64(gold)+int64(c.ReviveFee)) {
			return rejection("INVALID_SETTLEMENT")
		}
		if _, err := tx.Exec(ctx, `INSERT INTO revival_ledger(character_id,version,fee,wallet_before,wallet_after) VALUES ($1,$2,$3,$4,$5)`, id, op.Version, c.ReviveFee, int(gold)+c.ReviveFee, gold); err != nil {
			return err
		}
	} else if c.ReviveFee != 0 {
		return rejection("INVALID_SETTLEMENT")
	}
	if int64(gold) != previous {
		if _, err := tx.Exec(ctx, `INSERT INTO gp_ledger(character_id,version,reason,balance_before,balance_after,bank_before,bank_after,bound_before,bound_after,bound_bank_before,bound_bank_after)
 VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11)`, id, op.Version, c.Reason, previous, int64(gold), int64(priorBank), int64(bank), old.BoundGold, a.BoundGold, old.BoundBank, a.BoundBank); err != nil {
			return err
		}
	}
	if h.Head != head {
		if _, err := tx.Exec(ctx, `UPDATE characters SET head=$2 WHERE id=$1`, id, h.Head); err != nil {
			return err
		}
	}
	if _, err := tx.Exec(ctx, `UPDATE progress SET level=$2,experience=$3::text::numeric,gold=$4,
 str=$5,dex=$6,aim=$7,luck=$8,hp=$9,mp=$10 WHERE character_id=$1`, id, h.Level, h.Experience, int64(gold),
		h.Stats.Str, h.Stats.Dex, h.Stats.Aim, h.Stats.Luck, h.Stats.HP, h.Stats.MP); err != nil {
		return err
	}
	a.Version = op.Version
	if a.Bag == nil {
		a.Bag = []Item{}
	}
	if a.Grants == nil {
		a.Grants = map[string]bool{}
	}
	if _, err := tx.Exec(ctx, `UPDATE character_assets SET state=$2 WHERE character_id=$1`, id, a); err != nil {
		return err
	}
	if c.Kill != "" || len(c.Spawn) > 0 {
		if err := recordKill(ctx, tx, c, id); err != nil {
			return err
		}
	}
	return insertReceipt(ctx, tx, c.Account, c.Epoch, op)
}

func recordKill(ctx context.Context, tx pgx.Tx, c Change, id int64) error {
	if c.Kill == "" {
		return rejection("INVALID_REQUEST")
	}
	tag, err := tx.Exec(ctx, `INSERT INTO kill_rewards(kill_id,character_id,version)
 VALUES ($1,$2,$3) ON CONFLICT DO NOTHING`, c.Kill, id, c.Op.Version)
	if err != nil {
		return err
	}
	if tag.RowsAffected() != 1 {
		return rejection("DUPLICATE_KILL")
	}
	return recordDrops(ctx, tx, c, id)
}
func recordDrops(ctx context.Context, tx pgx.Tx, c Change, id int64) error {
	for _, d := range c.Spawn {
		if d.Owner != c.Hero.ID || d.Expires <= c.Now || d.Kind == coreBase || (d.Kind > coreBase && d.Qty != 1) {
			return rejection("INVALID_REQUEST")
		}
		tag, err := tx.Exec(ctx, `INSERT INTO ground_drops(id,kill_id,kind,qty,owner_id,zone,x,y,protected_until,expires)
 VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10)
 ON CONFLICT DO NOTHING`, d.ID, c.Kill, d.Kind, d.Qty, id, d.Map, d.Cell[0], d.Cell[1], d.Protected, d.Expires)
		if err != nil {
			return err
		}
		// Check after acquiring the new row. A concurrent pickup may have
		// committed while the INSERT was waiting on its unique index.
		var taken bool
		if err := tx.QueryRow(ctx, `SELECT EXISTS(SELECT 1 FROM pickups WHERE drop_id=$1)`, d.ID).Scan(&taken); err != nil {
			return err
		}
		if tag.RowsAffected() != 1 || taken {
			return rejection("DROP_UNAVAILABLE")
		}
	}
	return nil
}

func pickup(ctx context.Context, tx pgx.Tx, c Change, before Assets) error {
	var kind, qty int
	var personal bool
	err := tx.QueryRow(ctx, `WITH taken AS (
 DELETE FROM ground_drops WHERE id=$1 AND expires>$2
 AND zone=$5 AND (owner_id=$3::text::bigint OR protected_until<=$2) RETURNING id,kill_id,kind,qty,protected_until=expires AS personal), claimed AS (
 INSERT INTO pickups(drop_id,kill_id,kind,qty,picked_by,version,picked_at)
 SELECT id,kill_id,kind,qty,$3::text::bigint,$4,$2 FROM taken RETURNING drop_id) SELECT kind,qty,personal FROM taken JOIN claimed ON drop_id=id`, c.Pickup, c.Now, c.Hero.ID, c.Op.Version, c.Hero.Map).Scan(&kind, &qty, &personal)
	if errors.Is(err, pgx.ErrNoRows) {
		return rejection("DROP_UNAVAILABLE")
	}
	if err != nil {
		return err
	}
	// Check the type actually removed from the locked ground row, including
	// the early-return core branch. A different pickup cannot mint a pass.
	if !storyPickup(before, c.Assets, kind, qty, personal) {
		return rejection("INVALID_ASSETS")
	}
	if (kind == PassKind) != (quantity(c.Assets.Bag, PassKind) > quantity(before.Bag, PassKind)) {
		return rejection("INVALID_ASSETS")
	}
	if kind != Glasses && quantity(c.Assets.Bag, Glasses) != quantity(before.Bag, Glasses) {
		return rejection("INVALID_ASSETS")
	}
	if kind >= coreBase {
		if qty != 1 || !pickedCore(before.Pets, c.Assets.Pets, kind-coreBase) {
			return rejection("INVALID_ASSETS")
		}
		return nil
	}
	// A stale in-memory drop must never settle with a different item or
	// quantity. Stacking may legitimately change the number of instances.
	if SharedMaterial(kind) && personal && boundQuantity(c.Assets.Bag, kind)-boundQuantity(before.Bag, kind) != qty {
		return rejection("INVALID_ASSETS")
	}
	if quantity(c.Assets.Bag, kind)-quantity(before.Bag, kind) != int64(qty) {
		return rejection("INVALID_ASSETS")
	}
	return nil
}

func quantity(bag []Item, kind int) int64 {
	var total int64
	for _, item := range bag {
		if item.Kind == kind {
			total += int64(item.Qty)
		}
	}
	return total
}
