package store

import (
	"context"
	"github.com/jackc/pgx/v5"
)

// A single lease owns a character. The revision also fences a timed-out
// checkpoint after a later transfer or logout has already been committed.
func savePosition(ctx context.Context, tx pgx.Tx, account string, c Character) error {
	tag, err := tx.Exec(ctx, `UPDATE positions p SET zone=$3,x=$4,y=$5,entry_layer=$6,
 position_revision=$7 WHERE p.character_id=(SELECT id FROM characters WHERE account=$1 AND id::text=$2)
 AND p.content_version=$8 AND (position_revision<$7 OR
 (position_revision=$7 AND zone=$3 AND x=$4 AND y=$5 AND entry_layer=$6))`,
		account, c.ID, c.Map, c.Cell[0], c.Cell[1], c.EntryLayer, c.PositionRevision, c.ContentVersion)
	if err == nil && tag.RowsAffected() != 1 {
		return rejection("STALE_POSITION")
	}
	return err
}

func (s *Store) Checkpoint(ctx context.Context, account string, epoch int64, c Character) error {
	return s.write(ctx, account, epoch, &Operation{}, func(tx pgx.Tx, _ *Operation) error {
		return savePosition(ctx, tx, account, c)
	})
}
