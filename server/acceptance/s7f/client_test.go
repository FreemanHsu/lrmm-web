package main

import (
	"context"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"
)

// No listener or network transport: every response is constructed in memory.
type mock func(*http.Request) *http.Response

func (f mock) RoundTrip(r *http.Request) (*http.Response, error) { return f(r), nil }
func reply(body any) *http.Response {
	raw, _ := json.Marshal(body)
	return &http.Response{StatusCode: 200, Header: http.Header{}, Body: io.NopCloser(strings.NewReader(string(raw)))}
}
func TestFixturesAndStages(t *testing.T) {
	path := filepath.Join(t.TempDir(), "fixture")
	data := []byte(`[{"account":"fake","password":"test-fixture","x":25,"y":182}]`)
	if err := os.WriteFile(path, data, 0600); err != nil {
		t.Fatal(err)
	}
	if a, ok := accounts(path, 1); !ok || a[0].X != 25 {
		t.Fatal("malformed fixture")
	}
	if _, ok := accounts(path, 2); ok {
		t.Fatal("missing user")
	}
	if err := os.Symlink(path, path+".alias"); err != nil {
		t.Fatal(err)
	}
	if _, ok := accounts(path+".alias", 1); ok {
		t.Fatal("symlink accepted")
	}
	if err := os.Chmod(path, 0644); err != nil {
		t.Fatal(err)
	}
	if _, ok := accounts(path, 1); ok {
		t.Fatal("unsafe mode")
	}
	o := options{repeat: 1, n: 10, file: path, layout: "same", pets: 3, phases: "baseline,move,chat,trade,combat,slow,reconnect", duration: 20 * time.Second, p95: time.Second, lag: time.Second}
	for _, n := range []int{10, 25, 50, 100, 150, 200, 300} {
		o.n = n
		if !o.valid() {
			t.Fatal(n)
		}
	}
	o.n = 301
	if o.valid() {
		t.Fatal("excess concurrency")
	}
	o.n = 10
	o.phases = "move,move"
	if o.valid() {
		t.Fatal("repeated stage")
	}
	o.phases = "unrecognized"
	if o.valid() {
		t.Fatal("unexpected stage")
	}
}
func TestMetricsAndLimits(t *testing.T) {
	m := &meter{}
	m.rotate()
	for i := 1; i <= 100; i++ {
		m.frame(100, i, false)
	}
	m.frame(20, 25000, true)
	m.gap(2, false)
	m.gap(5, true)
	m.request("state", "", time.Now())
	s := m.rotate()
	if s.normal.at(50) != 50 || s.normal.at(95) != 95 || s.normal.at(99) != 99 || s.slow.peak != 25000 || s.bytes != 10020 || s.peakGap != 2 || s.slowGap != 5 {
		t.Fatal("latency or backlog")
	}
	o := options{fraction: .05, p95: time.Second, lag: 95 * time.Millisecond}
	if s.stop(o) != "" {
		t.Fatal("unexpected stop")
	}
	o.lag--
	if s.stop(o) != "frame_lag" {
		t.Fatal("missing lag stop")
	}
	s.fail = 1
	if s.stop(o) != "error_rate" {
		t.Fatal("missing error stop")
	}
}
func ready(id string, event int64) *snapshot {
	s := &snapshot{Epoch: 9, Entry: 2, Version: event, Event: event, Ready: true, Phase: "online"}
	s.World.Player.ID = id
	s.World.Player.Cell = cell{24, 182}
	s.World.Clock.Tick = time.Now().UnixMilli() - 25
	s.World.Map = "003"
	s.World.Motion.Seq = 13
	s.World.Game.Version = 41
	return s
}
func frame(s *snapshot) string {
	raw, _ := json.Marshal(fields{"epoch": s.Epoch, "id": s.Event, "state": s})
	return fmt.Sprintf("id: %d\ndata: %s\n\n", s.Event, raw)
}
func TestEventWatermarksIsolationAndGaps(t *testing.T) {
	m := &meter{}
	m.rotate()
	u := &user{meter: m, epoch: 9, id: "1"}
	u.current.Store(ready("1", 8))
	ctx := context.Background()
	u.consume(ctx, strings.NewReader(": subscribed\n\n"+frame(ready("1", 7))+frame(ready("1", 8))+": heartbeat\n\n"+frame(ready("1", 9))))
	if u.current.Load().Event != 9 || u.read.Load() != 9 || m.s.normal.count != 3 {
		t.Fatal("lost stream ordering")
	}
	u.consume(ctx, strings.NewReader(frame(ready("other", 10))))
	if u.current.Load().Event != 9 || m.s.counts["invalid_frame"] != 1 {
		t.Fatal("wrong identity")
	}
	u.consume(ctx, strings.NewReader(frame(ready("1", 10))+frame(ready("1", 12))))
	if m.s.counts["stream_gap"] != 1 || u.read.Load() != 10 {
		t.Fatal("event gap")
	}
}
func TestIsolatedLoginReconnectAndLogout(t *testing.T) {
	m := &meter{}
	m.rotate()
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	var u *user
	csrf := strings.Repeat("a", 64)
	streamCount := 0
	u = makeUser(mock(func(r *http.Request) *http.Response {
		u.last = time.Time{} // skip pacing only inside this fake transport
		if r.URL.Scheme != "http" || "http://"+r.URL.Host != origin {
			t.Fatal("non-local address")
		}
		var b fields
		if r.Method == "POST" {
			if r.Header.Get("Origin") != origin || r.Header.Get("X-CSRF-Token") != csrf || json.NewDecoder(r.Body).Decode(&b) != nil {
				t.Fatal("bad POST")
			}
		}
		switch r.URL.Path {
		case "/api/config":
			return reply(fields{"csrf": csrf, "environment": "local-test", "mode": "remake"})
		case "/api/login":
			csrf = strings.Repeat("b", 64)
			out := reply(fields{"epoch": 9, "phase": "selecting", "selection_id": 1, "version": 1, "last_event_id": 1, "characters": []fields{{"id": "1", "slot": 0}}})
			out.Header.Add("Set-Cookie", "mock=isolated; Path=/api/")
			return out
		case "/api/events":
			if _, err := r.Cookie("mock"); err != nil {
				t.Fatal("missing cookie")
			}
			streamCount++
			rd, wr := io.Pipe()
			go func() { <-r.Context().Done(); wr.Close() }()
			return &http.Response{StatusCode: 200, Header: http.Header{"Content-Type": {"text/event-stream"}}, Body: rd}
		case "/api/characters/select":
			if b["character_id"] != "1" || b["selection_id"] != float64(1) {
				t.Fatal("wrong selection")
			}
			return reply(fields{"request_id": b["request_id"]})
		case "/api/state":
			return reply(ready("1", int64(streamCount+3)))
		case "/api/move":
			if b["input_seq"] != float64(14) || b["entry_generation"] != float64(2) {
				t.Fatal("sequence or entry")
			}
			return reply(fields{"input_seq": b["input_seq"]})
		case "/api/social":
			return reply(fields{"request_id": b["request_id"]})
		case "/api/social/view":
			out := reply(fields{"code": "INVALID_PHASE"})
			out.StatusCode = 409
			return out
		case "/api/logout":
			return reply(fields{"revoked": true})
		default:
			t.Fatal("unrecognized endpoint")
			return nil
		}
	}), m)
	if !u.login(ctx, credentials{"fake", "test-password", 25, 182}) {
		t.Fatal("login")
	}
	u.move(ctx, u.goal)
	u.chat(ctx)
	if !u.reconnect(ctx) || streamCount != 2 || u.current.Load().Event != 5 {
		t.Fatal("resubscription")
	}
	if !u.pollSocial(ctx, false) || streamCount != 2 {
		t.Fatal("ordinary subscriber changed")
	}
	u.slow.Store(true)
	if !u.pollSocial(ctx, true) || streamCount != 3 || !u.slow.Load() || u.current.Load().Event != 6 {
		t.Fatal("slow resubscription")
	}
	u.logout(ctx)
	s := m.rotate()
	if s.fail != 2 || s.errors["social/view/INVALID_PHASE"] != 2 || s.counts["slow_detached"] != 1 || s.counts["resynced"] != 2 || s.actions["logout"] != 1 {
		t.Fatal("unexpected failures")
	}
	raw, _ := json.Marshal(s.result("test", time.Now()))
	for _, secret := range []string{"test-password", "fake", "isolated", "容量测试", csrf} {
		if strings.Contains(string(raw), secret) {
			t.Fatal("private payload in metrics")
		}
	}
}
func TestTradePairAndTerms(t *testing.T) {
	m := &meter{}
	m.rotate()
	sides := []side{{ID: "a"}, {ID: "b"}}
	phase, key, revision := "idle", "", 0
	commands := 0
	makePeer := func(index int) *user {
		var u *user
		u = makeUser(mock(func(r *http.Request) *http.Response {
			u.last = time.Time{}
			if r.URL.Path == "/api/social/view" {
				v := fields{"self": u.id, "from": "a", "sides": sides, "id": key, "phase": phase, "revision": revision}
				if commands == 8 {
					v["history"] = []fields{{"id": key, "sides": sides}}
				}
				return reply(fields{"trade": v})
			}
			var b fields
			if r.URL.Path != "/api/trade" || json.NewDecoder(r.Body).Decode(&b) != nil {
				t.Fatal("unexpected command")
			}
			if commands > 0 && (b["trade_version"] != float64(revision) || b["key"] != key) {
				t.Fatal("wrong terms")
			}
			switch b["action"] {
			case "invite":
				key = "deal"
				phase = "invited"
				revision++
			case "accept":
				phase = "open"
				revision++
			case "offer":
				amount := []int64{3, 1}[index]
				if b["offer"].(map[string]any)["gp"] != float64(amount) {
					t.Fatal("unexpected amount")
				}
				sides[index].GP = amount
				revision++
			case "lock":
				sides[index].Locked = true
			case "confirm":
				sides[index].Confirmed = true
			default:
				t.Fatal("unexpected trade command")
			}
			commands++
			return reply(fields{"request_id": b["request_id"]})
		}), m)
		u.id = sides[index].ID
		u.epoch = 9
		u.current.Store(ready(u.id, 3))
		return u
	}
	a, b := makePeer(0), makePeer(1)
	if !transact(context.Background(), a, b) || commands != 8 || revision != 4 {
		t.Fatal("failed normal trade")
	}
	if pair(sides, "a", "outsider", 3, 1) || pair(sides, "a", "b", 2, 1) {
		t.Fatal("unexpected terms accepted")
	}
	sides[0].Items = []json.RawMessage{json.RawMessage("{}")}
	if pair(sides, "a", "b", 3, 1) {
		t.Fatal("unexpected asset")
	}
}
func TestErrorRedactionAndRedirect(t *testing.T) {
	m := &meter{}
	m.rotate()
	attempts := 0
	u := makeUser(mock(func(r *http.Request) *http.Response {
		attempts++
		out := reply(fields{"code": "sensitive", "text": "private"})
		out.StatusCode = 307
		out.Header.Set("Location", "https://invalid.example/other")
		return out
	}), m)
	if u.call(context.Background(), "state", nil, &snapshot{}) || attempts != 1 {
		t.Fatal("redirect followed")
	}
	raw, _ := json.Marshal(m.s.result("test", time.Now()))
	if strings.Contains(string(raw), "sensitive") || strings.Contains(string(raw), "private") || !strings.Contains(string(raw), "http_307") {
		t.Fatal("error redaction")
	}
}

func TestSoakLimit(t *testing.T) {
	o := options{n: 50, pets: 3, layout: "same", phases: "baseline,move", duration: 5 * time.Minute, repeat: 145, file: "fixtures", p95: 2 * time.Second, lag: 3 * time.Second}
	if !o.valid() {
		t.Fatal("bounded soak rejected")
	}
	o.repeat = 0
	if o.valid() {
		t.Fatal("zero cycles")
	}
	o.repeat = 145
	for _, bad := range []int{10, 100, 300} {
		o.n = bad
		if o.valid() {
			t.Fatal("unsafe repeated load")
		}
	}
	o.n = 50
	o.phases = "trade"
	if o.valid() {
		t.Fatal("unbounded transactions")
	}
}
