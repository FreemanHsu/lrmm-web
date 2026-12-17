//go:build perf86

package session

import (
	"fmt"
	"sort"
	"testing"
	"time"
)

func BenchmarkS86(b *testing.B) {
	for _, n := range []int{50, 100, 200, 300} {
		for _, mode := range []string{"idle", "one", "refresh", "walk"} {
			b.Run(fmt.Sprintf("%s/%d", mode, n), func(b *testing.B) {
				p := newPerfCrowd(n)
				lat := make([]float64, b.N)
				events := 0
				b.ReportAllocs()
				b.ResetTimer()
				for i := range b.N {
					start := time.Now()
					events += p.tick(mode)
					lat[i] = float64(time.Since(start)) / 1e6
				}
				b.StopTimer()
				sort.Float64s(lat)
				b.ReportMetric(lat[(len(lat)*95-1)/100], "p95-ms")
				b.ReportMetric(lat[len(lat)/2], "p50-ms")
				b.ReportMetric(float64(events)/float64(b.N), "events/tick")
			})
		}
	}
}

func TestS86Overflow(t *testing.T) {
	p := newPerfCrowd(2)
	l := p.seats[0]
	lag := make(chan Event, 16)
	l.streams[lag] = struct{}{}
	for i := range 17 {
		if got := p.tick("one"); got != 2 {
			t.Fatal(i, got)
		}
	}
	if _, ok := <-lag; ok || len(l.streams) != 1 || !l.detachedAt.IsZero() {
		t.Fatal("overflow leaked or detached a healthy subscriber")
	}
	if p.s.Measurements().Overflow != 1 {
		t.Fatal("overflow count")
	}
	l.drop(p.feeds[0])
	if l.detachedAt.IsZero() {
		t.Fatal("no detach")
	}
	// Model successful re-authentication by the post-renew Subscribe body only.
	resumed := make(chan Event, 16)
	l.streams[resumed] = struct{}{}
	l.detachedAt = time.Time{}
	l.listPresence()
	l.service.connectionChanged()
	watermark := l.state.LastEventID
	l.publish("world", "")
	got := <-resumed
	if got.ID != watermark+1 || got.State.LastEventID != got.ID || got.State.Characters[0].ID != l.actor.ID {
		t.Fatal("bad reconnect snapshot")
	}
}
func TestS86Pending(t *testing.T) {
	p := newPerfCrowd(50)
	for _, l := range p.seats {
		l.pending = &checkpoint{motion: l.motion, done: make(chan error, 1)}
	}
	start := time.Now()
	p.s.step()
	elapsed := time.Since(start)
	if p.s.Measurements().Pending != 50 {
		t.Fatal("pending")
	}
	t.Log("50 pending checkpoint step", elapsed)
	for _, l := range p.seats {
		l.pending.done <- nil
	}
	p.s.step()
	if p.s.Measurements().Pending != 0 {
		t.Fatal("ack")
	}
	// A caller holding a lease during a synchronous wait blocks the world step.
	l := p.seats[0]
	l.pending = &checkpoint{motion: l.motion, done: make(chan error, 1)}
	l.mu.Lock()
	ch := l.pending.done
	go func() { time.Sleep(60 * time.Millisecond); ch <- nil }()
	done := make(chan bool, 1)
	go func() { ok := l.resolvePosition(); l.mu.Unlock(); done <- ok }()
	start = time.Now()
	p.s.step()
	elapsed = time.Since(start)
	if !<-done {
		t.Fatal("checkpoint ack")
	}
	t.Log("one 60ms synthetic lease wait, world step", elapsed)
}
