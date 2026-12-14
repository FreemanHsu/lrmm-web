package content

import (
	"bytes"
	"testing"
)

func TestGearPack(t *testing.T) {
	if GearErr != nil || len(Gear) != 310 || len(Sets) != 22 {
		t.Fatal(GearErr)
	}
	if _, _, err := ParseGear(bytes.Replace(equipment, []byte("棉质头罩"), []byte{0xff}, 1)); err == nil {
		t.Fatal("bad UTF-8")
	}
	for _, change := range [][2]string{
		{`"format": 1`, `"format": 2`},
		{`"id":190`, `"id":190,"id":190`},
		{`"id":190`, `"id":200`},
		{`"quality":1`, `"quality":6`},
		{`[5407,2]`, `[5407,2,1]`},
		{`"appearance":5911`, `"appearance":5914`},
		{`"sell":5,`, `"sell":51,`},
		{`[7,0,0,0,0,0]`, `[7,0,0,0,0,0,7]`},
	} {
		raw := bytes.Replace(equipment, []byte(change[0]), []byte(change[1]), 1)
		if _, _, err := ParseGear(raw); err == nil {
			t.Fatal(change)
		}
	}
}
