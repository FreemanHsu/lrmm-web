package economy

import (
	"strconv"
	"strings"

	"lrmm/internal/maps"
	"lrmm/internal/store"
	"lrmm/internal/tuning"
)

// Counter roles are determined by the published branches, never by proximity
// to another NPC or by the numeric suffix of the old Web counter.
func CounterBranch(action string) string {
	switch action {
	case "buy", "sell":
		return action
	case "craft", "enhance":
		return "workshop"
	case "deposit", "withdraw", "bank_in", "bank_out":
		return "storage"
	}
	return ""
}

func AllowsCounter(n maps.TownNPC, action string) bool {
	return n.Allows(CounterBranch(action)) && (action != "enhance" || strings.HasPrefix(n.Target, "merchant:"))
}

// Unpriced vault actions use the counter resolved from the active contact.
// An empty target retains the legacy #84 approach and both its distance checks.
func NearVaultAt(a *maps.Atlas, c store.Character, target string) bool {
	if target == "" {
		return NearVault(a, c)
	}
	n, ok := maps.Town(target)
	return ok && n.Allows("storage") && NearTown(a, c, n)
}

// Preserve the original slot, including gaps and repeated kinds. The returned
// slice belongs solely to this quote. No player can reprice a shared catalog.
func townShelf(n maps.TownNPC, percent int) []offer {
	rows := []offer{}
	for _, line := range n.Lines {
		if line.Price > 0 {
			rows = append(rows, offer{line.Slot, line.Kind, tuning.Scale(line.Price, percent)})
		}
	}
	return rows
}

func townView(a *maps.Atlas, c store.Character, version, now int64, target, branch string, revision int64) (map[string]any, []offer) {
	n, ok := maps.Town(target)
	if !ok || revision <= 0 || n.Map != c.Map || !n.Allows(branch) {
		return nil, nil
	}
	switch branch {
	case "buy", "sell", "storage", "workshop":
	default:
		return nil, nil
	}
	percent := tuning.Current().MarketPercent
	rows := townShelf(n, percent)
	near := NearTown(a, c, n)
	expires := quoteExpiry(now)
	token := ""
	if near && (branch != "buy" || len(rows) != 0) {
		token = quoteScope{n.Target, branch, revision}.token(c, version, expires, percent)
	}
	return map[string]any{"npc": n.Target, "name": n.Name, "map": n.Map, "cell": n.Point, "near": near, "expires": expires, "quote": token, "revision": revision, "lines": rows}, rows
}

// Resolve namespaced counters independently of the old numeric shop IDs.
// Unknown names must never select the map's default counter.
func counterScope(a *maps.Atlas, c store.Character, cmd Command) (quoteScope, string) {
	if n, ok := maps.Town(cmd.NPC); ok {
		if n.Map != c.Map || !AllowsCounter(n, cmd.Action) || cmd.ContactRevision <= 0 {
			return quoteScope{}, "INVALID_TARGET"
		}
		if !NearTown(a, c, n) {
			return quoteScope{}, "TOO_FAR"
		}
		return quoteScope{n.Target, CounterBranch(cmd.Action), cmd.ContactRevision}, ""
	}
	n := storage
	if CounterBranch(cmd.Action) != "storage" {
		n = shopAt(c.Map)
	}
	if n.id != cmd.NPC {
		return quoteScope{}, "INVALID_TARGET"
	}
	if !n.near(a, c) {
		return quoteScope{}, "TOO_FAR"
	}
	return quoteScope{npc: n.id}, ""
}

// A legacy shelf is dense; an original shelf is sparse. Index the displayed
// prices by the actual slot so validation and insertion resolve the same line.
func buyLines(zone, target string, percent int) (map[int]offer, bool) {
	n, town := maps.Town(target)
	var rows []offer
	if town {
		rows = townShelf(n, percent)
	} else {
		rows = scaledShelf(zone, percent)
	}
	index := make(map[int]offer, len(rows))
	for _, row := range rows {
		index[row.Slot] = row
	}
	return index, town
}

// A short-lived price binds the selected branch and revision for town NPCs.
// Old shelves have neither and retain their existing wire representation.
type quoteScope struct {
	npc, branch string
	revision    int64
}

func (q quoteScope) suffix() string {
	if q.branch == "" {
		return ""
	}
	return "/" + q.branch + "/" + strconv.FormatInt(q.revision, 10)
}

func quoteExpiry(now int64) int64 { return now - now%30000 + 120000 }
