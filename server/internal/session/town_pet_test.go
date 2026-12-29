package session

import (
	"testing"

	"lrmm/internal/maps"
	"lrmm/internal/pets"
	"lrmm/internal/store"
)

func TestTownPetAndExpiredPassAuthority(t *testing.T) {
	l := contactFixture(t)
	l.actor.Gold = "500"
	if !pets.PickupCore(&l.assets, 2) {
		t.Fatal("pet")
	}
	id := l.assets.Pets[0].ID
	petView := func() map[string]any { return l.gameView()["pets"].(map[string]any) }
	act := func(r Request, want string) store.Change {
		t.Helper()
		if code := l.checkService(r); code != want {
			t.Fatal(r.Action, code, want)
		}
		ch := l.change(l.service.now().UnixMilli(), r.Action)
		if want != "" {
			return ch
		}
		var code string
		if r.Action == "expire_item" {
			code = l.economy(&ch, r)
		} else {
			code = l.petCommand(&ch, r)
		}
		if code != "" {
			t.Fatal("approved command failed", r.Action, code)
		}
		return ch
	}
	placeAtTownNPC(t, l, "mixer:42")
	revive := openService(t, l, "mixer:42", "pet")
	if petView()["near"] != true {
		t.Fatal("no healing at Rick")
	}
	for _, action := range []string{"pet_read", "pet_mix", "pet_vault"} {
		act(Request{Action: action, Target: id, ContactRevision: revive.Revision}, "NPC_REQUIRED")
	}
	r := Request{Action: "pet_revive", Target: id, Price: "30", ContactRevision: revive.Revision}
	ch := act(r, "")
	if !ch.Assets.Pets[0].Alive() || ch.Hero.Gold != "470" {
		t.Fatal("revival")
	}
	l.assets = ch.Assets
	placeAtTownNPC(t, l, "mixer:25")
	assistant := openService(t, l, "mixer:25", "pet")
	act(r, "STALE_NPC")
	r = Request{Action: "pet_read", Target: "-1", ContactRevision: assistant.Revision}
	if !act(r, "").Assets.RecipeDex["194+213"] {
		t.Fatal("reading page")
	}
	placeAtTownNPC(t, l, "clerk:89")
	clerk := openService(t, l, "clerk:89", "storage")
	if petView()["vault_near"] != true || petView()["near"] != false {
		t.Fatal("incorrect clerk projection")
	}
	r.ContactRevision = clerk.Revision
	act(r, "NPC_REQUIRED")
	slot := 0
	r = Request{Action: "pet_vault", Target: id, Slot: &slot, ContactRevision: clerk.Revision}
	l.assets = act(r, "").Assets
	if l.assets.Pets[0].Place != "vault" {
		t.Fatal("pet not stored")
	}
	placeAtTownNPC(t, l, "clerk:85")
	next := openService(t, l, "clerk:85", "storage")
	for _, action := range []string{"pet_team", "pet_pocket"} {
		r = Request{Action: action, Target: id, Slot: &slot}
		act(r, "NPC_REQUIRED")
		r.ContactRevision = clerk.Revision
		act(r, "STALE_NPC")
		r.ContactRevision = next.Revision
		r.NPC = "clerk:89"
		act(r, "NPC_REQUIRED")
		r.NPC = ""
		if act(r, "").Assets.Pets[0].Place == "vault" {
			t.Fatal("did not withdraw")
		}
	}
	ticket := store.Item{ID: "expired", Kind: store.PassKind, Qty: 1, Bound: true, ExpiresAt: l.service.now().UnixMilli()}
	l.assets.Vault = []store.Item{ticket}
	clear := Request{Action: "expire_item", Target: ticket.ID, Confirm: true}
	act(clear, "NPC_REQUIRED")
	clear.ContactRevision = clerk.Revision
	act(clear, "STALE_NPC")
	clear.ContactRevision = next.Revision
	if len(act(clear, "").Assets.Vault) != 0 {
		t.Fatal("expired pass remains in vault")
	}
	l.clearContact()
	l.assets.Bag, l.assets.Vault = l.assets.Vault, nil
	clear.ContactRevision = 0
	if len(act(clear, "").Assets.Bag) != 0 {
		t.Fatal("bag cleanup required a service")
	}
}

func TestTownEveryContactRejectsOtherRoles(t *testing.T) {
	l := contactFixture(t)
	for _, n := range maps.Towns() {
		if !n.Allows("storage") && !n.Allows("pet") && !n.Allows("workshop") && !n.Allows("buy") {
			continue
		}
		placeAtTownNPC(t, l, n.Target)
		for _, branch := range n.Branches {
			m := openService(t, l, n.Target, branch)
			for _, tc := range []struct {
				action, branch string
				unpriced       bool
			}{
				{"buy", "buy", false}, {"sell", "sell", false}, {"craft", "workshop", false}, {"enhance", "workshop", false},
				{"deposit", "storage", false}, {"withdraw", "storage", false}, {"bank_in", "storage", false}, {"bank_out", "storage", false},
				{"pet_vault", "storage", true}, {"pet_revive", "pet", true}, {"pet_mix", "pet", true}, {"pet_read", "pet", true},
			} {
				r := Request{Action: tc.action, ContactRevision: m.Revision}
				if !tc.unpriced {
					r.NPC = n.Target
				}
				want := tc.branch == branch && !(tc.action == "enhance" && len(n.Lines) == 0) && !(n.ID == 42 && tc.action != "pet_revive")
				if got := l.checkService(r); (got == "") != want {
					t.Fatal(n.Target, branch, tc.action, got)
				}
			}
		}
	}
}
