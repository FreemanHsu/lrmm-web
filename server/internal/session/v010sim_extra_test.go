//go:build v010sim

package session

import (
	"lrmm/internal/pets"
	"lrmm/internal/store"
)

// The workshop clone starts at a naturally reached Lv190. Take drops,
// revive, deploy, train and return both parents before mixing. Don't
// award a recipe or set pet grades directly.
func (s *simRun) highMix(p *simActor) {
	at := func(kind int) store.Pet {
		for _, pet := range p.Assets.Pets {
			if pet.Kind == kind {
				return pet
			}
		}
		return store.Pet{}
	}
	for slot, source := range []struct {
		zone string
		kind int
	}{{"108", 1912}, {"107", 1905}} {
		p.catchKind = source.kind
		for n := 0; at(source.kind).ID == ""; n++ {
			if n >= 60 {
				s.Fatal("core source", source)
			}
			s.fight(s.mob(source.zone, source.kind))
			p.r.ParentKills[slot]++
		}
		p.catchKind = 0
		x := at(source.kind)
		s.home(p)
		if x.HP == 0 {
			before := p.coins()
			s.pet(p, pets.Command{Action: "pet_revive", Target: x.ID})
			p.r.GP.PetRevive += before - p.coins()
		}
		s.pet(p, pets.Command{Action: "pet_team", Target: x.ID, Slot: slot})
	}
	for at(1912).Level < 186 || at(1905).Level < 178 {
		if p.r.TrainKills >= 500 {
			s.Fatal("training stalled")
		}
		s.fight(s.nearest(p.Hero.Level, 200))
		p.r.TrainKills++
	}
	s.home(p)
	main, sub := at(1912), at(1905)
	for i, x := range []store.Pet{main, sub} {
		s.pet(p, pets.Command{Action: "pet_pocket", Target: x.ID, Slot: 18 + i})
	}
	p.r.ParentLevels = [2]int{main.Level, sub.Level}
	for range 3 {
		count := len(p.Assets.Pets)
		before := p.coins()
		s.pet(p, pets.Command{Action: "pet_mix", Target: main.ID, Other: sub.ID, Confirm: true})
		p.r.GP.Mix += before - p.coins()
		p.r.MixAttempts++
		if len(p.Assets.Pets) == count-1 {
			if at(1912).ID != "" || at(1905).ID != "" || at(1268).ID == "" || !p.Assets.RecipeDex["1912+1905"] || !p.Assets.PetDex[1268] {
				s.Fatal("high mix result")
			}
			p.r.MixProduct = 1268
			return
		}
	}
	s.Fatal("high mix failed")
}

// Same-map seat three has no target, no cast and no companion action.
// Keep the negative control separate from ordinary seat statistics.
func (s *simRun) verifyObserver(p *simActor) {
	b := s.fork(p, 3)
	b.open("observer", 50)
	idle := b.members[2]
	for range 10 {
		b.fight(b.mob("052", 259))
	}
	if idle.r.Eligible != 0 || idle.r.XP != 0 || idle.r.GP.Kill != 0 || idle.r.Picked != 0 || idle.r.CoreDrops != 0 || idle.Assets.MaterialMiss[8624] != p.Assets.MaterialMiss[8624] {
		s.Fatal("observer participation", idle.r)
	}
	for _, q := range b.members[:2] {
		p.r.ActiveRed += q.r.Materials[8624]
	}
	if p.r.ActiveRed == 0 {
		s.Fatal("observer test missing active credit")
	}
	p.r.ObserverKills = idle.r.Kills
}
