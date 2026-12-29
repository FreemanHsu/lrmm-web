package session

import (
	"fmt"
	"strconv"

	"lrmm/internal/economy"
	"lrmm/internal/maps"
	"lrmm/internal/store"
)

type passageMenu struct {
	maps.Passage
	Target string `json:"target"`
	Near   bool   `json:"near"`
}

func passageAt(a *maps.Atlas, c store.Character) *passageMenu {
	p, ok := a.Passage(c.Map)
	if !ok {
		return nil
	}
	near := economy.Within(c.Cell, p.Foot, 3) && economy.Near(a, c, c.Map, p.Point)
	return &passageMenu{p, "passage:" + strconv.Itoa(p.ID), near}
}

func (p *passageMenu) choice(branch string) (maps.Destination, bool) {
	for _, d := range p.Choices {
		if branch == "to:"+d.Map {
			return d, true
		}
	}
	return maps.Destination{}, false
}

// Neither preview nor branch selection spends a resource. Recheck the exact
// bag instance, destination and price after the receipt/contact guards.
func passage(a *maps.Atlas, ch *store.Change, r Request) string {
	p := passageAt(a, ch.Hero)
	if p == nil || p.Target != r.NPC || ch.Hero.Stats.HP <= 0 {
		return "INVALID_TARGET"
	}
	dst, ok := p.choice("to:" + r.Target)
	if !ok || !a.Valid(dst.Position) {
		return "INVALID_TARGET"
	}
	if !p.Near {
		return "TOO_FAR"
	}
	if !r.Confirm {
		return "CONFIRM_PASSAGE"
	}
	if r.Price != strconv.Itoa(p.Cost) {
		return "PRICE_CHANGED"
	}
	for _, x := range ch.Assets.Bag {
		if x.ID != r.Key || x.Kind != p.Item || x.Qty != 1 {
			continue
		}
		if p.Item == store.PassKind && x.ExpiresAt <= ch.Now {
			return "PASS_EXPIRED"
		}
		if _, code := economy.Spend(ch, p.Cost); code != "" {
			return code
		}
		ch.PassageID = x.ID
		ch.Hero = at(ch.Hero, dst.Position)
		ch.Op.Result = fmt.Sprintf("抵达 %s %s，旅费 %d GP，保留%s", dst.Map, dst.Label, p.Cost, economy.Name(p.Item))
		return ""
	}
	if p.Item == store.PassKind {
		return "PASS_REQUIRED"
	}
	return "RING_REQUIRED"
}
