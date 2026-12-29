package session

import (
	"maps"
	"testing"
	"time"

	"lrmm/content"
	"lrmm/internal/store"
)

// Synthetic v015 checkpoint with pre-index quest and/or mix progress. No SQL fixture writes.
func TestTownPreIndexProgressPostgres(t *testing.T) {
	ctx, db := t.Context(), database(t)
	if content.RecipePrice([2]int{193, 177}) == 0 || content.RecipePrice([2]int{25, 121}) == 0 {
		t.Fatal("unpublished")
	}
	s := New(db, world, time.Now, time.Hour)
	defer s.Close()
	for _, q := range []bool{false, true} {
		for _, m := range []bool{false, true} {
			for _, target := range []string{"home:4", "guide:283"} {
				tok, _, end := activeAccount(t, s, user(t, db))
				l := s.leases[tok]
				placeAtTownNPC(t, l, target)
				l.actor.PositionRevision++
				if err := db.Checkpoint(ctx, l.account, l.state.Epoch, l.actor); err != nil {
					t.Fatal(err)
				}
				// Seed legacy fields in the same account's test ledger, without granting a direction.
				for step := 1; step <= 2; step++ {
					ch := l.change(time.Now().UnixMilli(), "fixture")
					ch.Op.RequestID = nonce()
					ch.Op.Digest = digest("/fixture", Request{RequestID: ch.Op.RequestID})
					ch.Op.Result = "pre-index state"
					if q {
						ch.Assets.Quests = map[int]int{1: step, 2: step}
						if step == 2 {
							ch.Assets.Grants["quest:1"] = true
							ch.Assets.Grants["quest:2"] = true
							ch.Assets.Flags = map[int]int{7: 1, 8: 1, 9: 1, 1000: 1, 1001: 1}
						}
					}
					if step == 2 && m {
						ch.Assets.MixSkill = 1
					}
					if err := s.commit([]store.Change{ch}); err != nil {
						t.Fatalf("legacy fixture %d: %v", step, err)
					}
					l.acceptGame(ch)
				}
				a, err := db.Assets(ctx, l.actor.ID)
				if err != nil || len(a.RecipeDex) != 0 || a.Grants["quest:2"] != q || (a.MixSkill == 1) != m || !store.CompatibleCollection(a) {
					t.Fatal("bad fixture")
				}
				v := l.assets.Version
				r := Request{Epoch: l.state.Epoch, EntryGeneration: l.state.EntryGeneration, Version: l.state.Version, AssetVersion: &v, RequestID: nonce(), NPC: target, Action: "set_home", Target: "059", Confirm: true}
				branch := "home"
				if target == "guide:283" {
					r.Action = "journey"
					r.Target = "111"
					r.Price = "0"
					branch = "to:111"
				}
				r.ContactRevision = chooseService(t, s, tok, target, branch)
				res := s.Action(ctx, tok, "/api/game", r)
				after, err := db.Assets(ctx, l.actor.ID)
				if err != nil {
					t.Fatal(err)
				}
				expected := map[string]bool{}
				if q {
					expected["193+177"] = true
				}
				if m {
					expected["25+121"] = true
				}
				if res.Status != 200 {
					t.Fatalf("%s quest=%v skill=%v: status %d", target, q, m, res.Status)
				}
				if !maps.Equal(after.RecipeDex, expected) || after.Version != v+1 {
					t.Fatalf("unexpected index %v or version %d", after.RecipeDex, after.Version)
				}
				again := s.Action(ctx, tok, "/api/game", r)
				if again.Status != 200 || !again.Replayed() {
					t.Fatal("missing replay")
				}
				replayed, err := db.Assets(ctx, l.actor.ID)
				if err != nil || replayed.Version != after.Version || !maps.Equal(replayed.RecipeDex, expected) {
					t.Fatal("replay changed index")
				}
				if !maps.Equal(after.Grants, a.Grants) || !maps.Equal(after.Quests, a.Quests) || !maps.Equal(after.Flags, a.Flags) || after.MixSkill != a.MixSkill {
					t.Fatal("rewrote progress")
				}
				check(t, s.Action(ctx, tok, logout, Request{RequestID: nonce(), Epoch: l.state.Epoch, Version: l.state.Version, EntryGeneration: l.state.EntryGeneration}), 200, "")
				end()
			}
		}
	}
}
