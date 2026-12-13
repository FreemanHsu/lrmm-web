// Package party maintains session-scoped rosters. The session service owns
// synchronization and calls Update before commands or authorization checks.
package party

import (
	"cmp"
	"crypto/rand"
	"maps"
	"slices"
	"time"
)

const (
	Capacity      = 6
	Reservation   = 120 * time.Second
	InvitationTTL = 60 * time.Second
)

type Player struct {
	ID    string `json:"id"`
	Name  string `json:"name"`
	Map   string `json:"map"`
	Cell  [2]int `json:"cell"`
	Level int    `json:"level"`
	HP    int    `json:"hp"`
	MaxHP int    `json:"max_hp"`
	MP    int    `json:"mp"`
	MaxMP int    `json:"max_mp"`
}

type Member struct {
	Player
	Online bool  `json:"online"`
	Until  int64 `json:"until"`
}

type Invitation struct {
	ID         string `json:"id"`
	Group      string `json:"group"`
	From       string `json:"from"`
	FromName   string `json:"from_name"`
	Target     string `json:"target"`
	TargetName string `json:"target_name"`
	Expires    int64  `json:"expires"`
}

type View struct {
	Self     string       `json:"self"`
	ID       string       `json:"id"`
	Leader   string       `json:"leader"`
	Version  int64        `json:"version"`
	Mode     string       `json:"mode"`
	Members  []Member     `json:"members"`
	Incoming []Invitation `json:"incoming"`
	Outgoing []Invitation `json:"outgoing"`
}

type Command struct {
	Action  string `json:"action"`
	Target  string `json:"target"`
	Key     string `json:"key"`
	Mode    string `json:"mode"`
	Version int64  `json:"version"`
}

type seat struct {
	id, name, nonce string
	until           time.Time
}

type roster struct {
	id, leader, mode string
	version          int64
	seats            []seat // admission order, also used to resolve succession
}

type Engine struct {
	online   map[string]Player
	byMember map[string]*roster
	groups   map[string]*roster
	invites  map[string]Invitation
}

func New() *Engine {
	return &Engine{byMember: map[string]*roster{}, groups: map[string]*roster{}, invites: map[string]Invitation{}}
}

// Update expires seats before recognizing reconnects. An arrival exactly
// at the deadline cannot revive a previous membership or chat scope.
func (e *Engine) Update(present map[string]Player, now time.Time) {
	e.online = maps.Clone(present)
	for _, r := range e.groups {
		remaining := r.seats[:0]
		for _, s := range r.seats {
			if !s.until.IsZero() && !now.Before(s.until) {
				delete(e.byMember, s.id)
				r.version++
				continue
			}
			if p, ok := e.online[s.id]; ok {
				s.name = p.Name
				if !s.until.IsZero() {
					s.until = time.Time{}
					r.version++
				}
			} else if s.until.IsZero() {
				s.until = now.Add(Reservation)
				r.version++
			}
			remaining = append(remaining, s)
		}
		r.seats = remaining
		if e.byMember[r.leader] != r {
			e.succeed(r)
		}
	}
	e.expireInvites(now)
}

func (e *Engine) expireInvites(now time.Time) {
	for key, v := range e.invites {
		if v.Expires <= now.UnixMilli() {
			delete(e.invites, key)
		}
	}
}

func (e *Engine) admit(r *roster, id string) {
	// Joining any roster consumes all competing invitations, including
	// those from a different party the player might switch to later.
	for key, v := range e.invites {
		if v.Target == id {
			delete(e.invites, key)
		}
	}
	r.seats = append(r.seats, seat{id: id, name: e.online[id].Name, nonce: rand.Text()})
	e.byMember[id] = r
	r.version++
}

func (e *Engine) setLeader(r *roster, id string) {
	for key, v := range e.invites {
		if v.Group == r.id {
			delete(e.invites, key)
		}
	}
	r.leader = id
}

func (e *Engine) succeed(r *roster) {
	var next string
	for _, s := range r.seats {
		if next == "" {
			next = s.id
		}
		if s.until.IsZero() {
			next = s.id
			break
		}
	}
	e.setLeader(r, next)
	if next == "" {
		delete(e.groups, r.id)
	}
}

func (e *Engine) depart(r *roster, id string) {
	delete(e.byMember, id)
	r.seats = slices.DeleteFunc(r.seats, func(s seat) bool { return s.id == id })
	r.version++
	if r.leader == id {
		e.succeed(r)
	}
}

// Scope returns a detached copy of the current admission nonces. A
// reserved member retains its membership, but cannot initiate a read or
// write while absent. Nonces are never included in the public view.
func (e *Engine) Scope(actor string) (group string, membership map[string]string) {
	r := e.byMember[actor]
	if _, ok := e.online[actor]; !ok || r == nil {
		return "", nil
	}
	membership = make(map[string]string, len(r.seats))
	for _, s := range r.seats {
		membership[s.id] = s.nonce
	}
	return r.id, membership
}

func (e *Engine) View(actor string) View {
	v := View{Self: actor, Members: []Member{}, Incoming: []Invitation{}, Outgoing: []Invitation{}}
	if _, ok := e.online[actor]; !ok {
		return v
	}
	if r := e.byMember[actor]; r != nil {
		v.ID, v.Leader, v.Mode, v.Version = r.id, r.leader, r.mode, r.version
		for _, s := range r.seats {
			p, online := e.online[s.id]
			p.ID = s.id
			m := Member{Player: p, Online: online}
			if !online {
				m.Name = s.name
				m.Until = s.until.UnixMilli()
			}
			v.Members = append(v.Members, m)
		}
	}
	for _, inv := range e.invites {
		if inv.Target == actor {
			v.Incoming = append(v.Incoming, inv)
		}
		if inv.From == actor {
			v.Outgoing = append(v.Outgoing, inv)
		}
	}
	order := func(a, b Invitation) int {
		if n := cmp.Compare(a.Expires, b.Expires); n != 0 {
			return n
		}
		return cmp.Compare(a.ID, b.ID)
	}
	slices.SortFunc(v.Incoming, order)
	slices.SortFunc(v.Outgoing, order)
	return v
}

// Exists includes groups that currently have only reserved seats.
func (e *Engine) Exists(id string) bool { return e.groups[id] != nil }
