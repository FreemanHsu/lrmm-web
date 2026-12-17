package main

import "testing"

func TestSoakMovementEvidence(t *testing.T) {
	m := &meter{}
	m.rotate()
	u := &user{meter: m}
	u.markRead(11)
	for i := 0; i < 49; i++ {
		u.checkMovement(10, true)
	}
	// Even a successful /state can return an updated version while the
	// SSE reader remains blocked on the same event.
	u.current.Store(&snapshot{Event: 12})
	u.checkMovement(11, true)
	s := m.rotate()
	if s.counts["active_players"] != 49 || s.counts["inactive_player"] != 1 || s.stop(options{}) != "inactive_player" {
		t.Fatal(s.counts)
	}
	u.checkMovement(10, false)
	if m.rotate().counts["inactive_player"] != 1 {
		t.Fatal("peer-only frames must not hide a rejected movement phase")
	}
}

func TestUnexpectedStreamStop(t *testing.T) {
	s := sample{counts: map[string]int{"stream_dropped": 1}}
	if s.stop(options{}) != "stream_dropped" {
		t.Fatal("ordinary subscriber loss must stop escalation")
	}
}
