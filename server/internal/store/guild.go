package store

import (
	"context"
	"crypto/rand"
	"crypto/sha256"
	"encoding/json"
	"errors"
	"regexp"
	"strconv"
	"strings"
	"time"
	"unicode"
	"unicode/utf8"

	"github.com/jackc/pgx/v5"
)

type GuildCard struct {
	ID    string `json:"id"`
	Name  string `json:"name"`
	Intro string `json:"intro"`
	Count int    `json:"count"`
}
type GuildMember struct {
	ID     string `json:"id"`
	Name   string `json:"name"`
	Role   string `json:"role"`
	Online bool   `json:"online"`
}
type GuildDetail struct {
	ID         string        `json:"id"`
	Name       string        `json:"name"`
	Intro      string        `json:"intro"`
	Notice     string        `json:"notice"`
	Version    int64         `json:"version"`
	Members    []GuildMember `json:"members"`
	Applicants []GuildMember `json:"applicants"`
	Invited    []GuildMember `json:"invited"`
}
type GuildView struct {
	Self         string       `json:"self"`
	Current      string       `json:"current"`
	Directory    []GuildCard  `json:"directory"`
	Invitations  []GuildCard  `json:"invitations"`
	Applications []GuildCard  `json:"applications"`
	Guild        *GuildDetail `json:"guild"`
}

type GuildCommand struct {
	RequestID  string `json:"request_id"`
	Action     string `json:"action"`
	Key        string `json:"key"`
	Target     string `json:"target"`
	TargetName string `json:"target_name"`
	Title      string `json:"title"`
	Text       string `json:"text"`
	Version    int64  `json:"version"`
}

const guildRole = "CASE WHEN g.leader_id=m.actor THEN 'leader' WHEN m.deputy THEN 'deputy' ELSE 'member' END"

// Directory cards are public. Notices and the roster are member-only.
// Pending names are visible only to those who can act on them.
func (s *Store) GuildRead(ctx context.Context, actor string) (GuildView, error) {
	id, err := guildID(actor)
	if err != nil {
		return GuildView{}, err
	}
	v := GuildView{Self: actor, Directory: []GuildCard{}, Invitations: []GuildCard{}, Applications: []GuildCard{}}
	err = pgx.BeginTxFunc(ctx, s.pool, pgx.TxOptions{IsoLevel: pgx.RepeatableRead, AccessMode: pgx.ReadOnly}, func(tx pgx.Tx) error {
		rows, err := tx.Query(ctx, `SELECT g.id,g.name,g.intro,(SELECT count(*) FROM guild_members m WHERE m.guild_id=g.id),
            CASE WHEN p.invited THEN 'invite' WHEN NOT p.invited THEN 'apply' ELSE '' END
            FROM guilds g LEFT JOIN guild_pending p ON p.guild_id=g.id AND p.actor=$1 ORDER BY g.name_key`, id)
		if err != nil {
			return err
		}
		var card GuildCard
		var pending string
		_, err = pgx.ForEachRow(rows, []any{&card.ID, &card.Name, &card.Intro, &card.Count, &pending}, func() error {
			v.Directory = append(v.Directory, card)
			switch pending {
			case "invite":
				v.Invitations = append(v.Invitations, card)
			case "apply":
				v.Applications = append(v.Applications, card)
			}
			return nil
		})
		if err != nil {
			return err
		}
		g := &GuildDetail{Members: []GuildMember{}, Applicants: []GuildMember{}, Invited: []GuildMember{}}
		var manage bool
		err = tx.QueryRow(ctx, `SELECT g.id,g.name,g.intro,g.notice,g.version,(g.leader_id=m.actor OR m.deputy)
            FROM guilds g JOIN guild_members m ON g.id=m.guild_id WHERE m.actor=$1`, id).
			Scan(&g.ID, &g.Name, &g.Intro, &g.Notice, &g.Version, &manage)
		if errors.Is(err, pgx.ErrNoRows) {
			return nil
		}
		if err != nil {
			return err
		}
		v.Current, v.Guild = g.ID, g
		rows, err = tx.Query(ctx, `SELECT m.actor::text,c.name,`+guildRole+` FROM guild_members m
            JOIN characters c ON c.id=m.actor JOIN guilds g ON g.id=m.guild_id
            WHERE m.guild_id=$1 ORDER BY m.admission`, g.ID)
		if err != nil {
			return err
		}
		var member GuildMember
		_, err = pgx.ForEachRow(rows, []any{&member.ID, &member.Name, &member.Role}, func() error {
			g.Members = append(g.Members, member)
			return nil
		})
		if err != nil || !manage {
			return err
		}
		rows, err = tx.Query(ctx, `SELECT p.actor::text,c.name,p.invited FROM guild_pending p
            JOIN characters c ON c.id=p.actor WHERE p.guild_id=$1 ORDER BY p.actor`, g.ID)
		if err != nil {
			return err
		}
		var invited bool
		member = GuildMember{}
		_, err = pgx.ForEachRow(rows, []any{&member.ID, &member.Name, &invited}, func() error {
			if invited {
				g.Invited = append(g.Invited, member)
			} else {
				g.Applicants = append(g.Applicants, member)
			}
			return nil
		})
		return err
	})
	if err != nil {
		return GuildView{}, err
	}
	return v, nil
}

// A new admission always gets a distinct chat scope. The nonce is server-only,
// stable across reconnects, role changes and transfers of leadership.
func (s *Store) GuildScope(ctx context.Context, actor string) (string, map[string]string, error) {
	id, err := guildID(actor)
	if err != nil {
		return "", nil, err
	}
	rows, err := s.pool.Query(ctx, `SELECT m.guild_id,m.actor::text,m.membership||':'||m.admission::text
        FROM guild_members me JOIN guild_members m USING(guild_id) WHERE me.actor=$1`, id)
	if err != nil {
		return "", nil, err
	}
	var group, who, nonce string
	var keys map[string]string
	_, err = pgx.ForEachRow(rows, []any{&group, &who, &nonce}, func() error {
		if keys == nil {
			keys = map[string]string{}
		}
		keys[who] = nonce
		return nil
	})
	if err != nil {
		return "", nil, err
	}
	return group, keys, nil
}

var guildRequest = regexp.MustCompile("^[A-Za-z0-9_-]{1,80}$")

func guildID(value string) (int64, error) {
	id, err := strconv.ParseInt(value, 10, 64)
	if err != nil || id < 1 || strconv.FormatInt(id, 10) != value {
		return 0, rejection("GUILD_TARGET")
	}
	return id, nil
}

func validGuildCommand(c GuildCommand) error {
	if !guildRequest.MatchString(c.RequestID) || !utf8.ValidString(c.Text) || utf8.RuneCountInString(c.Text) > 120 ||
		strings.IndexFunc(c.Text, unicode.IsControl) >= 0 {
		return rejection("INVALID_REQUEST")
	}
	if c.Action != "create" && c.Title != "" || c.Action != "create" && c.Action != "notice" && c.Action != "intro" && c.Text != "" {
		return rejection("INVALID_REQUEST")
	}
	if c.Action != "create" && !guildRequest.MatchString(c.Key) {
		return rejection("INVALID_REQUEST")
	}
	if c.Action != "invite" && c.TargetName != "" {
		return rejection("INVALID_REQUEST")
	}
	switch c.Action {
	case "create":
		if c.Key != "" || c.Version != 0 || c.Target != "" {
			return rejection("INVALID_REQUEST")
		}
		if _, _, err := normalizeName(c.Title); err != nil {
			return rejection("GUILD_NAME")
		}
	case "apply", "withdraw", "accept", "decline":
		if c.Target != "" || c.Version != 0 {
			return rejection("INVALID_REQUEST")
		}
	case "notice", "intro", "leave", "disband":
		if c.Target != "" {
			return rejection("INVALID_REQUEST")
		}
	case "invite":
		if (c.Target == "") == (c.TargetName == "") {
			return rejection("GUILD_TARGET")
		}
		if c.TargetName != "" {
			if name, _, err := normalizeName(c.TargetName); err != nil || name != c.TargetName {
				return rejection("GUILD_TARGET")
			}
		}
	case "approve", "reject", "revoke", "kick", "promote", "demote", "transfer":
		if c.Target == "" {
			return rejection("GUILD_TARGET")
		}
	default:
		return rejection("INVALID_REQUEST")
	}
	if c.Target != "" {
		_, err := guildID(c.Target)
		return err
	}
	return nil
}

// Low-frequency guild mutations use one transaction lock. This orders joins
// against approvals in other guilds, including withdrawal of pending offers.
func (s *Store) GuildWrite(ctx context.Context, actor string, c GuildCommand, now time.Time) error {
	id, err := guildID(actor)
	if err != nil {
		return err
	}
	if err := validGuildCommand(c); err != nil {
		return err
	}
	data, err := json.Marshal(c)
	if err != nil {
		return err
	}
	sum := sha256.Sum256(data)
	return pgx.BeginFunc(ctx, s.pool, func(tx pgx.Tx) error {
		if _, err := tx.Exec(ctx, "SELECT pg_advisory_xact_lock(1739246,10)"); err != nil {
			return err
		}
		var same bool
		err := tx.QueryRow(ctx, `SELECT digest=$3 FROM guild_receipts WHERE actor=$1 AND request_id=$2`, id, c.RequestID, sum[:]).Scan(&same)
		if err == nil {
			if !same {
				return rejection("ID_CONFLICT")
			}
			return nil
		}
		if !errors.Is(err, pgx.ErrNoRows) {
			return err
		}
		if err := applyGuild(ctx, tx, id, c); err != nil {
			return err
		}
		_, err = tx.Exec(ctx, `INSERT INTO guild_receipts(actor,request_id,digest,created_at) VALUES($1,$2,$3,$4)`, id, c.RequestID, sum[:], now)
		return err
	})
}
func applyGuild(ctx context.Context, tx pgx.Tx, actor int64, c GuildCommand) error {
	var current, role string
	var version int64
	err := tx.QueryRow(ctx, `SELECT g.id,g.version,`+guildRole+` FROM guild_members m JOIN guilds g ON g.id=m.guild_id
        WHERE m.actor=$1`, actor).Scan(&current, &version, &role)
	if err != nil && !errors.Is(err, pgx.ErrNoRows) {
		return err
	}
	switch c.Action {
	case "create", "apply", "withdraw", "accept", "decline":
		if current != "" {
			return rejection("GUILD_STATE")
		}
		if c.Action == "create" {
			name, key, err := normalizeName(c.Title)
			if err != nil {
				return rejection("GUILD_NAME")
			}
			id := rand.Text()
			tag, err := tx.Exec(ctx, `INSERT INTO guilds(id,name,name_key,leader_id,intro)
                VALUES($1,$2,$3,$4,$5) ON CONFLICT(name_key) DO NOTHING`, id, name, key, actor, c.Text)
			if err != nil {
				return err
			}
			if tag.RowsAffected() != 1 {
				return rejection("GUILD_NAME_TAKEN")
			}
			return admitGuild(ctx, tx, id, actor)
		}
		var exists bool
		if err := tx.QueryRow(ctx, "SELECT EXISTS(SELECT FROM guilds WHERE id=$1)", c.Key).Scan(&exists); err != nil {
			return err
		}
		if !exists {
			return rejection("GUILD_STATE")
		}
		switch c.Action {
		case "apply":
			err = proposeGuild(ctx, tx, c.Key, actor, false)
		case "withdraw":
			err = resolveGuild(ctx, tx, c.Key, actor, false, false)
		case "accept", "decline":
			err = resolveGuild(ctx, tx, c.Key, actor, true, c.Action == "accept")
		}
	default:
		if current != c.Key {
			return rejection("GUILD_DENIED")
		}
		if version != c.Version {
			return rejection("STALE_GUILD")
		}
		if c.Action == "disband" {
			if role != "leader" {
				return rejection("GUILD_DENIED")
			}
			_, err := tx.Exec(ctx, "DELETE FROM guilds WHERE id=$1", current)
			return err
		}
		err = manageGuild(ctx, tx, actor, role, c)
	}
	if err != nil {
		return err
	}
	_, err = tx.Exec(ctx, "UPDATE guilds SET version=version+1 WHERE id=$1", c.Key)
	return err
}

func proposeGuild(ctx context.Context, tx pgx.Tx, key string, actor int64, invited bool) error {
	tag, err := tx.Exec(ctx, `INSERT INTO guild_pending(guild_id,actor,invited)
        SELECT $1,$2::bigint,$3 WHERE NOT EXISTS(SELECT FROM guild_members WHERE actor=$2)
        ON CONFLICT DO NOTHING`, key, actor, invited)
	if err == nil && tag.RowsAffected() != 1 {
		return rejection("GUILD_STATE")
	}
	return err
}

func resolveGuild(ctx context.Context, tx pgx.Tx, key string, actor int64, invited, join bool) error {
	tag, err := tx.Exec(ctx, `DELETE FROM guild_pending WHERE guild_id=$1 AND actor=$2 AND invited=$3`, key, actor, invited)
	if err != nil {
		return err
	}
	if tag.RowsAffected() != 1 {
		return rejection("GUILD_STATE")
	}
	if join {
		return admitGuild(ctx, tx, key, actor)
	}
	return nil
}

func admitGuild(ctx context.Context, tx pgx.Tx, key string, actor int64) error {
	tag, err := tx.Exec(ctx, `INSERT INTO guild_members(guild_id,actor) VALUES ($1,$2) ON CONFLICT(actor) DO NOTHING`, key, actor)
	if err != nil {
		return err
	}
	if tag.RowsAffected() != 1 {
		return rejection("GUILD_STATE")
	}
	// The accepted offer is already gone. Any other guild whose pending list
	// changed must invalidate its managers' open menus as well.
	_, err = tx.Exec(ctx, `WITH removed AS (DELETE FROM guild_pending WHERE actor=$1 RETURNING guild_id)
        UPDATE guilds SET version=version+1 WHERE id IN (SELECT guild_id FROM removed)`, actor)
	return err
}

func manageGuild(ctx context.Context, tx pgx.Tx, actor int64, role string, c GuildCommand) error {
	if c.Action == "leave" {
		if role == "leader" {
			return rejection("GUILD_DENIED")
		}
		_, err := tx.Exec(ctx, "DELETE FROM guild_members WHERE actor=$1", actor)
		return err
	}
	if role == "member" {
		return rejection("GUILD_DENIED")
	}
	if role == "deputy" {
		switch c.Action {
		case "notice", "invite", "revoke", "approve", "reject", "kick":
		default:
			return rejection("GUILD_DENIED")
		}
	}
	switch c.Action {
	case "intro":
		_, err := tx.Exec(ctx, "UPDATE guilds SET intro=$2 WHERE id=$1", c.Key, c.Text)
		return err
	case "notice":
		_, err := tx.Exec(ctx, "UPDATE guilds SET notice=$2 WHERE id=$1", c.Key, c.Text)
		return err
	}
	var target int64
	var err error
	if c.TargetName != "" {
		_, key, _ := normalizeName(c.TargetName)
		err = tx.QueryRow(ctx, "SELECT id FROM characters WHERE name_key=$1 AND name=$2", key, c.TargetName).Scan(&target)
	} else {
		target, err = guildID(c.Target)
		if err != nil {
			return err
		}
		err = tx.QueryRow(ctx, "SELECT id FROM characters WHERE id=$1", target).Scan(&target)
	}
	if errors.Is(err, pgx.ErrNoRows) || target == actor {
		return rejection("GUILD_TARGET")
	}
	if err != nil {
		return err
	}
	switch c.Action {
	case "invite":
		return proposeGuild(ctx, tx, c.Key, target, true)
	case "revoke":
		return resolveGuild(ctx, tx, c.Key, target, true, false)
	case "approve", "reject":
		return resolveGuild(ctx, tx, c.Key, target, false, c.Action == "approve")
	}
	var other string
	err = tx.QueryRow(ctx, `SELECT `+guildRole+` FROM guild_members m JOIN guilds g ON g.id=m.guild_id
        WHERE m.guild_id=$1 AND m.actor=$2`, c.Key, target).Scan(&other)
	if errors.Is(err, pgx.ErrNoRows) {
		return rejection("GUILD_TARGET")
	}
	if err != nil {
		return err
	}
	if other == "leader" || (role == "deputy" && other != "member") {
		return rejection("GUILD_DENIED")
	}
	switch c.Action {
	case "kick":
		_, err = tx.Exec(ctx, "DELETE FROM guild_members WHERE actor=$1", target)
	case "promote", "demote":
		promote := c.Action == "promote"
		if promote == (other == "deputy") {
			return rejection("GUILD_STATE")
		}
		_, err = tx.Exec(ctx, "UPDATE guild_members SET deputy=$2 WHERE actor=$1", target, promote)
	case "transfer":
		if _, err = tx.Exec(ctx, "UPDATE guild_members SET deputy=false WHERE actor=$1", target); err != nil {
			return err
		}
		_, err = tx.Exec(ctx, "UPDATE guilds SET leader_id=$2 WHERE id=$1", c.Key, target)
	default:
		return rejection("INVALID_REQUEST")
	}
	return err
}
