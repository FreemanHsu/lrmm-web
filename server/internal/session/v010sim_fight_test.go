//go:build v010sim

package session

import (
	"fmt"
	"strconv"

	"lrmm/internal/combat"
	"lrmm/internal/economy"
	"lrmm/internal/growth"
	"lrmm/internal/maps"
	"lrmm/internal/pets"
	"lrmm/internal/store"
	simworld "lrmm/internal/world"
)

func (s *simRun) syncTime() {
	last := 0
	for _, p := range s.members {
		last = max(last, p.r.Time.elapsed())
	}
	for _, p := range s.members {
		p.r.Time.Idle += last - p.r.Time.elapsed()
	}
}
func (s *simRun) fight(m combat.Encounter) {
	for range 4 {
		if s.attempt(m) {
			return
		}
	}
	s.fail(s.members[0], m, "repeated defeat")
}

func (s *simRun) attempt(m combat.Encounter) bool {
	a := s.service.arena
	for _, p := range s.members {
		s.heal(p, m.Boss)
		if len(p.Assets.Bag) > 64 {
			s.home(p)
			s.sell(p)
		}
		s.goTo(p, m.Zone, m.Cell)
		if len(s.members) > 1 {
			p.r.Time.Party += s.Party
		}
	}
	s.syncTime()
	site := maps.Position{Map: m.Zone, Layer: m.Layer, Cell: m.Cell}
	idle := max(0, s.next[site]-s.now())
	for _, p := range s.members {
		p.r.Time.Idle += idle
		p.r.Time.Battle += s.Aim
	}
	const step = 1000 / simworld.TickRate
	target := a.V010Target(m, (s.now()-s.lastStep)/step)
	crew := make([]combat.Player, len(s.members))
	for i, p := range s.members {
		c := combat.Player{Hero: economy.Effective(p.Hero, p.Assets), Target: target}
		if len(crew) > 1 {
			c.Party = "offline"
			c.PartyVersion = 1
			c.Admission = c.Hero.ID
			c.Mode = "round"
		}
		if p.r.Mode == "observer" && i == 2 {
			c.Target = ""
			crew[i] = c
			continue
		}
		for _, pet := range p.Assets.Pets {
			if pet.Place == "team" {
				c.Team = append(c.Team, combat.Companion{Pet: pets.Effective(pet, p.Hero.Level), Race: pets.Race(pet.Kind), GearPower: pets.PowerBonus(pets.Effective(pet, p.Hero.Level)) + pets.GearBonus(pet), Cell: m.Cell})
			}
		}
		key := store.CareerKey(p.Hero.Type)
		if p.Assets.Skills[key] > 0 && (m.Boss || p.r.Kills%4 == 0) {
			aim := target
			if key == "renewal" {
				aim = ""
			}
			code := a.Cast(&p.Change, c, key, aim, "")
			if code == "" {
				p.r.Casts++
				c.Hero.Stats.MP = p.Hero.Stats.MP
			} else if code != "SKILL_COOLDOWN" && code != "INSUFFICIENT_MP" {
				s.check(code)
			}
		}
		crew[i] = c
	}
	for tick := 1; tick <= 180*simworld.TickRate; tick++ {
		hits := a.Step(crew)
		killed, defeated := false, false
		for _, o := range hits {
			i, _ := strconv.Atoi(o.ID)
			p := s.members[i-1]
			if o.Dead || o.HP <= 0 {
				before := p.coins()
				recoverHero(&p.Change)
				p.r.GP.Revive += before - p.coins()
				p.r.Deaths++
				defeated = true
				continue
			}
			p.Hero.Stats.HP, p.Hero.Stats.MP = o.HP, o.MP
			crew[i-1].Hero.Stats.HP, crew[i-1].Hero.Stats.MP = o.HP, o.MP
			if len(o.PetHP) > 0 {
				for j, pet := range p.Assets.Pets {
					if hp, ok := o.PetHP[pet.ID]; ok {
						p.Assets.Pets[j].HP = growth.Restore(pet.HP, pet.MaxHP, pets.Effective(pet, p.Hero.Level).MaxHP, hp)
					}
				}
				for j, pet := range crew[i-1].Team {
					if hp, ok := o.PetHP[pet.ID]; ok {
						crew[i-1].Team[j].HP = hp
					}
				}
			}
			if o.Kill != "" {
				killed = true
			}
		}
		if defeated {
			// The party abandons a failed attempt and regroups. No invented
			// kill, reward or instant return to the field after revival.
			if killed {
				s.Fatal("inconsistent single-target outcome")
			}
			for _, p := range s.members {
				p.r.Time.Battle += tick * step
				a.Interrupt(p.Hero.ID)
			}
			s.lastStep = s.now()
			return false
		}
		if !killed {
			continue
		}
		for _, p := range s.members {
			p.r.Time.Battle += tick * step
			p.r.Kills++
			if m.Boss {
				p.r.Bosses++
			}
			a.Interrupt(p.Hero.ID)
		}
		s.lastStep = s.now()
		s.next[site] = s.deadline(m)
		shares, rotation := s.service.payouts(nil, hits)
		s.service.rotations = rotation
		if len(shares) == 0 {
			s.fail(s.members[0], m, "no eligible actor")
		}
		gp := 0
		for _, p := range s.members {
			for _, award := range shares[p.Hero.ID] {
				gp += award.row.GP
				s.accept(p, award)
			}
		}
		for _, o := range hits {
			if o.Kill != "" && o.Gold != gp {
				s.Fatal("GP did not conserve", o.Gold, gp)
			}
		}
		return true
	}
	s.fail(s.members[0], m, "timeout")
	return false
}
func (s *simRun) accept(p *simActor, award payout) {
	p.Now = int64(s.lastStep) + 1
	p.Settlements = p.Settlements[:0]
	s.service.applyShare(&p.Change, "", award)
	r := p.Settlements[0]
	if r.ForfeitGP != 0 || r.ForfeitXP != 0 {
		s.Fatal("balance overflow")
	}
	p.r.Eligible++
	p.r.XP += r.HeroXP
	p.r.GP.Kill += r.GP
	for _, d := range r.Drops {
		if d.Kind > coreBase {
			p.r.CoreDrops++
			if !(p.r.Mode == "workshop" && p.catchKind > 0 && d.Kind == coreBase+p.catchKind) && (len(p.Assets.Pets) >= 3 || p.r.Mode != "solo") {
				continue
			}
		}
		if d.Kind >= 354 && d.Kind <= 357 && (p.Assets.Quests[2] == 2 || p.item(d.Kind).ID != "") {
			continue
		}
		s.service.drops[d.ID] = d
		s.check(s.service.pickup(&p.Change, d.ID, true))
		delete(s.service.drops, d.ID)
		p.r.Picked++
		p.r.Time.Supply += s.Pickup
		if combat.PersonalMaterial(d.Kind) {
			p.r.Materials[d.Kind]++
		}
		if d.Kind == 8624 || d.Kind == 8627 || d.Kind == 8630 || d.Kind == 8633 {
			p.r.Crystals++
		}
		if d.Kind > coreBase {
			p.r.Cores++
		}
	}
	if p.r.Mode == "solo" {
		for i, pet := range p.Assets.Pets {
			if pet.Place != "pocket" || pet.Alive() || i >= 3 {
				continue
			}
			s.home(p)
			before := p.coins()
			s.pet(p, pets.Command{Action: "pet_revive", Target: pet.ID})
			p.r.GP.PetRevive += before - p.coins()
			s.pet(p, pets.Command{Action: "pet_team", Target: pet.ID, Slot: i})
		}
	}
}

// Each seat starts from the same naturally reached solo state. Pet cooldown
// keys must be disjoint even though the fixtures are copies.
func (s *simRun) fork(p *simActor, n int) *simRun {
	var actors []*simActor
	for i := range n {
		q := &simActor{Change: store.Change{Hero: p.Hero, Assets: copyAssets(p.Assets), Now: 1}}
		q.Hero.ID = strconv.Itoa(i + 1)
		for j := range q.Assets.Pets {
			q.Assets.Pets[j].ID = fmt.Sprintf("seat%dpet%d", i, j)
		}
		actors = append(actors, q)
	}
	return s.simWorld.run(s.seed, actors...)
}
