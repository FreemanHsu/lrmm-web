package economy

import (
	"encoding/json"
	"reflect"
	"strconv"
	"strings"
	"testing"

	"lrmm/content"
	"lrmm/internal/store"
)

func prepareWork(t *testing.T, f *fixture, kind int, id string) (Preview, Command) {
	t.Helper()
	w := Workshop(f.Atlas, f.Hero, f.Assets, f.Now)
	cmd := Command{Action: "craft", Target: strconv.Itoa(kind), NPC: w["npc"].(string), Quote: w["quote"].(string), Confirm: true}
	p := w["craft"].(map[int]Preview)[kind]
	if id != "" {
		cmd.Action = "enhance"
		cmd.Target = id
		p = w["enhance"].(map[string]Preview)[id]
	}
	if p.Kind != kind {
		t.Fatal("missing preview", kind, id)
	}
	cmd.Amount = p.Next
	cmd.Price = strconv.Itoa(p.Fee)
	return p, cmd
}

func TestEveryRecipeWearAndPublication(t *testing.T) {
	f := setup(t)
	if _, err := Publication(f.Atlas); err != nil {
		t.Fatal(err)
	}
	if len(content.Gear) != 310 || len(content.Sets) != 22 {
		t.Fatal("unreviewed pack")
	}
	for k, g := range content.Gear {
		f.Assets = store.Assets{}
		f.Hero.Gold = "1000000"
		f.Hero.Level = g.Level
		f.Hero.Type = max(0, g.Template)
		for _, m := range g.Needs {
			if !Add(&f.Assets, m[0], m[1]) {
				t.Fatal(k, m)
			}
		}
		p, cmd := prepareWork(t, f, k, "")
		if p.Code != "" || p.Bound || p.Fee != g.Fee || p.Chance != 100 || !reflect.DeepEqual(g.Needs, p.Needs) {
			t.Fatal(p)
		}
		f.check(cmd, "")
		if len(f.Assets.Bag) != 1 || f.Assets.Bag[0].Kind != k || f.Hero.Gold != strconv.Itoa(1000000-g.Fee) {
			t.Fatal(k, f.Assets)
		}
		item := f.Assets.Bag[0]
		cmd = Command{Action: "equip", Target: item.ID}
		f.Hero.Level--
		f.check(cmd, "LEVEL_LOW")
		f.Hero.Level++
		if g.Template >= 0 {
			f.Hero.Type = (g.Template + 1) % 4
			f.check(cmd, "WRONG_TEMPLATE")
			f.Hero.Type = g.Template
		}
		f.check(cmd, "")
		if f.Assets.Gear[g.Part].ID != item.ID || Effective(f.Hero, f.Assets).Stats == f.Hero.Stats {
			t.Fatal(k)
		}
		if d := visibleItems(f.Assets)[k]; d.Quality != g.Quality || d.Appearance != g.Appearance || *d.Stats != g.Stats {
			t.Fatal(k, d)
		}
	}
}

func TestWorkshopQuoteAndSpace(t *testing.T) {
	f := setup(t)
	if !AddBound(&f.Assets, 5407, 2) {
		t.Fatal("material")
	}
	p, cmd := prepareWork(t, f, 230, "")
	if p.Code != "MATERIAL_REQUIRED" {
		t.Fatal(p)
	}
	f.check(cmd, p.Code)
	if !Add(&f.Assets, 5407, 3) {
		t.Fatal("material")
	}
	f.Hero.Gold = "50"
	p, cmd = prepareWork(t, f, 230, "")
	if p.Code != "INSUFFICIENT_GOLD" {
		t.Fatal(p)
	}
	f.check(cmd, p.Code)
	f.Hero.Gold = "60"
	f.Assets.BoundGold = 20
	_, cmd = prepareWork(t, f, 230, "")
	f.Assets.Version++
	f.check(cmd, "STALE_QUOTE")
	_, cmd = prepareWork(t, f, 230, "")
	f.Hero.ID = "other"
	f.check(cmd, "STALE_QUOTE")
	f.Hero.ID = "1"
	f.Now += 120000
	f.check(cmd, "STALE_QUOTE")
	_, cmd = prepareWork(t, f, 230, "")
	cmd.Confirm = false
	f.check(cmd, "CONFIRM_WORKSHOP")
	cmd.Confirm = true
	cmd.Price = "1"
	f.check(cmd, "PRICE_CHANGED")
	for range 78 {
		if !Add(&f.Assets, 5917, 1) {
			t.Fatal("fill")
		}
	}
	p, cmd = prepareWork(t, f, 230, "")
	if p.Code != "FULL" {
		t.Fatal(p)
	}
	f.check(cmd, p.Code)
	f.Assets.Bag[1].Qty = 2
	p, cmd = prepareWork(t, f, 230, "")
	if p.Code != "" || !p.Bound {
		t.Fatal(p)
	}
	f.check(cmd, "")
	product := f.Assets.Bag[79]
	if product.Kind != 230 || !product.Bound || !f.Assets.Bag[0].Bound || f.Assets.Bag[0].Qty != 2 ||
		f.Hero.Gold != "9" || f.Assets.BoundGold != 0 || store.TradeableItem(product) {
		t.Fatal(product)
	}
}

func TestUpgradePityAndRetry(t *testing.T) {
	f := setup(t)
	f.Hero.Gold = "500000"
	if !Add(&f.Assets, 230, 1) || !Add(&f.Assets, 5407, 99) {
		t.Fatal("setup")
	}
	id := f.Assets.Bag[0].ID
	draws := 0
	roll := func(n int) int {
		if n != 100 {
			t.Fatal(n)
		}
		draws++
		return 99
	}
	for target := 1; target <= 10; target++ {
		failures := 0
		if target > 3 {
			failures = 1
		}
		if target >= 8 {
			failures = 4
		}
		for attempt := 0; attempt <= failures; attempt++ {
			p, cmd := prepareWork(t, f, 230, id)
			if p.Next != target || p.Code != "" || p.Needs[0][0] != 5407 {
				t.Fatal(p)
			}
			if target <= 3 && p.Chance != 100 || target >= 8 && (p.Misses != attempt || p.Pity != 5 || (attempt == 4) != (p.Chance == 100)) {
				t.Fatal(p)
			}
			before := f.Assets.Bag[1].Qty
			gp, _ := strconv.Atoi(f.Hero.Gold)
			choose := roll
			if attempt == failures {
				choose = func(n int) int { draws++; return 0 }
			}
			old := draws
			if code := ApplyWithRoll(f.Atlas, &f.Change, cmd, choose); code != "" {
				t.Fatal(code)
			}
			if (draws == old) != (p.Chance == 100) {
				t.Fatal("unexpected draws", draws, old, p)
			}
			if f.Hero.Gold != strconv.Itoa(gp-p.Fee) || f.Assets.Bag[1].Qty != before-p.Needs[0][1] ||
				!strings.Contains(f.Op.Result, strconv.Itoa(p.Chance)+"%") || !strings.Contains(f.Op.Result, "-"+cmd.Price+" GP") {
				t.Fatal(p, f.Op.Result)
			}
			item := f.Assets.Bag[0]
			if item.ID != id || item.Bound {
				t.Fatal(item)
			}
			if attempt < failures {
				if item.Upgrade != target-1 || !strings.Contains(f.Op.Result, "失败") {
					t.Fatal(item)
				}
			} else if item.Upgrade != target || item.Misses != 0 || !strings.Contains(f.Op.Result, "成功") {
				t.Fatal(item)
			}
			// Session replay lookup runs before economy. Simulate an already
			// committed version to check a distinct ID with the same quote.
			f.Assets.Version++
			beforeRetry, _ := json.Marshal(f.Change)
			old = draws
			if code := ApplyWithRoll(f.Atlas, &f.Change, cmd, roll); code != "STALE_QUOTE" {
				t.Fatal(code)
			}
			afterRetry, _ := json.Marshal(f.Change)
			if old != draws || string(beforeRetry) != string(afterRetry) {
				t.Fatal("redrew stale order")
			}
		}
	}
	p, cmd := prepareWork(t, f, 230, id)
	if p.Code != "UPGRADE_MAX" {
		t.Fatal(p)
	}
	f.check(cmd, p.Code)
}

func TestUpgradeBoundFailureAndSort(t *testing.T) {
	f := setup(t)
	f.Assets.BoundGold = 1000
	f.Assets.Bag = []store.Item{{ID: "helm", Kind: 230, Slot: 5, Qty: 1, Upgrade: 7}}
	Add(&f.Assets, 5407, 10)
	p, cmd := prepareWork(t, f, 230, "helm")
	if p.Code != "" || !p.Bound {
		t.Fatal(p)
	}
	cmd.Amount--
	f.check(cmd, "INVALID_AMOUNT")
	cmd.Amount++
	if code := ApplyWithRoll(f.Atlas, &f.Change, cmd, func(int) int { return 99 }); code != "" {
		t.Fatal(code)
	}
	want := store.Item{ID: "helm", Kind: 230, Slot: 5, Qty: 1, Upgrade: 7, Misses: 1, Bound: true}
	if f.Assets.Bag[0] != want || store.TradeableItem(want) {
		t.Fatal(f.Assets.Bag[0])
	}
	f.check(Command{Action: "sort"}, "")
	f.Hero.Level = 10
	f.check(Command{Action: "equip", Target: "helm"}, "")
	if Effective(f.Hero, f.Assets).Stats.Dex != f.Hero.Stats.Dex+8 {
		t.Fatal("upgrade not applied")
	}
	f.check(Command{Action: "unequip", Target: "helm"}, "")
	f.Hero.Cell = storage.cell
	for _, act := range []string{"deposit", "withdraw"} {
		cmd := f.order(act)
		cmd.Target = "helm"
		cmd.Amount = 1
		f.check(cmd, "")
	}
	got := f.Assets.Bag[byID(f.Assets.Bag, "helm")]
	want.Slot = got.Slot
	if got != want {
		t.Fatal(got)
	}
}

func TestWorkshopLightProjectionAndSets(t *testing.T) {
	f := setup(t)
	f.Hero.Level = 150
	v := View(f.Atlas, f.Hero, f.Assets, f.Now)
	if v["workshop"] == nil || len(v["items"].(map[int]definition)) != len(items)-310 {
		t.Fatal("stream included workshop catalog")
	}
	if _, ok := v["workshop"].(map[string]any)["craft"]; ok {
		t.Fatal("stream sent recipes")
	}
	f.Assets.Gear = map[string]store.Item{}
	for _, id := range []int{8949, 8952, 8953} {
		if !Add(&f.Assets, id, 1) {
			t.Fatal(id)
		}
		f.check(Command{Action: "equip", Target: f.Assets.Bag[0].ID}, "")
	}
	got, sets := outfit(f.Hero, f.Assets)
	if len(sets) != 1 || sets[0].ID != "dragon" || got.Stats.Str-f.Hero.Stats.Str != 25 || got.Stats.Aim-f.Hero.Stats.Aim != 27 {
		t.Fatal(sets, got.Stats)
	}
	delete(f.Assets.Gear, "helmet")
	if _, sets := outfit(f.Hero, f.Assets); len(sets) != 0 {
		t.Fatal(sets)
	}
	f.Hero.Cell = [2]int{12, 12}
	if Workshop(f.Atlas, f.Hero, f.Assets, f.Now)["craft"] != nil {
		t.Fatal("remote workshop")
	}
}

func TestStarterUpgrade(t *testing.T) {
	for _, kind := range []int{5905, 5911, 5912, 5913, 5914} {
		f := setup(t)
		f.Assets.Bag = []store.Item{{ID: "old", Kind: kind, Qty: 1}}
		if store.TradeableItem(f.Assets.Bag[0]) || !Add(&f.Assets, 5407, 1) {
			t.Fatal(kind)
		}
		p, cmd := prepareWork(t, f, kind, "old")
		if !p.Bound || p.Code != "" {
			t.Fatal(p)
		}
		f.check(cmd, "")
		if !f.Assets.Bag[0].Bound || f.Assets.Bag[0].Upgrade != 1 || store.TradeableItem(f.Assets.Bag[0]) {
			t.Fatal(f.Assets.Bag)
		}
	}
}
