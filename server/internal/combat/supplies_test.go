package combat

import "testing"

func TestSupplyEncounters(t *testing.T) {
	counts := map[int]int{}
	sources := map[int]map[huntKey]int{
		170: {{"023", 153}: 5}, 5910: {{"017", 244}: 5}, 5921: {{"006", 248}: 5},
		8178: {{"006", 257}: 3, {"023", 125}: 3},
		178:  {{"017", 53}: 25, {"017", 93}: 25}, 180: {{"002", 29}: 25, {"002", 214}: 25},
		362: {{"006", 194}: 25},
	}
	for _, k := range []int{358, 359, 360} {
		sources[k] = map[huntKey]int{{"006", 249}: 20, {"006", 258}: 20}
	}
	groups := map[huntKey]bool{}
	for _, s := range fieldSpawns() {
		key := huntKey{s.zone, s.kind}
		got := map[int]int{}
		for _, d := range s.drops {
			if table, limited := sources[d.kind]; limited && table[key] != d.percent {
				t.Fatalf("%v unexpected source %v", key, d)
			}
			switch d.kind {
			case 4375, 4367, 4368, 4370, 170, 5910, 5921, 8178, 178, 180, 358, 359, 360, 362:
				if got[d.kind] != 0 {
					t.Fatalf("%v duplicate %v", key, d)
				}
				got[d.kind] = d.percent
				counts[d.kind]++
			}
		}
		if got[4375] != 0 {
			groups[key] = true
			if got[4375] != 4 || !((got[4367] == 8 && got[4368] == 0 && got[4370] == 0) || (got[4367] == 0 && got[4368] == 8 && got[4370] == 5)) {
				t.Fatal(key, got)
			}
		}
		for k, table := range sources {
			if got[k] != table[key] {
				t.Fatalf("%v missing %d", key, k)
			}
		}
	}
	if len(groups) != 48 || groups[huntKey{"251", 249}] || groups[huntKey{"003", 494}] {
		t.Fatal(groups)
	}
	for k, n := range map[int]int{4367: 621, 4375: 934, 4368: 313, 4370: 313, 170: 12, 5910: 25, 5921: 25, 8178: 45, 178: 30, 180: 90, 358: 50, 359: 50, 360: 50, 362: 25} {
		if counts[k] != n {
			t.Errorf("item %d has %d sites, want %d", k, counts[k], n)
		}
	}
	for _, k := range []int{358, 359, 360, 362, 178, 180} {
		if !PersonalMaterial(k) {
			t.Fatal(k)
		}
	}
	for _, k := range []int{4367, 4375, 4368, 4370, 170, 8178, 5910, 5921} {
		if PersonalMaterial(k) {
			t.Fatal(k)
		}
	}
}
