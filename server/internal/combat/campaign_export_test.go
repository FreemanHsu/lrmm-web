package combat

import "lrmm/internal/maps"

// Test-only seam: keep the real combat RNG, cooldowns and actions, but omit
// unrelated maps and fast-forward travel. Not linked into the live game.
func CampaignArena(a *maps.Atlas, seed byte) *Arena {
	return legacyArena(a, Standard, [32]byte{seed, 8, 2}, "campaign")
}

func (a *Arena) CampaignTarget(e Encounter) string {
	for i, s := range fieldSpawns() {
		if s.zone == e.Zone && s.home == e.Cell && s.kind == e.Kind {
			a.tick += 5 * second
			a.mobs = []Monster{a.birth(&fieldSpawns()[i])}
			return a.mobs[0].ID
		}
	}
	panic("missing campaign encounter")
}
