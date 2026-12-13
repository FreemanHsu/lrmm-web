package store

import (
	"context"
	"slices"
	"strconv"
	"time"

	"github.com/jackc/pgx/v5"
)

type SocialContact struct {
	ID     string `json:"id"`
	Name   string `json:"name"`
	Online bool   `json:"online"`
}

type SocialMessage struct {
	ID      string `json:"id"`
	Channel string `json:"channel"`
	From    string `json:"from"`
	To      string `json:"to"`
	Text    string `json:"text"`
	At      int64  `json:"at"`
}

type SocialView struct {
	Friends       []SocialContact `json:"friends"`
	Incoming      []SocialContact `json:"incoming"`
	Outgoing      []SocialContact `json:"outgoing"`
	Blocked       []SocialContact `json:"blocked"`
	DenyStrangers bool            `json:"deny_strangers"`
	Messages      []SocialMessage `json:"messages"`
	More          bool            `json:"more"`
}

// team and guild are the viewer's current admission nonces, not group IDs.
// Read in one snapshot so a block cannot split the roster and its messages.
func (s *Store) SocialRead(ctx context.Context, actor, team, guild string, before int64, now time.Time) (SocialView, error) {
	var view SocialView
	a, err := strconv.ParseInt(actor, 10, 64)
	if err != nil || a <= 0 || before < 0 {
		return view, rejection("INVALID_REQUEST")
	}
	view.Friends = []SocialContact{}
	view.Incoming = []SocialContact{}
	view.Outgoing = []SocialContact{}
	view.Blocked = []SocialContact{}
	view.Messages = []SocialMessage{}
	err = pgx.BeginTxFunc(ctx, s.pool, pgx.TxOptions{IsoLevel: pgx.RepeatableRead, AccessMode: pgx.ReadOnly}, func(tx pgx.Tx) error {
		var cleared int64
		err := tx.QueryRow(ctx, `SELECT coalesce(s.deny_strangers,false),coalesce(s.cleared,0)
            FROM characters c LEFT JOIN social_settings s ON s.actor=c.id WHERE c.id=$1`, a).Scan(&view.DenyStrangers, &cleared)
		if err != nil {
			return err
		}
		rows, err := tx.Query(ctx, `SELECT c.id::text,c.name,r.kind FROM (
            SELECT CASE WHEN requester=$1 THEN recipient ELSE requester END AS id,
                CASE WHEN accepted THEN 'friend' WHEN requester=$1 THEN 'outgoing' ELSE 'incoming' END AS kind
            FROM social_links WHERE requester=$1 OR recipient=$1
            UNION ALL SELECT target,'blocked' FROM social_blocks WHERE owner=$1
        ) r JOIN characters c USING(id) ORDER BY c.id`, a)
		if err != nil {
			return err
		}
		var contact SocialContact
		var kind string
		_, err = pgx.ForEachRow(rows, []any{&contact.ID, &contact.Name, &kind}, func() error {
			switch kind {
			case "friend":
				view.Friends = append(view.Friends, contact)
			case "incoming":
				view.Incoming = append(view.Incoming, contact)
			case "outgoing":
				view.Outgoing = append(view.Outgoing, contact)
			case "blocked":
				view.Blocked = append(view.Blocked, contact)
			}
			return nil
		})
		if err != nil {
			return err
		}
		rows, err = tx.Query(ctx, socialHistory, a, team, guild, before, now, cleared)
		if err != nil {
			return err
		}
		var msg SocialMessage
		var at time.Time
		_, err = pgx.ForEachRow(rows, []any{&msg.ID, &msg.Channel, &msg.From, &msg.To, &msg.Text, &at}, func() error {
			if len(view.Messages) == 50 {
				view.More = true
			} else {
				msg.At = at.UnixMilli()
				view.Messages = append(view.Messages, msg)
			}
			return nil
		})
		return err
	})
	if err != nil {
		return SocialView{}, err
	}
	slices.Reverse(view.Messages)
	return view, nil
}

// Limit each disjoint indexed stream only after checking visibility, so
// unrelated traffic cannot leak through page sizes or the "more" flag.
const socialHistory = `
WITH visible AS (
    (SELECT m.* FROM social_messages m
        WHERE channel IN ('world','announcement')
        AND m.id>$6 AND ($4::bigint=0 OR m.id<$4) AND expires_at>$5
        AND NOT EXISTS(SELECT FROM social_blocks WHERE owner=$1 AND target=m.sender)
        ORDER BY m.id DESC LIMIT 51)
    UNION ALL
    (SELECT m.* FROM social_audience r JOIN social_messages m ON m.id=r.message_id
        WHERE r.actor=$1 AND r.message_id>$6 AND ($4::bigint=0 OR r.message_id<$4) AND expires_at>$5
        AND (channel IN ('private','nearby') OR
            (channel='team' AND $2::text<>'' AND r.membership=$2) OR
            (channel='guild' AND $3::text<>'' AND r.membership=$3))
        AND NOT EXISTS(SELECT FROM social_blocks WHERE owner=$1 AND target=m.sender)
        ORDER BY r.message_id DESC LIMIT 51)
)
SELECT m.id::text,m.channel,coalesce(f.name,'系统'),coalesce(t.name,''),m.body,m.created_at
FROM visible m LEFT JOIN characters f ON f.id=m.sender LEFT JOIN characters t ON t.id=m.recipient
ORDER BY m.id DESC LIMIT 51`
