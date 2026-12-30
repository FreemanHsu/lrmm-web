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
var RecipeDirections, recipeProducts, recipePrices = func() (map[[2]int]string, map[[2]int]int, map[[2]int]int) {
	var b struct {
		ID      string
		Catalog struct{ Companions struct{ Recipes [][6]int } }
	}
	if json.Unmarshal(frozen, &b) != nil || b.ID != Base {
		panic("invalid base publication")
	}
	out := map[[2]int]string{}
	products, prices := map[[2]int]int{}, map[[2]int]int{}
	for _, r := range append(b.Catalog.Companions.Recipes, Current.Recipes...) {
		products[[2]int{r[0], r[1]}] = r[2]
		prices[[2]int{r[0], r[1]}] = r[5]
		out[[2]int{r[0], r[1]}] = fmt.Sprintf("%d+%d", r[0], r[1])
	}
	return out, products, prices
}()

// RecipeProduct returns zero for an unpublished direction.
func RecipeProduct(kinds [2]int) int { return recipeProducts[kinds] }

// RecipePrice is the base fee before scaling and any retry discount.
func RecipePrice(kinds [2]int) int { return recipePrices[kinds] }
