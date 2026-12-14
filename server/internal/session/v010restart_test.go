//go:build v010restart

package session

import (
	"lrmm/internal/combat"
	"lrmm/internal/store"
	"testing"
	"time"
)

// Test fixture for a physical PG restart. Use server/s1's test cluster only.
// Leave one synthetic actor at four consecutive misses, without a pickup.
func TestRetainMiss(t *testing.T) {
	ctx, db := t.Context(), database(t)
	s := New(db, world, time.Now, time.Hour)
	defer s.Close()
	token, _, _ := activePlayer(t, s, db)
	l := s.leases[token]
	s.roll = func(n int) int { return n - 1 }
	for i := 1; i <= 4; i++ {
		ch := l.change(s.now().UnixMilli(), "combat")
		ch.Op.RequestID, ch.Op.Digest = nonce(), nonce()
		o := combat.Outcome{ID: l.actor.ID, Kill: nonce(), Kind: 259, Cell: l.actor.Cell, Eligible: []string{l.actor.ID}, MaterialRolls: []int{8624}}
		shares, _ := s.payouts(nil, []combat.Outcome{o})
		s.applyShare(&ch, "", shares[l.actor.ID][0])
		if err := s.commit([]store.Change{ch}); err != nil {
			t.Fatal(err)
		}
		l.acceptGame(ch)
	}
	a, err := db.Assets(ctx, l.actor.ID)
	if err != nil || a.MaterialMiss[8624] != 4 {
		t.Fatal(err)
	}
}
