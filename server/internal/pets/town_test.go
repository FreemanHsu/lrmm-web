package pets

import (
	"strconv"
	"testing"

	"lrmm/internal/economy"
	"lrmm/internal/maps"
	"lrmm/internal/store"
)

func (f *fixture) townStand(n maps.TownNPC) {
	f.Helper()
	for layer := range 256 {
		if f.Valid(maps.Position{Map: n.Map, Cell: n.Stand, Layer: layer}) {
			f.Hero.Map, f.Hero.Cell, f.Hero.EntryLayer = n.Map, n.Stand, layer
			return
		}
	}
	f.Fatal("no service tile", n.Target)
}

func TestTownPetAssistants(t *testing.T) {
	f := setup(t)
	var assistants, reviveOnly int
	for _, n := range maps.Towns() {
		if !n.Allows("pet") {
			continue
		}
		f.townStand(n)
		f.Hero.Gold = "1000"
		a, b := create(2, 0, 1, 0), create(85, 1, 3, 0)
		a.HP, a.Petrified = 0, true
		f.Assets = store.Assets{Pets: []store.Pet{a, b}}
		get := func() map[string]any { return ViewAt(f.Atlas, f.Hero, f.Assets, n.Target) }
		if get()["near"] != true || get()["vault_near"] != false {
			t.Fatal("assistant reach", n.Target)
		}
		cmd := revive(a.ID)
		f.check(cmd, "TOO_FAR")
		cmd.Service = "clerk:85"
		f.check(cmd, "INVALID_TARGET")
		cmd.Service = n.Target
		cmd.Terms.Price = "29"
		f.check(cmd, "PRICE_CHANGED")
		cmd.Terms.Price = "30"
		f.check(cmd, "")
		if !f.Assets.Pets[0].Alive() || f.Hero.Gold != "970" {
			t.Fatal(n.Target, "revival")
		}
		read := Command{Action: "pet_read", Target: "-1", Service: n.Target}
		mix := Command{Action: "pet_mix", Target: a.ID, Other: b.ID, Confirm: true, Service: n.Target, Terms: &MixTerms{Price: "100", RateBP: 4000}}
		quotes := get()["previews"].([]preview)
		if len(quotes) != 1 {
			t.Fatal("missing preview", n.Target)
		}
		if n.ID == 42 {
			if quotes[0].Allowed {
				t.Fatal("revival-only assistant approved the mix")
			}
			f.check(read, "INVALID_TARGET")
			f.check(mix, "INVALID_TARGET")
			reviveOnly++
			continue
		}
		if !quotes[0].Allowed || quotes[0].Kind != 53 {
			t.Fatal("no reachable recipe", n.Target, quotes[0].Reason)
		}
		f.check(read, "")
		f.check(read, "ALREADY_CLAIMED")
		read.Target = "401"
		f.check(read, "QUEST_STATE")
		f.Assets.Pets[1].Protected = true
		f.check(mix, "PET_PROTECTED")
		f.Assets.Pets[1].Protected = false
		if !economy.AddBound(&f.Assets, 3316, 1) {
			t.Fatal("book")
		}
		mix.Book = f.Assets.Bag[0].ID
		f.check(mix, "STALE_QUOTE")
		mix.Terms.RateBP = quotes[0].BookRateBP
		mix.Terms.Price = strconv.Itoa(quotes[0].Cost)
		f.check(mix, "", 0)
		if f.Hero.Gold != "870" || len(f.Assets.Bag) != 0 || len(f.Assets.Pets) != 1 || f.Assets.Pets[0].Kind != 53 || !f.Assets.Pets[0].Bound {
			t.Fatal("mix, cost or binding", n.Target)
		}
		assistants++
	}
	if assistants != 10 || reviveOnly != 1 {
		t.Fatal(assistants, reviveOnly)
	}
}

func TestTownClerkPetTransfer(t *testing.T) {
	f := setup(t)
	p := create(2, 0, 1, 0)
	p.Bound, p.Protected = true, true
	f.Assets.Pets = []store.Pet{p}
	var clerks int
	for _, n := range maps.Towns() {
		if !n.Allows("storage") {
			continue
		}
		f.townStand(n)
		v := ViewAt(f.Atlas, f.Hero, f.Assets, n.Target)
		if v["near"] != false || v["vault_near"] != true {
			t.Fatal(n.Target, "vault reach")
		}
		slot := 79
		cmd := Command{Action: "pet_vault", Target: p.ID, Slot: slot}
		f.check(cmd, "TOO_FAR")
		cmd.Service = "mixer:16"
		f.check(cmd, "TOO_FAR")
		cmd.Service = n.Target
		f.check(cmd, "")
		want := p
		want.Place, want.Slot = "vault", slot
		if f.Assets.Pets[0] != want {
			t.Fatal("stored pet changed", n.Target)
		}
		cmd.Action, cmd.Slot = "pet_team", 2
		f.check(cmd, "")
		want.Place, want.Slot = "team", 2
		if f.Assets.Pets[0] != want {
			t.Fatal("taken pet changed", n.Target)
		}
		cmd.Action, cmd.Slot = "pet_pocket", 0
		f.check(cmd, "")
		if f.Assets.Pets[0] != p {
			t.Fatal("binding or protection lost", n.Target)
		}
		clerks++
	}
	if clerks != 5 {
		t.Fatal(clerks)
	}
}
