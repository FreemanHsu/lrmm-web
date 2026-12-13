package store

import (
	"context"
	"crypto/sha256"
	"encoding/json"
	"errors"
	"regexp"
	"slices"
	"strconv"
	"strings"
	"time"
	"unicode"
	"unicode/utf8"

	"github.com/jackc/pgx/v5"
)

type SocialCommand struct {
	RequestID string `json:"request_id"`
	Action    string `json:"action"`
	Target    string `json:"target"`
	Channel   string `json:"channel"`
	Text      string `json:"text"`
	// The session owns group membership, never the browser.
	Group      string            `json:"-"`
	Membership map[string]string `json:"-"`
}

const (
	publicRetention     = 24 * time.Hour
	restrictedRetention = 30 * publicRetention
	// Serialize chat commits with clears and authorization changes. Identity
	// values alone do not guarantee commit order for a paginated reader.
	socialLock = "SELECT pg_advisory_xact_lock(1739246,7)"
)

var socialRequest = regexp.MustCompile("^[A-Za-z0-9_-]{1,80}$")

func socialText(text string) bool {
	return utf8.ValidString(text) && strings.TrimSpace(text) != "" && utf8.RuneCountInString(text) <= 200 && strings.IndexFunc(text, unicode.IsControl) < 0
}

func socialValidate(c SocialCommand) error {
	if !socialRequest.MatchString(c.RequestID) {
		return rejection("INVALID_REQUEST")
	}
	target := false
	switch c.Action {
	case "request", "accept", "reject", "cancel", "remove", "block", "unblock":
		target = true
	case "deny", "allow", "clear":
	case "send":
		if !socialText(c.Text) {
			return rejection("INVALID_REQUEST")
		}
		switch c.Channel {
		case "world", "nearby", "team", "guild":
		case "private":
			target = true
		case "announcement":
			return rejection("SOCIAL_DENIED")
		default:
			return rejection("INVALID_REQUEST")
		}
	default:
		return rejection("INVALID_REQUEST")
	}
	if c.Action != "send" && (c.Channel != "" || c.Text != "") || !target && c.Target != "" {
		return rejection("INVALID_REQUEST")
	}
	if target {
		if name, _, err := normalizeName(c.Target); err != nil || name != c.Target {
			return rejection("SOCIAL_TARGET")
		}
	}
	return nil
}

// SocialWrite takes a server-authenticated character and, for scoped channels,
// the session's audience snapshot, held stable until this call returns.
func (s *Store) SocialWrite(ctx context.Context, actor string, cmd SocialCommand, audience []string, now time.Time) error {
	if err := socialValidate(cmd); err != nil {
		return err
	}
	a, err := strconv.ParseInt(actor, 10, 64)
	if err != nil || a <= 0 || strconv.FormatInt(a, 10) != actor {
		return rejection("SOCIAL_TARGET")
	}
	// Exclude the derived audience so a retry following a roster change is
	// acknowledged without delivering the message to any new participants.
	data, err := json.Marshal(cmd)
	if err != nil {
		return err
	}
	digest := sha256.Sum256(data)
	return pgx.BeginFunc(ctx, s.pool, func(tx pgx.Tx) error {
		if _, err := tx.Exec(ctx, socialLock); err != nil {
			return err
		}
		var same bool
		err := tx.QueryRow(ctx, `SELECT digest=$3 FROM social_receipts WHERE actor=$1 AND request_id=$2`, a, cmd.RequestID, digest[:]).Scan(&same)
		if err == nil {
			if !same {
				return rejection("ID_CONFLICT")
			}
			return nil
		}
		if !errors.Is(err, pgx.ErrNoRows) {
			return err
		}
		sent := cmd.Action == "send"
		var count int
		if err = tx.QueryRow(ctx, `SELECT count(*) FROM social_receipts WHERE actor=$1 AND sent=$2 AND created_at>$3`, a, sent, now.Add(-10*time.Second)).Scan(&count); err != nil {
			return err
		}
		if count >= 20 || sent && count >= 5 {
			return rejection("RATE_LIMITED")
		}
		var b int64
		if cmd.Target != "" {
			_, key, _ := normalizeName(cmd.Target)
			err = tx.QueryRow(ctx, `SELECT id FROM characters WHERE name_key=$1 AND name=$2`, key, cmd.Target).Scan(&b)
			if errors.Is(err, pgx.ErrNoRows) || a == b {
				return rejection("SOCIAL_TARGET")
			}
			if err != nil {
				return err
			}
		}
		switch cmd.Action {
		case "request", "send":
			if b != 0 {
				var denied bool
				err = tx.QueryRow(ctx, `SELECT EXISTS(SELECT FROM social_blocks WHERE (owner=$1 AND target=$2) OR (owner=$2 AND target=$1))
                    OR ($3 AND EXISTS(SELECT FROM social_settings WHERE actor=$2 AND deny_strangers)
                    AND NOT EXISTS(SELECT FROM social_links WHERE accepted AND `+socialPair+`))`, a, b, sent).Scan(&denied)
				if err != nil {
					return err
				}
				if denied {
					return rejection("SOCIAL_DENIED")
				}
			}
		}
		if sent {
			err = socialSend(ctx, tx, a, b, cmd, audience, now)
		} else {
			err = socialUpdate(ctx, tx, a, b, cmd.Action)
		}
		if err != nil {
			return err
		}
		_, err = tx.Exec(ctx, `INSERT INTO social_receipts(actor,request_id,digest,sent,created_at) VALUES ($1,$2,$3,$4,$5)`, a, cmd.RequestID, digest[:], sent, now)
		return err
	})
}

const socialPair = "((requester=$1 AND recipient=$2) OR (requester=$2 AND recipient=$1))"

func (s *Store) Friends(ctx context.Context, a, b string) (bool, error) {
	var friends bool
	err := s.pool.QueryRow(ctx, `SELECT EXISTS(SELECT FROM social_links WHERE accepted AND `+socialPair+`)`, a, b).Scan(&friends)
	return friends, err
}

func socialUpdate(ctx context.Context, tx pgx.Tx, a, b int64, action string) error {
	var query string
	switch action {
	case "deny", "allow":
		_, err := tx.Exec(ctx, `INSERT INTO social_settings(actor,deny_strangers) VALUES($1,$2)
        ON CONFLICT(actor) DO UPDATE SET deny_strangers=excluded.deny_strangers`, a, action == "deny")
		return err
	case "clear":
		_, err := tx.Exec(ctx, `INSERT INTO social_settings(actor,cleared) VALUES($1,(SELECT coalesce(max(id),0) FROM social_messages))
        ON CONFLICT(actor) DO UPDATE SET cleared=greatest(social_settings.cleared,excluded.cleared)`, a)
		return err
	case "request":
		query = `INSERT INTO social_links(requester,recipient) VALUES($1,$2) ON CONFLICT DO NOTHING`
	case "accept":
		query = `UPDATE social_links SET accepted=true WHERE requester=$2 AND recipient=$1 AND NOT accepted`
	case "reject":
		query = `DELETE FROM social_links WHERE requester=$2 AND recipient=$1 AND NOT accepted`
	case "cancel":
		query = `DELETE FROM social_links WHERE requester=$1 AND recipient=$2 AND NOT accepted`
	case "remove":
		query = `DELETE FROM social_links WHERE accepted AND ` + socialPair
	case "block":
		if _, err := tx.Exec(ctx, `DELETE FROM social_links WHERE `+socialPair, a, b); err != nil {
			return err
		}
		query = `INSERT INTO social_blocks(owner,target) VALUES($1,$2) ON CONFLICT DO NOTHING`
	case "unblock":
		query = `DELETE FROM social_blocks WHERE owner=$1 AND target=$2`
	default:
		return rejection("INVALID_REQUEST")
	}
	tag, err := tx.Exec(ctx, query, a, b)
	if err == nil && tag.RowsAffected() == 0 {
		return rejection("SOCIAL_STATE")
	}
	return err
}

func socialSend(ctx context.Context, tx pgx.Tx, a, b int64, c SocialCommand, audience []string, now time.Time) error {
	ttl := publicRetention
	switch c.Channel {
	case "private":
		ttl = restrictedRetention
		audience = []string{strconv.FormatInt(a, 10), strconv.FormatInt(b, 10)}
	case "world":
		audience = nil
	case "team", "guild":
		ttl = restrictedRetention
		if c.Group == "" {
			return rejection("SOCIAL_DENIED")
		}
	case "nearby":
	default:
		return rejection("SOCIAL_DENIED")
	}
	ids := make([]int64, len(audience))
	keys := make([]string, len(audience))
	for i, id := range audience {
		n, err := strconv.ParseInt(id, 10, 64)
		if err != nil || n <= 0 {
			return rejection("SOCIAL_DENIED")
		}
		ids[i] = n
		if c.Channel == "team" || c.Channel == "guild" {
			keys[i] = c.Membership[id]
			if keys[i] == "" {
				return rejection("SOCIAL_DENIED")
			}
		}
	}
	if c.Channel != "world" && !slices.Contains(ids, a) {
		return rejection("SOCIAL_DENIED")
	}
	var id int64
	err := tx.QueryRow(ctx, `INSERT INTO social_messages(channel,sender,recipient,group_id,body,created_at,expires_at)
        VALUES($1,$2,nullif($3::bigint,0),$4,$5,$6,$7) RETURNING id`, c.Channel, a, b, c.Group, c.Text, now, now.Add(ttl)).Scan(&id)
	if err != nil {
		return err
	}
	if len(ids) > 0 {
		_, err = tx.Exec(ctx, `INSERT INTO social_audience(message_id,actor,membership)
            SELECT $1,actor,membership FROM unnest($2::bigint[],$3::text[]) AS r(actor,membership)`, id, ids, keys)
		if err != nil {
			return err
		}
	}
	return purgeSocial(ctx, tx, now)
}

// Reads always enforce expiry. Reclaim expired rows in bounded batches even
// after a long shutdown, without putting a full backlog on one request.
func purgeSocial(ctx context.Context, tx pgx.Tx, now time.Time) error {
	_, err := tx.Exec(ctx, `DELETE FROM social_messages WHERE id IN
        (SELECT id FROM social_messages WHERE expires_at<=$1 ORDER BY expires_at LIMIT 128)`, now)
	return err
}

// AnnounceTx is reserved for authenticated operators. The caller commits its
// idempotency receipt and audit record in this same transaction.
func AnnounceTx(ctx context.Context, tx pgx.Tx, text string, now time.Time) error {
	if !socialText(text) {
		return rejection("INVALID_REQUEST")
	}
	if _, err := tx.Exec(ctx, socialLock); err != nil {
		return err
	}
	if _, err := tx.Exec(ctx, `INSERT INTO social_messages(channel,body,created_at,expires_at)
        VALUES ('announcement',$1,$2,$3)`, text, now, now.Add(publicRetention)); err != nil {
		return err
	}
	return purgeSocial(ctx, tx, now)
}
