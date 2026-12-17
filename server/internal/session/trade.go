package session

import (
	"context"
	"slices"
	"sync/atomic"
	"time"

	"lrmm/internal/economy"
	"lrmm/internal/pets"
	"lrmm/internal/store"
)

type quote struct {
	store.TradeParticipant
	Locked    bool `json:"locked"`
	Confirmed bool `json:"confirmed"`
}
type trading struct {
	PetNames map[int]string      `json:"pet_names,omitempty"`
	Catalog  map[int]any         `json:"catalog,omitempty"`
	Self     string              `json:"self"`
	From     string              `json:"from"`
	ID       string              `json:"id"`
	Revision int64               `json:"revision"`
	Expires  int64               `json:"expires"`
	Phase    string              `json:"phase"`
	Sides    []quote             `json:"sides"`
	History  []store.TradeRecord `json:"history"`
	Note     string              `json:"note"`
}

// Published terms are immutable. Both leases own the same quote. A disconnect,
// asset write or move can invalidate it with only the affected lease locked.
type bargain struct {
	closed atomic.Bool
	terms  trading
	order  store.TradeOrder
}

func (l *lease) endTrade() {
	if t := l.trade; t != nil {
		t.closed.Store(true)
		l.trade = nil
	}
}
func (l *lease) liveTrade(now int64) *bargain {
	if t := l.trade; t != nil && (t.closed.Load() || now >= t.terms.Expires) {
		l.endTrade()
	}
	return l.trade
}
func (l *lease) tradePage(ctx context.Context) (trading, error) {
	v := trading{Phase: "idle"}
	if t := l.liveTrade(l.service.now().UnixMilli()); t != nil {
		v = t.terms
	}
	v.Self = l.actor.ID
	history, err := l.service.db.TradeHistory(ctx, v.Self, "")
	v.History = history
	v.Catalog = map[int]any{}
	v.PetNames = map[int]string{}
	add := func(side store.TradeParticipant) {
		for _, p := range side.Pets {
			v.PetNames[p.Kind] = pets.Name(p.Kind)
		}
		for _, x := range side.Items {
			v.Catalog[x.Kind] = economy.TradeDescription(x.Kind)
		}
	}
	for _, q := range v.Sides {
		add(q.TradeParticipant)
	}
	for _, r := range history {
		for _, q := range r.Sides {
			add(q)
		}
	}
	return v, err
}
func (l *lease) tradeReady(now time.Time) bool {
	return l.timer != nil && now.Before(l.expires) && l.state.Ready && len(l.streams) > 0 && l.pending == nil && l.uncertain == "" && !l.motion.Moving && l.actor.Stats.HP > 0
}
func tradeAck(r Request, replayed bool) Result {
	return Result{200, map[string]any{"request_id": r.RequestID, "replayed": replayed}}
}

func (s *Service) tradeCommand(ctx context.Context, token string, r Request) Result {
	if !validID.MatchString(r.RequestID) {
		return failure(422, "INVALID_REQUEST_ID")
	}
	if (r.Offer != nil) != (r.Action == "offer") {
		return failure(422, "INVALID_TRADE")
	}
	s.multi.Lock()
	defer s.multi.Unlock()
	l, bad := s.lock(ctx, token)
	if l == nil {
		return bad
	}
	target := r.Target
	stale := failure(409, "TRADE_STALE")
	hash := digest("/api/trade", r)
	if r.Epoch != l.state.Epoch || r.EntryGeneration != l.state.EntryGeneration || !l.state.Ready || len(l.streams) == 0 {
		l.mu.Unlock()
		return stale
	}
	if saved, ok := l.tradeOps[r.RequestID]; ok {
		l.mu.Unlock()
		if saved != hash {
			return failure(409, "ID_CONFLICT")
		}
		return tradeAck(r, true)
	}
	if r.Action != "invite" {
		t := l.liveTrade(s.now().UnixMilli())
		if t == nil || r.Key != t.terms.ID || r.TradeVersion != t.terms.Revision {
			l.mu.Unlock()
			return stale
		}
		target = t.terms.From
		if target == l.actor.ID {
			target = t.terms.Sides[1].CharacterID
		}
	}
	l.mu.Unlock()
	s.mu.Lock()
	var other *lease
	for _, p := range s.leases {
		if target != "" && p != l && p.listed.ID == target {
			other = p
			break
		}
	}
	s.mu.Unlock()
	if other == nil {
		return stale
	}
	first, second := l, other
	if first.account > second.account {
		first, second = second, first
	}
	first.mu.Lock()
	defer first.mu.Unlock()
	second.mu.Lock()
	defer second.mu.Unlock()
	now := s.now()
	at := now.UnixMilli()
	if !l.tradeReady(now) || !other.tradeReady(now) || r.Epoch != l.state.Epoch || r.EntryGeneration != l.state.EntryGeneration || other.actor.ID != target ||
		l.actor.Map != other.actor.Map || !nearby(s.atlas, l.actor, other.actor.Cell, 3) {
		l.endTrade()
		return failure(409, "TRADE_RANGE")
	}
	if op, err := s.db.Lookup(ctx, l.account, r.RequestID); err != nil {
		return databaseError(err)
	} else if op != nil {
		return failure(409, "ID_CONFLICT")
	}
	t, peer := l.liveTrade(at), other.liveTrade(at)
	if r.Action == "invite" {
		if t != nil || peer != nil || r.Key != "" || r.TradeVersion != 0 {
			return failure(409, "TRADE_BUSY")
		}
		allowed, _, err := s.db.Invitation(ctx, l.actor.ID, target)
		if err != nil {
			return databaseError(err)
		}
		if !allowed {
			return failure(403, "SOCIAL_DENIED")
		}
		t = &bargain{terms: trading{Sides: make([]quote, 2), ID: instance(), Phase: "invited", From: l.actor.ID, Revision: 1, Expires: at + 60000}}
		t.order.ID = t.terms.ID
		for i, p := range []*lease{l, other} {
			t.terms.Sides[i].TradeParticipant = store.TradeParticipant{CharacterID: p.actor.ID, Name: p.actor.Name, Items: []store.Item{}, Pets: []store.Pet{}}
			t.order.Sides[i] = store.TradeSide{Account: p.account, CharacterID: p.actor.ID, AssetVersion: p.assets.Version, Epoch: p.state.Epoch, SelectionID: p.state.SelectionID}
			p.trade = t
		}
	} else {
		if t == nil || t != peer || t.terms.ID != r.Key || t.terms.Revision != r.TradeVersion {
			return stale
		}
		if res := s.negotiate(ctx, l, other, t, r, hash, at); res.Status != 0 {
			return res
		}
	}
	if l.tradeOps == nil {
		l.tradeOps = map[string]string{}
	}
	l.tradeOps[r.RequestID] = hash
	return tradeAck(r, false)
}

func emptyOrder(o store.TradeOrder) bool {
	for _, p := range o.Sides {
		if p.Offer.GP != 0 || len(p.Offer.Items)+len(p.Offer.Pets) > 0 {
			return false
		}
	}
	return true
}
func (s *Service) negotiate(ctx context.Context, l, other *lease, t *bargain, r Request, hash string, at int64) Result {
	i := 0
	pair := [2]*lease{l, other}
	if t.terms.From != l.actor.ID {
		i = 1
		pair[0], pair[1] = other, l
	}
	if r.Action == "cancel" {
		l.endTrade()
		other.endTrade()
		return Result{}
	}
	if t.terms.Phase == "invited" {
		if i != 1 || r.Action != "accept" {
			return failure(409, "TRADE_STALE")
		}
		t.terms.Phase = "open"
		t.terms.Revision++
		t.terms.Expires = at + 180000
		return Result{}
	}
	v, order := t.terms, t.order
	v.Sides = slices.Clone(v.Sides)
	order.Revision = v.Revision
	var states [2]store.TradeState
	for j, p := range pair {
		side := order.Sides[j]
		if side.CharacterID != p.actor.ID || side.Epoch != p.state.Epoch || side.AssetVersion != p.assets.Version || side.SelectionID != p.state.SelectionID {
			l.endTrade()
			return failure(409, "TRADE_STALE")
		}
		states[j] = store.TradeState{Hero: p.actor, Assets: p.assets}
	}
	a, b := &v.Sides[i], &v.Sides[1-i]
	switch r.Action {
	case "offer":
		order.Sides[i].Offer = *r.Offer
		if !emptyOrder(order) {
			if _, err := store.PlanTrade(order, states); err != nil {
				// Leave room for a counteroffer that would free a slot or reduce GP.
				switch store.Code(err) {
				case "FULL", "POCKET_FULL", "GOLD_OVERFLOW":
				default:
					return databaseError(err)
				}
			}
		}
		a.GP = r.Offer.GP
		a.Items = []store.Item{}
		for _, line := range r.Offer.Items {
			for _, x := range l.assets.Bag {
				if x.ID == line.ID {
					x.Qty = line.Qty
					a.Items = append(a.Items, x)
					break
				}
			}
		}
		a.Pets = []store.Pet{}
		for _, id := range r.Offer.Pets {
			for _, p := range l.assets.Pets {
				if p.ID == id {
					a.Pets = append(a.Pets, p)
					break
				}
			}
		}
		v.Revision++
		for j := range v.Sides {
			v.Sides[j].Confirmed = false
			v.Sides[j].Locked = false
			order.Sides[j].Digest = ""
			order.Sides[j].RequestID = ""
		}
	case "lock":
		if a.Locked {
			return failure(409, "TRADE_STALE")
		}
		if _, err := store.PlanTrade(order, states); err != nil {
			return databaseError(err)
		}
		a.Locked = true
	case "confirm":
		if a.Confirmed || !a.Locked || !b.Locked {
			return failure(409, "TRADE_STALE")
		}
		a.Confirmed = true
		order.Sides[i].RequestID = r.RequestID
		order.Sides[i].Digest = hash
		if b.Confirmed {
			order.At = at
			return s.exchange(ctx, order, pair, states)
		}
	default:
		return failure(422, "INVALID_TRADE")
	}
	t.terms, t.order = v, order
	return Result{}
}

func (s *Service) exchange(ctx context.Context, o store.TradeOrder, pair [2]*lease, states [2]store.TradeState) Result {
	s.gameMu.Lock()
	defer s.gameMu.Unlock()
	for _, p := range pair {
		p.endTrade()
	}
	planned, err := store.PlanTrade(o, states)
	if err != nil {
		return databaseError(err)
	}
	start := time.Now()
	after, err := s.db.CommitTrade(ctx, o)
	s.metrics.saved(start, false)
	if err != nil {
		if store.Code(err) != "" {
			return databaseError(err)
		}
		// A lease write fences an ambiguous commit. Never apply stale versions.
		barrier, cancel := context.WithTimeout(context.Background(), 4*time.Second)
		defer cancel()
		side := o.Sides[0]
		now := s.now()
		if s.db.Renew(barrier, side.Account, side.Epoch, now, now.Add(s.ttl)) == nil {
			receipt, e := s.db.Lookup(barrier, side.Account, side.RequestID)
			if e == nil && receipt == nil {
				return databaseError(err)
			}
			if e == nil && receipt.Digest == side.Digest {
				other := o.Sides[1]
				peer, e := s.db.Lookup(barrier, other.Account, other.RequestID)
				if e == nil && peer != nil && peer.Digest == other.Digest {
					records, e := s.db.TradeHistory(barrier, side.CharacterID, o.ID)
					if e == nil && len(records) == 1 && records[0].Revision == o.Revision {
						after = planned
						err = nil
					}
				}
			}
		}
		if err != nil {
			select {
			case <-s.emergency:
			default:
				close(s.emergency)
			}
			return databaseError(err)
		}
	}
	for j, p := range pair {
		a := after[j]
		p.actor.Gold, p.assets = a.Hero.Gold, a.Assets
		p.message = a.Receipt.Result
		p.state.Receipts = append([]store.Operation{a.Receipt}, p.state.Receipts[:min(31, len(p.state.Receipts))]...)
		p.project("world", a.Receipt.RequestID)
	}
	return Result{}
}
