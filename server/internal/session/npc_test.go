package session

import (
	"encoding/json"
	"strings"
	"testing"
	"time"

	"lrmm/internal/maps"
	"lrmm/internal/party"
	"lrmm/internal/store"
	sim "lrmm/internal/world"
)

// Exercise the same entry points as the browser. There is no event loop
// running in the PostgreSQL tests, so drive the ordinary motion one tick
// at a time. A test cannot jump a wall or create a contact by assignment.
func walkToService(t *testing.T, s *Service, token string, cell maps.Cell) {
	t.Helper()
	l := s.leases[token]
	r := Request{Epoch: l.state.Epoch, EntryGeneration: l.state.EntryGeneration, Version: l.state.Version,
		Action: "move", X: &cell[0], Y: &cell[1], InputSeq: l.inputSeq + 1}
	check(t, s.Action(t.Context(), token, "/api/move", r), 200, "")
	l.mu.Lock()
	defer l.mu.Unlock()
	for i := 0; i < 2000 && l.motion.Moving; i++ {
		l.advance(s.now())
	}
	if l.motion.Moving || l.actor.Cell != cell {
		t.Fatalf("stopped at %v, want %v", l.actor.Cell, cell)
	}
}

func chooseService(t *testing.T, s *Service, token, target, branch string) int64 {
	t.Helper()
	l := s.leases[token]
	r := Request{Epoch: l.state.Epoch, EntryGeneration: l.state.EntryGeneration, Target: target, Action: "open"}
	open := s.Action(t.Context(), token, "/api/npc", r)
	check(t, open, 200, "")
	r.Action, r.Branch, r.ContactRevision = "choose", branch, open.Body.(npcContact).Revision
	choice := s.Action(t.Context(), token, "/api/npc", r)
	check(t, choice, 200, "")
	return choice.Body.(npcContact).Revision
}

func contactFixture(t *testing.T) *lease {
	t.Helper()
	a, err := maps.Load()
	if err != nil {
		t.Fatal(err)
	}
	c := store.Character{ID: "self", Map: "057", Cell: maps.Cell{91, 110}, EntryLayer: 254, Stats: store.Templates()[0].Stats}
	return &lease{service: &Service{atlas: a, parties: party.New(), now: func() time.Time { return time.Unix(1000, 0) }},
		actor: c, savedAt: time.Unix(1000, 0), motion: sim.Motion{Pos: position(c)}, streams: map[chan Event]struct{}{make(chan Event): {}},
		state: Snapshot{Ready: true, Epoch: 4, EntryGeneration: 2}}
}

func openService(t *testing.T, l *lease, target, branch string) npcContact {
	t.Helper()
	r := Request{Epoch: l.state.Epoch, EntryGeneration: l.state.EntryGeneration, Target: target, Action: "open"}
	open := l.npc(r)
	check(t, open, 200, "")
	menu := open.Body.(npcContact)
	if menu.Target != target || menu.Branch != "" || menu.Revision <= 0 {
		t.Fatal(menu)
	}
	raw, err := json.Marshal(menu)
	if err != nil || strings.Contains(string(raw), l.actor.ID) || strings.Contains(string(raw), "epoch") {
		t.Fatal("leaked internal identity", string(raw))
	}
	if branch == "" {
		return menu
	}
	if target == "quest:1" && l.assets.Quests[1] == 0 && branch == "quest" {
		for _, page := range []string{"intro2", "intro3", "intro4", "intro5"} {
			menu = choosePage(t, l, menu, page)
		}
	}
	return choosePage(t, l, menu, branch)
}

func choosePage(t *testing.T, l *lease, menu npcContact, branch string) npcContact {
	t.Helper()
	r := Request{Epoch: l.state.Epoch, EntryGeneration: l.state.EntryGeneration, Target: menu.Target,
		Action: "choose", Branch: branch, ContactRevision: menu.Revision}
	answer := l.npc(r)
	check(t, answer, 200, "")
	n := answer.Body.(npcContact)
	if n.Target != menu.Target || n.Branch != branch || n.Revision <= menu.Revision || n.Expires != menu.Expires {
		t.Fatal(n)
	}
	return n
}

func TestNPCDerbyFirstMeeting(t *testing.T) {
	l := contactFixture(t)
	l.actor.Cell = maps.Cell{162, 89}
	menu := openService(t, l, "quest:1", "")
	r := Request{Epoch: l.state.Epoch, EntryGeneration: l.state.EntryGeneration, Target: menu.Target, Action: "choose"}
	pages := []string{"intro2", "intro3", "intro4", "intro5", "quest"}
	for _, next := range pages {
		for _, action := range []string{"quest_start", "quest_finish"} {
			if code := l.checkService(Request{Action: action, Target: "1", ContactRevision: menu.Revision}); code != "NPC_REQUIRED" {
				t.Fatal(menu.Branch, action, code)
			}
		}
		r.ContactRevision = menu.Revision
		for _, branch := range pages {
			if branch != next {
				r.Branch = branch
				check(t, l.npc(r), 422, "INVALID_TARGET")
			}
		}
		menu = choosePage(t, l, menu, next)
		r.Branch = next
		check(t, l.npc(r), 409, "STALE_NPC")
	}
	start := Request{Action: "quest_start", Target: "1", ContactRevision: menu.Revision}
	if code := l.checkService(start); code != "" || l.assets.Quests[1] != 0 || l.assets.Version != 0 {
		t.Fatal("conversation changed progress or failed to unlock acceptance", code)
	}
	r.Action, r.Branch, r.ContactRevision = "close", "", menu.Revision
	check(t, l.npc(r), 200, "")
	reopened := openService(t, l, "quest:1", "")
	r.Action, r.Branch, r.ContactRevision = "choose", "quest", reopened.Revision
	check(t, l.npc(r), 422, "INVALID_TARGET")
	if code := l.checkService(start); code != "STALE_NPC" {
		t.Fatal(code)
	}
	for _, state := range []int{1, 2} {
		l.assets.Quests = map[int]int{1: state}
		again := openService(t, l, "quest:1", "")
		r.Branch, r.ContactRevision = "intro2", again.Revision
		check(t, l.npc(r), 422, "INVALID_TARGET")
		choosePage(t, l, again, "quest")
	}
}

func TestNPCMenuAndApproach(t *testing.T) {
	l := contactFixture(t)
	r := Request{Epoch: 4, EntryGeneration: 2, Target: "shop", Action: "open"}
	bad := r
	bad.Epoch--
	check(t, l.npc(bad), 409, "STALE_SESSION")
	bad = r
	bad.EntryGeneration++
	check(t, l.npc(bad), 409, "STALE_ENTRY")
	bad = r
	bad.Branch = "buy"
	check(t, l.npc(bad), 422, "INVALID_REQUEST")
	for _, target := range []string{"57", "quest:01", "quest:2", "quest:", "bank", "guard"} {
		bad = r
		bad.Target = target
		check(t, l.npc(bad), 422, "INVALID_TARGET")
	}
	for _, target := range []string{"storage", "quest:1", "quest:138"} {
		bad = r
		bad.Target = target
		check(t, l.npc(bad), 409, "TOO_FAR")
	}
	menu := openService(t, l, "shop", "")
	if menu.Near {
		t.Fatal("spawn should allow reading, never a remote purchase")
	}
	r.Action, r.Branch, r.ContactRevision = "choose", "storage", menu.Revision
	check(t, l.npc(r), 422, "INVALID_TARGET")
	r.Branch = "buy"
	buy := Request{Action: "buy", ContactRevision: menu.Revision}
	if code := l.checkService(buy); code != "NPC_REQUIRED" {
		t.Fatal(code)
	}
	res := l.npc(r)
	check(t, res, 200, "")
	choice := res.Body.(npcContact)
	buy.ContactRevision = choice.Revision
	if code := l.checkService(buy); code != "TOO_FAR" {
		t.Fatal(code)
	}
	check(t, l.npc(r), 409, "STALE_NPC")
	walk := func(to maps.Cell) {
		t.Helper()
		if err := l.motion.Move(l.service.atlas, to); err != nil {
			t.Fatal(err)
		}
		for i := 0; l.motion.Moving && i < 200; i++ {
			l.advance(l.service.now())
			if l.contact != nil && l.contact.Near && l.motion.Moving && l.checkService(buy) != "INVALID_STATE" {
				t.Fatal("transaction while moving")
			}
		}
		if l.actor.Cell != to {
			t.Fatal(l.actor.Cell)
		}
	}
	walk(maps.Cell{100, 105})
	if code := l.checkService(buy); code != "" || choice.Near {
		t.Fatal("arrival or immutability", code, choice)
	}
	walk(maps.Cell{91, 110})
	walk(maps.Cell{100, 105})
	if code := l.checkService(buy); code != "STALE_NPC" {
		t.Fatal("return restored the old order", code)
	}
}

func TestNPCServiceBindings(t *testing.T) {
	l := contactFixture(t)
	l.assets.Pets = []store.Pet{{ID: "v", Place: "vault"}, {ID: "p", Place: "pocket"}}
	for _, action := range []string{"pet_pocket", "pet_team", "pet_scroll", "pet_grant", "grant", "auto", "sort", "use", "equip", "attack"} {
		if code := l.checkService(Request{Action: action, Target: "p"}); code != "" {
			t.Fatal("portable action", action, code)
		}
	}
	for _, tc := range []struct {
		at                   maps.Cell
		target, branch, item string
		actions              []string
	}{
		{maps.Cell{100, 105}, "shop", "buy", "", []string{"buy"}},
		{maps.Cell{100, 105}, "shop", "sell", "", []string{"sell"}},
		{maps.Cell{100, 105}, "shop", "workshop", "", []string{"craft", "enhance"}},
		{maps.Cell{73, 84}, "storage", "storage", "v", []string{"deposit", "withdraw", "bank_in", "bank_out", "pet_vault", "pet_team", "pet_pocket"}},
		{maps.Cell{72, 85}, "storage", "storage", "v", []string{"pet_pocket"}},
		{maps.Cell{91, 110}, "pet", "pet", "p", []string{"pet_read", "pet_mix", "pet_revive"}},
		{maps.Cell{91, 110}, "travel", "travel", "111", []string{"travel"}},
		{maps.Cell{162, 89}, "quest:1", "quest", "1", []string{"quest_start", "quest_finish"}},
		{maps.Cell{70, 150}, "quest:138", "quest", "138", []string{"quest_start", "quest_finish"}},
	} {
		l.actor.Cell = tc.at
		contact := openService(t, l, tc.target, tc.branch)
		for _, action := range tc.actions {
			r := Request{Action: action, Target: tc.item}
			if code := l.checkService(r); code != "NPC_REQUIRED" {
				t.Fatal("missing revision", action, code)
			}
			r.ContactRevision = contact.Revision
			if code := l.checkService(r); code != "" {
				t.Fatal("approved", action, code, tc.at)
			}
		}
		wrong := "buy"
		if tc.branch == "buy" {
			wrong = "sell"
		} else if tc.target == "quest:138" {
			wrong = "quest_start"
		}
		if code := l.checkService(Request{Action: wrong, Target: "139", ContactRevision: contact.Revision}); code != "NPC_REQUIRED" {
			t.Fatal("wrong service", tc, wrong, code)
		}
	}
}

func TestNPCInvalidation(t *testing.T) {
	l := contactFixture(t)
	first := openService(t, l, "pet", "pet")
	next := openService(t, l, "travel", "travel")
	close := Request{Epoch: 4, EntryGeneration: 2, Action: "close", Target: "pet", ContactRevision: first.Revision}
	check(t, l.npc(close), 409, "STALE_NPC")
	close.Target, close.ContactRevision = "travel", next.Revision
	check(t, l.npc(close), 200, "")
	check(t, l.npc(close), 409, "STALE_NPC")
	if code := l.checkService(Request{Action: "travel", ContactRevision: next.Revision}); code != "STALE_NPC" {
		t.Fatal(code)
	}
	for _, cause := range []string{"time", "actor", "map", "epoch", "entry", "death", "drop"} {
		t.Run(cause, func(t *testing.T) {
			l := contactFixture(t)
			n := openService(t, l, "pet", "pet")
			switch cause {
			case "time":
				l.service.now = func() time.Time { return time.UnixMilli(n.Expires) }
			case "actor":
				l.actor.ID = "other"
			case "map":
				l.actor.Map = "003"
			case "epoch":
				l.state.Epoch++
			case "entry":
				l.state.EntryGeneration++
			case "death":
				l.actor.Stats.HP = 0
			case "drop":
				l.disconnect()
				l.streams[make(chan Event)] = struct{}{}
			}
			if code := l.checkService(Request{Action: "pet_mix", ContactRevision: n.Revision}); code != "STALE_NPC" || l.contact != nil {
				t.Fatal(code, l.contact)
			}
		})
	}
}

// Recreate the service after logout. The position, bank, individual pet and
// operation digest survive. The conversation does not.
func TestNPCVaultReceiptAndRestart(t *testing.T) {
	ctx, db := t.Context(), database(t)
	s := New(db, world, time.Now, time.Hour)
	defer s.Close()
	account := user(t, db)
	tok, _, _ := activeAccount(t, s, account)
	l := s.leases[tok]
	play := func(r Request) Result { return s.Action(ctx, tok, "/api/game", r) }
	request := func(action, target string, revision int64) Request {
		v := l.assets.Version
		return Request{Epoch: l.state.Epoch, EntryGeneration: l.state.EntryGeneration, Version: l.state.Version,
			AssetVersion: &v, RequestID: nonce(), Action: action, Target: target, ContactRevision: revision}
	}
	check(t, play(request("grant", "gold", 0)), 200, "")
	check(t, play(request("pet_grant", "2", 0)), 200, "")
	core, slot := l.assets.Pets[0].ID, 0
	old := chooseService(t, s, tok, "pet", "pet")
	walkToService(t, s, tok, maps.Cell{73, 84})
	stash := request("pet_vault", core, old)
	stash.Slot = &slot
	check(t, play(stash), 409, "STALE_NPC")
	stash.ContactRevision = chooseService(t, s, tok, "storage", "storage")
	check(t, play(stash), 200, "")
	for _, action := range []string{"pet_pocket", "pet_team"} {
		take := request(action, core, 0)
		take.Slot = &slot
		check(t, play(take), 409, "NPC_REQUIRED")
	}
	bank := request("bank_in", "", stash.ContactRevision)
	counter := l.gameView()["economy"].(map[string]any)["storage"].(map[string]any)
	bank.Amount, bank.NPC, bank.Quote = 200, "84", counter["quote"].(string)
	duplicate := make(chan Result, 2)
	for range 2 {
		go func() { duplicate <- play(bank) }()
	}
	first, second := <-duplicate, <-duplicate
	check(t, first, 200, "")
	check(t, second, 200, "")
	if first.Replayed() == second.Replayed() || l.actor.Gold != "800" || l.assets.Bank != "200" || l.assets.Version != 4 {
		t.Fatal("duplicate charge or missing deposit")
	}
	tampered := bank
	tampered.ContactRevision++
	check(t, play(tampered), 409, "ID_CONFLICT")
	check(t, s.Action(ctx, tok, logout, Request{RequestID: nonce(), Epoch: l.state.Epoch,
		Version: l.state.Version, EntryGeneration: l.state.EntryGeneration}), 200, "")
	s.Close()

	next := New(db, world, time.Now, time.Hour)
	defer next.Close()
	account.RequestID = nonce()
	newToken, reply := next.Login(ctx, account)
	login := snapshot(t, reply)
	selectRole := Request{RequestID: nonce(), Epoch: login.Epoch, Version: login.Version,
		SelectionID: login.SelectionID, CharacterID: l.actor.ID, Slot: &slot}
	check(t, next.Action(ctx, newToken, selectPath, selectRole), 202, "")
	subscribe(t, next, newToken)
	other := next.leases[newToken]
	if other.contact != nil || other.actor.Gold != "800" || other.assets.Bank != "200" ||
		other.actor.Cell != (maps.Cell{73, 84}) || len(other.assets.Pets) != 1 || other.assets.Pets[0].ID != core || other.assets.Pets[0].Place != "vault" {
		t.Fatal("missing assets or old contact restored")
	}
	check(t, next.Operation(ctx, newToken, bank.RequestID), 200, "")
	if !next.Action(ctx, newToken, "/api/game", bank).Replayed() {
		t.Fatal("old receipt blocked by the new epoch")
	}
	v := other.assets.Version
	take := Request{RequestID: nonce(), Epoch: login.Epoch, Version: other.state.Version, EntryGeneration: other.state.EntryGeneration,
		AssetVersion: &v, Action: "pet_pocket", Target: core, Slot: &slot, ContactRevision: stash.ContactRevision}
	check(t, next.Action(ctx, newToken, "/api/game", take), 409, "STALE_NPC")
	take.ContactRevision = chooseService(t, next, newToken, "storage", "storage")
	check(t, next.Action(ctx, newToken, "/api/game", take), 200, "")
	if other.assets.Pets[0].Place != "pocket" || other.assets.Pets[0].ID != core || other.assets.Version != 5 {
		t.Fatal("withdrawal did not preserve pet identity")
	}
}

func TestNPCPreservesExistingOrderBody(t *testing.T) {
	// The receipt digest includes the canonical body, with this exact field
	// order. Older requests have neither of the new conversation fields.
	const legacy = `{"npc":"57","quote":"legacy","price":"20","lines":[{"id":"","slot":0,"qty":1,"price":"20"}],"asset_version":1,"action":"buy","account":"","password":"","request_id":"previous-order","character_id":"","name":"","template":"","epoch":1,"version":5,"selection_id":0,"entry_generation":1,"slot":null}`
	var request Request
	if err := json.Unmarshal([]byte(legacy), &request); err != nil {
		t.Fatal(err)
	}
	if raw, err := json.Marshal(request); err != nil || string(raw) != legacy {
		t.Fatal("old receipt would conflict", err, string(raw))
	}
	prior := digest("/api/game", request)
	request.ContactRevision = 1
	if digest("/api/game", request) == prior {
		t.Fatal("revision missing from new receipt")
	}
}

func TestFusionAssistant(t *testing.T) {
	l := contactFixture(t)
	l.actor.Cell = maps.Cell{119, 108}
	n := openService(t, l, "assistant", "pet")
	if !n.Near {
		t.Fatal(n)
	}
	ch := l.change(1, "pet_read")
	r := Request{Action: "pet_read", Target: "-1", ContactRevision: n.Revision}
	if code := l.checkService(r); code != "" {
		t.Fatal(code)
	}
	if code := l.petCommand(&ch, r); code != "" || !ch.Assets.RecipeDex["194+213"] || len(ch.Assets.Pets) > 0 {
		t.Fatal(code)
	}
	if code := l.petCommand(&ch, r); code != "ALREADY_CLAIMED" {
		t.Fatal(code)
	}
	l.actor.Cell = maps.Cell{91, 110}
	if code := l.checkService(r); code != "STALE_NPC" {
		t.Fatal(code)
	}
}
