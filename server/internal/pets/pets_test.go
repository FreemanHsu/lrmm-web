package pets

import (
	"encoding/json"
	"math"
	"slices"
	"strings"
	"testing"

	"lrmm/internal/economy"
	"lrmm/internal/maps"
	"lrmm/internal/store"
)

type fixture struct {
	*testing.T
	*maps.Atlas
	store.Change
}

func setup(t *testing.T) *fixture {
	t.Helper()
	a, err := maps.Load()
	if err != nil {
		t.Fatal(err)
	}
	return &fixture{t, a, store.Change{Hero: store.Character{Map: "057", Cell: [2]int{91, 110}, EntryLayer: 254, Level: 1, Gold: "1000"}}}
}

func (f *fixture) check(cmd Command, want string, dice ...int) {
	f.Helper()
	before, _ := json.Marshal(f.Change)
	rolls := 0
	code := Apply(f.Atlas, &f.Change, cmd, func(bound int) int {
		if bound != 10000 || rolls >= len(dice) {
			f.Fatal("unexpected roll")
		}
		rolls++
		return dice[rolls-1]
	})
	after, _ := json.Marshal(f.Change)
	if code != want || rolls != len(dice) || (want != "" && string(before) != string(after)) || (want == "" && f.Op.Result == "") {
		f.Fatalf("%+v got %q want %q, %s -> %s", cmd, code, want, before, after)
	}
}

func TestCoreRoll(t *testing.T) {
	for _, tc := range []struct{ kind, rate, guarantee int }{{2, 80, 15}, {85, 80, 15}, {149, 80, 15}, {201, 80, 15}, {252, 80, 15}, {193, 40, 25}, {197, 40, 25}, {216, 40, 25}, {101, 40, 25}, {195, 5, 100}} {
		hits := 0
		for n := range 1000 {
			if Roll(&store.Assets{}, tc.kind, func(bound int) int {
				if bound != 1000 {
					t.Fatal(bound)
				}
				return n
			}) {
				hits++
			}
		}
		if hits != tc.rate {
			t.Fatal(tc, hits)
		}
		a := store.Assets{Pity: map[int]int{999: 7}}
		miss := func(int) int { return 999 }
		for range max(tc.guarantee-1, 1) {
			if Roll(&a, tc.kind, miss) {
				t.Fatal("early guarantee", tc)
			}
		}
		data, _ := json.Marshal(a)
		var restored store.Assets
		if err := json.Unmarshal(data, &restored); err != nil {
			t.Fatal(err)
		}
		if tc.guarantee == 0 {
			for range 1000 {
				if Roll(&restored, tc.kind, miss) {
					t.Fatal("rare guarantee")
				}
			}
		} else {
			if !Roll(&restored, tc.kind, nil) || restored.Pity[tc.kind] != 0 || Roll(&restored, tc.kind, miss) || !Roll(&restored, tc.kind, func(int) int { return 0 }) {
				t.Fatal("reset", tc)
			}
		}
		if restored.Pity[999] != 7 || len(restored.Pity) != 1 {
			t.Fatal(restored)
		}
	}
	if Roll(&store.Assets{}, 99998, nil) {
		t.Fatal("unsupported species")
	}
}

func TestPickupAndGrant(t *testing.T) {
	f := setup(t)
	a := &f.Assets
	f.check(Command{Action: "pet_grant", Target: "101"}, "INVALID_TARGET")
	if PickupCore(a, 99999) || PickupCore(a, 99998) {
		t.Fatal("unpublished")
	}
	seen := map[string]bool{}
	for i := range 20 {
		if !PickupCore(a, 101) {
			t.Fatal(i)
		}
		p := a.Pets[i]
		if !p.Petrified || p.HP != p.MaxHP || p.MP != p.MaxMP || p.Level != 18 || p.Place != "pocket" || p.Slot != i || p.ID == "" || seen[p.ID] {
			t.Fatal(p)
		}
		seen[p.ID] = true
	}
	if PickupCore(a, 2) {
		t.Fatal("over capacity")
	}
	f.check(Command{Action: "pet_grant", Target: "2"}, "POCKET_FULL")
	f.Hero.Cell = [2]int{73, 84}
	f.check(Command{Action: "pet_vault", Target: a.Pets[7].ID, Slot: 79}, "")
	f.check(Command{Action: "pet_grant", Target: "85"}, "")
	f.check(Command{Action: "pet_grant", Target: "2"}, "ALREADY_CLAIMED")
	p := a.Pets[20]
	if p.Kind != 85 || p.Slot != 7 || p.Level != 3 || p.HP != p.MaxHP || p.MP != p.MaxMP || !a.Grants["pet"] || Name(p.Kind) != "蹦蹦兔" || Race(p.Kind) != 2 {
		t.Fatal(p)
	}
}

func revive(id string) Command {
	return Command{Action: "pet_revive", Target: id, Terms: &MixTerms{Price: "30"}}
}

func TestSwapRevive(t *testing.T) {
	f := setup(t)
	a := &f.Assets
	f.check(Command{Action: "pet_grant", Target: "2"}, "")
	PickupCore(a, 197)
	first, second := a.Pets[0].ID, a.Pets[1].ID
	f.check(Command{Action: "pet_team", Target: first, Slot: 3}, "INVALID_SLOT")
	f.check(Command{Action: "pet_team", Target: first, Slot: 2}, "")
	f.check(Command{Action: "pet_team", Target: second, Slot: 2}, "PET_DEAD")
	f.check(Command{Action: "pet_pocket", Target: first, Slot: 1}, "PET_DEAD")
	f.check(Command{Action: "pet_hp", Target: second}, "PET_DEAD")
	f.check(Command{Action: "pet_revive", Target: second}, "PRICE_CHANGED")
	f.Hero.Gold = "29"
	f.check(revive(second), "INSUFFICIENT_GOLD")
	f.Hero.Gold = "30"
	f.check(revive(second), "")
	f.check(revive(second), "PET_ALIVE")
	f.check(Command{Action: "pet_team", Target: second, Slot: 2}, "")
	x, y := a.Pets[0], a.Pets[1]
	if x.Place != "pocket" || x.Slot != 1 || x.ID != first || y.Place != "team" || y.Slot != 2 || y.ID != second || f.Hero.Gold != "0" || y.HP != y.MaxHP || y.MP != y.MaxMP {
		t.Fatal(f.Change)
	}
	f.Hero.Cell = [2]int{73, 84}
	f.check(Command{Action: "pet_vault", Target: second, Slot: 79}, "")
	f.check(Command{Action: "pet_mp", Target: second}, "PET_STORED")
	f.Hero.Map = "003"
	f.check(Command{Action: "pet_pocket", Target: second}, "TOO_FAR")
	f.check(Command{Action: "pet_vault", Target: first}, "TOO_FAR")
	a.Pets[0].HP = 0
	f.check(revive(first), "TOO_FAR")
	f.check(Command{Action: "pet_scroll", Target: first}, "NO_ITEM")
	economy.Add(a, 434, 2)
	f.check(Command{Action: "pet_scroll", Target: first}, "")
	if a.Bag[0].Qty != 1 || a.Pets[0].HP != x.MaxHP || a.Pets[0].MP != x.MaxMP {
		t.Fatal(a)
	}
}

func TestCareAndEquipment(t *testing.T) {
	f := setup(t)
	f.Hero.Level = 11 // Unrestricted potions restore their nominal values.
	a := &f.Assets
	a.Pets = []store.Pet{create(197, 0, 11, 0)}
	id := a.Pets[0].ID
	f.check(Command{Action: "pet_hp", Target: id}, "ALREADY_FULL")
	a.Pets[0].HP, a.Pets[0].MP = 1, 1
	f.check(Command{Action: "pet_mp", Target: id}, "NO_ITEM")
	economy.Add(a, 8344, 1)
	economy.Add(a, 8345, 1)
	economy.Add(a, 1330, 1)
	gear := a.Bag[2].ID
	f.check(Command{Action: "pet_hp", Target: id}, "")
	f.check(Command{Action: "pet_mp", Target: id}, "")
	f.check(Command{Action: "pet_equip", Target: id}, "")
	f.check(Command{Action: "pet_equip", Target: id}, "PET_EQUIPPED")
	p := a.Pets[0]
	if p.HP != 61 || p.MP != 31 || p.Gear.ID != gear || p.Gear.Slot != -1 || GearBonus(p) != 3 || len(a.Bag) != 0 {
		t.Fatal(a)
	}
	economy.Add(a, 5917, 80)
	f.check(Command{Action: "pet_unequip", Target: id}, "FULL")
	a.Bag = a.Bag[:79]
	f.check(Command{Action: "pet_unequip", Target: id}, "")
	if a.Bag[79].ID != gear || a.Bag[79].Slot != 79 || a.Pets[0].Gear != (store.Item{}) || GearBonus(a.Pets[0]) != 0 {
		t.Fatal(a)
	}
}

func TestGain(t *testing.T) {
	p := create(2, 0, 1, 0)
	Gain(&p, 10)
	if p.Level != 1 {
		t.Fatal(p)
	}
	p.Place = "team"
	p.HP -= 11
	p.MP -= 9
	Gain(&p, 33)
	if p.Level != 3 || p.XP != 3 || p.HP != p.MaxHP || p.MP != p.MaxMP {
		t.Fatal(p)
	}
	p.HP = 0
	Gain(&p, 100)
	if p.XP != 3 || p.HP != 0 {
		t.Fatal(p)
	}
	p.HP = 1
	Gain(&p, math.MaxInt)
	if p.Level != 200 || p.XP != 0 {
		t.Fatal(p)
	}
}

func TestMix(t *testing.T) {
	if len(recipes) != 714 {
		t.Fatal(len(recipes))
	}
	for _, key := range [][2]int{{310, 558}, {287, 299}, {833, 303}, {85, 2}} {
		if _, ok := recipes[key]; ok {
			t.Fatal(key)
		}
	}
	f := setup(t)
	a := &f.Assets
	main, sub := create(2, 7, 1, 0), create(85, 5, 3, 0)
	a.Pets = []store.Pet{sub, main}
	cmd := Command{Action: "pet_mix", Target: main.ID, Other: sub.ID}
	f.check(cmd, "CONFIRM_MIX")
	f.check(Command{Action: "pet_mix", Target: sub.ID, Other: main.ID, Confirm: true}, "NO_RECIPE")
	f.check(Command{Action: "pet_mix", Target: main.ID, Other: main.ID, Confirm: true}, "INVALID_TARGET")
	cmd.Confirm = true
	f.Hero.Cell = [2]int{95, 110}
	f.check(cmd, "TOO_FAR")
	f.Hero.Cell = [2]int{91, 110}
	a.Pets[0].Place = "team"
	f.check(cmd, "NOT_IN_POCKET")
	a.Pets[0].Place = "pocket"
	a.Pets[0].HP = 0
	f.check(cmd, "PET_DEAD")
	a.Pets[0] = sub
	a.Pets[1].Gear = store.Item{Kind: 1330, ID: "gear", Qty: 1, Slot: -1}
	f.check(cmd, "PET_EQUIPPED")
	a.Pets[1] = main
	f.Hero.Gold = "99"
	f.check(cmd, "INSUFFICIENT_GOLD")
	f.Hero.Gold = "200"
	previews := View(f.Atlas, f.Hero, *a)["previews"].([]preview)
	if len(previews) != 1 || !previews[0].Allowed || previews[0].Kind != 53 || previews[0].Cost != 100 || previews[0].Chance != 40 || previews[0].Level != 5 || previews[0].Bonus != 1 {
		t.Fatal(previews)
	}
	f.check(cmd, "", 4000)
	if !slices.Equal(a.Pets, []store.Pet{sub, main}) || a.MixSkill != 0 || f.Hero.Gold != "100" || !strings.Contains(f.Op.Result, "失败") {
		t.Fatal(f.Change)
	}
	f.check(cmd, "", 4199)
	p := a.Pets[0]
	if len(a.Pets) != 1 || a.MixSkill != 1 || f.Hero.Gold != "75" || p.Kind != 53 || p.Level != 5 || p.Bonus != 1 || p.ID == main.ID || p.ID == sub.ID || p.Slot != main.Slot || p.HP != p.MaxHP || p.MP != p.MaxMP || !strings.Contains(f.Op.Result, "成功") {
		t.Fatal(f.Change)
	}
	f.check(cmd, "INVALID_TARGET")
}

func TestSecondRoute(t *testing.T) {
	f := setup(t)
	main, sub := create(197, 0, 11, 0), create(193, 1, 11, 0)
	f.Assets.Pets = []store.Pet{main, sub}
	v := View(f.Atlas, f.Hero, f.Assets)["previews"].([]preview)
	if len(v) != 1 || !v[0].Allowed || v[0].Kind != 137 || v[0].Level != 21 || v[0].Cost != 200 {
		t.Fatal(v)
	}
	f.check(Command{Action: "pet_mix", Target: sub.ID, Other: main.ID, Confirm: true}, "NO_RECIPE")
	f.check(Command{Action: "pet_mix", Target: main.ID, Other: sub.ID, Confirm: true}, "", 0)
	if f.Hero.Gold != "800" || f.Assets.Pets[0].Kind != 137 {
		t.Fatal(f.Change)
	}
	upgraded := quoteMix(create(2, 0, 14, 4), create(85, 1, 11, 1), true, "100", store.Assets{MixXP: map[int]int{1: 30}})
	if !upgraded.Allowed || upgraded.Level != 19 || upgraded.Bonus != 3 || upgraded.Chance != 90 {
		t.Fatal(upgraded)
	}
}

func TestLegacyRosterAndProjectedCare(t *testing.T) {
	f := setup(t)
	f.Hero.Level = 20
	p := create(2, 0, 115, 4)
	p.HP, p.MP, p.XP = 367, 124, 1033
	f.Assets.Pets = []store.Pet{p}
	data := View(f.Atlas, f.Hero, f.Assets)
	row := data["list"].([]rosterEntry)[0]
	if row.Pet != p || row.EffectiveLevel != 22 || row.EffectiveHP != 88 || row.EffectiveMaxHP != 176 || row.EffectiveMP != 31 || row.EffectiveMaxMP != 62 || row.NextXP <= 1150 {
		t.Fatal(row)
	}
	raw, err := json.Marshal(row)
	if err != nil {
		t.Fatal(err)
	}
	var wire map[string]any
	if err = json.Unmarshal(raw, &wire); err != nil || wire["level"] != float64(115) || wire["effective_level"] != float64(22) || wire["xp"] != float64(1033) || wire["next_xp"] != float64(row.NextXP) {
		t.Fatalf("%s %v", raw, err)
	}
	if Effective(p, 21).Level != 23 || Effective(p, 1).Level != 3 || Effective(p, 115) != p || f.Assets.Pets[0] != p {
		t.Fatal("projection changed stored pet")
	}
	economy.Add(&f.Assets, 8344, 2)
	economy.Add(&f.Assets, 8345, 1)
	f.check(Command{Action: "pet_hp", Target: p.ID}, "")
	f.check(Command{Action: "pet_mp", Target: p.ID}, "")
	got := f.Assets.Pets[0]
	e := Effective(got, 20)
	if e.HP != 148 || e.MP != 61 || got.HP != 148*734/176 || got.MP != 61*248/62 || got.Level != 115 || got.XP != 1033 {
		t.Fatal(got, e)
	}
	f.Assets.Pets[0].HP = p.MaxHP - 1
	f.check(Command{Action: "pet_hp", Target: p.ID}, "ALREADY_FULL")
	if f.Assets.Pets[0].HP != 733 || f.Assets.Bag[0].Qty != 1 {
		t.Fatal("rounded full HP changed durable wound or consumed potion")
	}
	f.Hero.Level = 115
	f.check(Command{Action: "pet_hp", Target: p.ID}, "")
	if f.Assets.Pets[0].HP != 734 {
		t.Fatal("owner increase did not unlock healing")
	}
}

func TestNewThresholdAndActualInheritance(t *testing.T) {
	p := create(2, 0, 10, 0)
	p.Place = "team"
	p.XP = 99
	Gain(&p, 72)
	if p.Level != 10 || p.XP != 171 {
		t.Fatal(p)
	}
	Gain(&p, 1)
	if p.Level != 11 || p.XP != 0 || p.HP != 110 || p.MP != 40 {
		t.Fatal(p)
	}

	f := setup(t)
	main, sub := create(2, 0, 115, 0), create(85, 1, 4, 0)
	f.Assets.Pets = []store.Pet{main, sub}
	r := View(f.Atlas, f.Hero, f.Assets)["previews"].([]preview)[0]
	if !r.Allowed || r.Level != 30 || r.EffectiveLevel != 3 {
		t.Fatal(r)
	}
	f.check(Command{Action: "pet_mix", Target: main.ID, Other: sub.ID, Confirm: true}, "", 0)
	out := f.Assets.Pets[0]
	if out.Level != 30 || out.XP != 0 || Effective(out, 1).Level != 3 || Effective(out, 57) != out {
		t.Fatal(out)
	}
}
