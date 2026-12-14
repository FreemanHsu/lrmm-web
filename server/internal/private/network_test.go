package private

import (
	"crypto/tls"
	"net/netip"
	"os"
	"path/filepath"
	"testing"
)

func TestOnlyNamedPrivateEndpoints(t *testing.T) {
	dir := t.TempDir()
	if v, e := routes(dir); e != nil || len(v) != 0 {
		t.Fatal(v, e)
	}
	for _, ip := range []string{"127.0.0.1", "0.0.0.0", "8.8.8.8", "100.128.0.2", "169.254.1.1", "::", "::ffff:10.1.1.1"} {
		if privateIP(netip.MustParseAddr(ip)) {
			t.Fatal(ip)
		}
	}
	path := filepath.Join(dir, "network.json")
	for _, s := range []string{"null", "[]", `[{"local":"10.0.0.1","clients":[]}]`, `[{"local":"10.0.0.1","clients":["8.8.8.8"]}]`, `[{"local":"100.64.0.2","clients":["192.168.1.3"]}]`} {
		if err := os.WriteFile(path, []byte(s), 0600); err != nil {
			t.Fatal(err)
		}
		if _, e := routes(dir); e == nil {
			t.Fatal(s)
		}
	}
	if err := os.WriteFile(path, []byte(`[{"local":"192.168.4.1","clients":["192.168.4.2"]},{"local":"100.99.1.2","clients":["100.101.1.3"]}]`), 0600); err != nil {
		t.Fatal(err)
	}
	if err := Generate(dir); err != nil {
		t.Fatal(err)
	}
	if Generate(dir) == nil {
		t.Fatal("overwrote key")
	}
	c, e := tls.LoadX509KeyPair(filepath.Join(dir, "server.crt"), filepath.Join(dir, "server.key"))
	if e != nil || c.Leaf.VerifyHostname("192.168.4.1") != nil || c.Leaf.VerifyHostname("100.99.1.2") != nil || c.Leaf.VerifyHostname("192.168.4.2") == nil {
		t.Fatal(e)
	}
}
