//go:build v010sim

package session

import (
	"encoding/json"
	"strconv"

	"lrmm/internal/combat"
	"lrmm/internal/pets"
)

var simPotionKinds = [...]int{8344, 8345, 4338, 4339}

func (s *simRun) unit(kind int) int {
	for _, v := range s.market.Shop.Lines {
		if v.Kind == kind {
			price, err := strconv.Atoi(v.Price)
			if err == nil && price > 0 {
				return price
			}
		}
	}
	s.Fatal("bad unit price", kind)
	return 0
}

func (s *simRun) consume(p *simActor, kind int) {
	for i, k := range simPotionKinds {
		if k == kind {
			p.r.Used[i]++
			break
		}
	}
}

func (s *simRun) clearMarket() {
	for _, q := range s.members {
		s.home(q)
		s.sell(q)
		for i, qty := range q.stock() {
			before := q.coins()
			for need := q.r.StartStock[i] - qty; need > 0; need -= 60 {
				s.buy(q, simPotionKinds[i], min(60, need))
			}
			q.r.Restock += before - q.coins()
			q.r.GP.Potions += before - q.coins()
		}
	}
	s.syncTime()
}

// In the order controls, actors remain ID-sorted. Reverse only their pet
// profiles so a real strength difference moves to the opposite seat.
func (s *simRun) probe(enc *json.Encoder, p *simActor, end, n, count int, mode string, targets ...combat.Encounter) {
	b := s.fork(p, n)
	b.open(mode, end)
	for seat, q := range b.members {
		q.r.Zone = targets[0].Zone
		q.r.Target = targets[0].Kind
		iv := 99
		switch mode {
		case "iv-min":
			iv = -8
		case "legacy":
			iv = 0
		case "iv-max":
			iv = 8
		case "forward", "reverse":
			iv = [6]int{-8, -4, -1, 1, 4, 8}[seat]
			if mode == "reverse" {
				iv = -iv
			}
		}
		if iv != 99 {
			for i, x := range q.Assets.Pets {
				q.Assets.Pets[i] = pets.V010Variant(x, iv)
			}
		}
		for _, x := range q.Assets.Pets {
			if x.Place == "team" {
				q.r.Profile = append(q.r.Profile, x.IV)
			}
		}
	}
	for i := range count {
		b.fight(targets[i%len(targets)])
	}
	b.clearMarket()
	b.close(enc)
}

func (s *simRun) audit(enc *json.Encoder, p *simActor, end int, m combat.Encounter) {
	for _, n := range []int{1, 2, 3, 6} {
		s.probe(enc, p, end, n, 8*s.PartyKills, "restock", m)
	}
	for _, mode := range []string{"iv-min", "legacy", "iv-max"} {
		s.probe(enc, p, end, 1, s.PartyKills, mode, m)
	}
	for _, mode := range []string{"forward", "reverse"} {
		s.probe(enc, p, end, 6, s.PartyKills, mode, m)
	}
	if end == 200 {
		a, b := s.mob("094", 1911), s.mob("245", 2035)
		s.probe(enc, p, end, 1, s.PartyKills, "boss180", a)
		s.probe(enc, p, end, 1, s.PartyKills, "boss200", b)
		s.probe(enc, p, end, 1, s.PartyKills, "rotate", a, b)
		s.probe(enc, p, end, 1, s.PartyKills, "normal", s.mob("245", 2034))
	}
}
