package store

import (
	stdmaps "maps"
	"slices"
	"sync"

	"lrmm/internal/maps"
)

// This independent check runs under the character and assets locks. The
// session may have newer same-map steps than the last position checkpoint.
var townTerrain = sync.OnceValues(maps.Load)

func validTownChange(saved maps.Position, rev, before, after int64, old Assets, c Change) bool {
	a, h := c.Assets, c.Hero
	if c.Reason != "journey" && c.Reason != "set_home" {
		return c.TownTarget == "" && c.TownPass == "" && c.TownOrigin == (maps.Position{}) && old.Home == a.Home
	}
	from := c.TownOrigin
	n, found := maps.Town(c.TownTarget)
	if !found || from.Map != saved.Map || from.Layer != saved.Layer || before != after || h.Stats.HP <= 0 ||
		old.BoundGold != a.BoundGold || old.BoundBank != a.BoundBank || old.Bank != a.Bank ||
		c.Kill != "" || c.Pickup != "" || len(c.Spawn) != 0 || len(c.Settlements) != 0 ||
		!slices.Equal(old.Bag, a.Bag) || !slices.Equal(old.Vault, a.Vault) || !slices.Equal(old.Pets, a.Pets) ||
		!stdmaps.Equal(old.Gear, a.Gear) || !stdmaps.Equal(old.Quests, a.Quests) || !stdmaps.Equal(old.Flags, a.Flags) ||
		!stdmaps.Equal(old.Skills, a.Skills) || !stdmaps.Equal(old.Grants, a.Grants) || old.Points != a.Points || old.Auto != a.Auto {
		return false
	}
	atlas, err := townTerrain()
	if err != nil || !atlas.AtTown(n.Target, from) {
		return false
	}
	originRev := h.PositionRevision
	if c.Reason == "journey" {
		originRev--
	}
	if originRev < rev || originRev == rev && from != saved {
		return false
	}
	dest := maps.Position{Map: h.Map, Cell: h.Cell, Layer: h.EntryLayer}
	if c.Reason == "set_home" {
		return from == dest && c.TownPass == "" && n.Allows("home") && maps.Home(a.Home).Map == n.Map && maps.Home(a.Home) != maps.Home(old.Home)
	}
	d, ok := n.Destination(h.Map)
	if old.Home != a.Home || !ok || d.Position != dest || !atlas.Valid(dest) || n.ID == 283 && (h.Level < 1 || h.Level > 200) {
		return false
	}
	if n.Item == 0 {
		return c.TownPass == ""
	}
	return n.Item == PassKind && c.TownPass != "" && slices.ContainsFunc(old.Bag, func(x Item) bool {
		return x.ID == c.TownPass && x.Kind == PassKind && x.Qty == 1 && x.Bound && x.ExpiresAt > c.Now
	})
}
