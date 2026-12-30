// Package story defines the original meetings. A speaker may have several
// assignments, but exposes only the current page sequence to each player.
package story

import (
	"fmt"
	"strconv"

	"lrmm/internal/maps"
)

// The interaction point is always the real foot tile. Stand is just one
// verified nearby walking destination and grants no permission by itself.
type Speaker struct {
	Person int       `json:"person"`
	Name   string    `json:"name"`
	Map    string    `json:"map"`
	Cell   maps.Cell `json:"cell"`
	Stand  maps.Cell `json:"stand"`
}

type Page struct {
	Text   string `json:"text"`
	Answer string `json:"answer"`
}

type Topic struct {
	ID     int    `json:"id"`
	Label  string `json:"label"`
	Start  []Page `json:"start,omitempty"`
	Finish []Page `json:"finish,omitempty"`
	Look   []Page `json:"look"`
	Step   string `json:"step,omitempty"`
	Extra  []Page `json:"extra,omitempty"`
}

type Station struct {
	Speaker
	Topics []Topic `json:"topics"`
}

type Meeting struct {
	Speaker
	ID    int    `json:"id"`
	Key   string `json:"key"`
	Label string `json:"label"`
	Mode  string `json:"mode"`
	Step  string `json:"step,omitempty"`
	Pages []Page `json:"pages"`
}

func station(person int, name, zone string, x, y, u, v int, topics ...Topic) Station {
	return Station{Speaker{person, name, zone, maps.Cell{x, y}, maps.Cell{u, v}}, topics}
}

// D109's original prologue already owns quest:1 and its five answers.
// Missing speaker 262 has no spawn. Its adapted handoff lives at 210.
// There is no 107 or 146 settlement, including at the two Jerisies.
var stations = []Station{
	station(210, "德比", "057", 163, 89, 160, 92, curse),
	station(251, "神树", "017", 125, 87, 128, 84, tree),
	station(266, "艾娃", "031", 96, 191, 93, 188, music),
	station(270, "奥丁", "002", 153, 156, 150, 159, bird),
	station(259, "隋拉", "060", 75, 58, 72, 61, tears),
	station(319, "赫理", "050", 138, 98, 141, 99, chaos),
	station(295, "杰里西", "057", 159, 162, 161, 159, temple),
	station(263, "埃克特", "017", 202, 164, 205, 161, necklace),
	station(220, "凌柏林", "014", 37, 61, 34, 64, belt),
	station(217, "洛维德", "002", 134, 121, 137, 121, ring),
	station(296, "杰里西", "067", 48, 156, 45, 158, blessing),
	station(215, "蓝祭祀", "057", 92, 196, 95, 194, trial),
	station(207, "狄默亚", "057", 128, 86, 131, 85, plate, device),
	station(250, "贝乐", "057", 70, 151, 70, 148, member, leather, fruit, ruins, seal),
	station(320, "香气之树", "015", 86, 79, 84, 76, pick),
	station(268, "久远的石碑", "084", 119, 124, 119, 121, stone),
	station(311, "媞特", "059", 173, 192, 170, 189, receive),
	station(248, "合成员", "057", 145, 192, 143, 190, union, sample),
	station(206, "农场主", "059", 91, 112, 88, 115, farm),
	station(205, "水果商贩", "063", 189, 80, 191, 77, market),
}

func (s Station) current(q, f map[int]int) Meeting {
	t := s.Topics[0]
	for _, row := range s.Topics {
		t = row
		if q[t.ID] != 2 {
			break
		}
	}
	state := q[t.ID]
	m := Meeting{Speaker: s.Speaker, ID: t.ID, Label: t.Label, Key: "story:" + strconv.Itoa(t.ID) + ":" + strconv.Itoa(s.Person)}
	switch {
	case t.Step == "ask" && state == 2 && f[10] == 0 && f[61] == 0,
		t.Step == "read" && state == 1 && f[299] == 0,
		t.Step == "pick" && (state == 1 || state == 2):
		m.Mode, m.Pages, m.Step = "step", t.Extra, t.Step
	case state == 0 && len(t.Start) > 0:
		m.Mode, m.Pages = "start", t.Start
	case state == 1 && len(t.Finish) > 0:
		m.Mode, m.Pages = "finish", t.Finish
	default:
		m.Mode, m.Pages = "look", t.Look
	}
	return m
}

// OnMap returns only the live topics for a single player's zone.
func OnMap(zone string, quests, flags map[int]int) []Meeting {
	out := []Meeting{}
	for _, s := range stations {
		if s.Map == zone {
			out = append(out, s.current(quests, flags))
		}
	}
	return out
}

func Find(zone, key string, quests, flags map[int]int) (Meeting, bool) {
	for _, s := range stations {
		if s.Map == zone {
			m := s.current(quests, flags)
			if m.Key == key {
				return m, true
			}
		}
	}
	return Meeting{}, false
}

// Allows is deliberately one way. Closing the window discards this cursor.
// The last answer only previews the offer. An explicit write is still needed.
func (m Meeting) Allows(prev, next string) bool {
	if len(m.Pages) == 0 {
		return false
	}
	if prev == "" {
		return next == "page1"
	}
	for i := range m.Pages {
		if prev != "page"+strconv.Itoa(i+1) {
			continue
		}
		if i+1 == len(m.Pages) {
			return next == m.Mode
		}
		return next == "page"+strconv.Itoa(i+2)
	}
	return false
}

func Publication(a *maps.Atlas) ([]Station, error) {
	known := map[int]bool{}
	for _, s := range stations {
		if known[s.Person] || s.Name == "" || len(s.Topics) == 0 || !a.Walkable(s.Map, s.Cell) || !a.Walkable(s.Map, s.Stand) {
			return nil, fmt.Errorf("invalid story station %d", s.Person)
		}
		known[s.Person] = true
		for _, t := range s.Topics {
			if t.Label == "" || len(t.Look) == 0 || (t.Step == "") != (len(t.Extra) == 0) || t.ID == 0 && (len(t.Start)+len(t.Finish)+len(t.Extra) > 0) {
				return nil, fmt.Errorf("invalid story topic %d at %d", t.ID, s.Person)
			}
			for _, pages := range [][]Page{t.Start, t.Finish, t.Extra, t.Look} {
				for _, page := range pages {
					if page.Text == "" || page.Answer == "" {
						return nil, fmt.Errorf("empty story page %d at %d", t.ID, s.Person)
					}
				}
			}
		}
	}
	return stations, nil
}
