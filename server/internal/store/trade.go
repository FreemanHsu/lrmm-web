package store

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"maps"
	"math"
	"slices"
	"strconv"
)

type TradeLine struct {
	ID  string `json:"id"`
	Qty int    `json:"qty"`
}
type TradeOffer struct {
	GP    int         `json:"gp"`
	Items []TradeLine `json:"items"`
	Pets  []string    `json:"pets"`
}

// TradeSide and TradeOrder exist only within the server. Never return account,
// digest, lease or selection details to either participant.
type TradeSide struct {
	Account, CharacterID, RequestID, Digest string
	Epoch, AssetVersion, SelectionID        int64
	Offer                                   TradeOffer
}
type TradeOrder struct {
	ID           string
	Revision, At int64
	Sides        [2]TradeSide
}
type TradeState struct {
	Hero    Character
	Assets  Assets
	Receipt Operation
}
type TradeRecord struct {
	ID       string              `json:"id"`
	Revision int64               `json:"revision"`
	At       int64               `json:"at"`
	Sides    [2]TradeParticipant `json:"sides"`
}
type TradeParticipant struct {
	CharacterID string `json:"character_id"`
	Name        string `json:"name"`
	GP          int    `json:"gp"`
	Items       []Item `json:"items"`
	Pets        []Pet  `json:"pets"`
}

// Bound GP is a subset of each existing balance, never an additional balance.
// Ordinary writes may spend or earn a mix, but cannot reclassify old money.
func validBoundChange(old, a Assets, wallet, next, bank, nextBank int64) bool {
	within := func(current, after int, total, balance int64) bool {
		delta := int64(after) - int64(current)
		return current >= 0 && int64(current) <= total && after >= 0 && int64(after) <= balance &&
			delta >= min(0, balance-total) && delta <= max(0, balance-total)
	}
	return within(old.BoundGold, a.BoundGold, wallet, next) && within(old.BoundBank, a.BoundBank, bank, nextBank) &&
		(bank == nextBank || old.BoundGold+old.BoundBank == a.BoundGold+a.BoundBank)
}

// RestrictedKind is independent of the per-instance binding flag.
func RestrictedKind(kind int) bool {
	if StoryItem(kind) {
		return true
	}
	switch kind {
	case 178, 179, 180, 354, 355, 356, 357, 358, 359, 360, 362,
		3316, 3704, 3705, 4417, 4418, 8115, PassKind, 8624, 8627, 8630, 8633:
		return true
	}
	return false
}

func TradeableItem(x Item) bool {
	return !RestrictedKind(x.Kind) && validItemTime(x) && ValidEnhancement(x) && !StarterGear(x.Kind) && !x.Bound && x.Slot >= 0 && x.Kind > 0 && x.Kind < coreBase
}

type tradeMove struct {
	Category    string `json:"category"`
	Source      string `json:"source_id"`
	Destination string `json:"destination_id"`
	Sender      string `json:"sender"`
	Recipient   string `json:"recipient"`
	Kind        int    `json:"kind"`
	Qty         int    `json:"qty"`
}
type tradePlan struct {
	after       [2]TradeState
	record      TradeRecord
	moves       []tradeMove
	items, pets [2]map[string]any
}

// PlanTrade and the locked commit share one implementation. Neither mutates
// the input snapshots. Slot assignment accounts for both outgoing offers.
func PlanTrade(order TradeOrder, before [2]TradeState) ([2]TradeState, error) {
	plan, err := planTrade(order, before)
	if err != nil {
		return [2]TradeState{}, err
	}
	return plan.after, nil
}

func planTrade(order TradeOrder, before [2]TradeState) (tradePlan, error) {
	var p tradePlan
	if order.ID == "" || order.Revision <= 0 || order.Sides[0].CharacterID == order.Sides[1].CharacterID {
		return p, rejection("INVALID_TRADE")
	}
	p.record = TradeRecord{ID: order.ID, Revision: order.Revision, At: order.At}
	p.after = before
	for i, side := range order.Sides {
		state := &p.after[i]
		a, c := &state.Assets, &state.Hero
		if side.CharacterID == "" || c.ID != side.CharacterID {
			return p, rejection("NOT_OWNED")
		}
		if side.AssetVersion != a.Version {
			return p, rejection("STALE_ASSETS")
		}
		if !validInventory(*a) {
			return p, rejection("INVALID_ASSETS")
		}
		offer := side.Offer
		if offer.GP < 0 || offer.GP > math.MaxUint32 || len(offer.Items) > 80 || len(offer.Pets) > 20 {
			return p, rejection("INVALID_AMOUNT")
		}
		balance, err := strconv.ParseUint(c.Gold, 10, 32)
		if err != nil || a.BoundGold < 0 || a.BoundGold > int(balance) {
			return p, rejection("INVALID_ASSETS")
		}
		if offer.GP > int(balance)-a.BoundGold {
			return p, rejection("INSUFFICIENT_GOLD")
		}
		c.Gold = strconv.Itoa(int(balance) - offer.GP)
		a.Bag = slices.Clone(a.Bag)
		a.Pets = slices.Clone(a.Pets)
		a.MedicineReady = maps.Clone(a.MedicineReady)
		a.ClonePetBook()
		sent := TradeParticipant{CharacterID: c.ID, Name: c.Name, GP: offer.GP, Items: []Item{}, Pets: []Pet{}}
		used := map[string]bool{}
		for _, line := range offer.Items {
			if line.ID == "" || used[line.ID] {
				return p, rejection("INVALID_TRADE")
			}
			used[line.ID] = true
			n := slices.IndexFunc(a.Bag, func(x Item) bool { return x.ID == line.ID })
			if n < 0 {
				return p, rejection("NOT_OWNED")
			}
			x := a.Bag[n]
			if !TradeableItem(x) {
				return p, rejection("BOUND_ASSET")
			}
			if line.Qty <= 0 || line.Qty > x.Qty {
				return p, rejection("INVALID_AMOUNT")
			}
			if line.Qty == x.Qty {
				a.Bag = slices.Delete(a.Bag, n, n+1)
			} else {
				a.Bag[n].Qty -= line.Qty
				x.Qty = line.Qty
			}
			sent.Items = append(sent.Items, x)
		}
		for _, id := range offer.Pets {
			if id == "" || used[id] {
				return p, rejection("INVALID_TRADE")
			}
			used[id] = true
			n := slices.IndexFunc(a.Pets, func(x Pet) bool { return x.ID == id })
			if n < 0 {
				return p, rejection("NOT_OWNED")
			}
			x := a.Pets[n]
			if x.Protected {
				return p, rejection("PET_PROTECTED")
			}
			if x.Bound {
				return p, rejection("BOUND_ASSET")
			}
			if x.Place != "pocket" {
				return p, rejection("NOT_IN_POCKET")
			}
			if x.Gear.ID != "" {
				return p, rejection("PET_EQUIPPED")
			}
			sent.Pets = append(sent.Pets, x)
			a.Pets = slices.Delete(a.Pets, n, n+1)
		}
		p.record.Sides[i] = sent
	}
	for i, side := range order.Sides {
		state := &p.after[i]
		a, c := &state.Assets, &state.Hero
		incoming := p.record.Sides[1-i]
		gold, _ := strconv.ParseUint(c.Gold, 10, 32)
		if incoming.GP > math.MaxUint32-int(gold) {
			return p, rejection("GOLD_OVERFLOW")
		}
		c.Gold = strconv.Itoa(int(gold) + incoming.GP)
		var bag [80]bool
		var pocket [20]bool
		for _, x := range a.Bag {
			bag[x.Slot] = true
		}
		for _, x := range a.Pets {
			if x.Place == "pocket" {
				pocket[x.Slot] = true
			}
		}
		p.items[i], p.pets[i] = map[string]any{}, map[string]any{}
		sourceItems := inventory(before[1-i].Assets)
		for _, x := range incoming.Items {
			slot := slices.Index(bag[:], false)
			if slot < 0 {
				return p, rejection("FULL")
			}
			bag[slot] = true
			source := x.ID
			if sourceItems[source].Qty > x.Qty {
				// The original stack stays with the sender. Mint exactly one
				// deterministic split ID, protected by the normal origin index.
				raw, _ := json.Marshal([]string{"trade-split", order.ID, incoming.CharacterID, source})
				sum := sha256.Sum256(raw)
				x.ID = hex.EncodeToString(sum[:16])
			} else {
				// A transfer has a real prior state, even when the target slot
				// matches. The provenance fields distinguish it from issuance.
				p.items[i][source] = struct {
					locatedItem
					From  string `json:"transfer_from"`
					Order string `json:"trade_id"`
				}{locatedItem{x, "bag"}, incoming.CharacterID, order.ID}
			}
			x.Slot = slot
			a.Bag = append(a.Bag, x)
			p.moves = append(p.moves, tradeMove{"item", source, x.ID, incoming.CharacterID, c.ID, x.Kind, x.Qty})
		}
		for _, x := range incoming.Pets {
			slot := slices.Index(pocket[:], false)
			if slot < 0 {
				return p, rejection("POCKET_FULL")
			}
			pocket[slot] = true
			p.pets[i][x.ID] = struct {
				Pet
				From  string `json:"transfer_from"`
				Order string `json:"trade_id"`
			}{x, incoming.CharacterID, order.ID}
			x.Slot = slot
			a.Pets = append(a.Pets, x)
			p.moves = append(p.moves, tradeMove{"pet", x.ID, x.ID, incoming.CharacterID, c.ID, x.Kind, 1})
		}
		a.RememberRoster()
		if !validInventory(*a) {
			return p, rejection("INVALID_ASSETS")
		}
		a.Version++
		state.Receipt = Operation{Kind: "game", RequestID: side.RequestID, Digest: side.Digest, Version: a.Version, CharacterID: c.ID, Slot: c.Slot, SelectionID: side.SelectionID, Result: "交易完成 " + order.ID}
	}
	if len(p.moves) == 0 && p.record.Sides[0].GP == 0 && p.record.Sides[1].GP == 0 {
		return p, rejection("INVALID_TRADE")
	}
	return p, nil
}
