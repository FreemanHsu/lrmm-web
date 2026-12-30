package session

import (
	"encoding/json"
	"strings"
	"testing"
	"time"

	"lrmm/internal/maps"
	"lrmm/internal/store"
)

func placeAtTownNPC(t *testing.T, l *lease, target string) maps.TownNPC {
	t.Helper()
	n, ok := maps.Town(target)
	if !ok {
		t.Fatal("unknown town NPC", target)
	}
	for layer := range 256 {
		if l.service.atlas.Valid(maps.Position{Map: n.Map, Cell: n.Stand, Layer: layer}) {
			l.actor.Map, l.actor.Cell, l.actor.EntryLayer = n.Map, n.Stand, layer
			l.motion.Pos = position(l.actor)
			l.refreshContact()
			return n
		}
	}
	t.Fatal("no valid approach", n.Map, n.Target)
	return n
}

func TestTownPublishedChoices(t *testing.T) {
	l := contactFixture(t)
	l.assets.Bag = []store.Item{{Kind: store.PassKind, Bound: true, ID: "ticket", Qty: 1, ExpiresAt: l.service.now().UnixMilli() + 1}}
	var targets, choices int
	for _, n := range maps.Towns() {
		placeAtTownNPC(t, l, n.Target)
		m := openService(t, l, n.Target, "")
		if !m.Near || m.Revision != l.contactSeq || !l.dirty {
			t.Fatal(n.Map, n.Target, m)
		}
		targets++
		for _, branch := range n.Branches {
			l.dirty = false
			m = choosePage(t, l, m, branch)
			if !m.Near || !l.dirty || l.contactSeq != m.Revision {
				t.Fatal(n.Target, branch, m)
			}
			choices++
			r := Request{NPC: n.Target, ContactRevision: m.Revision, Action: "journey", Target: strings.TrimPrefix(branch, "to:")}
			if branch == "home" {
				r.Action, r.Target = "set_home", n.Map
			} else if !strings.HasPrefix(branch, "to:") {
				continue
			}
			if n.Item == store.PassKind {
				r.Key = l.assets.Bag[0].ID
			}
			if code := l.checkService(r); code != "" {
				t.Fatal(n.Target, r.Action, code)
			}
			r.NPC = "travel"
			if code := l.checkService(r); code != "NPC_REQUIRED" {
				t.Fatal(n.Target, r.Action, code)
			}
		}
		bad := Request{Epoch: l.state.Epoch, EntryGeneration: l.state.EntryGeneration, Target: n.Target, Action: "choose", Branch: "quest", ContactRevision: m.Revision}
		check(t, l.npc(bad), 422, "INVALID_TARGET")
		l.actor.Map = "000"
		bad.Action, bad.Branch, bad.ContactRevision = "open", "", 0
		check(t, l.npc(bad), 422, "INVALID_TARGET")
	}
	if targets != 85 || choices != 185 {
		t.Fatal(targets, choices)
	}
}

func TestTownContactProjectionAndClose(t *testing.T) {
	l := contactFixture(t)
	if g := l.gameView(); g["contact"] != nil || g["contact_seq"] != int64(0) || g["home"] != maps.Home("057") {
		t.Fatal("fresh projection")
	}
	l.assets.Home = "111"
	m := openService(t, l, "merchant:90", "buy")
	far := l.gameView()
	if m.Near || far["contact"] != m || far["contact_seq"] != m.Revision || far["home"] != maps.Home("111") {
		t.Fatal(m)
	}
	l.dirty = false
	l.actor.Cell = maps.Cell{100, 105}
	l.refreshContact()
	g := l.gameView()
	if !l.dirty || !g["contact"].(npcContact).Near || g["contact_seq"] != m.Revision || far["contact"].(npcContact).Near {
		t.Fatal("arrival mutated an old page")
	}
	next := openService(t, l, m.Target, m.Branch)
	closePage := Request{Epoch: l.state.Epoch, EntryGeneration: l.state.EntryGeneration, Action: "close", Target: m.Target, ContactRevision: m.Revision}
	check(t, l.npc(closePage), 409, "STALE_NPC")
	if l.contactSeq != next.Revision {
		t.Fatal("late close changed current window")
	}
	closePage.ContactRevision = next.Revision
	l.dirty = false
	check(t, l.npc(closePage), 200, "")
	g = l.gameView()
	if !l.dirty || g["contact"] != nil || g["contact_seq"].(int64) <= next.Revision {
		t.Fatal("missing close marker")
	}
	if raw, err := json.Marshal(g); err != nil || !strings.Contains(string(raw), `"contact":null`) {
		t.Fatal(err)
	}
	for _, why := range []string{"walk", "time", "streams", "generation"} {
		m = openService(t, l, m.Target, m.Branch)
		l.dirty = false
		switch why {
		case "walk":
			l.actor.Cell = maps.Cell{91, 110}
			l.refreshContact()
			l.actor.Cell = maps.Cell{100, 105}
		case "time":
			l.service.now = func() time.Time { return time.UnixMilli(m.Expires) }
		case "streams":
			one := make(chan Event)
			l.streams[one] = struct{}{}
			l.drop(one)
			if l.contact == nil || l.dirty {
				t.Fatal("first stream was not the last")
			}
			l.disconnect()
			l.streams[make(chan Event)] = struct{}{}
		case "generation":
			l.state.EntryGeneration++
		}
		l.refreshContact()
		if !l.dirty || l.contactSeq <= m.Revision || l.contact != nil {
			t.Fatal(why, l.contactSeq, m)
		}
	}
}

func TestTownSentinelAsksAgain(t *testing.T) {
	l := contactFixture(t)
	n := placeAtTownNPC(t, l, "guide:1149")
	m := openService(t, l, n.Target, "")
	r := Request{Epoch: l.state.Epoch, EntryGeneration: l.state.EntryGeneration, Action: "choose", Target: n.Target, ContactRevision: m.Revision, Branch: "to:096"}
	ticket := store.Item{Kind: store.PassKind, Bound: true, ID: "ticket", Qty: 1, ExpiresAt: l.service.now().UnixMilli()}
	l.assets.Vault = []store.Item{ticket}
	check(t, l.npc(r), 409, "PASS_REQUIRED")
	l.assets.Vault, l.assets.Bag = nil, l.assets.Vault
	check(t, l.npc(r), 409, "PASS_EXPIRED")
	if l.contactSeq != m.Revision || l.contact.Branch != "" {
		t.Fatal("rejection replaced the question")
	}
	l.assets.Bag[0].ExpiresAt++
	m = choosePage(t, l, m, r.Branch)
	l.assets.Bag[0].ExpiresAt--
	post := Request{NPC: n.Target, Action: "journey", Target: "096", Price: "0", Key: ticket.ID, Confirm: true, ContactRevision: m.Revision}
	ch := l.change(l.service.now().UnixMilli(), post.Action)
	if code := l.checkService(post); code != "" {
		t.Fatal(code)
	}
	if code := townAction(l.service.atlas, &ch, post); code != "PASS_EXPIRED" || ch.Hero.Map != n.Map {
		t.Fatal("expired after question", code)
	}
}
