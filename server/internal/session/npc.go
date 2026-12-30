package session

import (
	"slices"
	"strings"
	"time"

	"lrmm/internal/economy"
	"lrmm/internal/maps"
	"lrmm/internal/pets"
	"lrmm/internal/quests"
)

// Contacts live only on the authenticated lease. A revision disambiguates
// requests from multiple windows; it is neither a credential nor a quote.
type npcContact struct {
	Target   string `json:"target"`
	Branch   string `json:"branch"`
	Revision int64  `json:"revision"`
	Expires  int64  `json:"expires"`
	Near     bool   `json:"near"`

	actor, zone  string
	epoch, entry int64
	storyMode    string
}

const (
	dialogRange = 16
	contactTTL  = 2 * time.Minute
)

// The visible character and the reachable point need not occupy one tile.
// Only these local services have interactive branches.
func (l *lease) servicePoint(target string) (foot maps.Cell, near, found bool) {
	a, c := l.service.atlas, l.actor
	switch target {
	case "shop", "storage":
		return economy.Counter(a, c, target)
	case "assistant":
		cell := maps.Cell{119, 108}
		return cell, economy.Near(a, c, "057", cell), c.Map == "057"
	case "pet":
		return maps.Cell{91, 110}, economy.NearHome(a, c), c.Map == "057"
	case "travel":
		stop, ok := a.Stop(c.Map)
		return stop.Cell, nearStation(a, c), ok
	}
	if n, ok := maps.Town(target); ok && n.Map == c.Map {
		return n.Foot, economy.NearTown(a, c, n), true
	}
	if strings.HasPrefix(target, "passage:") {
		if p := passageAt(a, c); p != nil && p.Target == target {
			return p.Foot, p.Near, true
		}
	}
	if strings.HasPrefix(target, "story:") {
		m, ok := l.meeting(target)
		return m.Cell, ok && economy.Near(a, c, m.Map, m.Cell), ok
	}
	if id, ok := strings.CutPrefix(target, "quest:"); ok {
		if point, ok := quests.Contact(c.Map, id); ok {
			return point, economy.Near(a, c, c.Map, point), true
		}
	}
	return maps.Cell{}, false, false
}

func (l *lease) branchAllowed(branch string) bool {
	target := l.contact.Target
	if strings.HasPrefix(target, "story:") {
		m, ok := l.meeting(target)
		return ok && m.Allows(l.contact.Branch, branch)
	}
	switch target {
	case "shop":
		return branch == "buy" || branch == "sell" || branch == "workshop"
	case "assistant":
		return branch == "pet"
	case "storage", "pet", "travel":
		return branch == target
	case "quest:1":
		if l.assets.Quests[1] == 0 {
			// T558. Only the next answer is valid. The current page is
			// lease-local, so closing before acceptance restarts the story.
			next, ok := map[string]string{
				"": "intro2", "intro2": "intro3", "intro3": "intro4",
				"intro4": "intro5", "intro5": "quest",
			}[l.contact.Branch]
			return ok && branch == next
		}
	}
	if strings.HasPrefix(target, "passage:") {
		if p := passageAt(l.service.atlas, l.actor); p != nil && p.Target == target {
			_, ok := p.choice(branch)
			return ok
		}
	}
	if n, ok := maps.Town(target); ok {
		return n.Map == l.actor.Map && n.Allows(branch)
	}
	return strings.HasPrefix(target, "quest:") && branch == "quest"
}

// The HTTP result and the scene stream can arrive in either order. Keep a
// tombstone even after close, so a late response cannot reopen the old page.
func (l *lease) replaceContact(next *npcContact) {
	l.townPasses = nil
	l.contactSeq = l.service.contactSeq.Add(1)
	if next != nil {
		next.Revision = l.contactSeq
	}
	l.contact = next
	l.dirty = true
}

func (l *lease) clearContact() {
	if l.contact != nil {
		l.replaceContact(nil)
	}
}

// Run for every accepted step, not only on requests. Walking away and
// returning must never reactivate an earlier selection.
func (l *lease) refreshContact() {
	n := l.contact
	if n == nil {
		return
	}
	if !l.state.Ready || n.epoch != l.state.Epoch || n.entry != l.state.EntryGeneration ||
		n.zone != l.actor.Map || n.actor != l.actor.ID || l.actor.Stats.HP <= 0 ||
		len(l.streams) == 0 || l.service.now().UnixMilli() >= n.Expires {
		l.clearContact()
		return
	}
	if n.storyMode != "" {
		if m, ok := l.meeting(n.Target); !ok || m.Mode != n.storyMode {
			l.clearContact()
			return
		}
	}
	foot, near, ok := l.servicePoint(n.Target)
	if !ok || !economy.Within(l.actor.Cell, foot, dialogRange) || n.Near && !near {
		l.clearContact()
		return
	}
	if n.Near != near {
		n.Near = near
		l.dirty = true
	}
}

func (l *lease) npc(r Request) Result {
	if r.Epoch != l.state.Epoch {
		return failure(409, "STALE_SESSION")
	}
	if r.EntryGeneration != l.state.EntryGeneration {
		return failure(409, "STALE_ENTRY")
	}
	if !l.state.Ready || l.actor.Stats.HP <= 0 || len(l.streams) == 0 {
		return failure(409, "INVALID_STATE")
	}
	var next npcContact
	var shown []string
	switch r.Action {
	case "open":
		if r.Branch != "" || r.ContactRevision != 0 {
			return failure(422, "INVALID_REQUEST")
		}
		foot, near, ok := l.servicePoint(r.Target)
		if !ok {
			return failure(422, "INVALID_TARGET")
		}
		if !economy.Within(l.actor.Cell, foot, dialogRange) {
			return failure(409, "TOO_FAR")
		}
		next = npcContact{Target: r.Target, Near: near, Expires: l.service.now().Add(contactTTL).UnixMilli(),
			actor: l.actor.ID, zone: l.actor.Map, epoch: r.Epoch, entry: r.EntryGeneration}
		if strings.HasPrefix(r.Target, "story:") {
			m, _ := l.meeting(r.Target)
			next.storyMode = m.Mode
		}
	case "choose", "close":
		l.refreshContact()
		if l.contact == nil || r.ContactRevision != l.contact.Revision || r.Target != l.contact.Target {
			return failure(409, "STALE_NPC")
		}
		if r.Action == "close" {
			if r.Branch != "" {
				return failure(422, "INVALID_REQUEST")
			}
			l.clearContact()
			return Result{200, map[string]bool{"closed": true}}
		}
		if !l.branchAllowed(r.Branch) {
			return failure(422, "INVALID_TARGET")
		}
		if code := l.townChoice(r.Target, r.Branch); code != "" {
			return failure(409, code)
		}
		if r.Target == "guide:1149" && r.Branch == "to:096" {
			// D006 asks about tickets before confirmation. A later pickup
			// or withdrawal needs a fresh choice, even at the same tile.
			bag, now := l.assets.Bag, l.service.now().UnixMilli()
			for i := range bag {
				if checkTownPass(bag[i:i+1], now, "") == "" {
					shown = append(shown, bag[i].ID)
				}
			}
			if len(shown) == 0 {
				// The last ticket may have expired while the menu was built.
				return failure(409, checkTownPass(bag, now, ""))
			}
		}
		next = *l.contact
		next.Branch = r.Branch
	default:
		return failure(422, "INVALID_ACTION")
	}
	l.replaceContact(&next)
	l.townPasses = shown
	// Return a copy. HTTP encoding happens after releasing the lease lock.
	return Result{200, next}
}

func (l *lease) requireContact(target, branch string, revision int64) string {
	l.refreshContact()
	n := l.contact
	switch {
	case revision == 0:
		return "NPC_REQUIRED"
	case n == nil || n.Revision != revision:
		return "STALE_NPC"
	case n.Target != target || n.Branch != branch:
		return "NPC_REQUIRED"
	case !n.Near:
		return "TOO_FAR"
	case l.motion.Moving || l.pending != nil:
		return "INVALID_STATE"
	}
	return ""
}

// Pet and expiry commands name an instance, not a price counter. Select
// their NPC from the locked lease; never trust a client-supplied substitute.
func (n npcContact) townService() string {
	if n.Branch == "storage" || n.Branch == "pet" {
		if _, ok := maps.Town(n.Target); ok {
			return n.Target
		}
	}
	return ""
}

func (l *lease) townServiceFor(r Request) string {
	if l.contact != nil && l.contact.Revision == r.ContactRevision {
		return l.contact.townService()
	}
	return ""
}

func (l *lease) requireVault(r Request) string {
	target := l.townServiceFor(r)
	if target == "" {
		target = "storage"
	}
	if r.NPC != "" || r.Quote != "" {
		return "NPC_REQUIRED"
	}
	return l.requireContact(target, "storage", r.ContactRevision)
}

// This guard runs only after receipt lookup. Domain rules still check
// identities, routes, quotes, inventories, fees and quest prerequisites.
func (l *lease) checkService(r Request) string {
	switch r.Action {
	case "buy", "sell", "craft", "enhance", "deposit", "withdraw", "bank_in", "bank_out":
		return l.requireCounter(r)
	case "expire_item":
		for _, x := range l.assets.Vault {
			if x.ID == r.Target {
				return l.requireVault(r)
			}
		}
	case "pet_vault":
		return l.requireVault(r)
	case "pet_pocket", "pet_team":
		// A withdrawal is named for its destination. Determine the source
		// from the locked inventory, never from a client-supplied field.
		for _, p := range l.assets.Pets {
			if p.ID == r.Target && p.Place == "vault" {
				return l.requireVault(r)
			}
		}
	case "pet_mix", "pet_read", "pet_revive":
		if r.NPC != "" || r.Quote != "" {
			return "NPC_REQUIRED"
		}
		if n, ok := maps.Town(l.townServiceFor(r)); ok {
			if !pets.AllowsAssistant(n, r.Action) {
				return "NPC_REQUIRED"
			}
			return l.requireContact(n.Target, "pet", r.ContactRevision)
		}
		if l.contact != nil && l.contact.Target == "assistant" {
			return l.requireContact("assistant", "pet", r.ContactRevision)
		}
		return l.requireContact("pet", "pet", r.ContactRevision)
	case "quest_start", "quest_finish":
		if r.NPC != "" {
			return l.requireStory(r)
		}
		return l.requireContact("quest:"+r.Target, "quest", r.ContactRevision)
	case "quest_step":
		return l.requireStory(r)
	case "set_home":
		if !strings.HasPrefix(r.NPC, "home:") {
			return "NPC_REQUIRED"
		}
		return l.requireContact(r.NPC, "home", r.ContactRevision)
	case "journey":
		if !strings.HasPrefix(r.NPC, "guide:") {
			return "NPC_REQUIRED"
		}
		if code := l.requireContact(r.NPC, "to:"+r.Target, r.ContactRevision); code != "" {
			return code
		}
		if r.NPC == "guide:1149" && r.Target == "096" && !slices.Contains(l.townPasses, r.Key) {
			return "PASS_REQUIRED"
		}
	case "passage":
		if !strings.HasPrefix(r.NPC, "passage:") {
			return "NPC_REQUIRED"
		}
		return l.requireContact(r.NPC, "to:"+r.Target, r.ContactRevision)
	case "travel":
		return l.requireContact("travel", "travel", r.ContactRevision)
	}
	return ""
}

// A numeric ID belongs to the original Web shop/storage protocol. New
// counters must match the selected NPC as well as the service branch.
func (l *lease) requireCounter(r Request) string {
	target, branch := "shop", economy.CounterBranch(r.Action)
	if branch == "storage" {
		target = "storage"
	}
	if n, ok := maps.Town(r.NPC); ok {
		if !economy.AllowsCounter(n, r.Action) {
			return "NPC_REQUIRED"
		}
		target = n.Target
	}
	return l.requireContact(target, branch, r.ContactRevision)
}
