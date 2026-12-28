//go:build v010sim

package pets

import "testing"

func TestV010PetSeed(t *testing.T) {
	type traits struct {
		iv         int
		focus, sex string
	}
	sample := func() [64]traits {
		SeedSimulationIV(t, 41)
		var iv [64]traits
		for i := range iv {
			p := newborn(2, 0, 1, 0)
			iv[i] = traits{p.IV, p.Focus, p.Sex}
		}
		return iv
	}
	a, b := sample(), sample()
	if a != b || a == ([64]traits{}) {
		t.Fatal(a, b)
	}
}
