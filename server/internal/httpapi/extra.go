package httpapi

import (
	"fmt"
	"lrmm/internal/combat"
	"lrmm/internal/maps"
	"lrmm/internal/pets"
)

// The browser may fetch exactly the sprites referenced by the active catalog.
func (s *Site) gameplay(atlas *maps.Atlas) error {
	encounters, _, err := combat.Publication(atlas)
	if err != nil {
		return err
	}
	for _, spawn := range encounters {
		s.files[fmt.Sprintf("gameplay/%d.png", spawn.Kind)] = true
	}
	species, err := pets.Publication()
	if err != nil {
		return err
	}
	for kind := range species["pets"].(map[int]any) {
		s.files[fmt.Sprintf("gameplay/%d.png", kind)] = true
	}
	return nil
}
