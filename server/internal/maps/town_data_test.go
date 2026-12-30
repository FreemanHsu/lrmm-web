package maps

import (
	"bytes"
	"testing"
)

func TestTownData(t *testing.T) {
	if townErr != nil {
		t.Fatal(townErr)
	}
	a, err := Load()
	if err != nil {
		t.Fatal(err)
	}
	var sellers, stores, slots, active, local, choices, branches int
	for _, n := range Towns() {
		if _, ok := Town(n.Target); !ok || !a.Walkable(n.Map, n.Point) || !a.Walkable(n.Map, n.Stand) {
			t.Fatalf("missing approach %s", n.Target)
		}
		if n.Allows("sell") {
			sellers++
		}
		if n.Allows("buy") {
			stores++
		}
		branches += len(n.Branches)
		for _, l := range n.Lines {
			if l.Local {
				local++
				continue
			}
			slots++
			if l.Price > 0 {
				active++
			}
		}
		for _, d := range n.Choices {
			choices++
			if !a.landing(d.Position) {
				t.Fatalf("invalid landing %v", d)
			}
		}
		if n.Allows("home") && !a.landing(Home(n.Map)) {
			t.Errorf("invalid home %s", n.Map)
		}
	}
	if got := []int{len(towns), sellers, stores, slots, active, local, choices, branches}; len(towns) != 85 || sellers != 40 || stores != 42 || slots != 1530 || active != 284 || local != 9 || choices != 70 || branches != 185 {
		t.Fatal(got)
	}
	for _, raw := range [][]byte{nil, []byte("[]"), bytes.Replace(townData, []byte("merchant:90"), []byte("merchant:57"), 1),
		bytes.Replace(townData, []byte(`"slot":1,`), []byte(`"slot":0,`), 1),
		bytes.Replace(townData, []byte(`"item":8178`), []byte(`"item":170`), 1),
		bytes.Replace(townData, []byte(`"price":0`), []byte(`"price":0,"price":0`), 1)} {
		if _, _, err := readTowns(raw); err == nil {
			t.Fatal("damaged town data accepted")
		}
	}
}
