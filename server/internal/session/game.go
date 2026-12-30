package session

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"fmt"
	"log"
	stdmaps "maps"
	"reflect"
	"slices"
	"strconv"
	"strings"
	"time"

	"lrmm/internal/combat"
	"lrmm/internal/economy"
	"lrmm/internal/growth"
	"lrmm/internal/maps"
	"lrmm/internal/pets"
	"lrmm/internal/quests"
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
	Rare      bool      `json:"rare,omitempty"`
}

// This marker affects presentation only. Personal cores never enter a party roll.
func rareDrop(kind int) bool {
	if kind > coreBase {
		return kind == coreBase+195
	}
	_, rare := economy.DropPolicy(kind)
	return rare
}

func (l *lease) gameView() map[string]any {
	a, c := l.visibleGear(l.assets), l.actor
	type item struct {
		store.Item
		Name string `json:"name"`
	}
	bag := make([]item, 0, len(a.Bag))
	for _, v := range a.Bag {
		bag = append(bag, item{v, economy.Name(v.Kind)})
	}
	// Walking updates Near in place. Never publish the lease-owned pointer.
	var contact any
	var current npcContact
	if l.contact != nil {
		current = *l.contact
		contact = current
	}
	return map[string]any{
		"contact": contact, "contact_seq": l.contactSeq, "home": maps.Home(a.Home),
		"skills": l.skills, "quests": quests.View(l.service.atlas, c, a), "story": l.storyView(),
		"pets":    pets.ViewAt(l.service.atlas, c, a, current.townService()),
		"economy": economy.ViewAt(l.service.atlas, c, a, l.service.now().UnixMilli(), current.Target, current.Branch, current.Revision),
		"weapon":  a.Gear["weapon"].Kind, "armor": a.Gear["armor"].Kind,
		"passage": passageAt(l.service.atlas, c),
		"version": a.Version, "points": a.Points, "auto": a.Auto, "bag": bag, "grants": a.Grants,
		"solo": l.solo, "members": l.members, "target": l.target, "rest": l.resting, "message": l.message, "max_hp": combat.MaxHP(c), "max_mp": combat.MaxMP(c), "next_xp": combat.NextXP(c.Level)}
}

func (l *lease) observe(now int64) {
	s, c := l.service, l.actor
	if l.edition != s.edition {
		l.edition = s.edition
		l.dirty = true
	}
	// Send one fresh clock projection even in quiet zones without a shop.
	if l.contact != nil && now >= l.contact.Expires {
		l.clearContact()
	}
	// Expiration and the strict same-kind medicine interval are absolute.
	// An idle player receives exactly one fresh projection at each boundary.
	if !l.dirty && supplyChanged(l.assets, l.projectedAt, now) {
		l.dirty = true
	}
	// Issue fresh quotes before even an idle visitor’s last catalog expires.
	if now-l.projectedAt >= 60000 && (economy.HasShop(c.Map) || l.contact != nil && l.contact.Branch != "") {
		l.dirty = true
	}
	if l.dirty || l.skills == nil || now-l.skillTime >= 500 {
		skills := s.arena.Skills(c, l.assets)
		if !l.dirty && !reflect.DeepEqual(l.skills, skills) {
			l.dirty = true
		}
		l.skills = skills
		l.skillTime = now
	}
	monsters := s.arena.Visible(c)
	if monsters == nil {
		monsters = []combat.Monster{}
	}
	ground := []visibleDrop{}
	for _, d := range s.drops {
		if d.Expires <= now || !sim.Visible(position(c), maps.Position{Map: d.Map, Cell: d.Cell}) {
			continue
		}
		ground = append(ground, visibleDrop{d.ID, d.Kind, d.Qty, d.Cell, d.Owner == c.ID, d.Protected, d.Expires, dropName(d.Kind), d.Owner != c.ID && d.Protected > now, rareDrop(d.Kind)})
	}
	slices.SortFunc(ground, func(a, b visibleDrop) int { return strings.Compare(a.ID, b.ID) })
	if l.dirty || !slices.EqualFunc(l.monsters, monsters, combat.SameVisible) || !slices.Equal(l.ground, ground) {
		l.monsters, l.ground = monsters, ground
		l.dirty = true
	}
}

func supplyChanged(a store.Assets, since, now int64) bool {
	for _, at := range a.MedicineReady {
		if since < at && at <= now {
			return true
		}
	}
	for _, items := range [][]store.Item{a.Bag, a.Vault} {
		for i := range items {
			if at := items[i].ExpiresAt; at > 0 && since < at && at <= now {
				return true
			}
		}
	}
	return false
}

func copyAssets(a store.Assets) store.Assets {
	a.Quests = stdmaps.Clone(a.Quests)
	a.Skills = stdmaps.Clone(a.Skills)
	a.Flags = stdmaps.Clone(a.Flags)
	a.Pets = slices.Clone(a.Pets)
	a.Pity = stdmaps.Clone(a.Pity)
	a.ClonePetBook()
	pets.Discover(&a)
	a.MaterialMiss = stdmaps.Clone(a.MaterialMiss)
	a.MedicineReady = stdmaps.Clone(a.MedicineReady)
	a.Bag = slices.Clone(a.Bag)
	a.Vault = slices.Clone(a.Vault)
	a.Gear = stdmaps.Clone(a.Gear)
	a.Grants = stdmaps.Clone(a.Grants)
	if a.Grants == nil {
		a.Grants = map[string]bool{}
	}
	return a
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
	steps := 1
	if automatic {
		steps = 5
	}
	if !nearby(s.atlas, ch.Hero, d.Cell, steps) {
		return "TOO_FAR"
	}
	if !needsMaterial(ch.Assets, d.Kind) {
		return "MATERIAL_LIMIT"
	}
	// The travel ring is reusable, takes a whole slot and cannot be sold.
	// Leave extra rings on the ground for manual pickup or another hunter.
	if automatic && d.Kind == 170 {
		ring := func(x store.Item) bool { return x.Kind == d.Kind }
		if slices.ContainsFunc(ch.Assets.Bag, ring) || slices.ContainsFunc(ch.Assets.Vault, ring) {
			return "RING_HELD"
		}
	}
	if d.Kind == store.PassKind {
		if store.HasValidPass(ch.Assets, ch.Now) {
			return "PASS_HELD"
		}
		if d.Qty != 1 || !economy.AddPass(&ch.Assets, ch.Now) {
			return "FULL"
		}
	} else if d.Kind > coreBase {
		if d.Qty != 1 || !pets.PickupCore(&ch.Assets, d.Kind-coreBase) {
			return "POCKET_FULL"
		}
	} else if store.SharedMaterial(d.Kind) && d.Protected == d.Expires {
		// Full-lifetime protection is durable in both ground and settlement
		// tables. Only these fallback units are bound, never ordinary rolls.
		if !materialOutstanding(ch.Assets, d.Kind) {
			return "MATERIAL_LIMIT"
		}
		if !economy.AddBound(&ch.Assets, d.Kind, d.Qty) {
			return "FULL"
		}
	} else if !economy.Add(&ch.Assets, d.Kind, d.Qty) {
		return "FULL"
	}
	if ch.Assets.MaterialMiss[d.Kind] != 0 && !materialOutstanding(ch.Assets, d.Kind) {
		clearMaterialMiss(&ch.Assets, d.Kind)
	}
	ch.Pickup = id
	ch.Op.Result = fmt.Sprintf("拾取 %s ×%d", dropName(d.Kind), d.Qty)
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
	if code := l.checkService(r); code != "" {
		return failure(409, code)
	}
	ch := l.change(s.now().UnixMilli(), r.Action)
	switch r.Action {
	case "pet_team", "pet_pocket", "pet_vault", "pet_unequip":
		l.stageWear(&ch)
	}
	ch.Op.RequestID, ch.Op.Digest = r.RequestID, hash
	target, rest, solo := l.target, l.resting, l.solo
	var cast *combat.Arena
	if r.Mode != "" {
		if r.Mode != "auto" || (r.Action != "cast" && r.Action != "use") {
			return failure(422, "INVALID_REQUEST")
		}
		if r.Action == "use" {
			if len(l.streams) == 0 || l.resting || l.pending != nil || (l.solo != "" && l.solo != combat.HeroOnly) || l.target == "" || !s.arena.CanAttack(ch.Hero, l.target) {
				return failure(409, "INVALID_STATE")
			}
			if code := autoPotion(ch, r.Target, l.autoPotionAt); code != "" {
				return failure(409, code)
			}
		}
	}
	switch r.Action {
	case "set_home", "journey":
		if code := townAction(s.atlas, &ch, r); code != "" {
			return failure(409, code)
		}
	case "passage":
		if code := passage(s.atlas, &ch, r); code != "" {
			return failure(409, code)
		}
	case "travel":
		if code := travel(s.atlas, &ch, r); code != "" {
			return failure(409, code)
		}
	case "learn":
		if code := combat.Learn(&ch, r.Key); code != "" {
			return failure(409, code)
		}
	case "cast":
		cast = s.arena.Clone()
		if code := l.castSpell(cast, &ch, r); code != "" {
			return failure(409, code)
		}
		if r.Mode != "auto" {
			if solo != "" {
				target = ""
			}
			rest, solo = false, ""
		}
	case "quest_start", "quest_finish":
		if r.NPC != "" {
			if code := l.applyStory(&ch, r); code != "" {
				return failure(409, code)
			}
		} else if code := quests.Apply(s.atlas, &ch, r.Action, r.Target); code != "" {
			return failure(409, code)
		}
	case "quest_step":
		if code := l.applyStory(&ch, r); code != "" {
			return failure(409, code)
		}
	case "group_attack":
		origin, ok := l.groupOrigin(r.Members)
		if !ok || !s.arena.InView(ch.Hero, r.Target) || !s.arena.CanStrike(origin, r.Target, l.attackReach(r.Members[0])) {
			return failure(409, "INVALID_TARGET")
		}
		target, solo, rest = r.Target, r.Members[0], false
		ch.Op.Result = "编组攻击"
	case "pet_attack":
		m := l.pet(r.Target)
		if m == nil {
			return failure(409, "INVALID_TARGET")
		}
		pet := ch.Hero
		pet.Cell = m.Pos.Cell
		if !s.arena.InView(ch.Hero, r.Other) || !s.arena.CanStrike(pet, r.Other, l.attackReach(r.Target)) {
			return failure(409, "INVALID_TARGET")
		}
		target, solo, rest = r.Other, r.Target, false
		ch.Op.Result = "宠物独立攻击"
	case "pet_follow":
		if l.pet(r.Target) == nil {
			return failure(409, "INVALID_TARGET")
		}
		if l.petInAttack(r.Target) {
			target, solo = "", ""
		}
		ch.Op.Result = "宠物跟随"
	case "attack", "hero_attack":
		solo = ""
		if !s.arena.CanAttack(ch.Hero, r.Target) {
			return failure(409, "INVALID_TARGET")
		}
		target, rest = r.Target, false
		ch.Op.Result = "开始普通攻击"
		if r.Action == "hero_attack" {
			solo = combat.HeroOnly
			ch.Op.Result = "主人独立攻击"
		}
	case "stop":
		solo = ""
		target, rest = "", false
		ch.Op.Result = "停止攻击"
	case "rest":
		solo = ""
		target, rest = "", !rest
		ch.Op.Result = "结束休息"
		if rest {
			ch.Op.Result = "开始休息"
		}
	case "grant":
		if r.Target != "gold" {
			if code := l.economy(&ch, r); code != "" {
				return failure(409, code)
			}
			break
		}
		if ch.Assets.Grants["gold"] {
			return failure(409, "ALREADY_CLAIMED")
		}
		if !cash(&ch.Hero, 1000) {
			return failure(409, "FULL")
		}
		ch.Assets.BoundGold += 1000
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
		if strings.HasPrefix(r.Action, "pet_") {
			if code := l.petCommand(&ch, r); code != "" {
				return failure(409, code)
			}
		} else if code := l.economy(&ch, r); code != "" {
			return failure(409, code)
		}
	}
	interrupt := r.Action == "stop" || r.Action == "rest" || r.Action == "pet_attack" || r.Action == "hero_attack" || r.Action == "group_attack" || position(ch.Hero) != position(l.actor)
	var interrupted bool
	var casting combat.Effect
	if interrupt {
		casting, _ = s.arena.Casting(l.actor.ID)
		cast = s.arena.Clone()
		if interrupted = cast.Interrupt(l.actor.ID); interrupted {
			ch.Op.Result += " · 施法中断，消耗与冷却保留"
		}
	}
	if err := s.commit([]store.Change{ch}); err != nil {
		return databaseError(err)
	}
	if cast != nil {
		s.arena = cast
		if !interrupt {
			l.motion.Stop()
		}
	}
	if r.Action == "use" && r.Mode == "auto" {
		l.autoPotionAt = ch.Now + 1200
	}
	if solo != l.solo || target == "" || r.Action == "pet_attack" || r.Action == "hero_attack" {
		l.members = nil
	}
	if r.Action == "group_attack" {
		l.members = slices.Clone(r.Members)
		l.holdPets()
	}
	l.target, l.resting, l.solo = target, rest, solo
	if r.Action == "pet_follow" || r.Action == "pet_attack" {
		m := l.trails[r.Target]
		m.Stop()
		m.alone = r.Action == "pet_attack"
	}
	if r.Action == "attack" || r.Action == "stop" || r.Action == "rest" {
		l.leash()
	}
	if r.Action == "hero_attack" {
		l.holdPets()
	}
	if rest || target != "" {
		l.motion.Stop()
	}
	l.actionEffects(r, casting, interrupted)
	l.acceptGame(ch)
	l.observe(ch.Now)
	kind := "world"
	if l.state.EntryGeneration != r.EntryGeneration {
		kind = "snapshot"
	}
	l.project(kind, r.RequestID)
	return response(ch.Op, false)
}

// Persist before publishing. On an ambiguous COMMIT the lease row lock forms
// a barrier. A receipt for the first writer proves the entire batch committed.
func (s *Service) commit(batch []store.Change) error {
	defer s.metrics.saved(time.Now(), false)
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
	for id := range ch.PetWear {
		delete(l.wear, id)
	}
	l.settlementEffects(ch)
	if ch.Reason == "revival" || ch.Reason == "set_home" || position(l.actor) != position(ch.Hero) || ch.Hero.Stats.HP <= 0 ||
		ch.Story != nil && ch.Story.Site != "story:140:320" {
		l.clearContact()
	}
	l.endTrade()
	s := l.service
	for _, r := range ch.Settlements {
		for _, d := range r.Drops {
			s.drops[d.ID] = d
		}
	}
	for _, d := range ch.Spawn {
		s.drops[d.ID] = d
	}
	delete(s.drops, ch.Pickup)
	if position(l.actor) != position(ch.Hero) {
		l.motion.Pos = position(ch.Hero)
		l.motion.Stop()
		l.target, l.resting, l.solo, l.members = "", false, "", nil
		l.trails = nil
		l.state.EntryGeneration++
		l.peers = map[string]publicActor{}
	}
	l.actor, l.assets = ch.Hero, ch.Assets
	l.assets.Version++
	l.resetTeam()
	l.savedRevision = l.actor.PositionRevision
	l.savedAt = s.now()
	l.state.Receipts = append([]store.Operation{ch.Op}, l.state.Receipts[:min(31, len(l.state.Receipts))]...)
	if ch.Reason != "pet_wear" || ch.Op.Result != "" {
		l.message = ch.Op.Result
	}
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
		p := l.combatant()
		p.Paused = p.Paused || len(l.streams) == 0
		players = append(players, p)
	}
	s.partyMu.Lock()
	s.updateParties(s.now())
	for i, p := range players {
		if p.Paused {
			continue
		}
		id := p.Hero.ID
		group, keys := s.parties.Scope(id)
		if group != "" {
			view := s.parties.View(id)
			players[i].Party, players[i].Admission = group, keys[id]
			players[i].Mode, players[i].PartyVersion = view.Mode, view.Version
		}
	}
	for id := range s.rotations {
		if !s.parties.Exists(id) {
			delete(s.rotations, id)
		}
	}
	s.partyMu.Unlock()
	candidate := s.arena.Clone()
	hits := map[string]combat.Outcome{}
	outcomes := candidate.Step(players)
	shares, rotations := s.payouts(active, outcomes)
	for _, o := range outcomes {
		hits[o.ID] = o
	}
	var batch []store.Change
	var owners []*lease
	for _, l := range active {
		if l.pending != nil || len(l.streams) == 0 {
			continue
		}
		c := l.actor
		wearDue := l.tickGlasses(now)
		o, changed := hits[c.ID]
		if !changed && len(shares[c.ID]) > 0 {
			o.HP, o.MP = c.Stats.HP, c.Stats.MP
			changed = true
		}
		if !changed && !wearDue && (!l.assets.Auto || len(s.drops) == 0) {
			continue
		}
		ch := l.change(now, "combat")
		if changed {
			ch.Op.Result = o.Message
			ch.Hero.Stats.HP, ch.Hero.Stats.MP = o.HP, o.MP
			for i, p := range ch.Assets.Pets {
				if hp, ok := o.PetHP[p.ID]; ok {
					ch.Assets.Pets[i].HP = growth.Restore(p.HP, p.MaxHP, pets.Effective(p, c.Level).MaxHP, hp)
				}
			}
			for _, award := range shares[c.ID] {
				s.applyShare(&ch, l.solo, award, l.members...)
			}
			if o.Dead {
				recoverHero(&ch)
			}
			if ch.Op.Result == "" {
				ch.Op.Result = "休息恢复"
			}
		}
		if ch.Assets.Auto && !o.Dead {
			for _, d := range l.ground {
				prior := ch.Op.Result
				if d.Mine && s.pickup(&ch, d.ID, true) == "" {
					if !changed {
						ch.Reason = "auto_pickup"
					} else {
						ch.Op.Result = prior + " " + ch.Op.Result
					}
					break
				}
			}
		}
		if !changed && ch.Pickup == "" {
			if !wearDue {
				continue
			}
			ch.Reason = "pet_wear"
		}
		l.stageWear(&ch)
		sealTick(&ch)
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
			o := hits[l.actor.ID]
			l.effects = append(l.effects, o.Effects...)
			if o.Stop {
				l.effects = append(l.effects, personal("stop", l.actor.ID, 0))
				l.solo, l.members = "", nil
				l.target = ""
			}
			l.acceptGame(ch)
		}
	}
	for id, r := range rotations {
		s.rotations[id] = r
	}
	s.arena = candidate
	for _, l := range active {
		l.observe(now)
	}
}

func (l *lease) economy(ch *store.Change, r Request) string {
	if r.Action == "use" && r.Other != "" {
		return "INVALID_TARGET"
	}
	slot := -1
	if r.Slot != nil {
		slot = *r.Slot
	}
	cmd := economy.Command{Action: r.Action, Target: r.Target, NPC: r.NPC, Quote: r.Quote, Price: r.Price, ContactRevision: r.ContactRevision,
		Amount: r.Amount, Slot: slot, Confirm: r.Confirm, Lines: r.Lines}
	if r.Action == "expire_item" {
		cmd.NPC = l.townServiceFor(r)
	}
	return economy.ApplyWithRoll(l.service.atlas, ch, cmd, l.service.roll)
}

func recoverHero(ch *store.Change) {
	gold, _ := strconv.Atoi(ch.Hero.Gold)
	ch.Reason = "revival"
	ch.ReviveFee = store.RecoveryCost(gold)
	// An invalid wallet also fails the durable fee and balance checks.
	economy.Spend(ch, ch.ReviveFee)
	home := maps.Home(ch.Assets.Home)
	ch.Hero = at(ch.Hero, home)
	ch.Hero.Stats.HP = combat.MaxHP(ch.Hero)
	ch.Hero.Stats.MP = combat.MaxMP(ch.Hero)
	ch.Op.Result += fmt.Sprintf(" · 已在%s复活，支付 %d GP，经验、物品与宠物保留", maps.HomeName(home.Map), ch.ReviveFee)
}

func autoPotion(ch store.Change, target string, ready int64) string {
	if ch.Now < ready {
		return "ITEM_COOLDOWN"
	}
	hp := ch.Hero.Stats.HP
	if hp <= 0 || hp*5 >= combat.MaxHP(ch.Hero)*2 {
		return "INVALID_STATE"
	}
	kind, best := 0, 8344
	for _, x := range ch.Assets.Bag {
		if x.Qty < 1 {
			continue
		}
		if x.Kind == 4338 {
			best = 4338
		}
		if x.ID == target {
			kind = x.Kind
		}
	}
	if kind != best {
		return "INVALID_TARGET"
	}
	return ""
}

// An optional request keeps all 310 recipes out of the 20 Hz event stream.
// Nothing in a returned projection grants authority to change the inventory.
func (s *Service) Workshop(ctx context.Context, token string) Result {
	l, err := s.lock(ctx, token)
	if l == nil {
		return err
	}
	defer l.mu.Unlock()
	if !l.state.Ready || l.timer == nil || l.pending != nil || l.uncertain != "" || l.actor.Stats.HP <= 0 {
		return failure(409, "INVALID_STATE")
	}
	if l.contact == nil {
		return failure(409, "NPC_REQUIRED")
	}
	target, revision := l.contact.Target, l.contact.Revision
	if code := l.requireContact(target, "workshop", revision); code != "" {
		return failure(409, code)
	}
	page := economy.WorkshopAt(s.atlas, l.actor, l.assets, s.now().UnixMilli(), target, revision)
	if page == nil {
		return failure(409, "NPC_REQUIRED")
	}
	return Result{200, page}
}
