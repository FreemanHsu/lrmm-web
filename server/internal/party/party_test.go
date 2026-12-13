package party_test

import (
	"encoding/json"
	"maps"
	"strings"
	"testing"
	"time"

	"lrmm/internal/party"
)

type fixture struct {
	t *testing.T
	*party.Engine
	clock   time.Time
	present map[string]party.Player
}

func newFixture(t *testing.T) *fixture {
	f := &fixture{t: t, Engine: party.New(), clock: time.Unix(1700000000, 0), present: map[string]party.Player{}}
	for _, id := range []string{"a", "b", "c", "d", "e", "f", "g"} {
		f.present[id] = party.Player{ID: id, Name: "name-" + id, Map: "003", Cell: [2]int{4, 8}, Level: 8, HP: 61, MaxHP: 120, MP: 34, MaxMP: 50}
	}
	f.advance(0)
	return f
}

func (f *fixture) advance(d time.Duration) {
	f.clock = f.clock.Add(d)
	f.Update(f.present, f.clock)
}

func (f *fixture) apply(actor string, cmd party.Command, want string) {
	f.t.Helper()
	if got := f.Apply(actor, cmd, false, f.clock); got != want {
		f.t.Fatalf("actor=%s cmd=%+v got=%q want=%q", actor, cmd, got, want)
	}
}

func (f *fixture) cmd(actor, action, target string) party.Command {
	v := f.View(actor)
	return party.Command{Action: action, Target: target, Key: v.ID, Version: v.Version}
}

func (f *fixture) invite(actor, target string) string {
	f.t.Helper()
	f.apply(actor, f.cmd(actor, "invite", target), "")
	for _, v := range f.View(target).Incoming {
		if v.From == actor {
			return v.ID
		}
	}
	f.t.Fatal("missing invitation")
	return ""
}

func (f *fixture) create(leader string, ids ...string) {
	f.t.Helper()
	f.apply(leader, party.Command{Action: "create"}, "")
	for _, id := range ids {
		f.apply(id, party.Command{Action: "accept", Key: f.invite(leader, id)}, "")
	}
}

func TestInvitationAuthority(t *testing.T) {
	f := newFixture(t)
	f.create("a")
	f.apply("a", party.Command{Action: "create"}, "PARTY_BUSY")
	f.apply("a", f.cmd("a", "invite", "a"), "PARTY_BUSY")
	f.apply("a", f.cmd("a", "invite", "absent"), "PARTY_OFFLINE")
	f.apply("absent", party.Command{Action: "create"}, "PARTY_OFFLINE")
	f.apply("a", party.Command{Action: "delete"}, "INVALID_REQUEST")
	f.apply("a", f.cmd("a", "mode", ""), "INVALID_REQUEST")
	b := f.present["b"]
	b.Map = "057"
	f.present["b"] = b
	f.advance(0)
	cmd := f.cmd("a", "invite", "b")
	f.apply("a", cmd, "PARTY_RANGE")
	if code := f.Apply("a", cmd, true, f.clock); code != "" {
		t.Fatal(code)
	}
	invite := f.View("b").Incoming[0]
	if invite.Target != "b" || invite.From != "a" || invite.Expires != f.clock.Add(time.Minute).UnixMilli() {
		t.Fatal(invite)
	}
	if code := f.Apply("a", cmd, true, f.clock); code != "PARTY_BUSY" {
		t.Fatal(code)
	}
	for _, action := range []string{"accept", "reject", "cancel"} {
		f.apply("c", party.Command{Action: action, Key: invite.ID}, "PARTY_DENIED")
	}
	f.apply("b", party.Command{Action: "reject", Key: invite.ID}, "")
	f.apply("b", party.Command{Action: "accept", Key: invite.ID}, "PARTY_INVITE")
	key := f.invite("a", "c")
	f.apply("a", party.Command{Action: "cancel", Key: key}, "")
	f.apply("c", party.Command{Action: "accept", Key: key}, "PARTY_INVITE")
	key = f.invite("a", "c")
	f.advance(time.Minute)
	f.apply("c", party.Command{Action: "accept", Key: key}, "PARTY_INVITE")
	if len(f.View("a").Outgoing)+len(f.View("c").Incoming) != 0 {
		t.Fatal("expired invitation visible")
	}
	key = f.invite("a", "c")
	delete(f.present, "a")
	f.advance(0)
	f.apply("c", party.Command{Action: "accept", Key: key}, "PARTY_OFFLINE")
}

func TestCompetingInvitesAndReadmission(t *testing.T) {
	f := newFixture(t)
	f.create("a")
	f.create("b")
	ak, bk := f.invite("a", "c"), f.invite("b", "c")
	if len(f.View("c").Incoming) != 2 {
		t.Fatal("competing invites lost")
	}
	f.apply("c", party.Command{Action: "accept", Key: ak}, "")
	f.apply("c", party.Command{Action: "accept", Key: ak}, "PARTY_INVITE")
	_, first := f.Scope("c")
	f.apply("c", f.cmd("c", "leave", ""), "")
	f.apply("c", party.Command{Action: "accept", Key: bk}, "PARTY_INVITE")
	if g, m := f.Scope("c"); g != "" || m != nil {
		t.Fatal("scope after exit", g, m)
	}
	f.apply("c", party.Command{Action: "accept", Key: f.invite("a", "c")}, "")
	g, second := f.Scope("c")
	if g != f.View("a").ID || first["a"] != second["a"] || second["c"] == "" || second["c"] == first["c"] {
		t.Fatal("bad membership epoch")
	}
	second["c"] = "forged"
	_, third := f.Scope("a")
	if third["c"] == "forged" {
		t.Fatal("scope aliased")
	}
	f.apply("a", f.cmd("a", "remove", "c"), "")
	f.apply("c", party.Command{Action: "accept", Key: ak}, "PARTY_INVITE")
}

func TestSixSeatsAndLastSlot(t *testing.T) {
	f := newFixture(t)
	f.create("a", "b", "c", "d", "e")
	fk, gk := f.invite("a", "f"), f.invite("a", "g")
	f.apply("f", party.Command{Action: "accept", Key: fk}, "")
	f.apply("g", party.Command{Action: "accept", Key: gk}, "PARTY_FULL")
	f.apply("a", f.cmd("a", "invite", "g"), "PARTY_FULL")
	delete(f.present, "b")
	f.advance(0)
	f.apply("g", party.Command{Action: "accept", Key: gk}, "PARTY_FULL")
	f.apply("a", f.cmd("a", "transfer", "b"), "PARTY_OFFLINE")
	f.apply("a", f.cmd("a", "remove", "b"), "")
	f.apply("g", party.Command{Action: "accept", Key: gk}, "")
	if len(f.View("g").Members) != 6 {
		t.Fatal(f.View("g"))
	}
}

func TestTransferAndVersion(t *testing.T) {
	f := newFixture(t)
	f.create("a", "b", "c")
	for _, act := range []string{"transfer", "remove", "invite", "mode"} {
		f.apply("b", f.cmd("b", act, "c"), "PARTY_DENIED")
	}
	f.apply("a", f.cmd("a", "transfer", "a"), "PARTY_DENIED")
	f.apply("a", f.cmd("a", "remove", "d"), "PARTY_DENIED")
	mode := f.cmd("a", "mode", "")
	mode.Mode = "random"
	f.apply("a", mode, "")
	f.apply("a", mode, "PARTY_STALE")
	key := f.invite("a", "d")
	other := f.cmd("a", "transfer", "c")
	f.apply("a", f.cmd("a", "transfer", "b"), "")
	f.apply("a", other, "PARTY_STALE")
	f.apply("d", party.Command{Action: "accept", Key: key}, "PARTY_INVITE")
	if v := f.View("c"); v.Leader != "b" || v.Mode != "random" {
		t.Fatal(v)
	}
	f.apply("b", f.cmd("b", "leave", ""), "")
	if f.View("c").Leader != "a" {
		t.Fatal("succession not in admission order")
	}
	f.apply("c", f.cmd("c", "leave", ""), "")
	last := f.cmd("a", "leave", "")
	key = f.invite("a", "d")
	f.apply("a", last, "")
	f.apply("d", party.Command{Action: "accept", Key: key}, "PARTY_INVITE")
	f.create("a")
	f.apply("a", last, "PARTY_STALE")
	if f.View("a").ID == last.Key {
		t.Fatal("group reused")
	}
}

func TestSnapshotPrivacyAndTravel(t *testing.T) {
	f := newFixture(t)
	f.create("a", "b")
	f.invite("a", "c")
	old := f.View("a")
	group, members := f.Scope("a")
	b := f.present["b"]
	b.Map, b.Cell, b.HP = "025", [2]int{135, 152}, 2
	f.present["b"] = b
	if f.View("a").Members[1].HP == 2 {
		t.Fatal("Update input retained by reference")
	}
	f.advance(time.Second)
	v := f.View("a")
	if v.Version != old.Version || v.Members[1].Player != b || len(v.Outgoing) != 1 {
		t.Fatal(v)
	}
	v.Members[1].Cell[0] = 0
	if f.View("a").Members[1].Player != b {
		t.Fatal("aliased projection")
	}
	for _, actor := range []string{"a", "b", "c", "d"} {
		view := f.View(actor)
		body, err := json.Marshal(view)
		if err != nil || strings.Contains(string(body), "null") || strings.Contains(string(body), members["a"]) || strings.Contains(string(body), members["b"]) {
			t.Fatal(actor, string(body), err)
		}
		if actor != "a" && len(view.Outgoing) != 0 {
			t.Fatal("leaked outgoing invite")
		}
		if actor == "c" || actor == "d" {
			if len(view.Members) > 0 || view.ID != "" || view.Version != 0 || view.Leader != "" {
				t.Fatal(view)
			}
			if actor == "d" && strings.Contains(string(body), group) {
				t.Fatal("leaked group")
			}
		}
	}
	delete(f.present, "b")
	f.advance(0)
	offline := f.View("a").Members[1]
	if offline.Online || offline.Until != f.clock.Add(120*time.Second).UnixMilli() || offline.Player != (party.Player{ID: "b", Name: b.Name}) {
		t.Fatal(offline)
	}
	if v := f.View("b"); v.ID != "" || len(v.Members) > 0 {
		t.Fatal(v)
	}
	if g, _ := f.Scope("b"); g != "" {
		t.Fatal("offline actor authorized")
	}
	if _, reserved := f.Scope("a"); !maps.Equal(members, reserved) {
		t.Fatal("reserved roster changed")
	}
}

func TestDisconnectDeadlineAndSuccession(t *testing.T) {
	f := newFixture(t)
	f.create("a", "b", "c")
	a := f.present["a"]
	_, prior := f.Scope("a")
	delete(f.present, "a")
	f.advance(0)
	f.advance(120*time.Second - time.Nanosecond)
	f.present["a"] = a
	f.advance(0)
	if _, m := f.Scope("a"); !maps.Equal(m, prior) || f.View("a").Leader != "a" {
		t.Fatal("premature eviction")
	}
	delete(f.present, "a")
	f.advance(0)
	f.advance(time.Second)
	delete(f.present, "b")
	f.advance(0)
	f.present["a"] = a
	f.advance(119 * time.Second)
	if v := f.View("c"); v.Leader != "c" || len(v.Members) != 2 {
		t.Fatal(v)
	}
	if f.View("a").ID != "" {
		t.Fatal("expired admission resurrected")
	}
	f.advance(time.Second)
	if len(f.View("c").Members) != 1 {
		t.Fatal("second timeout")
	}
	delete(f.present, "c")
	f.advance(0)
	f.advance(120 * time.Second)
	f.present["c"] = party.Player{ID: "c"}
	f.advance(0)
	if f.View("c").ID != "" {
		t.Fatal("empty team retained")
	}
}
