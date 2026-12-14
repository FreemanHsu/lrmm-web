"""Synthetic candidate receipts only. No real account IDs, sockets or storage."""
from dataclasses import replace
from itertools import permutations
import unittest

import _paths
from guild_receipt import Receipt, review_receipts
from test_guild_formation import GROUP, QUOTE, YES, NO, PAID, SAVED, UNCHANGED, RESTORED


def sample(i, name='北风'):
    p = GROUP[i]
    body = bytes((200, 0, 0, 31, 0, 12 if not i else 10))
    body += name.encode('gb18030') + b'\x00' + bytes([i+1])*8
    return Receipt(1, p.actor, p.epoch, p.entry, body)


SUCCESS = tuple(sample(i) for i in range(4))
DECLINE = tuple(replace(row, body=b'\xc8\x00\x05') for row in SUCCESS)


def check(rows, votes=YES, *, settled=PAID, relogged=SAVED):
    return review_receipts(QUOTE, votes, rows, settled=settled, relogged=relogged)


class Receipts(unittest.TestCase):
    def test_all_orders_require_every_actor_and_independent_storage(self):
        for order in permutations(SUCCESS):
            self.assertEqual(check(order + order[:1]), 'creation_observed')
        for rows in ((), SUCCESS[:3], SUCCESS[:1]*4, SUCCESS[1:]*2, list(SUCCESS)):
            self.assertEqual(check(rows), 'unconfirmed')
        for stale in (dict(epoch=12), dict(entry=2), dict(actor=True), dict(attempt=2)):
            self.assertEqual(check((replace(SUCCESS[0], **stale),)+SUCCESS[1:]), 'unconfirmed')
        self.assertEqual(check(SUCCESS, relogged=PAID), 'unconfirmed')
        self.assertEqual(check(SUCCESS, settled=UNCHANGED), 'unconfirmed')
        self.assertEqual(check(SUCCESS, YES[:2]), 'unconfirmed')
        self.assertNotIn('body', repr(SUCCESS[0]))

    def test_short_failure_requires_explicit_decline_and_unchanged_assets(self):
        def failed(rows, votes=NO):
            return check(rows, votes, settled=UNCHANGED, relogged=RESTORED)
        self.assertEqual(failed(DECLINE), 'decline_observed')
        self.assertEqual(failed(DECLINE, YES), 'unconfirmed')
        self.assertEqual(failed(DECLINE[:3]+SUCCESS[3:]), 'unconfirmed')
        self.assertEqual(check(DECLINE, NO), 'unconfirmed')
        for code in (0, 1, 2, 3, 4, 6, 255):
            rows = tuple(replace(r, body=bytes([200, 0, code])) for r in DECLINE)
            self.assertEqual(failed(rows), 'unconfirmed')
            self.assertEqual(failed(rows, YES), 'unconfirmed')

    def test_body_size_name_code_rank_and_duplicate_conflict(self):
        first = SUCCESS[0]
        b = first.body
        for body in [b[:i] for i in range(len(b))] + [
                b+b'!', bytearray(b), b[1:], b'\xc8\x01'+b[2:], b[:2]+b'\x05'+b[3:],
                b[:3]+b'\0\0'+b[5:], b[:3]+b'\x20'+b[4:], SUCCESS[1].body,
                sample(0, '西风').body, sample(0, '北\0风').body, sample(0, 'A'*13).body,
                b[:6]+b'\xff'+b[-9:], b[:-9]+b'!'+b[-8:]]:
            self.assertEqual(check((replace(first, body=body),)+SUCCESS[1:]), 'unconfirmed')
        conflict = replace(first, body=b[:-1]+b'!')
        self.assertEqual(check(SUCCESS+(conflict,)), 'unconfirmed')
        self.assertEqual(check((first, replace(SUCCESS[1], body=b))+SUCCESS[2:]), 'unconfirmed')

    def test_fee_branch_is_not_proven_by_a_temporary_badge(self):
        short = (replace(SUCCESS[0], body=b'\xc8\x00\x03'),)+SUCCESS[1:]
        self.assertEqual(check(short), 'unconfirmed')
        unchanged = replace(PAID[0].player, gold=GROUP[0].gold)
        interim = (replace(PAID[0], player=unchanged),)+PAID[1:]
        self.assertEqual(check(SUCCESS, settled=interim), 'unconfirmed')
        self.assertEqual(check(SUCCESS, relogged=RESTORED), 'unconfirmed')
