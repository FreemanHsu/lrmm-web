//go:build v010sim

package session

import (
	"slices"
	"strconv"

	"lrmm/internal/economy"
	"lrmm/internal/pets"
	"lrmm/internal/store"
)

func (s *simRun) firstMix(p *simActor) {
	find := func(kind int) store.Pet {
		for _, x := range p.Assets.Pets {
			if x.Kind == kind {
				return x
			}
		}
		return store.Pet{}
	}
	p.catchKind = 85
	for n := 0; find(85).ID == ""; n++ {
		if n >= 200 {
			s.Fatal("missing core")
		}
		s.fight(s.mob("003", 85))
	}
	p.catchKind = 0
	s.home(p)
	main, sub := find(2), find(85)
	for i, x := range []store.Pet{main, sub} {
		if x.Place != "pocket" {
			s.pet(p, pets.Command{Action: "pet_pocket", Target: x.ID, Slot: 18 + i})
		}
		if x.HP == 0 {
			before := p.coins()
			s.pet(p, pets.Command{Action: "pet_revive", Target: x.ID})
			p.r.GP.PetRevive += before - p.coins()
		}
	}
	for range 3 {
		before := p.coins()
		count := len(p.Assets.Pets)
		s.pet(p, pets.Command{Action: "pet_mix", Target: main.ID, Other: sub.ID, Confirm: true})
		p.r.GP.Mix += before - p.coins()
		p.r.MixAttempts++
		if len(p.Assets.Pets) == count-1 {
			if !p.Assets.RecipeDex["2+85"] || !p.Assets.PetDex[53] || !find(53).Bound {
				s.Fatal("fusion dex or binding")
			}
			return
		}
	}
	s.Fatal("fusion failed")
}

func (s *simRun) workshop(i int) {
	p := s.members[0]
	kind := []int{230, 6091, 236, 6156, 6292}[i]
	p.r.Target = kind
	levels := []int{3, 4, 5, 7, 8}
	type src struct {
		zone string
		kind int
	}
	sources := map[int]src{5407: {"001", 232}, 5401: {"246", 237}, 5405: {"001", 113}, 5403: {"115", 271}, 5406: {"115", 40}, 5400: {"095", 860}, 5414: {"103", 368}, 5416: {"103", 339}}
	for n := 0; p.r.Upgrade < levels[i]; n++ {
		if n > 2500 {
			s.Fatal("workshop stalled", kind, p.r.Upgrade)
		}
		s.visitMerchant(p)
		w := economy.Workshop(s.Atlas, p.Hero, p.Assets, p.Now)
		action, target := "craft", strconv.Itoa(kind)
		v := w["craft"].(map[int]economy.Preview)[kind]
		if p.keep != "" {
			action, target = "enhance", p.keep
			v = w["enhance"].(map[string]economy.Preview)[target]
		}
		if v.Kind != kind {
			s.Fatal("lost equipment", kind, v, p.keep)
		}
		if v.Code == "MATERIAL_REQUIRED" {
			for _, need := range v.Needs {
				source, ok := sources[need[0]]
				if !ok {
					s.Fatal("no source", need)
				}
				for tries := 0; ; tries++ {
					total := 0
					for _, x := range p.Assets.Bag {
						if !x.Bound && x.Kind == need[0] {
							total += x.Qty
						}
					}
					if total >= need[1] {
						break
					}
					if tries > 150 {
						s.Fatal("missing drop", need, source)
					}
					s.fight(s.mob(source.zone, source.kind))
				}
			}
			continue
		}
		if v.Code != "" {
			s.Fatal("blocked workshop", kind, v)
		}
		before := p.coins()
		cmd := economy.Command{Action: action, Target: target, Amount: v.Next, Confirm: true, NPC: w["npc"].(string), Quote: w["quote"].(string), Price: strconv.Itoa(v.Fee)}
		s.check(economy.ApplyWithRoll(s.Atlas, &p.Change, cmd, s.service.roll))
		if before-p.coins() != v.Fee {
			s.Fatal("bad price")
		}
		p.r.Time.Equip += s.Menu
		if action == "craft" {
			p.r.GP.Craft += v.Fee
			p.keep = p.item(kind).ID
			if p.keep == "" {
				s.Fatal("missing output")
			}
		} else {
			p.r.GP.Enhance += v.Fee
			p.r.EnhanceAttempts++
			idx := slices.IndexFunc(p.Assets.Bag, func(x store.Item) bool { return x.ID == p.keep })
			p.r.Upgrade = p.Assets.Bag[idx].Upgrade
		}
	}
	if i == 0 {
		s.firstMix(p)
	} else if i == 4 {
		s.highMix(p)
	}
	s.home(p)
}
