// Package pets applies the local pets-v3 companion rules to an owner's assets.
package pets

import (
	"crypto/rand"
	"encoding/hex"
	"fmt"
	"lrmm/internal/tuning"
	stdmaps "maps"
	"slices"
	"strconv"

	"lrmm/internal/combat"
	"lrmm/internal/economy"
	"lrmm/internal/growth"
	"lrmm/internal/maps"
	"lrmm/internal/store"
)

const (
	RulesVersion = "pets-v3"

	pocketSize = 20
)

type definition struct {
	name        string
	race, level int
	enabled     bool
}

func Name(kind int) string {
	if d, ok := species[kind]; ok {
		return d.name
	}
	return "宠物 " + strconv.Itoa(kind)
}
func Race(kind int) int { return species[kind].race }
func GearBonus(p store.Pet) int {
	if p.Gear.Kind == 1330 {
		return 3
	}
	return 0
}

// CoreOdds reports per-thousand odds and a personal hard pity count.
// The legacy rare species now has a finite personal guarantee.
func CoreOdds(kind int) (int, int) {
	if bossCores[kind] {
		return 15, 45
	}
	switch kind {
	case 1:
		return 160, 25
	case 2, 85, 149, 201, 252:
		return 80, 15
	case 193, 197, 216, 101:
		return 40, 25
	case 195:
		return 5, 100
	}
	if !newCores[kind] {
		return 0, 0
	}
	switch l := species[kind].level; {
	case l <= 20:
		return 40, 25
	case l <= 50:
		return 35, 30
	case l <= 100:
		return 30, 35
	case l <= 150:
		return 25, 40
	default:
		return 20, 50
	}
}

// Roll is called once per credited kill, before the ground drop exists.
// Counters track consecutive misses by owner and species, independent of pickup.
func Roll(a *store.Assets, kind int, roll func(int) int) bool {
	perThousand, guarantee := CoreOdds(kind)
	if perThousand == 0 {
		return false
	}
	perThousand = min(1000, tuning.Scale(perThousand, tuning.Current().CorePercent))
	if guarantee == 0 {
		return roll(1000) < perThousand
	}
	if a.Pity == nil {
		a.Pity = map[int]int{}
	}
	if a.Pity[kind]+1 >= guarantee || roll(1000) < perThousand {
		delete(a.Pity, kind)
		return true
	}
	a.Pity[kind]++
	return false
}

func maxHP(level int) int { return 44 + 6*level }
func maxMP(level int) int { return 18 + 2*level }

// Effective projects a copy. Never save this copy as the owner's durable pet.
func Effective(p store.Pet, owner int) store.Pet {
	p.Level = growth.EffectiveLevel(owner, p.Level)
	hp, mp := limits(p.Kind, p.Level, p.IV)
	hp, mp = min(p.MaxHP, hp), min(p.MaxMP, mp)
	p.HP = growth.Project(p.HP, p.MaxHP, hp)
	p.MP = growth.Project(p.MP, p.MaxMP, mp)
	p.MaxHP, p.MaxMP = hp, mp
	return p
}

func create(kind, slot, level, bonus int) store.Pet {
	var id [16]byte
	rand.Read(id[:])
	p := store.Pet{ID: hex.EncodeToString(id[:]), Kind: kind, Place: "pocket", Slot: slot, Level: level, Bonus: bonus, MaxHP: maxHP(level), MaxMP: maxMP(level)}
	p.HP, p.MP = p.MaxHP, p.MaxMP
	return p
}

// Pickup preserves the pre-individual entry point for pinned synthetic
// character builders. Live drops and quest rewards use PickupCore.
func Pickup(a *store.Assets, kind int) bool {
	if !PickupCore(a, kind) {
		return false
	}
	p := &a.Pets[len(a.Pets)-1]
	p.Origin, p.Focus, p.Sex, p.Petrified = "", "", "", false
	p.HP, p.MP = 0, 0
	return true
}

// PickupCore places a petrified core into the first empty pocket slot.
func PickupCore(a *store.Assets, kind int) bool {
	if !species[kind].enabled {
		return false
	}
	var used [pocketSize]bool
	for _, p := range a.Pets {
		if p.Place == "pocket" {
			if p.Slot < 0 || p.Slot >= len(used) || used[p.Slot] {
				return false
			}
			used[p.Slot] = true
		}
	}
	for slot, taken := range used {
		if taken {
			continue
		}
		p := newborn(kind, slot, species[kind].level, 0)
		p.Origin, p.Petrified = "核心", true
		a.Pets = append(a.Pets, p)
		Discover(a)
		return true
	}
	return false
}

// Natural level-ups refill living team members. A progress-only award,
// projection, trade or roster move never grants free recovery.
func Gain(p *store.Pet, xp int) {
	if p.Place != "team" || !p.Alive() {
		return
	}
	old := p.Level
	p.Level, p.XP = growth.Advance(old, p.XP, xp, combat.NextXP)
	if p.Level != old {
		hp, mp := limits(p.Kind, p.Level, p.IV)
		prevHP, prevMP := limits(p.Kind, old, p.IV)
		hp, mp = hp-prevHP, mp-prevMP
		p.MaxHP += hp
		p.MaxMP += mp
		p.HP, p.MP = p.MaxHP, p.MaxMP
	}
}

// MixTerms carries the confirmed price and, for mixing, the probability.
// A paid revival always needs the displayed GP amount.
type MixTerms struct {
	Price  string
	RateBP int
}

type Command struct {
	Terms                 *MixTerms
	Action, Target, Other string
	Service               string // Selected town NPC, resolved by the lease.
	Book                  string
	Slot                  int
	Confirm               bool
}

// Rick's original menu grants healing only. A shared sprite or an adjacent
// service must not authorize a book or the consumption of two pets.
func AllowsAssistant(n maps.TownNPC, action string) bool {
	return n.Allows("pet") && (action == "pet_revive" || n.ID != 42 && (action == "pet_mix" || action == "pet_read"))
}

func nearAssistant(atlas *maps.Atlas, c store.Character, target string) bool {
	if target == "" {
		return economy.NearPetService(atlas, c)
	}
	n, ok := maps.Town(target)
	return ok && n.Allows("pet") && economy.NearTown(atlas, c, n)
}

func Apply(atlas *maps.Atlas, ch *store.Change, cmd Command, roll func(int) int) string {
	next := *ch
	next.Assets.ClonePetBook()
	Discover(&next.Assets)
	next.Assets.Pets = slices.Clone(ch.Assets.Pets)
	next.Assets.Bag = slices.Clone(ch.Assets.Bag)
	next.Assets.Grants = stdmaps.Clone(ch.Assets.Grants)
	next.Assets.MedicineReady = stdmaps.Clone(ch.Assets.MedicineReady)
	if code := apply(atlas, &next, cmd, roll); code != "" {
		return code
	}
	*ch = next
	return ""
}

func apply(atlas *maps.Atlas, ch *store.Change, cmd Command, roll func(int) int) string {
	a := &ch.Assets
	if cmd.Service != "" && (cmd.Action == "pet_mix" || cmd.Action == "pet_read" || cmd.Action == "pet_revive") {
		if n, ok := maps.Town(cmd.Service); !ok || !AllowsAssistant(n, cmd.Action) {
			return "INVALID_TARGET"
		}
	}
	if cmd.Action == "pet_read" {
		return readPage(atlas, ch, cmd)
	}
	if cmd.Action == "pet_grant" {
		if a.Grants["pet"] {
			return "ALREADY_CLAIMED"
		}
		if cmd.Target != "2" && cmd.Target != "85" {
			return "INVALID_TARGET"
		}
		kind, _ := strconv.Atoi(cmd.Target)
		if !PickupCore(a, kind) {
			return "POCKET_FULL"
		}
		p := &a.Pets[len(a.Pets)-1]
		p.Bound = true
		p.Origin, p.Petrified = "初宠", false
		p.HP, p.MP = p.MaxHP, p.MaxMP
		if a.Grants == nil {
			a.Grants = map[string]bool{}
		}
		a.Grants["pet"] = true
		ch.Op.Result = "已领取" + Name(kind)
		return ""
	}
	i := slices.IndexFunc(a.Pets, func(p store.Pet) bool { return p.ID == cmd.Target })
	if i < 0 {
		return "INVALID_TARGET"
	}
	p := &a.Pets[i]
	switch cmd.Action {
	case "pet_protect", "pet_unprotect":
		if cmd.Action == "pet_unprotect" && !cmd.Confirm {
			return "CONFIRM_UNPROTECT"
		}
		ch.ProtectionTarget = p.ID
		p.Protected = cmd.Action == "pet_protect"
		if p.Protected {
			ch.Op.Result = "已保护" + Name(p.Kind)
		} else {
			ch.Op.Result = Name(p.Kind) + "已解除保护"
		}
		return ""
	case "pet_team", "pet_vault", "pet_pocket":
		return move(ch, p, cmd, economy.NearVaultAt(atlas, ch.Hero, cmd.Service))
	case "pet_mix":
		return mix(ch, i, cmd, nearAssistant(atlas, ch.Hero, cmd.Service), roll)
	}
	if p.Place == "vault" {
		return "PET_STORED"
	}
	name := Name(p.Kind)
	switch cmd.Action {
	case "pet_revive", "pet_scroll":
		if p.Alive() {
			return "PET_ALIVE"
		}
		if cmd.Action == "pet_revive" {
			if !nearAssistant(atlas, ch.Hero, cmd.Service) {
				return "TOO_FAR"
			}
			fee := tuning.Current().ReviveGP
			if cmd.Terms == nil || cmd.Terms.Price != strconv.Itoa(fee) {
				return "PRICE_CHANGED"
			}
			bound, code := economy.Spend(ch, fee)
			if code != "" {
				return code
			}
			p.Bound = p.Bound || bound
			ch.Op.Result = fmt.Sprintf("复活%s，-%d GP", name, fee)
		} else {
			if cmd.Other != "" && (p.Place != "pocket" || !p.Petrified) {
				return "NOT_PETRIFIED"
			}
			scroll, ok := economy.TakeRevivalScroll(a, cmd.Other)
			if !ok {
				return "NO_ITEM"
			}
			ch.ScrollTarget = p.ID
			p.Bound = p.Bound || scroll.Bound
			ch.Op.Result = "使用卷轴复活" + name
			if scroll.Kind == 8115 {
				ch.Op.Result = "使用宠物复活卷轴解除" + name + "的石化"
			}
		}
		p.Petrified = false
		p.HP, p.MP = p.MaxHP, p.MaxMP
	case "pet_hp", "pet_mp":
		if !p.Alive() {
			return "PET_DEAD"
		}
		if cmd.Other != "" && p.Place != "team" {
			return "PET_NOT_TEAM"
		}
		e := Effective(*p, ch.Hero.Level)
		kind, value, limit, label, stat := 8344, e.HP, e.MaxHP, "HP", "hp"
		stored, maximum := &p.HP, p.MaxHP
		if cmd.Action == "pet_mp" {
			kind, value, limit, label, stat = 8345, e.MP, e.MaxMP, "MP", "mp"
			stored, maximum = &p.MP, p.MaxMP
		}
		var n int
		if cmd.Other != "" {
			var code string
			n, code = economy.ConsumeMedicine(ch, cmd.Other, stat, value, limit, cmd.Confirm)
			if code != "" {
				return code
			}
		} else {
			if value >= limit {
				return "ALREADY_FULL"
			}
			if _, ok := economy.TakeOne(a, kind); !ok {
				return "NO_ITEM"
			}
			n = min(economy.RestoreAmount(kind), limit-value)
		}
		*stored = growth.Restore(*stored, maximum, limit, value+n)
		ch.Op.Result = fmt.Sprintf("%s恢复 %d %s", name, n, label)
	case "pet_glasses":
		if !p.Alive() {
			return "PET_DEAD"
		}
		if p.Gear.ID != "" {
			return "PET_EQUIPPED"
		}
		if p.Place != "pocket" || !p.CanWear(store.Glasses) {
			return "NO_GLASSES_SLOT"
		}
		gear, ok := economy.TakeSingle(a, store.Glasses, cmd.Other)
		if !ok {
			return "NO_ITEM"
		}
		p.Gear = gear
		ch.Op.Result = name + "已穿戴" + economy.Name(gear.Kind)
	case "pet_equip":
		if p.Petrified {
			return "PET_DEAD"
		}
		if p.Gear.ID != "" {
			return "PET_EQUIPPED"
		}
		gear, ok := economy.TakeOne(a, 1330)
		if !ok {
			return "NO_ITEM"
		}
		p.Gear = gear
		ch.Op.Result = name + "已穿戴" + economy.Name(gear.Kind)
	case "pet_unequip":
		if p.Gear.ID == "" {
			return "INVALID_TARGET"
		}
		if !economy.ReturnSingle(a, p.Gear) {
			return "FULL"
		}
		ch.Op.Result = name + "已卸下" + economy.Name(p.Gear.Kind)
		p.Gear = store.Item{}
	default:
		return "INVALID_ACTION"
	}
	return ""
}

func move(ch *store.Change, p *store.Pet, cmd Command, near bool) string {
	place, label, capacity := "pocket", "口袋", pocketSize
	switch cmd.Action {
	case "pet_team":
		place, label, capacity = "team", "出战位", 3
	case "pet_vault":
		place, label, capacity = "vault", "宠物仓库", 80
	}
	if (place == "vault" || p.Place == "vault") && !near {
		return "TOO_FAR"
	}
	if cmd.Slot < 0 || cmd.Slot >= capacity || (place == p.Place && cmd.Slot == p.Slot) {
		return "INVALID_SLOT"
	}
	if place == "team" && !p.Alive() {
		return "PET_DEAD"
	}
	for i := range ch.Assets.Pets {
		other := &ch.Assets.Pets[i]
		if other.Place == place && other.Slot == cmd.Slot {
			if p.Place == "team" && !other.Alive() {
				return "PET_DEAD"
			}
			other.Place, other.Slot = p.Place, p.Slot
			break
		}
	}
	p.Place, p.Slot = place, cmd.Slot
	ch.Op.Result = fmt.Sprintf("%s已移至%s %d", Name(p.Kind), label, p.Slot+1)
	return ""
}
