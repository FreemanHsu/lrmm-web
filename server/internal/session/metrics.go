package session

import (
	"sync"
	"time"
)

// Window contains no identifiers, payloads or account-level information.
// Latencies are microseconds. Keep samples bounded even without a collector.
type Window struct {
	End         int64   `json:"end_ms"`
	Online      int     `json:"online"`
	Pending     int     `json:"pending_max"`
	Backlog     int     `json:"channel_max"`
	Overflow    int     `json:"overflow"`
	Overruns    int     `json:"overruns"`
	Lost        int     `json:"truncated"`
	Steps       []int64 `json:"steps"`
	Checkpoints []int64 `json:"checkpoints"`
	Commits     []int64 `json:"commits"`
}
type meter struct {
	mu   sync.Mutex
	data Window
	last Window
}

func (m *meter) push(dst *[]int64, d time.Duration) {
	if len(*dst) < 8192 {
		*dst = append(*dst, d.Microseconds())
	} else {
		m.data.Lost++
	}
}
func (m *meter) step(d time.Duration, late bool) {
	m.mu.Lock()
	defer m.mu.Unlock()
	m.push(&m.data.Steps, d)
	if late {
		m.data.Overruns++
	}
}
func (m *meter) saved(start time.Time, checkpoint bool) {
	d := time.Since(start)
	m.mu.Lock()
	defer m.mu.Unlock()
	if checkpoint {
		m.push(&m.data.Checkpoints, d)
	} else {
		m.push(&m.data.Commits, d)
	}
}
func (m *meter) sample(active []*lease) {
	online, pending, backlog := 0, 0, 0
	for _, l := range active {
		if len(l.streams) > 0 {
			online++
		}
		if l.pending != nil {
			pending++
		}
		for stream := range l.streams {
			backlog = max(backlog, len(stream))
		}
	}
	m.mu.Lock()
	defer m.mu.Unlock()
	m.data.Online = online
	m.data.Pending = max(m.data.Pending, pending)
	m.data.Backlog = max(m.data.Backlog, backlog)
}
func (m *meter) overflow() {
	m.mu.Lock()
	defer m.mu.Unlock()
	m.data.Overflow++
}
func (s *Service) Measurements() Window {
	m := &s.metrics
	m.mu.Lock()
	defer m.mu.Unlock()
	w := m.data
	w.End = time.Now().UnixMilli()
	m.last = w
	m.data = Window{Online: w.Online}
	return w
}
