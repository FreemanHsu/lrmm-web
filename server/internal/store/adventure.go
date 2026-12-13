package store

import (
	"context"
	"maps"
	"strconv"

	"github.com/jackc/pgx/v5"
)

func journal(ctx context.Context, tx pgx.Tx, id int64, zone string, c Change, old, a Assets) error {
	for key, level := range old.Skills {
		if level > a.Skills[key] {
			return rejection("INVALID_SKILLS")
		}
	}
	for key, level := range a.Skills {
		if key == "" || level < 1 || level > old.Skills[key]+1 {
			return rejection("INVALID_SKILLS")
		}
	}
	for k, v := range old.Quests {
		if a.Quests[k] < v {
			return rejection("INVALID_QUEST")
		}
	}
	for k, v := range a.Quests {
		if k <= 0 || v < 1 || v > 2 || v > old.Quests[k]+1 || a.Grants["quest:"+strconv.Itoa(k)] != (v == 2) {
			return rejection("INVALID_QUEST")
		}
	}
	for k, v := range old.Flags {
		if a.Flags[k] < v {
			return rejection("INVALID_QUEST")
		}
	}
	if c.Reason != "travel" && maps.Equal(a.Quests, old.Quests) && maps.Equal(a.Flags, old.Flags) && maps.Equal(a.Skills, old.Skills) {
		return nil
	}
	snapshot := func(v Assets) map[string]any {
		return map[string]any{"quests": v.Quests, "flags": v.Flags, "skills": v.Skills}
	}
	_, err := tx.Exec(ctx, `INSERT INTO adventure_ledger(character_id,version,reason,prior,current_state,origin,destination,cell_x,cell_y,xp)
 VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10::text::numeric)`, id, c.Op.Version, c.Reason, snapshot(old), snapshot(a), zone, c.Hero.Map, c.Hero.Cell[0], c.Hero.Cell[1], c.Hero.Experience)
	return err
}
