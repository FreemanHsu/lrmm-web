package combat_test

import (
	"encoding/json"
	"testing"

	"lrmm/internal/combat"
	"lrmm/internal/economy"
	"lrmm/internal/maps"
	"lrmm/internal/store"
)

// In the economy simulation a boss fight can outlast a full health bar.
// Bring at most one large HP potion into the encounter. Use the same bag,
// shop quote and budget as the pre-fight healing code.
type bossDose struct{ id string }

func (s *campaign) packDose(r *stageSample, boss bool) bossDose {
	if !boss || combat.MaxHP(s.Hero) < 600 {
		return bossDose{}
	}
	if s.find(4338).ID == "" {
		before := s.coins()
		s.buy(4338)
		r.supplies += before - s.coins()
	}
	return bossDose{id: s.find(4338).ID}
}

func (d *bossDose) drink(s *campaign, r *stageSample) {
	hp := s.Hero.Stats.HP
	if d.id == "" || hp > 300 || hp <= 0 {
		return
	}
	before := s.find(4338)
	if before.ID != d.id || before.Qty < 1 {
		s.Fatal("missing reserved medicine")
	}
	s.act(economy.Command{Action: "use", Target: d.id})
	remaining := 0
	for _, item := range s.Assets.Bag {
		if item.ID == d.id {
			remaining = item.Qty
		}
	}
	if s.Hero.Stats.HP != hp+300 || remaining != before.Qty-1 {
		s.Fatal("invalid boss dose")
	}
	d.id = ""
	r.rescue++
	r.hp++
}

func TestCampaignReserve(t *testing.T) {
	atlas, err := maps.Load()
	if err != nil {
		t.Fatal(err)
	}
	s := &campaign{T: t, atlas: atlas, Change: &store.Change{Hero: store.Character{
		ID: "1", Type: 3, Level: 140, Stats: store.Templates()[3].Stats, Gold: "1000", Experience: "0"}, Now: 1}}
	s.home()
	shop, err := json.Marshal(economy.View(atlas, s.Hero, s.Assets, 1))
	if err != nil {
		t.Fatal(err)
	}
	if err := json.Unmarshal(shop, &s.shop); err != nil {
		t.Fatal(err)
	}
	r := &stageSample{}
	if s.packDose(r, false).id != "" || s.coins() != 1000 {
		t.Fatal("ordinary encounter")
	}
	dose := s.packDose(r, true)
	if dose.id == "" || r.supplies != 45 || s.coins() != 955 || s.find(4338).Qty != 1 {
		t.Fatal("dose cost")
	}
	// A dose left unused in one encounter must not cost anything on the next.
	dose = s.packDose(r, true)
	if r.supplies != 45 || s.coins() != 955 || s.find(4338).Qty != 1 {
		t.Fatal("duplicate charge")
	}
	s.Hero.Map = "177"
	s.Hero.Cell = maps.Cell{220, 36}
	for _, hp := range []int{301, 0} {
		s.Hero.Stats.HP = hp
		dose.drink(s, r)
		if s.Hero.Stats.HP != hp || r.rescue != 0 || s.find(4338).Qty != 1 {
			t.Fatal("early dose or free revival")
		}
	}
	s.Hero.Stats.HP = 300
	dose.drink(s, r)
	if s.Hero.Stats.HP != 600 || s.find(4338).ID != "" || r.rescue != 1 || r.hp != 1 {
		t.Fatal("dose effect")
	}
	if !economy.Add(&s.Assets, 4338, 1) {
		t.Fatal("add second bottle")
	}
	s.Hero.Stats.HP = 100
	dose.drink(s, r)
	if s.Hero.Stats.HP != 100 || s.find(4338).Qty != 1 || r.rescue != 1 || r.hp != 1 {
		t.Fatal("second dose in one encounter")
	}
}
