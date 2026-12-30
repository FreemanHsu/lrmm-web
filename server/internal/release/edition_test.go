package release

import (
	"encoding/json"
	"lrmm/content"
	"lrmm/internal/store"
	"lrmm/internal/tuning"
	"os"
	"testing"
)

func TestSaveCompatibility(t *testing.T) {
	b, err := Compile()
	if err != nil {
		t.Fatal(err)
	}
	ix, err := b.index()
	if err != nil {
		t.Fatal(err)
	}
	good := store.Assets{Bag: []store.Item{{ID: "kept", Kind: 376, Qty: 1}}, Pets: []store.Pet{{ID: "pet", Place: "pocket", Level: 1, MaxHP: 50, MaxMP: 20, Kind: 5}}, Quests: map[int]int{401: 1}, Flags: map[int]int{2401: 1}, Skills: map[string]int{"heal": 1}}
	if err = ix.canRead(good); err != nil {
		t.Fatal(err)
	}
	if ix.drop(376, 100) || ix.drop(100005, 2) || !ix.drop(100005, 1) {
		t.Fatal("invalid drop limits")
	}
	// A target may list the icon but lack the timer, including on a
	// previously unclaimed world drop. It must not reset the lifetime.
	lens := store.Item{ID: "lens", Kind: store.Glasses, Qty: 1, WornMS: 200}
	pet := good.Pets[0]
	pet.Origin, pet.Sex, pet.Focus, pet.HP, pet.Gear = "合成", "雌", "运", 5, lens
	pet.Gear.Slot = -1
	timed := ix.timedGear
	for _, a := range []store.Assets{{Bag: []store.Item{lens}}, {Vault: []store.Item{lens}}, {Pets: []store.Pet{pet}}} {
		if err := ix.canRead(a); err != nil || !ix.drop(store.Glasses, 1) {
			t.Fatalf("valid lens rejected: %v", err)
		}
		ix.timedGear = nil
		if ix.canRead(a) == nil || ix.drop(store.Glasses, 1) {
			t.Fatal("accepted timed gear without a lifetime")
		}
		ix.timedGear = timed
	}
	for _, bad := range []store.Assets{
		{Pets: []store.Pet{{ID: "p", Place: "pocket", Slot: 20, Kind: 5, Level: 1, MaxHP: 50, MaxMP: 20}}},
		{Bag: []store.Item{{ID: "gear", Kind: 230, Qty: 1, Upgrade: 9}}, Vault: []store.Item{{ID: "gear", Kind: 230, Qty: 1, Upgrade: 9}}},
		{Pity: map[int]int{2: 15}}, {Pity: map[int]int{195: 123}}, {MixSkill: 11},
		{Pets: []store.Pet{{Kind: 5, Gear: store.Item{ID: "wrong", Kind: 376, Qty: 1, Slot: -1}}}},
		{Pets: []store.Pet{{Kind: 5, Gear: store.Item{Kind: 1330, Qty: 1, Slot: -1}}}},
		{Bag: []store.Item{{Kind: 376, Qty: 100}}}, {Vault: []store.Item{{Kind: 99999, Qty: 1}}}, {Gear: map[string]store.Item{"armor": {Kind: 376, Qty: 1}}},
		{Pets: []store.Pet{{Kind: 99999}}}, {Skills: map[string]int{"future": 1}}, {Quests: map[int]int{99999: 1}}, {Pity: map[int]int{99999: 2}},
	} {
		if ix.canRead(bad) == nil {
			t.Fatal("incompatible save accepted")
		}
	}
	legacy, err := os.ReadFile("../../content/v07.json")
	if err != nil {
		t.Fatal(err)
	}
	var old Build
	if err = json.Unmarshal(legacy, &old); err != nil {
		t.Fatal(err)
	}
	if old.ID != content.Base || old.Verify() != nil {
		t.Fatal("invalid baseline")
	}
	if prior, err := old.index(); err == nil {
		for _, a := range []store.Assets{{Quests: map[int]int{401: 2}}, {Bag: []store.Item{{Kind: 376, Qty: 1}}}, {Pets: []store.Pet{{Kind: 5}}}} {
			if prior.canRead(a) == nil {
				t.Fatal("old publication accepted new content")
			}
		}
	} else if err.Error() != "atlas mismatch" {
		t.Fatal(err)
	}
	delete(ix.items, 376)
	if ix.canRead(good) == nil {
		t.Fatal("discarded new item")
	}
	b.ID = "stale"
	if b.Verify() == nil {
		t.Fatal("tampered manifest")
	}
}
func TestUpgradeFromV07(t *testing.T) {
	r := Build{ID: content.Base}
	data := json.RawMessage(`{"manifest":"` + content.Base + `","values":{"experience":2,"gold":2,"drop_percent":100,"respawn_seconds":5,"market_percent":100,"mix_percent":100,"skill_percent":100,"quest_percent":100,"revive_gp":30}}`)
	v, err := r.UpgradeValues(data)
	if err != nil || v != tuning.Defaults() {
		t.Fatal(err, v)
	}
	if _, err = r.Decode(data); err == nil {
		t.Fatal("silent coercion")
	}
	if _, err = r.UpgradeValues(append(data, ' ')); err == nil {
		t.Fatal("malformed legacy data")
	}
	v = tuning.Presets(true)["test"]
	if _, err = r.Encode(v); err == nil {
		t.Fatal("production accepted test world rates")
	}
	r.TestWorld = true
	if _, err = r.Encode(v); err != nil {
		t.Fatal(err)
	}
}

func TestBountyUpgrade(t *testing.T) {
	b, err := Compile()
	if err != nil {
		t.Fatal(err)
	}
	ix, err := b.index()
	if err != nil {
		t.Fatal(err)
	}
	a := store.Assets{Quests: map[int]int{405: 2}, Flags: map[int]int{2405: 1, 3405: 1, 4405: 4}, Grants: map[string]bool{"quest:405": true}}
	if err := ix.canRead(a); err != nil {
		t.Fatal(err)
	}
	q := ix.quests[405]
	q.Kills++
	ix.quests[405] = q
	if ix.canRead(a) == nil {
		t.Fatal("changed quota would block the next transaction")
	}
}
