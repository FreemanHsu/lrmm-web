package store

import (
	"context"
	"crypto/sha256"
	"encoding/json"
	"errors"
	"fmt"
	"maps"
	"os"
	"path/filepath"
	"reflect"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
	"github.com/jackc/pgx/v5/pgxpool"
	"golang.org/x/crypto/bcrypt"
)

// SHA-256 of the actual 001..006 files at main 40c5cf93. A changed baseline
// must not silently redefine which version our synthetic save represents.
var v03Hashes = []string{
	"694ddcde0b91d22871e3001adecb30f66617c2ef32fec002ac3d33eb88b503ad",
	"425e368a4fabc6daa51a7c1269b92fd16df248c21ea3413f47d79892c4870490",
	"005ecfb97924b7c30d620420c8d73c2765c85d8d0c37808f2e7866fee121d175",
	"e518c584278780af5614d7304dd6d28b34d7aab29bba8eb7b0ecf325d7a1d640",
	"afdfe6417297c57d8b0e4b98e6d5107b23bf92d0638c423ff0f9f61815680c61",
	"2a4d275512cdb7dc3f886dfc8c46d2286aedb2fff53908ae77a1d401181459a9",
}

func v03Scripts(t *testing.T) []string {
	t.Helper()
	scripts := make([]string, Schema)
	for i := range scripts {
		raw, err := os.ReadFile(fmt.Sprintf("%03d.sql", i+1))
		check(t, err)
		if i < len(v03Hashes) && fmt.Sprintf("%x", sha256.Sum256(raw)) != v03Hashes[i] {
			t.Fatalf("v0.3 schema %03d changed", i+1)
		}
		scripts[i] = string(raw)
	}
	return scripts
}

// Migrate starts its own transactions. Use a fresh pool whose search_path
// contains only the random schema, including after reset/reconnect.
func v03IsolatedPool(t *testing.T) *pgxpool.Pool {
	t.Helper()
	dsn := os.Getenv("S1_TEST_DSN")
	if dsn == "" {
		t.Skip("S1_TEST_DSN is required for the isolated upgrade rehearsal")
	}
	wd, err := os.Getwd()
	check(t, err)
	base := filepath.Clean(filepath.Join(wd, "../../../var/s1/test"))
	socket := filepath.Join(base, "socket")
	cfg, err := pgxpool.ParseConfig(dsn)
	check(t, err)
	c := cfg.ConnConfig
	if c.Database != "lrmm_s1_test" || c.Host != socket || c.Port != 55437 || c.User != "lrmm_s1" || len(c.Fallbacks) != 0 || c.TLSConfig != nil {
		t.Fatal("upgrade test requires this worktree's isolated S1_TEST_DSN")
	}
	for _, path := range []string{socket + "/.s.PGSQL.55437", base + "/data"} {
		real, err := filepath.EvalSymlinks(path)
		check(t, err)
		if real != path {
			t.Fatal("redirected test cluster")
		}
	}
	name := "upgrade_v03_" + unique() + unique()
	schema := pgx.Identifier{name}.Sanitize()
	c.RuntimeParams = map[string]string{"search_path": name}
	cfg.AfterConnect = func(ctx context.Context, conn *pgx.Conn) error {
		var own bool
		err := conn.QueryRow(ctx, `SELECT current_database()='lrmm_s1_test' AND current_user='lrmm_s1'
            AND inet_client_addr() IS NULL AND current_setting('data_directory')=$1
            AND current_setting('port')='55437' AND current_setting('search_path')=$2`, base+"/data", name).Scan(&own)
		if err != nil {
			return err
		}
		if !own {
			return errors.New("unexpected test database or search path")
		}
		return nil
	}
	pool, err := pgxpool.NewWithConfig(t.Context(), cfg)
	check(t, err)
	t.Cleanup(pool.Close)
	_, err = pool.Exec(t.Context(), "CREATE SCHEMA "+schema)
	check(t, err)
	t.Cleanup(func() {
		ctx, cancel := context.WithTimeout(context.Background(), 15*time.Second)
		defer cancel()
		_, err := pool.Exec(ctx, "DROP SCHEMA "+schema+" CASCADE")
		check(t, err)
	})
	var isolated bool
	check(t, pool.QueryRow(t.Context(), "SELECT current_schemas(false)=ARRAY[$1]::name[] AND to_regclass('accounts') IS NULL", name).Scan(&isolated))
	if !isolated {
		t.Fatal("schema is not empty and isolated")
	}
	return pool
}

func v03Apply(t *testing.T, pool *pgxpool.Pool, scripts []string) {
	t.Helper()
	ctx := t.Context()
	check(t, pgx.BeginFunc(ctx, pool, func(tx pgx.Tx) error {
		if err := migrate(ctx, tx, scripts[0]); err != nil {
			return err
		}
		return upgrade(ctx, tx, scripts[1:])
	}))
}

// This literal is deliberately in the old wire format. Building it with
// today's Assets type would lose the test for previously absent fields.
const v03Save = `{
    "version":6,"auto":true,"points":9,"bank":"400",
    "bag":[{"id":"med","kind":8344,"qty":13,"slot":2},{"id":"permit","kind":4417,"qty":1,"slot":79}],
    "vault":[{"id":"saved","kind":431,"qty":3,"slot":71}],
    "gear":{"weapon":{"id":"sword","kind":5911,"qty":1,"slot":-1},"gloves":{"id":"glove","kind":5917,"qty":1,"slot":-1}},
    "grants":{"gold":true,"pet":true,"quest:138":true},
    "pets":[
        {"id":"high","kind":2,"place":"team","slot":2,"level":115,"xp":1033,"hp":367,"mp":124,"max_hp":734,"max_mp":248,"bonus":4,
        "gear":{"id":"belt","kind":1330,"qty":1,"slot":-1}},
        {"id":"core","kind":85,"place":"pocket","slot":11,"level":3,"xp":0,"hp":0,"mp":0,"max_hp":62,"max_mp":24,"bonus":0,
        "gear":{"id":"","kind":0,"qty":0,"slot":0}},
        {"id":"stored","kind":53,"place":"vault","slot":79,"level":30,"xp":240,"hp":210,"mp":63,"max_hp":224,"max_mp":78,"bonus":1,
        "gear":{"id":"","kind":0,"qty":0,"slot":0}}],
    "pity":{"2":14,"197":24},"mix_skill":3,"skills":{"heal":2,"fireball":3},
    "quests":{"138":2,"139":1},"flags":{"291":1,"292":1,"293":1}
}`

func v03Seed(t *testing.T, pool *pgxpool.Pool) []byte {
	t.Helper()
	ctx := t.Context()
	password := []byte(unique() + unique())
	hash, err := bcrypt.GenerateFromPassword(password, bcrypt.MinCost)
	check(t, err)
	check(t, pgx.BeginFunc(ctx, pool, func(tx pgx.Tx) error {
		if _, err := tx.Exec(ctx, `INSERT INTO accounts(account,password_hash) VALUES ('v03a',$1),('v03b',$1),('v03c',$1)`, hash); err != nil {
			return err
		}
		_, err := tx.Exec(ctx, `INSERT INTO login_leases(account,epoch) SELECT account,4 FROM accounts;
        INSERT INTO characters(account,slot,name,name_key,hero_type,head) VALUES
            ('v03a',2,'旧甲','旧甲',0,8569),('v03b',0,'旧乙','旧乙',1,10719),('v03c',1,'旧丙','旧丙',2,5624);
        INSERT INTO progress(character_id,level,experience,gold,str,dex,aim,luck,hp,mp) VALUES
            (1,20,75389,600,26,15,15,13,272,125),(2,1,0,0,5,6,5,5,100,50),(3,1,0,0,5,5,6,5,100,50);
        INSERT INTO positions(character_id,zone,x,y,entry_layer,position_revision) VALUES
            (1,'003',24,182,103,37),(2,'057',91,110,254,0),(3,'057',91,110,254,0);
        INSERT INTO character_assets(character_id) SELECT id FROM characters;
        INSERT INTO receipts(account,epoch,request_id,digest,kind,version,selection_id,character_id,slot,result)
            SELECT account,4,'create','seed-create','create',2,2,id,slot,'' FROM characters;
        INSERT INTO receipts(account,epoch,request_id,digest,kind,version,selection_id,character_id,slot,result)
            SELECT 'v03a',4,'game-'||n,'seed-'||n,'game',n,3,1,2,'旧操作'||n FROM generate_series(1,6) n;
        INSERT INTO gp_ledger(character_id,version,reason,balance_before,balance_after,bank_before,bank_after)
            VALUES(1,1,'grant',0,1000,0,0),(1,2,'bank_in',1000,600,0,400);
        INSERT INTO reward_grants VALUES(1,'gold',1),(1,'pet',3),(1,'quest:138',5);
        INSERT INTO kill_rewards VALUES('old-kill',1,4);
        INSERT INTO pickups VALUES('old-drop','old-kill',5917,1,1,4,1000);`)
		if err != nil {
			return err
		}
		if _, err := tx.Exec(ctx, "UPDATE character_assets SET state=$1::jsonb WHERE character_id=1", v03Save); err != nil {
			return err
		}
		_, err = tx.Exec(ctx, `INSERT INTO item_ledger(character_id,version,item_id,current_state)
            SELECT 1,4,v->>'id',v||jsonb_build_object('place',place) FROM character_assets a
            CROSS JOIN LATERAL (
                SELECT value AS v,'bag' AS place FROM jsonb_array_elements(state->'bag')
                UNION ALL SELECT value,'vault' FROM jsonb_array_elements(state->'vault')
                UNION ALL SELECT value,key FROM jsonb_each(state->'gear')
                UNION ALL SELECT value->'gear','pet:'||(value->>'id') FROM jsonb_array_elements(state->'pets') WHERE value#>>'{gear,id}'<>''
            ) i WHERE a.character_id=1;
        INSERT INTO pet_ledger(character_id,version,pet_id,current_state)
            SELECT 1,3,value->>'id',value FROM character_assets CROSS JOIN LATERAL jsonb_array_elements(state->'pets') WHERE character_id=1;
        INSERT INTO pet_progress_ledger VALUES(1,4,'{}','{"2":14,"197":24}',0,3);
        INSERT INTO adventure_ledger SELECT 1,6,'quest_start','{"quests":{},"flags":{},"skills":{}}',
            jsonb_build_object('quests',state->'quests','flags',state->'flags','skills',state->'skills'),
            '003','003',24,182,75389 FROM character_assets WHERE character_id=1;`)
		return err
	}))
	return password
}

// Compare all old rows without printing hashes, account material or content.
// 009 adds four nullable GP audit columns without rewriting historical values.
func v03Ledger(t *testing.T, pool *pgxpool.Pool) map[string][32]byte {
	t.Helper()
	out := map[string][32]byte{}
	for _, table := range []string{"accounts", "login_leases", "characters", "positions", "progress", "receipts", "reward_grants", "gp_ledger", "kill_rewards", "pickups", "item_ledger", "pet_ledger", "pet_progress_ledger", "adventure_ledger"} {
		expr := "to_jsonb(r)"
		if table == "login_leases" {
			expr += " - 'disabled'::text"
		}
		if table == "gp_ledger" {
			expr += " - ARRAY['bound_before','bound_after','bound_bank_before','bound_bank_after']::text[]"
		}
		var raw string
		check(t, pool.QueryRow(t.Context(), "SELECT jsonb_agg(doc ORDER BY doc::text)::text FROM (SELECT "+expr+" AS doc FROM "+pgx.Identifier{table}.Sanitize()+" r) d").Scan(&raw))
		out[table] = sha256.Sum256([]byte(raw))
	}
	return out
}

func v03Check(t *testing.T, pool *pgxpool.Pool, want map[string][32]byte, version int) {
	t.Helper()
	ctx := t.Context()
	for table, hash := range v03Ledger(t, pool) {
		if want[table] != hash {
			t.Fatalf("schema %d: old %s rows changed", version, table)
		}
	}
	var ok bool
	check(t, pool.QueryRow(ctx, `SELECT count(*)=$1::bigint-1 AND max(version)=$1::bigint FROM migrations`, version).Scan(&ok))
	if !ok {
		t.Fatalf("expected schema %d", version)
	}
	if version >= 11 {
		check(t, pool.QueryRow(ctx, `SELECT NOT EXISTS(SELECT FROM login_leases WHERE disabled IS DISTINCT FROM false)`).Scan(&ok))
		if !ok {
			t.Fatal("unexpected disabled account on upgrade")
		}
	}
	var expected Assets
	check(t, json.Unmarshal([]byte(v03Save), &expected))
	if version < 9 {
		check(t, pool.QueryRow(ctx, `SELECT state=$1::jsonb FROM character_assets WHERE character_id=1`, v03Save).Scan(&ok))
		if !ok {
			t.Fatal("legacy JSON changed before 009")
		}
	} else {
		check(t, pool.QueryRow(ctx, `SELECT count(*)=3 AND count(*) FILTER (WHERE character_id=1 AND version=6
            AND wallet=600 AND prior=$1::jsonb)=1 AND count(*) FILTER (WHERE character_id IN (2,3)
            AND version=0 AND wallet=0 AND prior->>'bank'='0')=2 FROM binding_openings`, v03Save).Scan(&ok))
		if !ok {
			t.Fatal("migration opening does not match legacy save")
		}
		expected.BoundGold, expected.BoundBank = 600, 400
		for i := range expected.Bag {
			expected.Bag[i].Bound = true
		}
		for i := range expected.Vault {
			expected.Vault[i].Bound = true
		}
		for k, x := range expected.Gear {
			x.Bound = true
			expected.Gear[k] = x
		}
		for i := range expected.Pets {
			p := &expected.Pets[i]
			p.Bound = true
			if p.Gear.ID != "" {
				p.Gear.Bound = true
			}
		}
		check(t, pool.QueryRow(ctx, `SELECT sum(delta)=600 AND sum(bank_delta)=400 AND bool_and(delta+counterpart=0)
            AND bool_and(num_nonnulls(bound_before,bound_after,bound_bank_before,bound_bank_after)=0)
            FROM gp_ledger WHERE character_id=1`).Scan(&ok))
		if !ok {
			t.Fatal("historic GP ledger was backfilled or unbalanced")
		}
	}
	db := New(pool)
	got, err := db.Assets(ctx, "1")
	check(t, err)
	if !reflect.DeepEqual(expected, got) || !validInventory(got) {
		t.Fatalf("schema %d: altered or invalid full owner inventory", version)
	}
	heroes, err := db.List(ctx, "v03a")
	check(t, err)
	if len(heroes) != 1 || heroes[0].Level != 20 || heroes[0].Experience != "75389" || heroes[0].Gold != "600" ||
		heroes[0].Cell != [2]int{24, 182} || heroes[0].Map != "003" || heroes[0].EntryLayer != 103 || heroes[0].PositionRevision != 37 {
		t.Fatal("progress or position projection changed")
	}
	old, err := db.Lookup(ctx, "v03a", "game-6")
	check(t, err)
	if old == nil || old.CharacterID != "1" || old.Kind != "game" || old.Digest != "seed-6" || old.Result != "旧操作6" || old.Version != 6 {
		t.Fatal("lost old replay receipt")
	}
}

func v03Relationships(t *testing.T, pool *pgxpool.Pool) {
	t.Helper()
	ctx := t.Context()
	db := New(pool)
	at := time.Now().Truncate(time.Millisecond)
	var empty bool
	check(t, pool.QueryRow(ctx, `SELECT NOT EXISTS(SELECT FROM social_links) AND NOT EXISTS(SELECT FROM social_blocks)
        AND NOT EXISTS(SELECT FROM social_messages) AND NOT EXISTS(SELECT FROM guilds)
        AND NOT EXISTS(SELECT FROM guild_members) AND NOT EXISTS(SELECT FROM trade_orders)`).Scan(&empty))
	if !empty {
		t.Fatal("fresh social, guild or trade state is not empty")
	}
	social := func(id, action, target string) {
		t.Helper()
		check(t, db.SocialWrite(ctx, id, SocialCommand{RequestID: unique(), Action: action, Target: target}, nil, at))
	}
	social("1", "request", "旧乙")
	social("2", "accept", "旧甲")
	social("1", "block", "旧丙")
	social("2", "deny", "")
	social("3", "request", "旧乙")
	dm := SocialCommand{RequestID: unique(), Action: "send", Target: "旧乙", Channel: "private", Text: "合成测试留言"}
	check(t, db.SocialWrite(ctx, "1", dm, nil, at))
	create := GuildCommand{RequestID: unique(), Action: "create", Title: "复验公会", Text: "测试简介"}
	check(t, db.GuildWrite(ctx, "1", create, at))
	g, err := db.GuildRead(ctx, "1")
	check(t, err)
	if g.Guild == nil {
		t.Fatal("missing guild after create")
	}
	key := g.Current
	check(t, db.GuildWrite(ctx, "1", GuildCommand{RequestID: unique(), Action: "invite", Key: key, Version: g.Guild.Version, Target: "2"}, at))
	check(t, db.GuildWrite(ctx, "2", GuildCommand{RequestID: unique(), Action: "accept", Key: key}, at))
	g, err = db.GuildRead(ctx, "1")
	check(t, err)
	check(t, db.GuildWrite(ctx, "1", GuildCommand{RequestID: unique(), Action: "promote", Key: key, Version: g.Guild.Version, Target: "2"}, at))
	group, membership, err := db.GuildScope(ctx, "1")
	check(t, err)
	if group != key || len(membership) != 2 || membership["1"] == "" || membership["2"] == "" {
		t.Fatal("bad guild membership")
	}
	guildMessage := SocialCommand{RequestID: unique(), Action: "send", Channel: "guild", Group: key, Membership: membership, Text: "合成公会留言"}
	check(t, db.SocialWrite(ctx, "1", guildMessage, []string{"1", "2"}, at))

	pool.Reset()
	check(t, Migrate(ctx, pool))
	db = New(pool)
	check(t, db.GuildWrite(ctx, "1", create, at))
	check(t, db.SocialWrite(ctx, "1", dm, nil, at))
	check(t, db.SocialWrite(ctx, "1", guildMessage, []string{"1", "2"}, at))
	group, again, err := db.GuildScope(ctx, "2")
	check(t, err)
	if group != key || !maps.Equal(again, membership) {
		t.Fatal("guild scope lost after reconnect")
	}
	g, err = db.GuildRead(ctx, "2")
	check(t, err)
	if g.Guild == nil || len(g.Guild.Members) != 2 || g.Guild.Members[0].Role != "leader" || g.Guild.Members[1].Role != "deputy" || g.Guild.Intro != "测试简介" {
		t.Fatal("guild role or detail lost")
	}
	for _, actor := range []string{"1", "2", "3"} {
		v, err := db.SocialRead(ctx, actor, "", again[actor], 0, at)
		check(t, err)
		if actor == "3" {
			if len(v.Messages) != 0 || len(v.Friends) != 0 || len(v.Outgoing) != 1 || v.Outgoing[0].ID != "2" {
				t.Fatal("outsider isolation or pending request changed")
			}
			continue
		}
		if len(v.Messages) != 2 || v.Messages[0].Text != dm.Text || v.Messages[1].Text != guildMessage.Text || len(v.Friends) != 1 {
			t.Fatal("lost or duplicated messages or links")
		}
		if actor == "1" && (v.Friends[0].ID != "2" || len(v.Blocked) != 1 || v.Blocked[0].ID != "3") {
			t.Fatal("friend or block lost")
		}
		if actor == "2" && (v.Friends[0].ID != "1" || !v.DenyStrangers || len(v.Incoming) != 1 || v.Incoming[0].ID != "3") {
			t.Fatal("friend, request or privacy preference lost")
		}
	}
}

func TestV03Upgrade(t *testing.T) {
	scripts := v03Scripts(t)
	if Schema < 10 {
		t.Fatal("v0.3 rehearsal requires guild migration 010 or newer")
	}
	for _, route := range []string{"incremental", "rollback-and-retry"} {
		t.Run(route, func(t *testing.T) {
			ctx := t.Context()
			pool := v03IsolatedPool(t)
			v03Apply(t, pool, scripts[:6])
			password := v03Seed(t, pool)
			want := v03Ledger(t, pool)
			v03Check(t, pool, want, 6)
			var ok bool
			check(t, pool.QueryRow(ctx, `SELECT to_regclass('social_links') IS NULL AND to_regclass('guilds') IS NULL
                AND to_regclass('binding_openings') IS NULL`).Scan(&ok))
			if !ok {
				t.Fatal("fixture did not start at v0.3")
			}
			if route == "incremental" {
				for version := 7; version <= Schema; version++ {
					v03Apply(t, pool, scripts[:version])
					v03Check(t, pool, want, version)
					t.Logf("verified schema %03d, legacy save and ledger intact", version)
				}
			} else {
				// Fail after 009 rewrites the assets but before its marker can
				// commit. The production Migrate transaction must undo 007 and
				// 008 as well. Do not treat an unrelated failure as success.
				_, err := pool.Exec(ctx, `ALTER TABLE migrations ADD CONSTRAINT v03_interrupt CHECK (version<>9)`)
				check(t, err)
				err = Migrate(ctx, pool)
				var pgErr *pgconn.PgError
				if !errors.As(err, &pgErr) || pgErr.Code != "23514" || pgErr.ConstraintName != "v03_interrupt" {
					t.Fatalf("expected injected 009 failure; got %v", err)
				}
				pool.Reset()
				check(t, pool.QueryRow(ctx, `SELECT to_regclass('social_links') IS NULL AND to_regclass('kill_settlements') IS NULL
                    AND to_regclass('binding_openings') IS NULL AND to_regclass('trade_orders') IS NULL`).Scan(&ok))
				if !ok {
					t.Fatal("migration leaked DDL after rollback")
				}
				v03Check(t, pool, want, 6)
				_, err = pool.Exec(ctx, `ALTER TABLE migrations DROP CONSTRAINT v03_interrupt`)
				check(t, err)
				t.Log("injected 009 marker failure rolled back to 006 including data and DDL")
			}
			for range 2 {
				check(t, Migrate(ctx, pool))
				v03Check(t, pool, want, Schema)
			}
			hash, err := New(pool).Password(ctx, "v03a")
			check(t, err)
			check(t, bcrypt.CompareHashAndPassword(hash, password))
			v03Relationships(t, pool)
			v03Check(t, pool, want, Schema)
			t.Logf("schema %03d verified after repeat migrations and reconnect, including relationships and guild", Schema)
		})
	}
}
