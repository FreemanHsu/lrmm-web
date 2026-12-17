//go:build v010sim

package session

import (
	"encoding/json"
	"os"
	"strconv"
	"strings"
	"testing"

	"lrmm/internal/combat"
	"lrmm/internal/pets"
	"lrmm/internal/store"
	"lrmm/internal/tuning"
)

func (s *simRun) nearest(level, end int) combat.Encounter {
	lo := map[int]int{20: 1, 50: 21, 100: 51, 150: 101, 200: 151}[end]
	best := 1000
	var choice combat.Encounter
	for _, m := range s.mobs {
		if m.Level < lo || m.Level > end || m.Boss || level <= 20 && m.Level > level {
			continue
		}
		d := abs(m.Level - level)
		if d < best {
			best = d
			choice = m
		}
	}
	if choice.Kind == 0 {
		s.Fatal("no encounter", level, end)
	}
	return choice
}
func (s *simRun) sample(enc *json.Encoder, p *simActor, end int, m combat.Encounter) {
	for _, n := range []int{1, 2, 3, 6} {
		bench := s.fork(p, n)
		bench.open("party", end)
		for _, q := range bench.members {
			q.r.Zone = m.Zone
			q.r.Target = m.Kind
		}
		for range s.PartyKills {
			bench.fight(m)
		}
		bench.syncTime()
		bench.close(enc)
	}
}

// Optional endgame liquidation probe using the completed character. No
// synthetic drops or preloaded credits. Every benchmark returns to a shop.
func (s *simRun) pressure(enc *json.Encoder, p *simActor) {
	for _, m := range []combat.Encounter{s.mob("023", 197), s.mob("094", 1911), s.mob("245", 2034), s.mob("245", 2035)} {
		b := s.fork(p, 1)
		b.open("pressure", 200)
		q := b.members[0]
		q.r.Target = m.Kind
		q.r.Zone = m.Zone
		for range s.PartyKills {
			b.fight(m)
		}
		b.home(q)
		b.sell(q)
		b.close(enc)
	}
}
func (s *simRun) choose(p *simActor, end int, done map[string]bool) (combat.Encounter, bool) {
	// Complete the two opening chapters by normal acquisition.
	for _, v := range []struct {
		zone       string
		kind, item int
	}{{"003", 149, 354}, {"003", 201, 355}, {"003", 252, 356}, {"023", 197, 357}} {
		if p.Assets.Quests[2] == 2 {
			break
		}
		if v.item == 357 && p.Assets.Quests[1] != 2 {
			s.quest(p, 1, "finish")
			s.quest(p, 2, "start")
		}
		if v.item < 357 && p.Assets.Quests[1] == 2 {
			continue
		}
		if p.item(v.item).ID == "" {
			return s.mob(v.zone, v.kind), true
		}
	}
	if p.Assets.Quests[2] != 2 {
		s.quest(p, 2, "finish")
	}
	for i, mob := range []int{259, 109, 264, 281, 374, 385, 863, 1909, 2034} {
		id := 201 + i
		q := s.goals[id]
		if p.Assets.Quests[id] == 2 {
			continue
		}
		if p.Hero.Level < q["level"].(int) {
			break
		}
		if p.Assets.Quests[id] == 0 {
			s.quest(p, id, "start")
		}
		need := q["materials"].([][][2]int)[1][0]
		if p.item(need[0]).Qty < need[1] {
			return s.mob(q["map"].(string), mob), true
		}
		s.quest(p, id, "finish")
		return combat.Encounter{}, false
	}
	if expanded() {
		if m, ok := s.chapter(p, done); ok {
			return m, m.Kind != 0
		}
	}
	for _, m := range s.mobs {
		if m.Boss && m.Level <= p.Hero.Level && m.Level <= end && !done[m.Zone] {
			done[m.Zone] = true
			return m, true
		}
	}
	// Alternate early routes are opt-in probes. They never enter the
	// full campaign, party or market samples.
	if route := os.Getenv("LRMM_SIM_INTRO"); end == 20 && route != "" && route != "nearest" {
		if p.Hero.Level < 10 || route == "farm53" {
			return s.mob("017", 53), true
		}
		if route == "early" && p.Hero.Level < 15 {
			return s.mob("014", 203), true
		}
		return s.mob("025", 101), true
	}
	return s.nearest(p.Hero.Level, end), true
}
func (s *simRun) campaign(enc *json.Encoder, bench bool) {
	p := s.members[0]
	s.start(p)
	s.quest(p, 1, "start")
	done := map[string]bool{}
	prev := 0
	var sampled bool
	var branches []*simRun
	for i, end := range []int{20, 50, 100, 150, 200} {
		if i > 0 {
			s.open("solo", end)
			if bench && expanded() && end == 50 {
				s.verifyObserver(p)
			}
		}
		sampled = false
		for p.Hero.Level <= end && p.Hero.Level < 200 {
			if p.r.Kills >= 100000 {
				s.Fatal("no progress", p.Hero.Level)
			}
			if p.Hero.Level != prev {
				s.train(p)
				s.gear(p)
				prev = p.Hero.Level
			}
			if bench && !sampled && p.Hero.Level >= []int{10, 40, 80, 130, 190}[i] {
				s.sample(enc, p, end, s.nearest(p.Hero.Level, end))
				sampled = true
				if expanded() {
					s.audit(enc, p, end, s.nearest(p.Hero.Level, end))
					branch := s.fork(p, 1)
					branch.open("workshop", end)
					branches = append(branches, branch)
				}
			}
			old := p.Hero.Level
			m, ok := s.choose(p, end, done)
			if ok {
				s.fight(m)
			}
			for _, l := range []int{10, 20, 50, 100, 150, 200} {
				if old < l && p.Hero.Level >= l {
					p.r.Reached[l] = s.active + p.r.Time.active()
				}
			}
		}
		if end == 200 {
			if expanded() {
				for i := 0; ; i++ {
					if i > 500 {
						s.Fatal("incomplete chapters")
					}
					m, ok := s.chapter(p, done)
					if !ok {
						break
					}
					if m.Kind != 0 {
						s.fight(m)
					}
				}
				for _, id := range s.chapters {
					if p.Assets.Quests[id] != 2 {
						s.Fatal("chapter progress", id)
					}
				}
			}
			for _, m := range s.mobs {
				if m.Boss && !done[m.Zone] {
					s.fight(m)
					done[m.Zone] = true
				}
			}
		}
		s.home(p)
		s.sell(p)
		if bench && !sampled {
			s.Fatal("missed party benchmark", end)
		}
		s.close(enc)
		if os.Getenv("LRMM_SIM_INTRO") != "" {
			return
		}
	}
	if bench {
		s.pressure(enc, p)
		for i, b := range branches {
			pets.SeedSimulationIV(s.T, s.seed+uint64(i)+1)
			b.workshop(i)
			b.close(enc)
		}
	}
	if p.Hero.Level != 200 || p.Assets.Quests[209] != 2 || len(p.Assets.Pets) < 3 {
		s.Fatal("incomplete route", p.Hero.Level, p.Assets.Quests)
	}
}
func TestV010SimCampaign(t *testing.T) {
	file := os.Getenv("LRMM_SIM_OUT")
	if file == "" {
		t.Skip("use acceptance/v010/sim/run.py")
	}
	f, err := os.OpenFile(file, os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0600)
	if err != nil {
		t.Fatal(err)
	}
	defer f.Close()
	enc := json.NewEncoder(f)
	var params simParams
	if err = json.Unmarshal([]byte(os.Getenv("LRMM_SIM_PARAMS")), &params); err != nil {
		t.Fatal(err)
	}
	preset := os.Getenv("LRMM_SIM_PRESET")
	if preset == "" {
		preset = "standard"
	}
	settings, ok := tuning.Presets(true)[preset]
	prior := tuning.Current()
	if !ok || settings.CheckWorld(true) != nil || tuning.Apply(settings) != nil {
		t.Fatal("invalid offline preset", preset)
	}
	t.Cleanup(func() {
		if err := tuning.Apply(prior); err != nil {
			t.Error(err)
		}
	})
	if err = enc.Encode(map[string]any{"params": params, "rates": tuning.Current(), "preset": preset}); err != nil {
		t.Fatal(err)
	}
	w := newSimWorld(t, params)
	for _, v := range strings.Split(os.Getenv("LRMM_SIM_SEEDS"), ",") {
		seed, err := strconv.ParseUint(v, 10, 64)
		if err != nil {
			t.Fatal(err)
		}
		for _, c := range strings.Split(os.Getenv("LRMM_SIM_CLASSES"), ",") {
			typ, err := strconv.Atoi(c)
			if err != nil || typ < 0 || typ > 3 {
				t.Fatal(c)
			}
			p := &simActor{Change: store.Change{Hero: store.Character{Type: typ}}}
			pets.SeedSimulationIV(t, seed)
			w.run(seed, p).campaign(enc, params.PartyKills > 0)
			t.Logf("seed=%d class=%d L%d GP=%s", seed, typ, p.Hero.Level, p.Hero.Gold)
		}
	}
}
