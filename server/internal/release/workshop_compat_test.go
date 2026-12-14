package release

import (
	"lrmm/internal/economy"
	"lrmm/internal/store"
	"testing"
)

func TestWorkshopInputs(t *testing.T) {
	ordinary := map[int]bool{}
	for _, id := range []int{376, 5400, 5401, 5402, 5403, 5405, 5406, 5407, 5414, 5415, 5416} {
		ordinary[id] = true
	}
	if err := economy.ValidateWorkshopSources(ordinary); err != nil {
		t.Fatal(err)
	}
	delete(ordinary, 5407)
	if economy.ValidateWorkshopSources(ordinary) == nil {
		t.Fatal("accepted inaccessible workshop material")
	}
	b, err := Compile()
	if err != nil {
		t.Fatal(err)
	}
	ix, err := b.index()
	if err != nil {
		t.Fatal(err)
	}
	a := store.Assets{Pets: []store.Pet{{ID: "old", Kind: 5, Place: "pocket", Level: 200, MaxHP: 50, MaxMP: 20}}}
	if err := ix.canRead(a); err != nil {
		t.Fatal(err)
	}
	a.Pets[0].Level++
	if ix.canRead(a) == nil {
		t.Fatal("accepted pet above cap")
	}
}
