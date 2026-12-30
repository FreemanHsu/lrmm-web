package httpapi

import (
	"bufio"
	"bytes"
	"crypto/rand"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"net/http/cookiejar"
	"net/http/httptest"
	"os"
	"path/filepath"
	"slices"
	"strings"
	"testing"
	"time"

	"github.com/jackc/pgx/v5/pgxpool"
	"golang.org/x/crypto/bcrypt"
	"lrmm/content"
	"lrmm/internal/session"
	"lrmm/internal/store"
)

func randomID() string {
	var data [6]byte
	rand.Read(data[:])
	return hex.EncodeToString(data[:])
}

func TestHTTPBoundary(t *testing.T) {
	const host = "[::1]:18801"
	a := New(host, nil, http.NotFoundHandler(), nil)
	for _, row := range []struct {
		host, path, origin, csrf, mime, body string
		status                               int
	}{
		{"localhost:18801", "/api/config", "", "", "", "", 403},
		{host, "/api/config?password=x", "", "", "", "", 400},
		{host, "/api/login", "http://127.0.0.1:18800", "", "", "", 403},
		{host, "/api/login", "http://" + host, "", "", "", 403},
		{host, "/api/login", "http://" + host, "valid", "text/plain", "{}", 415},
		{host, "/api/login", "http://" + host, "valid", "application/json", `{"account":"a","account":"b"}`, 400},
		{host, "/api/login", "http://" + host, "valid", "application/json", `{"proof":"x"}`, 400},
		{host, "/api/login", "http://" + host, "valid", "application/json", `{"account":null}`, 400},
		{host, "/api/login", "http://" + host, "valid", "application/json", strings.Repeat(" ", 8193), 400},
		{host, "/api/characters/select", "http://" + host, "valid", "application/json", `{"gold":"1"}`, 400},
		{host, "/api/move", "", "", "", "", 403},
		{host, "/api/npc", "", "", "", "", 403},
		{host, "/api/npc", "http://" + host, "valid", "application/json", `{"target":"shop","near":true}`, 400},
		{host, "/api/npc", "http://" + host, "valid", "application/json", `{"contact_revision":1,"contact_revision":2}`, 400},
		{host, "/api/npc", "http://" + host, "valid", "application/json", `{"contact_revision":"3"}`, 400},
		{host, "/api/game", "http://" + host, "valid", "application/json", `{"action":"buy","branch":"buy"}`, 400},
		{host, "/api/social", "", "", "", "", 403},
		{host, "/api/social", "http://" + host, "valid", "application/json", `{"action":"send","membership":{"1":"fake"}}`, 400},
		{host, "/api/social/view", "http://" + host, "valid", "application/json", `{"character_id":"1"}`, 400},
		{host, "/api/move", "http://" + host, "valid", "application/json", `{"speed":99}`, 400},
		{host, "/api/attack", "", "", "", "", 501},
		{host, "/api/arm", "", "", "", "", 404},
	} {
		req := httptest.NewRequest("POST", "http://"+row.host+row.path, strings.NewReader(row.body))
		req.Header.Set("Origin", row.origin)
		req.Header.Set("Content-Type", row.mime)
		csrf := strings.Repeat("a", 64)
		req.AddCookie(&http.Cookie{Name: a.csrf, Value: csrf})
		if row.csrf == "valid" {
			req.Header.Set("X-CSRF-Token", csrf)
		}
		w := httptest.NewRecorder()
		a.ServeHTTP(w, req)
		if w.Code != row.status || !strings.Contains(w.Body.String(), `"committed":false`) {
			t.Fatalf("%s %d", row.path, w.Code)
		}
	}
}

func TestSpriteAliases(t *testing.T) {
	pins, err := content.Sprites()
	if err != nil {
		t.Fatal(err)
	}
	for from, to := range map[int]int{354: 374, 355: 373, 1311: 1318, 708: 708} {
		name := fmt.Sprintf("gameplay/%d.png", from)
		file := fmt.Sprintf("gameplay/%d.png", to)
		if spriteFile(from) != file || len(pins[file]) != 64 || pins[name] != pins[file] {
			t.Fatalf("invalid atlas mapping for %d: %s", from, spriteFile(from))
		}
	}
}

func TestStaticScope(t *testing.T) {
	root := t.TempDir()
	html := `<link rel='stylesheet' href='styles/game.css'>
		<!-- <script src="src/disabled.js" defer></script> -->
		<script src="src/ui/entry.js" defer></script><script src="src/main.js" defer></script>
		<a href="src/notes.js" data-src="src/extra.js">notes</a>`
	if err := os.WriteFile(filepath.Join(root, "index.html"), []byte(html), 0600); err != nil {
		t.Fatal(err)
	}
	s := &Site{}
	s.Root, _ = os.OpenRoot(root)
	defer s.Close()
	s.files = make(map[string]bool)
	if s.prepare() == nil {
		t.Fatal("accepted missing assets")
	}
	if !s.files["styles/game.css"] || s.files["src/disabled.js"] || s.files["src/notes.js"] || s.files["src/extra.js"] {
		t.Fatal("unexpected public files from entry markup")
	}
	for path := range s.files {
		file := filepath.Join(root, webPath(path))
		if err := os.MkdirAll(filepath.Dir(file), 0700); err != nil {
			t.Fatal(err)
		}
		if err := os.WriteFile(file, []byte("ok"), 0600); err != nil {
			t.Fatal(err)
		}
	}
	// Nonempty fixtures satisfy file scope, but must never pass the production
	// map digest check. Exercise the handler separately without a Web cache.
	if site, err := Assets(root); err == nil {
		site.Close()
		t.Fatal("accepted substituted Web maps")
	} else if !strings.Contains(err.Error(), "stale asset") {
		t.Fatal(err)
	}
	if err := s.prepare(); err != nil {
		t.Fatal(err)
	}
	var classic map[string]string
	if err := json.Unmarshal(classicFiles, &classic); err != nil || len(classic["npc-assets.js"]) != 64 || len(classic["ui/npcwin.png"]) != 64 {
		t.Fatal("missing NPC or interface assets")
	}
	for _, id := range []int{1, 2, 3, 4, 5, 6, 7, 104, 105, 106, 109, 132, 133, 138, 139, 140, 141, 142, 143, 144, 145} {
		if len(classic[fmt.Sprintf("ui/qu%04d.png", id)]) != 64 {
			t.Fatalf("missing quest log card %d", id)
		}
	}
	for _, name := range []string{"QTabBarGQHighLight", "QTabBarWQHighLight"} {
		if len(classic["ui/"+name+".png"]) != 64 {
			t.Fatalf("missing quest log tab %s", name)
		}
	}
	if len(s.grids) != 81 || len(s.digests) != 245+318+2+2+len(classic) || len(s.digests["map-bgm/0.mp3"]) != 64 || len(s.digests["map-bgm/6.mp3"]) != 64 || len(s.digests["gameplay/5.png"]) != 64 || len(s.digests["gameplay-assets.js"]) != 64 {
		t.Fatal("incomplete movement or asset manifest")
	}
	for path, status := range map[string]int{
		"cores.png": 200, "708.png": 200, "374.png": 200, "373.png": 200, "1318.png": 200,
		"354.png": 404, "355.png": 404, "1311.png": 404, "mh148.an": 404,
	} {
		file := "gameplay/" + path
		w := httptest.NewRecorder()
		s.ServeHTTP(w, httptest.NewRequest("GET", "/"+file, nil))
		if w.Code != status || (len(s.digests[file]) == 64) != (status == 200) {
			t.Errorf("unexpected field sprite scope %s: %d", file, w.Code)
		}
	}
	site := s
	for path, want := range map[string]int{
		"appearance/dye-1-9-23017.png": 200, "appearance/dye-2-0-22176.png": 200,
		"character-creation/type3-head8569-rgb565.png": 200,
		"appearance/dye-1-5-23017.png":                 404, "appearance/dye-0-1-8569.png": 404,
		"character-creation/type3-head23016-rgb565.png": 404,
	} {
		w := httptest.NewRecorder()
		s.ServeHTTP(w, httptest.NewRequest("GET", "/"+path, nil))
		if w.Code != want || (len(s.digests[path]) == 64) != (want == 200) {
			t.Errorf("unexpected dye scope %s: %d", path, w.Code)
		}
	}
	files := site.Files()
	if !slices.Contains(files, "src/main.js") || !slices.Contains(files, "styles/game.css") ||
		!slices.Contains(files, "assets/map-bgm/0.mp3") || slices.Contains(files, "map-bgm/0.mp3") {
		t.Fatal("deployment must use physical asset paths")
	}
	for path, status := range map[string]int{"/npc-atlas.png": 200, "/ui/npcwin.png": 200, "/ui/items.css": 200, "/ui/hidden.png": 404, "/remake-frontier.js": 200, "/remake-frontier.png": 200, "/maps/245/world-data.js": 200, "/maps/072/movement.bin": 200, "/maps/095/world-data.js": 200, "/maps/038/movement.bin": 200, "/maps/130/ground-atlas.png": 200, "/maps/111/world-data.js": 200, "/map-bgm/9.mp3": 200, "/map-bgm/0.mp3": 200, "/map-bgm/6.mp3": 200, "/map-bgm/10.mp3": 404, "/maps/039/world-data.js": 404, "/": 200, "/index.html": 302, "/?mode=remake": 200, "/src/main.js": 200, "/styles/game.css": 200, "/src/ui/entry.js": 200, "/assets/map-bgm/0.mp3": 404, "/src/disabled.js": 404, "/src/../config.local.json": 404, "/world.json": 404, "/../config.local.json": 404, "/var/s1/test/data/PG_VERSION": 404, "/.git/config": 404, "/live-connection.js": 404, "/appearance/": 404} {
		w := httptest.NewRecorder()
		site.ServeHTTP(w, httptest.NewRequest("GET", path, nil))
		if w.Code != status || (path == "/" && w.Body.String() != html) {
			t.Errorf("asset %q %d", path, w.Code)
		}
	}
}

// Exercise the real HTTP stack, stream framing and durable lost-reply path.
// Browser tests separately drive the visible controls on the actual S1 origin.
func TestPostgresBrowserContract(t *testing.T) {
	dsn := os.Getenv("S1_TEST_DSN")
	if dsn == "" {
		t.Skip("server/s1 test enables PostgreSQL")
	}
	cfg, err := pgxpool.ParseConfig(dsn)
	if err != nil || !filepath.IsAbs(cfg.ConnConfig.Host) || cfg.ConnConfig.Database != "lrmm_s1_test" || len(cfg.ConnConfig.Fallbacks) != 0 {
		t.Fatal("wrong test database")
	}
	ctx := t.Context()
	pool, err := pgxpool.NewWithConfig(ctx, cfg)
	if err != nil {
		t.Fatal(err)
	}
	defer pool.Close()
	if err := store.Migrate(ctx, pool); err != nil {
		t.Fatal(err)
	}
	db := store.New(pool)
	name, secret := randomID(), randomID()
	hash, err := bcrypt.GenerateFromPassword([]byte(secret), bcrypt.MinCost)
	if err != nil {
		t.Fatal(err)
	}
	if err = db.AddAccount(ctx, name, hash); err != nil {
		t.Fatal(err)
	}
	service := session.New(db, "../../world/057.json", time.Now, time.Minute)
	defer service.Close()
	srv := httptest.NewUnstartedServer(nil)
	srv.Config.Handler = New(srv.Listener.Addr().String(), service, http.NotFoundHandler(), pool.Ping)
	srv.Start()
	defer srv.Close()
	client := srv.Client()
	client.Jar, _ = cookiejar.New(nil)
	client.Timeout = 8 * time.Second
	csrf := ""
	call := func(path string, body map[string]any, want int) map[string]any {
		t.Helper()
		method := "GET"
		var data []byte
		if body != nil {
			method = "POST"
			data, _ = json.Marshal(body)
		}
		req, _ := http.NewRequest(method, srv.URL+"/api/"+path, bytes.NewReader(data))
		req.Header.Set("Origin", srv.URL)
		req.Header.Set("Content-Type", "application/json")
		req.Header.Set("X-CSRF-Token", csrf)
		res, err := client.Do(req)
		if err != nil {
			t.Fatal(err)
		}
		defer res.Body.Close()
		if res.StatusCode != want || res.Header.Get("Cache-Control") != "no-store" {
			t.Fatalf("%s got %d want %d", path, res.StatusCode, want)
		}
		for _, c := range res.Cookies() {
			if !c.HttpOnly || c.SameSite != http.SameSiteStrictMode || c.Domain != "" || c.Path != "/api/" {
				t.Fatal("unsafe cookie")
			}
		}
		if !strings.HasPrefix(res.Header.Get("Content-Type"), "application/json") {
			t.Fatal("expected JSON")
		}
		var m map[string]any
		raw, _ := io.ReadAll(res.Body)
		if json.Unmarshal(raw, &m) != nil || bytes.Contains(raw, []byte(secret)) || bytes.Contains(raw, []byte("digest")) {
			t.Fatalf("invalid or private response %s", path)
		}
		return m
	}
	csrf = call("config", nil, 200)["csrf"].(string)
	call("state", nil, 401)
	login := map[string]any{"account": name, "password": secret, "request_id": "first"}
	state := call("login", login, 200)
	version := state["version"]
	epoch := state["epoch"]
	list := state["selection_id"]
	templates := map[string]any{"epoch": epoch, "selection_id": list}
	call("characters/templates", templates, 403) // superseded CSRF
	csrf = call("config", nil, 200)["csrf"].(string)
	if len(call("characters/templates", templates, 200)["templates"].([]any)) != 4 {
		t.Fatal("templates")
	}
	stream, err := client.Get(srv.URL + "/api/events")
	if err != nil {
		t.Fatal(err)
	}
	defer stream.Body.Close()
	rd := bufio.NewReader(stream.Body)
	if line, _ := rd.ReadString('\n'); line != ": subscribed\n" || stream.Header.Get("Content-Type") != "text/event-stream" {
		t.Fatal("missing stream")
	}
	rd.ReadString('\n')
	event := func(id string, kind string) session.Event {
		t.Helper()
		frame, _ := rd.ReadString('\n')
		line, _ := rd.ReadString('\n')
		end, _ := rd.ReadString('\n')
		var e session.Event
		if frame != "id: "+id+"\n" || end != "\n" || json.Unmarshal([]byte(strings.TrimPrefix(line, "data: ")), &e) != nil || e.ID != e.State.LastEventID || e.Type != kind || e.Version != e.ID {
			t.Fatalf("bad event %s", id)
		}
		return e
	}
	call("state", nil, 200)
	create := map[string]any{"epoch": epoch, "version": version, "selection_id": list, "request_id": "lost", "slot": 0, "template": "1", "name": randomID()}
	// Close the response without decoding it. Recover from the stream and state.
	data, _ := json.Marshal(create)
	req, _ := http.NewRequest("POST", srv.URL+"/api/characters/create", bytes.NewReader(data))
	req.Header.Set("Origin", srv.URL)
	req.Header.Set("Content-Type", "application/json")
	req.Header.Set("X-CSRF-Token", csrf)
	res, err := client.Do(req)
	if err != nil {
		t.Fatal(err)
	}
	res.Body.Close()
	event("2", "character_selection")
	next := call("state", nil, 200)
	id := next["characters"].([]any)[0].(map[string]any)["id"]
	if next["receipts"].([]any)[0].(map[string]any)["request_id"] != "lost" {
		t.Fatal("missing receipt")
	}
	if replay := call("characters/create", create, 201); replay["id"] != id || replay["replayed"] != true {
		t.Fatal("duplicate")
	}
	create["name"] = randomID()
	if call("characters/create", create, 409)["code"] != "ID_CONFLICT" {
		t.Fatal("digest")
	}
	selectReq := map[string]any{"epoch": epoch, "version": 2, "selection_id": 2, "request_id": "enter", "character_id": id, "slot": 0}
	call("characters/select", selectReq, 202)
	event("3", "phase")
	event("4", "snapshot")
	state = call("state", nil, 200)
	if state["phase"] != "online" || state["ready"] != true {
		t.Fatal("not ready")
	}
	dialog := map[string]any{"epoch": epoch, "entry_generation": 1, "action": "open", "target": "shop"}
	menu := call("npc", dialog, 200)
	if menu["near"] != false || menu["target"] != "shop" || menu["branch"] != "" || menu["revision"] == nil || len(menu) != 5 {
		t.Fatal("invalid NPC menu", menu)
	}
	checkContact := func(id string, acknowledged map[string]any) {
		t.Helper()
		game := event(id, "world").State.World["game"].(map[string]any)
		c := game["contact"].(map[string]any)
		if game["contact_seq"] != acknowledged["revision"] || len(c) != len(acknowledged) {
			t.Fatal("unmatched contact projection")
		}
		for k, v := range acknowledged {
			if c[k] != v {
				t.Fatal("contact projection", k)
			}
		}
	}
	checkContact("5", menu)
	dialog["action"], dialog["branch"], dialog["contact_revision"] = "choose", "buy", menu["revision"]
	selected := call("npc", dialog, 200)
	if selected["revision"] == menu["revision"] || selected["branch"] != "buy" {
		t.Fatal("unconfirmed selection", selected)
	}
	checkContact("6", selected)
	order := map[string]any{"epoch": epoch, "entry_generation": 1, "version": 4, "asset_version": 0,
		"action": "buy", "request_id": "remote", "contact_revision": selected["revision"]}
	if call("game", order, 409)["code"] != "TOO_FAR" {
		t.Fatal("remote purchase")
	}
	dialog["action"], dialog["branch"], dialog["contact_revision"] = "close", "", selected["revision"]
	if call("npc", dialog, 200)["closed"] != true || call("game", order, 409)["code"] != "STALE_NPC" {
		t.Fatal("NPC selection not retired")
	}
	closed := event("7", "world").State.World["game"].(map[string]any)
	if closed["contact"] != nil || closed["contact_seq"].(float64) <= selected["revision"].(float64) ||
		closed["economy"].(map[string]any)["counter"] != nil {
		t.Fatal("contact or personal quote retained after closure")
	}
	logout := map[string]any{"epoch": epoch, "version": 4, "entry_generation": 1, "request_id": "leave"}
	if call("logout", logout, 200)["revoked"] != true {
		t.Fatal("logout")
	}
	if _, err = rd.ReadByte(); err != io.EOF {
		t.Fatal("old stream did not close")
	}
	call("state", nil, 401)
	login["request_id"] = "again"
	epoch = call("login", login, 200)["epoch"]
	csrf = call("config", nil, 200)["csrf"].(string)
	if call("logout", logout, 200)["replayed"] != true {
		t.Fatal("cross epoch receipt")
	}
	call("state", nil, 200)
	call("characters/cancel", map[string]any{"epoch": epoch, "version": 1, "selection_id": 1, "request_id": "cancel"}, 200)
	call("state", nil, 401)
}

func TestCartJSON(t *testing.T) {
	for _, tc := range []struct {
		body string
		ok   bool
	}{
		{`{"lines":[{"id":"stack","slot":0,"qty":2,"price":"20"}]}`, true},
		{`{"lines":[{"slot":0,"qty":1,"qty":3,"price":"20"}]}`, false},
		{`{"lines":[{"slot":0,"qty":1,"price":null}]}`, false},
		{`{"lines":[{"slot":0,"qty":1,"price":"1","gold":50}]}`, false},
		{`{"lines":[null]}`, false},
		{`{"lines":[]}`, false},
	} {
		var r session.Request
		if decode([]byte(tc.body), fields["/api/game"], &r) != tc.ok {
			t.Errorf("cart validation %s", tc.body)
		}
	}
}

func TestOfferJSON(t *testing.T) {
	for _, row := range []struct {
		offer string
		ok    bool
	}{
		{`{"gp":2,"items":[{"id":"one","qty":2}],"pets":["pet"]}`, true},
		{`{"gp":2,"gp":9,"items":[],"pets":[]}`, false},
		{`{"gp":2,"items":[{"id":"one","qty":2,"qty":0}],"pets":[]}`, false},
		{`{"gp":2,"items":[{"id":"one","qty":2,"bound":false}],"pets":[]}`, false},
		{`{"gp":1,"items":[],"pets":[null]}`, false},
		{`{"gp":1,"items":[],"pets":null}`, false},
	} {
		var r session.Request
		if decode([]byte(`{"offer":`+row.offer+`}`), fields["/api/trade"], &r) != row.ok {
			t.Fatal(row.offer)
		}
	}
}

func TestCatalogHeader(t *testing.T) {
	const host = "[::1]:18801"
	api := New(host, &session.Service{}, http.NotFoundHandler(), nil)
	api.ContentID = strings.Repeat("ab", 32)
	for _, row := range []struct {
		path   string
		status int
		want   string
	}{
		{"/api/config", 200, api.ContentID},
		{"/api/state", 401, api.ContentID},
		{"/api/config?unexpected", 400, ""},
		{"/api/unknown", 501, ""},
		{"/", 404, ""},
	} {
		w := httptest.NewRecorder()
		api.ServeHTTP(w, httptest.NewRequest("GET", "http://"+host+row.path, nil))
		if w.Code != row.status || w.Header().Get("X-LRMM-Content") != row.want {
			t.Errorf("%s: status %d, header %q", row.path, w.Code, w.Header().Get("X-LRMM-Content"))
		}
		if row.want != "" && w.Header().Get("Cache-Control") != "no-store" {
			t.Error("catalog probe is cacheable")
		}
	}
}
