package session

import (
	"encoding/json"
	"strconv"
	"strings"
	"testing"

	"lrmm/internal/maps"
	"lrmm/internal/store"
	"lrmm/internal/story"
)

func storyAt(t *testing.T, l *lease, zone, key string) story.Meeting {
	t.Helper()
	m, ok := story.Find(zone, key, l.assets.Quests, l.assets.Flags)
	if !ok {
		t.Fatal("absent", zone, key)
	}
	l.actor.Cell = m.Stand
	l.actor.Map = zone
	for layer := range 256 {
		l.actor.EntryLayer = layer
		if l.service.atlas.Valid(position(l.actor)) {
			return m
		}
	}
	t.Fatal("no arrival", zone, key)
	return m
}

func storyOrder(t *testing.T, l *lease, m story.Meeting) Request {
	t.Helper()
	menu := openService(t, l, m.Key, "")
	r := Request{Action: "quest_" + m.Mode, Target: strconv.Itoa(m.ID), NPC: m.Key, Confirm: true, Key: m.Step}
	if m.Mode == "look" {
		r.Action = "quest_step" // A read-only page must reject a real write action too.
	}
	for i := range m.Pages {
		r.ContactRevision = menu.Revision
		if got := l.checkService(r); got != "NPC_REQUIRED" {
			t.Fatal(m.Key, i, got)
		}
		menu = choosePage(t, l, menu, "page"+strconv.Itoa(i+1))
	}
	menu = choosePage(t, l, menu, m.Mode)
	r.ContactRevision = menu.Revision
	return r
}

func TestStoryPagesAreLeaseBound(t *testing.T) {
	l := contactFixture(t)
	l.actor.Experience = "0"
	l.actor.Level = 1
	m := storyAt(t, l, "059", "story:145:206")
	raw, _ := json.Marshal(l.storyView())
	if !strings.Contains(string(raw), `"key":"story:145:206"`) || !strings.Contains(string(raw), `"near":true`) || strings.Contains(string(raw), "story:145:205") {
		t.Fatal("zone projection", string(raw))
	}
	before, _ := json.Marshal(l.assets)
	n := openService(t, l, m.Key, "")
	skip := Request{Epoch: 4, EntryGeneration: 2, Action: "choose", Branch: "start", Target: m.Key, ContactRevision: n.Revision}
	check(t, l.npc(skip), 422, "INVALID_TARGET")
	skip.Branch = "page2"
	check(t, l.npc(skip), 422, "INVALID_TARGET")
	if l.contact.Revision != n.Revision {
		t.Fatal("bad answer advanced page")
	}
	r := storyOrder(t, l, m)
	check(t, l.npc(skip), 409, "STALE_NPC")
	for _, tt := range []struct {
		f    func(*Request)
		want string
	}{
		{func(x *Request) { x.Confirm = false }, "CONFIRM_QUEST"},
		{func(x *Request) { x.NPC = "" }, "NPC_REQUIRED"},
		{func(x *Request) { x.NPC = "story:145:205" }, "NPC_REQUIRED"},
		{func(x *Request) { x.Action = "quest_finish" }, "NPC_REQUIRED"},
		{func(x *Request) { x.Target = "0145" }, "NPC_REQUIRED"},
		{func(x *Request) { x.ContactRevision-- }, "STALE_NPC"},
		{func(x *Request) { x.Key = "pick" }, "INVALID_TARGET"},
		{func(x *Request) { x.Amount = 2 }, "INVALID_REQUEST"},
		{func(x *Request) { x.Price = "8000" }, "INVALID_REQUEST"},
		{func(x *Request) { x.Slot = new(int) }, "INVALID_TARGET"},
	} {
		probe := r
		tt.f(&probe)
		if got := l.checkService(probe); got != tt.want {
			t.Fatalf("got %s want %s", got, tt.want)
		}
	}
	ch := l.change(1, r.Action)
	if code := l.checkService(r); code != "" {
		t.Fatal(code)
	}
	if code := l.applyStory(&ch, r); code != "" || ch.Story == nil || ch.Story.Site != m.Key || ch.Story.Range != 0 || !ch.Story.Confirmed || len(ch.Assets.Bag) != 1 || ch.Assets.Bag[0].Kind != 4423 {
		t.Fatal(code, ch.Story)
	}
	after, _ := json.Marshal(l.assets)
	if string(before) != string(after) {
		t.Fatal("preview or staged change affected live lease")
	}
	l.assets = ch.Assets
	if got := l.checkService(r); got != "STALE_NPC" || l.contact != nil {
		t.Fatal("old offer survived", got)
	}
	m = storyAt(t, l, "063", "story:145:205")
	r = storyOrder(t, l, m)
	l.actor.Cell = maps.Cell{m.Cell[0] + 4, m.Cell[1]}
	if got := l.checkService(r); got != "STALE_NPC" {
		t.Fatal("stale after walking", got)
	}
	l.actor.Cell = m.Stand
	if got := l.checkService(r); got != "STALE_NPC" {
		t.Fatal("resumed after walking back", got)
	}
	r = storyOrder(t, l, m)
	l.streams = nil
	if got := l.checkService(r); got != "STALE_NPC" {
		t.Fatal("detached", got)
	}
}

func TestStoryAuxiliaryContacts(t *testing.T) {
	l := contactFixture(t)
	l.actor.Level = 25
	l.assets = store.Assets{Quests: map[int]int{140: 1}, Flags: map[int]int{295: 1}}
	m := storyAt(t, l, "015", "story:140:320")
	r := storyOrder(t, l, m)
	calls := 0
	l.service.roll = func(n int) int {
		calls++
		if n != 1000 {
			t.Fatal(n)
		}
		return 499
	}
	ch := l.change(1, r.Action)
	if code := l.checkService(r); code != "" {
		t.Fatal(code)
	}
	if code := l.applyStory(&ch, r); code != "" || ch.Story.Range != 1000 || ch.Story.Draw != 499 || ch.Assets.Bag[0].Kind != 4419 || calls != 1 {
		t.Fatal(code, calls)
	}
	l.assets = ch.Assets
	ch = l.change(2, r.Action)
	r.Key = "read"
	if code := l.checkService(r); code != "INVALID_TARGET" {
		t.Fatal(code)
	}
	r.Key = "return"
	if code := l.checkService(r); code != "" {
		t.Fatal(code)
	}
	if code := l.applyStory(&ch, r); code != "" || ch.Story.Range != 0 || len(ch.Assets.Bag) != 0 || calls != 1 {
		t.Fatal(code, calls)
	}
	for _, key := range []string{"story:0:295", "story:0:296", "story:141:268"} {
		zone := map[string]string{"story:0:295": "057", "story:0:296": "067", "story:141:268": "084"}[key]
		m = storyAt(t, l, zone, key)
		r = storyOrder(t, l, m)
		if code := l.checkService(r); code != "NPC_REQUIRED" {
			t.Fatal("read only", key, code)
		}
	}
}
