package session

import (
	"cmp"
	"context"
	"errors"
	"log"
	"log/slog"
	stdmaps "maps"
	"slices"
	"time"

	"lrmm/internal/combat"
	"lrmm/internal/maps"
	"lrmm/internal/store"
	sim "lrmm/internal/world"
)

const checkpointInterval = 2 * time.Second
const disconnectGrace = 5 * time.Second

func position(c store.Character) maps.Position {
	return maps.Position{Map: c.Map, Cell: c.Cell, Layer: c.EntryLayer}
}

// Whitelist projection for a different account. Never embed a Character here.
type publicActor struct {
	actorFacts
	Pets    []publicPet `json:"pets"`
	Preview []maps.Cell `json:"preview"`
}
type actorFacts struct {
	Weapon   int       `json:"weapon"`
	Armor    int       `json:"armor"`
	HP       int       `json:"hp"`
	MaxHP    int       `json:"max_hp"`
	TargetID string    `json:"target_id"`
	ID       string    `json:"id"`
	Name     string    `json:"name"`
	Type     int       `json:"type"`
	Head     int       `json:"head"`
	Level    int       `json:"level"`
	Cell     maps.Cell `json:"cell"`

	Moving    bool `json:"moving"`
	Direction int  `json:"direction"`
}

func (l *lease) public() publicActor {
	c, m := l.actor, l.motion
	target := l.target
	if l.solo != "" && l.solo != combat.HeroOnly {
		target = ""
	}
	return publicActor{actorFacts{l.assets.Gear["weapon"].Kind, l.assets.Gear["armor"].Kind, c.Stats.HP, combat.MaxHP(c), target, c.ID, c.Name, c.Type, c.Head, c.Level, c.Cell, m.Moving, m.Direction}, l.publicPets(), m.Preview(4)}
}

// The base projection and route never change after publication. Only copy
// the pet slice when this observer cannot see all of the owner's pets.
func (v publicActor) forViewer(pos maps.Position, owner *lease) publicActor {
	var hidden uint
	for i, p := range v.Pets {
		m := owner.trails[p.ID]
		if m == nil || !sim.Visible(pos, m.Pos) {
			hidden |= 1 << i
		}
	}
	if hidden != 0 {
		kept := make([]publicPet, 0, len(v.Pets))
		for i, p := range v.Pets {
			if hidden&(1<<i) == 0 {
				kept = append(kept, p)
			}
		}
		v.Pets = kept
	}
	return v
}

func sameActor(a, b publicActor) bool {
	return a.actorFacts == b.actorFacts && slices.Equal(a.Pets, b.Pets) && slices.Equal(a.Preview, b.Preview)
}

func (l *lease) project(kind, req string) {
	c, m := l.actor, l.motion
	l.state.Characters = slices.Clone(l.state.Characters)
	for i, v := range l.state.Characters {
		if v.ID == c.ID {
			l.state.Characters[i] = c
		}
	}
	l.listPresence()
	l.projectedAt = l.service.now().UnixMilli()
	l.state.World = map[string]any{
		"game": l.gameView(), "monsters": l.monsters, "drops": l.ground,
		"map": c.Map, "player": c, "clock": map[string]int64{"server_tick": l.projectedAt},
		"entities": l.peers, "pets": l.companions(position(c)), "maps": l.service.atlas.Zones(), "travel": l.travelView(), "transfers": l.service.transfers[c.Map], "exits": l.service.atlas.Gates(c.Map),
		"motion": map[string]any{"input_seq": l.inputSeq, "direction": m.Direction, "moving": m.Moving,
			"target": m.Target, "destination": m.Destination, "preview": m.Preview(4)},
	}
	l.state.Latest = []map[string]any{{"slot": 0, "cell": c.Cell, "target": m.Target}}
	l.dirty = false
	l.publish(kind, req)
}

// Input ordering is independent of presentation events. Movement never
// extends a lease on its own. The authenticated stream maintains its TTL.
func (s *Service) move(token string, r Request) Result {
	s.mu.Lock()
	l := s.leases[token]
	s.mu.Unlock()
	if l == nil {
		return failure(401, "SESSION_EXPIRED")
	}
	l.mu.Lock()
	defer l.mu.Unlock()
	if l.timer == nil || !s.now().Before(l.expires) {
		return failure(401, "SESSION_EXPIRED")
	}
	if l.uncertain != "" || !l.resolvePosition() {
		return failure(503, "STORAGE_UNAVAILABLE")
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
	if r.InputSeq <= l.inputSeq || r.InputSeq > 9007199254740991 {
		return failure(409, "STALE_INPUT")
	}
	var err error
	petsOnly := r.Action == "pet_move" || r.Action == "pet_group_move"
	switch {
	case r.Action == "group_move" && r.X != nil && r.Y != nil && r.Destination == "" && r.Target == "":
		if _, ok := l.groupOrigin(r.Members); !ok || r.Members[0] != combat.HeroOnly {
			return failure(422, "INVALID_INPUT")
		}
		err = l.motion.Move(s.atlas, maps.Cell{*r.X, *r.Y})
	case len(r.Members) > 0 && r.Action != "pet_group_move":
		return failure(422, "INVALID_INPUT")
	case r.Action == "pet_group_move" && r.X != nil && r.Y != nil && r.Destination == "" && r.Target == "":
		err = l.directPets(r.Members, maps.Cell{*r.X, *r.Y})
	case r.Action == "pet_move" && r.X != nil && r.Y != nil && r.Destination == "":
		err = l.directPets([]string{r.Target}, maps.Cell{*r.X, *r.Y})
	case (r.Action == "move" || r.Action == "hero_move" && r.Target == "") && r.X != nil && r.Y != nil && r.Destination == "":
		err = l.motion.Move(s.atlas, maps.Cell{*r.X, *r.Y})
	case r.Action == "navigate" && r.X == nil && r.Y == nil && len(r.Destination) == 3:
		err = l.motion.Navigate(s.atlas, r.Destination)
	case r.Action == "stop" && r.X == nil && r.Y == nil && r.Destination == "":
		l.motion.Stop()
	default:
		return failure(422, "INVALID_INPUT")
	}
	// Even a rejected click supersedes older in-flight input, but it does
	// not cancel the previously accepted path.
	l.inputSeq = r.InputSeq
	l.dirty = true
	if errors.Is(err, sim.ErrBlocked) {
		return failure(422, "BLOCKED")
	}
	if err != nil {
		return failure(422, "NO_ROUTE")
	}
	if !petsOnly && (l.motion.Moving || r.Action == "stop") {
		l.interrupt()
	}
	if !petsOnly && l.motion.Moving {
		if r.Action == "group_move" {
			l.holdPets()
			for _, id := range r.Members[1:] {
				l.trails[id].alone = false
			}
		} else if r.Action == "hero_move" {
			l.holdPets()
		} else {
			l.leash()
		}
		l.solo, l.members = "", nil
		l.resting = false
		l.target = ""
	}
	return Result{200, map[string]any{"input_seq": l.inputSeq}}
}

// StartWorld runs one fixed-step simulation. A delayed tick slows the world
// instead of granting unbounded catch-up credit.
func (s *Service) StartWorld() {
	s.mu.Lock()
	defer s.mu.Unlock()
	if s.closed || s.stop != nil {
		return
	}
	s.stop = make(chan struct{})
	s.stopped = make(chan struct{})
	go func() {
		defer close(s.stopped)
		ticker := time.NewTicker(time.Second / sim.TickRate)
		defer ticker.Stop()
		for {
			select {
			case <-s.stop:
				return
			case <-ticker.C:
				began := time.Now()
				s.step()
				elapsed := time.Since(began)
				late := elapsed > time.Second/sim.TickRate
				s.metrics.step(elapsed, late)
				if late {
					slog.Warn("world step overrun", "ms", elapsed.Milliseconds())
				}
			}
		}
	}()
}

func (l *lease) detached(now time.Time) bool {
	return !l.detachedAt.IsZero() && now.Sub(l.detachedAt) >= disconnectGrace
}

func (s *Service) step() {
	s.multi.Lock()
	defer s.multi.Unlock()
	s.mu.Lock()
	list := make([]*lease, 0, len(s.leases))
	for _, l := range s.leases {
		list = append(list, l)
	}
	s.mu.Unlock()
	// Match the trade command lock order. Never take registry -> lease.
	slices.SortFunc(list, func(a, b *lease) int { return cmp.Compare(a.account, b.account) })
	now := s.now()
	active := list[:0]
	for _, l := range list {
		l.mu.Lock()
		if l.timer == nil || !now.Before(l.expires) {
			l.revoke()
			l.mu.Unlock()
			continue
		}
		if !l.state.Ready || l.uncertain != "" {
			l.mu.Unlock()
			continue
		}
		if l.detached(now) {
			l.interrupt()
			l.leash()
			if l.target != "" || l.resting {
				l.resting = false
				l.target = ""
				l.dirty = true
			}
			if l.pending != nil {
				l.finish(false)
			}
			if l.motion.Moving {
				l.motion.Stop()
				l.dirty = true
			}
			if l.pending == nil && l.actor.PositionRevision != l.savedRevision {
				l.queue(l.motion)
			}
			if l.pending == nil && len(l.wear) > 0 {
				if err := l.saveWear(); err != nil {
					log.Printf("gear checkpoint rolled back (%s)", store.Code(err))
				}
			}
			l.syncPeers(map[string]publicActor{})
			l.mu.Unlock()
			continue
		}
		l.advance(now)
		l.follow()
		active = append(active, l)
	}
	s.battle(active, now.UnixMilli())
	views := make([]publicActor, len(active))
	zones := make(map[string][]int)
	for i, l := range active {
		views[i] = l.public()
		zones[l.actor.Map] = append(zones[l.actor.Map], i)
	}
	for _, l := range active {
		group := zones[l.actor.Map]
		if !l.dirty && l.samePeers(group, active, views) {
			continue
		}
		peers := make(map[string]publicActor, len(l.peers))
		for _, i := range group {
			other := active[i]
			if l != other && sim.Visible(l.motion.Pos, other.motion.Pos) {
				peers[other.actor.ID] = views[i].forViewer(l.motion.Pos, other)
			}
		}
		l.syncPeers(peers)
	}
	s.metrics.sample(active)
	for _, l := range active {
		l.mu.Unlock()
	}
}

// Most idle ticks need no new peer map. Compare the observer-specific
// roster, including pet visibility, before allocating a replacement.
func (l *lease) samePeers(group []int, active []*lease, views []publicActor) bool {
	count := 0
	for _, i := range group {
		other := active[i]
		if l == other || !sim.Visible(l.motion.Pos, other.motion.Pos) {
			continue
		}
		prior, ok := l.peers[other.actor.ID]
		if !ok || !sameActor(prior, views[i].forViewer(l.motion.Pos, other)) {
			return false
		}
		count++
	}
	return count == len(l.peers)
}

func (l *lease) syncPeers(peers map[string]publicActor) {
	if !l.dirty && stdmaps.EqualFunc(l.peers, peers, sameActor) {
		return
	}
	l.peers = peers
	if l.state.World["map"] != l.actor.Map {
		l.project("snapshot", "")
		return
	}
	if l.dirty {
		l.project("world", "")
		return
	}
	// All local changes mark the lease dirty. For a peer-only event reuse
	// this owner's immutable private snapshot. Do not renew projectedAt:
	// observe uses that timestamp to refresh expiring shop quotes.
	next := stdmaps.Clone(l.state.World)
	next["entities"] = peers
	next["clock"] = map[string]int64{"server_tick": l.service.now().UnixMilli()}
	l.state.World = next
	l.publish("world", "")
}

func (l *lease) advance(now time.Time) {
	if l.pending != nil && !l.finish(false) {
		return
	}
	next := l.motion
	if next.Step(l.service.atlas) {
		if next.Pos.Map != l.actor.Map {
			l.queue(next)
			return
		}
		l.acceptMotion(next)
	} else {
		l.motion = next
	}
	if l.actor.PositionRevision != l.savedRevision && now.Sub(l.savedAt) >= checkpointInterval {
		l.queue(l.motion)
	}
}

func (l *lease) acceptMotion(m sim.Motion) {
	if position(l.actor) != m.Pos {
		l.endTrade()
	}
	l.actor = at(l.actor, m.Pos)
	l.refreshContact()
	l.motion = m
	l.dirty = true
}

func at(c store.Character, p maps.Position) store.Character {
	if position(c) != p {
		c.Map, c.Cell, c.EntryLayer = p.Map, p.Cell, p.Layer
		c.PositionRevision++
	}
	return c
}

// Waiting for a slow checkpoint must not hold other players' locks. Freeze
// only the submitting actor until the same revision has been acknowledged.
// The worker never reads mutable session state or publishes a projection.
type checkpoint struct {
	motion sim.Motion
	done   chan error
}

func (l *lease) queue(m sim.Motion) {
	if l.pending != nil {
		panic("overlapping position writes")
	}
	done := make(chan error, 1)
	l.pending = &checkpoint{m, done}
	db, account, epoch, c := l.service.db, l.account, l.state.Epoch, at(l.actor, m.Pos)
	go func() {
		ctx, cancel := context.WithTimeout(context.Background(), time.Second)
		defer cancel()
		start := time.Now()
		err := db.Checkpoint(ctx, account, epoch, c)
		l.service.metrics.saved(start, true)
		done <- err
	}()
}

func (l *lease) finish(wait bool) bool {
	p := l.pending
	var err error
	if wait {
		err = <-p.done
	} else {
		select {
		case err = <-p.done:
		default:
			return false
		}
	}
	l.pending = nil
	if err != nil {
		log.Print("position checkpoint unconfirmed; freezing movement")
		l.queue(p.motion)
		return false
	}
	if p.motion.Pos.Map != l.actor.Map {
		l.interrupt()
		l.state.EntryGeneration++
		l.solo, l.members = "", nil
		l.target = ""
		l.resting = false
		l.monsters = nil
		l.ground = nil
		l.acceptMotion(p.motion)
		l.resetTeam()
	}
	l.savedAt = l.service.now()
	l.savedRevision = l.actor.PositionRevision
	return true
}

func (l *lease) flush() {
	if l.pending == nil && l.actor.PositionRevision != l.savedRevision {
		l.queue(l.motion)
	}
	if l.pending != nil && !l.finish(true) {
		log.Print("shutdown with unconfirmed position checkpoint")
		return
	}
	if err := l.saveWear(); err != nil {
		log.Printf("shutdown with unconfirmed gear checkpoint (%s)", store.Code(err))
	}
}

// Called under the actor's lease lock before serving an HTTP action.
func (l *lease) resolvePosition() bool {
	if l.pending == nil {
		return true
	}
	if !l.finish(true) {
		return false
	}
	if l.actor.Map != l.state.World["map"] {
		l.syncPeers(map[string]publicActor{})
	}
	return true
}
