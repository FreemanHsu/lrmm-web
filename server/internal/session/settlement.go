package session

import (
	"cmp"
	"fmt"
	"math"
	"slices"
	"strconv"
	"strings"

	"lrmm/internal/combat"
	"lrmm/internal/economy"
	"lrmm/internal/growth"
	"lrmm/internal/pets"
	"lrmm/internal/quests"
	"lrmm/internal/store"
)

type rotation struct{ Deaths, Items int }
type payout struct {
	materialRolls []int
	row           store.Settlement
	cell          [2]int
	notice        string
}

// Work on a copy. The caller advances cursors only when every participant
// and every drop commits, together with the matching arena clone.
func (s *Service) payouts(active []*lease, outcomes []combat.Outcome) (map[string][]payout, map[string]rotation) {
	names := map[string]string{}
	for _, l := range active {
		names[l.actor.ID] = l.actor.Name
	}
	next := map[string]rotation{}
	byActor := map[string][]payout{}
	for _, o := range outcomes {
		if o.Kill == "" || len(o.Eligible) == 0 {
			continue
		}
		roster := o.Eligible
		mode := o.Mode
		if mode == "" {
			mode = "round"
		}
		pos, ok := next[o.Party]
		if !ok && o.Party != "" {
			pos = s.rotations[o.Party]
		}
		shares := growth.SplitParty(o.XP, o.Gold, len(roster), pos.Deaths)
		drops := make(map[string][]int)
		var notice strings.Builder
		for _, kind := range o.Items {
			gear, rare := economy.DropPolicy(kind)
			index := pos.Items % len(roster)
			if rare || (gear && mode == "random") {
				index = s.roll(len(roster))
			} else {
				pos.Items++
			}
			owner := roster[index]
			drops[owner] = append(drops[owner], kind)
			if rare || len(roster) > 1 {
				fmt.Fprintf(&notice, " · %s分给%s", dropName(kind), names[owner])
			}
		}
		for i, id := range roster {
			row := store.Settlement{Kill: o.Kill, Killer: o.ID, Team: o.Party, Mode: mode, Version: o.PartyVersion, Members: roster,
				Kind: o.Kind, BaseXP: o.XP, BaseGP: o.Gold, Cursor: pos.Deaths, HeroXP: shares[i].XP, GP: shares[i].GP, HeroNext: combat.NextXP}
			for _, kind := range append(drops[id], o.Personal[id]...) {
				row.Drops = append(row.Drops, store.Drop{Kind: kind, Cell: o.Cell})
			}
			byActor[id] = append(byActor[id], payout{materialRolls: o.MaterialRolls, cell: o.Cell, row: row, notice: notice.String()})
		}
		if o.Party != "" {
			pos.Deaths++
			next[o.Party] = pos
		}
	}
	return byActor, next
}

func divideXP(a *store.Assets, solo string, row *store.Settlement, members ...string) string {
	var changes strings.Builder
	var eligible []*store.Pet
	for i, p := range a.Pets {
		if p.Place == "team" && p.HP > 0 && p.Level < growth.MaxLevel && (solo == "" || p.ID == solo || slices.Contains(members, p.ID)) {
			eligible = append(eligible, &a.Pets[i])
		}
	}
	slices.SortFunc(eligible, func(a, b *store.Pet) int { return cmp.Compare(a.Slot, b.Slot) })
	hero, shares := growth.KillXP(row.Kind, row.HeroXP, len(eligible), row.PetCursor)
	row.PetXP = map[string]int{}
	for i, p := range eligible {
		row.PetXP[p.ID] = shares[i]
		before, hp, mp := p.Level, p.MaxHP, p.MaxMP
		pets.Gain(p, shares[i])
		if p.Level > before {
			fmt.Fprintf(&changes, " · 宠%d %s Lv.%d→%d，HP +%d MP +%d，已回满", p.Slot+1, pets.Name(p.Kind), before, p.Level, p.MaxHP-hp, p.MaxMP-mp)
			if p.Level/combat.InnateRankLevels > before/combat.InnateRankLevels && before < 6*combat.InnateRankLevels {
				changes.WriteString("，天赋升阶")
			}
		}
	}
	row.HeroXP = hero
	return changes.String()
}

func (s *Service) applyShare(ch *store.Change, solo string, award payout, members ...string) {
	r := award.row
	quests.Credit(&ch.Assets, ch.Hero.Map, r.Kind)
	r.PetCursor = ch.Assets.PetCursor
	pool := r.HeroXP
	levels := divideXP(&ch.Assets, solo, &r, members...)
	var trained int
	for _, n := range r.PetXP {
		trained += n
	}
	if pool > r.HeroXP {
		ch.Assets.PetCursor = (r.PetCursor + 1) % 6
	}
	prior, _ := strconv.ParseUint(ch.Hero.Experience, 10, 64)
	earned := int(min(uint64(r.HeroXP), math.MaxUint64-prior))
	r.ForfeitXP = r.HeroXP - earned
	ch.Assets.Points += combat.Gain(&ch.Hero, earned)
	if !cash(&ch.Hero, r.GP) {
		r.ForfeitGP = r.GP
	}
	if pets.Roll(&ch.Assets, r.Kind, s.roll) {
		r.Drops = append(r.Drops, store.Drop{Kind: coreBase + r.Kind, Cell: award.cell})
	}
	ordinary := len(r.Drops)
	materialGuarantee(&ch.Assets, award, &r)
	pending := r.Drops
	r.Drops = nil
	for i, d := range pending {
		if !needsMaterial(ch.Assets, d.Kind) {
			continue
		}
		protected := ch.Now + 30000
		if i >= ordinary || d.Kind > coreBase || combat.PersonalMaterial(d.Kind) {
			protected = ch.Now + 120000
		}
		r.Drops = append(r.Drops, store.Drop{ID: instance(), Kind: d.Kind, Qty: 1, Owner: ch.Hero.ID, Map: ch.Hero.Map,
			Cell: d.Cell, Protected: protected, Expires: ch.Now + 120000})
	}
	ch.Settlements = append(ch.Settlements, r)
	ch.Op.Result += fmt.Sprintf(" · 获得 %d 经验，宠物合计 %d，%d GP", earned, trained, r.GP-r.ForfeitGP)
	if extra := trained - (pool - r.HeroXP); extra > 0 {
		ch.Op.Result += fmt.Sprintf("（含练宠 %d）", extra)
	}
	ch.Op.Result += levels
	if r.ForfeitXP > 0 {
		ch.Op.Result += fmt.Sprintf("（经验已达上限，%d 未计入）", r.ForfeitXP)
	}
	if r.ForfeitGP > 0 {
		ch.Op.Result += "（余额已达上限）"
	}
	ch.Op.Result += award.notice
}
