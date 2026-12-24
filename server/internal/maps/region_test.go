package maps

import (
	"encoding/json"
	"strings"
	"testing"
)

// Static entry rectangles qualify a landing, not every later cell. A gate
// trigger has one destination and is never a persistent position.
func TestEntryBoundsAndTriggerOverlap(t *testing.T) {
	a := atlas(t)
	home := Position{"057", Cell{91, 110}, 254}
	z := a.zones[home.Map]
	if !a.landing(home) || !a.Valid(home) {
		t.Fatal("invalid fixed recovery point")
	}
	z.Layers[254] = [][4]int{{90, 91, 109, 110}, {91, 92, 110, 111}}
	for _, p := range []Cell{{90, 109}, {91, 110}, {92, 111}} {
		if !a.landing(Position{"057", p, 254}) {
			t.Fatal("boundary excluded", p)
		}
	}
	away := Position{"057", Cell{93, 110}, 254}
	if a.landing(away) || !a.Valid(away) {
		t.Fatal("moving out of an entry rectangle lost the saved layer")
	}
	a = atlas(t)
	z = a.zones[home.Map]
	if len(z.Portals) < 2 {
		t.Fatal("missing town gates")
	}
	z.Portals[1].Cells = append(z.Portals[1].Cells, z.Portals[0].Exit)
	pub, err := json.Marshal(struct {
		Version int
		Zones   map[string]*zone
	}{3, a.zones})
	if err != nil {
		t.Fatal(err)
	}
	if _, err := decode(pub); err == nil || !strings.Contains(err.Error(), "invalid trigger on 057") {
		t.Fatal("overlapping gate triggers accepted")
	}
}
