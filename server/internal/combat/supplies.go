package combat

import "slices"

// Original drop groups identify eligible species, never probabilities.
// Keep this an allowlist of map/species pairs: the same model is also used
// for other regions, and original and supplemental encounters can coexist.
func supplyTier(k huntKey) int {
	switch k.zone {
	case "003":
		switch k.kind {
		case 1, 2, 5, 204, 206, 49, 85, 113, 149, 201, 243, 252:
			return 1
		}
	case "006":
		switch k.kind {
		case 213, 216, 248, 257, 195, 194, 249, 258, 208:
			return 2
		}
	case "017":
		switch k.kind {
		case 13, 53, 89, 157, 244, 253, 17, 93, 161, 189, 245:
			return 1
		}
	case "023":
		switch k.kind {
		case 21, 61, 97, 125, 153, 233, 246, 255:
			return 1
		case 25, 177, 193, 197, 198, 215, 247, 256:
			return 2
		}
	}
	return 0
}

// Extend the final encounters, including retained sites with no wild rule.
// Never mutate a shared template or reorder its existing rolls.
func fieldSupplies(s *spawn) {
	k := huntKey{s.zone, s.kind}
	var extra []drop
	switch supplyTier(k) {
	case 1:
		extra = []drop{{4367, 8}, {4375, 4}}
	case 2:
		extra = []drop{{4375, 4}, {4368, 8}, {4370, 5}}
	}
	switch k {
	case huntKey{"017", 244}:
		extra = append(extra, drop{5910, 5})
	case huntKey{"006", 248}:
		extra = append(extra, drop{5921, 5})
	case huntKey{"006", 257}, huntKey{"023", 125}:
		extra = append(extra, drop{8178, 3})
	case huntKey{"023", 153}:
		extra = append(extra, drop{170, 5})
	case huntKey{"017", 93}:
		extra = append(extra, drop{178, 25})
	case huntKey{"002", 29}:
		extra = append(extra, drop{180, 25})
	case huntKey{"006", 249}, huntKey{"006", 258}:
		extra = append(extra, drop{358, 20}, drop{359, 20}, drop{360, 20})
	case huntKey{"006", 194}:
		extra = append(extra, drop{362, 25})
	case huntKey{"002", 272}:
		extra = append(extra, drop{363, 20})
	case huntKey{"052", 259}:
		extra = append(extra, drop{365, 20})
	case huntKey{"050", 77}:
		extra = append(extra, drop{367, 20})
	case huntKey{"161", 254}:
		extra = append(extra, drop{4410, 30})
	case huntKey{"050", 327}:
		extra = append(extra, drop{4411, 20})
	case huntKey{"015", 497}:
		extra = append(extra, drop{4436, 20})
	}
	if len(extra) != 0 {
		s.drops = slices.Concat(s.drops, extra)
	}
}
