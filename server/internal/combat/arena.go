package combat

import (
	"cmp"
	"crypto/rand"
	"fmt"
	stdmaps "maps"
	rng "math/rand/v2"
	"slices"
	"strings"

	"lrmm/internal/maps"
	"lrmm/internal/store"
	"lrmm/internal/world"
)

//go:generate python3 -B publish.py --write

const (
	Reach  = 5
	second = world.TickRate
)

type Player struct {
	Team   []Companion
	Solo   string
	Hero   store.Character
	Target string
	Rest   bool
	Paused bool // transient position checkpoint, still online
}

type Outcome struct {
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

	*spawn
	victim, victimPet string
	nextMove, nextHit int
}

type Arena struct {
	atlas  *maps.Atlas
	rates  Rates
	tick   int
	prefix string
	serial int
	mobs   []Monster
	ready  map[string]int
	stream rng.ChaCha8
}

func New(atlas *maps.Atlas) *Arena { return NewWithRates(atlas, Standard) }

func NewWithRates(atlas *maps.Atlas, rates Rates) *Arena {
	var seed [32]byte
	rand.Read(seed[:])
	return newArena(atlas, rates, seed, rand.Text())
}

func newArena(atlas *maps.Atlas, rates Rates, seed [32]byte, prefix string) *Arena {
	a := &Arena{atlas: atlas, rates: rates, prefix: prefix, stream: *rng.NewChaCha8(seed), ready: make(map[string]int)}
	for i := range spawns {
		s := &spawns[i]
		if !atlas.Valid(maps.Position{Map: s.zone, Cell: s.home, Layer: s.layer}) {
			panic("invalid published combat spawn: " + s.name)
		}
		a.mobs = append(a.mobs, a.birth(s))
	}
	return a
}

func (a *Arena) birth(s *spawn) Monster {
	a.serial++
	return Monster{ID: fmt.Sprintf("%s-%d", a.prefix, a.serial), Name: s.name, Kind: s.kind, Cell: s.home, HP: s.hp, MaxHP: s.hp, Level: s.level, State: "patrol", spawn: s, nextMove: a.tick + 3*second + a.serial%second}
}

// Clone also checkpoints randomness, cooldowns and the next instance number.
// Only the immutable atlas and published species definitions are shared.
func (a *Arena) Clone() *Arena {
	b := *a
	b.mobs = slices.Clone(a.mobs)
	b.ready = stdmaps.Clone(a.ready)
	return &b
}

func (a *Arena) Visible(c store.Character) []Monster {
	out := []Monster{}
	for _, m := range a.mobs {
		if m.zone == c.Map && distance(m.Cell, c.Cell) <= world.ViewRange {
			out = append(out, m)
		}
	}
	return out
}

func distance(p, q maps.Cell) int { return max(p[0]-q[0], q[0]-p[0], p[1]-q[1], q[1]-p[1]) }

// Trace a grid ray through legal steps, including both shoulders of a
// diagonal. Exits are not walkable by mobs or valid projectile paths.
func (a *Arena) line(zone string, from, to maps.Cell) bool {
	n := distance(from, to)
	prev := from
	var buf [8]maps.Cell
	for i := 1; i <= n; i++ {
		var next maps.Cell
		for j := range next {
			next[j] = (from[j]*(n-i) + to[j]*i + n/2) / n
		}
		if _, gate := a.atlas.GateAt(zone, next); gate || !slices.Contains(a.atlas.AppendSteps(buf[:0], zone, prev), next) {
			return false
		}
		prev = next
	}
	return true
}

func (a *Arena) target(c store.Character, id string) *Monster {
	if c.Stats.HP <= 0 {
		return nil
	}
	for i := range a.mobs {
		m := &a.mobs[i]
		if m.ID == id && m.HP > 0 && c.Map == m.zone && distance(c.Cell, m.Cell) <= Reach && a.line(m.zone, c.Cell, m.Cell) {
			return m
		}
	}
	return nil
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
	for id, at := range a.ready {
		if at <= a.tick {
			delete(a.ready, id)
		}
	}
	players = slices.Clone(players)
	slices.SortFunc(players, func(x, y Player) int { return cmp.Compare(x.Hero.ID, y.Hero.ID) })
	random := rng.New(&a.stream)
	results := make([]Outcome, len(players))
	for i, p := range players {
		c := p.Hero
		o := &results[i]
		*o = Outcome{ID: c.ID, HP: c.Stats.HP, MP: c.Stats.MP}
		if p.Paused || p.Target == "" {
			continue
		}
		m := a.target(p.origin(), p.Target)
		if m == nil || p.Rest {
			o.Stop = true
			o.say("目标无效或超出射程")
			continue
		}
		if !a.swings(p, m, o, random.IntN) {
			continue
		}
		if m.HP == 0 {
			m.State, m.victim, m.nextMove = "dead", "", a.tick+5*second
			o.Kill, o.Kind, o.Cell, o.Stop = m.ID, m.Kind, m.Cell, true
			o.XP, o.Gold = m.xp*a.rates.Experience, m.gold*a.rates.Gold
			// The first 003 route otherwise reached level 2 in 47.24 s.
			if c.Level == 1 && m.zone == "003" {
				o.XP = min(o.XP, 2)
			}
			o.Items = loot(m.drops, a.rates, random)
			o.say(fmt.Sprintf("击败%s，获得 %d 经验、%d GP", m.Name, o.XP, o.Gold))
		} else if m.victim == "" {
			m.victimPet = p.Solo
			m.victim, m.State, m.nextMove = c.ID, "alert", a.tick+second/2
			m.nextHit = max(m.nextHit, a.tick+second)
		}
	}
	for i := range a.mobs {
		a.advance(&a.mobs[i], players, results, random)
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

func (a *Arena) engaged(id string) bool {
	for i := range a.mobs {
		if a.mobs[i].victim == id {
			return true
		}
	}
	return false
}

func (a *Arena) advance(m *Monster, players []Player, results []Outcome, random *rng.Rand) {
	if m.State == "dead" {
		if a.tick >= m.nextMove {
			*m = a.birth(m.spawn)
		}
		return
	}
	if m.victim == "" {
		if a.tick < m.nextMove {
			return
		}
		if m.State == "return" && m.Cell != m.home {
			a.walk(m, m.home)
			return
		}
		if m.State == "return" {
			m.HP = m.MaxHP
		}
		m.State = "patrol"
		m.nextMove = a.tick + 3*second
		if m.Cell != m.home {
			m.Cell = m.home
			return
		}
		options := a.atlas.Steps(m.zone, m.home)
		options = slices.DeleteFunc(options, func(c maps.Cell) bool { _, gate := a.atlas.GateAt(m.zone, c); return gate })
		if len(options) > 0 {
			m.Cell = options[random.IntN(len(options))]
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
	if !ok || results[i].HP == 0 || c.Stats.HP == 0 || c.Map != m.zone || distance(c.Cell, m.home) > 9 || distance(c.Cell, m.Cell) > 7 {
		m.victim, m.State, m.nextMove = "", "return", a.tick+second/4
		return
	}
	if a.tick < m.nextMove {
		return
	}
	o := &results[i]
	if distance(c.Cell, m.Cell) > 2 || !a.line(m.zone, m.Cell, c.Cell) {
		m.State = "chase"
		a.walk(m, c.Cell)
		return
	}
	m.State = "attack"
	if a.tick < m.nextHit {
		return
	}
	m.nextHit = a.tick + 2*second
	if retaliate(m, players[i], o, random.IntN) {
		return
	}
	damage, crit := strike(enemy(m), hero(c), random.IntN)
	o.HP = max(0, o.HP-damage)
	o.say(m.Name + "攻击，" + describe("你", damage, crit))
	if o.HP == 0 {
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
