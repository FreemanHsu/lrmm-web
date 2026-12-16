"""Four synthetic participants, no real names, accounts, sockets or database."""
from dataclasses import replace
from itertools import permutations
import unittest

import _paths
from guild_formation import Founder, Quote, Reply, Result, Observation, review
from guild_view import Member, Roster


GROUP = tuple(Founder(i, 100+i, name, 10+i, 1, 30 if i == 1 else 20,
                      1_000_000 if i == 1 else 40, True)
              for i, name in enumerate('甲乙丙丁', 1))
QUOTE = Quote(1, '北风', 1_000_000, GROUP)
YES = tuple(Reply(1, p.actor, p.epoch, p.entry, True) for p in GROUP[1:])
NO = (replace(YES[0], agreed=False),)
CREATED = Result(1, True, 31)
DECLINED = Result(1, False, 0)


def image(created, relog):
    rows = []
    for p in GROUP:
        balance = p.gold - int(p == GROUP[0] and created) * QUOTE.fee
        observed = replace(p, gold=balance, outside=not created, epoch=p.epoch+2*int(relog))
        members = tuple(Member(other.actor, other.name, other == GROUP[0],
                               not relog or other == p) for other in GROUP)
        roster = Roster(31, QUOTE.name, members, frozenset({'channel'})) if created else None
        rows.append(Observation(observed, roster))
    return tuple(rows)


PAID, SAVED = image(True, False), image(True, True)
UNCHANGED, RESTORED = image(False, False), image(False, True)


def check(replies=YES, result=CREATED, settled=PAID, relogged=SAVED):
    return review(QUOTE, replies, result, settled=settled, relogged=relogged)


class FormationTests(unittest.TestCase):
    def test_quote_and_founder_checks(self):
        for q in (replace(QUOTE, fee=999999), replace(QUOTE, fee=1e6),
                  replace(QUOTE, attempt=True), replace(QUOTE, name=' '),
                  replace(QUOTE, founders=GROUP[:3])):
            with self.assertRaises(ValueError):
                review(q, YES)
        for idx, change in ((0, dict(level=29)), (0, dict(gold=999999)), (1, dict(level=19)),
                            (1, dict(account=1)), (2, dict(actor=101)), (3, dict(name='甲')),
                            (1, dict(outside=False)), (2, dict(entry=True)), (3, dict(gold=-1))):
            group = list(GROUP)
            group[idx] = replace(group[idx], **change)
            with self.assertRaises(ValueError):
                review(replace(QUOTE, founders=tuple(group)), YES)

    def test_orders_and_duplicate_observation(self):
        for votes in permutations(YES):
            self.assertEqual(check(votes + votes[:1], relogged=SAVED[::-1]), 'creation_observed')
        self.assertEqual(check(YES[:1]*3), 'unconfirmed')
        self.assertEqual(check(YES+NO), 'unconfirmed')
        self.assertEqual(check(YES[:2]), 'unconfirmed')

    def test_stale_or_unrelated_replies(self):
        for change in (dict(actor=101), dict(actor=999), dict(attempt=True), dict(attempt=2),
                       dict(epoch=13), dict(entry=2), dict(entry=True), dict(agreed=1)):
            self.assertEqual(check(YES+(replace(YES[0], **change),)), 'unconfirmed')
        for result in (None, Result(1, 1, 31), Result(2, True, 31), Result(1, True, 0),
                       Result(1, True, 41), Result(1, True, True), DECLINED):
            self.assertEqual(check(result=result), 'unconfirmed')

    def test_refusal_requires_explicit_vote_result_and_unchanged_balances(self):
        self.assertEqual(check(NO, DECLINED, UNCHANGED, RESTORED), 'decline_observed')
        for votes in ((), YES, NO+YES):
            self.assertEqual(check(votes, DECLINED, UNCHANGED, RESTORED), 'unconfirmed')
        refund_missing = replace(RESTORED[0], player=replace(RESTORED[0].player, gold=0))
        self.assertEqual(check(NO, DECLINED, UNCHANGED, (refund_missing,)+RESTORED[1:]), 'unconfirmed')
        self.assertEqual(check(NO, None, UNCHANGED, RESTORED), 'unconfirmed')

    def test_no_inference_from_payment_disconnect_or_same_login(self):
        for rows in ((), PAID, SAVED[:3], SAVED[:3]+SAVED[:1]):
            self.assertEqual(check(relogged=rows), 'unconfirmed')
        self.assertEqual(check(settled=()), 'unconfirmed')
        for i, row in enumerate(SAVED):
            for patch in (dict(epoch=GROUP[i].epoch, entry=9), dict(actor=501),
                          dict(account=7), dict(outside=True), dict(gold=row.player.gold+1)):
                updated = replace(row, player=replace(row.player, **patch))
                self.assertEqual(check(relogged=SAVED[:i]+(updated,)+SAVED[i+1:]), 'unconfirmed')
        self.assertEqual(check(settled=UNCHANGED), 'unconfirmed')

    def test_conflicting_guild_roster_or_leader(self):
        r = SAVED[0].roster
        for roster in (None, replace(r, name='另一公会'), replace(r, guild=41),
                       replace(r, members=r.members[:-1]),
                       replace(r, members=tuple(replace(m,leader=m.key==102) for m in r.members)),
                       replace(r, members=tuple(replace(m,leader=True) for m in r.members))):
            rows = (replace(SAVED[0], roster=roster),)+SAVED[1:]
            self.assertEqual(check(relogged=rows), 'unconfirmed')
