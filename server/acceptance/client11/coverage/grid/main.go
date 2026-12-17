// Export the real site handler's movement bytes through memory only. No listeners.
package main

import (
	"encoding/json"
	"fmt"
	"lrmm/internal/httpapi"
	"lrmm/internal/maps"
	"net/http/httptest"
	"os"
)

func main() {
	s, err := httpapi.Assets("../web")
	if err != nil {
		panic(err)
	}
	defer s.Close()
	atlas, err := maps.Load()
	if err != nil {
		panic(err)
	}
	grids := map[string][]byte{}
	for _, row := range atlas.Zones() {
		key := row["map"]
		name := fmt.Sprintf("/maps/%s/movement.bin", key)
		out := httptest.NewRecorder()
		s.ServeHTTP(out, httptest.NewRequest("GET", name, nil))
		if out.Code != 200 || out.Body.Len() != 65536 || out.Header().Get("Cache-Control") != "no-store" {
			panic(key)
		}
		grids[name] = out.Body.Bytes()
	}
	if err = json.NewEncoder(os.Stdout).Encode(grids); err != nil {
		panic(err)
	}
}
