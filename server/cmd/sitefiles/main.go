// Print only validated remake assets. Development sources, raw artwork,
// operator state and the legacy gateway never enter the candidate archive.
package main

import (
	"fmt"
	"lrmm/internal/httpapi"
)

func main() {
	site, err := httpapi.Assets("../web")
	if err != nil {
		panic(err)
	}
	defer site.Close()
	for _, f := range site.Files() {
		fmt.Println("web/" + f)
	}
}
