//go:build !v010sim

package pets

func drawIV() int { return randomIV() }

func drawTraits() [2]byte { return randomTraits() }
