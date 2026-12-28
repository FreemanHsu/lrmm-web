package growth

import "testing"

func TestOrdinaryMixTable(t *testing.T) {
	starts := [...]int{4000, 3000, 2400, 1500, 1000, 700, 300, 242, 162, 166}
	boosted := [...]int{4000, 4000, 3200, 2045, 1333, 933, 400, 317, 209, 211}
	for i, b := range MixBands() {
		k := i + 1
		if TechniqueAt(k, nil).Rate != starts[i] || TechniqueAt(k, map[int]int{k: 9999}).Rate != b.Cap*100 {
			t.Fatal(k)
		}
		if k > 1 {
			old := bands[i-1].Master
			if TechniqueAt(k, map[int]int{i: old - 1}).Boost || TechniqueAt(k, map[int]int{i: old}).Rate != boosted[i] {
				t.Fatal(k)
			}
		}
	}
	if TechniqueAt(2, map[int]int{2: 2}).Rate != 3200 {
		t.Fatal("historical preview")
	}
	for kind, p := range profiles {
		if k := MixTier(kind); k < 1 || k > 10 || p.Base < 20*k-19 || p.Base > k*20 {
			t.Fatal(kind)
		}
	}
}
func TestInheritance(t *testing.T) {
	h := Inherit(208, 21, 269, 17, 9)
	if h.Average+h.Training != 16 || h.MainPercent != 41 || h.SubPercent != 26 {
		t.Fatal(h)
	}
	if d := Inherit(194, 213, 29, 15, 13); d.Level != 20 || d.Support != 3 || d.Training != 3 {
		t.Fatal(d)
	}
	if y := Inherit(29, 208, 33, 21, 17); y.Level != 30 || y.Support != 7 {
		t.Fatal(y)
	}
	if e := Inherit(2, 85, 53, 200, 200); e.Level != 30 || e.Training != 10 {
		t.Fatal(e)
	}
}
