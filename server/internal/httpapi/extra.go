package httpapi

import (
	"fmt"
	"lrmm/content"
	"lrmm/internal/combat"
	"lrmm/internal/maps"
	"lrmm/internal/pets"
	"strings"
)

// Match the physical atlas URLs shared by the legacy GAMEPLAY_ASSETS entries.
// Species retain their own levels, races and rewards. Only the image is shared.
func spriteFile(kind int) string {
	switch kind {
	case 354:
		kind = 374
	case 355:
		kind = 373
	case 1311:
		kind = 1318
	}
	return fmt.Sprintf("gameplay/%d.png", kind)
}

// The browser may fetch exactly the sprites referenced by the active catalog.
func (s *Site) gameplay(atlas *maps.Atlas) error {
	encounters, _, err := combat.Publication(atlas)
	if err != nil {
		return err
	}
	for _, spawn := range encounters {
		s.files[spriteFile(spawn.Kind)] = true
	}
	species, err := pets.Publication()
	if err != nil {
		return err
	}
	for kind := range species["pets"].(map[int]any) {
		s.files[spriteFile(kind)] = true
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
