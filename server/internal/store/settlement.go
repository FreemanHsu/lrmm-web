package store

import (
	"context"
	"errors"
	"maps"
	"math"
	"slices"
	"strconv"

	"github.com/jackc/pgx/v5"

	"lrmm/internal/growth"
)

// Settlement is one character's share of one death. Members is the frozen
// eligible order, including the killer. GP is the award before wallet limits.
// PetXP includes training and zero shares so a cursor can be verified for small amounts.
type Settlement struct {
	Kill      string         `json:"kill"`
	Killer    string         `json:"killer"`
	Team      string         `json:"team"`
	Mode      string         `json:"mode"`
	Version   int64          `json:"version"`
	Members   []string       `json:"members"`
	Kind      int            `json:"kind"`
	BaseXP    int            `json:"base_xp"`
	BaseGP    int            `json:"base_gp"`
	Cursor    int            `json:"cursor"`
	PetCursor int            `json:"pet_cursor"`
	HeroXP    int            `json:"hero_xp"`
	GP        int            `json:"gp"`
	ForfeitXP int            `json:"forfeit_xp"`
	ForfeitGP int            `json:"forfeit_gp"`
	PetXP     map[string]int `json:"pet_xp"`
	Drops     []Drop         `json:"drops"`
	HeroNext  func(int) int  `json:"-"`
}

func (r Settlement) sameDeath(other Settlement) bool {
	return r.Killer == other.Killer && r.Team == other.Team && r.Mode == other.Mode && r.Version == other.Version &&
		r.Kind == other.Kind && r.BaseXP == other.BaseXP && r.BaseGP == other.BaseGP &&
		r.Cursor == other.Cursor && slices.Equal(r.Members, other.Members)
}

type death struct {
	snapshot Settlement
	now      int64
	seen     map[string]bool
}

func (d *death) add(r Settlement, c Change, dropIDs map[string]bool) error {
	if r.Kill == "" || r.Kill != d.snapshot.Kill || r.Kind <= 0 || r.PetCursor < 0 || len(r.PetXP) > 3 || r.Mode != "round" && r.Mode != "random" ||
		!slices.Contains(r.Members, r.Killer) || c.Hero.ID == "" || d.now != c.Now || !d.snapshot.sameDeath(r) {
		return rejection("INVALID_SETTLEMENT")
	}
	if r.Team == "" {
		if r.Version != 0 || len(r.Members) != 1 || r.Mode != "round" {
			return rejection("INVALID_SETTLEMENT")
		}
	} else if r.Version <= 0 {
		return rejection("INVALID_SETTLEMENT")
	}
	if d.seen[c.Hero.ID] {
		return rejection("DUPLICATE_KILL")
	}
	d.seen[c.Hero.ID] = true
	for _, drop := range r.Drops {
		if drop.Owner != c.Hero.ID || drop.ID == "" || drop.Kind <= 0 || drop.Qty <= 0 || drop.Kind == coreBase ||
			(drop.Kind > coreBase && (drop.Kind-coreBase != r.Kind || drop.Qty != 1)) ||
			drop.Protected > drop.Expires || drop.Expires <= c.Now {
			return rejection("INVALID_SETTLEMENT")
		}
		if dropIDs[drop.ID] {
			return rejection("DROP_UNAVAILABLE")
		}
		dropIDs[drop.ID] = true
	}
	i := slices.Index(r.Members, c.Hero.ID)
	parts := growth.SplitParty(r.BaseXP, r.BaseGP, len(r.Members), r.Cursor)
	if i < 0 || i >= len(parts) || parts[i].GP != r.GP {
		return rejection("INVALID_SETTLEMENT")
	}
	hero, shares := growth.KillXP(r.Kind, parts[i].XP, len(r.PetXP), r.PetCursor)
	if hero != r.HeroXP {
		return rejection("INVALID_SETTLEMENT")
	}
	// The durable roster may be stored in any order. Rebuild slot order.
	var slots [3]string
	for _, p := range c.Assets.Pets {
		if _, ok := r.PetXP[p.ID]; ok {
			if p.ID == "" || p.Place != "team" || p.Slot < 0 || p.Slot >= len(slots) || slots[p.Slot] != "" {
				return rejection("INVALID_SETTLEMENT")
			}
			slots[p.Slot] = p.ID
		}
	}
	for _, id := range slots {
		if id == "" {
			continue
		}
		if len(shares) == 0 || r.PetXP[id] != shares[0] {
			return rejection("INVALID_SETTLEMENT")
		}
		shares = shares[1:]
	}
	if len(shares) != 0 {
		return rejection("INVALID_SETTLEMENT")
	}
	return nil
}

// validateSettlementBalance replays only awarded XP and GP. Battle may have
// independently changed HP, MP or added a newly picked up core to the pocket.
func validateSettlementBalance(c Change, rows []Settlement, xp uint64, gold int, old []Pet) error {
	owned := make(map[string]Pet, len(old))
	for _, p := range old {
		owned[p.ID] = p
	}
	for _, r := range rows {
		if r.HeroXP < 0 || r.ForfeitXP != r.HeroXP-int(min(uint64(r.HeroXP), math.MaxUint64-xp)) {
			return rejection("INVALID_SETTLEMENT")
		}
		xp += uint64(r.HeroXP - r.ForfeitXP)
		if r.GP > math.MaxUint32-gold {
			if r.ForfeitGP != r.GP {
				return rejection("INVALID_SETTLEMENT")
			}
		} else {
			if r.ForfeitGP != 0 {
				return rejection("INVALID_SETTLEMENT")
			}
			gold += r.GP
		}
		for id, award := range r.PetXP {
			p, ok := owned[id]
			if !ok || p.Place != "team" || p.HP <= 0 || p.Level >= growth.MaxLevel || r.HeroNext == nil {
				return rejection("INVALID_SETTLEMENT")
			}
			p.Level, p.XP = growth.Advance(p.Level, p.XP, award, r.HeroNext)
			owned[id] = p
		}
	}
	if c.Reason == "revival" {
		if c.ReviveFee != RecoveryCost(gold) {
			return rejection("INVALID_SETTLEMENT")
		}
		gold -= c.ReviveFee
	}
	if c.Hero.Experience != strconv.FormatUint(xp, 10) || c.Hero.Gold != strconv.Itoa(gold) {
		return rejection("INVALID_SETTLEMENT")
	}
	for _, p := range c.Assets.Pets {
		if expected, ok := owned[p.ID]; ok {
			if p.Level != expected.Level || p.XP != expected.XP || p.Place != expected.Place || p.Slot != expected.Slot {
				return rejection("INVALID_SETTLEMENT")
			}
			delete(owned, p.ID)
		}
	}
	if len(owned) != 0 {
		return rejection("INVALID_SETTLEMENT")
	}
	return nil
}

// Called after lease and receipt checks and before saveGame overwrites the
// old balances. All writes, including pickup and the receipt, share this tx.
func persistSettlements(ctx context.Context, tx pgx.Tx, batch []Change) error {
	deaths := map[string]*death{}
	owners := map[string]*Change{}
	dropIDs := map[string]bool{}
	for i := range batch {
		c := &batch[i]
		if len(c.Settlements) == 0 {
			continue
		}
		if c.Kill != "" || len(c.Spawn) > 0 || owners[c.Hero.ID] != nil {
			return rejection("INVALID_SETTLEMENT")
		}
		owners[c.Hero.ID] = c
		for _, r := range c.Settlements {
			d := deaths[r.Kill]
			if d == nil {
				d = &death{r, c.Now, map[string]bool{}}
				deaths[r.Kill] = d
			}
			if err := d.add(r, *c, dropIDs); err != nil {
				return err
			}
		}
	}
	if len(deaths) == 0 {
		return nil
	}
	// Every seen ID was checked against the roster and appears exactly once.
	// Equal cardinality rules out both missing and repeated members.
	for _, key := range slices.Sorted(maps.Keys(deaths)) {
		d := deaths[key]
		if len(d.seen) != len(d.snapshot.Members) {
			return rejection("INVALID_SETTLEMENT")
		}
		killer := owners[d.snapshot.Killer]
		if killer == nil {
			return rejection("INVALID_SETTLEMENT")
		}
		id, err := strconv.ParseInt(killer.Hero.ID, 10, 64)
		if err != nil {
			return rejection("INVALID_SETTLEMENT")
		}
		header := *killer
		header.Kill = key
		if err := recordKill(ctx, tx, header, id); err != nil {
			return err
		}
	}
	for _, c := range batch {
		if len(c.Settlements) == 0 {
			continue
		}
		var old []Pet
		var gold int
		var progress string
		var id int64
		err := tx.QueryRow(ctx, `SELECT g.character_id,g.experience::text,g.gold,a.state->'pets'
			FROM progress g JOIN character_assets a USING(character_id)
			JOIN characters h ON h.id=g.character_id
			WHERE g.character_id=$1::text::bigint AND h.account=$2 FOR UPDATE OF g,a`, c.Hero.ID, c.Account).Scan(&id, &progress, &gold, &old)
		if errors.Is(err, pgx.ErrNoRows) {
			return rejection("NOT_OWNED")
		}
		if err != nil {
			return err
		}
		xp, err := strconv.ParseUint(progress, 10, 64)
		if err != nil {
			return err
		}
		if err := validateSettlementBalance(c, c.Settlements, xp, gold, old); err != nil {
			return err
		}
		for n, r := range c.Settlements {
			if err := recordSettlement(ctx, tx, id, c, r, n); err != nil {
				return err
			}
		}
	}
	return nil
}

func recordSettlement(ctx context.Context, tx pgx.Tx, id int64, c Change, r Settlement, n int) error {
	if r.PetXP == nil {
		r.PetXP = map[string]int{}
	}
	_, err := tx.Exec(ctx, `INSERT INTO kill_settlements(kill_id,character_id,version,settled_at,species,team_id,
	    team_version,mode,members,share_cursor,pet_cursor,base_xp,base_gp,hero_xp,pet_xp,gp,forfeit_gp,ordinal,forfeit_xp)
	    VALUES($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14,$15,$16,$17,$18,$19)`,
		r.Kill, id, c.Op.Version, c.Now, r.Kind, r.Team, r.Version, r.Mode, r.Members, r.Cursor, r.PetCursor,
		r.BaseXP, r.BaseGP, r.HeroXP, r.PetXP, r.GP, r.ForfeitGP, n, r.ForfeitXP)
	if err != nil || len(r.Drops) == 0 {
		return err
	}
	c.Kill, c.Spawn = r.Kill, r.Drops
	if err := recordDrops(ctx, tx, c, id); err != nil {
		return err
	}
	ids := make([]string, len(r.Drops))
	for i, d := range r.Drops {
		ids[i] = d.ID
	}
	tag, err := tx.Exec(ctx, `INSERT INTO settlement_drops(drop_id,kill_id,owner_id,kind,qty,zone,x,y,protected_until,expires)
	    SELECT id,kill_id,owner_id,kind,qty,zone,x,y,protected_until,expires FROM ground_drops
	    WHERE kill_id=$1 AND owner_id=$2 AND id=ANY($3::text[]) ON CONFLICT DO NOTHING`, r.Kill, id, ids)
	if err == nil && tag.RowsAffected() != int64(len(r.Drops)) {
		return rejection("DROP_UNAVAILABLE")
	}
	return err
}
