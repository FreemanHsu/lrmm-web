package httpapi

import (
	"fmt"
	"lrmm/content"
	"lrmm/internal/combat"
	"lrmm/internal/maps"
	"lrmm/internal/pets"
	"strings"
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
	pins, err := content.Sprites()
	if err != nil {
		return err
	}
	s.files["gameplay-assets.js"] = true
	s.files["gameplay/cores.png"] = true
	for file := range s.files {
		if strings.HasPrefix(file, "gameplay/") || file == "gameplay-assets.js" {
			if len(pins[file]) != 64 {
				return fmt.Errorf("missing sprite checksum %s", file)
			}
			s.digests[file] = pins[file]
		}
	}
	return nil
}
