package session

import (
	"cmp"
	"context"
	"slices"
	"strconv"

	"lrmm/internal/combat"
	"lrmm/internal/maps"
	"lrmm/internal/party"
	"lrmm/internal/store"
	sim "lrmm/internal/world"
)

// An entry is advertised only while subscribed. Snapshot the sender's visible
// audience without acquiring any other lease or performing IO under service.mu.
type presence struct {
	ID     string `json:"id"`
	Name   string `json:"name"`
	pos    maps.Position
	player party.Player
}

func (l *lease) listPresence() {
	l.service.mu.Lock()
	defer l.service.mu.Unlock()
	l.listed = presence{}
	if l.state.Ready && len(l.streams) > 0 {
		c := l.actor
		l.listed = presence{c.ID, c.Name, position(c), party.Player{ID: c.ID, Name: c.Name, Map: c.Map, Cell: c.Cell, Level: c.Level, HP: c.Stats.HP, MP: c.Stats.MP, MaxHP: combat.MaxHP(c), MaxMP: combat.MaxMP(c)}}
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
	Organization store.GuildView `json:"guild_view"`
	GuildScope   string          `json:"guild_scope"`
	Trade        trading         `json:"trade"`
	store.SocialView
	Party     party.View `json:"party"`
	TeamScope string     `json:"team_scope"`
	Self      string     `json:"self"`
	Nearby    []presence `json:"nearby"`
	Team      bool       `json:"team"`
	Guild     bool       `json:"guild"`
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
	if path == "/api/party" {
		return l.partyCommand(ctx, r)
	}
	s, actor := l.service, l.actor.ID
	now := s.now()
	if path == "/api/guild" {
		s.guildMu.Lock()
		defer s.guildMu.Unlock()
		cmd := store.GuildCommand{RequestID: r.RequestID, Action: r.Action, Key: r.Key, Target: r.Target, TargetName: r.TargetName, Title: r.Title, Text: r.Text, Version: r.GuildVersion}
		if err := s.db.GuildWrite(ctx, actor, cmd, now); err != nil {
			if store.Code(err) == "GUILD_DENIED" {
				return failure(403, "GUILD_DENIED")
			}
			return databaseError(err)
		}
		return Result{200, map[string]string{"request_id": r.RequestID}}
	}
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
		s.partyMu.Lock()
		s.updateParties(now)
		_, keys := s.parties.Scope(actor)
		s.partyMu.Unlock()
		s.guildMu.RLock()
		defer s.guildMu.RUnlock()
		org, err := s.db.GuildRead(ctx, actor)
		if err != nil {
			return databaseError(err)
		}
		var membership string
		if org.Guild != nil {
			group, access, err := s.db.GuildScope(ctx, actor)
			if err != nil {
				return databaseError(err)
			}
			if org.Current != group || access[actor] == "" {
				return failure(409, "STALE_GUILD")
			}
			membership = access[actor]
			for i, m := range org.Guild.Members {
				org.Guild.Members[i].Online = m.ID == actor || online[m.ID]
			}
		}
		v, err := s.db.SocialRead(ctx, actor, keys[actor], membership, before, now)
		if err != nil {
			return databaseError(err)
		}
		trade, err := l.tradePage(ctx)
		if err != nil {
			return databaseError(err)
		}
		for i, f := range v.Friends {
			v.Friends[i].Online = online[f.ID]
		}
		s.partyMu.Lock()
		defer s.partyMu.Unlock()
		s.updateParties(s.now())
		group, current := s.parties.Scope(actor)
		if keys[actor] != current[actor] {
			return failure(409, "PARTY_STALE")
		}
		return Result{200, socialPage{Organization: org, GuildScope: scopeLabel(membership), Guild: org.Current != "", Trade: trade, SocialView: v, Self: l.actor.Name, Nearby: near, Party: s.parties.View(actor), Team: group != "", TeamScope: scopeLabel(current[actor])}}
	}
	cmd := store.SocialCommand{RequestID: r.RequestID, Action: r.Action, Target: r.Target, Channel: r.Channel, Text: r.Text}
	var audience []string
	if r.Channel == "guild" {
		s.guildMu.RLock()
		defer s.guildMu.RUnlock()
		var err error
		cmd.Group, cmd.Membership, err = s.db.GuildScope(ctx, actor)
		if err != nil {
			return databaseError(err)
		}
		if cmd.Group == "" || scopeLabel(cmd.Membership[actor]) != r.Scope {
			return failure(403, "SOCIAL_DENIED")
		}
		for id := range cmd.Membership {
			audience = append(audience, id)
		}
	}
	if r.Channel == "team" {
		s.partyMu.Lock()
		defer s.partyMu.Unlock()
		s.updateParties(now)
		cmd.Group, cmd.Membership = s.parties.Scope(actor)
		if cmd.Group == "" || scopeLabel(cmd.Membership[actor]) != r.Scope {
			return failure(403, "SOCIAL_DENIED")
		}
		for id := range cmd.Membership {
			audience = append(audience, id)
		}
	}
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
