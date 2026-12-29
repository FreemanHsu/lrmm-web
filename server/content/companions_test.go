package content

import (
	"slices"
	"testing"
)

func TestCompanionRoutes(t *testing.T) {
	// Directed pairs from mix.tsv. A preview in the legacy index is not an
	// authorization to learn the reverse direction or spend gold on it.
	for _, r := range [][6]int{
		{194, 213, 29, 0, 0, 200},  // mix:20
		{208, 213, 69, 0, 0, 210},  // mix:572
		{69, 137, 77, 0, 0, 380},   // mix:772
		{219, 113, 222, 0, 0, 220}, // mix:2532
		{222, 137, 185, 0, 0, 270}, // mix:1840
		{207, 212, 302, 1, 0, 830}, // mix:6912
		{105, 277, 312, 0, 1, 870}, // mix:7632
		{270, 81, 315, 1, 1, 1150}, // mix:7968
		{208, 21, 269, 0, 0, 260},  // mix:5208
		{257, 216, 259, 0, 0, 300}, // mix:4308
	} {
		if !slices.Contains(Current.Recipes, r) || RecipeProduct([2]int{r[0], r[1]}) != r[2] {
			t.Fatal("missing reviewed direction", r)
		}
	}
	if RecipeProduct([2]int{197, 193}) != 137 || RecipeProduct([2]int{193, 197}) != 0 {
		t.Fatal("owl direction changed")
	}
	if RecipeProduct([2]int{21, 208}) != 0 || RecipeProduct([2]int{216, 257}) != 0 {
		t.Fatal("unreviewed reverse direction")
	}
	for _, want := range []Pet{
		{ID: 302, Name: "超级变异肥肥", Race: 0, Level: 78},
		{ID: 312, Name: "超级白虎", Race: 2, Level: 82},
		{ID: 315, Name: "超级斯凯波", Race: 5, Level: 105},
	} {
		if !slices.Contains(Current.Pets, want) {
			t.Fatal("missing fusion-only species", want)
		}
	}
}
