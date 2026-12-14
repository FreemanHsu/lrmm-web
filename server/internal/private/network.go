// Package private binds game traffic only to explicitly selected private
// addresses. The administration and database listeners never pass through it.
package private

import (
	"bytes"
	"crypto/ecdsa"
	"crypto/elliptic"
	"crypto/rand"
	"crypto/sha256"
	"crypto/tls"
	"crypto/x509"
	"encoding/base64"
	"encoding/json"
	"encoding/pem"
	"errors"
	"fmt"
	"io"
	"math/big"
	"net"
	"net/http"
	"net/netip"
	"os"
	"path/filepath"
	"time"
)

type Route struct {
	Local   netip.Addr   `json:"local"`
	Clients []netip.Addr `json:"clients"`
}

var vpn = netip.MustParsePrefix("100.64.0.0/10")

func privateIP(addr netip.Addr) bool {
	return addr.Is4() && (addr.IsPrivate() || vpn.Contains(addr))
}

func routes(dir string) ([]Route, error) {
	path := filepath.Join(dir, "network.json")
	st, err := os.Lstat(path)
	if errors.Is(err, os.ErrNotExist) {
		return nil, nil
	}
	if err != nil || !st.Mode().IsRegular() || st.Mode().Perm()&0077 != 0 || st.Size() > 8192 {
		return nil, errors.New("expected private network.json")
	}
	raw, err := os.ReadFile(path)
	if err != nil {
		return nil, err
	}
	var list []Route
	d := json.NewDecoder(bytes.NewReader(raw))
	d.DisallowUnknownFields()
	if d.Decode(&list) != nil || d.Decode(new(any)) != io.EOF || len(list) == 0 || len(list) > 2 {
		return nil, errors.New("expected one or two private game routes")
	}
	seen := map[netip.Addr]bool{}
	for _, r := range list {
		if !privateIP(r.Local) || seen[r.Local] || len(r.Clients) == 0 || len(r.Clients) > 32 {
			return nil, errors.New("invalid game listener")
		}
		seen[r.Local] = true
		for _, addr := range r.Clients {
			if !privateIP(addr) || addr == r.Local || vpn.Contains(addr) != vpn.Contains(r.Local) {
				return nil, errors.New("invalid client address")
			}
		}
	}
	return list, nil
}

func writeNew(path string, block *pem.Block) error {
	f, err := os.OpenFile(path, os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0600)
	if err != nil {
		return err
	}
	defer f.Close()
	if err = pem.Encode(f, block); err != nil {
		return err
	}
	return f.Sync()
}

// Generate creates a host-local, IP-bound leaf. Verify its public pin on
// the already authenticated operator channel before enrolling a browser.
func Generate(dir string) error {
	list, err := routes(dir)
	if err != nil {
		return err
	}
	if len(list) == 0 {
		return errors.New("no selected addresses")
	}
	key, err := ecdsa.GenerateKey(elliptic.P256(), rand.Reader)
	if err != nil {
		return err
	}
	serial, err := rand.Int(rand.Reader, new(big.Int).Lsh(big.NewInt(1), 128))
	if err != nil {
		return err
	}
	now := time.Now()
	cert := &x509.Certificate{SerialNumber: serial, NotBefore: now.Add(-time.Minute * 5), NotAfter: now.Add(90 * 24 * time.Hour), KeyUsage: x509.KeyUsageDigitalSignature, ExtKeyUsage: []x509.ExtKeyUsage{x509.ExtKeyUsageServerAuth}, BasicConstraintsValid: true}
	for _, r := range list {
		cert.IPAddresses = append(cert.IPAddresses, r.Local.AsSlice())
	}
	der, err := x509.CreateCertificate(rand.Reader, cert, cert, &key.PublicKey, key)
	if err != nil {
		return err
	}
	raw, err := x509.MarshalPKCS8PrivateKey(key)
	if err != nil {
		return err
	}
	if err = writeNew(filepath.Join(dir, "server.key"), &pem.Block{Type: "PRIVATE KEY", Bytes: raw}); err != nil {
		return err
	}
	if err = writeNew(filepath.Join(dir, "server.crt"), &pem.Block{Type: "CERTIFICATE", Bytes: der}); err != nil {
		return err
	}
	pub, err := x509.MarshalPKIXPublicKey(&key.PublicKey)
	if err != nil {
		return err
	}
	sum := sha256.Sum256(pub)
	fmt.Printf("SPKI %s expires %s\n", base64.StdEncoding.EncodeToString(sum[:]), cert.NotAfter.UTC().Format(time.RFC3339))
	return nil
}

type admission struct {
	net.Listener
	peers map[netip.Addr]bool
}

func (l admission) Accept() (net.Conn, error) {
	for {
		c, err := l.Listener.Accept()
		if err != nil {
			return nil, err
		}
		if tcp, ok := c.RemoteAddr().(*net.TCPAddr); ok && l.peers[tcp.AddrPort().Addr().Unmap()] {
			return c, nil
		}
		c.Close()
	}
}

func Serve(dir string, api func(string) http.Handler, fail chan<- error) (func(), error) {
	list, err := routes(dir)
	if err != nil {
		return nil, err
	}
	servers := []*http.Server{}
	closeAll := func() {
		for _, s := range servers {
			s.Close()
		}
	}
	if len(list) == 0 {
		return closeAll, nil
	}
	key := filepath.Join(dir, "server.key")
	st, err := os.Lstat(key)
	if err != nil || !st.Mode().IsRegular() || st.Mode().Perm()&0077 != 0 {
		return nil, errors.New("private TLS key required")
	}
	cert, err := tls.LoadX509KeyPair(filepath.Join(dir, "server.crt"), key)
	if err != nil {
		return nil, err
	}
	leaf, err := x509.ParseCertificate(cert.Certificate[0])
	if err != nil {
		return nil, err
	}
	for _, r := range list {
		if leaf.VerifyHostname(r.Local.String()) != nil || time.Now().Before(leaf.NotBefore) || !time.Now().Before(leaf.NotAfter) {
			closeAll()
			return nil, errors.New("invalid game endpoint certificate")
		}
		host := net.JoinHostPort(r.Local.String(), "18876")
		ln, e := net.Listen("tcp4", host)
		if e != nil {
			closeAll()
			return nil, e
		}
		admitted := admission{ln, map[netip.Addr]bool{}}
		for _, p := range r.Clients {
			admitted.peers[p] = true
		}
		srv := &http.Server{Handler: api(host), TLSConfig: &tls.Config{Certificates: []tls.Certificate{cert}, MinVersion: tls.VersionTLS13}, ReadHeaderTimeout: 5 * time.Second, ReadTimeout: 10 * time.Second, IdleTimeout: 60 * time.Second, MaxHeaderBytes: 16 << 10}
		servers = append(servers, srv)
		go func() { fail <- srv.ServeTLS(admitted, "", "") }()
	}
	return closeAll, nil
}
