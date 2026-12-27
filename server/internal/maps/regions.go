package maps

import "slices"

// Regions are map authoring rectangles, distinct from entry layers. A
// rectangle can contain blocked cells or lie outside the released component.
func (a *Atlas) Regions(zone string, layer int) [][4]int {
	if z := a.zones[zone]; z != nil {
		return slices.Clone(z.Layers[layer])
	}
	return nil
}
