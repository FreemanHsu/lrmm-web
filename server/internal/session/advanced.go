package session

import "lrmm/internal/combat"

// Auto use is requested by an opted-in connected client, never by the game tick.
// It can only accompany an explicit attack order. No scanning or retargeting.
func (l *lease) checkPetAuto(r Request) string {
	if r.Mode == "" {
		return ""
	}
	if r.Mode != "auto" || len(l.streams) == 0 || !l.state.Ready || l.pending != nil || l.resting || l.target == "" || r.Other == "" || l.solo != "" && l.solo != r.Other {
		return "INVALID_STATE"
	}
	if r.Key == "bite" || r.Key == "pet_flame" {
		if r.Target != l.target {
			return "INVALID_TARGET"
		}
	} else if r.Target != "" {
		return "INVALID_TARGET"
	}
	for _, v := range l.assets.Pets {
		if v.ID == r.Other && v.Place == "team" && v.HP > 0 && combat.PetSkillEnabled(r.Key, v.Kind) {
			return ""
		}
	}
	return "INVALID_PET"
}
