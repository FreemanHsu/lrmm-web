package session

import (
	"context"
	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"log"
	stdmaps "maps"
	"reflect"
	"slices"
	"strconv"
	"strings"
	"time"

	"lrmm/internal/combat"
	"lrmm/internal/maps"
	"lrmm/internal/store"
	sim "lrmm/internal/world"
)

func (s *Service) Restore(ctx context.Context) error {
	live, err := s.db.Drops(ctx, s.now().UnixMilli())
	if err != nil {
		return err
	}
	for _, d := range live {
		s.drops[d.ID] = d
	}
	return nil
}

func (s *Service) Emergency() <-chan struct{} { return s.emergency }

func (s *Service) Operation(ctx context.Context, token, id string) Result {
	l, fail := s.lock(ctx, token)
	if l == nil {
		return fail
	}
	defer l.mu.Unlock()
	if !validID.MatchString(id) {
		return failure(422, "INVALID_REQUEST_ID")
	}
	op, err := s.db.Lookup(ctx, l.account, id)
	if err != nil {
		return databaseError(err)
	}
	if op == nil || op.Kind != "game" {
		return failure(404, "NOT_FOUND")
	}
	return response(*op, true)
}

func instance() string {
	var b [16]byte
	rand.Read(b[:])
	return hex.EncodeToString(b[:])
}

type visibleDrop struct {
	ID        string    `json:"id"`
	Kind      int       `json:"kind"`
	Qty       int       `json:"qty"`
	Cell      maps.Cell `json:"cell"`
	Mine      bool      `json:"mine"`
	Protected int64     `json:"protected"`
	Expires   int64     `json:"expires"`
	Name      string    `json:"name"`
	Locked    bool      `json:"locked"`
}

var itemNames = map[int]string{354: "声音的起源", 355: "声音的传播", 356: "声音的消失", 357: "恢复之叶", 5917: "银铃手套"}

func itemName(kind int) string {
	if name := itemNames[kind]; name != "" {
		return name
	}
	return fmt.Sprintf("物品 %d", kind)
}

func (l *lease) gameView() map[string]any {
	a, c := l.assets, l.actor
	type item struct {
		store.Item
		Name string `json:"name"`
	}
	bag := make([]item, 0, len(a.Bag))
	for _, v := range a.Bag {
		bag = append(bag, item{v, itemName(v.Kind)})
	}
	return map[string]any{"version": a.Version, "points": a.Points, "auto": a.Auto, "bag": bag, "grants": a.Grants,
		"target": l.target, "rest": l.resting, "message": l.message, "max_hp": combat.MaxHP(c), "max_mp": combat.MaxMP(c), "next_xp": combat.NextXP(c.Level)}
}

func (l *lease) observe(now int64) {
	s, c := l.service, l.actor
	monsters := s.arena.Visible(c)
	if monsters == nil {
		monsters = []combat.Monster{}
	}
	ground := []visibleDrop{}
	for _, d := range s.drops {
		if d.Expires <= now || !sim.Visible(position(c), maps.Position{Map: d.Map, Cell: d.Cell}) {
			continue
		}
		ground = append(ground, visibleDrop{d.ID, d.Kind, d.Qty, d.Cell, d.Owner == c.ID, d.Protected, d.Expires, itemName(d.Kind), d.Owner != c.ID && d.Protected > now})
	}
	slices.SortFunc(ground, func(a, b visibleDrop) int { return strings.Compare(a.ID, b.ID) })
	if !reflect.DeepEqual(l.monsters, monsters) || !reflect.DeepEqual(l.ground, ground) {
		l.monsters, l.ground = monsters, ground
		l.dirty = true
	}
}

func copyAssets(a store.Assets) store.Assets {
	a.Bag = slices.Clone(a.Bag)
	a.Grants = stdmaps.Clone(a.Grants)
	if a.Grants == nil {
		a.Grants = map[string]bool{}
	}
	return a
}

func stackLimit(kind int) int {
	if kind == 5917 {
		return 1
	}
	return 999
}

// Build a replacement slice first. Even a partially stackable drop stays
// on the ground intact if the remainder would overflow the bag.
func addItem(a *store.Assets, kind, qty int) bool {
	if qty <= 0 {
		return false
	}
	next := slices.Clone(a.Bag)
	var occupied [80]bool
	limit := stackLimit(kind)
	for i, v := range next {
		occupied[v.Slot] = true
		if v.Kind == kind && v.Qty < limit {
			n := min(limit-v.Qty, qty)
			next[i].Qty += n
			qty -= n
		}
	}
	for slot, used := range occupied {
		if qty == 0 {
			break
		}
		if used {
			continue
		}
		n := min(limit, qty)
		next = append(next, store.Item{ID: instance(), Kind: kind, Qty: n, Slot: slot})
		qty -= n
	}
	if qty != 0 {
		return false
	}
	a.Bag = next
	return true
}

func cash(c *store.Character, delta int) bool {
	balance, err := strconv.ParseUint(c.Gold, 10, 32)
	if err != nil || delta < -int(balance) || delta > 4294967295-int(balance) {
		return false
	}
	c.Gold = strconv.Itoa(int(balance) + delta)
	return true
}

// Reachability uses the same no-corner-cutting movement graph as walking.
func nearby(atlas *maps.Atlas, c store.Character, goal maps.Cell, n int) bool {
	if max(abs(c.Cell[0]-goal[0]), abs(c.Cell[1]-goal[1])) > n {
		return false
	}
	current := []maps.Cell{c.Cell}
	seen := map[maps.Cell]bool{c.Cell: true}
	for i := 0; i < n; i++ {
		if seen[goal] {
			return true
		}
		var next []maps.Cell
		for _, v := range current {
			for _, w := range atlas.Steps(c.Map, v) {
				if !seen[w] {
					seen[w] = true
					next = append(next, w)
				}
			}
		}
		current = next
	}
	return seen[goal]
}
func abs(x int) int {
	if x < 0 {
		return -x
	}
	return x
}

func (s *Service) pickup(ch *store.Change, id string, automatic bool) string {
	d, ok := s.drops[id]
	if !ok || d.Expires <= ch.Now || d.Map != ch.Hero.Map {
		return "DROP_GONE"
	}
	if d.Owner != ch.Hero.ID && (automatic || d.Protected > ch.Now) {
		return "PROTECTED"
	}
	if !nearby(s.atlas, ch.Hero, d.Cell, 5) {
		return "TOO_FAR"
	}
	if !addItem(&ch.Assets, d.Kind, d.Qty) {
		return "FULL"
	}
	ch.Pickup = id
	ch.Op.Result = fmt.Sprintf("拾取 %s ×%d", itemName(d.Kind), d.Qty)
	return ""
}

func (l *lease) change(now int64, reason string) store.Change {
	return store.Change{Account: l.account, Epoch: l.state.Epoch, Hero: l.actor, Assets: copyAssets(l.assets), Reason: reason, Now: now,
		Op: store.Operation{Kind: "game", CharacterID: l.actor.ID, Slot: l.actor.Slot, Version: l.assets.Version + 1, SelectionID: l.state.SelectionID}}
}

func (l *lease) game(ctx context.Context, r Request) Result {
	s := l.service
	if !validID.MatchString(r.RequestID) {
		return failure(422, "INVALID_REQUEST_ID")
	}
	hash := digest("/api/game", r)
	old, err := s.db.Lookup(ctx, l.account, r.RequestID)
	if err != nil {
		return databaseError(err)
	}
	if old != nil {
		if old.Digest != hash {
			return failure(409, "ID_CONFLICT")
		}
		return response(*old, true)
	}
	if !l.state.Ready || l.detached(s.now()) {
		return failure(409, "INVALID_PHASE")
	}
	if r.Epoch != l.state.Epoch {
		return failure(409, "STALE_SESSION")
	}
	if r.EntryGeneration != l.state.EntryGeneration {
		return failure(409, "STALE_ENTRY")
	}
	if r.Version <= 0 || r.Version > l.state.Version {
		return failure(409, "STALE_VERSION")
	}
	if r.AssetVersion == nil || *r.AssetVersion != l.assets.Version {
		return failure(409, "STALE_ASSETS")
	}
	s.gameMu.Lock()
	defer s.gameMu.Unlock()
	ch := l.change(s.now().UnixMilli(), r.Action)
	ch.Op.RequestID, ch.Op.Digest = r.RequestID, hash
	target, rest := l.target, l.resting
	switch r.Action {
	case "attack":
		if !s.arena.CanAttack(ch.Hero, r.Target) {
			return failure(409, "INVALID_TARGET")
		}
		target, rest = r.Target, false
		ch.Op.Result = "开始普通攻击"
	case "stop":
		target, rest = "", false
		ch.Op.Result = "停止攻击"
	case "rest":
		target, rest = "", !rest
		ch.Op.Result = "结束休息"
		if rest {
			ch.Op.Result = "开始休息"
		}
	case "grant":
		if r.Target != "gold" {
			return failure(422, "INVALID_TARGET")
		}
		if ch.Assets.Grants["gold"] {
			return failure(409, "ALREADY_CLAIMED")
		}
		if !cash(&ch.Hero, 1000) {
			return failure(409, "FULL")
		}
		ch.Assets.Grants["gold"] = true
		ch.Op.Result = "领取新手补给 1000 GP"
	case "auto":
		ch.Assets.Auto = !ch.Assets.Auto
		ch.Op.Result = "自动拾取已关闭"
		if ch.Assets.Auto {
			ch.Op.Result = "自动拾取已开启"
		}
	case "pickup":
		if code := s.pickup(&ch, r.Target, false); code != "" {
			return failure(409, code)
		}
	case "stat":
		stats := &ch.Hero.Stats
		v := map[string]*int{"str": &stats.Str, "dex": &stats.Dex, "aim": &stats.Aim, "luck": &stats.Luck}[r.Target]
		if v == nil || r.Amount != 1 {
			return failure(422, "INVALID_TARGET")
		}
		if ch.Assets.Points < 1 {
			return failure(409, "NO_POINTS")
		}
		*v++
		ch.Assets.Points--
		ch.Op.Result = "属性提升 1 点"
	default:
		return failure(422, "INVALID_ACTION")
	}
	if err := s.commit([]store.Change{ch}); err != nil {
		return databaseError(err)
	}
	l.target, l.resting = target, rest
	if rest || target != "" {
		l.motion.Stop()
	}
	l.acceptGame(ch)
	l.observe(ch.Now)
	l.project("world", r.RequestID)
	return response(ch.Op, false)
}

// Persist before publishing. On an ambiguous COMMIT the lease row lock forms
// a barrier. A receipt for the first writer proves the entire batch committed.
func (s *Service) commit(batch []store.Change) error {
	ctx, cancel := context.WithTimeout(context.Background(), 4*time.Second)
	defer cancel()
	err := s.db.CommitGame(ctx, batch)
	if err == nil || store.Code(err) != "" {
		return err
	}
	first := batch[0]
	ctx2, done := context.WithTimeout(context.Background(), 3*time.Second)
	defer done()
	now := s.now()
	if s.db.Renew(ctx2, first.Account, first.Epoch, now, now.Add(s.ttl)) == nil {
		receipt, e := s.db.Lookup(ctx2, first.Account, first.Op.RequestID)
		if e == nil {
			if receipt != nil && receipt.Digest == first.Op.Digest {
				return nil
			}
			return err
		}
	}
	select {
	case <-s.emergency:
	default:
		close(s.emergency)
	}
	return err
}

func (l *lease) acceptGame(ch store.Change) {
	s := l.service
	for _, d := range ch.Spawn {
		s.drops[d.ID] = d
	}
	delete(s.drops, ch.Pickup)
	if position(l.actor) != position(ch.Hero) {
		l.motion.Pos = position(ch.Hero)
		l.motion.Stop()
		l.target, l.resting = "", false
		l.state.EntryGeneration++
		l.peers = map[string]publicActor{}
	}
	l.actor, l.assets = ch.Hero, ch.Assets
	l.assets.Version++
	l.savedRevision = l.actor.PositionRevision
	l.savedAt = s.now()
	l.state.Receipts = append([]store.Operation{ch.Op}, l.state.Receipts[:min(31, len(l.state.Receipts))]...)
	l.message = ch.Op.Result
	l.dirty = true
}

// Process damage, rewards and the first eligible owned drop together. Only
// publish a new arena after the entire set of durable player changes commits.
func (s *Service) battle(active []*lease, now int64) {
	s.gameMu.Lock()
	defer s.gameMu.Unlock()
	if len(active) == 0 {
		// No player changes to roll back, but aggro and respawn timers still run.
		s.arena.Step(nil)
		return
	}
	for id, d := range s.drops {
		if now >= d.Expires {
			delete(s.drops, id)
		}
	}
	players := make([]combat.Player, 0, len(active))
	for _, l := range active {
		players = append(players, combat.Player{Hero: l.actor, Target: l.target, Rest: l.resting, Paused: l.pending != nil})
	}
	candidate := s.arena.Clone()
	hits := map[string]combat.Outcome{}
	for _, o := range candidate.Step(players) {
		hits[o.ID] = o
	}
	var batch []store.Change
	var owners []*lease
	for _, l := range active {
		if l.pending != nil {
			continue
		}
		c := l.actor
		o, changed := hits[c.ID]
		if !changed && (!l.assets.Auto || len(s.drops) == 0) {
			continue
		}
		ch := l.change(now, "combat")
		if changed {
			ch.Op.Result = o.Message
			ch.Hero.Stats.HP, ch.Hero.Stats.MP = o.HP, o.MP
			if o.Kill != "" {
				ch.Kill = o.Kill
				ch.Assets.Points += combat.Gain(&ch.Hero, o.XP)
				if !cash(&ch.Hero, o.Gold) {
					ch.Op.Result = "金币已达上限，本次仅获经验和掉落"
				}
				for _, kind := range o.Items {
					ch.Spawn = append(ch.Spawn, store.Drop{ID: instance(), Kind: kind, Qty: 1, Owner: c.ID,
						Map: c.Map, Cell: o.Cell, Protected: now + 15000, Expires: now + 120000})
				}
			}
			if o.Dead {
				ch.Hero = at(ch.Hero, maps.Position{Map: "057", Cell: maps.Cell{91, 110}, Layer: 254})
				ch.Hero.Stats.HP = combat.MaxHP(ch.Hero)
				ch.Hero.Stats.MP = combat.MaxMP(ch.Hero)
				ch.Op.Result += " · 已在马吉利塔复活，保留全部资产"
			}
			if ch.Op.Result == "" {
				ch.Op.Result = "休息恢复"
			}
		}
		if ch.Assets.Auto && !o.Dead {
			for _, d := range l.ground {
				if d.Mine && s.pickup(&ch, d.ID, true) == "" {
					if !changed {
						ch.Reason = "auto_pickup"
					} else {
						ch.Op.Result = o.Message + " " + ch.Op.Result
					}
					break
				}
			}
		}
		if !changed && ch.Pickup == "" {
			continue
		}
		ch.Op.RequestID = "tick-" + instance()
		raw, _ := json.Marshal(ch)
		sum := sha256.Sum256(raw)
		ch.Op.Digest = hex.EncodeToString(sum[:])
		batch = append(batch, ch)
		owners = append(owners, l)
	}
	if len(batch) > 0 {
		if err := s.commit(batch); err != nil {
			log.Printf("combat step rolled back (%s)", store.Code(err))
			return
		}
		for i, ch := range batch {
			l := owners[i]
			if hits[l.actor.ID].Stop {
				l.target = ""
			}
			l.acceptGame(ch)
		}
	}
	s.arena = candidate
	for _, l := range active {
		l.observe(now)
	}
}
