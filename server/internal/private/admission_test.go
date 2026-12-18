package private

import (
	"net"
	"net/netip"
	"testing"
)

// Drive admission.Accept without binding a real address or touching a guest.
type scriptedListener struct {
	net.Listener
	queue []*scriptedPeer
}

type scriptedPeer struct {
	net.Conn
	addr   net.Addr
	closed bool
}

func (p *scriptedPeer) RemoteAddr() net.Addr { return p.addr }
func (p *scriptedPeer) Close() error         { p.closed = true; return nil }

func (s *scriptedListener) Accept() (net.Conn, error) {
	if len(s.queue) == 0 {
		return nil, net.ErrClosed
	}
	c := s.queue[0]
	s.queue = s.queue[1:]
	return c, nil
}

func TestAdmissionOnlyConfiguredPeer(t *testing.T) {
	allowed := netip.MustParseAddr("192.168.4.128")
	peers := []*scriptedPeer{
		{addr: &net.TCPAddr{IP: net.ParseIP("192.168.4.129")}},
		{addr: &net.TCPAddr{IP: net.ParseIP("192.168.4.1")}},
		{addr: &net.TCPAddr{IP: net.IPv4(127, 0, 0, 1)}},
		{addr: &net.UDPAddr{IP: net.ParseIP(allowed.String())}},
		{addr: &net.TCPAddr{IP: net.ParseIP(allowed.String())}},
	}
	l := admission{&scriptedListener{queue: peers}, map[netip.Addr]bool{allowed: true}}
	conn, err := l.Accept()
	if err != nil || conn != peers[4] || peers[4].closed {
		t.Fatal("named peer was not admitted")
	}
	for i, p := range peers[:4] {
		if !p.closed {
			t.Errorf("denied connection %d was not closed", i)
		}
	}
	if conn, err = l.Accept(); conn != nil || err != net.ErrClosed {
		t.Fatal("listener close did not propagate")
	}
}
