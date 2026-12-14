//go:build v010sim

package pets

import (
	"math/rand/v2"
	"sync"
	"testing"
)

var ivSource struct {
	sync.Mutex
	r *rand.Rand
}

func drawIV() int {
	ivSource.Lock()
	defer ivSource.Unlock()
	if ivSource.r == nil {
		return randomIV()
	}
	return ivSource.r.IntN(17) - 8
}

// SeedSimulationIV is compiled only by the isolated simulation test build.
// Use once per sequential scenario, separate from the combat and core streams.
func SeedSimulationIV(t testing.TB, seed uint64) {
	t.Helper()
	if !testing.Testing() {
		panic("only available in tests")
	}
	ivSource.Lock()
	previous := ivSource.r
	ivSource.r = rand.New(rand.NewPCG(seed, 0x49565f76303130))
	ivSource.Unlock()
	t.Cleanup(func() { ivSource.Lock(); ivSource.r = previous; ivSource.Unlock() })
}
