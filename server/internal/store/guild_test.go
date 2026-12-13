package store

import (
	"context"
	"encoding/json"
	"slices"
	"strings"
	"testing"
	"time"
)

func TestGuildCommandValidation(t *testing.T) {
	check(t, validGuildCommand(GuildCommand{RequestID: "new", Action: "create", Title: "十二三四五六七八九十甲乙", Text: strings.Repeat("会", 120)}))
	for _, bad := range []GuildCommand{
		{RequestID: "bad", Action: "create", Title: "单"},
		{RequestID: "bad", Action: "create", Title: strings.Repeat("会", 13)},
		{RequestID: "bad", Action: "create", Title: "会 会"},
		{RequestID: "bad", Action: "notice", Key: "g", Text: strings.Repeat("会", 121)},
		{RequestID: "bad", Action: "intro", Key: "g", Text: "会\n名"},
		{RequestID: "bad", Action: "withdraw", Key: "g", Target: "2"},
		{RequestID: "bad", Action: "invite", Key: "g", Target: "2", TargetName: "小兔"},
		{RequestID: "bad", Action: "transfer", Key: "g", Target: "-2"},
		{RequestID: "bad", Action: "approve", Key: "g", Target: "0001"},
		{RequestID: "bad", Action: "accept", Key: "g", Version: 3},
		{RequestID: "bad", Action: "join", Key: "g"},
		{Action: "leave", Key: "g"},
	} {
		if validGuildCommand(bad) == nil {
			t.Errorf("accepted %+v", bad)
		}
	}
}

type guildFixture struct {
	*Store
	t          *testing.T
	ctx        context.Context
	at         time.Time
	a, b, c, d Character
}

func newGuildFixture(t *testing.T) *guildFixture {
	f := &guildFixture{Store: New(testPool(t)), t: t, ctx: t.Context(), at: time.Now()}
	check(t, Migrate(f.ctx, f.pool))
	for _, ch := range []*Character{&f.a, &f.b, &f.c, &f.d} {
		*ch = newChange(t, f.Store).Hero
	}
	return f
}
func (f *guildFixture) read(c Character) GuildView {
	f.t.Helper()
	v, err := f.GuildRead(f.ctx, c.ID)
	check(f.t, err)
	return v
}
func (f *guildFixture) write(c Character, cmd GuildCommand) error {
	if cmd.RequestID == "" {
		cmd.RequestID = unique()
	}
	return f.GuildWrite(f.ctx, c.ID, cmd, f.at)
}
func (f *guildFixture) member(c Character, action string, target Character) GuildCommand {
	f.t.Helper()
	g := f.read(c).Guild
	if g == nil {
		f.t.Fatal("missing guild")
	}
	return GuildCommand{RequestID: unique(), Action: action, Key: g.ID, Version: g.Version, Target: target.ID}
}
func (f *guildFixture) do(c Character, action string, target Character) {
	f.t.Helper()
	check(f.t, f.write(c, f.member(c, action, target)))
}
func (f *guildFixture) create(c Character) string {
	f.t.Helper()
	check(f.t, f.write(c, GuildCommand{Action: "create", Title: "会" + unique()}))
	return f.read(c).Current
}
func (f *guildFixture) add(leader, c Character) {
	f.t.Helper()
	invite := f.member(leader, "invite", c)
	check(f.t, f.write(leader, invite))
	check(f.t, f.write(c, GuildCommand{Action: "accept", Key: invite.Key}))
}
func guildRoleOf(detail *GuildDetail, c Character) string {
	for _, m := range detail.Members {
		if m.ID == c.ID {
			return m.Role
		}
	}
	return ""
}

func TestGuildLifecycle(t *testing.T) {
	f := newGuildFixture(t)
	a, b, c, d := f.a, f.b, f.c, f.d
	cmd := GuildCommand{Action: "create", RequestID: unique(), Title: "A" + unique(), Text: "介绍"}
	concurrent(t, "", func(i int) error { return f.write(a, cmd) })
	key := f.read(a).Current
	if key == "" || f.read(a).Guild.Version != 1 {
		t.Fatal("duplicate creation")
	}
	wrong := cmd
	wrong.Title = "另" + unique()
	wantCode(t, f.write(a, wrong), "ID_CONFLICT")
	wrong.Title = strings.ToLower(cmd.Title)
	wantCode(t, f.write(b, wrong), "GUILD_NAME_TAKEN")
	wantCode(t, f.write(a, f.member(a, "leave", Character{})), "GUILD_DENIED")
	apply := GuildCommand{Action: "apply", Key: key}
	check(t, f.write(b, apply))
	wantCode(t, f.write(b, apply), "GUILD_STATE")
	wantCode(t, f.write(b, GuildCommand{Action: "accept", Key: key}), "GUILD_STATE")
	if len(f.read(a).Guild.Applicants) != 1 || len(f.read(b).Applications) != 1 {
		t.Fatal("application lost")
	}
	check(t, f.write(b, GuildCommand{Action: "withdraw", Key: key}))
	check(t, f.write(b, apply))
	f.do(a, "reject", b)
	check(t, f.write(b, apply))
	approval := f.member(a, "approve", b)
	check(t, f.write(a, approval))
	check(t, f.write(a, approval))
	stale := f.member(a, "promote", b)
	intro := f.member(a, "intro", Character{})
	intro.Text = "新介绍"
	check(t, f.write(a, intro))
	wantCode(t, f.write(a, stale), "STALE_GUILD")
	wantCode(t, f.write(b, f.member(b, "invite", c)), "GUILD_DENIED")
	f.do(a, "promote", b)
	if guildRoleOf(f.read(b).Guild, b) != "deputy" {
		t.Fatal("promotion missing")
	}
	for _, action := range []string{"kick", "transfer", "promote", "demote"} {
		wantCode(t, f.write(b, f.member(b, action, a)), "GUILD_DENIED")
	}
	for _, action := range []string{"intro", "disband"} {
		wantCode(t, f.write(b, f.member(b, action, Character{})), "GUILD_DENIED")
	}
	notice := f.member(b, "notice", Character{})
	notice.Text = "仅成员可见"
	check(t, f.write(b, notice))
	invite := f.member(b, "invite", Character{})
	invite.TargetName = c.Name
	check(t, f.write(b, invite))
	if v := f.read(c); v.Guild != nil || v.Current != "" || len(v.Invitations) != 1 || v.Invitations[0].Intro != "新介绍" {
		t.Fatal("private detail leaked or invitation lost")
	}
	check(t, f.write(c, GuildCommand{Action: "decline", Key: key}))
	f.do(b, "invite", c)
	f.do(b, "revoke", c)
	wantCode(t, f.write(c, GuildCommand{Action: "accept", Key: key}), "GUILD_STATE")
	check(t, f.write(c, apply))
	f.do(b, "approve", c)
	check(t, f.write(d, apply))
	if v := f.read(c); len(v.Guild.Applicants) != 0 || v.Guild.Notice != notice.Text {
		t.Fatal("member projection")
	}
	if v := f.read(d); v.Guild != nil || v.Current != "" || len(v.Applications) != 1 {
		t.Fatal("applicant gained member rights")
	}
	group, keys, err := f.GuildScope(f.ctx, c.ID)
	check(t, err)
	if group != key || len(keys) != 3 || keys[c.ID] == "" || keys[d.ID] != "" {
		t.Fatal("invalid scope")
	}
	wire, _ := json.Marshal(f.read(a))
	if strings.Contains(string(wire), keys[c.ID]) {
		t.Fatal("membership nonce leaked")
	}
	f.pool.Reset()
	_, connected, err := f.GuildScope(f.ctx, c.ID)
	check(t, err)
	if connected[c.ID] != keys[c.ID] {
		t.Fatal("reconnect lost membership")
	}
	f.do(b, "kick", c)
	group, none, err := f.GuildScope(f.ctx, c.ID)
	check(t, err)
	if group != "" || len(none) > 0 {
		t.Fatal("kick retained scope")
	}
	f.add(a, c)
	_, joined, err := f.GuildScope(f.ctx, c.ID)
	check(t, err)
	if joined[c.ID] == "" || joined[c.ID] == keys[c.ID] {
		t.Fatal("readmission reused scope")
	}
	f.do(a, "promote", c)
	wantCode(t, f.write(b, f.member(b, "kick", c)), "GUILD_DENIED")
	f.do(a, "demote", c)
	f.do(c, "leave", Character{})
	f.do(a, "transfer", b)
	g := f.read(a).Guild
	if guildRoleOf(g, a) != "member" || guildRoleOf(g, b) != "leader" {
		t.Fatal("transfer roles")
	}
	wantCode(t, f.write(a, f.member(a, "disband", Character{})), "GUILD_DENIED")
	f.do(b, "disband", Character{})
	check(t, f.write(a, cmd))
	check(t, f.write(a, approval))
	if f.read(a).Guild != nil || f.read(b).Guild != nil || len(f.read(d).Applications) != 0 {
		t.Fatal("disband replay resurrected state")
	}
	wrong.RequestID = unique()
	check(t, f.write(c, wrong))
	if f.read(c).Current == key {
		t.Fatal("recreated guild reused old key")
	}
}

func TestGuildRaces(t *testing.T) {
	f := newGuildFixture(t)
	a, b, c, d := f.a, f.b, f.c, f.d
	ka, kb := f.create(a), f.create(b)
	f.do(a, "invite", c)
	f.do(b, "invite", c)
	concurrent(t, "GUILD_STATE", func(i int) error { return f.write(c, GuildCommand{Action: "accept", Key: []string{ka, kb}[i]}) })
	v := f.read(c)
	if len(v.Invitations) != 0 || !slices.Contains([]string{ka, kb}, v.Current) || len(v.Guild.Members) != 2 {
		t.Fatal("double membership")
	}
	leader := a
	if v.Current == kb {
		leader = b
	}
	f.add(leader, d)
	transfers := []GuildCommand{f.member(leader, "transfer", c), f.member(leader, "transfer", d)}
	concurrent(t, "STALE_GUILD", func(i int) error { return f.write(leader, transfers[i]) })
	g := f.read(c).Guild
	leaders := 0
	var successor, other Character
	for _, m := range g.Members {
		if m.Role == "leader" {
			leaders++
			successor, other = c, d
			if m.ID == d.ID {
				successor, other = d, c
			}
		}
	}
	if leaders != 1 || guildRoleOf(g, leader) != "member" {
		t.Fatal("transfer split leadership")
	}
	transfer, leave := f.member(successor, "transfer", other), f.member(other, "leave", Character{})
	concurrent(t, "STALE_GUILD", func(i int) error {
		if i == 0 {
			return f.write(successor, transfer)
		}
		return f.write(other, leave)
	})
	check(t, f.pool.QueryRow(f.ctx, `SELECT count(*) FROM guilds g JOIN guild_members m ON m.actor=g.leader_id AND m.guild_id=g.id WHERE g.id=$1`, v.Current).Scan(&leaders))
	if leaders != 1 {
		t.Fatal("exit race orphaned guild")
	}
}
