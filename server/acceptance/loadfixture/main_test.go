package main

import (
	"context"
	"encoding/json"
	"errors"
	"net/url"
	"os"
	"path/filepath"
	"strconv"
	"testing"
	"time"

	"golang.org/x/crypto/bcrypt"
	"lrmm/internal/config"
	"lrmm/internal/store"
)

func TestFixtureProfile(t *testing.T) {
	local, err := config.Local(root, name)
	if err != nil {
		t.Fatal(err)
	}
	u, err := url.Parse(local.DSN)
	if err != nil || local.Socket != socket || local.Database != database || u.Query().Get("port") != strconv.Itoa(pgPort) {
		t.Fatalf("fixture does not match the %s profile", name)
	}
}

func TestOptions(t *testing.T) {
	for _, n := range []int{10, 25, 50, 100, 150, 200, 300} {
		o, err := parse([]string{"-n", strconv.Itoa(n), "-layout", "spread", "-pets", "3", "-out", outputRoot + "/synthetic.json"})
		if err != nil || o.n != n || o.pets != 3 || o.layout != "spread" {
			t.Fatal(n, err)
		}
	}
	for _, args := range [][]string{{"-n", "0"}, {"-n", "301"}, {"-n", "11"}, {"-layout", "other"}, {"-pets", "2"}, {"-out", "relative"}, {"-out", outputRoot + "x/leak"}, {"-out", outputRoot + "/../escape"}, {"-out", outputRoot + "/nested/../../escape"}, {"-out", outputRoot + "/"}, {"unexpected"}} {
		if _, err := parse(append([]string{"-out", outputRoot + "/out.json"}, args...)); err == nil {
			t.Fatal("unsafe args accepted", args)
		}
	}
}

func TestRoutes(t *testing.T) {
	for _, layout := range []string{"same", "spread"} {
		sites, err := routes(layout)
		if err != nil {
			t.Fatal(err)
		}
		if sites[0].start.Map != "003" || sites[0].start.Cell != [2]int{24, 182} || sites[0].target != [2]int{25, 182} {
			t.Fatal(sites[0])
		}
		if layout == "same" && len(sites) != 1 || layout == "spread" && len(sites) != 7 {
			t.Fatal(sites)
		}
		seen := map[string]bool{}
		for _, route := range sites {
			if seen[route.start.Map] {
				t.Fatal("repeated map")
			}
			seen[route.start.Map] = true
		}
	}
}

func TestExclusive(t *testing.T) {
	dir, err := filepath.EvalSymlinks(t.TempDir())
	if err != nil {
		t.Fatal(err)
	}
	f, err := exclusive(dir, "new")
	if err != nil {
		t.Fatal(err)
	}
	if err = f.Close(); err != nil {
		t.Fatal(err)
	}
	info, err := os.Stat(filepath.Join(dir, "new"))
	if err != nil || info.Mode().Perm() != 0600 {
		t.Fatal("unsafe file mode", err)
	}
	if _, err := exclusive(dir, "new"); err == nil {
		t.Fatal("overwrote file")
	}
	alias := filepath.Join(dir, "alias")
	if err := os.Symlink(dir, alias); err != nil {
		t.Fatal(err)
	}
	if _, err := exclusive(alias, "bad"); err == nil {
		t.Fatal("followed directory symlink")
	}
	if _, err := exclusive(dir, "alias"); err == nil {
		t.Fatal("followed file symlink")
	}
}

type fakeStore struct {
	account                       string
	hash                          []byte
	collision, acquired, released bool
	change                        store.Change
}

func (f *fakeStore) AddAccount(_ context.Context, a string, h []byte) error {
	if f.collision {
		return errors.New("exists")
	}
	f.account, f.hash = a, h
	return nil
}
func (f *fakeStore) Acquire(_ context.Context, a string, _ time.Time, _ time.Time) (int64, error) {
	f.acquired = true
	if a != f.account {
		return 0, errors.New("unowned account")
	}
	return 1, nil
}
func (f *fakeStore) Create(_ context.Context, a string, epoch int64, op store.Operation, slot int, name, template string) (store.Character, error) {
	if a != f.account || epoch != 1 || op.Kind != "create" || slot != 0 || template != "0" || len([]rune(name)) > 12 {
		return store.Character{}, errors.New("bad creation")
	}
	return store.Character{ID: "1", Map: "057", Gold: "0", Level: 1, Name: name}, nil
}
func (f *fakeStore) Assets(context.Context, string) (store.Assets, error) { return store.Assets{}, nil }
func (f *fakeStore) CommitGame(_ context.Context, batch []store.Change) error {
	if len(batch) != 1 || batch[0].Account != f.account {
		return errors.New("unexpected account")
	}
	f.change = batch[0]
	return nil
}
func (f *fakeStore) Release(_ context.Context, a string, epoch int64, _ store.Operation) error {
	f.released = a == f.account && epoch == 1
	return nil
}

func TestPreparationOffline(t *testing.T) {
	sites, err := routes("same")
	if err != nil {
		t.Fatal(err)
	}
	collision := &fakeStore{collision: true}
	if _, err := prepare(t.Context(), collision, sites[0], 0); err == nil || collision.acquired || collision.released {
		t.Fatal("existing account touched")
	}
	for _, n := range []int{0, 3} {
		f := new(fakeStore)
		row, err := prepare(t.Context(), f, sites[0], n)
		if err != nil {
			t.Fatal(err)
		}
		if !f.acquired || !f.released || len(row.Account) > 32 || row.Account != f.account || bcrypt.CompareHashAndPassword(f.hash, []byte(row.Password)) != nil {
			t.Fatal("first login would fail")
		}
		raw, _ := json.Marshal(row)
		var fields map[string]any
		if err := json.Unmarshal(raw, &fields); err != nil || len(fields) != 4 || fields["x"] != float64(25) || fields["y"] != float64(182) || fields["account"] != row.Account || fields["password"] != row.Password {
			t.Fatal("unexpected output format")
		}
		c := f.change
		if c.Hero.Gold != "100" || c.Assets.BoundGold != 0 || c.Hero.Cell != sites[0].start.Cell || c.Hero.Map != "003" || c.Hero.PositionRevision != 1 || c.Op.Version != 1 || c.Op.Digest == "" || len(c.Assets.Pets) != n {
			t.Fatal("wrong seed")
		}
		ids := map[string]bool{}
		for i, p := range c.Assets.Pets {
			if ids[p.ID] || p.ID == "" || p.Kind != []int{2, 85, 2}[i] || p.Place != "team" || p.Slot != i || p.HP <= 0 || p.HP != p.MaxHP || p.MP != p.MaxMP || !p.Bound {
				t.Fatal("invalid companion")
			}
			ids[p.ID] = true
		}
	}
}
