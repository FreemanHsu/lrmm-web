package session

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"time"

	"lrmm/internal/party"
)

// Call with partyMu held. Read only immutable copies under the registry lock.
// Disconnects update the roster immediately, even when no peer is polling.
func (s *Service) updateParties(now time.Time) map[string]party.Player {
	present := map[string]party.Player{}
	s.mu.Lock()
	for _, other := range s.leases {
		p := other.listed.player
		if p.ID != "" {
			present[p.ID] = p
		}
	}
	s.mu.Unlock()
	s.parties.Update(present, now)
	return present
}

func (s *Service) connectionChanged() {
	s.partyMu.Lock()
	defer s.partyMu.Unlock()
	s.updateParties(s.now())
}

// Scope labels let clients drop previous drafts and history even if a leave
// and a new invitation both occurred between refreshes. They grant no access.
func scopeLabel(nonce string) string {
	if nonce == "" {
		return ""
	}
	sum := sha256.Sum256([]byte(nonce))
	return hex.EncodeToString(sum[:16])
}

func (l *lease) partyCommand(ctx context.Context, r Request) Result {
	if !validID.MatchString(r.RequestID) {
		return failure(422, "INVALID_REQUEST_ID")
	}
	hash := digest("/api/party", r)
	if saved, ok := l.partyOps[r.RequestID]; ok {
		if saved != hash {
			return failure(409, "ID_CONFLICT")
		}
		return Result{200, map[string]any{"request_id": r.RequestID, "replayed": true}}
	}
	s := l.service
	s.partyMu.Lock()
	defer s.partyMu.Unlock()
	now := s.now()
	present := s.updateParties(now)
	actor := l.actor.ID
	target := r.Target
	if r.TargetName != "" {
		if target != "" || r.Action != "invite" {
			return failure(422, "INVALID_REQUEST")
		}
		for _, p := range present {
			if p.Name == r.TargetName {
				target = p.ID
				break
			}
		}
	}
	var friends bool
	if r.Action == "invite" {
		if _, ok := present[target]; !ok {
			return failure(409, "PARTY_OFFLINE")
		}
		permitted, ok, err := s.db.Invitation(ctx, actor, target)
		if err != nil {
			return databaseError(err)
		}
		if !permitted {
			return failure(403, "SOCIAL_DENIED")
		}
		friends = ok
	}
	cmd := party.Command{Action: r.Action, Target: target, Key: r.Key, Mode: r.Mode, Version: r.PartyVersion}
	if code := s.parties.Apply(actor, cmd, friends, now); code != "" {
		return failure(409, code)
	}
	if l.partyOps == nil {
		l.partyOps = map[string]string{}
	}
	l.partyOps[r.RequestID] = hash
	return Result{200, map[string]string{"request_id": r.RequestID}}
}
