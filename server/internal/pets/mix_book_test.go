package pets

import (
	"lrmm/internal/store"
	"slices"
	"testing"
)

func TestBookIsQuotedOnceAndPaidOnBothOutcomes(t *testing.T) {
	for _, roll := range []int{5199, 5200} {
		f := setup(t)
		a := &f.Assets
		a.Pets = []store.Pet{create(2, 0, 1, 0), create(85, 1, 3, 0)}
		a.Bag = []store.Item{{Kind: 3316, ID: "keep", Qty: 1}, {Kind: 3316, ID: "read", Qty: 1, Slot: 1, Bound: true}, {Kind: 431, ID: "other", Qty: 1, Slot: 2}}
		orig := slices.Clone(a.Pets)
		cmd := Command{Action: "pet_mix", Target: orig[0].ID, Other: orig[1].ID, Book: "read", Terms: &MixTerms{Price: "100", RateBP: 5200}}
		q := quoteMix(orig[0], orig[1], true, f.Hero.Gold, *a)
		if q.RateBP != 4000 || q.BookRateBP != 5200 || q.Bound {
			t.Fatal(q)
		}
		f.check(cmd, "CONFIRM_MIX")
		cmd.Confirm = true
		cmd.Book = "other"
		f.check(cmd, "NO_ITEM")
		cmd.Book = "read"
		cmd.Terms.RateBP = 4000
		f.check(cmd, "STALE_QUOTE")
		cmd.Terms.RateBP = 5200
		f.check(cmd, "", roll)
		if len(a.Bag) != 2 || a.Bag[0].ID != "keep" || a.Bag[1].ID != "other" || f.Hero.Gold != "900" {
			t.Fatal(f.Change)
		}
		if roll == 5199 {
			if len(a.Pets) != 1 || !a.Pets[0].Bound || a.Pets[0].Kind != 53 {
				t.Fatal(a.Pets)
			}
			continue
		}
		if !slices.Equal(orig, a.Pets) || !a.MixBound["2+85"] {
			t.Fatal(f.Change)
		}
		cmd.Book = "keep"
		f.check(cmd, "MIX_BOOK_UNAVAILABLE")
		q = quoteMix(orig[0], orig[1], true, f.Hero.Gold, *a)
		if q.BookRateBP != 0 || q.Cost != 25 {
			t.Fatal(q)
		}
		cmd.Book = ""
		cmd.Terms = &MixTerms{Price: "25", RateBP: q.RateBP}
		f.check(cmd, "", 0)
		if len(a.Pets) != 1 || !a.Pets[0].Bound || len(a.Bag) != 2 || f.Hero.Gold != "875" {
			t.Fatal(f.Change)
		}
	}
}
