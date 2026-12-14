//go:build perf86

package session

import (
	"fmt"
	"lrmm/internal/combat"
	"lrmm/internal/maps"
	"lrmm/internal/party"
	"lrmm/internal/store"
	sim "lrmm/internal/world"
	"time"
)

// Deliberately nil db, no network, no timers or production entry point.
// A fixed monotonic position checkpoint clock keeps the synchronous CPU
// benchmark independent from PostgreSQL. All 3 pets are visible at spawn.
type perfCrowd struct {
	s     *Service
	seats []*lease
	feeds []chan Event
}

func newPerfCrowd(n int) *perfCrowd {
	a, err := maps.Load()
	if err != nil {
		panic(err)
	}
	now := time.Unix(1700000000, 0)
	s := &Service{atlas: a, transfers: planTransfers(a), now: func() time.Time { return now }, leases: map[string]*lease{}, parties: party.New(), rotations: map[string]rotation{}, arena: combat.New(a), drops: map[string]store.Drop{}}
	p := &perfCrowd{s: s}
	for i := 0; i < n; i++ {
		id := fmt.Sprintf("%d", 1000+i)
		hero := store.Character{ID: id, Name: "试验" + id, Level: 50, Map: "057", Cell: maps.Cell{91, 110}, EntryLayer: 254, Gold: "1000", Experience: "0", Stats: store.Templates()[0].Stats, ContentVersion: 2}
		hero.Stats.HP = combat.MaxHP(hero)
		hero.Stats.MP = combat.MaxMP(hero)
		stream := make(chan Event, 16)
		l := &lease{service: s, account: id, token: id, expires: now.Add(time.Hour), timer: &time.Timer{}, state: Snapshot{Ready: true, Phase: "online", Epoch: 1, EntryGeneration: 1, Characters: []store.Character{hero}}, actor: hero, streams: map[chan Event]struct{}{stream: {}}, motion: sim.Motion{Pos: position(hero)}, savedAt: now, dirty: true}
		l.assets.Version = 1
		for slot, kind := range []int{2, 85, 5} {
			l.assets.Pets = append(l.assets.Pets, store.Pet{ID: fmt.Sprintf("%032d", i*3+slot+1), Slot: slot, Kind: kind, Place: "team", Level: 8, HP: 100, MaxHP: 100, MP: 50, MaxMP: 50})
		}
		l.motion.Stop()
		l.resetTeam()
		for range 8 {
			l.follow()
		}
		s.leases[id] = l
		p.seats = append(p.seats, l)
		p.feeds = append(p.feeds, stream)
	}
	s.step()
	for i, l := range p.seats {
		if len(l.peers) != n-1 || len(l.companions(position(l.actor))) != 3 || len(p.feeds[i]) != 1 {
			panic("invalid projection")
		}
		<-p.feeds[i]
	}
	return p
}

func (p *perfCrowd) tick(mode string) int {
	switch mode {
	case "walk":
		for _, l := range p.seats {
			if l.motion.Moving {
				continue
			}
			target := maps.Cell{94, 113}
			if l.actor.Cell == target {
				target = maps.Cell{88, 108}
			}
			if err := l.motion.Move(p.s.atlas, target); err != nil {
				panic(err)
			}
			l.dirty = true
		}
	case "refresh":
		for _, l := range p.seats {
			l.dirty = true
		}
	case "one":
		p.seats[0].motion.Direction ^= 1
		p.seats[0].dirty = true
	}
	p.s.step()
	n := 0
	for _, ch := range p.feeds {
		if len(ch) > 0 {
			<-ch
			n++
		}
	}
	return n
}

func PerfEvent(n int) Event {
	p := newPerfCrowd(n)
	p.seats[0].publish("world", "")
	return <-p.feeds[0]
}
