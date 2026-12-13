package store

import "context"

// Use one database snapshot to check both directions of the block list and
// cross-map friend eligibility. This is independent of the chat preference.
func (s *Store) Invitation(ctx context.Context, a, b string) (permitted, friends bool, err error) {
	err = s.pool.QueryRow(ctx, `SELECT NOT EXISTS(SELECT FROM social_blocks WHERE
        (owner=$1 AND target=$2) OR (owner=$2 AND target=$1)),
        EXISTS(SELECT FROM social_links WHERE accepted AND `+socialPair+`)`, a, b).Scan(&permitted, &friends)
	return
}
