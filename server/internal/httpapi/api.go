// Package httpapi is the browser boundary.
package httpapi

import (
	"bytes"
	"context"
	"crypto/rand"
	"crypto/subtle"
	"encoding/hex"
	"encoding/json"
	"io"
	"mime"
	"net/http"
	"slices"
	"strconv"
	"strings"
	"time"
	"unicode/utf8"

	"lrmm/internal/session"
	"lrmm/internal/store"
)

type API struct {
	InstallationID  string // public scope for device-local preferences only
	ContentID       string // fingerprint of the catalog verified at server startup
	addr, sid, csrf string
	service         *session.Service
	site            http.Handler
	ping            func(context.Context) error
}

func New(addr string, service *session.Service, site http.Handler, ping func(context.Context) error) *API {
	prefix := "lrmm_s1_" + addr[strings.LastIndex(addr, ":")+1:]
	return &API{
		addr: addr, sid: prefix + "_sid", csrf: prefix + "_csrf",
		service: service, site: site, ping: ping,
	}
}

func send(w http.ResponseWriter, status int, body any) {
	w.Header().Set("Content-Type", "application/json; charset=utf-8")
	w.WriteHeader(status)
	json.NewEncoder(w).Encode(body)
}

func reject(w http.ResponseWriter, status int, code string) {
	send(w, status, map[string]any{"code": code, "committed": false})
}

func cookie(r *http.Request, key string) string {
	c, err := r.Cookie(key)
	if err != nil {
		return ""
	}
	return c.Value
}

func set(w http.ResponseWriter, r *http.Request, key, value string) {
	c := &http.Cookie{Name: key, Value: value, Path: "/api/", HttpOnly: true, Secure: r.TLS != nil, SameSite: http.SameSiteStrictMode}
	if value == "" {
		c.MaxAge = -1
	}
	http.SetCookie(w, c)
}

func (a *API) rotateCSRF(w http.ResponseWriter, r *http.Request) string {
	var nonce [32]byte
	rand.Read(nonce[:])
	csrf := hex.EncodeToString(nonce[:])
	set(w, r, a.csrf, csrf)
	return csrf
}

var fields = map[string][]string{
	"/api/guild":                {"epoch", "entry_generation", "request_id", "action", "key", "target", "target_name", "guild_version", "title", "text"},
	"/api/trade":                {"epoch", "entry_generation", "request_id", "action", "key", "target", "trade_version", "offer"},
	"/api/party":                {"epoch", "entry_generation", "request_id", "action", "key", "target", "target_name", "mode", "party_version"},
	"/api/social/view":          {"epoch", "entry_generation", "before"},
	"/api/social":               {"epoch", "entry_generation", "request_id", "action", "target", "channel", "text", "scope"},
	"/api/npc":                  {"epoch", "entry_generation", "action", "target", "branch", "contact_revision"},
	"/api/game":                 {"epoch", "version", "entry_generation", "contact_revision", "asset_version", "request_id", "action", "members", "target", "amount", "npc", "quote", "price", "confirm", "slot", "lines", "other", "key", "mode"},
	"/api/move":                 {"epoch", "version", "entry_generation", "input_seq", "action", "x", "y", "destination", "target", "members"},
	"/api/login":                {"account", "password", "request_id"},
	"/api/characters/templates": {"epoch", "selection_id"},
	"/api/characters/create":    {"epoch", "version", "selection_id", "request_id", "slot", "template", "name"},
	"/api/characters/select":    {"epoch", "version", "selection_id", "request_id", "slot", "character_id"},
	"/api/characters/cancel":    {"epoch", "version", "selection_id", "request_id"},
	"/api/logout":               {"epoch", "version", "request_id", "entry_generation"},
}
var retired = map[string]bool{
	"/api/arm": true, "/api/delay": true, "/api/fault": true, "/api/resync": true,
	"/api/shop/buy-one": true, "/api/teleporter": true, "/api/quests/npc300-guidance": true, "/api/quests/tree-handoff": true,
}

// Reject duplicate keys, nulls, trailing data and out-of-scope fields before
// computing idempotency digests. No request bodies enter diagnostics.
func decode(raw []byte, allowed []string, req *session.Request) bool {
	if !utf8.Valid(raw) {
		return false
	}
	d := json.NewDecoder(bytes.NewReader(raw))
	first, err := d.Token()
	if err != nil || first != json.Delim('{') {
		return false
	}
	keys := map[string]bool{}
	for d.More() {
		key, err := d.Token()
		k, ok := key.(string)
		if err != nil || !ok || keys[k] || !slices.Contains(allowed, k) {
			return false
		}
		keys[k] = true
		var v json.RawMessage
		if d.Decode(&v) != nil || string(v) == "null" {
			return false
		}
		if k == "offer" && !validOffer(v, false) {
			return false
		}
		if k == "lines" {
			var lines []json.RawMessage
			if json.Unmarshal(v, &lines) != nil || len(lines) < 1 || len(lines) > 80 {
				return false
			}
			for _, line := range lines {
				if !validLine(line) {
					return false
				}
			}
		}
	}
	if json.Unmarshal(raw, req) != nil {
		return false
	}
	if keys["members"] {
		switch req.Action {
		case "pet_group_move":
			if keys["target"] || keys["destination"] || len(req.Members) < 1 || len(req.Members) > 3 || !slices.Contains(allowed, "input_seq") {
				return false
			}
		case "group_move":
			if keys["target"] || keys["destination"] || len(req.Members) < 2 || len(req.Members) > 4 || req.Members[0] != "hero" || !slices.Contains(allowed, "input_seq") {
				return false
			}
		case "group_attack":
			if !slices.Contains(allowed, "asset_version") || req.Target == "" || len(req.Members) < 2 || len(req.Members) > 4 || slices.Contains(req.Members[1:], "hero") {
				return false
			}
		default:
			return false
		}
		for i, member := range req.Members {
			if member == "" || slices.Contains(req.Members[:i], member) {
				return false
			}
		}
	} else if req.Action == "pet_group_move" || req.Action == "group_move" || req.Action == "group_attack" {
		return false
	}
	return true
}

// Only exact, unique field names enter a trade digest, including each item.
func validOffer(raw json.RawMessage, item bool) bool {
	d := json.NewDecoder(bytes.NewReader(raw))
	if t, err := d.Token(); err != nil || t != json.Delim('{') {
		return false
	}
	allowed := []string{"gp", "items", "pets"}
	if item {
		allowed = []string{"id", "qty"}
	}
	seen := map[string]bool{}
	for d.More() {
		token, err := d.Token()
		key, ok := token.(string)
		if err != nil || !ok || seen[key] || !slices.Contains(allowed, key) {
			return false
		}
		seen[key] = true
		var x json.RawMessage
		if d.Decode(&x) != nil || string(x) == "null" {
			return false
		}
		if key == "items" || key == "pets" {
			var rows []json.RawMessage
			if json.Unmarshal(x, &rows) != nil || len(rows) > 80 || key == "pets" && len(rows) > 20 {
				return false
			}
			for _, r := range rows {
				if string(r) == "null" || key == "items" && !validOffer(r, true) {
					return false
				}
			}
		}
	}
	return len(seen) == len(allowed)
}

// Validate line-level keys too. A repeated quantity must not be silently
// overwritten before hashing a cart.
func validLine(raw json.RawMessage) bool {
	d := json.NewDecoder(bytes.NewReader(raw))
	if token, err := d.Token(); err != nil || token != json.Delim('{') {
		return false
	}
	seen := map[string]bool{}
	for d.More() {
		token, err := d.Token()
		key, ok := token.(string)
		if err != nil || !ok || seen[key] || !slices.Contains([]string{"id", "slot", "qty", "price", "kind"}, key) {
			return false
		}
		seen[key] = true
		var value json.RawMessage
		if d.Decode(&value) != nil || string(value) == "null" {
			return false
		}
		if key == "kind" {
			var kind int
			if json.Unmarshal(value, &kind) != nil || kind <= 0 {
				return false
			}
		}
	}
	return seen["slot"] && seen["qty"] && seen["price"]
}

func (a *API) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	h := w.Header()
	h.Set("X-Content-Type-Options", "nosniff")
	h.Set("Cross-Origin-Resource-Policy", "same-origin")
	h.Set("Referrer-Policy", "no-referrer")
	origin := "http://" + a.addr
	if r.TLS != nil {
		origin = "https://" + a.addr
	}
	if r.Host != a.addr || (r.Header.Get("Origin") != "" && r.Header.Get("Origin") != origin) {
		reject(w, 403, "BAD_ORIGIN")
		return
	}
	path := r.URL.Path
	if path != "/healthz" && !strings.HasPrefix(path, "/api/") {
		a.site.ServeHTTP(w, r)
		return
	}
	h.Set("Cache-Control", "no-store")
	if r.URL.RawQuery != "" || r.URL.RawPath != "" {
		reject(w, 400, "INVALID_URL")
		return
	}
	if site := r.Header.Get("Sec-Fetch-Site"); site != "" && site != "same-origin" && site != "none" {
		reject(w, 403, "BAD_ORIGIN")
		return
	}
	token := cookie(r, a.sid)
	ctx, cancel := context.WithTimeout(r.Context(), 10*time.Second)
	defer cancel()
	if id, ok := strings.CutPrefix(path, "/api/operations/"); ok {
		if r.Method != "GET" {
			reject(w, 405, "METHOD")
			return
		}
		result := a.service.Operation(ctx, token, id)
		send(w, result.Status, result.Body)
		return
	}
	switch path {
	case "/healthz", "/api/config", "/api/state", "/api/workshop", "/api/pet-guide", "/api/events":
		if r.Method != "GET" {
			reject(w, 405, "METHOD")
			return
		}
		a.read(ctx, w, r, token)
		return
	}
	if retired[path] {
		reject(w, 404, "NOT_FOUND")
		return
	}
	allowed, ok := fields[path]
	if !ok {
		reject(w, 501, "UNAVAILABLE")
		return
	}
	if r.Method != "POST" {
		reject(w, 405, "METHOD")
		return
	}
	csrf := cookie(r, a.csrf)
	if r.Header.Get("Origin") != origin || len(csrf) != 64 || subtle.ConstantTimeCompare([]byte(csrf), []byte(r.Header.Get("X-CSRF-Token"))) != 1 {
		reject(w, 403, "CSRF")
		return
	}
	if t, _, err := mime.ParseMediaType(r.Header.Get("Content-Type")); err != nil || t != "application/json" {
		reject(w, 415, "JSON_REQUIRED")
		return
	}
	raw, err := io.ReadAll(http.MaxBytesReader(w, r.Body, 8192))
	var req session.Request
	if err != nil || !decode(raw, allowed, &req) {
		reject(w, 400, "INVALID_REQUEST")
		return
	}
	if path == "/api/login" {
		if token != "" {
			state := a.service.State(ctx, token)
			if state.Status == 200 {
				reject(w, 409, "ALREADY_ACTIVE")
				return
			}
			if state.Status != 401 {
				send(w, state.Status, state.Body)
				return
			}
		}
		sid, result := a.service.Login(ctx, req)
		if result.Status == 200 {
			set(w, r, a.sid, sid)
			a.rotateCSRF(w, r)
		}
		send(w, result.Status, result.Body)
		return
	}
	result := a.service.Action(ctx, token, path, req)
	if (path == "/api/logout" || path == "/api/characters/cancel") && result.Status == 200 && !result.Replayed() {
		set(w, r, a.sid, "")
	}
	send(w, result.Status, result.Body)
}

func (a *API) read(ctx context.Context, w http.ResponseWriter, r *http.Request, token string) {
	if a.ContentID != "" && (r.URL.Path == "/api/config" || r.URL.Path == "/api/state") {
		// EventSource hides HTTP status. The state probe must identify the
		// current catalog even when a restart invalidated the previous lease.
		w.Header().Set("X-LRMM-Content", a.ContentID)
	}
	switch r.URL.Path {
	case "/healthz":
		if a.ping(ctx) != nil {
			reject(w, 503, "UNHEALTHY")
			return
		}
		send(w, 200, map[string]any{"ok": true, "schema": store.Schema, "mode": "remake"})
	case "/api/config":
		csrf := cookie(r, a.csrf)
		if _, err := hex.DecodeString(csrf); len(csrf) != 64 || err != nil {
			csrf = a.rotateCSRF(w, r)
		}
		send(w, 200, map[string]any{
			"csrf": csrf, "schema": store.Schema, "mode": "remake", "phase": "offline",
			"installation_id": a.InstallationID,
			"environment":     "local-test", "features": []string{"characters", "enter057"},
		})
	case "/api/pet-guide":
		result := a.service.PetGuide(ctx, token)
		send(w, result.Status, result.Body)
	case "/api/workshop":
		result := a.service.Workshop(ctx, token)
		send(w, result.Status, result.Body)
	case "/api/state":
		result := a.service.State(ctx, token)
		send(w, result.Status, result.Body)
	case "/api/events":
		events, stop, err := a.service.Subscribe(ctx, token)
		if err != nil {
			send(w, err.Status, err.Body)
			return
		}
		defer stop()
		stream(w, r, events)
	}
}

func stream(w http.ResponseWriter, r *http.Request, events <-chan session.Event) {
	h := w.Header()
	h.Set("Content-Type", "text/event-stream")
	h.Set("X-Accel-Buffering", "no")
	controller := http.NewResponseController(w)
	write := func(frame string) bool {
		controller.SetWriteDeadline(time.Now().Add(5 * time.Second))
		_, err := io.WriteString(w, frame)
		return err == nil && controller.Flush() == nil
	}
	if !write(": subscribed\n\n") {
		return
	}
	encoder := json.NewEncoder(w)
	var prefix [32]byte
	ticker := time.NewTicker(10 * time.Second)
	defer ticker.Stop()
	for {
		select {
		case <-r.Context().Done():
			return
		case <-ticker.C:
			if !write(": heartbeat\n\n") {
				return
			}
		case e, ok := <-events:
			if !ok {
				return
			}
			// Encode directly into the response buffer. Encoder terminates the
			// single data line with a newline. One more newline commits the frame.
			controller.SetWriteDeadline(time.Now().Add(5 * time.Second))
			head := append(prefix[:0], "id: "...)
			head = strconv.AppendInt(head, e.ID, 10)
			head = append(head, "\ndata: "...)
			if _, err := w.Write(head); err != nil || encoder.Encode(e) != nil {
				return
			}
			if _, err := io.WriteString(w, "\n"); err != nil || controller.Flush() != nil {
				return
			}
		}
	}
}
