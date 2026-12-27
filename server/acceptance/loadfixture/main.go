// Command loadfixture prepares fresh synthetic accounts for this worktree's
// S7-F e2e profile. It cannot upgrade, reset or target another database.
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
	"strconv"
	"strings"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"golang.org/x/crypto/bcrypt"
	"lrmm/internal/combat"
	"lrmm/internal/config"
	"lrmm/internal/maps"
	"lrmm/internal/pets"
	"lrmm/internal/store"
)

type options struct {
	n, pets     int
	layout, out string
}
type login struct {
	Account  string `json:"account"`
	Password string `json:"password"`
	X        int    `json:"x"`
	Y        int    `json:"y"`
}
type route struct {
	start  maps.Position
	target maps.Cell
}

func parse(args []string) (options, error) {
	var o options
	f := flag.NewFlagSet("loadfixture", flag.ContinueOnError)
	f.IntVar(&o.n, "n", 10, "10, 25, 50, 100, 150, 200 or 300")
	f.IntVar(&o.pets, "pets", 0, "0 or 3")
	f.StringVar(&o.layout, "layout", "same", "same or spread")
	f.StringVar(&o.out, "out", "", "new absolute path under "+outputRoot)
	if err := f.Parse(args); err != nil {
		return o, err
	}
	if f.NArg() != 0 || !slices.Contains([]int{10, 25, 50, 100, 150, 200, 300}, o.n) ||
		o.pets != 0 && o.pets != 3 || o.layout != "same" && o.layout != "spread" ||
		!strings.HasPrefix(o.out, outputRoot+"/") || filepath.Clean(o.out) != o.out {
		return o, errors.New("invalid fixture options or output path")
	}
	return o, nil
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
	port := strconv.Itoa(pgPort)
	socketPath := socket + "/.s.PGSQL." + port
	for _, path := range []string{cwd, profile + "/data", socketPath} {
		if err := localPath(path); err != nil {
			return nil, err
		}
	}
	st, err := os.Lstat(socketPath)
	if err != nil || st.Mode()&os.ModeSocket == 0 {
		return nil, errors.New("dedicated test socket required")
	}
	local, err := config.Local(root, name)
	if err != nil {
		return nil, err
	}
	pc, err := pgxpool.ParseConfig(local.DSN)
	if err != nil {
		return nil, err
	}
	c := pc.ConnConfig
	if c.Host != socket || c.Database != database || c.Port != pgPort || c.User != "lrmm_s1" || len(c.Fallbacks) > 0 || c.TLSConfig != nil {
		return nil, errors.New("unexpected database configuration")
	}
	if name == "candidate" {
		for _, path := range []string{profile + "/cluster.id", root + "/var/s7/fixture.id"} {
			if err := localPath(path); err != nil {
				return nil, err
			}
		}
	}
	pc.MaxConns = 1
	pc.AfterConnect = func(ctx context.Context, conn *pgx.Conn) error {
		var ok bool
		err := conn.QueryRow(ctx, `SELECT inet_client_addr() IS NULL AND current_database()=$1 AND current_user='lrmm_s1'
            AND current_setting('port')=$4 AND current_setting('data_directory')=$2
            AND current_setting('unix_socket_directories')=$3 AND current_setting('listen_addresses')=''
            AND current_schema()='public'`, database, profile+"/data", socket, port).Scan(&ok)
		if err != nil || !ok {
			return errors.New("server does not own the isolated test profile")
		}
		if name == "candidate" {
			var system string
			if err := conn.QueryRow(ctx, "SELECT system_identifier::text FROM pg_control_system()").Scan(&system); err != nil {
				return err
			}
			for _, path := range []string{profile + "/cluster.id", root + "/var/s7/fixture.id"} {
				content, e := os.ReadFile(path)
				if e != nil || strings.TrimSpace(string(content)) != root+" "+system {
					return errors.New("unclaimed test cluster")
				}
			}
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

func routes(layout string) ([]route, error) {
	sites := []route{
		{maps.Position{Map: "003", Layer: 103, Cell: maps.Cell{24, 182}}, maps.Cell{25, 182}},
		{maps.Position{Map: "006", Layer: 103, Cell: maps.Cell{220, 191}}, maps.Cell{221, 191}},
		{maps.Position{Map: "017", Layer: 102, Cell: maps.Cell{117, 45}}, maps.Cell{118, 45}},
		{maps.Position{Map: "014", Layer: 103, Cell: maps.Cell{150, 219}}, maps.Cell{151, 219}},
		{maps.Position{Map: "023", Layer: 104, Cell: maps.Cell{178, 134}}, maps.Cell{179, 134}},
		{maps.Position{Map: "002", Layer: 103, Cell: maps.Cell{94, 139}}, maps.Cell{95, 139}},
		{maps.Position{Map: "025", Layer: 103, Cell: maps.Cell{184, 181}}, maps.Cell{185, 181}},
	}
	if layout == "same" {
		sites = sites[:1]
	}
	atlas, err := maps.Load()
	if err != nil {
		return nil, err
	}
	arena := combat.New(atlas)
	for _, r := range sites {
		for _, step := range [][2]maps.Cell{{r.start.Cell, r.target}, {r.target, r.start.Cell}} {
			at := r.start
			at.Cell = step[0]
			hero := store.Character{Map: at.Map, Cell: at.Cell, EntryLayer: at.Layer, Stats: store.Stats{HP: 100}}
			if !atlas.Valid(at) || !slices.Contains(atlas.Steps(at.Map, at.Cell), step[1]) ||
				!slices.ContainsFunc(arena.Visible(hero), func(m combat.Monster) bool { return arena.CanAttack(hero, m.ID) }) {
				return nil, fmt.Errorf("unusable route on %s at %v", at.Map, at.Cell)
			}
		}
	}
	return sites, nil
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

func fixtureChange(account string, epoch int64, h store.Character, a store.Assets, r route, count int) (store.Change, error) {
	if h.Level != 1 || h.Slot != 0 || h.Gold != "0" || h.Map != "057" || a.Version != 0 || len(a.Pets) != 0 || a.BoundGold != 0 {
		return store.Change{}, errors.New("fixture requires a newly created character")
	}
	h.Map, h.Cell, h.EntryLayer, h.Gold = r.start.Map, r.start.Cell, r.start.Layer, "100"
	h.PositionRevision++
	for i, kind := range []int{2, 85, 2}[:count] {
		if !pets.Pickup(&a, kind) {
			return store.Change{}, errors.New("cannot prepare companion")
		}
		p := &a.Pets[i]
		p.Place, p.Slot, p.HP, p.MP = "team", i, p.MaxHP, p.MaxMP
		p.Bound = true
	}
	ch := store.Change{Account: account, Epoch: epoch, Now: time.Now().UnixMilli(), Hero: h, Assets: a, Reason: "load_fixture",
		Op: store.Operation{RequestID: "fixture-" + rand.Text(), Kind: "game", CharacterID: h.ID, Slot: h.Slot, SelectionID: 1, Version: a.Version + 1, Result: "S7-F 模拟角色"}}
	raw, err := json.Marshal(ch)
	if err != nil {
		return store.Change{}, err
	}
	hash := sha256.Sum256(raw)
	ch.Op.Digest = hex.EncodeToString(hash[:])
	return ch, nil
}

func prepare(ctx context.Context, db accountStore, r route, count int) (row login, err error) {
	row = login{Account: "load_" + rand.Text(), Password: rand.Text(), X: r.target[0], Y: r.target[1]}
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
		return login{}, errors.New("unexpected fixture lease epoch")
	}
	name := "测" + rand.Text()[:11]
	digest := sha256.Sum256([]byte("create/0/0/" + name))
	op := store.Operation{Kind: "create", RequestID: "create-" + rand.Text(), Digest: hex.EncodeToString(digest[:]), Version: 1, SelectionID: 1}
	h, err := db.Create(ctx, account, epoch, op, 0, name, "0")
	if err != nil {
		return login{}, err
	}
	a, err := db.Assets(ctx, h.ID)
	if err != nil {
		return login{}, err
	}
	ch, err := fixtureChange(account, epoch, h, a, r, count)
	if err != nil {
		return login{}, err
	}
	if err = db.CommitGame(ctx, []store.Change{ch}); err != nil {
		return login{}, err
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

func run(ctx context.Context, o options) error {
	sites, err := routes(o.layout)
	if err != nil {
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
	file, err := exclusive(filepath.Dir(o.out), filepath.Base(o.out))
	if err != nil {
		return err
	}
	db := store.New(pool)
	rows := make([]login, 0, o.n)
	for i := range o.n {
		row, e := prepare(ctx, db, sites[(i/2)%len(sites)], o.pets)
		if e != nil {
			err = fmt.Errorf("prepared %d/%d accounts; incomplete fixture", len(rows), o.n)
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
	fmt.Printf("created %d isolated test accounts (%s, %d companions)\n", opts.n, opts.layout, opts.pets)
}
