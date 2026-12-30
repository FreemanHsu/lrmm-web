package store

import (
	stdmaps "maps"
	"slices"
	"strconv"

	"lrmm/internal/growth"
	"lrmm/internal/maps"
	"lrmm/internal/story"
	"lrmm/internal/tuning"
)

// This settlement table is independent of the presentation and quest runner.
// It is deliberately small enough to audit one hand-in at a time. The older
// counter at a shared quest keeps its original validation and receipt format.
type storyRule struct {
	start, finish, extra     int
	previous, handoff, level int
	parcel, reward, xp       int
	take, show               []int
}

var storyRules = map[int]storyRule{
	2:   {start: 1001, finish: 9, previous: 1, take: []int{357}},
	3:   {start: 1002, finish: 11, handoff: 10, take: []int{358, 359, 360}},
	4:   {start: 1003, finish: 12, handoff: 11, reward: 361, take: []int{362}},
	5:   {start: 1004, finish: 13, handoff: 12, show: []int{363}},
	6:   {start: 1005, finish: 15, previous: 5, reward: 364, take: []int{361, 363, 365}},
	7:   {start: 1006, finish: 16, previous: 6, reward: 366, take: []int{367}},
	104: {start: 1015, finish: 3, extra: 1016, level: 6, show: []int{178}},
	105: {start: 1017, finish: 4, extra: 1018, level: 6, previous: 104, show: []int{179}},
	106: {start: 1019, finish: 5, extra: 1020, level: 6, previous: 105, show: []int{180}},
	109: {start: 1021, finish: 47, level: 20},
	132: {start: 268, finish: 269, xp: 600, take: []int{4410, 4410, 4410, 4410, 4410, 4410}},
	133: {start: 270, finish: 271, previous: 132, level: 30, xp: 20000, take: []int{4411, 4411}},
	138: {start: 291, finish: 292, reward: 4417, xp: 600},
	139: {start: 293, finish: 294, previous: 138, level: 15, xp: 8000, take: []int{4418, 4418, 4418, 4418, 4418, 4418, 4418, 4418, 4418, 4418}},
	140: {start: 295, finish: 296, previous: 139, level: 20, reward: 876, xp: 23000, take: []int{4421, 4421, 4421, 4421, 4421, 4421, 4421, 4421, 4421, 4421}},
	141: {start: 297, finish: 298, previous: 140, level: 25, handoff: 299, reward: 875, xp: 23000},
	142: {start: 300, previous: 141, level: 25, parcel: 4422, xp: 23000, take: []int{4422}},
	143: {start: 316, finish: 317, reward: 4435, xp: 600},
	144: {start: 318, finish: 319, previous: 143, level: 20, xp: 8100, take: []int{4436}},
	145: {start: 301, finish: 332, parcel: 4423, xp: 8000, take: []int{4423}},
}

func storyGrant(id int) string { return "quest:" + strconv.Itoa(id) }

// A character may walk between persisted checkpoints. The counter must
// still be reachable in the same zone and entry layer at the locked version.
func validStoryChange(saved Character, old Assets, c Change) bool {
	x := c.Story
	if x == nil {
		return ordinaryStoryChange(old, c)
	}
	h, a := c.Hero, c.Assets
	if !x.Confirmed || c.Pickup != "" || c.Kill != "" || len(c.Settlements)+len(c.Spawn)+len(c.PetWear) != 0 ||
		h.Map != saved.Map || h.EntryLayer != saved.EntryLayer || h.ContentVersion != saved.ContentVersion ||
		h.PositionRevision < saved.PositionRevision || h.PositionRevision == saved.PositionRevision && h.Cell != saved.Cell ||
		h.Head != saved.Head || h.Gold != saved.Gold || h.Type != saved.Type || saved.Stats.HP <= 0 {
		return false
	}
	m, ok := story.Find(h.Map, x.Site, old.Quests, old.Flags)
	rule, known := storyRules[m.ID]
	if !ok || !known || m.Mode == "look" || c.Reason != "quest_"+m.Mode || saved.Level < rule.level ||
		(m.ID == 132 || m.ID == 133) && saved.Type != 3 {
		return false
	}
	atlas, err := townTerrain()
	if err != nil || !atlas.Near(maps.Position{Map: h.Map, Cell: h.Cell, Layer: h.EntryLayer}, m.Cell) {
		return false
	}

	// Index old companions before consuming any of them, including on a
	// character that predates the recipe book.
	want := old
	want.ClonePetBook()
	want.RememberProgressRecipes()
	want.Bag = slices.Clone(old.Bag)
	want.Pets = slices.Clone(old.Pets)
	want.Flags = copyStoryMap(old.Flags)
	want.Grants = copyStoryMap(old.Grants)
	want.Quests = copyStoryMap(old.Quests)
	if !storyEffects(&want, m, rule, x, a, saved.Level) {
		return false
	}
	want.RememberRoster()
	want.RememberProgressRecipes()
	xp := 0
	if m.Mode == "finish" {
		xp = tuning.Scale(rule.xp, tuning.Current().QuestPercent)
	}
	if !storyExperience(&saved, &want, xp, x.HeroNext) {
		return false
	}
	return saved.Level == h.Level && saved.Experience == h.Experience && saved.Stats == h.Stats && sameStoryAssets(want, a)
}

func copyStoryMap[K comparable, V any](m map[K]V) map[K]V {
	if m == nil {
		return map[K]V{}
	}
	return stdmaps.Clone(m)
}

func sameStoryAssets(w, a Assets) bool {
	return w.Version == a.Version && w.Points == a.Points && w.Home == a.Home && w.Auto == a.Auto && w.Bank == a.Bank &&
		w.BoundGold == a.BoundGold && w.BoundBank == a.BoundBank && w.PetCursor == a.PetCursor && w.MixSkill == a.MixSkill &&
		slices.Equal(w.Bag, a.Bag) && slices.Equal(w.Vault, a.Vault) && slices.Equal(w.Pets, a.Pets) &&
		stdmaps.Equal(w.Quests, a.Quests) && stdmaps.Equal(w.Flags, a.Flags) && stdmaps.Equal(w.Grants, a.Grants) &&
		stdmaps.Equal(w.Gear, a.Gear) && stdmaps.Equal(w.Skills, a.Skills) && stdmaps.Equal(w.Pity, a.Pity) &&
		stdmaps.Equal(w.PetDex, a.PetDex) && stdmaps.Equal(w.RecipeDex, a.RecipeDex) && stdmaps.Equal(w.MixMiss, a.MixMiss) &&
		stdmaps.Equal(w.MixBound, a.MixBound) && stdmaps.Equal(w.MixXP, a.MixXP) && stdmaps.Equal(w.MaterialMiss, a.MaterialMiss) &&
		stdmaps.Equal(w.MedicineReady, a.MedicineReady)
}

func storyExperience(h *Character, a *Assets, xp int, next func(int) int) bool {
	if xp == 0 {
		return true
	}
	total, err := strconv.ParseUint(h.Experience, 10, 64)
	if err != nil || xp < 0 || next == nil || ^uint64(0)-total < uint64(xp) {
		return false
	}
	total += uint64(xp)
	h.Experience = strconv.FormatUint(total, 10)
	level := h.Level
	for h.Level < growth.MaxLevel {
		limit := next(h.Level)
		if limit <= 0 {
			return false
		}
		if total < uint64(limit) {
			break
		}
		h.Level++
	}
	if h.Level > level {
		h.Stats.HP, h.Stats.MP = 100+12*(h.Level-1), 50+5*(h.Level-1)
		a.Points += 3 * (h.Level - level)
	}
	return true
}
