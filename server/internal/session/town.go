package session

import (
	"fmt"
	"strings"

	"lrmm/internal/economy"
	"lrmm/internal/maps"
	"lrmm/internal/store"
)

// D006 has two independent checks. At the question, any live pass in the
// bag is sufficient. At departure the exact one displayed must still exist.
func checkTownPass(bag []store.Item, now int64, id string) string {
	expired := false
	for _, x := range bag {
		if x.Kind != store.PassKind || x.Qty != 1 || !x.Bound || x.ID == "" || id != "" && id != x.ID {
			continue
		}
		if x.ExpiresAt > now {
			return ""
		}
		expired = true
	}
	if expired {
		return "PASS_EXPIRED"
	}
	return "PASS_REQUIRED"
}

func (l *lease) townChoice(target, branch string) string {
	if target == "guide:1149" && branch == "to:096" {
		return checkTownPass(l.assets.Bag, l.service.now().UnixMilli(), "")
	}
	return ""
}

func townAction(a *maps.Atlas, ch *store.Change, r Request) string {
	n, ok := maps.Town(r.NPC)
	c := ch.Hero
	if !ok || n.Map != c.Map || c.Stats.HP <= 0 || r.Amount != 0 || r.Slot != nil || len(r.Lines) != 0 || r.Quote != "" || r.Other != "" {
		return "INVALID_TARGET"
	}
	if !economy.Within(c.Cell, n.Foot, 3) || !economy.Near(a, c, n.Map, n.Point) {
		return "TOO_FAR"
	}
	switch r.Action {
	case "set_home":
		h := maps.Home(n.Map)
		if !n.Allows("home") || h.Map != r.Target || !a.Valid(h) || r.Key != "" || r.Price != "" {
			return "INVALID_TARGET"
		}
		if !r.Confirm {
			return "CONFIRM_HOME"
		}
		if maps.Home(ch.Assets.Home) == h {
			return "SAME_HOME"
		}
		ch.Assets.Home = h.Map
		if h.Map == "057" {
			ch.Assets.Home = ""
		}
		ch.Op.Result = fmt.Sprintf("复活位置已设在 %s（%d,%d）", h.Map, h.Cell[0], h.Cell[1])
	case "journey":
		dst, found := n.Destination(r.Target)
		if !strings.HasPrefix(r.NPC, "guide:") || !found || !n.Allows("to:"+r.Target) || !a.Valid(dst.Position) {
			return "INVALID_TARGET"
		}
		if !r.Confirm {
			return "CONFIRM_PASSAGE"
		}
		if r.Price != "0" {
			return "PRICE_CHANGED"
		}
		if n.ID == 283 && (c.Level < 1 || c.Level > 200) {
			return "INVALID_LEVEL"
		}
		if n.Item == store.PassKind {
			if r.Key == "" {
				return "PASS_REQUIRED"
			}
			if code := checkTownPass(ch.Assets.Bag, ch.Now, r.Key); code != "" {
				return code
			}
			ch.TownPass = r.Key
		} else if r.Key != "" || n.Item != 0 {
			return "INVALID_TARGET"
		}
		ch.Hero = at(c, dst.Position)
		ch.Op.Result = fmt.Sprintf("%s带你抵达 %s %s，免费", n.Name, dst.Map, dst.Label)
		if n.Item != 0 {
			ch.Op.Result += "，保留通行证"
		}
	default:
		return "INVALID_ACTION"
	}
	ch.TownTarget = n.Target
	ch.TownOrigin = position(c)
	return ""
}
