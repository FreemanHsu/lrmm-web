// Command s7f measures the isolated e2e server. It does not create identities,
// change fixture locations, or accept an alternate server address.
// Build from server with go build -o ../var/s7/load ./acceptance/s7f.
// Credentials: mode 0600 JSON array of {account,password,x,y}. Each account
// owns one fixture hero. x,y is a reachable second cell within three steps.
// Adjacent pairs must be co-located for trade and have one free GP each.
package main

import (
	"bufio"
	"bytes"
	"context"
	"crypto/rand"
	"encoding/json"
	"errors"
	"flag"
	"io"
	"math"
	"net"
	"net/http"
	"net/http/cookiejar"
	"os"
	"os/signal"
	"slices"
	"strconv"
	"strings"
	"sync"
	"sync/atomic"
	"syscall"
	"time"
)

const spacing = 250 * time.Millisecond

type credentials struct {
	Account  string
	Password string
	X, Y     int
}
type options struct {
	file, layout, phases string
	n, pets              int
	duration, p95, lag   time.Duration
	fraction             float64
	repeat               int
}

func (o options) valid() bool {
	if !slices.Contains([]int{10, 25, 50, 100, 150, 200, 300}, o.n) || o.file == "" || o.layout != "same" && o.layout != "spread" || o.pets != 0 && o.pets != 3 ||
		o.duration < 5*time.Second || o.duration > 5*time.Minute || o.p95 <= 0 || o.lag <= 0 || o.fraction < 0 || o.fraction > 1 || math.IsNaN(o.fraction) {
		return false
	}
	if o.repeat < 1 || o.repeat > 900 || (o.repeat > 1 && (o.n != 50 || o.pets != 3 || o.phases != "baseline,move" || o.duration != 5*time.Minute)) {
		return false
	}
	seen := map[string]bool{}
	for _, p := range strings.Split(o.phases, ",") {
		if seen[p] || !slices.Contains([]string{"baseline", "move", "chat", "trade", "combat", "slow", "reconnect"}, p) {
			return false
		}
		seen[p] = true
	}
	return true
}
func accounts(file string, n int) ([]credentials, bool) {
	info, err := os.Lstat(file)
	if err != nil || !info.Mode().IsRegular() || info.Mode().Perm() != 0600 || info.Size() > 1<<20 {
		return nil, false
	}
	f, err := os.Open(file)
	if err != nil {
		return nil, false
	}
	defer f.Close()
	actual, err := f.Stat()
	if err != nil || !os.SameFile(info, actual) || actual.Mode().Perm() != 0600 {
		return nil, false
	}
	var list []credentials
	d := json.NewDecoder(io.LimitReader(f, 1<<20))
	d.DisallowUnknownFields()
	if d.Decode(&list) != nil || d.Decode(new(any)) != io.EOF || len(list) < n {
		return nil, false
	}
	seen := map[string]bool{}
	for _, c := range list[:n] {
		if c.Account == "" || seen[c.Account] || len(c.Password) < 8 || len(c.Password) > 72 || c.X < 0 || c.X > 255 || c.Y < 0 || c.Y > 255 {
			return nil, false
		}
		seen[c.Account] = true
	}
	return list[:n], true
}

// Millisecond buckets bound memory even for a busy 300-player stream.
// The last bucket represents >= 10 seconds. Peak values are not clipped.
type histogram struct {
	bins        [10001]int
	count, peak int
}

func (h *histogram) add(ms int) {
	ms = max(0, ms)
	h.count++
	h.peak = max(ms, h.peak)
	h.bins[min(ms, len(h.bins)-1)]++
}
func (h *histogram) at(p int) int {
	left := (h.count*p + 99) / 100
	for i, n := range h.bins {
		left -= n
		if left <= 0 {
			return i
		}
	}
	return h.peak
}

type fields = map[string]any

func (h *histogram) data() fields {
	return fields{"n": h.count, "p50": h.at(50), "p95": h.at(95), "p99": h.at(99), "max": h.peak}
}

type sample struct {
	began                         time.Time
	calls, fail, peakGap, slowGap int
	bytes                         int64
	latency, normal, slow         histogram
	actions, errors, counts       map[string]int
}
type meter struct {
	mu sync.Mutex
	s  *sample
}

func (m *meter) rotate() *sample {
	m.mu.Lock()
	defer m.mu.Unlock()
	prev := m.s
	m.s = &sample{began: time.Now(), actions: map[string]int{}, errors: map[string]int{}, counts: map[string]int{}}
	return prev
}
func (m *meter) count(key string) {
	m.mu.Lock()
	defer m.mu.Unlock()
	m.s.counts[key]++
}
func (m *meter) request(label, problem string, began time.Time) bool {
	m.mu.Lock()
	defer m.mu.Unlock()
	s := m.s
	s.calls++
	s.actions[label]++
	s.latency.add(int((time.Since(began) + time.Millisecond - 1) / time.Millisecond))
	if problem != "" {
		s.fail++
		s.errors[label+"/"+problem]++
	}
	return problem == ""
}
func (m *meter) frame(size, age int, slow bool) {
	m.mu.Lock()
	defer m.mu.Unlock()
	s := m.s
	s.bytes += int64(size)
	if slow {
		s.slow.add(age)
	} else {
		s.normal.add(age)
	}
}
func (m *meter) gap(n int, slow bool) {
	m.mu.Lock()
	defer m.mu.Unlock()
	if slow {
		m.s.slowGap = max(m.s.slowGap, n)
	} else {
		m.s.peakGap = max(m.s.peakGap, n)
	}
}
func (s *sample) result(name string, ended time.Time) fields {
	elapsed := max(.001, ended.Sub(s.began).Seconds())
	return fields{"phase": name, "started_utc": s.began.UTC(), "finished_utc": ended.UTC(), "seconds": elapsed, "requests": s.calls, "success": s.calls - s.fail, "fail": s.fail,
		"requests_per_second": float64(s.calls) / elapsed, "actions": s.actions, "errors": s.errors, "counts": s.counts,
		"latency_ms": s.latency.data(), "frames": s.normal.count + s.slow.count, "frame_payload_bytes": s.bytes,
		"frames_per_second": float64(s.normal.count+s.slow.count) / elapsed, "frame_age_ms": s.normal.data(), "slow_age_ms": s.slow.data(),
		"max_snapshot_gap": s.peakGap, "slow_snapshot_gap": s.slowGap}
}
func (s *sample) stop(o options) string {
	switch {
	case s.counts["stream_dropped"] > 0:
		return "stream_dropped"
	case s.counts["inactive_player"] > 0:
		return "inactive_player"
	case s.calls == 0:
		return "no_requests"
	case float64(s.fail)/float64(s.calls) > o.fraction:
		return "error_rate"
	case time.Duration(s.latency.at(95))*time.Millisecond > o.p95:
		return "http_p95"
	case time.Duration(s.normal.at(95))*time.Millisecond > o.lag:
		return "frame_lag"
	case s.counts["stream_gap"]+s.counts["invalid_frame"]+s.counts["resync_failed"]+s.counts["unexpected_peer"] > 0:
		return "integrity"
	}
	return ""
}

type cell [2]int

func distance(a, b cell) int { return max(a[0]-b[0], b[0]-a[0], a[1]-b[1], b[1]-a[1]) }

type snapshot struct {
	Epoch, Version int64
	Entry          int64 `json:"entry_generation"`
	Event          int64 `json:"last_event_id"`
	Selection      int64 `json:"selection_id"`
	Ready          bool
	Phase          string
	Characters     []struct {
		ID   string
		Slot int
	}
	World struct {
		Map    string
		Player struct {
			ID   string
			Cell cell
		}
		Motion struct {
			Seq    int64 `json:"input_seq"`
			Moving bool
		}
		Clock struct {
			Tick int64 `json:"server_tick"`
		}
		Game struct {
			Version int64
			Target  string
		}
		Pets     []struct{}
		Monsters []struct {
			ID   string
			HP   int
			Cell cell
		}
	}
}
type user struct {
	client     *http.Client
	meter      *meter
	csrf, id   string
	epoch, seq int64
	home, goal cell
	current    atomic.Pointer[snapshot]
	read       atomic.Int64
	slow       atomic.Bool
	last       time.Time
	detached   bool // last HTTP response, owned by the command goroutine
	cancel     context.CancelFunc
	done       chan struct{}
}

func makeUser(rt http.RoundTripper, m *meter) *user {
	jar, _ := cookiejar.New(nil)
	return &user{client: &http.Client{Transport: rt, Jar: jar, CheckRedirect: func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }}, meter: m}
}
func wait(ctx context.Context, d time.Duration) bool {
	if d <= 0 {
		return ctx.Err() == nil
	}
	select {
	case <-ctx.Done():
		return false
	case <-time.After(d):
		return true
	}
}
func (u *user) pace(ctx context.Context) bool {
	if !wait(ctx, time.Until(u.last.Add(spacing))) {
		return false
	}
	u.last = time.Now()
	return true
}
func request(ctx context.Context, path, csrf string, body fields) *http.Request {
	method := "GET"
	var raw []byte
	if body != nil {
		method = "POST"
		raw, _ = json.Marshal(body)
	}
	r, _ := http.NewRequestWithContext(ctx, method, origin+"/api/"+path, bytes.NewReader(raw))
	if body != nil {
		r.Header.Set("Content-Type", "application/json")
		r.Header.Set("Origin", origin)
		r.Header.Set("X-CSRF-Token", csrf)
	}
	return r
}
func failure(err error) string {
	var e net.Error
	if errors.As(err, &e) && e.Timeout() {
		return "timeout"
	}
	if errors.Is(err, context.Canceled) {
		return "canceled"
	}
	return "transport"
}

// Only fixed error categories are emitted. Never print a raw response,
// a request, a cookie, an error string or a user-controlled metric label.
func problem(status int, raw []byte) string {
	var result struct{ Code string }
	json.Unmarshal(raw, &result)
	switch result.Code {
	case "STALE_ASSETS", "STALE_ENTRY", "STALE_INPUT", "INVALID_TARGET", "TRADE_STALE", "TRADE_BUSY", "TRADE_RANGE", "TRADE_DENIED", "SESSION_EXPIRED", "RATE_LIMITED", "INVALID_PHASE", "STORAGE_UNAVAILABLE", "NO_ROUTE", "BLOCKED", "AUTH_FAILED", "ALREADY_ACTIVE":
		return result.Code
	}
	return "http_" + strconv.Itoa(status)
}
func (u *user) call(ctx context.Context, path string, body fields, out any) bool {
	u.detached = false
	if !u.pace(ctx) {
		return false
	}
	began := time.Now()
	label := path
	if action, ok := body["action"].(string); ok {
		label += "/" + action
	}
	ctx, cancel := context.WithTimeout(ctx, 10*time.Second)
	defer cancel()
	resp, err := u.client.Do(request(ctx, path, u.csrf, body))
	if err != nil {
		return u.meter.request(label, failure(err), began)
	}
	defer resp.Body.Close()
	raw, err := io.ReadAll(io.LimitReader(resp.Body, 4<<20))
	reason := ""
	switch {
	case err != nil:
		reason = failure(err)
	case resp.StatusCode < 200 || resp.StatusCode >= 300:
		reason = problem(resp.StatusCode, raw)
	case out != nil && json.Unmarshal(raw, out) != nil:
		reason = "invalid_json"
	case out == nil:
		var ack struct {
			Request string `json:"request_id"`
			Seq     int64  `json:"input_seq"`
			Revoked bool
		}
		if json.Unmarshal(raw, &ack) != nil {
			reason = "invalid_json"
		} else if path == "logout" || path == "characters/cancel" {
			if !ack.Revoked {
				reason = "not_revoked"
			}
		} else if path == "move" {
			if ack.Seq != body["input_seq"] {
				reason = "sequence"
			}
		} else if ack.Request != body["request_id"] {
			reason = "ack"
		}
	}
	u.detached = path == "social/view" && reason == "INVALID_PHASE"
	return u.meter.request(label, reason, began)
}

func (u *user) accept(s *snapshot) bool {
	if s.Epoch != u.epoch || s.Event <= 0 || s.Version <= 0 || s.Ready && s.World.Player.ID != u.id {
		return false
	}
	for {
		prev := u.current.Load()
		if prev != nil && prev.Event >= s.Event {
			return true
		}
		if u.current.CompareAndSwap(prev, s) {
			return true
		}
	}
}
func (u *user) state(ctx context.Context, probe bool) bool {
	var s snapshot
	if !u.call(ctx, "state", nil, &s) || !s.Ready || !u.accept(&s) {
		return false
	}
	if probe {
		u.meter.gap(int(s.Event-u.read.Load()), u.slow.Load())
	}
	u.seq = max(s.World.Motion.Seq, u.seq)
	return true
}
func (u *user) markRead(id int64) {
	for n := u.read.Load(); id > n; n = u.read.Load() {
		if u.read.CompareAndSwap(n, id) {
			return
		}
	}
}
func (u *user) consume(ctx context.Context, r io.Reader) {
	scanner := bufio.NewScanner(r)
	scanner.Buffer(make([]byte, 65536), 4<<20)
	var prev, id int64
	for scanner.Scan() {
		if ctx.Err() != nil {
			return
		}
		line := scanner.Bytes()
		if bytes.HasPrefix(line, []byte("id: ")) {
			id, _ = strconv.ParseInt(string(line[4:]), 10, 64)
			continue
		}
		data, ok := bytes.CutPrefix(line, []byte("data: "))
		if !ok {
			continue
		}
		var event struct {
			ID, Epoch int64
			State     snapshot
		}
		if json.Unmarshal(data, &event) != nil || event.Epoch != u.epoch || event.ID != id || id != event.State.Event {
			u.meter.count("invalid_frame")
			return
		}
		if prev != 0 && prev+1 != id {
			u.meter.count("stream_gap")
			return
		}
		if !u.accept(&event.State) {
			u.meter.count("invalid_frame")
			return
		}
		prev = id
		u.markRead(id)
		slow := u.slow.Load()
		if tick := event.State.World.Clock.Tick; tick > 0 {
			u.meter.frame(len(data), int(time.Now().UnixMilli()-tick), slow)
		}
		if slow && !wait(ctx, 600*time.Millisecond) {
			return
		}
	}
}
func (u *user) subscribe(ctx context.Context) bool {
	if !u.pace(ctx) {
		return false
	}
	began := time.Now()
	stream, cancel := context.WithCancel(ctx)
	r := request(stream, "events", u.csrf, nil)
	r.Header.Set("Accept", "text/event-stream")
	resp, err := u.client.Do(r)
	if err != nil {
		cancel()
		return u.meter.request("events", failure(err), began)
	}
	if resp.StatusCode != 200 || !strings.HasPrefix(resp.Header.Get("Content-Type"), "text/event-stream") {
		cancel()
		resp.Body.Close()
		return u.meter.request("events", "stream_rejected", began)
	}
	u.cancel = cancel
	done := make(chan struct{})
	u.done = done
	u.meter.request("events", "", began)
	go func() {
		defer close(done)
		defer resp.Body.Close()
		u.consume(stream, resp.Body)
		if stream.Err() == nil {
			if u.slow.Load() {
				u.meter.count("slow_dropped")
			} else {
				u.meter.count("stream_dropped")
			}
		}
	}()
	return true
}
func (u *user) disconnect() {
	if u.cancel != nil {
		u.cancel()
		<-u.done
		u.cancel = nil
		u.done = nil
	}
}
func (u *user) reconnect(ctx context.Context) bool {
	return u.resubscribe(ctx, false)
}

func (u *user) resubscribe(ctx context.Context, slow bool) bool {
	u.disconnect()
	u.slow.Store(slow)
	u.meter.count("disconnect")
	if !wait(ctx, 600*time.Millisecond) || !u.subscribe(ctx) || !u.state(ctx, false) {
		u.meter.count("resync_failed")
		return false
	}
	u.markRead(u.current.Load().Event)
	u.meter.count("resynced")
	return true
}
func (u *user) config(ctx context.Context) bool {
	var c struct{ Mode, Environment, CSRF string }
	if !u.call(ctx, "config", nil, &c) || c.Mode != "remake" || c.Environment != "local-test" || len(c.CSRF) != 64 {
		return false
	}
	u.csrf = c.CSRF
	return true
}
func (u *user) login(ctx context.Context, c credentials) bool {
	var initial snapshot
	if !u.config(ctx) || !u.call(ctx, "login", fields{"account": c.Account, "password": c.Password, "request_id": rand.Text()}, &initial) {
		return false
	}
	u.epoch = initial.Epoch
	u.current.Store(&initial)
	if !u.config(ctx) || initial.Phase != "selecting" || len(initial.Characters) != 1 {
		return false
	}
	hero := initial.Characters[0]
	u.id = hero.ID
	u.read.Store(initial.Event)
	if !u.subscribe(ctx) {
		return false
	}
	selectBody := fields{"epoch": u.epoch, "version": initial.Version, "selection_id": initial.Selection, "request_id": rand.Text(), "slot": hero.Slot, "character_id": hero.ID}
	if !u.call(ctx, "characters/select", selectBody, nil) || !u.state(ctx, false) {
		return false
	}
	u.home = u.current.Load().World.Player.Cell
	u.goal = cell{c.X, c.Y}
	return true
}
func (u *user) logout(ctx context.Context) {
	u.disconnect()
	s := u.current.Load()
	if s == nil {
		return
	}
	b := fields{"epoch": u.epoch, "version": s.Version, "request_id": rand.Text()}
	if s.Ready {
		b["entry_generation"] = s.Entry
		u.call(ctx, "logout", b, nil)
	} else if s.Phase == "selecting" {
		b["selection_id"] = s.Selection
		u.call(ctx, "characters/cancel", b, nil)
	}
}
func (u *user) fields() fields {
	return fields{"epoch": u.epoch, "entry_generation": u.current.Load().Entry}
}
func (u *user) checkMovement(before int64, moved bool) {
	if !moved || u.read.Load() <= before {
		u.meter.count("inactive_player")
	} else {
		u.meter.count("active_players")
	}
}

func (u *user) move(ctx context.Context, to cell) bool {
	s := u.current.Load()
	u.seq = max(u.seq, s.World.Motion.Seq) + 1
	b := u.fields()
	b["version"], b["input_seq"], b["action"], b["x"], b["y"] = s.Version, u.seq, "move", to[0], to[1]
	if u.call(ctx, "move", b, nil) {
		u.meter.count("move_accepted")
		return true
	}
	return false
}
func (u *user) attack(ctx context.Context, index int) {
	s := u.current.Load()
	if s.World.Game.Target != "" {
		u.meter.count("already_fighting")
		return
	}
	mobs := s.World.Monsters
	for j := range mobs {
		mob := mobs[(index+j)%len(mobs)]
		if mob.HP <= 0 || distance(mob.Cell, s.World.Player.Cell) > 5 {
			continue
		}
		b := u.fields()
		b["version"], b["asset_version"], b["request_id"], b["action"], b["target"] = s.Version, s.World.Game.Version, rand.Text(), "attack", mob.ID
		if u.call(ctx, "game", b, nil) {
			u.meter.count("attack_started")
		}
		return
	}
	u.meter.count("no_target")
}
func (u *user) chat(ctx context.Context) {
	b := u.fields()
	b["action"], b["channel"], b["request_id"], b["text"] = "send", "world", rand.Text(), "容量测试"
	if u.call(ctx, "social", b, nil) {
		u.meter.count("chat_sent")
	}
}

type side struct {
	ID                string `json:"character_id"`
	GP                int64
	Items, Pets       []json.RawMessage
	Locked, Confirmed bool
}
type deal struct {
	ID, Self, From, Phase string
	Revision              int64
	Sides                 []side
	History               []struct {
		ID    string
		Sides []side
	}
}

func (u *user) page(ctx context.Context) (deal, bool) {
	var v struct{ Trade deal }
	ok := u.call(ctx, "social/view", u.fields(), &v)
	return v.Trade, ok
}

// A slow reader may still have buffered frames after the server has
// detached it. Keep the rejected request in the error rate and renew
// the stream immediately, with the same per-frame delay. Never retry a
// write, or change the behavior of ordinary subscribers.
func (u *user) pollSocial(ctx context.Context, slow bool) bool {
	if _, ok := u.page(ctx); !ok && slow && u.detached {
		u.meter.count("slow_detached")
		return u.resubscribe(ctx, true)
	}
	return true
}

func pair(sides []side, a, b string, gpA, gpB int64) bool {
	if len(sides) != 2 || a == b {
		return false
	}
	if sides[0].ID == b {
		a, b = b, a
		gpA, gpB = gpB, gpA
	}
	return sides[0].ID == a && sides[1].ID == b && sides[0].GP == gpA && sides[1].GP == gpB &&
		len(sides[0].Items)+len(sides[0].Pets)+len(sides[1].Items)+len(sides[1].Pets) == 0
}

// One completed trade per adjacent pair, no third-party offers or retries.
// Read the live version at every step. Locks and confirmations need not bump it.
func transact(ctx context.Context, a, b *user) bool {
	var key string
	var ga, gb int64
	for i, action := range []string{"invite", "accept", "offer", "offer", "lock", "lock", "confirm", "confirm"} {
		u := a
		if i%2 == 1 {
			u = b
		}
		v, ok := u.page(ctx)
		if !ok {
			return false
		}
		cmd := u.fields()
		cmd["action"], cmd["request_id"] = action, rand.Text()
		if action == "invite" {
			if v.Phase != "idle" || v.Self != a.id {
				return false
			}
			cmd["target"] = b.id
		} else {
			if i == 1 {
				key = v.ID
			}
			if v.Self != u.id || v.ID != key || key == "" || v.From != a.id || !pair(v.Sides, a.id, b.id, ga, gb) {
				a.meter.count("unexpected_peer")
				return false
			}
			if i == 1 && v.Phase != "invited" || i > 1 && v.Phase != "open" {
				return false
			}
			cmd["key"], cmd["trade_version"] = key, v.Revision
			if action == "offer" {
				// Force a non-zero transfer so both GP ledgers are exercised.
				amount := int64(1)
				if u == a {
					amount = 3
					ga = amount
				} else {
					gb = amount
				}
				cmd["offer"] = fields{"gp": amount, "items": []string{}, "pets": []string{}}
			}
			if action == "confirm" && (!v.Sides[0].Locked || !v.Sides[1].Locked) {
				return false
			}
		}
		if !u.call(ctx, "trade", cmd, nil) {
			return false
		}
	}
	for _, u := range []*user{a, b} {
		v, ok := u.page(ctx)
		if !ok || v.Self != u.id || !slices.ContainsFunc(v.History, func(h struct {
			ID    string
			Sides []side
		}) bool {
			return h.ID == key && pair(h.Sides, a.id, b.id, 3, 1)
		}) {
			return false
		}
	}
	return true
}

func parallel(n, limit int, fn func(int)) {
	var wg sync.WaitGroup
	sem := make(chan struct{}, limit)
	for i := range n {
		sem <- struct{}{}
		wg.Add(1)
		go func() { defer wg.Done(); defer func() { <-sem }(); fn(i) }()
	}
	wg.Wait()
}
func phase(ctx context.Context, name string, users []*user, d time.Duration) {
	n := len(users)
	start := time.Now()
	end := start.Add(d)
	if name == "trade" {
		parallel(n/2, n, func(i int) {
			if !wait(ctx, time.Duration(i)*time.Second/time.Duration(n)) {
				return
			}
			if transact(ctx, users[i*2], users[i*2+1]) {
				users[0].meter.count("trades_verified")
			} else {
				users[0].meter.count("trade_failed")
			}
		})
	}
	parallel(n, n, func(i int) {
		u := users[i]
		slow := name == "slow" && i%10 == 0
		u.slow.Store(slow)
		if !wait(ctx, time.Duration(i)*time.Second/time.Duration(n)) {
			return
		}
		if name == "reconnect" && !u.reconnect(ctx) {
			return
		}
		action := 0
		before := u.read.Load()
		moved := false
		for time.Now().Before(end) && ctx.Err() == nil {
			began := time.Now()
			switch name {
			case "move", "slow", "reconnect":
				if !slow {
					goal := u.goal
					if u.current.Load().World.Player.Cell == goal {
						goal = u.home
					}
					if u.move(ctx, goal) {
						moved = true
					}
				}
			case "chat":
				if (action+i)%3 == 0 {
					u.chat(ctx)
				}
			case "combat":
				u.attack(ctx, i+action)
			}
			if time.Until(end) > spacing && !u.pollSocial(ctx, slow) {
				return
			}
			action++
			if !wait(ctx, min(time.Until(end), time.Until(began.Add(1500*time.Millisecond)))) {
				return
			}
		}
		// Spread terminal probes across half a second instead of a simultaneous burst.
		if !wait(ctx, time.Until(end.Add(time.Duration(i)*500*time.Millisecond/time.Duration(n)))) {
			return
		}
		if !u.state(ctx, true) {
			u.meter.count("probe_failed")
		}
		// A /state probe does not prove that this particular SSE stream
		// delivered an event. Check before reconnect can advance read.
		if name == "move" && d == 5*time.Minute && ctx.Err() == nil {
			u.checkMovement(before, moved)
		}
		select {
		case <-u.done:
			if !slow {
				u.meter.count("lost_at_probe")
			}
			u.reconnect(ctx)
		default:
			if slow {
				u.reconnect(ctx)
			}
		}
	})
}
func fixtures(o options, users []*user) (fields, bool) {
	zones := map[string]int{}
	ready, pets := 0, 0
	ok := true
	for _, u := range users {
		s := u.current.Load()
		if s == nil || !s.Ready || s.World.Player.ID != u.id {
			ok = false
			continue
		}
		if len(s.World.Map) != 3 || strings.Trim(s.World.Map, "0123456789") != "" {
			ok = false
			continue
		}
		zones[s.World.Map]++
		ready++
		pets += len(s.World.Pets)
		if len(s.World.Pets) != o.pets || distance(u.home, u.goal) < 1 || distance(u.home, u.goal) > 3 {
			ok = false
		}
	}
	return fields{"ready": ready, "pets": pets, "map_counts": zones}, ok && (o.layout == "same" && len(zones) == 1 || o.layout == "spread" && len(zones) > 1)
}
func run(ctx context.Context, o options, list []credentials, rt http.RoundTripper) (fields, int) {
	m := &meter{}
	m.rotate()
	users := make([]*user, o.n)
	var connected atomic.Int64
	parallel(o.n, 10, func(i int) {
		u := makeUser(rt, m)
		users[i] = u
		if u.login(ctx, list[i]) {
			connected.Add(1)
		}
	})
	setup := m.rotate()
	results := fields{"simulated": o.n, "browsers": 0, "layout": o.layout, "pets_per_player": o.pets,
		"duration_seconds": o.duration.Seconds(), "setup": setup.result("setup", time.Now()),
		"thresholds": fields{"max_p95_ms": o.p95.Milliseconds(), "max_lag_ms": o.lag.Milliseconds(), "max_error_fraction": o.fraction}}
	observed, ok := fixtures(o, users)
	results["observed"] = observed
	code := 0
	var phases []fields
	if !ok || int(connected.Load()) != o.n || setup.counts["stream_dropped"]+setup.counts["invalid_frame"]+setup.counts["stream_gap"] > 0 {
		results["stop"] = "fixture_or_login"
		code = 2
	} else {
	cycles:
		for cycle := 0; cycle < o.repeat; cycle++ {
			for _, name := range strings.Split(o.phases, ",") {
				if ctx.Err() != nil {
					break
				}
				phase(ctx, name, users, o.duration)
				s := m.rotate()
				result := s.result(name, time.Now())
				phases = append(phases, result)
				if o.repeat > 1 {
					if err := json.NewEncoder(os.Stderr).Encode(result); err != nil {
						results["stop"] = "telemetry"
						code = 3
						break cycles
					}
				}
				reason := s.stop(o)
				if reason == "" && s.counts["lost_at_probe"]+s.counts["probe_failed"] > 0 {
					reason = "stream_or_probe"
				}
				if reason == "" && name == "trade" && s.counts["trades_verified"] != o.n/2 {
					reason = "trade"
				}
				if reason == "" {
					switch {
					case name == "combat" && s.counts["attack_started"] == 0:
						reason = "no_combat"
					case name == "chat" && s.counts["chat_sent"] == 0:
						reason = "no_chat"
					case (name == "move" || name == "reconnect" || name == "slow") && (s.counts["move_accepted"] == 0 || s.normal.count == 0):
						reason = "no_movement_stream"
					case name == "slow" && s.slow.count == 0:
						reason = "no_slow_frames"
					case name == "reconnect" && s.counts["resynced"] != o.n:
						reason = "reconnect"
					}
				}
				if reason != "" {
					results["stop"] = reason
					code = 3
					break cycles
				}
			}
			if ctx.Err() != nil {
				break
			}
		}
	}
	results["phases"] = phases
	cleanup, cancel := context.WithTimeout(context.Background(), 20*time.Second)
	defer cancel()
	parallel(o.n, 24, func(i int) { users[i].logout(cleanup) })
	finish := m.rotate()
	results["cleanup"] = finish.result("cleanup", time.Now())
	if code == 0 && (finish.fail != 0 || finish.actions["logout"] != o.n || finish.counts["stream_dropped"] > 0) {
		code = 3
		results["stop"] = "logout"
	}
	if ctx.Err() != nil {
		code = 130
		results["stop"] = "signal"
	}
	results["exit"] = code
	return results, code
}
func main() {
	var o options
	flag.StringVar(&o.file, "accounts", "", "0600 fixture JSON file")
	flag.IntVar(&o.n, "n", 10, "10,25,50,100,150,200 or 300")
	flag.IntVar(&o.pets, "pets", 0, "expected active companions per hero (0 or 3)")
	flag.StringVar(&o.layout, "layout", "same", "fixture layout: same or spread")
	flag.StringVar(&o.phases, "phases", "baseline,move,chat,trade,slow,reconnect,combat", "ordered phase list")
	flag.DurationVar(&o.duration, "duration", 20*time.Second, "per phase; 5s to 5m")
	flag.DurationVar(&o.p95, "max-p95", 2*time.Second, "stop after phase exceeding HTTP p95")
	flag.DurationVar(&o.lag, "max-lag", 3*time.Second, "stop after phase exceeding normal SSE age p95")
	flag.Float64Var(&o.fraction, "max-errors", .05, "maximum failed HTTP fraction")
	flag.IntVar(&o.repeat, "cycles", 1, "repeat a 50-player 5m baseline and 5m movement pair without logging out")
	flag.Parse()
	if !o.valid() || flag.NArg() != 0 {
		os.Stdout.WriteString("{\"exit\":2,\"stop\":\"invalid_options\"}\n")
		os.Exit(2)
	}
	list, ok := accounts(o.file, o.n)
	if !ok {
		os.Stdout.WriteString("{\"exit\":2,\"stop\":\"invalid_fixtures\"}\n")
		os.Exit(2)
	}
	ctx, cancel := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	transport := &http.Transport{Proxy: nil, DialContext: (&net.Dialer{Timeout: 3 * time.Second}).DialContext,
		ResponseHeaderTimeout: 10 * time.Second, IdleConnTimeout: 30 * time.Second, MaxIdleConns: o.n, MaxIdleConnsPerHost: o.n}
	report, code := run(ctx, o, list, transport)
	cancel()
	transport.CloseIdleConnections()
	if json.NewEncoder(os.Stdout).Encode(report) != nil {
		os.Exit(2)
	}
	os.Exit(code)
}
