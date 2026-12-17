package session

import "lrmm/internal/maps"

// Built once with the immutable atlas. A key is a direct ride from the
// departure station. Its values are destination stations served via that
// ride. Walking groups already travel with the existing map labels.
type transfers map[string][]string

func planTransfers(a *maps.Atlas) map[string]transfers {
	out := map[string]transfers{}
	for _, z := range a.Zones() {
		src := z["map"]
		if _, ok := a.Stop(src); !ok {
			continue
		}
		first := map[string]string{src: src}
		queue := []string{src}
		next := transfers{}
		for i := 0; i < len(queue); i++ {
			here := queue[i]
			for _, v := range a.Travel(here) {
				if _, seen := first[v.Map]; seen {
					continue
				}
				hop := first[here]
				if here == src {
					hop = v.Map
				}
				first[v.Map] = hop
				next[hop] = append(next[hop], v.Map)
				queue = append(queue, v.Map)
			}
		}
		out[src] = next
	}
	return out
}
