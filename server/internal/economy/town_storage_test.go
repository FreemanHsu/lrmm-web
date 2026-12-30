package economy

import (
	"testing"

	"lrmm/internal/maps"
	"lrmm/internal/store"
)

func TestTownStorageBoundLedgerAndPass(t *testing.T) {
	f := setup(t)
	f.Assets.BoundGold = 700
	if !AddPass(&f.Assets, f.Now) {
		t.Fatal("ticket")
	}
	ticket := f.Assets.Bag[0]
	var clerks []maps.TownNPC
	for _, n := range maps.Towns() {
		if n.Allows("storage") {
			clerks = append(clerks, n)
		}
	}
	if len(clerks) != 5 {
		t.Fatal(len(clerks))
	}
	for i, n := range clerks {
		f.counterStand(n.Target)
		q := f.townOrder(n.Target, "bank_in", int64(i+1))
		q.Amount = 800
		f.check(q, "")
		if f.Hero.Gold != "200" || f.Assets.BoundGold != 0 || f.Assets.Bank != "800" || f.Assets.BoundBank != 700 {
			t.Fatal("deposit bound GP", n.Target)
		}
		f.Assets.Version++
		f.check(q, "STALE_QUOTE")
		q = f.townOrder(n.Target, "deposit", int64(i+1))
		q.Target, q.Amount = ticket.ID, 1
		f.check(q, "")
		if len(f.Assets.Bag) != 0 || len(f.Assets.Vault) != 1 || f.Assets.Vault[0] != ticket {
			t.Fatal(n.Target, "ticket altered")
		}
		next := clerks[(i+1)%len(clerks)]
		f.counterStand(next.Target)
		q.Action = "withdraw"
		f.check(q, "INVALID_TARGET")
		q = f.townOrder(next.Target, "withdraw", int64(i+6))
		q.Target, q.Amount = ticket.ID, 1
		f.check(q, "")
		if len(f.Assets.Vault) != 0 || len(f.Assets.Bag) != 1 || f.Assets.Bag[0] != ticket {
			t.Fatal("remote withdrawal reset ticket", next.Target)
		}
		f.Assets.Version++
		q = f.townOrder(next.Target, "bank_out", int64(i+6))
		q.Amount = 800
		f.check(q, "")
		if f.Hero.Gold != "1000" || f.Assets.BoundGold != 700 || f.Assets.Bank != "0" || f.Assets.BoundBank != 0 {
			t.Fatal("withdrawal bound GP", next.Target)
		}
		f.Assets.Version++
	}
	f.counterStand("clerk:85")
	for i := range capacity {
		f.Assets.Vault = append(f.Assets.Vault, store.Item{ID: newID(), Kind: 5917, Qty: 1, Slot: i})
	}
	deposit := f.townOrder("clerk:85", "deposit", 90)
	deposit.Target, deposit.Amount = ticket.ID, 1
	f.check(deposit, "VAULT_FULL")
	f.Assets.Vault = nil
	f.check(deposit, "")
	clear := Command{Action: "expire_item", Target: ticket.ID, NPC: "clerk:85", Confirm: true}
	f.check(clear, "NOT_EXPIRED")
	f.Now = ticket.ExpiresAt
	clear.NPC = "clerk:86"
	f.check(clear, "TOO_FAR")
	clear.NPC = "clerk:85"
	clear.Confirm = false
	f.check(clear, "CONFIRM_EXPIRE")
	clear.Confirm = true
	f.check(clear, "")
	f.check(clear, "INVALID_TARGET")
	if len(f.Assets.Vault) != 0 || f.Hero.Gold != "1000" || f.Assets.BoundGold != 700 {
		t.Fatal("expired cleanup touched other assets")
	}
}
