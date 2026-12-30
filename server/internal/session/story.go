package session

import (
	"strconv"
	"strings"

	"lrmm/internal/combat"
	"lrmm/internal/economy"
	"lrmm/internal/quests"
	"lrmm/internal/store"
	"lrmm/internal/story"
)

type storyView struct {
	story.Meeting
	Near bool `json:"near"`
}

func (l *lease) storyView() []storyView {
	sites := story.OnMap(l.actor.Map, l.assets.Quests, l.assets.Flags)
	view := make([]storyView, 0, len(sites))
	for _, m := range sites {
		view = append(view, storyView{m, economy.Near(l.service.atlas, l.actor, m.Map, m.Cell)})
	}
	return view
}

func (l *lease) meeting(target string) (story.Meeting, bool) {
	return story.Find(l.actor.Map, target, l.assets.Quests, l.assets.Flags)
}

// A contact revision names one character, one entry and one answer.
// Do not use the journal's proximity to a different, local counter here.
func (l *lease) requireStory(r Request) string {
	if !strings.HasPrefix(r.NPC, "story:") {
		return "NPC_REQUIRED"
	}
	branch := strings.TrimPrefix(r.Action, "quest_")
	if code := l.requireContact(r.NPC, branch, r.ContactRevision); code != "" {
		return code
	}
	m, ok := l.meeting(r.NPC)
	if !ok || m.ID <= 0 || strconv.Itoa(m.ID) != r.Target || m.Mode != branch || m.Mode == "look" {
		return "NPC_REQUIRED"
	}
	if !r.Confirm {
		return "CONFIRM_QUEST"
	}
	if r.Amount != 0 || r.Other != "" || r.Mode != "" || r.Quote != "" || r.Price != "" || len(r.Lines) > 0 || len(r.Members) > 0 {
		return "INVALID_REQUEST"
	}
	switch {
	case branch == "step":
		if r.Slot != nil || r.Key != m.Step && !(m.Step == "pick" && r.Key == "return") {
			return "INVALID_TARGET"
		}
	case branch == "finish" && (m.ID == 109 || m.ID == 143):
		if r.Key == "" || r.Slot == nil || *r.Slot < 0 || *r.Slot >= 20 {
			return "QUEST_PET"
		}
	default:
		if r.Key != "" || r.Slot != nil {
			return "INVALID_TARGET"
		}
	}
	return ""
}

// Called under the lease and game locks after receipt lookup and checkService.
// Stash exactly the checked inputs for independent validation in CommitGame.
func (l *lease) applyStory(ch *store.Change, r Request) string {
	m, ok := l.meeting(r.NPC)
	if !ok || m.Mode == "look" || m.ID <= 0 || strconv.Itoa(m.ID) != r.Target || r.Action != "quest_"+m.Mode {
		return "NPC_REQUIRED"
	}
	cmd := quests.StoryCommand{Person: m.Person, Key: r.Key, Slot: r.Slot, Confirm: r.Confirm}
	x := store.StoryExchange{Site: m.Key, Choice: r.Key, Slot: r.Slot, Confirmed: r.Confirm, HeroNext: combat.NextXP}
	roll := func(n int) int {
		if n <= 0 || x.Range != 0 || l.service.roll == nil {
			return -1
		}
		x.Range, x.Draw = n, l.service.roll(n)
		return x.Draw
	}
	if code := quests.ApplyStoryWithRoll(l.service.atlas, ch, r.Action, r.Target, cmd, roll); code != "" {
		return code
	}
	ch.Story = &x
	return ""
}
