package session

import (
	"context"
	"encoding/json"
	sim "lrmm/internal/world"
	"os"
	"slices"
	"time"

	"lrmm/internal/store"
)

// Snapshot is a value copy. Published slices and maps are never mutated, so
// JSON encoding and slow clients do not hold up the session lock.
type Snapshot struct {
	Epoch           int64             `json:"epoch"`
	Version         int64             `json:"version"`
	SelectionID     int64             `json:"selection_id"`
	EntryGeneration int64             `json:"entry_generation"`
	LastEventID     int64             `json:"last_event_id"`
	Phase           string            `json:"phase"`
	Ready           bool              `json:"ready"`
	Code            string            `json:"code,omitempty"`
	Characters      []store.Character `json:"characters"`
	Receipts        []store.Operation `json:"receipts"`
	Features        []string          `json:"features"`
	World           map[string]any    `json:"world,omitempty"`
	Latest          []map[string]any  `json:"latest,omitempty"`
}

type Event struct {
	ID              int64    `json:"id"`
	Type            string   `json:"type"`
	Epoch           int64    `json:"epoch"`
	Version         int64    `json:"version"`
	SelectionID     int64    `json:"selection_id"`
	EntryGeneration int64    `json:"entry_generation"`
	RequestID       string   `json:"request_id"`
	Phase           string   `json:"phase"`
	Ready           bool     `json:"ready"`
	Code            string   `json:"code,omitempty"`
	State           Snapshot `json:"state"`
}

func (s *Service) Subscribe(ctx context.Context, token string) (<-chan Event, func(), *Result) {
	l, err := s.lock(ctx, token)
	if l == nil {
		return nil, nil, &err
	}
	defer l.mu.Unlock()
	stream := make(chan Event, 16)
	l.streams[stream] = struct{}{}
	l.detachedAt = time.Time{}
	l.listPresence()
	l.service.connectionChanged()
	return stream, func() {
		l.mu.Lock()
		defer l.mu.Unlock()
		l.drop(stream)
	}, nil
}

func (l *lease) drop(stream chan Event) {
	if _, ok := l.streams[stream]; ok {
		delete(l.streams, stream)
		if len(l.streams) == 0 {
			l.clearContact()
			l.effects = nil
			l.endTrade()
			l.detachedAt = l.service.now()
			l.listPresence()
			l.service.connectionChanged()
		}
		close(stream)
		// Discard any pending private projection after revocation/overflow.
		for range stream {
		}
	}
}

func (l *lease) disconnect() {
	for stream := range l.streams {
		l.drop(stream)
	}
}

func (l *lease) publish(kind, requestID string) {
	l.state.Version++
	l.state.LastEventID++
	st := l.withEffects(l.state)
	e := Event{ID: st.LastEventID, Type: kind, Epoch: st.Epoch, Version: st.Version, SelectionID: st.SelectionID, EntryGeneration: st.EntryGeneration, RequestID: requestID, Phase: st.Phase, Ready: st.Ready, Code: st.Code, State: st}
	for stream := range l.streams {
		select {
		case stream <- e:
		default:
			l.service.metrics.overflow()
			// A disconnected client must open another stream and fetch a snapshot.
			l.drop(stream)
		}
	}
}

// S1 has one immutable spawn and content revision. Source and geometry are
// checked locally on each entry. No original map files are needed.
func validSpawn(path string, c store.Character) bool {
	if c.Map != "057" || c.ContentVersion != 1 || c.EntryLayer != 254 || c.Cell != [2]int{91, 110} {
		return false
	}
	data, err := os.ReadFile(path)
	if err != nil {
		return false
	}
	var m struct {
		Zone, Width, Height, Layer int
		Bounds, Spawn              []int
		Cells                      [][]int
		SHA256                     string
	}
	if json.Unmarshal(data, &m) != nil || m.Zone != 57 || m.Layer != 254 || m.Width != 256 || m.Height != 256 ||
		m.SHA256 != "8d964d7ecbf035e6b6a21e9a315651bdd3f583c90d714c74da4427c1c11d7076" ||
		!slices.Equal(m.Bounds, []int{88, 94, 107, 113}) || !slices.Equal(m.Spawn, c.Cell[:]) || len(m.Cells) != 49 {
		return false
	}
	for i, p := range m.Cells {
		if len(p) != 2 || p[0] != 88+i/7 || p[1] != 107+i%7 {
			return false
		}
	}
	return true
}

func (l *lease) enter(c store.Character, requestID string) {
	l.state.Phase = "entering"
	l.publish("phase", requestID)
	if c.ContentVersion != 2 || !l.service.atlas.Valid(position(c)) || !validSpawn(l.service.worldPath, store.Character{Map: "057", Cell: [2]int{91, 110}, EntryLayer: 254, ContentVersion: 1}) {
		l.state.Phase = "selecting"
		l.state.SelectionID++
		l.state.Code = "SPAWN_UNAVAILABLE"
		l.publish("phase", requestID)
		return
	}
	ctx, cancel := context.WithTimeout(context.Background(), 3*time.Second)
	defer cancel()
	assets, err := l.service.db.Assets(ctx, c.ID)
	if err != nil {
		l.state.Phase = "selecting"
		l.state.SelectionID++
		l.state.Code = "STORAGE_UNAVAILABLE"
		l.publish("phase", requestID)
		return
	}
	l.assets = assets
	l.state.Phase = "online"
	l.state.Ready = true
	l.state.EntryGeneration++
	l.state.Features = []string{"logout", "move", "navigate", "game", "economy", "pets", "skills", "quests", "travel", "social", "party", "pet_group_move", "npc"}
	l.actor = c
	l.resetTeam()
	l.motion = sim.Motion{Pos: position(c)}
	l.motion.Stop()
	l.savedAt = l.service.now()
	l.savedRevision = c.PositionRevision
	if len(l.streams) == 0 {
		l.detachedAt = l.savedAt
	}
	l.peers = map[string]publicActor{}
	l.service.gameMu.Lock()
	l.observe(l.service.now().UnixMilli())
	l.service.gameMu.Unlock()
	l.project("snapshot", requestID)
}
