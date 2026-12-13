package session

import (
	"context"
	"encoding/json"
	"os"
	"slices"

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
	return stream, func() {
		l.mu.Lock()
		defer l.mu.Unlock()
		l.drop(stream)
	}, nil
}

func (l *lease) drop(stream chan Event) {
	if _, ok := l.streams[stream]; ok {
		delete(l.streams, stream)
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
	st := l.state
	e := Event{ID: st.LastEventID, Type: kind, Epoch: st.Epoch, Version: st.Version, SelectionID: st.SelectionID, EntryGeneration: st.EntryGeneration, RequestID: requestID, Phase: st.Phase, Ready: st.Ready, Code: st.Code, State: st}
	for stream := range l.streams {
		select {
		case stream <- e:
		default:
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
	if !validSpawn(l.service.worldPath, c) {
		l.state.Phase = "selecting"
		l.state.SelectionID++
		l.state.Code = "SPAWN_UNAVAILABLE"
		l.publish("phase", requestID)
		return
	}
	l.state.Phase = "online"
	l.state.Ready = true
	l.state.EntryGeneration++
	l.state.Features = []string{"logout"}
	l.state.World = map[string]any{
		"map": c.Map, "player": c, "clock": map[string]int64{"server_tick": l.service.now().UnixMilli()},
		"entities": map[string]any{}, "pets": map[string]any{},
	}
	// latest indexes the local party, not the account's three character slots.
	l.state.Latest = []map[string]any{{"slot": 0, "cell": c.Cell, "target": c.Cell}}
	l.publish("snapshot", requestID)
}
