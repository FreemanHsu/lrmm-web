package content

import (
	"bytes"
	"testing"
)

func TestStrictPack(t *testing.T) {
	if Err != nil {
		t.Fatal(Err)
	}
	for _, c := range [][2]string{
		{`"format": 2`, `"format":2,"format":2`},
		{`"format": 2`, `"Format":2`},
		{`"format": 2`, `"format":2,"script":"x"`},
		{`"format": 2`, `"format":3`},
		{`"id":401`, `"id":401,"previous":401`},
		{`[376,1]`, `[376,0]`},
		{`[376,100]`, `[376,101]`},
		{`[40,187]`, `[40,187,1]`},
		{`"sell":1,`, `"sell":80,"price":100,`},
	} {
		raw := bytes.Replace(source, []byte(c[0]), []byte(c[1]), 1)
		if _, err := Parse(raw); err == nil {
			t.Errorf("accepted %s", c[1])
		}
	}
	if _, err := Parse(append(bytes.Clone(source), '0')); err == nil {
		t.Fatal("trailing")
	}
}
