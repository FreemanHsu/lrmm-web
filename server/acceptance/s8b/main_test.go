package main

import (
	"context"
	"errors"
	"fmt"
	"lrmm/internal/combat"
	"lrmm/internal/store"
	"testing"
	"time"
)

type memory struct {
	collision, acquired, released bool
	changes                       []store.Change
}

func (f *memory) AddAccount(context.Context, string, []byte) error {
	if f.collision {
		return errors.New("collision")
	}
	return nil
}
func (f *memory) Acquire(context.Context, string, time.Time, time.Time) (int64, error) {
	f.acquired = true
	return 1, nil
}
func (f *memory) Release(context.Context, string, int64, store.Operation) error {
	f.released = true
	return nil
}
func (f *memory) Create(_ context.Context, _ string, _ int64, _ store.Operation, slot int, name, template string) (store.Character, error) {
	for _, t := range store.Templates() {
		if t.ID == template {
			return store.Character{ID: fmt.Sprint(101 + slot), Name: name, Slot: slot, Type: t.Type, Stats: t.Stats, Template: template, Map: "057", Gold: "0", Experience: "0", Level: 1}, nil
		}
	}
	return store.Character{}, errors.New("invalid template")
}
func (f *memory) Assets(context.Context, string) (store.Assets, error) { return store.Assets{}, nil }
func (f *memory) CommitGame(_ context.Context, b []store.Change) error {
	f.changes = append(f.changes, b...)
	return nil
}

func TestIsolation(t *testing.T) {
	if _, e := parse([]string{"-out", outputRoot + "/case/accounts.json"}); e != nil {
		t.Fatal(e)
	}
	for _, p := range []string{"accounts.json", outputRoot + "/accounts.json", outputRoot + "/../s1/e2e/accounts.json", outputRoot + "x/case/accounts.json", outputRoot + "/case/report.json"} {
		if _, e := parse([]string{"-out", p}); e == nil {
			t.Fatal("accepted", p)
		}
	}
	f := &memory{collision: true}
	if _, err := prepare(t.Context(), f, plans[0]); err == nil || f.acquired || f.released {
		t.Fatal("existing account touched")
	}
}
func TestAllSamples(t *testing.T) {
	if e := validate(); e != nil {
		t.Fatal(e)
	}
	for _, pair := range plans {
		f := new(memory)
		row, err := prepare(t.Context(), f, pair)
		if err != nil || !f.released || len(f.changes) != 2 || len(row.IDs) != 2 {
			t.Fatal("incomplete fixture", err)
		}
		for i, ch := range f.changes {
			h, a, r := ch.Hero, ch.Assets, pair[i]
			if h.Level != r.level || h.Slot != i || h.Experience != fmt.Sprint(combat.NextXP(r.level-1)) || h.Stats.HP != combat.MaxHP(h) || h.Stats.MP != combat.MaxMP(h) || h.ID != row.IDs[i] || h.Gold != fmt.Sprint(a.BoundGold) || len(a.Pets) != 3 || len(a.Bag) != 4 || ch.Op.Version != 1 || ch.Op.Digest == "" {
				t.Fatal("invalid level or bag", r.level)
			}
			for _, item := range a.Bag {
				if !item.Bound {
					t.Fatal("unbound item")
				}
			}
			for j, p := range a.Pets {
				if p.Level != h.Level || p.HP != p.MaxHP || p.MP != p.MaxMP || !p.Bound || p.Place != "team" || p.Slot != j {
					t.Fatal("invalid companion", p.Kind)
				}
			}
			if _, e := fixtureChange(ch.Account, 1, h, a, r); e == nil {
				t.Fatal("reused character")
			}
		}
	}
}
