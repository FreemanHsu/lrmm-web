package store

import (
	"lrmm/internal/maps"
	"slices"
)

func validPassage(zone string, wallet, balance int64, old Assets, c Change) bool {
	h, a := c.Hero, c.Assets
	item, fee, ok := maps.PassageTerms(zone, maps.Position{Map: h.Map, Cell: h.Cell, Layer: h.EntryLayer})
	if !ok || wallet-balance != int64(fee) || c.Pickup != "" || !slices.Equal(old.Bag, a.Bag) || !slices.Equal(old.Vault, a.Vault) {
		return false
	}
	// Same free-wallet-first rule as the purchase quote.
	bound := old.BoundGold
	if int64(bound) > balance {
		bound -= min(bound, fee)
	}
	if a.BoundGold != bound {
		return false
	}
	return slices.ContainsFunc(old.Bag, func(x Item) bool {
		return x.ID == c.PassageID && x.Kind == item && x.Qty == 1 && (item != PassKind || x.ExpiresAt > c.Now)
	})
}
