package combat_test

import (
	"encoding/json"
	"lrmm/content"
	"math/rand/v2"
	"os"
	"slices"
	"strconv"
	"testing"

	"lrmm/internal/combat"
	"lrmm/internal/economy"
	"lrmm/internal/growth"
	"lrmm/internal/maps"
	"lrmm/internal/pets"
	"lrmm/internal/store"
	"lrmm/internal/tuning"
	"lrmm/internal/world"
)

type sampleItem struct {
	Name, Part, Template, Sell string
	Level                      int
}
type sampleLine struct {
	Slot, Kind int
	Price      string
}
type sampleMarket struct {
	Items map[int]sampleItem
	Shop  struct{ Lines []sampleLine }
}
type stageSample struct {
	kills, ticks, coins, sale, supplies, equipment, skills          int
	casts, hp, mp, rescue, cores, crystals, gearDrops, rare, bosses int
}
type campaign struct {
	*testing.T
	*store.Change
	atlas    *maps.Atlas
	arena    *combat.Arena
	rng      *rand.Rand
	shop     sampleMarket
	monsters []combat.Encounter
	team     int
}

func (s *campaign) ensure(code string) {
	s.Helper()
	if code != "" {
		s.Fatal(code, s.Hero.Level, s.Hero.Gold, s.Op.Result)
	}
}
func (s *campaign) coins() int            { v, _ := strconv.Atoi(s.Hero.Gold); return v }
func (s *campaign) act(c economy.Command) { s.Helper(); s.ensure(economy.Apply(s.atlas, s.Change, c)) }
func (s *campaign) pet(c pets.Command) {
	s.Helper()
	if c.Action == "pet_revive" {
		c.Terms = &pets.MixTerms{Price: strconv.Itoa(tuning.Current().ReviveGP)}
	}
	s.ensure(pets.Apply(s.atlas, s.Change, c, s.rng.IntN))
}
func (s *campaign) home() {
	s.Hero.Map = "057"
	s.Hero.Cell = maps.Cell{91, 110}
	s.Hero.EntryLayer = 254
}
func (s *campaign) find(kind int) store.Item {
	for _, v := range s.Assets.Bag {
		if v.Kind == kind {
			return v
		}
	}
	return store.Item{}
}
func (s *campaign) order(action string, l economy.Line) {
	// This economy-only sample already returns to town after each kill.
	// Visit the merchant, then resume pet care at the original service area.
	origin := s.Hero.Cell
	s.Hero.Cell = maps.Cell{100, 105}
	n := economy.View(s.atlas, s.Hero, s.Assets, 1)["shop"].(map[string]any)
	s.act(economy.Command{Action: action, Quote: n["quote"].(string), NPC: n["npc"].(string), Price: l.Price, Lines: []economy.Line{l}, Confirm: true})
	s.Hero.Cell = origin
}
func (s *campaign) buy(kind int) {
	for _, v := range s.shop.Shop.Lines {
		if v.Kind == kind {
			s.order("buy", economy.Line{Slot: v.Slot, Qty: 1, Price: v.Price})
			return
		}
	}
	s.Fatal("unavailable item", kind)
}
func (s *campaign) equip() {
	for _, v := range s.shop.Shop.Lines {
		d := s.shop.Items[v.Kind]
		if d.Part == "" || s.Hero.Level < d.Level || d.Template != "" && d.Template != strconv.Itoa(s.Hero.Type) {
			continue
		}
		old := s.Assets.Gear[d.Part]
		price, _ := strconv.Atoi(v.Price)
		if s.shop.Items[old.Kind].Level >= d.Level || s.coins() < price+1000 {
			continue
		}
		s.buy(v.Kind)
		s.act(economy.Command{Action: "equip", Target: s.find(v.Kind).ID})
	}
}
func (s *campaign) learn() {
	for _, row := range s.arena.Skills(s.Hero, s.Assets)["rows"].([]map[string]any) {
		if row["cost"].(int) == 0 || row["required_level"].(int) > s.Hero.Level || row["cost"].(int) > s.coins() {
			continue
		}
		if s.arena.Skills(s.Hero, s.Assets)["points"] == 0 {
			break
		}
		s.ensure(combat.Learn(s.Change, row["key"].(string)))
	}
}
func (s *campaign) heal(r *stageSample, full bool) {
	h := &s.Hero
	for _, k := range []int{8344, 8345} {
		stat, cap := &h.Stats.HP, combat.MaxHP(*h)
		small, large := 60, 4338
		if k == 8345 {
			stat, cap = &h.Stats.MP, combat.MaxMP(*h)
			small, large = 30, 4339
		}
		if !full && *stat*4 >= 3*cap {
			continue
		}
		for *stat < cap {
			kind := k
			if cap-*stat >= 5*small {
				kind = large
			}
			if s.find(kind).ID == "" {
				before := s.coins()
				s.buy(kind)
				r.supplies += before - s.coins()
			}
			s.act(economy.Command{Action: "use", Target: s.find(kind).ID})
			if k == 8344 {
				r.hp++
			} else {
				r.mp++
			}
		}
	}
}
func (s *campaign) fight(r *stageSample, m combat.Encounter) {
	s.heal(r, m.Boss)
	reserve := s.packDose(r, m.Boss)
	h, b := &s.Hero, &s.Assets
	h.Map, h.Cell, h.EntryLayer = m.Zone, m.Cell, m.Layer
	p := combat.Player{Hero: economy.Effective(*h, *b), Target: s.arena.CampaignTarget(m)}
	for _, pet := range b.Pets {
		e := pets.Effective(pet, h.Level)
		p.Team = append(p.Team, combat.Companion{Pet: e, Cell: m.Cell, Race: pets.Race(pet.Kind), GearPower: pets.GearBonus(pet) + pets.PowerBonus(e)})
	}
	key := store.CareerKey(h.Type)
	if b.Skills[key] > 0 && (m.Boss || r.kills%4 == 0) {
		target := p.Target
		if key == "renewal" {
			target = ""
		}
		if code := s.arena.Cast(s.Change, p, key, target, ""); code == "" {
			r.casts++
			p.Hero.Stats.MP = h.Stats.MP
		} else if code != "SKILL_COOLDOWN" {
			s.Fatal(code)
		}
	}
	for range 180 * world.TickRate {
		r.ticks++
		out := s.arena.Step([]combat.Player{p})
		if len(out) == 0 {
			continue
		}
		o := out[0]
		if o.Dead || o.HP <= 0 || o.Stop && o.Kill == "" {
			s.Fatal("failed", h.Level, m.Kind, r.kills, o)
		}
		h.Stats.HP, h.Stats.MP = o.HP, o.MP
		if o.Kill == "" {
			reserve.drink(s, r)
			p.Hero.Stats.HP, p.Hero.Stats.MP = h.Stats.HP, h.Stats.MP
			continue
		}
		if len(o.Eligible) != 1 || o.Eligible[0] != h.ID {
			s.Fatal("credit", o)
		}
		s.home()
		s.award(r, o)
		if m.Boss {
			r.bosses++
		}
		return
	}
	s.Fatal("timeout", h.Level, m.Kind)
}
func (s *campaign) award(r *stageSample, o combat.Outcome) {
	r.kills++
	r.coins += o.Gold
	s.Hero.Gold = strconv.Itoa(s.coins() + o.Gold)
	for _, k := range o.Personal[s.Hero.ID] {
		switch k {
		case 8624, 8627, 8630, 8633:
			r.crystals++
		}
	}
	for _, kind := range o.Items {
		gear, rare := economy.DropPolicy(kind)
		if !gear && kind != 8344 && kind != 4338 && kind != 4339 {
			continue
		}
		if !economy.Add(&s.Assets, kind, 1) {
			s.Fatal("bag", kind)
		}
		if !gear {
			continue
		}
		r.gearDrops++
		if rare {
			r.rare++
		}
		// Always liquidate the actual drop, never sell prior equipment twice.
		item := s.Assets.Bag[len(s.Assets.Bag)-1]
		before := s.coins()
		s.order("sell", economy.Line{ID: item.ID, Slot: item.Slot, Qty: 1, Price: s.shop.Items[kind].Sell})
		r.sale += s.coins() - before
	}
	var eligible []int
	for i, v := range s.Assets.Pets {
		if v.Level < growth.MaxLevel {
			eligible = append(eligible, i)
		}
	}
	owner, shares := growth.KillXP(o.Kind, o.XP, len(eligible), s.Assets.PetCursor)
	if o.XP > owner {
		s.Assets.PetCursor++
	}
	for i, k := range eligible {
		pets.Gain(&s.Assets.Pets[k], shares[i])
	}
	points := combat.Gain(&s.Hero, owner)
	if points > 3 {
		s.Fatal("skipped level", s.Hero.Level)
	}
	s.Hero.Stats.Str += points / 3
	s.Hero.Stats.Dex += points / 3
	s.Hero.Stats.Aim += points / 3
	if pets.Roll(&s.Assets, o.Kind, s.rng.IntN) {
		r.cores++
		if len(s.Assets.Pets) < s.team {
			if !pets.PickupCore(&s.Assets, o.Kind) {
				s.Fatal("pickup")
			}
			i := len(s.Assets.Pets) - 1
			id := s.Assets.Pets[i].ID
			before := s.coins()
			s.pet(pets.Command{Action: "pet_revive", Target: id})
			s.pet(pets.Command{Action: "pet_team", Target: id, Slot: i})
			r.supplies += before - s.coins()
		}
	}
}
func (s *campaign) route() {
	done := map[string]bool{}
	bounds := []int{20, 50, 100, 150, 200}
	last := 0
	for _, end := range bounds {
		r := stageSample{}
		start := s.coins()
		for s.Hero.Level <= end && s.Hero.Level < 200 {
			before := s.coins()
			s.learn()
			r.skills += before - s.coins()
			before = s.coins()
			s.equip()
			r.equipment += before - s.coins()
			var selected combat.Encounter
			best := 1000
			for _, m := range s.monsters {
				if m.Level <= last || m.Level > end {
					continue
				}
				if m.Boss {
					if s.team == 3 && m.Level <= s.Hero.Level && !done[m.Zone] {
						selected = m
						done[m.Zone] = true
						break
					}
					continue
				}
				if m.Level > s.Hero.Level && s.Hero.Level <= 20 {
					continue
				}
				delta := max(m.Level-s.Hero.Level, s.Hero.Level-m.Level)
				if delta < best {
					selected = m
					best = delta
				}
			}
			if selected.Kind == 0 || r.kills >= 15000 {
				s.Fatal("no route", s.Hero.Level)
			}
			s.fight(&r, selected)
		}
		if s.team == 3 {
			for _, m := range s.monsters {
				if m.Boss && m.Level <= end && !done[m.Zone] {
					s.fight(&r, m)
					done[m.Zone] = true
				}
			}
		}
		if s.coins() != start+r.coins+r.sale-r.equipment-r.skills-r.supplies {
			s.Fatal("wallet", s.coins(), r)
		}
		levels := []int{}
		for _, p := range s.Assets.Pets {
			levels = append(levels, p.Level)
		}
		s.Logf("type=%d team=%d end=%d kills=%d sec=%.1f gp=%d sale=%d gear=%d supplies=%d skills=%d balance=%d hp=%d mp=%d crystals=%d drops=%d rare=%d cores=%d cast=%d rank=%d pets=%v boss=%d", s.Hero.Type, s.team, end, r.kills, float64(r.ticks)/world.TickRate, r.coins, r.sale, r.equipment, r.supplies, r.skills, s.coins(), r.hp, r.mp, r.crystals, r.gearDrops, r.rare, r.cores, r.casts, s.Assets.Skills[store.CareerKey(s.Hero.Type)], levels, r.bosses)
		if r.rescue > r.bosses || r.rescue > r.hp {
			s.Fatal("extra boss potion", r)
		}
		s.Logf("stage %d: %d emergency doses included in HP total", end, r.rescue)
		last = end
	}
	if s.Hero.Level != 200 || len(s.Assets.Pets) != s.team || s.team == 3 && len(done) != 15 || s.Assets.Skills[store.CareerKey(s.Hero.Type)] != 3 {
		s.Fatal("incomplete")
	}
	for _, part := range []string{"weapon", "armor", "gloves"} {
		if s.shop.Items[s.Assets.Gear[part].Kind].Level < 180 {
			s.Fatal("gear", part)
		}
	}
}

func TestCampaignEconomy(t *testing.T) {
	if testing.Short() {
		t.Skip("full-route simulation")
	}
	atlas, err := maps.Load()
	if err != nil {
		t.Fatal(err)
	}
	monsters, _, err := combat.Publication(atlas)
	if err != nil {
		t.Fatal(err)
	}
	for _, tc := range [][2]int{{0, 3}, {1, 3}, {2, 3}, {3, 3}, {0, 0}, {0, 1}} {
		typ, team := tc[0], tc[1]
		t.Run("class"+strconv.Itoa(typ)+"-pets"+strconv.Itoa(team), func(t *testing.T) {
			t.Parallel()
			s := &campaign{T: t, Change: &store.Change{Hero: store.Character{ID: "1", Type: typ, Level: 1, Stats: store.Templates()[typ].Stats, Gold: "1000", Experience: "0"}, Now: 1}, atlas: atlas, arena: combat.CampaignArena(atlas, 41), rng: rand.New(rand.NewPCG(81, 28)), team: team, monsters: monsters}
			s.home()
			s.Assets.BoundGold = 1000
			shop, _ := json.Marshal(economy.View(atlas, s.Hero, s.Assets, 1))
			if err := json.Unmarshal(shop, &s.shop); err != nil {
				t.Fatal(err)
			}
			s.act(economy.Command{Action: "grant", Target: "equipment"})
			for _, i := range slices.Clone(s.Assets.Bag) {
				s.act(economy.Command{Action: "equip", Target: i.ID})
			}
			s.act(economy.Command{Action: "grant", Target: "supplies"})
			if team > 0 {
				s.pet(pets.Command{Action: "pet_grant", Target: "2"})
				s.pet(pets.Command{Action: "pet_team", Target: s.Assets.Pets[0].ID})
			}
			s.route()
		})
	}
}

// Independent collection experiment. Count species rolls and the exact
// training XP, but do not grant a second set of kill rewards to the route.
func TestCampaignFusion(t *testing.T) {
	atlas, err := maps.Load()
	if err != nil {
		t.Fatal(err)
	}
	wild, _, err := combat.Publication(atlas)
	if err != nil {
		t.Fatal(err)
	}
	available := map[int]bool{}
	for _, m := range wild {
		if rate, _ := pets.CoreOdds(m.Kind); rate > 0 {
			available[m.Kind] = true
		}
	}
	raw, err := os.ReadFile("../../content/inventory/index.json")
	if err != nil {
		t.Fatal(err)
	}
	var inv struct {
		Stages []struct {
			Max     int
			Recipes [][2]int
		}
	}
	if err = json.Unmarshal(raw, &inv); err != nil {
		t.Fatal(err)
	}
	// Append only the reviewed extension directions. Group by the greater
	// of the two required parental training levels, never infer a reverse key.
	levels := map[int]int{}
	for _, m := range wild {
		levels[m.Kind] = m.Level
	}
	for _, row := range content.Current.Recipes {
		threshold := max(levels[row[0]]+2*row[3], levels[row[1]]+2*row[4])
		for i := range inv.Stages {
			if inv.Stages[i].Max >= threshold {
				inv.Stages[i].Recipes = append(inv.Stages[i].Recipes, [2]int{row[0], row[1]})
				break
			}
		}
	}
	publication, err := pets.Publication()
	if err != nil {
		t.Fatal(err)
	}
	active := map[[2]int][6]int{}
	for _, p := range publication["recipes"].([][6]int) {
		active[[2]int{p[0], p[1]}] = p
	}
	s := &campaign{T: t, Change: &store.Change{Hero: store.Character{Gold: "1000000"}}, atlas: atlas, rng: rand.New(rand.NewPCG(33, 72))}
	s.home()
	for _, st := range inv.Stages {
		before := s.coins()
		pulls, attempts, xp := 0, 0, 0
		s.Hero.Level = st.Max
		hunt := func(k int) {
			t.Helper()
			if !available[k] {
				t.Fatal("missing wild ingredient", k)
			}
			for {
				pulls++
				if pulls > 10000 {
					t.Fatal("unobtainable", k)
				}
				if pets.Roll(&s.Assets, k, s.rng.IntN) {
					break
				}
			}
			if !pets.PickupCore(&s.Assets, k) {
				t.Fatal(k)
			}
			s.pet(pets.Command{Action: "pet_revive", Target: s.Assets.Pets[len(s.Assets.Pets)-1].ID})
		}
		fuse := func(slot, expected int) {
			t.Helper()
			for len(s.Assets.Pets) > slot+1 {
				attempts++
				if attempts > 1000 {
					t.Fatal("mix stalled")
				}
				s.pet(pets.Command{Action: "pet_mix", Target: s.Assets.Pets[slot].ID, Other: s.Assets.Pets[slot+1].ID, Confirm: true})
			}
			if s.Assets.Pets[slot].Kind != expected || s.Assets.Pets[slot].Bound {
				t.Fatal("unexpected fusion result", expected)
			}
		}
		for _, key := range st.Recipes {
			row, ok := active[key]
			if !ok {
				t.Fatal(key)
			}
			delete(active, key)
			s.Assets.Pets = nil
			for slot, k := range key {
				if k == 137 {
					// The owl in map 025 has no core. Include both hunts, revivals
					// and any failed attempts in the cost of this ingredient.
					hunt(197)
					hunt(193)
					fuse(slot, k)
				} else {
					hunt(k)
				}
				id := s.Assets.Pets[slot].ID
				s.pet(pets.Command{Action: "pet_team", Target: id, Slot: slot})
				for range 2 * row[3+slot] {
					p := &s.Assets.Pets[slot]
					amount := growth.PetNextXP(p.Level, combat.NextXP)
					xp += amount
					pets.Gain(p, amount)
				}
				s.pet(pets.Command{Action: "pet_pocket", Target: id, Slot: slot})
			}
			fuse(0, row[2])
		}
		t.Logf("fusion=%d directions=%d pulls=%d trainingXP=%d attempts=%d gpCost=%d skill=%d", st.Max, len(st.Recipes), pulls, xp, attempts, before-s.coins(), s.Assets.MixSkill)
	}
	if len(active) > 0 {
		t.Fatal("unverified directions", active)
	}
}
