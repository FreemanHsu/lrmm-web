package content

import (
	_ "embed"
	"encoding/json"
	"fmt"
)

//go:embed v07.json
var frozen []byte

// RecipeDirections includes only the published base recipes and the reviewed
// extension. Trade settlement and pet actions must teach the same directions.
var RecipeDirections, recipeProducts = func() (map[[2]int]string, map[[2]int]int) {
	var b struct {
		ID      string
		Catalog struct{ Companions struct{ Recipes [][6]int } }
	}
	if json.Unmarshal(frozen, &b) != nil || b.ID != Base {
		panic("invalid base publication")
	}
	out := map[[2]int]string{}
	products := map[[2]int]int{}
	for _, r := range append(b.Catalog.Companions.Recipes, Current.Recipes...) {
		products[[2]int{r[0], r[1]}] = r[2]
		out[[2]int{r[0], r[1]}] = fmt.Sprintf("%d+%d", r[0], r[1])
	}
	return out, products
}()

// RecipeProduct returns zero for an unpublished direction.
func RecipeProduct(kinds [2]int) int { return recipeProducts[kinds] }
