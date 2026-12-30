package release

import (
	"fmt"

	"lrmm/internal/economy"
	"lrmm/internal/maps"
	"lrmm/internal/story"
)

// Include the nonstandard costs, thresholds and meeting text in the
// publication hash without changing a single legacy quest row.
type storyCatalog struct {
	Stations []story.Station `json:"stations"`
	Parcels  map[int]int     `json:"parcels"`
	Handoffs map[int]int     `json:"handoffs"`
	Class    map[int]int     `json:"class"`
	CoreCost map[int]int     `json:"core_cost"`
	Trial    [][2]int        `json:"trial_per_ten_thousand"`
	Harvest  [][2]int        `json:"harvest_per_thousand"`
	Reply    map[int]int     `json:"reply_flags"`
}

func storyPublication(atlas *maps.Atlas) (*storyCatalog, error) {
	stations, err := story.Publication(atlas)
	if err != nil {
		return nil, err
	}
	return &storyCatalog{
		Stations: stations, Parcels: map[int]int{142: 4422, 145: 4423},
		Handoffs: map[int]int{3: 10, 4: 11, 5: 12, 141: 299}, Class: map[int]int{132: 3, 133: 3},
		CoreCost: map[int]int{109: 29, 143: 61},
		Trial:    [][2]int{{224, 5000}, {241, 3500}, {212, 500}, {210, 500}, {251, 500}},
		Harvest:  [][2]int{{4419, 500}, {4420, 400}, {4421, 100}},
		Reply:    map[int]int{2: 10, 141: 299},
	}, nil
}

// A parcel comes from one enrollment, not an unrestricted supply. The
// harvest is repeatable at one named tree, and only while on commission.
func (s *storyCatalog) sources(verify func(string, maps.Cell) error, missions []map[string]any, companions map[string]any, items map[int]bool) error {
	known := map[int]bool{0: true}
	for _, q := range missions {
		known[q["id"].(int)] = true
	}
	starts, finishes := map[int]bool{}, map[int]bool{}
	steps := map[int]string{}
	for _, n := range s.Stations {
		if err := verify(n.Map, n.Stand); err != nil {
			return err
		}
		if err := verify(n.Map, n.Cell); err != nil {
			return err
		}
		for _, t := range n.Topics {
			if !known[t.ID] || len(t.Start) > 0 && starts[t.ID] || len(t.Finish) > 0 && finishes[t.ID] {
				return fmt.Errorf("invalid story contact %d/%d", t.ID, n.Person)
			}
			if len(t.Start) > 0 {
				starts[t.ID] = true
			}
			if len(t.Finish) > 0 {
				finishes[t.ID] = true
			}
			if t.Step != "" {
				steps[t.ID] = t.Step
			}
		}
	}
	if len(starts) != 20 || len(finishes) != 20 || steps[140] != "pick" || steps[141] != "read" || steps[2] != "ask" {
		return fmt.Errorf("incomplete story counters")
	}
	for id := range starts {
		if !finishes[id] {
			return fmt.Errorf("story %d has no recipient", id)
		}
	}
	for id, k := range s.Parcels {
		if !starts[id] || items[k] || economy.StackLimit(k) != 1 || economy.SoldHere(k) {
			return fmt.Errorf("invalid story parcel %d", k)
		}
	}
	for _, r := range s.Harvest {
		if items[r[0]] || economy.SoldHere(r[0]) || economy.StackLimit(r[0]) < 10 {
			return fmt.Errorf("invalid fruit source %d", r[0])
		}
		items[r[0]] = true
	}
	cores := companions["cores"].(map[int][2]int)
	for id, k := range s.CoreCost {
		if !finishes[id] || cores[k][0] <= 0 {
			return fmt.Errorf("unobtainable story core %d", k)
		}
	}
	for _, r := range s.Trial {
		if companions["pets"].(map[int]any)[r[0]] == nil {
			return fmt.Errorf("unknown priest award %d", r[0])
		}
	}
	return nil
}
