package release

import (
	"encoding/json"
	"lrmm/internal/tuning"
	"testing"
)

func TestCatalogAndBounds(t *testing.T) {
	b, err := Compile()
	if err != nil {
		t.Fatal(err)
	}
	t.Log(b.ID, b.Counts)
	c, err := Compile()
	if err != nil || b.ID != c.ID {
		t.Fatalf("unstable build digest: %v", err)
	}
	for k, n := range map[string]int{"maps": 37, "gates": 88, "skills": 8, "quests": 7, "recipes": 2} {
		if b.Counts[k] < n {
			t.Fatal(k, b.Counts)
		}
	}
	initial := tuning.Defaults()
	raw, err := b.Encode(initial)
	if err != nil {
		t.Fatal(err)
	}
	if v, err := b.Decode(raw); err != nil || v != initial {
		t.Fatal(v, err)
	}
	other := *b
	other.ID = "another build"
	if _, err := other.Decode(raw); err == nil {
		t.Fatal("cross-build revision")
	}
	invalid := initial
	invalid.MarketPercent = 1
	if _, err := b.Encode(invalid); err == nil {
		t.Fatal("unsafe discount")
	}
	corrupt := append(json.RawMessage{}, raw[:len(raw)-1]...)
	if _, err := b.Decode(append(corrupt, []byte(`,"unknown":true}`)...)); err == nil {
		t.Fatal("unknown property")
	}
	after := initial
	after.Experience = 3
	after.MixPercent = 125
	if Preview(initial)["xp"] != 4800 || Preview(after)["xp"] != 7200 || Preview(after)["fusion"] != 125 {
		t.Fatal("forecast")
	}
}
