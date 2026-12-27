package config

import (
	"net/url"
	"path/filepath"
	"testing"
)

func TestLocalProfiles(t *testing.T) {
	root := filepath.Join(t.TempDir(), "S1 test")
	for p, addr := range map[string]string{"play": "[::1]:19041", "e2e": "[::1]:19040", "test": "[::1]:19043", "v03": "[::1]:19044", "candidate": "[::1]:18974"} {
		c, err := Local(root, p)
		if err != nil || c.Addr != addr {
			t.Fatal("wrong origin", p)
		}
		u, err := url.Parse(c.DSN)
		if err != nil || u.Host != "" || u.Query().Get("host") != filepath.Join(root, "var", "s1", p, "socket") || u.Path != "/lrmm_s1_"+p {
			t.Fatal("unsafe database profile", p)
		}
		wantPort := "55447"
		if p == "candidate" {
			wantPort = "55437"
		}
		if got := u.Query().Get("port"); got != wantPort {
			t.Fatalf("%s database port = %s, want %s", p, got, wantPort)
		}
	}
	for _, p := range []string{"", "production", "../play", "play?host=remote"} {
		if _, err := Local(root, p); err == nil {
			t.Fatal("accepted invalid profile", p)
		}
	}
	if _, err := Local(".", "play"); err == nil {
		t.Fatal("relative root")
	}
}
