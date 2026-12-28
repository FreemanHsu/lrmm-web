package pets

import (
	"lrmm/internal/combat"
	"reflect"
	"testing"
)

func TestFieldGuideSources(t *testing.T) {
	f := setup(t)
	wild, _, err := combat.Publication(f.Atlas)
	if err != nil {
		t.Fatal(err)
	}
	var g FieldGuide
	rows, err := g.Read(f.Atlas)
	if err != nil {
		t.Fatal(err)
	}
	again, _ := g.Read(f.Atlas)
	if !reflect.DeepEqual(rows, again) {
		t.Fatal("unstable directory")
	}
	sources := 0
	for i, r := range rows {
		if i > 0 && r.Kind <= rows[i-1].Kind || r.Sites == nil || (len(r.Sites) > 0) != (r.CoreRate > 0) {
			t.Fatal(r)
		}
		if want, ok := map[int][3]int{1: {2, 1700, 2}, 208: {2, 1200, 182}, 257: {8, 1700, 119}}[r.Kind]; ok && [3]int{r.Reach, r.Interval, r.Practice} != want {
			t.Fatal("wrong companion or training profile", r)
		}
		if r.Kind == 53 || r.Kind == 137 {
			if len(r.Sites) > 0 {
				t.Fatal("encounter is not a core source", r)
			}
		}
		if len(r.Sites) > 0 {
			sources++
		}
		for _, s := range r.Sites {
			found := false
			for _, v := range wild {
				if v.Kind == r.Kind && v.Zone == s.Map && v.Cell == s.Cell && v.Boss == s.Boss {
					found = true
					break
				}
			}
			if !found || s.Count < 1 {
				t.Fatal(r, s)
			}
		}
	}
	if sources != 293 {
		t.Fatal(sources)
	}
}
