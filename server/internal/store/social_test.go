package store

import (
	"context"
	"encoding/json"
	"slices"
	"strconv"
	"strings"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
)

func TestSocialValidation(t *testing.T) {
	base := SocialCommand{Action: "send", Channel: "world", RequestID: "x", Text: strings.Repeat("星", 200)}
	check(t, socialValidate(base))
	for _, text := range []string{"", " \t", "\x00", "\n", "  ", base.Text + "1", "\xff"} {
		c := base
		c.Text = text
		wantCode(t, socialValidate(c), "INVALID_REQUEST")
	}
	for _, request := range []string{"", "xy\x00", strings.Repeat("x", 81), "ab.c"} {
		c := base
		c.RequestID = request
		wantCode(t, socialValidate(c), "INVALID_REQUEST")
	}
	var fromBrowser SocialCommand
	check(t, json.Unmarshal([]byte(`{"group":"x","membership":{"1":"x"}}`), &fromBrowser))
	if fromBrowser.Group != "" || fromBrowser.Membership != nil {
		t.Fatal("browser granted membership")
	}
	base.Channel = "announcement"
	wantCode(t, socialValidate(base), "SOCIAL_DENIED")
	base.Channel = "private"
	wantCode(t, socialValidate(base), "SOCIAL_TARGET")
	base.Target = "玩家"
	check(t, socialValidate(base))
}

type socialFixture struct {
	*Store
	t       *testing.T
	ctx     context.Context
	at      time.Time
	a, b, c Character
}

func newSocial(t *testing.T) *socialFixture {
	f := &socialFixture{Store: New(testPool(t)), t: t, ctx: t.Context(), at: time.Now().Truncate(time.Millisecond)}
	check(t, Migrate(f.ctx, f.pool))
	for _, ch := range []*Character{&f.a, &f.b, &f.c} {
		var err error
		*ch, err = f.Create(f.ctx, active(t, f.Store), 1, op("create"), 0, "测"+unique(), "0")
		check(t, err)
		// Ignore public messages from earlier runs on this disposable test DB.
		check(t, f.do(*ch, "clear", ""))
	}
	return f
}
func (f *socialFixture) do(a Character, action, target string) error {
	return f.SocialWrite(f.ctx, a.ID, SocialCommand{Action: action, RequestID: unique(), Target: target}, nil, f.at)
}
func (f *socialFixture) read(a Character) SocialView {
	f.t.Helper()
	v, err := f.SocialRead(f.ctx, a.ID, "", "", 0, f.at)
	check(f.t, err)
	return v
}
func (f *socialFixture) assertTexts(a Character, want ...string) {
	f.t.Helper()
	var got []string
	for _, m := range f.read(a).Messages {
		got = append(got, m.Text)
	}
	if !slices.Equal(got, want) {
		f.t.Fatalf("got %q want %q", got, want)
	}
}

func TestSocialRelationships(t *testing.T) {
	f := newSocial(t)
	a, b, c := f.a, f.b, f.c
	wantCode(t, f.do(a, "request", a.Name), "SOCIAL_TARGET")
	wantCode(t, f.do(a, "request", "无"+unique()), "SOCIAL_TARGET")
	check(t, f.do(a, "request", b.Name))
	wantCode(t, f.do(a, "accept", b.Name), "SOCIAL_STATE")
	wantCode(t, f.do(c, "accept", a.Name), "SOCIAL_STATE")
	if f.read(a).Outgoing[0].ID != b.ID || f.read(b).Incoming[0].ID != a.ID {
		t.Fatal("wrong pending link")
	}
	check(t, f.do(b, "reject", a.Name))
	check(t, f.do(a, "request", b.Name))
	check(t, f.do(a, "cancel", b.Name))
	check(t, f.do(b, "deny", ""))
	if !f.read(b).DenyStrangers {
		t.Fatal("missing preference")
	}
	dm := SocialCommand{Action: "send", RequestID: "private", Target: b.Name, Channel: "private", Text: "留言"}
	send := func() error { return f.SocialWrite(f.ctx, a.ID, dm, nil, f.at) }
	wantCode(t, send(), "SOCIAL_DENIED")
	check(t, f.do(a, "request", b.Name))
	concurrent(t, "SOCIAL_STATE", func(i int) error { return f.do(b, "accept", a.Name) })
	for _, p := range [][2]Character{{a, b}, {b, a}} {
		yes, err := f.Friends(f.ctx, p[0].ID, p[1].ID)
		check(t, err)
		if !yes || f.read(p[0]).Friends[0].ID != p[1].ID {
			t.Fatal("asymmetric friend")
		}
	}
	check(t, f.Release(f.ctx, bAccount(t, f, b), 1, Operation{}))
	concurrent(t, "", func(i int) error { return send() })
	f.Store = New(testPool(t))
	check(t, send())
	dm.Text = "另一条"
	wantCode(t, send(), "ID_CONFLICT")
	f.assertTexts(b, "留言")
	f.assertTexts(a, "留言")
	f.assertTexts(c)
	msg := f.read(b).Messages[0]
	if msg.To != b.Name || msg.From != a.Name || msg.At != f.at.UnixMilli() {
		t.Fatal("private metadata")
	}
	check(t, f.do(b, "remove", a.Name))
	check(t, f.do(b, "allow", ""))
	check(t, f.do(a, "request", b.Name))
	check(t, f.do(b, "block", a.Name))
	if len(f.read(a).Outgoing) != 0 || f.read(b).Blocked[0].ID != a.ID {
		t.Fatal("block left pending link")
	}
	dm.RequestID = "fresh"
	wantCode(t, send(), "SOCIAL_DENIED")
	wantCode(t, f.do(a, "request", b.Name), "SOCIAL_DENIED")
	f.assertTexts(b)
	check(t, f.do(b, "unblock", a.Name))
	check(t, send())
	check(t, f.do(b, "clear", ""))
	f.assertTexts(b)
	f.assertTexts(a, "留言", "另一条")
}

func bAccount(t *testing.T, f *socialFixture, b Character) string {
	var account string
	check(t, f.pool.QueryRow(f.ctx, "SELECT account FROM characters WHERE id=$1", b.ID).Scan(&account))
	return account
}

func TestSocialScopeAndRetention(t *testing.T) {
	f := newSocial(t)
	a, b, c := f.a, f.b, f.c
	audience := []string{a.ID, b.ID}
	cmd := SocialCommand{Action: "send", RequestID: "near", Channel: "nearby", Text: "附近"}
	wantCode(t, f.SocialWrite(f.ctx, a.ID, cmd, []string{b.ID}, f.at), "SOCIAL_DENIED")
	check(t, f.SocialWrite(f.ctx, a.ID, cmd, audience, f.at))
	cmd.Channel, cmd.Text, cmd.RequestID = "world", "世界", "world"
	check(t, f.SocialWrite(f.ctx, a.ID, cmd, nil, f.at))
	check(t, pgx.BeginFunc(f.ctx, f.pool, func(tx pgx.Tx) error { return AnnounceTx(f.ctx, tx, "公告", f.at) }))
	for _, channel := range []string{"team", "guild"} {
		cmd.Channel, cmd.Text, cmd.RequestID = channel, channel, channel
		cmd.Group = "group"
		cmd.Membership = map[string]string{a.ID: "a" + channel}
		wantCode(t, f.SocialWrite(f.ctx, a.ID, cmd, audience, f.at), "SOCIAL_DENIED")
		cmd.Membership[b.ID] = "b" + channel
		check(t, f.SocialWrite(f.ctx, a.ID, cmd, audience, f.at))
		cmd.Membership[c.ID] = "c" + channel
		check(t, f.SocialWrite(f.ctx, a.ID, cmd, append(audience, c.ID), f.at))
	}
	f.assertTexts(c, "世界", "公告")
	f.assertTexts(b, "附近", "世界", "公告")
	v, err := f.SocialRead(f.ctx, b.ID, "bteam", "bguild", 0, f.at)
	check(t, err)
	if len(v.Messages) != 5 || v.Messages[3].Text != "team" || v.Messages[4].Text != "guild" {
		t.Fatal("missing restricted history")
	}
	for _, ch := range []Character{b, c} {
		key := "b"
		if ch == b {
			key = "readmitted"
		}
		v, err = f.SocialRead(f.ctx, ch.ID, key+"team", key+"guild", 0, f.at)
		check(t, err)
		for _, m := range v.Messages {
			if m.Channel == "team" || m.Channel == "guild" {
				t.Fatal("stale membership or nonparticipant")
			}
		}
	}
	// A new admission sees only messages sent during that membership.
	cmd = SocialCommand{Action: "send", RequestID: "join", Channel: "team", Text: "入队后", Group: "group", Membership: map[string]string{b.ID: "bteam", c.ID: "cteam"}}
	check(t, f.SocialWrite(f.ctx, b.ID, cmd, []string{b.ID, c.ID}, f.at))
	admitted, err := f.SocialRead(f.ctx, c.ID, "cteam", "", 0, f.at)
	check(t, err)
	if len(admitted.Messages) != 3 || admitted.Messages[2].Text != "入队后" {
		t.Fatal("joined member visibility")
	}
	for _, key := range []string{"", "next-admission"} {
		revoked, err := f.SocialRead(f.ctx, c.ID, key, "", 9223372036854775807, f.at)
		check(t, err)
		if len(revoked.Messages) != 2 {
			t.Fatal("revoked member read history")
		}
	}
	v, err = f.SocialRead(f.ctx, b.ID, "bteam", "bguild", 0, f.at.Add(publicRetention))
	check(t, err)
	if len(v.Messages) != 3 {
		t.Fatal("public retention")
	}
	v, err = f.SocialRead(f.ctx, b.ID, "bteam", "bguild", 0, f.at.Add(restrictedRetention))
	check(t, err)
	if len(v.Messages) != 0 {
		t.Fatal("restricted retention")
	}
}

func TestSocialHistoryAndRate(t *testing.T) {
	f := newSocial(t)
	a, b := f.a, f.b
	send := func(i int) error {
		text := strconv.Itoa(i)
		cmd := SocialCommand{Action: "send", RequestID: text, Channel: "private", Target: b.Name, Text: text}
		return f.SocialWrite(f.ctx, a.ID, cmd, nil, f.at)
	}
	for i := range 53 {
		if i > 0 && i%5 == 0 {
			wantCode(t, send(i), "RATE_LIMITED")
			f.at = f.at.Add(10 * time.Second)
		}
		check(t, send(i))
	}
	first := f.read(b)
	if len(first.Messages) != 50 || !first.More || first.Messages[0].Text != "3" || first.Messages[49].Text != "52" {
		t.Fatal("page boundary")
	}
	before, err := strconv.ParseInt(first.Messages[0].ID, 10, 64)
	check(t, err)
	older, err := f.SocialRead(f.ctx, b.ID, "", "", before, f.at)
	check(t, err)
	if len(older.Messages) != 3 || older.More || older.Messages[2].Text != "2" {
		t.Fatal("exclusive before")
	}
	if v := f.read(f.c); v.More || len(v.Messages) > 0 {
		t.Fatal("private history affected third party pagination")
	}
	check(t, f.do(b, "clear", ""))
	check(t, send(53))
	f.assertTexts(b, "53")
}
