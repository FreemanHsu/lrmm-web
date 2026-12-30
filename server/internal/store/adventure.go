package store

import (
	"context"
	"lrmm/content"
	"maps"
	"strconv"

	"github.com/jackc/pgx/v5"
)

var bounties = func() map[int]content.Quest {
	m := map[int]content.Quest{}
	for _, q := range content.Current.Quests {
		if q.Repeat {
			m[q.ID] = q
		}
	}
	return m
}()

func validBounty(old, a Assets, id, kills int) bool {
	state, prior := a.Quests[id], old.Quests[id]
	starts, ends, counter := a.Flags[id+2000], a.Flags[id+3000], a.Flags[id+4000]
	if state < 1 || state > 2 || starts < 1 || ends < 0 || ends > 1000000000 || a.Grants["quest:"+strconv.Itoa(id)] != (ends > 0) {
		return false
	}
	if state == 1 && starts != ends+1 || state == 2 && starts != ends || counter < ends*kills || counter > starts*kills {
		return false
	}
	if starts != old.Flags[id+2000]+boolInt(state == 1 && prior != 1) || ends != old.Flags[id+3000]+boolInt(state == 2 && prior == 1) {
		return false
	}
	return state == 1 || prior != 0
}
func boolInt(b bool) int {
	if b {
		return 1
	}
	return 0
}

func journal(ctx context.Context, tx pgx.Tx, id int64, zone string, c Change, old, a Assets) error {
	if !validSkills(c.Hero, old.Skills, a.Skills) {
		return rejection("INVALID_SKILLS")
	}
	for k, v := range old.Quests {
		if a.Quests[k] < v && !(bounties[k].Repeat && v == 2 && a.Quests[k] == 1) {
			return rejection("INVALID_QUEST")
		}
	}
	for k, v := range a.Quests {
		if q, ok := bounties[k]; ok {
			if !validBounty(old, a, k, q.Kills) || !validCredit(c, zone, old, q) {
				return rejection("INVALID_QUEST")
			}
			continue
		}
		if k <= 0 || v < 1 || v > 2 || v > old.Quests[k]+1 || a.Grants["quest:"+strconv.Itoa(k)] != (v == 2) {
			return rejection("INVALID_QUEST")
		}
	}
	for k, v := range old.Flags {
		if a.Flags[k] < v {
			return rejection("INVALID_QUEST")
		}
	}
	if c.Reason != "travel" && c.Reason != "passage" && c.Reason != "journey" && maps.Equal(a.MaterialMiss, old.MaterialMiss) && maps.Equal(a.Quests, old.Quests) && maps.Equal(a.Flags, old.Flags) && maps.Equal(a.Skills, old.Skills) {
		return nil
	}
	snapshot := func(v Assets) map[string]any {
		return map[string]any{"material_miss": v.MaterialMiss, "quests": v.Quests, "flags": v.Flags, "skills": v.Skills}
	}
	_, err := tx.Exec(ctx, `INSERT INTO adventure_ledger(character_id,version,reason,prior,current_state,origin,destination,cell_x,cell_y,xp)
 VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10::text::numeric)`, id, c.Op.Version, c.Reason, snapshot(old), snapshot(a), zone, c.Hero.Map, c.Hero.Cell[0], c.Hero.Cell[1], c.Hero.Experience)
	return err
}

// Reading an existing save must not depend on the current compiled objectives.
// The release tool passes the target publication's count.
func CompatibleBounty(a Assets, id, kills int) bool {
	return kills > 0 && validBounty(a, a, id, kills)
}

// A hand-in cannot supply its own missing kills. Every increment must refer
// to an eligible personal settlement in this same database transaction.
func validCredit(c Change, zone string, old Assets, q content.Quest) bool {
	id := q.ID
	a := c.Assets
	prior, state := old.Quests[id], a.Quests[id]
	delta := a.Flags[4000+id] - old.Flags[4000+id]
	if prior != state {
		return delta == 0 && ((state == 1 && c.Reason == "quest_start") || (state == 2 && c.Reason == "quest_finish"))
	}
	if delta == 0 {
		return true
	}
	if delta < 0 || state != 1 || c.Reason != "combat" && c.Reason != "revival" {
		return false
	}
	if c.Reason != "revival" {
		zone = c.Hero.Map
	}
	if zone != q.Map {
		return false
	}
	for _, r := range c.Settlements {
		if r.Kind == q.Kill {
			delta--
		}
	}
	return delta <= 0
}
