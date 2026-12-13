package store

import "testing"

func TestSpecializationLedger(t *testing.T) {
	h := Character{Type: 2, Level: 21}
	learned := map[string]int{"pierce": 1}
	if !validSkills(h, nil, learned) || !validSkills(h, learned, learned) {
		t.Fatal("valid training")
	}
	for _, next := range []map[string]int{{"siphon": 1}, {"fake": 1}, {"pierce": 2}, {"fireball": 4}, {"fireball": 0}} {
		if validSkills(h, nil, next) {
			t.Fatal(next)
		}
	}
	if validSkills(h, learned, nil) {
		t.Fatal("lost rank")
	}
	h.Level = 1
	if validSkills(h, nil, learned) || validSkills(h, nil, map[string]int{"heal": 1, "focus": 1, "nova": 1}) {
		t.Fatal("level/points")
	}
}

func TestCapExperience(t *testing.T) {
	for _, c := range []struct {
		level int
		xp    string
		valid bool
	}{
		{1, "0", true}, {199, "1373710000000000", true}, {200, "1965490000000000", true},
		{200, "1965489999999999", false}, {200, "18446744073709551615", true}, {200, "18446744073709551616", false},
		{201, "1965490000000000", false}, {0, "0", false}, {1, "-1", false}, {1, "00", false},
	} {
		if validProgress(Character{Level: c.level, Experience: c.xp}) != c.valid {
			t.Fatal(c)
		}
	}
}
