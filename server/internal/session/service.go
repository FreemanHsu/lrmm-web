// Package session owns the in-memory projection of each authenticated PG lease.
// Only one service process owns the database at a time. Restart invalidates all
// cookies, but the account's epoch, characters and receipts survive.
package session

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	rng "math/rand/v2"
	"regexp"
	"sync"
	"sync/atomic"
	"time"

	"golang.org/x/crypto/bcrypt"
	"lrmm/internal/combat"
	"lrmm/internal/economy"
	"lrmm/internal/maps"
	"lrmm/internal/party"
	"lrmm/internal/pets"
	"lrmm/internal/store"
	sim "lrmm/internal/world"
)

type Request struct {
	Branch          string `json:"branch,omitempty"`
	ContactRevision int64  `json:"contact_revision,omitempty"`

	Members      []string          `json:"members,omitempty"`
	GuildVersion int64             `json:"guild_version,omitempty"`
	Title        string            `json:"title,omitempty"`
	TradeVersion int64             `json:"trade_version,omitempty"`
	Offer        *store.TradeOffer `json:"offer,omitempty"`
	TargetName   string            `json:"target_name,omitempty"`
	Mode         string            `json:"mode,omitempty"`
	PartyVersion int64             `json:"party_version,omitempty"`
	Scope        string            `json:"scope,omitempty"`
	Text         string            `json:"text,omitempty"`
	Channel      string            `json:"channel,omitempty"`
	Before       string            `json:"before,omitempty"`
	Key          string            `json:"key,omitempty"`
	Other        string            `json:"other,omitempty"`
	NPC          string            `json:"npc,omitempty"`
	Quote        string            `json:"quote,omitempty"`
	Price        string            `json:"price,omitempty"`
	Confirm      bool              `json:"confirm,omitempty"`
	Lines        []economy.Line    `json:"lines,omitempty"`
	AssetVersion *int64            `json:"asset_version,omitempty"`
	Target       string            `json:"target,omitempty"`
	Amount       int               `json:"amount,omitempty"`
	// omitempty preserves the canonical digest of S1 receipts.
	InputSeq        int64  `json:"input_seq,omitempty"`
	Action          string `json:"action,omitempty"`
	X               *int   `json:"x,omitempty"`
	Y               *int   `json:"y,omitempty"`
	Destination     string `json:"destination,omitempty"`
	Account         string `json:"account"`
	Password        string `json:"password"`
	RequestID       string `json:"request_id"`
	CharacterID     string `json:"character_id"`
	Name            string `json:"name"`
	Template        string `json:"template"`
	Epoch           int64  `json:"epoch"`
	Version         int64  `json:"version"`
	SelectionID     int64  `json:"selection_id"`
	EntryGeneration int64  `json:"entry_generation"`
	Slot            *int   `json:"slot"`
}

type Result struct {
	Status int
	Body   any
}

// Replaying a previous lease's logout must not clear the new cookie.
func (r Result) Replayed() bool {
	m, _ := r.Body.(map[string]any)
	return m["replayed"] == true
}

func failure(status int, code string) Result {
	body := map[string]any{"code": code}
	if status < 500 || status == 501 {
		body["committed"] = false
	}
	return Result{status, body}
}

func databaseError(err error) Result {
	code := store.Code(err)
	switch code {
	case "AUTH_FAILED", "SESSION_EXPIRED":
		return failure(401, code)
	case "NOT_OWNED":
		return failure(403, code)
	case "INVALID_SLOT", "INVALID_NAME", "INVALID_TEMPLATE":
		return failure(422, code)
	case "":
		return failure(503, "STORAGE_UNAVAILABLE")
	default:
		return failure(409, code)
	}
}

var validID = regexp.MustCompile(`^[A-Za-z0-9_-]{1,80}$`)

type Service struct {
	fieldGuide pets.FieldGuide
	contactSeq atomic.Int64

	transfers map[string]transfers
	admission sync.RWMutex
	edition   int64
	metrics   meter
	guildMu   sync.RWMutex        // membership writes vs scoped chat and history
	multi     sync.Mutex          // acquire before locking more than one lease
	rotations map[string]rotation // committed per-team cursors, gameMu
	partyMu   sync.Mutex
	parties   *party.Engine
	roll      func(int) int
	// Lock order: lease(s), then gameMu. Only step acquires multiple leases.
	gameMu    sync.Mutex
	arena     *combat.Arena
	drops     map[string]store.Drop
	emergency chan struct{}
	atlas     *maps.Atlas
	stop      chan struct{}
	stopped   chan struct{}
	db        *store.Store
	worldPath string
	now       func() time.Time
	ttl       time.Duration
	dummy     []byte
	// Never wait on a lease or perform I/O while holding the registry mutex.
	mu     sync.Mutex
	leases map[string]*lease
	closed bool
}

type lease struct {
	contact         *npcContact
	contactSeq      int64    // Last published selection or invalidation, private to this lease.
	townPasses      []string // Tickets seen at #1149's question, never part of a projection.
	effects         []combat.Effect
	autoPotionAt    int64
	edition         int64
	trade           *bargain
	tradeOps        map[string]string
	partyOps        map[string]string
	listed          presence // protected by service.mu, never exposes a lease to another actor
	skills          map[string]any
	skillTime       int64
	solo            string
	members         []string // immutable attack roster, nil for single actor or full party
	trails          map[string]*petMotion
	wear            map[string]int
	assets          store.Assets
	target, message string
	resting         bool
	monsters        []combat.Monster
	ground          []visibleDrop
	mu              sync.Mutex
	service         *Service
	account, token  string
	expires         time.Time
	timer           *time.Timer
	streams         map[chan Event]struct{}
	state           Snapshot
	// Resolve uncertain transactions under the same lease before serving reads
	// or accepting further writes.
	uncertain     string
	actor         store.Character
	motion        sim.Motion
	inputSeq      int64
	savedRevision int64
	savedAt       time.Time
	detachedAt    time.Time
	pending       *checkpoint
	dirty         bool
	projectedAt   int64
	peers         map[string]publicActor
}

func New(db *store.Store, worldPath string, now func() time.Time, ttl time.Duration) *Service {
	if now == nil {
		now = time.Now
	}
	if ttl <= 0 {
		panic("session lease duration must be positive")
	}
	var secret [32]byte
	rand.Read(secret[:])
	dummy, err := bcrypt.GenerateFromPassword(secret[:], bcrypt.DefaultCost)
	if err != nil {
		panic(err)
	}
	atlas, err := maps.Load()
	if err != nil {
		panic(err)
	}
	return &Service{transfers: planTransfers(atlas), rotations: map[string]rotation{}, parties: party.New(), roll: rng.IntN, arena: combat.New(atlas), drops: map[string]store.Drop{}, emergency: make(chan struct{}), atlas: atlas, db: db, worldPath: worldPath, now: now, ttl: ttl, dummy: dummy, leases: make(map[string]*lease)}
}

func (s *Service) Login(ctx context.Context, r Request) (string, Result) {
	if !validID.MatchString(r.RequestID) {
		return "", failure(422, "INVALID_REQUEST_ID")
	}
	s.admission.RLock()
	defer s.admission.RUnlock()
	hash, err := s.db.Password(ctx, r.Account)
	if err != nil {
		if store.Code(err) != "AUTH_FAILED" {
			return "", databaseError(err)
		}
		hash = s.dummy
	}
	if bcrypt.CompareHashAndPassword(hash, []byte(r.Password)) != nil || err != nil || len(r.Password) == 0 || len(r.Password) > 72 {
		return "", failure(401, "AUTH_FAILED")
	}
	now := s.now()
	expires := now.Add(s.ttl)
	epoch, err := s.db.Acquire(ctx, r.Account, now, expires)
	if err != nil {
		return "", databaseError(err)
	}
	var key [32]byte
	rand.Read(key[:])
	l := &lease{service: s, account: r.Account, token: hex.EncodeToString(key[:]), expires: expires, streams: make(map[chan Event]struct{})}
	l.state = Snapshot{Epoch: epoch, Phase: "selecting", SelectionID: 1, Version: 1, LastEventID: 1, Features: []string{"characters", "enter057"}}
	l.state.Characters, err = s.db.List(ctx, l.account)
	if err == nil {
		l.state.Receipts, err = s.db.Recent(ctx, l.account)
	}
	s.mu.Lock()
	if err != nil || s.closed || !s.now().Before(expires) {
		s.mu.Unlock()
		cleanup, cancel := context.WithTimeout(context.WithoutCancel(ctx), 3*time.Second)
		defer cancel()
		_ = s.db.Release(cleanup, l.account, epoch, store.Operation{})
		return "", failure(503, "STORAGE_UNAVAILABLE")
	}
	if l.state.Characters == nil {
		l.state.Characters = []store.Character{}
	}
	if l.state.Receipts == nil {
		l.state.Receipts = []store.Operation{}
	}
	initial := l.state
	s.leases[l.token] = l
	l.mu.Lock()
	l.timer = time.AfterFunc(s.interval(), l.tick)
	l.mu.Unlock()
	s.mu.Unlock()
	return l.token, Result{200, initial}
}

func (s *Service) interval() time.Duration {
	return max(time.Millisecond, min(s.ttl/3, 30*time.Second))
}

func (l *lease) tick() {
	l.mu.Lock()
	defer l.mu.Unlock()
	if l.timer == nil {
		return
	}
	if !l.service.now().Before(l.expires) {
		l.revoke()
		return
	}
	if len(l.streams) > 0 {
		ctx, cancel := context.WithTimeout(context.Background(), min(l.service.interval(), 5*time.Second))
		defer cancel()
		if l.renew(ctx).Status != 0 {
			l.disconnect()
		}
	}
	if l.timer != nil {
		l.timer.Reset(l.service.interval())
	}
}

// All calls that expose private state are serialized per lease, including
// registration of a new stream and construction of the snapshot watermark.
func (s *Service) lock(ctx context.Context, token string) (*lease, Result) {
	s.mu.Lock()
	l := s.leases[token]
	s.mu.Unlock()
	if l == nil {
		return nil, failure(401, "SESSION_EXPIRED")
	}
	l.mu.Lock()
	if err := l.renew(ctx); err.Status != 0 {
		l.mu.Unlock()
		return nil, err
	}
	return l, Result{}
}

func (l *lease) renew(ctx context.Context) Result {
	now := l.service.now()
	if l.timer == nil || !now.Before(l.expires) {
		l.revoke()
		return failure(401, "SESSION_EXPIRED")
	}
	expires := now.Add(l.service.ttl)
	if err := l.service.db.Renew(ctx, l.account, l.state.Epoch, now, expires); err != nil {
		if store.Code(err) == "SESSION_EXPIRED" {
			l.revoke()
		}
		return databaseError(err)
	}
	l.expires = expires
	if !l.resolvePosition() {
		return failure(503, "STORAGE_UNAVAILABLE")
	}
	if l.uncertain != "" {
		return l.reconcile(ctx)
	}
	return Result{}
}

func (l *lease) revoke() {
	if l.timer == nil {
		return
	}
	l.interrupt()
	l.timer.Stop()
	l.timer = nil
	l.disconnect()
	l.service.mu.Lock()
	delete(l.service.leases, l.token)
	l.service.mu.Unlock()
}

func (s *Service) Close() {
	s.mu.Lock()
	if s.closed {
		s.mu.Unlock()
		return
	}
	s.closed = true
	if s.stop != nil {
		close(s.stop)
	}
	active := make([]*lease, 0, len(s.leases))
	for _, l := range s.leases {
		active = append(active, l)
	}
	s.mu.Unlock()
	if s.stopped != nil {
		<-s.stopped
	}
	for _, l := range active {
		l.mu.Lock()
		if l.timer != nil && l.state.Ready && l.uncertain == "" {
			l.flush()
		}
		l.revoke()
		l.mu.Unlock()
	}
}

func (s *Service) State(ctx context.Context, token string) Result {
	l, err := s.lock(ctx, token)
	if l == nil {
		return err
	}
	defer l.mu.Unlock()
	return Result{200, l.state}
}
