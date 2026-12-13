package combat

import (
	"lrmm/internal/store"
	"testing"
)

func TestSoloAndTeam(t *testing.T) {
	a, p := fixture(t)
	p.Target = a.mobs[0].ID
	for i, id := range []string{"one", "two", "three"} {
		p.Team = append(p.Team, Companion{Pet: store.Pet{ID: id, Slot: i, Level: 1, Kind: 2, HP: 1}, Cell: p.Hero.Cell})
	}
	p.Solo = "one"
	for i := 0; i < 200; i++ {
		hit := a.Step([]Player{p})
		if len(hit) > 0 && hit[0].PetHP["one"] == 0 && hit[0].Stop {
			if hit[0].HP != p.Hero.Stats.HP || hit[0].Dead || a.ready[p.Hero.ID] != 0 || a.ready["pet:two"] != 0 {
				t.Fatal("wrong solo victim")
			}
			break
		}
		if i == 199 {
			t.Fatal("expected pet to die")
		}
	}
	b, _ := fixture(t)
	p.Solo = ""
	b.Step([]Player{p})
	for _, id := range []string{p.Hero.ID, "pet:one", "pet:two", "pet:three"} {
		if b.ready[id] <= 0 {
			t.Fatal("swing missing", id)
		}
	}
}

func TestAggroStaysWithAttacker(t *testing.T) {
	a, p := fixture(t)
	pet := Companion{Pet: store.Pet{ID: "one", Level: 1, Kind: 2, HP: 99}, Cell: p.Hero.Cell}
	p.Team = []Companion{pet}
	p.Target = a.mobs[0].ID
	a.Step([]Player{p})
	p.Target, p.Solo = a.mobs[1].ID, "one"
	for range 24 {
		a.Step([]Player{p})
	}
	if a.mobs[0].victimPet != "" || a.mobs[1].victimPet != "one" {
		t.Fatal("different targets share victim")
	}
	p.Solo, p.Target = "", ""
	var owner, ally bool
	for range 120 {
		for _, o := range a.Step([]Player{p}) {
			owner = owner || o.HP < p.Hero.Stats.HP
			ally = ally || len(o.PetHP) > 0
		}
	}
	if !owner || !ally {
		t.Fatal("attack redirected after stop", owner, ally)
	}
	p.Team = nil
	a.Step([]Player{p})
	if a.mobs[1].victim != "" {
		t.Fatal("recalled attacker still targeted")
	}
}
