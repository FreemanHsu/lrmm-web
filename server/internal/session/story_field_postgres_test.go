package session

import (
	"reflect"
	"slices"
	"strconv"
	"testing"
	"time"

	"lrmm/internal/combat"
	"lrmm/internal/maps"
	"lrmm/internal/store"
)

// This is a controlled settlement test, not a natural playthrough. Checkpoint
// positions and the Lv30 starting XP are fixtures. The two players start with
// no quests or items. Only NPC actions, committed kills and pickups supply them.
type fieldSeat struct {
	login  Request
	token  string
	l      *lease
	stream <-chan Event
}

type fieldPair struct {
	t     *testing.T
	db    *store.Store
	s     *Service
	now   time.Time
	seats [2]fieldSeat
	party string
}

func (p *fieldPair) connect() {
	t, ctx := p.t, p.t.Context()
	p.s = New(p.db, world, func() time.Time { return p.now }, time.Hour)
	t.Cleanup(p.s.Close)
	p.s.roll = func(n int) int { return n - 1 }
	p.party = nonce()
	if err := p.s.Restore(ctx); err != nil {
		t.Fatal(err)
	}
	for i := range p.seats {
		a := &p.seats[i]
		old := a.l
		if old == nil {
			a.login = user(t, p.db)
		}
		a.login.RequestID = nonce()
		token, res := p.s.Login(ctx, a.login)
		st := snapshot(t, res)
		slot := 0
		if old == nil {
			r := Request{Epoch: st.Epoch, Version: st.Version, SelectionID: st.SelectionID, RequestID: nonce(), Slot: &slot, Name: nonce(), Template: "3"}
			check(t, p.s.Action(ctx, token, create, r), 201, "")
			st = snapshot(t, p.s.State(ctx, token))
		}
		if len(st.Characters) != 1 || st.Characters[0].Type != 3 {
			t.Fatal("unexpected fixture role")
		}
		r := Request{Epoch: st.Epoch, Version: st.Version, SelectionID: st.SelectionID, RequestID: nonce(), CharacterID: st.Characters[0].ID, Slot: &slot}
		check(t, p.s.Action(ctx, token, selectPath, r), 202, "")
		a.token, a.l = token, p.s.leases[token]
		a.stream, _ = subscribe(t, p.s, token)
		if !a.l.state.Ready || a.l.contact != nil {
			t.Fatal("entry or contact")
		}
		if old != nil {
			if old.actor.ID != a.l.actor.ID || position(old.actor) != position(a.l.actor) || old.actor.Experience != a.l.actor.Experience ||
				old.actor.Gold != a.l.actor.Gold || old.assets.Version != a.l.assets.Version || !reflect.DeepEqual(old.assets.MaterialMiss, a.l.assets.MaterialMiss) ||
				!slices.Equal(old.assets.Bag, a.l.assets.Bag) || !reflect.DeepEqual(old.assets.Quests, a.l.assets.Quests) {
				t.Fatal("restart lost progress")
			}
			continue
		}
		c := a.change(p.now.UnixMilli(), "fixture")
		c.Assets.Points += combat.Gain(&c.Hero, combat.NextXP(29))
		if c.Hero.Level != 30 || c.Assets.Points != 87 || len(c.Assets.Bag)+len(c.Assets.Quests) != 0 {
			t.Fatal("nonempty fixture")
		}
		if err := p.s.commit([]store.Change{c}); err != nil {
			t.Fatal(err)
		}
		a.l.acceptGame(c)
	}
}

// Reconstruct leases and the live ground index using the ordinary DB readers.
// This does not simulate a restart of the PostgreSQL process itself.
func (p *fieldPair) restart() {
	for i := range p.seats {
		a := &p.seats[i]
		r := a.request("", "")
		check(p.t, p.s.Action(p.t.Context(), a.token, logout, r), 200, "")
	}
	p.s.Close()
	p.connect()
}

func (a *fieldSeat) request(action, target string) Request {
	for len(a.stream) > 0 {
		<-a.stream
	}
	s, v := a.l.state, a.l.assets.Version
	return Request{Epoch: s.Epoch, EntryGeneration: s.EntryGeneration, Version: s.Version, AssetVersion: &v, RequestID: nonce(), Action: action, Target: target}
}

func (a *fieldSeat) change(now int64, reason string) store.Change {
	c := a.l.change(now, reason)
	c.Op.RequestID, c.Op.Digest = nonce(), nonce()
	return c
}

func (p *fieldPair) place(at maps.Position) {
	if !p.s.atlas.Valid(at) {
		p.t.Fatal("invalid fixture position", at)
	}
	for _, a := range p.seats {
		l := a.l
		l.actor.Map, l.actor.EntryLayer, l.actor.Cell = at.Map, at.Layer, at.Cell
		l.actor.PositionRevision++
		l.clearContact()
		l.motion.Pos = at
		l.motion.Stop()
		if err := p.db.Checkpoint(p.t.Context(), l.account, l.state.Epoch, l.actor); err != nil {
			p.t.Fatal(err)
		}
		l.savedRevision = l.actor.PositionRevision
	}
}

func (p *fieldPair) commission(id int, mode string) {
	t, ctx := p.t, p.t.Context()
	q := strconv.Itoa(id)
	key := "story:" + q + ":207"
	p.place(maps.Position{Map: "057", Layer: 254, Cell: maps.Cell{131, 85}})
	for _, a := range p.seats {
		m, ok := a.l.meeting(key)
		if !ok || m.Mode != mode || len(m.Pages) == 0 {
			t.Fatal("unexpected commission", id, mode)
		}
		r := a.request("open", key)
		visit := func(branch string) {
			t.Helper()
			r.Branch = branch
			reply := p.s.Action(ctx, a.token, "/api/npc", r)
			check(t, reply, 200, "")
			n := reply.Body.(npcContact)
			if !n.Near || n.Target != key || n.Branch != branch || n.Revision <= r.ContactRevision {
				t.Fatal("wrong NPC branch")
			}
			r.Action, r.ContactRevision = "choose", n.Revision
		}
		visit("")
		for n := range m.Pages {
			visit("page" + strconv.Itoa(n+1))
		}
		visit(mode)
		order := a.request("quest_"+mode, q)
		order.NPC, order.Confirm, order.ContactRevision = key, true, r.ContactRevision
		check(t, p.s.Action(ctx, a.token, "/api/game", order), 200, "")
		if !p.s.Action(ctx, a.token, "/api/game", order).Replayed() {
			t.Fatal("commission replay")
		}
		w := a.l.assets
		if w.Quests[id] != map[string]int{"start": 1, "finish": 2}[mode] || w.Grants["quest:"+q] != (mode == "finish") ||
			!store.CompatibleStory(w) || !store.CompatibleStoryHero(w, a.l.actor.Type, a.l.actor.Level) {
			t.Fatal("bad commission progress", id, mode)
		}
		if mode == "finish" && fieldQty(t, w, map[int]int{132: 4410, 133: 4411}[id]) != 0 {
			t.Fatal("materials left over")
		}
	}
}

func fieldQty(t *testing.T, a store.Assets, kind int) (count int) {
	t.Helper()
	for _, item := range a.Bag {
		if item.Kind == kind {
			if !item.Bound || item.ID == "" || item.Qty <= 0 {
				t.Fatal("invalid personal item", kind)
			}
			count += item.Qty
		}
	}
	return count
}

func (p *fieldPair) read(i int) store.Assets {
	a, err := p.db.Assets(p.t.Context(), p.seats[i].l.actor.ID)
	if err != nil {
		p.t.Fatal(err)
	}
	return a
}

func (p *fieldPair) ground(kind int) map[string]store.Drop {
	ds, err := p.db.Drops(p.t.Context(), p.now.UnixMilli())
	if err != nil {
		p.t.Fatal(err)
	}
	out := map[string]store.Drop{}
	for _, d := range ds {
		if d.Kind == kind && (d.Owner == p.seats[0].l.actor.ID || d.Owner == p.seats[1].l.actor.ID) {
			out[d.ID] = d
		}
	}
	return out
}

// Verify both locked characters and the private ground rows even when failure
// occurs after both saves, receipt inserts and the kill ledger write.
func (p *fieldPair) reject(batch []store.Change, kind int, code string) {
	t := p.t
	t.Helper()
	before := [2]store.Assets{p.read(0), p.read(1)}
	readHeroes := func() [2]store.Character {
		t.Helper()
		var heroes [2]store.Character
		for i, seat := range p.seats {
			roles, err := p.db.List(t.Context(), seat.l.account)
			if err != nil || len(roles) != 1 {
				t.Fatal("failed to read fixture", err)
			}
			heroes[i] = roles[0]
		}
		return heroes
	}
	heroes := readHeroes()
	drops := p.ground(kind)
	if got := store.Code(p.s.commit(batch)); got != code {
		t.Fatal("rollback", kind, got, code)
	}
	for i, w := range before {
		if !reflect.DeepEqual(p.read(i), w) {
			t.Fatal("partial payment", kind)
		}
	}
	for _, c := range batch {
		if op, err := p.db.Lookup(t.Context(), c.Account, c.Op.RequestID); err != nil || op != nil {
			t.Fatal("rolled-back receipt", err)
		}
	}
	if heroes != readHeroes() {
		t.Fatal("partial XP, GP or position", kind)
	}
	if !reflect.DeepEqual(drops, p.ground(kind)) {
		t.Fatal("partial drop", kind)
	}
}

// Take a frozen two-member outcome, using the published drop opportunities.
// Isolate personal rolls from ordinary loot and from the combat random source.
func (p *fieldPair) fight(site combat.Encounter, kind int, hit [2]bool, fifth bool) [2]store.Drop {
	t := p.t
	t.Helper()
	a, b := p.seats[0].l, p.seats[1].l
	o := combat.Outcome{ID: a.actor.ID, Kill: nonce(), Kind: site.Kind, Cell: site.Cell, Eligible: []string{a.actor.ID, b.actor.ID},
		Party: p.party, PartyVersion: 1, Mode: "round", XP: site.XP, Gold: site.GP, Personal: map[string][]int{}}
	for _, d := range site.Drops {
		if combat.PersonalMaterial(d[0]) || store.SharedMaterial(d[0]) {
			o.MaterialRolls = append(o.MaterialRolls, d[0])
		}
	}
	if !slices.Contains(o.MaterialRolls, kind) {
		t.Fatal("wrong personal source", kind)
	}
	for i, id := range o.Eligible {
		if hit[i] {
			o.Personal[id] = []int{kind}
		}
	}
	awards, rot := p.s.payouts([]*lease{a, b}, []combat.Outcome{o})
	batch := make([]store.Change, 2)
	var out [2]store.Drop
	for i, seat := range p.seats {
		c := seat.change(p.now.UnixMilli(), "combat")
		if len(awards[c.Hero.ID]) != 1 {
			t.Fatal("missing share")
		}
		p.s.applyShare(&c, "", awards[c.Hero.ID][0])
		for _, d := range c.Settlements[0].Drops {
			if d.Kind != kind {
				continue
			}
			if out[i].ID != "" || d.ID == "" || d.Qty != 1 || d.Owner != c.Hero.ID || d.Map != site.Zone || d.Cell != site.Cell ||
				d.Protected != d.Expires || d.Expires != c.Now+120000 {
				t.Fatal("wrong private drop", kind, i)
			}
			out[i] = d
		}
		batch[i] = c
	}
	if fifth {
		if out[0].ID == "" || hit[0] || a.assets.MaterialMiss[kind] != 4 {
			t.Fatal("not the forced fifth", kind)
		}
		// Keep the same IDs through every rollback and the final clean retry.
		wrong := slices.Clone(batch)
		wrong[0].Settlements = slices.Clone(batch[0].Settlements)
		row := &wrong[0].Settlements[0]
		row.Drops = slices.Clone(row.Drops)
		index := slices.Index(row.Drops, out[0])
		row.Drops[index].Protected--
		p.reject(wrong, kind, "INVALID_QUEST")
		row.Drops[index] = out[0]
		row.Drops[index].Kind = 367
		if kind == 367 {
			row.Drops[index].Kind = 4411
		}
		p.reject(wrong, kind, "INVALID_QUEST")
		row.Drops[index] = out[0]
		row.Drops[index].Owner = b.actor.ID
		p.reject(wrong, kind, "INVALID_SETTLEMENT")
		row.Drops = slices.Delete(row.Drops, index, index+1)
		p.reject(wrong, kind, "INVALID_QUEST")
		late := slices.Clone(batch)
		late[1].Pickup = nonce()
		p.reject(late, kind, "DROP_UNAVAILABLE")
	}
	if err := p.s.commit(batch); err != nil {
		t.Fatal("combat", kind, err)
	}
	if got := store.Code(p.s.commit(batch)); got != "REPLAY" {
		t.Fatal("duplicate settlement", got)
	}
	for i, c := range batch {
		p.seats[i].l.acceptGame(c)
		saved := p.read(i)
		if saved.Version != c.Op.Version || !reflect.DeepEqual(saved.MaterialMiss, c.Assets.MaterialMiss) {
			t.Fatal("bad persisted share", i, kind)
		}
	}
	p.s.rotations = rot
	return out
}

func (p *fieldPair) take(i int, d store.Drop, race bool) {
	t, ctx := p.t, p.t.Context()
	t.Helper()
	owner, peer := p.seats[i], p.seats[1-i]
	if d.ID == "" || p.s.drops[d.ID] != d || p.ground(d.Kind)[d.ID] != d {
		t.Fatal("lost private drop")
	}
	grab := owner.request("pickup", d.ID)
	steal := peer.request("pickup", d.ID)
	before, other := p.read(i), p.read(1-i)
	if race {
		// Observe both the ordinary session rejection and the final locked
		// ground-row guard. The owner must also account for the bound item.
		check(t, p.s.Action(ctx, peer.token, "/api/game", steal), 409, "PROTECTED")
		bad := peer.change(p.now.UnixMilli(), "pickup")
		bad.Pickup = d.ID
		p.reject([]store.Change{bad}, d.Kind, "DROP_UNAVAILABLE")
		bad = owner.change(p.now.UnixMilli(), "pickup")
		bad.Pickup = d.ID
		p.reject([]store.Change{bad}, d.Kind, "INVALID_ASSETS")
		start := make(chan struct{})
		a, b := make(chan Result, 1), make(chan Result, 1)
		go func() { <-start; a <- p.s.Action(ctx, owner.token, "/api/game", grab) }()
		go func() { <-start; b <- p.s.Action(ctx, peer.token, "/api/game", steal) }()
		close(start)
		win, lose := <-a, <-b
		check(t, win, 200, "")
		check(t, lose, 409, "")
		code := lose.Body.(map[string]any)["code"]
		if win.Replayed() || (code != "PROTECTED" && code != "DROP_GONE") {
			t.Fatal("foreign claim", code)
		}
		if op, err := p.db.Lookup(ctx, peer.l.account, steal.RequestID); err != nil || op != nil {
			t.Fatal("foreign receipt", err)
		}
	} else {
		check(t, p.s.Action(ctx, owner.token, "/api/game", grab), 200, "")
	}
	if !p.s.Action(ctx, owner.token, "/api/game", grab).Replayed() {
		t.Fatal("pickup replay")
	}
	check(t, p.s.Action(ctx, owner.token, "/api/game", owner.request("pickup", d.ID)), 409, "DROP_GONE")
	after := p.read(i)
	if after.Version != before.Version+1 || fieldQty(t, after, d.Kind) != fieldQty(t, before, d.Kind)+1 ||
		!reflect.DeepEqual(other, p.read(1-i)) || p.ground(d.Kind)[d.ID].ID != "" || p.s.drops[d.ID].ID != "" {
		t.Fatal("non-atomic pickup", d.Kind)
	}
}

func TestStoryFieldPostgres(t *testing.T) {
	p := &fieldPair{t: t, db: database(t), now: time.Now()}
	p.connect()
	sources, _, err := combat.Publication(p.s.atlas)
	if err != nil {
		t.Fatal(err)
	}
	for _, tc := range []struct {
		zone                         string
		mob, kind, limit, commission int
	}{
		{"002", 272, 363, 1, 0}, {"052", 259, 365, 1, 0}, {"050", 77, 367, 1, 0},
		{"015", 497, 4436, 1, 0}, {"161", 254, 4410, 6, 132}, {"050", 327, 4411, 2, 133},
	} {
		k := tc.kind
		t.Logf("%s #%d → %d × %d", tc.zone, tc.mob, k, tc.limit)
		j := slices.IndexFunc(sources, func(e combat.Encounter) bool { return e.Zone == tc.zone && e.Kind == tc.mob })
		if j < 0 {
			t.Fatal("missing spawn")
		}
		site := sources[j]
		at := maps.Position{Map: site.Zone, Cell: site.Cell, Layer: site.Layer}
		if tc.commission != 0 {
			p.place(at)
			for _, hits := range [][2]bool{{true, true}, {false, false}} {
				if p.fight(site, k, hits, false) != [2]store.Drop{} || p.read(0).MaterialMiss[k] != 0 || p.read(1).MaterialMiss[k] != 0 {
					t.Fatal("unaccepted commission rolled", k)
				}
			}
			p.commission(tc.commission, "start")
		}
		p.place(at)
		// A always misses until the fifth. B gets ordinary personal hits.
		// When B has enough in the bag no further hit may spill onto the map.
		for trial := 1; trial <= tc.limit+4; trial++ {
			forced := trial == 5
			d := p.fight(site, k, [2]bool{trial > 5, true}, forced)
			misses := 0
			if trial < 5 {
				misses = trial
			}
			if (d[0].ID != "") != (trial >= 5) || (d[1].ID != "") != (trial <= tc.limit) ||
				p.read(0).MaterialMiss[k] != misses || p.read(1).MaterialMiss[k] != 0 {
				t.Fatal("recipient isolation", k, trial)
			}
			// Restart first with four misses, then with a private drop still live.
			if (k == 363 && trial == 4) || (k == 4411 && forced) {
				p.restart()
			}
			for i, drop := range d {
				if drop.ID != "" {
					p.take(i, drop, forced && i == 0)
				}
			}
		}
		if p.fight(site, k, [2]bool{false, true}, false) != [2]store.Drop{} || len(p.ground(k)) != 0 {
			t.Fatal("excess drop", k)
		}
		for i := range p.seats {
			w := p.read(i)
			if fieldQty(t, w, k) != tc.limit || w.MaterialMiss[k] != 0 || !store.CompatibleStory(w) {
				t.Fatal("cap or save", i, k)
			}
		}
		if tc.commission != 0 {
			p.commission(tc.commission, "finish")
		}
	}
	p.restart()
	for i := range p.seats {
		w := p.read(i)
		if !w.Grants["quest:132"] || !w.Grants["quest:133"] || w.Flags[269] != 1 || w.Flags[271] != 1 ||
			!store.CompatibleStory(w) || !store.CompatibleStoryHero(w, p.seats[i].l.actor.Type, p.seats[i].l.actor.Level) {
			t.Fatal("commission save after restart")
		}
	}
}
