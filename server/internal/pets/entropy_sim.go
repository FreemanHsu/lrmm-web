//go:build v010sim

package pets

import (
	"math/rand/v2"
	"sync"
	"testing"
)

var ivSource struct {
	sync.Mutex
	r, traits *rand.Rand
}

func drawIV() int {
	ivSource.Lock()
	defer ivSource.Unlock()
	if ivSource.r == nil {
		return randomIV()
	}
	return ivSource.r.IntN(17) - 8
}

func drawTraits() [2]byte {
	ivSource.Lock()
	defer ivSource.Unlock()
	if ivSource.traits == nil {
		return randomTraits()
	}
	r := ivSource.traits
	return [2]byte{byte(r.IntN(4)), byte(r.IntN(2))}
}

// SeedSimulationIV is compiled only by the isolated simulation test build.
// Use once per sequential scenario, separate from the combat and core streams.
func SeedSimulationIV(t testing.TB, seed uint64) {
	t.Helper()
	if !testing.Testing() {
		panic("only available in tests")
	}
	ivSource.Lock()
	previous, traits := ivSource.r, ivSource.traits
	ivSource.traits = rand.New(rand.NewPCG(seed, 0x545241495453))
	ivSource.r = rand.New(rand.NewPCG(seed, 0x49565f76303130))
	ivSource.Unlock()
	t.Cleanup(func() { ivSource.Lock(); ivSource.r, ivSource.traits = previous, traits; ivSource.Unlock() })
}
