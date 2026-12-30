package quests

import (
	"fmt"
	"lrmm/internal/economy"
	"lrmm/internal/maps"
	"lrmm/internal/pets"
)

func Publication(a *maps.Atlas) ([]map[string]any, error) {
	known := map[int]bool{0: true}
	rows := []map[string]any{}
	for _, q := range allQuests {
		if q.id <= 0 || known[q.id] || !known[q.previous] || q.npc == "" || !a.Walkable(q.zone, q.cell) || q.item != 0 && economy.StackLimit(q.item) == 0 || q.core != 0 && pets.Name(q.core) == "" {
			return nil, fmt.Errorf("invalid quest %d", q.id)
		}
		known[q.id] = true
		needs := [][][2]int{}
		for _, s := range []stage{q.start, q.finish} {
			lines := [][2]int{}
			for _, m := range s.needs {
				if m.count < 1 || economy.StackLimit(m.kind) < 1 {
					return nil, fmt.Errorf("quest material %d", m.kind)
				}
				lines = append(lines, [2]int{m.kind, m.count})
			}
			needs = append(needs, lines)
		}
		rows = append(rows, map[string]any{"category": q.group(), "repeat": q.repeat, "title_reward": q.titleReward, "kill": q.kill, "kills": q.kills, "id": q.id, "title": q.title, "npc": q.npc, "map": q.zone, "cell": q.cell, "level": q.level, "boss": q.boss, "previous": q.previous,
			"requires": q.requires, "materials": needs, "xp": q.xp, "item": q.item, "core": q.core, "flags": [][]int{q.start.flags, q.finish.flags}, "consume": []bool{q.start.consume, q.finish.consume}, "dialog": q.dialog, "route": q.route})
	}
	return rows, nil
}
