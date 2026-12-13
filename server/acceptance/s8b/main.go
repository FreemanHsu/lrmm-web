// Command s8b prepares fresh synthetic accounts for this worktree's
// S8-B and S8-C e2e profile. It cannot upgrade, reset or target another database.
package main

import (
	"context"
	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"flag"
	"fmt"
	"log"
	"os"
	"path/filepath"
	"slices"
	"strings"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"golang.org/x/crypto/bcrypt"
	"lrmm/internal/combat"
	"lrmm/internal/config"
	"lrmm/internal/economy"
	"lrmm/internal/growth"
	"lrmm/internal/maps"
	"lrmm/internal/pets"
	"lrmm/internal/store"
)

const (
	root       = "/Users/jun/.codex/worktrees/server-s7-s8e/lrmm-web"
	outputRoot = root + "/var/s8"
	profile    = root + "/var/s1/e2e"
	socket     = profile + "/socket"
	database   = "lrmm_s1_e2e"
)

type login struct {
	Account  string   `json:"account"`
	Password string   `json:"password"`
	IDs      []string `json:"ids"`
}

type sample struct {
	level, template     int
	start               maps.Position
	kind, weapon, armor int
}

// Each account gets two slots. The second slots of A/B share the 094 anchor.
var plans = [3][2]sample{
	{{30, 0, maps.Position{Map: "082", Layer: 102, Cell: maps.Cell{191, 128}}, 212, 8368, 262},
		{180, 3, maps.Position{Map: "094", Layer: 102, Cell: maps.Cell{59, 53}}, 1911, 6287, 6300}},
	{{70, 1, maps.Position{Map: "087", Layer: 101, Cell: maps.Cell{104, 83}}, 218, 8413, 266},
		{180, 0, maps.Position{Map: "094", Layer: 102, Cell: maps.Cell{59, 53}}, 1911, 6284, 6300}},
	{{125, 2, maps.Position{Map: "074", Layer: 101, Cell: maps.Cell{55, 228}}, 421, 6253, 6245},
		{200, 1, maps.Position{Map: "245", Layer: 102, Cell: maps.Cell{116, 112}}, 2035, 6307, 6300}},
}

func parse(args []string) (string, error) {
	f := flag.NewFlagSet("s8b", flag.ContinueOnError)
	out := f.String("out", "", "private, new accounts.json under "+outputRoot)
	if err := f.Parse(args); err != nil {
		return "", err
	}
	if f.NArg() != 0 || !strings.HasPrefix(*out, outputRoot+"/") || filepath.Clean(*out) != *out || filepath.Base(*out) != "accounts.json" || filepath.Dir(*out) == outputRoot {
		return "", errors.New("invalid high-level fixture options")
	}
	return *out, nil
}

func localPath(path string) error {
	resolved, err := filepath.EvalSymlinks(path)
	if err != nil || resolved != path {
		return errors.New("missing or redirected fixture path")
	}
	return nil
}

func connection() (*pgxpool.Config, error) {
	cwd, err := os.Getwd()
	if err != nil || cwd != root && cwd != root+"/server" {
		return nil, errors.New("run from the designated worktree root or server directory")
	}
	for _, path := range []string{cwd, profile + "/data", socket + "/.s.PGSQL.55437"} {
		if err := localPath(path); err != nil {
			return nil, err
		}
	}
	st, err := os.Lstat(socket + "/.s.PGSQL.55437")
	if err != nil || st.Mode()&os.ModeSocket == 0 {
		return nil, errors.New("dedicated e2e socket required")
	}
	local, err := config.Local(root, "e2e")
	if err != nil {
		return nil, err
	}
	pc, err := pgxpool.ParseConfig(local.DSN)
	if err != nil {
		return nil, err
	}
	c := pc.ConnConfig
	if c.Host != socket || c.Database != database || c.Port != 55437 || c.User != "lrmm_s1" || len(c.Fallbacks) > 0 || c.TLSConfig != nil {
		return nil, errors.New("unexpected database configuration")
	}
	pc.MaxConns = 1
	pc.AfterConnect = func(ctx context.Context, conn *pgx.Conn) error {
		var ok bool
		err := conn.QueryRow(ctx, `SELECT inet_client_addr() IS NULL AND current_database()=$1 AND current_user='lrmm_s1'
            AND current_setting('port')='55437' AND current_setting('data_directory')=$2
            AND current_setting('unix_socket_directories')=$3 AND current_setting('listen_addresses')=''
            AND current_schema()='public'`, database, profile+"/data", socket).Scan(&ok)
		if err != nil || !ok {
			return errors.New("server does not own the isolated e2e profile")
		}
		err = conn.QueryRow(ctx, `SELECT EXISTS(SELECT FROM public.s1_schema WHERE environment=current_database() AND version=1)
            AND count(*)=$1::bigint-1 AND max(version)=$1::bigint FROM public.migrations`, store.Schema).Scan(&ok)
		if err != nil || !ok {
			return errors.New("e2e schema must be migrated by the server first")
		}
		return nil
	}
	return pc, nil
}

func validate() error {
	atlas, err := maps.Load()
	if err != nil {
		return err
	}
	arena := combat.New(atlas)
	for _, pair := range plans {
		for _, s := range pair {
			h := store.Character{Map: s.start.Map, Cell: s.start.Cell, EntryLayer: s.start.Layer, Stats: store.Stats{HP: 100}}
			if !atlas.Valid(s.start) || !slices.ContainsFunc(arena.Visible(h), func(m combat.Monster) bool { return m.Kind == s.kind }) {
				return fmt.Errorf("missing route or encounter %s/%d", h.Map, s.kind)
			}
		}
	}
	return nil
}

// Only AddAccount is permitted to introduce a name. If it reports a collision
// (including an ambiguous write), no lease is ever acquired for that name.
type accountStore interface {
	AddAccount(context.Context, string, []byte) error
	Acquire(context.Context, string, time.Time, time.Time) (int64, error)
	Create(context.Context, string, int64, store.Operation, int, string, string) (store.Character, error)
	Assets(context.Context, string) (store.Assets, error)
	CommitGame(context.Context, []store.Change) error
	Release(context.Context, string, int64, store.Operation) error
}

func fixtureChange(account string, epoch int64, h store.Character, a store.Assets, spec sample) (store.Change, error) {
	if h.Level != 1 || h.Experience != "0" || h.Type != spec.template || h.Gold != "0" || h.Map != "057" || a.Version != 0 || len(a.Pets)+len(a.Bag)+len(a.Gear)+len(a.Skills)+len(a.Quests) != 0 || a.BoundGold != 0 {
		return store.Change{}, errors.New("expected a fresh character")
	}
	points := combat.Gain(&h, combat.NextXP(spec.level-1))
	if points != 3*(spec.level-1) || h.Level != spec.level {
		return store.Change{}, errors.New("invalid growth threshold")
	}
	h.Stats.Str += points / 3
	h.Stats.Aim += points / 3
	h.Stats.Dex += points / 3
	h.Map, h.Cell, h.EntryLayer = spec.start.Map, spec.start.Cell, spec.start.Layer
	h.PositionRevision++
	h.Gold, a.BoundGold = "25000", 25000
	for _, item := range [][2]int{{spec.weapon, 1}, {spec.armor, 1}, {4338, 20}, {4339, 10}} {
		if !economy.AddBound(&a, item[0], item[1]) {
			return store.Change{}, errors.New("unknown fixture item")
		}
	}
	for i, kind := range []int{2, 85, 2} {
		if !pets.Pickup(&a, kind) {
			return store.Change{}, errors.New("invalid companion")
		}
		p := &a.Pets[i]
		p.Place, p.Slot, p.Bound, p.HP, p.MP = "team", i, true, p.MaxHP, p.MaxMP
		for p.Level < h.Level {
			prior := p.Level
			pets.Gain(p, growth.PetNextXP(prior, combat.NextXP))
			if p.Level != prior+1 {
				return store.Change{}, errors.New("companion level mismatch")
			}
		}
	}
	ch := store.Change{Account: account, Epoch: epoch, Now: time.Now().UnixMilli(), Hero: h, Assets: a, Reason: "high_fixture",
		Op: store.Operation{RequestID: "fixture-" + rand.Text(), Kind: "game", CharacterID: h.ID, Slot: h.Slot, SelectionID: 1, Version: a.Version + 1, Result: "S8-B and S8-C 预置高等级边界样本"}}
	raw, err := json.Marshal(ch)
	if err != nil {
		return store.Change{}, err
	}
	hash := sha256.Sum256(raw)
	ch.Op.Digest = hex.EncodeToString(hash[:])
	return ch, nil
}

func prepare(ctx context.Context, db accountStore, pair [2]sample) (row login, err error) {
	row = login{Account: "high_" + rand.Text(), Password: rand.Text()}
	hash, err := bcrypt.GenerateFromPassword([]byte(row.Password), bcrypt.DefaultCost)
	if err != nil {
		return login{}, err
	}
	if err = db.AddAccount(ctx, row.Account, hash); err != nil {
		return login{}, err
	}
	now := time.Now()
	epoch, err := db.Acquire(ctx, row.Account, now, now.Add(time.Minute))
	if err != nil {
		return login{}, err
	}
	account := row.Account
	defer func() {
		cleanup, cancel := context.WithTimeout(context.Background(), 5*time.Second)
		defer cancel()
		err = errors.Join(err, db.Release(cleanup, account, epoch, store.Operation{}))
	}()
	if epoch != 1 {
		return login{}, errors.New("unexpected lease epoch")
	}
	for slot, r := range pair {
		name := "测" + rand.Text()[:11]
		digest := sha256.Sum256([]byte(fmt.Sprintf("create/%d/%d/%s", slot, r.template, name)))
		op := store.Operation{Kind: "create", RequestID: "create-" + rand.Text(), Digest: hex.EncodeToString(digest[:]), Version: 1, SelectionID: 1}
		h, err := db.Create(ctx, account, epoch, op, slot, name, fmt.Sprint(r.template))
		if err != nil {
			return login{}, err
		}
		if h.Slot != slot || h.ID == "" || slices.Contains(row.IDs, h.ID) {
			return login{}, errors.New("unexpected character")
		}
		a, err := db.Assets(ctx, h.ID)
		if err != nil {
			return login{}, err
		}
		ch, err := fixtureChange(account, epoch, h, a, r)
		if err != nil {
			return login{}, err
		}
		if err = db.CommitGame(ctx, []store.Change{ch}); err != nil {
			return login{}, err
		}
		row.IDs = append(row.IDs, h.ID)
	}
	return row, nil
}

func exclusive(dir, name string) (*os.File, error) {
	if err := localPath(dir); err != nil {
		return nil, err
	}
	d, err := os.OpenRoot(dir)
	if err != nil {
		return nil, err
	}
	defer d.Close()
	return d.OpenFile(name, os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0600)
}

func run(ctx context.Context, out string) error {
	if err := validate(); err != nil {
		return err
	}
	pc, err := connection()
	if err != nil {
		return err
	}
	pool, err := pgxpool.NewWithConfig(ctx, pc)
	if err != nil {
		return err
	}
	defer pool.Close()
	if err = pool.Ping(ctx); err != nil {
		return err
	}
	file, err := exclusive(filepath.Dir(out), filepath.Base(out))
	if err != nil {
		return err
	}
	db := store.New(pool)
	rows := make([]login, 0, len(plans))
	for _, pair := range plans {
		row, e := prepare(ctx, db, pair)
		if e != nil {
			err = fmt.Errorf("prepared %d/%d accounts; incomplete fixture", len(rows), len(plans))
			break
		}
		rows = append(rows, row)
	}
	// Return an error on partial setup, preserving the successfully created
	// credentials only in the reserved private file, never in logs.
	return errors.Join(err, json.NewEncoder(file).Encode(rows), file.Sync(), file.Close())
}

func main() {
	opts, err := parse(os.Args[1:])
	if err != nil {
		log.Fatal(err)
	}
	for _, v := range os.Environ() {
		k, _, _ := strings.Cut(v, "=")
		if strings.HasPrefix(k, "PG") {
			if err := os.Unsetenv(k); err != nil {
				log.Fatal(err)
			}
		}
	}
	ctx, cancel := context.WithTimeout(context.Background(), 10*time.Minute)
	defer cancel()
	if err := run(ctx, opts); err != nil {
		log.Fatal(err)
	}
	fmt.Println("S8-B and S8-C: prepared 3 isolated accounts with 2 characters each")
}
