package session

import (
	"fmt"
	stdmaps "maps"

	"lrmm/internal/combat"
	"lrmm/internal/store"
)

type combatEvent struct {
	combat.Effect
	ID      string `json:"id"`
	Version int64  `json:"version"`
}

// Only the owner sees the effects, and only on the live publication. Do not
// attach them to the stored snapshot shared by state reads or peer-only ticks.
func (l *lease) withEffects(st Snapshot) Snapshot {
	if len(l.effects) == 0 {
		return st
	}
	effects := l.effects
	l.effects = nil
	if !st.Ready || len(l.streams) == 0 {
		return st
	}
	events := make([]combatEvent, len(effects))
	for i, effect := range effects {
		events[i] = combatEvent{Effect: effect, ID: fmt.Sprintf("%d:%d", st.LastEventID, i), Version: l.assets.Version}
	}
	st.World = stdmaps.Clone(st.World)
	game := stdmaps.Clone(st.World["game"].(map[string]any))
	game["combat_events"] = events
	st.World["game"] = game
	return st
}

func (l *lease) actionEffects(r Request, casting combat.Effect, interrupted bool) {
	if interrupted {
		casting.Kind = "interrupt"
		l.effects = append(l.effects, casting)
	}
	switch r.Action {
	case "cast":
		if e, ok := l.service.arena.Casting(l.actor.ID); ok {
			l.effects = append(l.effects, e)
		}
	case "group_attack":
		for _, member := range r.Members {
			kind, id := "pet", member
			if member == combat.HeroOnly {
				kind, id = "hero", l.actor.ID
			}
			l.effects = append(l.effects, combat.Effect{Kind: "attack", SourceKind: kind, Source: id, TargetKind: "monster", Target: r.Target})
		}
	case "attack", "pet_attack", "hero_attack":
		e := combat.Effect{Kind: "attack", SourceKind: "hero", Source: l.actor.ID, TargetKind: "monster", Target: r.Target}
		if r.Action == "pet_attack" {
			e.SourceKind, e.Source, e.Target = "pet", r.Target, r.Other
		}
		l.effects = append(l.effects, e)
	case "stop":
		l.effects = append(l.effects, personal("stop", l.actor.ID, 0))
	}
}

func personal(kind, hero string, amount int) combat.Effect {
	return combat.Effect{Kind: kind, SourceKind: "hero", Source: hero, TargetKind: "hero", Target: hero, Amount: amount}
}

// Called only after the entire transaction has committed. Crossing the entry
// boundary retires all prior effects, including lethal damage in the old map.
func (l *lease) settlementEffects(ch store.Change) {
	if position(ch.Hero) != position(l.actor) {
		l.effects = nil
		if ch.Reason == "revival" {
			l.effects = append(l.effects, personal("revive", ch.Hero.ID, ch.ReviveFee))
		}
		return
	}
	if ch.Hero.Level > l.actor.Level {
		e := personal("level", ch.Hero.ID, ch.Hero.Level)
		e.Points = ch.Assets.Points - l.assets.Points
		l.effects = append(l.effects, e)
	}
	if ch.Pickup != "" {
		if d, ok := l.service.drops[ch.Pickup]; ok {
			l.effects = append(l.effects, combat.Effect{Kind: "pickup", SourceKind: "drop", Source: d.ID, TargetKind: "hero", Target: ch.Hero.ID, Resource: d.Kind, Amount: d.Qty})
		}
	}
}
