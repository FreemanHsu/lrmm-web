package combat

import (
	"cmp"
	"crypto/rand"
	"crypto/sha256"
	"fmt"
	stdmaps "maps"
	rng "math/rand/v2"
	"slices"
	"strings"

	"lrmm/internal/maps"
	"lrmm/internal/store"
	"lrmm/internal/tuning"
	"lrmm/internal/world"
)

const (
	Reach  = 5
	second = world.TickRate
)

type Player struct {
	Party, Admission, Mode string `json:"-"`
	PartyVersion           int64  `json:"-"`
	Team                   []Companion
	Solo                   string
	Members                []string // explicit group, with Solo as its range and retaliation anchor
	Hero                   store.Character
	Target                 string
	Rest                   bool
	Pursuing               bool // lead pet has a live, server-planned route
	Paused                 bool // transient position checkpoint, still online
}

type Outcome struct {
	Effects       []Effect `json:"-"`
	MaterialRolls []int    `json:"-"` // personal candidates, including misses
	// Server-only settlement fields. XP and Gold below are pre-split totals.
	Eligible         []string         `json:"-"`
	Party, Mode      string           `json:"-"`
	PartyVersion     int64            `json:"-"`
	Personal         map[string][]int `json:"-"`
	PetHP            map[string]int
	ID               string
	HP, MP, XP, Gold int
	Items            []int
	Kill             string
	Kind             int
	Cell             maps.Cell
	Message          string
	Stop, Dead       bool
}

type spawn struct {
	zone                      string
	layer                     int
	home                      maps.Cell
	kind                      int
	name                      string
	race, level, hp, xp, gold int
	drops                     []drop
}

type Monster struct {
	ID    string    `json:"id"`
	Name  string    `json:"name"`
	Kind  int       `json:"kind"`
	Cell  maps.Cell `json:"cell"`
	HP    int       `json:"hp"`
	MaxHP int       `json:"max_hp"`
	Level int       `json:"level"`
	State string    `json:"state"`

	Boss                                     bool `json:"boss,omitempty"`
	Stunned                                  bool `json:"stunned,omitempty"`
	Weakened                                 bool `json:"weakened,omitempty"`
	stunUntil, weakUntil, penalty, rootUntil int
	*spawn
	initiative        int
	victim, victimPet string
	nextMove, nextHit int
	pursuit           int
	waypoint          maps.Cell
	roaming           bool
	corpseUntil       int
}

type Arena struct {
	fights    map[string]*encounter
	atlas     *maps.Atlas
	rates     Rates
	tick      int
	prefix    string
	serial    int
	mobs      []Monster // isolated single-roster simulations
	zones     map[string][]Monster
	active    []string
	ready     map[string]int
	casts     map[string]cast
	cooldowns map[cooldownKey]int
	wards     map[wardKey]ward
	boosts    map[string]boost
	stream    rng.ChaCha8
	patrol    rng.ChaCha8
}

func New(atlas *maps.Atlas) *Arena { return NewWithRates(atlas, Standard) }

func NewWithRates(atlas *maps.Atlas, rates Rates) *Arena {
	var seed [32]byte
	rand.Read(seed[:])
	return newArena(atlas, rates, seed, rand.Text())
}

func newArena(atlas *maps.Atlas, rates Rates, seed [32]byte, prefix string) *Arena {
	a := emptyArena(atlas, rates, seed, prefix)
	a.zones = make(map[string][]Monster)
	all := fieldSpawns()
	sizes := make(map[string]int)
	for i := range all {
		sizes[all[i].zone]++
	}
	for zone, n := range sizes {
		a.zones[zone] = make([]Monster, 0, n)
	}
	for i := range all {
		s := &all[i]
		if !atlas.Valid(maps.Position{Map: s.zone, Cell: s.home, Layer: s.layer}) {
			panic("invalid published combat spawn: " + s.name)
		}
		a.zones[s.zone] = append(a.zones[s.zone], a.birth(s))
	}
	return a
}
func emptyArena(atlas *maps.Atlas, rates Rates, seed [32]byte, prefix string) *Arena {
	a := &Arena{atlas: atlas, rates: rates, prefix: prefix, stream: *rng.NewChaCha8(seed), ready: make(map[string]int)}
	a.fights = make(map[string]*encounter)
	// New patrol routes must not shift combat hit and drop rolls.
	a.patrol = *rng.NewChaCha8(sha256.Sum256(seed[:]))
	a.casts = make(map[string]cast)
	a.cooldowns = make(map[cooldownKey]int)
	a.wards = make(map[wardKey]ward)
	a.boosts = make(map[string]boost)
	return a
}

func (a *Arena) birth(s *spawn) Monster {
	a.serial++
	return Monster{Boss: IsBoss(s.zone, s.kind), ID: fmt.Sprintf("%s-%d", a.prefix, a.serial), Name: s.name, Kind: s.kind, Cell: s.home, HP: s.hp, MaxHP: s.hp, Level: s.level, State: "patrol", spawn: s, nextMove: a.tick + 3*second + a.serial%second}
}

// Clone also checkpoints randomness, cooldowns and the next instance number.
// Dormant zones are immutable until activate detaches their slices.
func (a *Arena) Clone() *Arena {
	b := *a
	b.mobs = slices.Clone(a.mobs)
	b.zones = stdmaps.Clone(a.zones)
	for _, z := range a.active {
		b.zones[z] = slices.Clone(a.zones[z])
	}
	b.fights = make(map[string]*encounter, len(a.fights))
	for id, f := range a.fights {
		b.fights[id] = &encounter{latest: stdmaps.Clone(f.latest), modes: stdmaps.Clone(f.modes)}
	}
	b.ready = stdmaps.Clone(a.ready)
	b.casts = stdmaps.Clone(a.casts)
	b.cooldowns = stdmaps.Clone(a.cooldowns)
	b.wards = stdmaps.Clone(a.wards)
	b.boosts = stdmaps.Clone(a.boosts)
	return &b
}

func (a *Arena) Visible(c store.Character) []Monster {
	out := []Monster{}
	for _, m := range a.zone(c.Map) {
		if m.corpseUntil > 0 && a.tick >= m.corpseUntil {
			continue
		}
		if m.zone == c.Map && distance(m.Cell, c.Cell) <= world.ViewRange {
			out = append(out, m)
		}
	}
	return out
}

func distance(p, q maps.Cell) int { return max(p[0]-q[0], q[0]-p[0], p[1]-q[1], q[1]-p[1]) }

func rayStep(from, to maps.Cell, i, n int) (step maps.Cell) {
	for j := range step {
		step[j] = (from[j]*(n-i) + to[j]*i + n/2) / n
	}
	return step
}

// Trace a grid ray through legal steps, including both shoulders of a
// diagonal. Exits are not walkable by mobs or valid projectile paths.
func (a *Arena) line(zone string, from, to maps.Cell) bool {
	n := distance(from, to)
	prev := from
	var buf [8]maps.Cell
	for i := 1; i <= n; i++ {
		next := rayStep(from, to, i, n)
		if _, gate := a.atlas.GateAt(zone, next); gate || !slices.Contains(a.atlas.AppendSteps(buf[:0], zone, prev), next) {
			return false
		}
		prev = next
	}
	return true
}

func (a *Arena) target(c store.Character, id string) *Monster {
	return a.inRange(c, id, Reach)
}

func (a *Arena) inRange(c store.Character, id string, reach int) *Monster {
	if c.Stats.HP <= 0 {
		return nil
	}
	group := a.zone(c.Map)
	for i := range group {
		m := &group[i]
		if m.ID == id && m.HP > 0 && c.Map == m.zone && distance(c.Cell, m.Cell) <= reach && a.line(m.zone, c.Cell, m.Cell) {
			return m
		}
	}
	return nil
}
func (a *Arena) CanStrike(c store.Character, id string, reach int) bool {
	return a.inRange(c, id, reach) != nil
}

// Follow only a live, reachable target inside the owner's command leash.
// Stop walking at the first clear firing cell, even for a mixed-range party.
func (a *Arena) Approach(owner store.Character, from maps.Cell, id string, kind int) (maps.Cell, bool) {
	m := a.inRange(owner, id, 12)
	if m == nil {
		return from, false
	}
	if distance(from, m.Cell) <= PetReach(kind) && a.line(owner.Map, from, m.Cell) {
		return from, true
	}
	return m.Cell, true
}

func (a *Arena) CanAttack(c store.Character, id string) bool { return a.target(c, id) != nil }

func (o *Outcome) say(text string) { o.Message = strings.TrimSpace(o.Message + " " + text) }

func describe(name string, damage int, critical bool) string {
	if damage == 0 {
		return name + "闪避"
	}
	if critical {
		return fmt.Sprintf("%s受到暴击 -%d", name, damage)
	}
	return fmt.Sprintf("%s -%d", name, damage)
}

// Step receives the full set of online heroes, one row per ID. Player
// swings precede retaliation. A lethal swing invalidates all later swings.
func (a *Arena) Step(players []Player) []Outcome {
	a.tick++
	a.activate(players)
	a.expire(players)
	for id, at := range a.ready {
		if at <= a.tick {
			delete(a.ready, id)
		}
	}
	players = slices.Clone(players)
	slices.SortFunc(players, func(x, y Player) int { return cmp.Compare(x.Hero.ID, y.Hero.ID) })
	random := rng.New(&a.stream)
	results := make([]Outcome, len(players))
	order := a.swingOrder(players)
	for seat := range players {
		i := seat
		if order != nil {
			i = order[seat]
		}
		p := players[i]
		c := p.Hero
		o := &results[i]
		*o = Outcome{ID: c.ID, HP: c.Stats.HP, MP: c.Stats.MP}
		if p.Paused {
			continue
		}
		var m *Monster
		pursuit := 7
		if x, casting := a.casts[c.ID]; casting {
			m = a.resolve(p, x, o, random.IntN)
			if m == nil {
				continue
			}
			p.Solo = x.petID
			pursuit = max(pursuit, x.reach)
		} else {
			if p.Target == "" {
				continue
			}
			reach := p.reach()
			pursuit = max(pursuit, reach)
			m = a.inRange(p.origin(), p.Target, reach)
			// Only an accepted solo/group order with an actual path can wait
			// for its lead pet. No free swing, credit, cooldown reset or
			// retaliation while closing the distance to a moving patrol.
			if m == nil && p.Pursuing && p.Solo != "" && p.Solo != HeroOnly {
				if _, ok := p.activePet(p.Solo); ok {
					if prey := a.inRange(p.Hero, p.Target, 12); prey != nil && p.present(prey) {
						continue
					}
				}
			}
			if m == nil || !p.present(m) {
				o.Stop = true
				o.say("目标无效或超出射程")
				continue
			}
			if !a.swings(p, m, o, random.IntN) {
				continue
			}
		}
		if m.HP == 0 {
			m.Stunned, m.Weakened = false, false
			m.State, m.victim, m.nextMove = "dead", "", a.rebirthAt(m, tuning.Current().RespawnSeconds)
			if a.zones != nil {
				m.corpseUntil = a.tick + corpseTicks
			}
			o.Kill, o.Kind, o.Cell, o.Stop = m.ID, m.Kind, m.Cell, true
			a.settle(m, p, players, o, random)
			o.say("击败" + m.Name)
		} else {
			a.alert(m, c.ID, p.Solo, pursuit)
		}
	}
	for m := range a.advancing() {
		a.advance(m, players, results, random)
	}
	out := results[:0]
	for i, p := range players {
		o := &results[i]
		if p.Paused {
			continue
		}
		if p.Rest && p.Target == "" && o.HP > 0 && o.Message == "" && a.tick%second == 0 && !a.engaged(p.Hero.ID) {
			o.HP = min(MaxHP(p.Hero), o.HP+10)
			o.MP = min(MaxMP(p.Hero), o.MP+5)
		}
		if o.Message != "" || o.HP != p.Hero.Stats.HP || o.MP != p.Hero.Stats.MP {
			out = append(out, *o)
		}
	}
	return out
}

func (a *Arena) alert(m *Monster, owner, pet string, pursuit int) {
	if m.victim != "" {
		return
	}
	if pet == HeroOnly {
		pet = ""
	}
	if _, ok := a.behavior(m); ok {
		pursuit = max(pursuit, chaseRadius)
	}
	m.roaming = false
	m.victimPet, m.pursuit = pet, pursuit
	m.victim, m.State, m.nextMove = owner, "alert", a.tick+second/2
	m.nextHit = max(m.nextHit, a.tick+second)
}

func (a *Arena) engaged(id string) bool {
	for m := range a.advancing() {
		if m.victim == id {
			return true
		}
	}
	return false
}

func (a *Arena) advance(m *Monster, players []Player, results []Outcome, random *rng.Rand) {
	if m.State == "dead" {
		if a.tick >= m.nextMove {
			*m = a.rebirth(*m)
		}
		return
	}
	rule, field := a.behavior(m)
	if m.victim == "" {
		if field && rule.Aggro && !m.Stunned && m.State == "patrol" && a.acquire(m, rule, players, results) {
			return
		}
		if m.Stunned || a.tick < m.rootUntil || a.tick < m.nextMove {
			return
		}
		if m.State == "return" && m.Cell != m.home {
			a.walk(m, m.home)
			return
		}
		if m.State == "return" {
			m.HP = m.MaxHP
			delete(a.fights, m.ID)
		}
		m.State = "patrol"
		if field {
			a.roam(m, rule.Aggro)
			return
		}
		m.nextMove = a.tick + 3*second
		if m.Cell != m.home {
			m.Cell = m.home
			return
		}
		options := a.atlas.Steps(m.zone, m.home)
		options = slices.DeleteFunc(options, func(c maps.Cell) bool { _, gate := a.atlas.GateAt(m.zone, c); return gate })
		if len(options) > 0 {
			m.Cell = options[rng.New(&a.patrol).IntN(len(options))]
		}
		return
	}
	i, ok := slices.BinarySearchFunc(players, m.victim, func(p Player, id string) int { return cmp.Compare(p.Hero.ID, id) })
	if ok && players[i].Paused {
		return
	}
	var c store.Character
	if ok {
		victim := players[i]
		victim.Solo = m.victimPet
		c = victim.origin()
		if hp, hit := results[i].PetHP[m.victimPet]; hit {
			c.Stats.HP = hp
		}
	}
	leash, reach, interval := 9, 2, 2*second
	if field {
		leash = 8 + m.pursuit
		reach = max(1, rule.Reach)
		interval = max(1, (rule.AttackMS*second+999)/1000)
	}
	if !ok || results[i].HP == 0 || c.Stats.HP == 0 || c.Map != m.zone || distance(c.Cell, m.home) > leash || distance(c.Cell, m.Cell) > m.pursuit {
		m.victim, m.State, m.nextMove = "", "return", a.tick+second/4
		return
	}
	if m.Stunned || a.tick < m.nextMove {
		return
	}
	o := &results[i]
	if distance(c.Cell, m.Cell) > reach || !a.line(m.zone, m.Cell, c.Cell) {
		if a.tick < m.rootUntil {
			return
		}
		m.State = "chase"
		a.walk(m, c.Cell)
		return
	}
	m.State = "attack"
	if a.tick < m.nextHit {
		return
	}
	m.nextHit = a.tick + interval
	if a.retaliate(m, players[i], o, random.IntN) {
		return
	}
	damage, crit := strike(enemy(m), hero(c), random.IntN)
	rolled := damage
	damage = min(o.HP, a.reduce(c.ID, "", damage))
	o.strike(Effect{SourceKind: "monster", Source: m.ID, TargetKind: "hero", Target: c.ID}, rolled, damage, o.HP, crit)
	o.HP = max(0, o.HP-damage)
	o.say(m.Name + "攻击，" + describeDefense("你", rolled, damage, crit))
	if o.HP == 0 {
		a.Interrupt(c.ID)
		delete(a.boosts, c.ID)
		for k := range a.wards {
			if k.owner == c.ID {
				delete(a.wards, k)
			}
		}
		o.Dead, o.Stop = true, true
		m.victim, m.State, m.nextMove = "", "return", a.tick+second/4
	}
}

func (a *Arena) walk(m *Monster, to maps.Cell) {
	m.nextMove = a.tick + second/4
	// Use the map's actual entry layer for the existing S2 path finder.
	motion := world.Motion{Pos: maps.Position{Map: m.zone, Cell: m.Cell, Layer: m.layer}}
	if motion.Move(a.atlas, to) == nil && motion.Moving {
		m.Cell = motion.Preview(1)[0]
	} else {
		m.victim, m.State = "", "return"
	}
}

// Each respawn rotates the first strike on that spawn. Keep the canonical
// roster sorted for eligibility, retaliation and deterministic receipt order.
// No rotation grants credit: only effective actions still earn a share.
func (a *Arena) rebirth(m Monster) Monster {
	n := a.birth(m.spawn)
	n.initiative = m.initiative + 1
	return n
}
func (a *Arena) swingOrder(players []Player) []int {
	if len(players) < 2 {
		return nil
	}
	var groups map[string][]int
	for i, p := range players {
		if p.Paused || p.Hero.Stats.HP <= 0 {
			continue
		}
		target := p.Target
		if x, ok := a.casts[p.Hero.ID]; ok {
			target = x.target
		}
		if target == "" {
			continue
		}
		if groups == nil {
			groups = make(map[string][]int)
		}
		groups[target] = append(groups[target], i)
	}
	if groups == nil {
		return nil
	}
	var order []int
	for m := range a.advancing() {
		seats := groups[m.ID]
		if len(seats) < 2 || m.initiative%len(seats) == 0 {
			continue
		}
		if order == nil {
			order = make([]int, len(players))
			for j := range order {
				order[j] = j
			}
		}
		for j, idx := range seats {
			order[idx] = seats[(j+m.initiative)%len(seats)]
		}
	}
	return order
}

// A companion cannot engage a guessed ID outside its owner's field of view.
func (a *Arena) InView(c store.Character, id string) bool {
	for _, m := range a.zone(c.Map) {
		if m.zone == c.Map && m.ID == id && m.HP > 0 && distance(m.Cell, c.Cell) <= world.ViewRange {
			return true
		}
	}
	return false
}
