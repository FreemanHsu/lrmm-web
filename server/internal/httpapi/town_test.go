package httpapi

import (
	"encoding/json"
	"testing"

	"lrmm/internal/session"
)

func TestTownCartItemIdentity(t *testing.T) {
	for _, tc := range []struct {
		extra string
		ok    bool
		kind  int
	}{
		{"", true, 0},
		{`,"kind":5415`, true, 5415},
		{`,"kind":0`, false, 0},
		{`,"kind":-20`, false, 0},
		{`,"kind":"5415"`, false, 0},
		{`,"kind":5415,"kind":5415`, false, 0},
		{`,"kind":null`, false, 0},
		{`,"Kind":5415`, false, 0},
		{`,"kind":5415,"source":91`, false, 0},
	} {
		var r session.Request
		line := `{"slot":13,"qty":1,"price":"25"` + tc.extra + `}`
		raw := `{"action":"buy","lines":[` + line + `]}`
		ok := decode([]byte(raw), []string{"action", "lines"}, &r)
		if ok != tc.ok {
			t.Fatalf("accepted=%t for %s", ok, raw)
		}
		if ok {
			if len(r.Lines) != 1 || r.Lines[0].Kind != tc.kind {
				t.Fatalf("item lost: %s", raw)
			}
			b, err := json.Marshal(r.Lines[0])
			if err != nil || tc.kind == 0 && string(b) != `{"id":"","slot":13,"qty":1,"price":"25"}` {
				t.Fatalf("old hash input changed: %s", b)
			}
		}
	}
}
