package httpapi

import (
	"net/http/httptest"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"
)

func TestRevalidationAcrossReleases(t *testing.T) {
	dir := t.TempDir()
	if err := os.Mkdir(filepath.Join(dir, "src"), 0700); err != nil {
		t.Fatal(err)
	}
	root, err := os.OpenRoot(dir)
	if err != nil {
		t.Fatal(err)
	}
	defer root.Close()
	const asset = "src/main.js"
	filename := filepath.Join(dir, asset)
	site := &Site{Root: root, files: map[string]bool{asset: true}}
	install := func(data string) {
		t.Helper()
		if err := os.WriteFile(filename+".new", []byte(data), 0600); err != nil {
			t.Fatal(err)
		}
		fixed := time.Unix(1700000000, 0)
		if err := os.Chtimes(filename+".new", fixed, fixed); err != nil {
			t.Fatal(err)
		}
		if err := os.Rename(filename+".new", filename); err != nil {
			t.Fatal(err)
		}
	}
	get := func(tag string, code int, data string) string {
		t.Helper()
		req := httptest.NewRequest("GET", "/"+asset, nil)
		if tag != "" {
			req.Header.Set("If-None-Match", tag)
		}
		req.Header.Set("If-Modified-Since", "Wed, 01 Jan 2031 00:00:00 GMT")
		w := httptest.NewRecorder()
		site.ServeHTTP(w, req)
		if w.Code != code || w.Body.String() != data || w.Header().Get("Last-Modified") != "" {
			t.Fatalf("code %d, data %q", w.Code, w.Body.String())
		}
		return w.Header().Get("ETag")
	}
	var first, previous string
	for i, data := range []string{"pre", "new", "pre"} {
		install(data)
		if i != 0 && get(previous, 200, data) != "" {
			t.Fatal("stale validator after replacement")
		}
		if err := site.verifyMaps(); err != nil {
			t.Fatal(err)
		}
		tag := get(previous, 200, data)
		if len(tag) != 66 || !strings.HasPrefix(tag, "\"") || tag == previous || get(tag, 304, "") != tag {
			t.Fatal("bad revalidation")
		}
		if i == 0 {
			first = tag
		}
		if i == 2 && tag != first {
			t.Fatal("rollback digest mismatch")
		}
		previous = tag
	}
}
