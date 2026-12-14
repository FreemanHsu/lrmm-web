package config

import (
	"net/url"
	"path/filepath"
	"testing"
)

func TestLocalProfiles(t *testing.T) {
	root := filepath.Join(t.TempDir(), "S1 test")
	for p, addr := range map[string]string{"play": "[::1]:18901", "e2e": "[::1]:18972", "test": "[::1]:18903", "v03": "[::1]:18904", "candidate": "[::1]:18974"} {
		c, err := Local(root, p)
		if err != nil || c.Addr != addr {
			t.Fatal("wrong origin", p)
		}
		u, err := url.Parse(c.DSN)
		if err != nil || u.Host != "" || u.Query().Get("host") != filepath.Join(root, "var", "s1", p, "socket") || u.Path != "/lrmm_s1_"+p {
			t.Fatal("unsafe database profile", p)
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
