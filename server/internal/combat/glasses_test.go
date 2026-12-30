package combat

import (
	"lrmm/internal/store"
	"testing"
)

func TestGlassesSources(t *testing.T) {
	count := 0
	for _, s := range fieldSpawns() {
		n := 0
		for _, d := range s.drops {
			if d.kind != store.Glasses {
				continue
			}
			n++
			count++
			if s.zone != "015" || s.kind != 231 || d.percent != 5 {
				t.Fatal(s.zone, s.kind, d)
			}
		}
		if n > 1 || (s.zone == "015" && s.kind == 231 && n != 1) {
			t.Fatal(s.zone, s.kind, n)
		}
	}
	if count != 20 {
		t.Fatal("unexpected number of actual sources", count)
	}
	for _, rate := range []int{50, 100, 150} {
		hits := 0
		for i := range 10000 {
			hits += len(rollLoot([]drop{{store.Glasses, 5}}, Rates{DropPercent: rate}, func(_ int) int { return i }))
		}
		if hits != 5*rate {
			t.Fatal(rate, hits)
		}
	}
}

func TestGlassesAim(t *testing.T) {
	p := Companion{Pet: store.Pet{Kind: 53, Level: 15, Focus: "准"}}
	base := p.Attributes()
	before := ally(p)
	p.Gear = store.Item{Kind: store.Glasses, ID: "pair", Qty: 1, Slot: -1, WornMS: store.GlassesLifeMS - 50}
	want := base
	want.Aim += 7
	if got := p.Attributes(); got != want {
		t.Fatal(got, want)
	}
	// Choose a roll inside the gap where only the equipped pet hits.
	foe := attributes{dex: before.aim + 5}
	roll := func(n int) int { return min(n-1, 88) }
	if d, _ := strike(before, foe, roll); d != 0 {
		t.Fatal(d)
	}
	if d, _ := strike(ally(p), foe, roll); d < 1 {
		t.Fatal(d)
	}
}
