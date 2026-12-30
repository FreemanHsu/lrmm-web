package story_test

import (
	"fmt"
	"strconv"
	"testing"

	"lrmm/internal/economy"
	"lrmm/internal/maps"
	"lrmm/internal/store"
	"lrmm/internal/story"
)

func TestOriginalMeetings(t *testing.T) {
	a, err := maps.Load()
	if err != nil {
		t.Fatal(err)
	}
	stations, err := story.Publication(a)
	if err != nil || len(stations) != 20 {
		t.Fatal(len(stations), err)
	}
	orders := map[string]int{}
	topics := 0
	for _, s := range stations {
		layers := 0
		for layer := range 256 {
			c := store.Character{Map: s.Map, Cell: s.Stand, EntryLayer: layer}
			if !a.Valid(maps.Position{Map: s.Map, Cell: s.Stand, Layer: layer}) {
				continue
			}
			layers++
			if !economy.Near(a, c, s.Map, s.Cell) {
				t.Errorf("%d layer %d stand %v does not reach %v", s.Person, layer, s.Stand, s.Cell)
			}
		}
		if layers == 0 {
			t.Fatal("no legal entry", s.Person)
		}
		q, f := map[int]int{}, map[int]int{}
		for _, row := range s.Topics {
			topics++
			key := fmt.Sprintf("story:%d:%d", row.ID, s.Person)
			if row.ID == 107 || row.ID == 146 || row.ID == 1 {
				t.Fatal("duplicate or unsafe endpoint", key)
			}
			for state := 0; state <= 2; state++ {
				q[row.ID] = state
				m, ok := story.Find(s.Map, key, q, f)
				if state == 2 && row.ID != s.Topics[len(s.Topics)-1].ID {
					if ok {
						t.Fatal("old commission retained", key)
					}
					continue
				}
				if !ok || m.Speaker != s.Speaker || m.ID != row.ID || len(m.Pages) == 0 {
					t.Fatal("wrong meeting", key, state)
				}
				if _, ok := story.Find("000", key, q, f); ok {
					t.Fatal("foreign map", key)
				}
				if _, ok := story.Find(s.Map, key+"0", q, f); ok {
					t.Fatal("malformed target", key)
				}
				if m.Mode == "start" || m.Mode == "finish" {
					orders[fmt.Sprint(row.ID, m.Mode)]++
				}
				prev := ""
				for i := range m.Pages {
					next := "page" + strconv.Itoa(i+1)
					if !m.Allows(prev, next) || m.Allows(prev, prev) || m.Allows(prev, m.Mode) || m.Allows(prev, next+"0") {
						t.Fatal("skipped or repeated page", key, state, prev)
					}
					prev = next
				}
				if !m.Allows(prev, m.Mode) || m.Allows(m.Mode, m.Mode) || m.Allows(m.Mode, "page1") {
					t.Fatal("final branch", key, state, prev)
				}
			}
		}
	}
	if topics != 26 || len(orders) != 40 {
		t.Fatal(topics, orders)
	}
	for id, n := range orders {
		if n != 1 {
			t.Fatal("multiple live offers", id, n)
		}
	}
}

func TestNoTransferFromReading(t *testing.T) {
	tests := []struct {
		zone, key       string
		id, state, mark int
		mode, step      string
	}{
		{"017", "story:2:251", 2, 1, 0, "finish", ""},
		{"017", "story:2:251", 2, 2, 0, "step", "ask"},
		{"017", "story:2:251", 2, 2, 10, "look", ""},
		{"017", "story:2:251", 2, 2, 61, "look", ""},
		{"084", "story:141:268", 141, 0, 0, "look", ""},
		{"084", "story:141:268", 141, 1, 0, "step", "read"},
		{"084", "story:141:268", 141, 1, 299, "look", ""},
		{"015", "story:140:320", 140, 0, 0, "look", ""},
		{"015", "story:140:320", 140, 2, 0, "step", "pick"},
		{"059", "story:145:206", 145, 1, 0, "look", ""},
		{"063", "story:145:205", 145, 0, 0, "look", ""},
		{"063", "story:145:205", 145, 1, 0, "finish", ""},
	}
	for _, tt := range tests {
		q, f := map[int]int{tt.id: tt.state}, map[int]int{tt.mark: 1}
		m, ok := story.Find(tt.zone, tt.key, q, f)
		if !ok || m.Mode != tt.mode || m.Step != tt.step || m.Person == 268 && len(m.Pages) != 2 {
			t.Fatal(tt, m)
		}
		if len(q) != 1 || q[tt.id] != tt.state || len(f) != 1 || f[tt.mark] != 1 {
			t.Fatal("read changed history")
		}
	}
}
