//go:build v010sim

package session

import (
	"encoding/json"
	"math/rand/v2"
	"slices"
	"strconv"
	"testing"

	"lrmm/internal/combat"
	"lrmm/internal/economy"
	"lrmm/internal/maps"
	"lrmm/internal/pets"
	"lrmm/internal/quests"
	"lrmm/internal/store"
	"lrmm/internal/tuning"
	simworld "lrmm/internal/world"
)

type simParams struct {
	Aim        int `json:"aim_ms"`
	Pickup     int `json:"pickup_ms"`
	Menu       int `json:"menu_ms"`
	Use        int `json:"use_ms"`
	Quest      int `json:"quest_ms"`
	Party      int `json:"party_ms"`
	Trip       int `json:"trip_ms"`
	PartyKills int `json:"party_kills"`
}
type simTime struct{ Battle, Move, Supply, Equip, Quest, Party, Idle int }

func (t simTime) active() int  { return t.Battle + t.Move + t.Supply + t.Equip + t.Quest + t.Party }
func (t simTime) elapsed() int { return t.active() + t.Idle }

type simCash struct {
	Open, Kill, Quest, Sale, OtherSale, Potions, Gear, Revive, PetRevive, Skills, Travel, Mix, Enhance, Craft, TransferIn, TransferOut, Close, Bound int
}

func (c simCash) net() int {
	return c.Kill + c.Quest + c.Sale + c.OtherSale - c.Potions - c.Gear - c.Revive - c.PetRevive - c.Skills - c.Travel - c.Mix - c.Enhance - c.Craft
}

type simRow struct {
	ParentKills, ParentLevels                        [2]int
	MixProduct, TrainKills, ObserverKills, ActiveRed int
	RedSpent                                         map[int][2]int `json:",omitempty"`

	Used, Unit, Purchased [4]int
	Profile               []int `json:",omitempty"`
	Restock, CostUsed     int

	MixAttempts, EnhanceAttempts, Upgrade int
	Deaths                                int   `json:",omitempty"`
	Chapters                              []int `json:",omitempty"`
	StartLevel                            int
	Target                                int
	Zone                                  string
	StartStock                            [4]int
	EndStock                              [4]int
	Mode                                  string
	Seed                                  uint64
	Class, Size, Seat, Stage, Level       int
	Kills, Eligible, Bosses, XP           int
	CoreDrops, Cores, Crystals, Picked    int
	Completed, Casts                      int
	Time                                  simTime
	GP                                    simCash
	Reached                               map[int]int
	Materials                             map[int]int
	GearLevel                             [3]int
}
type simOffer struct {
	Slot, Kind int
	Price      string
}
type simMarket struct {
	Shop  struct{ Lines []simOffer }
	Items map[int]struct {
		Part, Template, Sell string
		Level                int
	}
}
type simLeg struct {
	pos maps.Position
	ms  int
}
type simWorld struct {
	*testing.T
	*maps.Atlas
	simParams
	market   simMarket
	mobs     []combat.Encounter
	walk     map[string]string
	legs     map[[2]maps.Position]simLeg
	goals    map[int]map[string]any
	chapters []int
}

func newSimWorld(t *testing.T, p simParams) *simWorld {
	a, err := maps.Load()
	if err != nil {
		t.Fatal(err)
	}
	w := &simWorld{T: t, Atlas: a, simParams: p, walk: map[string]string{}, legs: map[[2]maps.Position]simLeg{}, goals: map[int]map[string]any{}}
	w.mobs, _, err = combat.Publication(a)
	if err != nil {
		t.Fatal(err)
	}
	for _, z := range a.Zones() {
		w.walk[z["map"]] = z["walk"]
	}
	b, err := json.Marshal(economy.View(a, store.Character{Map: "057"}, store.Assets{}, 1))
	if err != nil {
		t.Fatal(err)
	}
	if err = json.Unmarshal(b, &w.market); err != nil {
		t.Fatal(err)
	}
	rows, err := quests.Publication(a)
	if err != nil {
		t.Fatal(err)
	}
	for _, q := range rows {
		w.goals[q["id"].(int)] = q
		if id := q["id"].(int); id >= 301 {
			w.chapters = append(w.chapters, id)
		}
	}
	return w
}

type simActor struct {
	keep      string
	catchKind int
	store.Change
	r simRow
}

func (p *simActor) stock() (out [4]int) {
	for _, v := range p.Assets.Bag {
		for i, k := range []int{8344, 8345, 4338, 4339} {
			if v.Kind == k {
				out[i] += v.Qty
			}
		}
	}
	return
}
func (p *simActor) coins() int {
	v, err := strconv.Atoi(p.Hero.Gold)
	if err != nil {
		panic(err)
	}
	return v
}
func (p *simActor) item(k int) store.Item {
	for _, x := range p.Assets.Bag {
		if x.Kind == k {
			return x
		}
	}
	return store.Item{}
}

type simRun struct {
	*simWorld
	service  Service
	members  []*simActor
	seed     uint64
	clock    int
	active   int
	lastStep int
	next     map[maps.Position]int
}

func (w *simWorld) run(seed uint64, actors ...*simActor) *simRun {
	rng := rand.New(rand.NewPCG(seed, 1027))
	return &simRun{simWorld: w, seed: seed, members: actors, service: Service{atlas: w.Atlas, arena: combat.V010Arena(w.Atlas, seed), roll: rng.IntN, drops: map[string]store.Drop{}, rotations: map[string]rotation{}}, next: map[maps.Position]int{}}
}
func (s *simRun) check(code string) {
	if code != "" {
		s.Fatalf("seed %d L%d %s: %s", s.seed, s.members[0].Hero.Level, s.members[0].Hero.Map, code)
	}
}
func (s *simRun) open(mode string, stage int) {
	for i, p := range s.members {
		p.r = simRow{StartLevel: p.Hero.Level, StartStock: p.stock(), Mode: mode, Seed: s.seed, Class: p.Hero.Type, Size: len(s.members), Seat: i, Stage: stage, GP: simCash{Open: p.coins()}, Reached: map[int]int{}, Materials: map[int]int{}}
	}
}
func (s *simRun) close(enc *json.Encoder) {
	for _, p := range s.members {
		r := &p.r
		r.GP.Close, r.GP.Bound = p.coins(), p.Assets.BoundGold
		r.Level = p.Hero.Level
		r.EndStock = p.stock()
		for j, kind := range simPotionKinds {
			r.Unit[j] = s.unit(kind)
			r.CostUsed += r.Unit[j] * r.Used[j]
		}
		for j, part := range []string{"weapon", "armor", "gloves"} {
			r.GearLevel[j] = s.market.Items[p.Assets.Gear[part].Kind].Level
		}
		if r.GP.Open+r.GP.net()+r.GP.TransferIn-r.GP.TransferOut != r.GP.Close || r.GP.Bound < 0 || r.GP.Bound > r.GP.Close {
			s.Fatal("wallet", r)
		}
		if err := enc.Encode(r); err != nil {
			s.Fatal(err)
		}
	}
	s.clock += s.members[0].r.Time.elapsed()
	s.active += s.members[0].r.Time.active()
}
func (s *simRun) now() int { return s.clock + s.members[0].r.Time.elapsed() }
func (s *simRun) walkTo(p *simActor, zone string, cell maps.Cell) {
	from := position(p.Hero)
	if from.Map == zone && from.Cell == cell {
		return
	}
	key := [2]maps.Position{from, {Map: zone, Cell: cell}}
	leg, ok := s.legs[key]
	if !ok {
		m := simworld.Motion{Pos: from}
		if err := m.Navigate(s.Atlas, zone); err != nil {
			s.Fatal(from, zone, err)
		}
		advance := func() {
			for m.Moving {
				m.Step(s.Atlas)
				leg.ms += 1000 / simworld.TickRate
			}
		}
		advance()
		if err := m.Move(s.Atlas, cell); err != nil {
			s.Fatal(m.Pos, zone, cell, err)
		}
		advance()
		if m.Pos.Map != zone || m.Pos.Cell != cell {
			s.Fatal("path interrupted", from, m.Pos, cell)
		}
		leg.pos = m.Pos
		s.legs[key] = leg
	}
	p.Hero = at(p.Hero, leg.pos)
	p.r.Time.Move += leg.ms
}
func (s *simRun) goTo(p *simActor, zone string, cell maps.Cell) {
	dest := s.walk[zone]
	for s.walk[p.Hero.Map] != dest {
		src := s.walk[p.Hero.Map]
		stop, ok := s.Stop(src)
		if !ok {
			s.Fatal("missing stop", src)
		}
		s.walkTo(p, src, stop.Cell)
		to := s.stopToward(src, dest)
		before := p.coins()
		s.check(travel(s.Atlas, &p.Change, Request{Target: to, Price: strconv.Itoa(fare(src))}))
		p.r.GP.Travel += before - p.coins()
		p.r.Time.Move += s.Trip
	}
	s.walkTo(p, zone, cell)
}
func (s *simRun) home(p *simActor)                   { s.goTo(p, "057", maps.Cell{91, 110}) }
func (s *simRun) act(p *simActor, c economy.Command) { s.check(economy.Apply(s.Atlas, &p.Change, c)) }
func (s *simRun) visitMerchant(p *simActor) {
	s.goTo(p, "057", maps.Cell{100, 105})
}
func (s *simRun) order(p *simActor, action string, line economy.Line, total int) {
	if p.Hero.Map == "057" {
		s.visitMerchant(p)
	}
	v := economy.View(s.Atlas, p.Hero, p.Assets, p.Now)["shop"].(map[string]any)
	s.act(p, economy.Command{Action: action, NPC: v["npc"].(string), Quote: v["quote"].(string), Lines: []economy.Line{line}, Price: strconv.Itoa(total), Confirm: true})
	p.r.Time.Supply += s.Menu
}
func (s *simRun) buy(p *simActor, k, n int) {
	for _, v := range s.market.Shop.Lines {
		if v.Kind != k {
			continue
		}
		price, err := strconv.Atoi(v.Price)
		if err != nil {
			s.Fatal(err)
		}
		for j, kind := range simPotionKinds {
			if kind == k {
				p.r.Purchased[j] += n
			}
		}
		s.order(p, "buy", economy.Line{Slot: v.Slot, Qty: n, Price: v.Price}, n*price)
		return
	}
	s.Fatal("unknown shelf", k)
}
func (s *simRun) sell(p *simActor) {
	// Keep one full free stack for future quests and production. Without
	// selling surplus components a full bag can force a trip every kill.
	reserve := map[int]int{}
	for _, x := range p.Assets.Bag {
		if store.SharedMaterial(x.Kind) && !x.Bound {
			reserve[x.Kind] += x.Qty
		}
	}
	for _, x := range slices.Clone(p.Assets.Bag) {
		d := s.market.Items[x.Kind]
		component := store.SharedMaterial(x.Kind) && !x.Bound
		if component {
			x.Qty = min(x.Qty, reserve[x.Kind]-99)
			if x.Qty <= 0 {
				continue
			}
			reserve[x.Kind] -= x.Qty
		}
		if x.ID == p.keep || (!component && d.Part == "") || d.Sell == "0" {
			continue
		}
		price, err := strconv.Atoi(d.Sell)
		if err != nil {
			s.Fatal(err)
		}
		before := p.coins()
		s.order(p, "sell", economy.Line{ID: x.ID, Slot: x.Slot, Qty: x.Qty, Price: d.Sell}, price*x.Qty)
		if component {
			p.r.GP.OtherSale += p.coins() - before
		} else {
			p.r.GP.Sale += p.coins() - before
		}
	}
}
func (s *simRun) gear(p *simActor) {
	for _, v := range s.market.Shop.Lines {
		d := s.market.Items[v.Kind]
		if d.Part == "" || d.Level > p.Hero.Level || d.Template != "" && d.Template != strconv.Itoa(p.Hero.Type) {
			continue
		}
		if d.Level <= s.market.Items[p.Assets.Gear[d.Part].Kind].Level {
			continue
		}
		price, err := strconv.Atoi(v.Price)
		if err != nil {
			s.Fatal(err)
		}
		if p.coins() < price+1000 {
			continue
		}
		s.home(p)
		before := p.coins()
		if p.item(v.Kind).ID == "" {
			s.buy(p, v.Kind, 1)
		}
		s.act(p, economy.Command{Action: "equip", Target: p.item(v.Kind).ID})
		p.r.GP.Gear += before - p.coins()
		p.r.Time.Equip += s.Menu
		s.sell(p)
	}
}
func (s *simRun) train(p *simActor) {
	for p.Assets.Points >= 3 {
		p.Hero.Stats.Str++
		p.Hero.Stats.Aim++
		p.Hero.Stats.Dex++
		p.Assets.Points -= 3
		p.r.Time.Equip += 3 * s.Use
	}
	ar := s.service.arena
	for _, row := range ar.Skills(p.Hero, p.Assets)["rows"].([]map[string]any) {
		cost := row["cost"].(int)
		if cost == 0 || row["required_level"].(int) > p.Hero.Level || cost+150 > p.coins() {
			continue
		}
		if ar.Skills(p.Hero, p.Assets)["points"].(int) == 0 {
			break
		}
		before := p.coins()
		s.check(combat.Learn(&p.Change, row["key"].(string)))
		p.r.GP.Skills += before - p.coins()
		p.r.Time.Equip += s.Menu
	}
}
func (s *simRun) heal(p *simActor, full bool) {
	h := &p.Hero
	for _, v := range []struct {
		stat                    *int
		cap, small, large, unit int
	}{{&h.Stats.HP, combat.MaxHP(*h), 8344, 4338, 60}, {&h.Stats.MP, combat.MaxMP(*h), 8345, 4339, 30}} {
		if !full && *v.stat*4 >= 3*v.cap {
			continue
		}
		for *v.stat < v.cap {
			kind := v.small
			if v.cap-*v.stat >= 5*v.unit {
				kind = v.large
			}
			if p.item(kind).ID == "" {
				s.home(p)
				s.sell(p)
				price := 0
				for _, offer := range s.market.Shop.Lines {
					if offer.Kind == kind {
						price, _ = strconv.Atoi(offer.Price)
						break
					}
				}
				if price < 1 || p.coins() < price+80 {
					s.Fatal("supply shortfall", p.Hero.Gold, p.Hero.Level, kind)
				}
				before := p.coins()
				s.buy(p, kind, min(60, (p.coins()-80)/price))
				p.r.GP.Potions += before - p.coins()
			}
			s.act(p, economy.Command{Action: "use", Target: p.item(kind).ID})
			s.consume(p, kind)
			p.r.Time.Supply += s.Use
		}
	}
}
func (s *simRun) pet(p *simActor, c pets.Command) {
	if c.Action == "pet_revive" {
		c.Terms = &pets.MixTerms{Price: strconv.Itoa(tuning.Current().ReviveGP)}
	}
	s.check(pets.Apply(s.Atlas, &p.Change, c, s.service.roll))
	p.r.Time.Equip += s.Menu
}
func (s *simRun) start(p *simActor) {
	p.Hero = store.Character{ID: "1", Type: p.Hero.Type, Level: 1, Stats: store.Templates()[p.Hero.Type].Stats, Gold: "1000", Experience: "0", Map: "057", Cell: maps.Cell{91, 110}, EntryLayer: 254}
	p.Now = 1
	p.Assets = store.Assets{BoundGold: 1000, Grants: map[string]bool{"gold": true}}
	s.open("solo", 20)
	s.act(p, economy.Command{Action: "grant", Target: "equipment"})
	for _, x := range slices.Clone(p.Assets.Bag) {
		s.act(p, economy.Command{Action: "equip", Target: x.ID})
	}
	s.act(p, economy.Command{Action: "grant", Target: "supplies"})
	p.r.Time.Equip += 5 * s.Menu
	s.pet(p, pets.Command{Action: "pet_grant", Target: "2"})
	s.pet(p, pets.Command{Action: "pet_team", Target: p.Assets.Pets[0].ID})
}
func (s *simRun) quest(p *simActor, id int, action string) {
	q := s.goals[id]
	s.goTo(p, q["map"].(string), q["cell"].(maps.Cell))
	before := p.coins()
	red := p.item(8624).Qty
	s.check(quests.Apply(s.Atlas, &p.Change, "quest_"+action, strconv.Itoa(id)))
	p.r.GP.Quest += p.coins() - before
	p.r.Time.Quest += s.Quest
	if action == "finish" {
		if id == 201 || id == 202 {
			after := p.item(8624).Qty
			if red-after != map[int]int{201: 3, 202: 5}[id] {
				s.Fatal("red inventory", id, red, after)
			}
			if p.r.RedSpent == nil {
				p.r.RedSpent = map[int][2]int{}
			}
			p.r.RedSpent[id] = [2]int{red, after}
		}
		p.r.Completed++
		p.r.Chapters = append(p.r.Chapters, id)
	}
}
func (s *simRun) mob(zone string, kind int) combat.Encounter {
	for _, m := range s.mobs {
		if m.Zone == zone && m.Kind == kind {
			return m
		}
	}
	s.Fatal("no source", zone, kind)
	return combat.Encounter{}
}
func (s *simRun) deadline(m combat.Encounter) int {
	n := tuning.Current().RespawnSeconds
	if m.Boss {
		n *= 6
	}
	return s.now() + n*1000
}
func (s *simRun) fail(p *simActor, m combat.Encounter, reason string) {
	s.Fatalf("%s seed=%d class=%d L%d map=%s mob=%d kills=%d GP=%s", reason, s.seed, p.Hero.Type, p.Hero.Level, m.Zone, m.Kind, p.r.Kills, p.Hero.Gold)
}
