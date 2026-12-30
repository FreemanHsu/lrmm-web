package session

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"slices"

	"lrmm/internal/store"
	sim "lrmm/internal/world"
)

// Account for one simulation tick, once per lease even with several SSE
// subscribers. Position checkpoints pause combat. Pockets and dead pets do
// not accrue time. Pending time survives a rejected or rolled-back change.
func (l *lease) tickGlasses(now int64) (due bool) {
	if len(l.streams) == 0 || l.pending != nil {
		return false
	}
	for _, p := range l.assets.Pets {
		g := p.Gear
		if g.Kind != store.Glasses || p.Place != "team" || !p.Alive() {
			continue
		}
		if l.wear == nil {
			l.wear = make(map[string]int)
		}
		previous := l.wear[g.ID]
		n := min(store.GlassesLifeMS-g.WornMS, previous+1000/sim.TickRate)
		l.wear[g.ID] = n
		if (g.WornMS+n)/1000 != (g.WornMS+previous)/1000 {
			l.dirty = true
		}
		// Do not invalidate an open trade for a periodic save. Actual
		// expiration, like any other asset change, invalidates the offer.
		if g.WornMS+n == store.GlassesLifeMS || n >= 30000 && l.liveTrade(now) == nil {
			due = true
		}
	}
	return due
}

func (l *lease) visibleGear(a store.Assets) store.Assets {
	if len(l.wear) != 0 {
		a.Pets = slices.Clone(a.Pets)
		for i := range a.Pets {
			g := &a.Pets[i].Gear
			g.WornMS += l.wear[g.ID]
		}
	}
	return a
}

// Stage before a team move or unequip, and in the same transaction as
// combat. Expiry removes only this ID, even for identical pairs of lenses.
func (l *lease) stageWear(ch *store.Change) {
	if len(l.wear) == 0 {
		return
	}
	for i := range ch.Assets.Pets {
		g := &ch.Assets.Pets[i].Gear
		if n := l.wear[g.ID]; n != 0 {
			if ch.PetWear == nil {
				ch.PetWear = make(map[string]int)
			}
			ch.PetWear[g.ID] = n
			g.WornMS += n
			if g.WornMS >= store.GlassesLifeMS {
				*g = store.Item{}
				if ch.Op.Result != "" {
					ch.Op.Result += " · "
				}
				ch.Op.Result += "精确护镜已到期"
			}
		}
	}
}

func sealTick(ch *store.Change) {
	ch.Op.RequestID = "tick-" + instance()
	raw, _ := json.Marshal(ch)
	sum := sha256.Sum256(raw)
	ch.Op.Digest = hex.EncodeToString(sum[:])
}

// Called under the lease lock on detach, orderly shutdown and logout.
func (l *lease) saveWear() error {
	if len(l.wear) == 0 {
		return nil
	}
	s := l.service
	s.gameMu.Lock()
	defer s.gameMu.Unlock()
	ch := l.change(s.now().UnixMilli(), "pet_wear")
	l.stageWear(&ch)
	sealTick(&ch)
	if err := s.commit([]store.Change{ch}); err != nil {
		return err
	}
	l.acceptGame(ch)
	return nil
}
