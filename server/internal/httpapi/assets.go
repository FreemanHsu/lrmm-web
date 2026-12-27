package httpapi

import (
	"bytes"
	"crypto/sha256"
	_ "embed"
	"encoding/json"
	"fmt"
	"net/http"
	"os"
	"regexp"
	"slices"
	"strings"
	"time"

	"lrmm/internal/maps"

	"lrmm/internal/store"
)

//go:embed classic.json
var classicFiles []byte

// Only assets referenced by the game page and the published catalogs are public.
// os.Root also prevents accidentally following a symlink outside web/.
type Site struct {
	*os.Root
	page       []byte
	files      map[string]bool
	grids      map[string][]byte
	digests    map[string]string
	validators map[string]assetValidator
}

func Assets(dir string) (*Site, error) {
	root, err := os.OpenRoot(dir)
	if err != nil {
		return nil, err
	}
	s := &Site{Root: root, files: map[string]bool{}}
	if err = s.prepare(); err == nil {
		err = s.verifyMaps()
	}
	if err != nil {
		root.Close()
		return nil, err
	}
	return s, nil
}

func (s *Site) prepare() error {
	atlas, err := maps.Load()
	if err != nil {
		return err
	}
	s.grids = map[string][]byte{}
	for _, info := range atlas.Zones() {
		zone := info["map"]
		s.files[fmt.Sprintf("map-bgm/%d.mp3", atlas.Music(zone))] = true
		grid := make([]byte, 256*256)
		for i := range grid {
			if !atlas.Walkable(zone, maps.Cell{i / 256, i % 256}) {
				grid[i] = 7
			}
		}
		s.grids["/maps/"+zone+"/movement.bin"] = grid
	}
	raw, err := s.ReadFile("index.html")
	if err != nil {
		return err
	}
	s.page = raw
	// Only direct script and stylesheet tags publish files in src/ and styles/.
	// Generated resources keep their catalog URLs and live under assets/.
	page := regexp.MustCompile(`(?s)<!--.*?-->`).ReplaceAll(raw, nil)
	for _, pattern := range []string{
		`<script\s+src=["'](src/(?:[a-zA-Z0-9_-]+/)*[a-zA-Z0-9_-]+\.js)["']\s+defer\s*>`,
		`<link\s+rel=["']stylesheet["']\s+href=["'](styles/[a-zA-Z0-9_-]+\.css)["']\s*>`,
	} {
		for _, m := range regexp.MustCompile(pattern).FindAllSubmatch(page, -1) {
			s.files[string(m[1])] = true
		}
	}
	if !s.files["src/ui/entry.js"] || !s.files["src/main.js"] {
		return fmt.Errorf("incomplete game entry in web/index.html")
	}
	for _, file := range []string{"gear-motion.js", "map-motion.js", "map-motion.png", "avatar-assets.js", "native-entry/sky.png", "native-entry/workshop.png"} {
		s.files[file] = true
	}
	s.digests = atlas.MapAssets()
	if err := json.Unmarshal(classicFiles, &s.digests); err != nil {
		return err
	}
	// The login and selection screens precede map admission. Only the two
	// pinned local tracks are eligible, never the whole media directory.
	s.digests["map-bgm/6.mp3"] = "85483ce5c917e89f48ecd7090f4ec20079432375698b713d6c53b6c190a7fc62"
	s.digests["map-bgm/0.mp3"] = "94a2a1f7993f1ae6c019ff902bed0873810dfd8ca539bc9b88719024159ee1df"
	for file := range s.digests {
		s.files[file] = true
	}
	for _, file := range []string{"minimap/maps.js", "minimap/atlas.png", "map-bgm/map-bgm-assets.js"} {
		s.files[file] = true
	}
	if err := s.gameplay(atlas); err != nil {
		return err
	}
	for _, preset := range store.Templates() {
		i, head := preset.Type, preset.Head
		for _, bank := range []int{2, 3, 4, 9} {
			s.files[fmt.Sprintf("appearance/gear-%d-%d.png", i, bank)] = true
		}
		s.files[fmt.Sprintf("appearance/type%d-hb%d00-hw%d00-a0-w%d-c%d-hair-layer4-v2/atlas.png", i, i, i, 5911+i, head)] = true
		s.files[fmt.Sprintf("character-creation/type%d-head%d-rgb565.png", i, head)] = true
		s.files[fmt.Sprintf("appearance/type%d-hb%d00-unarmed-a0-w0-c%d-hair-layer4-v2/atlas.png", i, i, head)] = true
	}
	for file := range s.files {
		info, err := s.Stat(webPath(file))
		if err != nil || !info.Mode().IsRegular() || info.Size() == 0 {
			return fmt.Errorf("missing web asset %s", file)
		}
	}
	return nil
}

// webPath maps an already allowlisted public name to a file relative to web/.
// Never use an unchecked request path here.
func webPath(name string) string {
	if strings.HasPrefix(name, "src/") || strings.HasPrefix(name, "styles/") {
		return name
	}
	return "assets/" + name
}

// Files lists physical paths for the deployment package.
func (s *Site) Files() []string {
	list := []string{"index.html"}
	for file := range s.files {
		list = append(list, webPath(file))
	}
	slices.Sort(list)
	return list
}

type assetValidator struct {
	tag  string
	info os.FileInfo
}

func (s *Site) verifyMaps() error {
	s.validators = make(map[string]assetValidator, len(s.files))
	for file := range s.files {
		info, err := s.Stat(webPath(file))
		if err != nil {
			return err
		}
		data, err := s.ReadFile(webPath(file))
		if err != nil {
			return err
		}
		sum := fmt.Sprintf("%x", sha256.Sum256(data))
		if digest, pinned := s.digests[file]; pinned && sum != digest {
			return fmt.Errorf("missing or stale asset %s", file)
		}
		s.validators[file] = assetValidator{tag: `"` + sum + `"`, info: info}
	}
	return nil
}

func (s *Site) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	if r.Method != "GET" && r.Method != "HEAD" {
		http.Error(w, "method", 405)
		return
	}
	if r.URL.Path == "/" || r.URL.Path == "/index.html" {
		if r.URL.Path != "/" {
			http.Redirect(w, r, "/", http.StatusFound)
			return
		}
		w.Header().Set("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; base-uri 'none'; frame-ancestors 'none'; form-action 'self'")
		w.Header().Set("Content-Type", "text/html; charset=utf-8")
		w.Header().Set("Cache-Control", "no-store")
		http.ServeContent(w, r, "index.html", time.Time{}, bytes.NewReader(s.page))
		return
	}
	if grid, ok := s.grids[r.URL.Path]; ok {
		w.Header().Set("Content-Type", "application/octet-stream")
		w.Header().Set("Cache-Control", "no-store")
		w.Write(grid)
		return
	}
	file := strings.TrimPrefix(r.URL.Path, "/")
	if !s.files[file] {
		http.NotFound(w, r)
		return
	}
	f, err := s.Open(webPath(file))
	if err != nil {
		http.NotFound(w, r)
		return
	}
	defer f.Close()
	stat, err := f.Stat()
	if err != nil || !stat.Mode().IsRegular() {
		http.NotFound(w, r)
		return
	}
	// Always revalidate. A newly installed file can have the same mtime as
	// the previous one, so never answer a date-only request with a 304.
	v, ok := s.validators[file]
	if ok && os.SameFile(v.info, stat) && stat.Size() == v.info.Size() && stat.ModTime().Equal(v.info.ModTime()) {
		w.Header().Set("ETag", v.tag)
		w.Header().Set("Cache-Control", "private, no-cache")
	} else {
		// Development edits after startup must never reuse the startup tag.
		w.Header().Set("Cache-Control", "no-store")
	}
	http.ServeContent(w, r, file, time.Time{}, f)
}
