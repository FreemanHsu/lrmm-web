package session

import (
	"lrmm/internal/combat"
	"lrmm/internal/maps"
	"lrmm/internal/store"
	"testing"
)

func TestAdvancedAuto(t *testing.T) {
	l := lease{target: "mob"}
	l.assets.Pets = []store.Pet{{ID: "p", Kind: 2, Place: "team", HP: 1}}
	l.state.Ready = true
	r := Request{Mode: "auto", Other: "p", Target: "mob", Key: "pet_flame"}
	if l.checkPetAuto(r) != "INVALID_STATE" {
		t.Fatal("offline")
	}
	l.streams = map[chan Event]struct{}{make(chan Event): {}}
	if l.checkPetAuto(r) != "" {
		t.Fatal("explicit target")
	}
	for _, bad := range []Request{
		{Mode: "auto", Key: "fireball", Other: "p", Target: "mob"},
		{Mode: "auto", Key: "pet_flame", Other: "p", Target: "another"},
		{Mode: "auto", Key: "pet_flame", Other: "q", Target: "mob"},
		{Mode: "auto", Key: "pet_mend", Other: "p", Target: "mob"},
	} {
		if l.checkPetAuto(bad) == "" {
			t.Fatal(bad)
		}
	}
	r.Key = "pet_mend"
	r.Target = ""
	if l.checkPetAuto(r) != "" {
		t.Fatal("support")
	}
	l.target = ""
	if l.checkPetAuto(r) == "" {
		t.Fatal("idle")
	}
	l.target = "mob"
	l.resting = true
	if l.checkPetAuto(r) == "" {
		t.Fatal("rest")
	}
	l.resting = false
	l.assets.Pets[0].HP = 0
	if l.checkPetAuto(r) == "" {
		t.Fatal("dead pet")
	}
}

func TestAdvancedEffectivePetCast(t *testing.T) {
	l := lease{}
	l.actor = store.Character{ID: "hero", Level: 9, Map: "003", Stats: store.Stats{HP: 50, MP: 20}}
	l.assets.Pets = []store.Pet{{ID: "p", Kind: 2, Level: 150, Place: "team", HP: 200, MaxHP: 200, MP: 500, MaxMP: 500}}
	l.assets.Skills = map[string]int{"pet_mend": 1}
	ch := store.Change{Hero: l.actor, Assets: copyAssets(l.assets)}
	atlas, err := maps.Load()
	if err != nil {
		t.Fatal(err)
	}
	a := combat.New(atlas)
	r := Request{Other: "p", Key: "pet_mend"}
	if code := l.castSpell(a, &ch, r); code != "" {
		t.Fatal(code)
	}
	v := ch.Assets.Pets[0]
	if v.MP >= 500 || v.Level != 150 || v.MaxMP != 500 || v.HP != 200 || ch.Hero.Stats.MP != 20 {
		t.Fatal(v)
	}
	if l.castSpell(a, &ch, r) != "CAST_BUSY" || ch.Assets.Pets[0] != v {
		t.Fatal("double charge")
	}
}
