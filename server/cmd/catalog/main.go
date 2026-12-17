// Command catalog verifies the embedded content graph and prints a canonical
// publication. With an older artifact it reports only changed sections.
package main

import (
	"bytes"
	"encoding/json"
	"fmt"
	"lrmm/internal/release"
	"lrmm/internal/tuning"
	"os"
	"slices"
)

func main() {
	b, err := release.Compile()
	if err != nil {
		panic(err)
	}
	if len(os.Args) == 1 {
		data, err := json.MarshalIndent(b, "", "  ")
		if err != nil {
			panic(err)
		}
		fmt.Println(string(data))
		return
	}
	if len(os.Args) != 2 {
		panic("usage: catalog [prior.json]")
	}
	if os.Args[1] == "--simulate" {
		results := map[string]any{}
		for name, v := range tuning.Presets(true) {
			results[name] = map[string]any{"values": v, "preview": release.Preview(v), "isolated_only": v.CheckWorld(false) != nil}
		}
		if err = json.NewEncoder(os.Stdout).Encode(map[string]any{"manifest": b.ID, "presets": results}); err != nil {
			panic(err)
		}
		return
	}
	raw, err := os.ReadFile(os.Args[1])
	if err != nil {
		panic(err)
	}
	var prior release.Build
	if err = json.Unmarshal(raw, &prior); err != nil {
		panic(err)
	}
	if err = prior.Verify(); err != nil {
		panic(err)
	}
	var a, c map[string]json.RawMessage
	if json.Unmarshal(prior.Catalog, &a) != nil || json.Unmarshal(b.Catalog, &c) != nil {
		panic("invalid publication")
	}
	changed := []string{}
	for k, v := range c {
		var buf bytes.Buffer
		if json.Compact(&buf, a[k]) != nil || !bytes.Equal(buf.Bytes(), v) {
			changed = append(changed, k)
		}
		delete(a, k)
	}
	for k := range a {
		changed = append(changed, k)
	}
	slices.Sort(changed)
	json.NewEncoder(os.Stdout).Encode(map[string]any{"before": prior.Counts, "after": b.Counts, "from": prior.ID, "to": b.ID, "changed": changed})
}
