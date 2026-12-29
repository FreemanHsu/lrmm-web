package session

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"slices"
	"time"

	"lrmm/internal/store"
)

func digest(path string, r Request) string {
	data, _ := json.Marshal(r) // fixed field order, primitive values only
	hash := sha256.Sum256(append([]byte("POST "+path+"\n"), data...))
	return hex.EncodeToString(hash[:])
}

func response(op store.Operation, replayed bool) Result {
	var body map[string]any
	status := 200
	switch op.Kind {
	case "game":
		body = map[string]any{"request_id": op.RequestID, "version": op.Version, "result": op.Result}
	case "create":
		status = 201
		body = map[string]any{"id": op.CharacterID, "slot": op.Slot, "selection_id": op.SelectionID, "version": op.Version}
	case "select":
		status = 202
		body = map[string]any{"phase": "entering", "version": op.Version, "request_id": op.RequestID}
	case "cancel", "logout":
		body = map[string]any{"phase": "offline", "revoked": true}
		if op.Kind == "logout" {
			body["saved_version"] = op.Version
		}
	default:
		return failure(503, "STORAGE_UNAVAILABLE")
	}
	if replayed {
		body["replayed"] = true
	}
	return Result{status, body}
}

func (s *Service) Action(ctx context.Context, token, path string, r Request) Result {
	if path == "/api/trade" {
		return s.tradeCommand(ctx, token, r)
	}
	if path == "/api/move" {
		return s.move(token, r)
	}
	l, fail := s.lock(ctx, token)
	if l == nil {
		return fail
	}
	defer l.mu.Unlock()
	if r.Account != "" || r.Password != "" {
		return failure(422, "INVALID_REQUEST")
	}
	if path == "/api/guild" || path == "/api/party" || path == "/api/social" || path == "/api/social/view" {
		return l.social(ctx, path, r)
	}
	if path == "/api/npc" {
		seq := l.contactSeq
		result := l.npc(r)
		// A matching snapshot must be observable as soon as the HTTP
		// acknowledgement returns, including the removal of a quote.
		if l.contactSeq != seq && l.state.Ready {
			l.project("world", "")
		}
		return result
	}
	if path == "/api/game" {
		return l.game(ctx, r)
	}
	var kind string
	switch path {
	case "/api/characters/templates":
		kind = "templates"
	case "/api/characters/create":
		kind = "create"
	case "/api/characters/select":
		kind = "select"
	case "/api/characters/cancel":
		kind = "cancel"
	case "/api/logout":
		kind = "logout"
	default:
		return failure(501, "UNAVAILABLE")
	}
	op := store.Operation{RequestID: r.RequestID, Kind: kind, Version: l.state.Version, SelectionID: l.state.SelectionID}
	if kind != "templates" {
		if !validID.MatchString(r.RequestID) {
			return failure(422, "INVALID_REQUEST_ID")
		}
		op.Digest = digest(path, r)
		receipt, err := s.db.Lookup(ctx, l.account, r.RequestID)
		if err != nil {
			return databaseError(err)
		}
		if receipt != nil {
			if receipt.Digest != op.Digest {
				return failure(409, "ID_CONFLICT")
			}
			return response(*receipt, true)
		}
	}
	if r.Epoch != l.state.Epoch {
		return failure(409, "STALE_SESSION")
	}
	if kind != "logout" {
		if l.state.Phase != "selecting" {
			return failure(409, "INVALID_PHASE")
		}
		if r.SelectionID != l.state.SelectionID {
			return failure(409, "STALE_SELECTION")
		}
	}
	if kind == "templates" {
		return Result{200, map[string]any{"templates": store.Templates(), "rules": "local-v1"}}
	}
	if r.Version != l.state.Version && !(kind == "logout" && l.state.Ready && r.Version > 0 && r.Version < l.state.Version) {
		return failure(409, "STALE_VERSION")
	}
	if r.EntryGeneration != l.state.EntryGeneration {
		return failure(409, "STALE_ENTRY")
	}
	if kind == "create" || kind == "select" {
		if r.Slot == nil || *r.Slot < 0 || *r.Slot > 2 {
			return failure(422, "INVALID_SLOT")
		}
		op.Slot = *r.Slot
		op.Version++
	}
	// Once accepted the write is independent of HTTP disconnection. Even a
	// timed-out COMMIT is reconciled against its receipt before further input.
	tx, cancel := context.WithTimeout(context.WithoutCancel(ctx), 5*time.Second)
	defer cancel()
	var player store.Character
	var err error
	switch kind {
	case "create":
		op.SelectionID++
		player, err = s.db.Create(tx, l.account, r.Epoch, op, op.Slot, r.Name, r.Template)
		op.CharacterID = player.ID
	case "select":
		op.CharacterID = r.CharacterID
		player, err = l.player(tx, op)
		if err != nil {
			return databaseError(err)
		}
		if player.ID == "" {
			return failure(403, "NOT_OWNED")
		}
		err = s.db.Record(tx, l.account, r.Epoch, op)
	case "cancel", "logout":
		var position *store.Character
		if l.state.Ready {
			if err := l.saveWear(); err != nil {
				return databaseError(err)
			}
			position = &l.actor
		}
		err = s.db.ReleaseAt(tx, l.account, r.Epoch, op, position)
	}
	if err != nil {
		if store.Code(err) == "" {
			l.uncertain = op.RequestID
		}
		if store.Code(err) == "SESSION_EXPIRED" {
			l.revoke()
		}
		return databaseError(err)
	}
	l.apply(op, player)
	return response(op, false)
}

func (l *lease) player(ctx context.Context, op store.Operation) (store.Character, error) {
	list, err := l.service.db.List(ctx, l.account)
	for _, c := range list {
		if c.ID == op.CharacterID && c.Slot == op.Slot {
			return c, err
		}
	}
	return store.Character{}, err
}

func (l *lease) apply(op store.Operation, player store.Character) {
	if op.Kind == "cancel" || op.Kind == "logout" {
		l.revoke()
		return
	}
	l.state.Code = ""
	l.state.Receipts = append([]store.Operation{op}, l.state.Receipts[:min(31, len(l.state.Receipts))]...)
	if op.Kind == "select" {
		l.enter(player, op.RequestID)
		return
	}
	l.state.SelectionID = op.SelectionID
	list := append(slices.Clone(l.state.Characters), player)
	slices.SortFunc(list, func(a, b store.Character) int { return a.Slot - b.Slot })
	l.state.Characters = list
	l.publish("character_selection", op.RequestID)
}

// Renew has already taken the lease row lock after the uncertain write, so a
// missing receipt here means rollback. A committed logout fails Renew itself.
func (l *lease) reconcile(ctx context.Context) Result {
	op, err := l.service.db.Lookup(ctx, l.account, l.uncertain)
	if err != nil {
		return databaseError(err)
	}
	if op != nil {
		c, err := l.player(ctx, *op)
		if err != nil {
			return databaseError(err)
		}
		if c.ID == "" {
			return failure(503, "STORAGE_UNAVAILABLE")
		}
		l.apply(*op, c)
	}
	l.uncertain = ""
	return Result{}
}
