package session

import (
	"cmp"
	"context"
	"slices"
	"strconv"

	"lrmm/internal/maps"
	"lrmm/internal/store"
	sim "lrmm/internal/world"
)

// An entry is advertised only while subscribed. Snapshot the sender's visible
// audience without acquiring any other lease or performing IO under service.mu.
type presence struct {
	ID   string `json:"id"`
	Name string `json:"name"`
	pos  maps.Position
}

func (l *lease) listPresence() {
	l.service.mu.Lock()
	defer l.service.mu.Unlock()
	l.listed = presence{}
	if l.state.Ready && len(l.streams) > 0 {
		l.listed = presence{l.actor.ID, l.actor.Name, position(l.actor)}
	}
}

func (l *lease) contacts() ([]presence, map[string]bool) {
	near := []presence{}
	online := map[string]bool{}
	s := l.service
	s.mu.Lock()
	for _, other := range s.leases {
		p := other.listed
		if p.ID == "" || other == l {
			continue
		}
		online[p.ID] = true
		if sim.Visible(position(l.actor), p.pos) {
			near = append(near, p)
		}
	}
	s.mu.Unlock()
	slices.SortFunc(near, func(a, b presence) int { return cmp.Compare(a.ID, b.ID) })
	return near, online
}

type socialPage struct {
	store.SocialView
	Self   string     `json:"self"`
	Nearby []presence `json:"nearby"`
	Team   bool       `json:"team"`
	Guild  bool       `json:"guild"`
}

func (l *lease) social(ctx context.Context, path string, r Request) Result {
	if !l.state.Ready || len(l.streams) == 0 {
		return failure(409, "INVALID_PHASE")
	}
	if r.Epoch != l.state.Epoch {
		return failure(409, "STALE_SESSION")
	}
	if r.EntryGeneration != l.state.EntryGeneration {
		return failure(409, "STALE_ENTRY")
	}
	s, actor := l.service, l.actor.ID
	now := s.now()
	near, online := l.contacts()
	if path == "/api/social/view" {
		var before int64
		if r.Before != "" {
			n, err := strconv.ParseInt(r.Before, 10, 64)
			if err != nil || n <= 0 || strconv.FormatInt(n, 10) != r.Before {
				return failure(422, "INVALID_REQUEST")
			}
			before = n
		}
		v, err := s.db.SocialRead(ctx, actor, "", "", before, now)
		if err != nil {
			return databaseError(err)
		}
		for i, f := range v.Friends {
			v.Friends[i].Online = online[f.ID]
		}
		return Result{200, socialPage{SocialView: v, Self: l.actor.Name, Nearby: near}}
	}
	cmd := store.SocialCommand{RequestID: r.RequestID, Action: r.Action, Target: r.Target, Channel: r.Channel, Text: r.Text}
	var audience []string
	if r.Channel == "nearby" {
		audience = append(audience, actor)
		for _, p := range near {
			audience = append(audience, p.ID)
		}
	}
	if err := s.db.SocialWrite(ctx, actor, cmd, audience, now); err != nil {
		switch store.Code(err) {
		case "RATE_LIMITED":
			return failure(429, "RATE_LIMITED")
		case "SOCIAL_DENIED":
			return failure(403, "SOCIAL_DENIED")
		case "INVALID_REQUEST":
			return failure(422, "INVALID_REQUEST")
		}
		return databaseError(err)
	}
	return Result{200, map[string]string{"request_id": r.RequestID}}
}
