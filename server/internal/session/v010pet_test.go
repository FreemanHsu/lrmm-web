package session

import (
	"lrmm/internal/store"
	"testing"
)

func TestV010PetCandidateIsolation(t *testing.T) {
	source := store.Assets{Pets: []store.Pet{{Kind: 2, IV: -8, Place: "vault"}, {Kind: 85, IV: 7, Place: "pocket"}}, MixMiss: map[string]int{"2+85": 1}, MixBound: map[string]bool{"2+85": true}}
	next := copyAssets(source)
	if !next.PetDex[2] || !next.PetDex[85] || !next.RecipeDex["2+85"] {
		t.Fatal("legacy backfill")
	}
	next.Pets[0].IV = 1
	delete(next.MixMiss, "2+85")
	delete(next.MixBound, "2+85")
	if source.PetDex != nil || source.RecipeDex != nil || source.Pets[0].IV != -8 || !source.MixBound["2+85"] || source.MixMiss["2+85"] != 1 {
		t.Fatal("uncommitted candidate leaked")
	}
}
