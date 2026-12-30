package session

import (
	"encoding/json"
	"slices"
	"strings"
	"testing"
	"time"

	"lrmm/internal/store"
)

func TestTownSentinelBindsAllShownTickets(t *testing.T) {
	l := contactFixture(t)
	n := placeAtTownNPC(t, l, "guide:1149")
	now := l.service.now().UnixMilli()
	l.service.now = func() time.Time { return time.UnixMilli(now) }
	ticket := func(id string, slot int, ttl int64) store.Item {
		return store.Item{ID: id, Kind: store.PassKind, Qty: 1, Slot: slot, Bound: true, ExpiresAt: now + ttl}
	}
	first := ticket("private-first", 0, 1)
	second := ticket("private-second", 1, 30)
	old := ticket("private-expired", 2, 0)
	stored := ticket("private-vault", 0, 90)
	l.assets.Bag = []store.Item{first, second, old}
	l.assets.Vault = []store.Item{stored}
	m := openService(t, l, n.Target, "to:096")
	if !slices.Equal(l.townPasses, []string{first.ID, second.ID}) {
		t.Fatal("wrong eligibility at question")
	}
	for _, v := range []any{m, l.gameView()["contact"]} {
		if raw, err := json.Marshal(v); err != nil || strings.Contains(string(raw), "private-") {
			t.Fatal("session-only ticket list leaked")
		}
	}
	confirm := func(key string, rev int64, want string) {
		t.Helper()
		r := Request{NPC: n.Target, Target: "096", Action: "journey", ContactRevision: rev, Key: key, Price: "0", Confirm: true}
		code := l.checkService(r)
		if code == "" {
			ch := l.change(now, r.Action)
			code = townAction(l.service.atlas, &ch, r)
			if code == "" && (ch.TownPass != key || ch.Hero.Map != "096" || !slices.Equal(ch.Assets.Bag, l.assets.Bag)) {
				t.Fatal("incorrect ticket settlement")
			}
		}
		if code != want {
			t.Fatalf("result %q, expected %q", code, want)
		}
	}
	confirm("", m.Revision, "PASS_REQUIRED")
	confirm(first.ID, m.Revision, "")
	confirm(second.ID, m.Revision, "")
	confirm(stored.ID, m.Revision, "PASS_REQUIRED")
	now++
	confirm(first.ID, m.Revision, "PASS_EXPIRED")
	// The new ticket is valid and the actor has not moved. Its ID was never
	// inspected during the original choice. A current inventory alone cannot grant it.
	fresh := ticket("private-new", 0, 60)
	l.assets.Bag[0] = fresh
	l.assets.Version++
	confirm(fresh.ID, m.Revision, "PASS_REQUIRED")
	confirm(first.ID, m.Revision, "PASS_REQUIRED")
	confirm(second.ID, m.Revision, "")
	next := choosePage(t, l, m, m.Branch)
	confirm(second.ID, m.Revision, "STALE_NPC")
	confirm(fresh.ID, next.Revision, "")
	confirm(second.ID, next.Revision, "")
	l.clearContact()
	if len(l.townPasses) != 0 {
		t.Fatal("closed choice retained tickets")
	}
	confirm(fresh.ID, next.Revision, "STALE_NPC")
	if menu := openService(t, l, n.Target, ""); len(l.townPasses) != 0 || menu.Branch != "" {
		t.Fatal("new contact inherited permission")
	}
}
