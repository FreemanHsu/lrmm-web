package economy

import (
	"strconv"
	"strings"
	"testing"

	"lrmm/internal/maps"
	"lrmm/internal/store"
)

func TestTownCraftAndEnhancementScope(t *testing.T) {
	f := setup(t)
	var makers, merchants int
	for _, n := range maps.Towns() {
		if !n.Allows("workshop") {
			continue
		}
		f.counterStand(n.Target)
		f.Assets = store.Assets{Version: 7}
		f.Hero.Gold = "1000"
		if !Add(&f.Assets, 5407, 10) {
			t.Fatal("materials")
		}
		w := WorkshopAt(f.Atlas, f.Hero, f.Assets, f.Now, n.Target, 8)
		p := w["craft"].(map[int]Preview)[230]
		cmd := f.townOrder(n.Target, "craft", 8)
		if w["npc"] != cmd.NPC || w["revision"] != cmd.ContactRevision || w["quote"] != cmd.Quote || w["version"] != f.Assets.Version || p.Code != "" || p.Fee != 51 {
			t.Fatal("workshop projection", n.Target, p)
		}
		cmd.Price, cmd.Confirm, cmd.Target = "51", true, "230"
		bad := cmd
		bad.ContactRevision = 9
		f.check(bad, "STALE_QUOTE")
		f.check(cmd, "")
		if len(f.Assets.Bag) != 2 || f.Assets.Bag[1].Kind != 230 || f.Hero.Gold != "949" {
			t.Fatal(n.Target, "missing crafted gear")
		}
		f.Assets.Version++
		f.check(cmd, "STALE_QUOTE")
		w = WorkshopAt(f.Atlas, f.Hero, f.Assets, f.Now, n.Target, 8)
		id := f.Assets.Bag[1].ID
		upgrade := w["enhance"].(map[string]Preview)
		cmd.Action, cmd.Quote, cmd.Target, cmd.Amount = "enhance", w["quote"].(string), id, 1
		cmd.Price = strconv.Itoa(enhancement(f.Assets.Bag[1]).Fee)
		if strings.HasPrefix(n.Target, "maker:") {
			if upgrade == nil || len(upgrade) != 0 {
				t.Fatal("maker offered upgrades", n.Target)
			}
			f.check(cmd, "INVALID_TARGET")
			makers++
		} else {
			if p := upgrade[id]; p.Code != "" || p.Next != 1 || p.Kind != 230 {
				t.Fatal(n.Target, p)
			}
			f.check(cmd, "")
			if f.Assets.Bag[1].Upgrade != 1 {
				t.Fatal("no enhancement", n.Target)
			}
			merchants++
		}
	}
	if makers != 3 || merchants != 7 {
		t.Fatal(makers, merchants)
	}
	f.counterStand("merchant:90")
	for _, target := range []string{"merchant:90", "maker:1577", "clerk:85", "merchant:77", "57"} {
		w := WorkshopAt(f.Atlas, f.Hero, f.Assets, f.Now, target, 8)
		if w != nil && (w["quote"] != "" || w["craft"] != nil) {
			t.Fatal("not allowed to work", target)
		}
	}
}
