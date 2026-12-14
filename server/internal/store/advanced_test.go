package store

import "testing"

func TestAdvancedLedger(t *testing.T) {
	if len(advanced) != 18 {
		t.Fatal(len(advanced))
	}
	for key, s := range advanced {
		for template := 0; template < 4; template++ {
			prior := map[string]int{}
			for rank := 1; rank <= 3; rank++ {
				lv, fee := AdvancedSkill(key, template, rank)
				next := map[string]int{key: rank}
				h := Character{Level: 200, Type: template}
				if s.template >= 0 && template != s.template {
					if lv != 0 || fee != 0 || validSkills(h, prior, next) {
						t.Fatal(key, template, "class")
					}
					continue
				}
				h.Level = lv - 1
				if lv != s.levels[rank-1] || fee <= 0 || validSkills(h, prior, next) {
					t.Fatal(key, rank, "early")
				}
				h.Level++
				if !validSkills(h, prior, next) || !validSkills(h, next, next) || validSkills(h, next, prior) {
					t.Fatal(key, rank, "ledger")
				}
				prior = next
			}
		}
	}
}
