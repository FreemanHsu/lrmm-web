package store

import (
	"context"
	"lrmm/internal/growth"
	"maps"

	"github.com/jackc/pgx/v5"
)

const (
	coreBase      = 100000
	petGear       = 1330
	Glasses       = 3306
	GlassesLifeMS = 54_000_000
)

func (p Pet) Alive() bool { return !p.Petrified && p.HP > 0 }

// Check the locked roster, including failed mixes where both parents survive.
// Only an explicit protection command may change a flag, on its own instance.
func validatePetProtection(old []Pet, c Change) error {
	next := c.Assets.Pets
	if c.Reason == "pet_protect" || c.Reason == "pet_unprotect" {
		if c.ProtectionTarget == "" || len(old) != len(next) {
			return rejection("INVALID_ASSETS")
		}
		found := false
		for i, p := range old {
			if p.ID == c.ProtectionTarget {
				found = true
				p.Protected = c.Reason == "pet_protect"
			}
			if p != next[i] {
				return rejection("INVALID_ASSETS")
			}
		}
		if !found {
			return rejection("INVALID_ASSETS")
		}
		return nil
	}
	protected := map[string]bool{}
	for _, p := range old {
		if p.Protected {
			if p.ID == c.MixParents[0] || p.ID == c.MixParents[1] {
				return rejection("PET_PROTECTED")
			}
			protected[p.ID] = true
		}
	}
	for _, p := range next {
		if p.Protected {
			if !protected[p.ID] {
				return rejection("INVALID_ASSETS")
			}
			delete(protected, p.ID)
		}
	}
	if len(protected) != 0 {
		return rejection("PET_PROTECTED")
	}
	return nil
}

func (p Pet) ValidIdentity() bool {
	if p.MixCount < 0 || p.MixCount > 65535 || (p.MixCount != 0 && p.Origin != "合成") {
		return false
	}
	if p.Origin == "" {
		return p.Sex == "" && p.Focus == "" && !p.Petrified
	}
	switch p.Origin {
	case "核心":
	case "初宠", "合成":
		if p.Petrified {
			return false
		}
	default:
		return false
	}
	if p.Petrified && (p.Place == "team" || p.HP != p.MaxHP || p.MP != p.MaxMP) {
		return false
	}
	switch p.Focus {
	case "力", "敏", "准", "运":
		return p.Sex == "雄" || p.Sex == "雌"
	}
	return false
}

func validPets(a Assets, validItem func(Item) bool) bool {
	if !validPetBook(a) || a.MixSkill < 0 || len(a.Pets) > 103 {
		return false
	}
	for species, misses := range a.Pity {
		if species <= 0 || misses < 0 {
			return false
		}
	}
	ids := make(map[string]bool, len(a.Pets))
	used := map[string][]bool{"pocket": make([]bool, 20), "team": make([]bool, 3), "vault": make([]bool, 80)}
	for _, p := range a.Pets {
		slots := used[p.Place]
		if p.ID == "" || ids[p.ID] || p.Kind <= 0 || p.Slot < 0 || p.Slot >= len(slots) || slots[p.Slot] {
			return false
		}
		if !p.ValidIdentity() || p.IV < -8 || p.IV > 8 || p.Level < 1 || p.Level > growth.MaxLevel || p.XP < 0 || p.Bonus < 0 || p.MaxHP <= 0 || p.HP < 0 || p.HP > p.MaxHP || p.MP < 0 || p.MP > p.MaxMP {
			return false
		}
		if g := p.Gear; g != (Item{}) && (!p.CanWear(g.Kind) || g.Slot != -1 || !validItem(g)) {
			return false
		}
		ids[p.ID], slots[p.Slot] = true, true
	}
	return true
}

// Existing pets may also gain XP or take damage in the pickup step.
func pickedCore(before, after []Pet, species int) bool {
	if len(after) != len(before)+1 {
		return false
	}
	old := make(map[string]bool, len(before))
	for _, p := range before {
		old[p.ID] = true
	}
	found := false
	for _, p := range after {
		if !old[p.ID] {
			if found || p.Kind != species || !p.Petrified || p.Origin != "核心" || !p.ValidIdentity() || p.Place != "pocket" || p.Gear != (Item{}) {
				return false
			}
			found = true
		}
	}
	return found
}

func recordPets(ctx context.Context, tx pgx.Tx, id, version int64, old, a Assets, incoming map[string]any) error {
	if incoming != nil && !persistentPetBook(old, a) {
		return rejection("INVALID_ASSETS")
	}
	if !maps.Equal(old.MixXP, a.MixXP) || !maps.Equal(old.PetDex, a.PetDex) || !maps.Equal(old.RecipeDex, a.RecipeDex) || !maps.Equal(old.MixMiss, a.MixMiss) || !maps.Equal(old.MixBound, a.MixBound) {
		snapshot := func(v Assets) map[string]any {
			return map[string]any{"mix_xp": v.MixXP, "pet_dex": v.PetDex, "recipe_dex": v.RecipeDex, "mix_miss": v.MixMiss, "mix_bound": v.MixBound}
		}
		if _, err := tx.Exec(ctx, `INSERT INTO collection_ledger(character_id,version,prior,current_state) VALUES ($1,$2,$3,$4)`, id, version, snapshot(old), snapshot(a)); err != nil {
			return err
		}
	}
	if old.MixSkill != a.MixSkill || !maps.Equal(old.Pity, a.Pity) {
		if _, err := tx.Exec(ctx, `INSERT INTO pet_progress_ledger(character_id,version,pity_before,pity_after,mix_before,mix_after)
 VALUES ($1,$2,$3,$4,$5,$6)`, id, version, old.Pity, a.Pity, old.MixSkill, a.MixSkill); err != nil {
			return err
		}
	}
	type delta struct {
		ID      string `json:"id"`
		Prior   any    `json:"prior"`
		Current *Pet   `json:"current_state"`
	}
	var changes []delta
	before := make(map[string]Pet, len(old.Pets))
	for _, pet := range old.Pets {
		before[pet.ID] = pet
	}
	for _, pet := range a.Pets {
		prior, ok := before[pet.ID]
		delete(before, pet.ID)
		switch {
		case !ok:
			changes = append(changes, delta{pet.ID, incoming[pet.ID], &pet})
		case !immutablePet(prior, pet):
			return rejection("INVALID_ASSETS")
		case pet != prior:
			changes = append(changes, delta{pet.ID, &prior, &pet})
		}
	}
	for key, prior := range before {
		changes = append(changes, delta{key, &prior, nil})
	}
	if len(changes) == 0 {
		return nil
	}
	tag, err := tx.Exec(ctx, `INSERT INTO pet_ledger(character_id,version,pet_id,prior,current_state)
 SELECT $1,$2,id,prior,current_state FROM jsonb_to_recordset($3::jsonb)
 AS t(id text,prior jsonb,current_state jsonb) ORDER BY id COLLATE "C"
 ON CONFLICT DO NOTHING`, id, version, changes)
	if err != nil {
		return err
	}
	if tag.RowsAffected() != int64(len(changes)) {
		return rejection("INVALID_ASSETS")
	}
	return nil
}
