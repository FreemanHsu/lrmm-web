package store

import (
	"context"
	"crypto/sha256"
	"encoding/json"
	"errors"
	"strconv"
	"strings"

	"github.com/jackc/pgx/v5"
)

// Timestamp and transport lease are not part of the frozen quote. This
// comparison is also independent of which participant's confirmation arrived last.
func tradeDigest(order TradeOrder) ([]byte, [2]int) {
	order.At = 0
	for i := range order.Sides {
		order.Sides[i].Epoch = 0
		order.Sides[i].SelectionID = 0
	}
	index := [2]int{0, 1}
	if strings.Compare(order.Sides[0].Account, order.Sides[1].Account) > 0 {
		index = [2]int{1, 0}
		order.Sides[0], order.Sides[1] = order.Sides[1], order.Sides[0]
	}
	raw, _ := json.Marshal(order)
	sum := sha256.Sum256(raw)
	return sum[:], index
}

// CommitTrade accepts only the final server-side quote. The session holds
// both world leases and checks presence, distance, locks, expiry, revision
// and consent before entering here. No inventory or balance comes from it.
func (s *Store) CommitTrade(ctx context.Context, order TradeOrder) ([2]TradeState, error) {
	var empty [2]TradeState
	if order.ID == "" || order.Revision <= 0 || order.Sides[0].Account == order.Sides[1].Account ||
		order.Sides[0].CharacterID == order.Sides[1].CharacterID {
		return empty, rejection("INVALID_TRADE")
	}
	digest, index := tradeDigest(order)
	var plan tradePlan
	err := pgx.BeginFunc(ctx, s.pool, func(tx pgx.Tx) error {
		for _, i := range index {
			side := order.Sides[i]
			if side.Digest == "" || side.RequestID == "" {
				return rejection("INVALID_TRADE")
			}
			if err := lockLease(ctx, tx, side.Account, side.Epoch); err != nil {
				return err
			}
		}
		var replay bool
		err := tx.QueryRow(ctx, "SELECT digest=$2 FROM trade_orders WHERE id=$1", order.ID, digest).Scan(&replay)
		if err == nil {
			if replay {
				return rejection("REPLAY")
			}
			return rejection("ID_CONFLICT")
		}
		if !errors.Is(err, pgx.ErrNoRows) {
			return err
		}
		var before [2]TradeState
		var ids [2]int64
		for _, i := range index {
			side := order.Sides[i]
			op, err := lookup(ctx, tx, side.Account, side.RequestID)
			if err != nil {
				return err
			}
			if op != nil {
				return rejection("ID_CONFLICT")
			}
			hero, err := readCharacter(tx.QueryRow(ctx, characterSQL+" AND c.id::text=$2", side.Account, side.CharacterID))
			if errors.Is(err, pgx.ErrNoRows) {
				return rejection("NOT_OWNED")
			}
			if err != nil {
				return err
			}
			before[i].Hero = hero
			// All progress writers already require this account's locked lease.
			err = tx.QueryRow(ctx, `SELECT character_id,state FROM character_assets
				WHERE character_id=$1::text::bigint FOR UPDATE`, hero.ID).Scan(&ids[i], &before[i].Assets)
			if err != nil {
				return err
			}
		}
		plan, err = planTrade(order, before)
		if err != nil {
			return err
		}
		tag, err := tx.Exec(ctx, `INSERT INTO trade_orders(id,revision,committed_at,digest,record)
			VALUES($1,$2,$3,$4,$5) ON CONFLICT DO NOTHING`, order.ID, order.Revision, order.At, digest, plan.record)
		if err != nil {
			return err
		}
		if tag.RowsAffected() != 1 {
			return rejection("ID_CONFLICT")
		}
		for _, i := range index {
			if err := plan.saveSide(ctx, tx, i, ids[i], order.Sides[i], before[i]); err != nil {
				return err
			}
		}
		if len(plan.moves) > 0 {
			_, err = tx.Exec(ctx, `INSERT INTO trade_moves(trade_id,category,source_id,destination_id,sender,recipient,kind,qty)
				SELECT $1,category,source_id,destination_id,sender,recipient,kind,qty FROM jsonb_to_recordset($2::jsonb)
				AS m(category text,source_id text,destination_id text,sender bigint,recipient bigint,kind int,qty int)`, order.ID, plan.moves)
		}
		return err
	})
	if err != nil {
		return empty, err
	}
	return plan.after, nil
}

func (p *tradePlan) saveSide(ctx context.Context, tx pgx.Tx, i int, id int64, side TradeSide, old TradeState) error {
	out := p.after[i]
	a := out.Assets
	if err := recordItems(ctx, tx, id, a.Version, old.Assets, a, p.items[i]); err != nil {
		return err
	}
	if err := recordPets(ctx, tx, id, a.Version, old.Assets, a, p.pets[i]); err != nil {
		return err
	}
	if old.Hero.Gold != out.Hero.Gold {
		_, err := tx.Exec(ctx, `INSERT INTO gp_ledger(character_id,version,reason,balance_before,balance_after,
			bank_before,bank_after,bound_before,bound_after,bound_bank_before,bound_bank_after)
			VALUES($1,$2,'trade',$3::text::bigint,$4::text::bigint,$5::text::bigint,$5::text::bigint,$6,$6,$7,$7)`,
			id, a.Version, old.Hero.Gold, out.Hero.Gold, a.Bank, a.BoundGold, a.BoundBank)
		if err != nil {
			return err
		}
		if _, err := tx.Exec(ctx, `UPDATE progress SET gold=$2::text::bigint WHERE character_id=$1`, id, out.Hero.Gold); err != nil {
			return err
		}
	}
	if _, err := tx.Exec(ctx, "UPDATE character_assets SET state=$2 WHERE character_id=$1", id, a); err != nil {
		return err
	}
	if err := insertReceipt(ctx, tx, side.Account, side.Epoch, out.Receipt); err != nil {
		return err
	}
	_, err := tx.Exec(ctx, `INSERT INTO trade_sides(trade_id,character_id,version,account,request_id,gp)
		VALUES($1,$2,$3,$4,$5,$6)`, p.record.ID, id, a.Version, side.Account, side.RequestID, side.Offer.GP)
	return err
}

// TradeHistory scopes the lookup in SQL. A guessed order and a missing order
// both return the same empty list. Credentials and request digests are absent.
func (s *Store) TradeHistory(ctx context.Context, actor, id string) ([]TradeRecord, error) {
	who, err := strconv.ParseInt(actor, 10, 64)
	if err != nil || who <= 0 {
		return nil, rejection("NOT_OWNED")
	}
	rows, err := s.pool.Query(ctx, `SELECT o.record FROM trade_sides s JOIN trade_orders o ON o.id=s.trade_id
		WHERE s.character_id=$1 AND ($2::text='' OR o.id=$2) ORDER BY s.version DESC LIMIT 50`, who, id)
	if err != nil {
		return nil, err
	}
	return pgx.CollectRows(rows, pgx.RowTo[TradeRecord])
}
