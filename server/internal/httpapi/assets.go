package httpapi

import (
	"bytes"
	"crypto/sha256"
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

// Only assets referenced by the remake section and its four sprites are public.
// os.Root also prevents accidentally following a symlink outside web/.
type Site struct {
	*os.Root
	page    []byte
	files   map[string]bool
	grids   map[string][]byte
	digests map[string]string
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
	legacy := regexp.MustCompile(`(?s)<!-- legacy-begin -->.*?<!-- legacy-end -->`)
	remake := regexp.MustCompile(`(?s)<!-- remake-assets(.*?)-->`)
	if len(legacy.FindAll(raw, -1)) != 2 || len(remake.FindAll(raw, -1)) != 1 {
		return fmt.Errorf("missing S1 entry points in web/index.html")
	}
	raw = legacy.ReplaceAll(raw, nil)
	part := remake.FindSubmatch(raw)
	if part == nil {
		return fmt.Errorf("remake entry hidden by legacy section")
	}
	s.page = remake.ReplaceAll(raw, []byte("$1"))
	for _, m := range regexp.MustCompile(`(?:src|href)=["']([a-zA-Z0-9_-]+\.(?:css|js))["']`).FindAllSubmatch(part[1], -1) {
		s.files[string(m[1])] = true
	}
	for _, file := range []string{"native-entry/sky.png", "native-entry/workshop.png"} {
		s.files[file] = true
	}
	s.digests = atlas.MapAssets()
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
		s.files[fmt.Sprintf("appearance/type%d-hb%d00-hw%d00-a0-w%d-c%d-hair-layer4-v2/atlas.png", i, i, i, 5911+i, head)] = true
		s.files[fmt.Sprintf("character-creation/type%d-head%d-rgb565.png", i, head)] = true
		s.files[fmt.Sprintf("appearance/type%d-hb%d00-unarmed-a0-w0-c%d-hair-layer4-v2/atlas.png", i, i, head)] = true
	}
	for file := range s.files {
		info, err := s.Stat(file)
		if err != nil || !info.Mode().IsRegular() || info.Size() == 0 {
			return fmt.Errorf("missing web asset %s", file)
		}
	}
	return nil
}

// Files is the deployment allowlist. The game root still strips legacy blocks from index.html.
func (s *Site) Files() []string {
	list := []string{"index.html"}
	for file := range s.files {
		list = append(list, file)
	}
	slices.Sort(list)
	return list
}

func (s *Site) verifyMaps() error {
	for file, digest := range s.digests {
		data, err := s.ReadFile(file)
		if err != nil || fmt.Sprintf("%x", sha256.Sum256(data)) != digest {
			return fmt.Errorf("missing or stale asset %s", file)
		}
	}
	return nil
}

func (s *Site) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	if r.Method != "GET" && r.Method != "HEAD" {
		http.Error(w, "method", 405)
		return
	}
	if r.URL.Path == "/" || r.URL.Path == "/index.html" {
		if r.URL.RawQuery != "mode=remake" || r.URL.Path != "/" {
			http.Redirect(w, r, "/?mode=remake", http.StatusFound)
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
	f, err := s.Open(file)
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
	http.ServeContent(w, r, file, stat.ModTime(), f)
}
