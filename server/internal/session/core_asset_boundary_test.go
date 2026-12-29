package session

import (
	"reflect"
	"slices"
	"testing"

	"lrmm/internal/combat"
	"lrmm/internal/economy"
	"lrmm/internal/pets"
	"lrmm/internal/store"
)

// Both party members reach pity on the same kill. Put them on the same
// square so that only ownership, capacity and expiry can decide a pickup.
func TestCoreAssetBoundaryPartyPity(t *testing.T) {
	first, second := contactFixture(t), contactFixture(t)
	s := first.service
	second.service, second.actor.ID = s, "second"
	s.drops = map[string]store.Drop{}
	s.roll = func(n int) int { return n - 1 }
	team := []*lease{first, second}
	_, pity := pets.CoreOdds(194)
	for _, l := range team {
		l.actor.Map, l.actor.Cell, l.actor.EntryLayer = "006", [2]int{229, 187}, 103
		l.actor.Level, l.actor.Experience, l.actor.Gold = 1, "0", "0"
		l.assets.Pity = map[int]int{194: pity - 1, 213: 2}
	}
	kill := combat.Outcome{ID: first.actor.ID, Kill: "one", Kind: 194, Party: "pair", Eligible: []string{first.actor.ID, second.actor.ID}, Cell: first.actor.Cell}
	awards, _ := s.payouts(team, []combat.Outcome{kill})
	var drops [2]store.Drop
	for i, l := range team {
		ch := l.change(5000, "combat")
		s.applyShare(&ch, "", awards[l.actor.ID][0])
		if len(ch.Settlements) != 1 || len(ch.Settlements[0].Drops) != 1 {
			t.Fatal("expected one personal core", ch.Settlements)
		}
		d := ch.Settlements[0].Drops[0]
		if d.Owner != l.actor.ID || d.Kind != coreBase+194 || d.Qty != 1 || d.Protected != d.Expires || d.Expires != 125000 || d.ID == "" {
			t.Fatal(d)
		}
		if l.assets.Pity[194] != pity-1 || ch.Assets.Pity[194] != 0 || ch.Assets.Pity[213] != 2 {
			t.Fatal("pity isolation", l.assets.Pity, ch.Assets.Pity)
		}
		drops[i] = d
		l.acceptGame(ch)
	}
	if len(s.drops) != 2 || drops[0].ID == drops[1].ID {
		t.Fatal("collapsed personal drops")
	}

	reject := func(l *lease, d store.Drop, auto bool, now int64, want string) {
		t.Helper()
		ch, before := l.change(now, "pickup"), l.change(now, "pickup")
		if got := s.pickup(&ch, d.ID, auto); got != want || !reflect.DeepEqual(before, ch) {
			t.Fatalf("rejection changed candidate or wrong code: got %s want %s", got, want)
		}
	}
	for range 20 {
		if !pets.PickupCore(&first.assets, 2) {
			t.Fatal("fill pocket")
		}
	}
	reject(first, drops[0], false, 6000, "POCKET_FULL")
	if !economy.Add(&first.assets, 5917, 80) || len(first.assets.Bag) != 80 {
		t.Fatal("fill bag")
	}
	bag := slices.Clone(first.assets.Bag)
	reject(first, drops[0], true, 6100, "POCKET_FULL")
	if s.drops[drops[0].ID] != drops[0] || first.assets.PetDex[194] {
		t.Fatal("failed pickup consumed or discovered a core")
	}

	// Free one middle pocket slot by deploying a live pet. The equipment bag stays full.
	first.assets.Pets[7].Petrified = false
	move := first.change(6200, "pet_team")
	if code := pets.Apply(s.atlas, &move, pets.Command{Action: "pet_team", Target: first.assets.Pets[7].ID, Slot: 0}, nil); code != "" {
		t.Fatal(code)
	}
	first.acceptGame(move)
	for _, auto := range []bool{false, true} {
		reject(second, drops[0], auto, 124999, "PROTECTED")
		reject(first, drops[1], auto, 124999, "PROTECTED")
	}
	ch := first.change(124999, "pickup")
	if code := s.pickup(&ch, drops[0].ID, true); code != "" || ch.Pickup != drops[0].ID || len(ch.Assets.Pets) != 21 || !slices.Equal(ch.Assets.Bag, bag) || !store.CompatibleInventory(ch.Assets) {
		t.Fatal("core blocked by item bag", code)
	}
	got := ch.Assets.Pets[20]
	if got.Slot != 7 || got.Kind != 194 || got.Place != "pocket" || !got.Petrified || got.HP != got.MaxHP || got.MP != got.MaxMP || got.ID == "" || !ch.Assets.PetDex[194] || first.assets.PetDex[194] {
		t.Fatal("unexpected core or leaked candidate", got)
	}
	first.acceptGame(ch)
	reject(first, drops[0], false, 124999, "DROP_GONE")
	reject(second, drops[0], false, 124999, "DROP_GONE")
	reject(second, drops[1], false, 125000, "DROP_GONE")
	if second.assets.Pity[194] != 0 || second.assets.PetDex[194] || len(second.assets.Pets) != 0 || len(first.assets.Pets) != 21 || !slices.Equal(first.assets.Bag, bag) {
		t.Fatal("expiry or duplicate changed entitlement")
	}
}
