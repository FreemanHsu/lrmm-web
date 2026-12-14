//go:build v010sim

package pets

import "testing"

func TestV010PetSeed(t *testing.T) {
	sample := func() [64]int {
		SeedSimulationIV(t, 41)
		var iv [64]int
		for i := range iv {
			iv[i] = newborn(2, 0, 1, 0).IV
		}
		return iv
	}
	a, b := sample(), sample()
	if a != b || a == ([64]int{}) {
		t.Fatal(a, b)
	}
}
