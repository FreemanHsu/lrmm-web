package session

import (
	"reflect"
	"strconv"
	"testing"
	"time"

	"lrmm/internal/economy"
	"lrmm/internal/store"
)

// Exercise the actual NPC route on a fresh role. Movement is advanced one tick
// at a time since the database tests don't run the simulation loop.
func debiRequest(t *testing.T, s *Service, token string) Request {
	t.Helper()
	l := s.leases[token]
	m, ok := l.meeting("story:3:210")
	if !ok || m.Mode != "start" || len(m.Pages) != 3 {
		t.Fatal("missing Debi's first commission")
	}
	walkToService(t, s, token, m.Stand)
	visit := Request{Epoch: l.state.Epoch, EntryGeneration: l.state.EntryGeneration, Version: l.state.Version, Action: "open", Target: m.Key}
	tap := func() {
		t.Helper()
		reply := s.Action(t.Context(), token, "/api/npc", visit)
		check(t, reply, 200, "")
		next := reply.Body.(npcContact)
		if !next.Near || next.Revision <= visit.ContactRevision || next.Target != m.Key {
			t.Fatal("contact not renewed")
		}
		visit.ContactRevision = next.Revision
	}
	tap()
	visit.Action = "choose"
	for i := range m.Pages {
		visit.Branch = "page" + strconv.Itoa(i+1)
		tap()
	}
	visit.Branch = m.Mode
	tap()
	v := l.assets.Version
	return Request{Epoch: visit.Epoch, EntryGeneration: visit.EntryGeneration, Version: l.state.Version,
		AssetVersion: &v, RequestID: nonce(), Action: "quest_start", Target: "3", NPC: m.Key, Confirm: true, ContactRevision: visit.ContactRevision}
}

func TestStoryDatabaseReplay(t *testing.T) {
	ctx, db := t.Context(), database(t)
	s := New(db, world, time.Now, time.Hour)
	defer s.Close()
	account := user(t, db)
	token, _, _ := activeAccount(t, s, account)
	peer, _, _ := activePlayer(t, s, db)
	a, b := s.leases[token], s.leases[peer]
	r := debiRequest(t, s, token)
	play := func(order Request) Result { return s.Action(ctx, token, "/api/game", order) }
	foreign := r
	foreign.Epoch, foreign.EntryGeneration, foreign.Version = b.state.Epoch, b.state.EntryGeneration, b.state.Version
	check(t, s.Action(ctx, peer, "/api/game", foreign), 409, "STALE_NPC")
	rejected := r
	rejected.Confirm = false
	check(t, play(rejected), 409, "CONFIRM_QUEST")
	for _, l := range []*lease{a, b} {
		if op, err := db.Lookup(ctx, l.account, r.RequestID); err != nil || op != nil {
			t.Fatal("rejected request persisted", err)
		}
	}
	replies := make(chan Result, 2)
	for range 2 {
		go func() { replies <- play(r) }()
	}
	first, second := <-replies, <-replies
	check(t, first, 200, "")
	check(t, second, 200, "")
	if first.Replayed() == second.Replayed() {
		t.Fatal("missing or duplicate receipt")
	}
	check(t, play(rejected), 409, "ID_CONFLICT")
	stale := r
	stale.RequestID = nonce()
	check(t, play(stale), 409, "STALE_ASSETS")
	verify := func() {
		t.Helper()
		cur, err := db.Assets(ctx, a.actor.ID)
		if err != nil || cur.Version != *r.AssetVersion+1 || cur.Quests[3] != 1 || cur.Flags[1002] != 1 || cur.Grants["quest:3"] {
			t.Fatal("wrong journal", err)
		}
		other, err := db.Assets(ctx, b.actor.ID)
		if err != nil || other.Version != *r.AssetVersion || other.Quests[3] != 0 || other.Flags[1002] != 0 {
			t.Fatal("crossed accounts", err)
		}
	}
	verify()
	check(t, s.Action(ctx, token, logout, Request{RequestID: nonce(), Epoch: a.state.Epoch, EntryGeneration: a.state.EntryGeneration, Version: a.state.Version}), 200, "")
	s.Close()
	next := New(db, world, time.Now, time.Hour)
	defer next.Close()
	account.RequestID = nonce()
	newToken, reply := next.Login(ctx, account)
	login := snapshot(t, reply)
	slot := 0
	selectRole := Request{RequestID: nonce(), Epoch: login.Epoch, Version: login.Version, SelectionID: login.SelectionID, CharacterID: a.actor.ID, Slot: &slot}
	check(t, next.Action(ctx, newToken, selectPath, selectRole), 202, "")
	subscribe(t, next, newToken)
	l := next.leases[newToken]
	if l.contact != nil || l.actor.Cell != a.actor.Cell || l.assets.Quests[3] != 1 || l.assets.Flags[1002] != 1 {
		t.Fatal("stale contact or lost journal")
	}
	check(t, next.Operation(ctx, newToken, r.RequestID), 200, "")
	if !next.Action(ctx, newToken, "/api/game", r).Replayed() {
		t.Fatal("old receipt missing after restart")
	}
	stale.AssetVersion = &l.assets.Version
	stale.Epoch, stale.EntryGeneration, stale.Version = l.state.Epoch, l.state.EntryGeneration, l.state.Version
	check(t, next.Action(ctx, newToken, "/api/game", stale), 409, "STALE_NPC")
	verify()
}

// Both roles' proposals pass the session rules. Sabotage just the later row
// in lock order. Neither the earlier row nor its receipt may survive rollback.
func TestStoryDatabaseAtomicBatch(t *testing.T) {
	ctx, db := t.Context(), database(t)
	s := New(db, world, time.Now, time.Hour)
	defer s.Close()
	a, _, _ := activePlayer(t, s, db)
	b, _, _ := activePlayer(t, s, db)
	if s.leases[a].account > s.leases[b].account {
		a, b = b, a
	}
	beforeCell := s.leases[b].actor.Cell
	ra, rb := debiRequest(t, s, a), debiRequest(t, s, b)
	proposal := func(tok string, r Request) store.Change {
		t.Helper()
		l := s.leases[tok]
		ch := l.change(s.now().UnixMilli(), r.Action)
		ch.Op.RequestID, ch.Op.Digest = r.RequestID, digest("/api/game", r)
		if code := l.applyStory(&ch, r); code != "" {
			t.Fatal(code)
		}
		return ch
	}
	read := func(id string) store.Assets {
		t.Helper()
		v, err := db.Assets(ctx, id)
		if err != nil {
			t.Fatal(err)
		}
		return v
	}
	before := map[string]store.Assets{}
	for _, tok := range []string{a, b} {
		id := s.leases[tok].actor.ID
		before[id] = read(id)
	}
	for name, alter := range map[string]func(*store.Change){
		"site": func(c *store.Change) { c.Story.Site = "story:145:206" },
		"xp":   func(c *store.Change) { c.Hero.Experience = "1" },
		"gold": func(c *store.Change) { c.Hero.Gold = "1" },
		"parcel": func(c *store.Change) {
			if !economy.Add(&c.Assets, 4423, 1) {
				t.Fatal("missing parcel")
			}
		},
		"confirmation":   func(c *store.Change) { c.Story.Confirmed = false },
		"extra flag":     func(c *store.Change) { c.Assets.Flags[299] = 1 },
		"unearned grant": func(c *store.Change) { c.Assets.Grants = map[string]bool{"quest:3": true} },
		"wrong position": func(c *store.Change) { c.Hero.Cell = beforeCell; c.Hero.PositionRevision++ },
	} {
		t.Run(name, func(t *testing.T) {
			good, bad := proposal(a, ra), proposal(b, rb)
			alter(&bad)
			batch := []store.Change{bad, good}
			if got := store.Code(db.CommitGame(ctx, batch)); got != "INVALID_QUEST" {
				t.Fatal("expected locked quest rejection", got)
			}
			for _, c := range batch {
				if op, err := db.Lookup(ctx, c.Account, c.Op.RequestID); err != nil || op != nil {
					t.Fatal("rolled-back receipt", err)
				}
				if !reflect.DeepEqual(read(c.Hero.ID), before[c.Hero.ID]) {
					t.Fatal("partial write")
				}
			}
		})
	}
	batch := []store.Change{proposal(b, rb), proposal(a, ra)}
	if err := db.CommitGame(ctx, batch); err != nil {
		t.Fatal("clean retry", err)
	}
	if got := store.Code(db.CommitGame(ctx, batch)); got != "REPLAY" {
		t.Fatal("duplicate batch", got)
	}
	for _, c := range batch {
		saved := read(c.Hero.ID)
		if saved.Version != before[c.Hero.ID].Version+1 || saved.Quests[3] != 1 || saved.Flags[1002] != 1 {
			t.Fatal("not exactly once")
		}
	}
}
