package combat

import "testing"

func TestStoryDropsOnlyAtOriginalSites(t *testing.T) {
	sites := map[int]struct {
		key         huntKey
		rate, count int
	}{
		363: {huntKey{"002", 272}, 20, 45}, 365: {huntKey{"052", 259}, 20, 40},
		367: {huntKey{"050", 77}, 20, 80}, 4410: {huntKey{"161", 254}, 30, 25},
		4411: {huntKey{"050", 327}, 20, 5}, 4436: {huntKey{"015", 497}, 20, 5},
	}
	count := map[int]int{}
	for _, s := range fieldSpawns() {
		for i, d := range s.drops {
			v, ok := sites[d.kind]
			if !ok {
				continue
			}
			if v.key != (huntKey{s.zone, s.kind}) || v.rate != d.percent || !PersonalMaterial(d.kind) || i != len(s.drops)-1 {
				t.Fatalf("unexpected drop %s/%d %v", s.zone, s.kind, d)
			}
			count[d.kind]++
		}
	}
	for k, w := range sites {
		if count[k] != w.count {
			t.Errorf("drop %d: got %d sites, want %d", k, count[k], w.count)
		}
	}
}
