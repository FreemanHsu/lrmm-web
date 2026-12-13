"""Synthetic roster snapshots. No account material and no writes."""
import _paths
from dataclasses import replace
import unittest

from guild_view import GuildView, Member, Roster, Invitation

A = Member(1, '甲', True, True)
B = Member(2, '乙', False, True)
AB = Roster(9, '测试', (A, B), frozenset({'channel', 'transfer', 'invite'}))
INVITE = Invitation(71, 3, 9, '测试', '甲')


class Projection(unittest.TestCase):
    def setUp(self):
        self.a = GuildView(4, 1, 1, '甲')
        self.b = GuildView(4, 1, 2, '乙')
        self.c = GuildView(4, 1, 3, '丙')
        self.sa, self.sb, self.sc = (v.binding()[:3] for v in (self.a, self.b, self.c))
        self.assertTrue(self.a.replace(self.sa, 1, roster=AB))
        self.assertTrue(self.b.replace(self.sb, 1, roster=replace(AB, grants=frozenset({'channel','leave'}))))
        self.assertTrue(self.c.replace(self.sc, 1))

    def test_filtered_channel_and_frozen_receipts(self):
        for v in self.a, self.b, self.c:
            r = v.binding()
            for args in [(8, 1, 1), (9, 3, 1), (9, True, 1), (9, 1, True)]:
                self.assertFalse(v.receive(r, *args, '拒绝'))
            self.assertEqual(v.receive(r, 9, 1, 1, '公会频道'), v is not self.c)
            self.assertFalse(v.receive(r, 9, 2, 1, '重复'))
        self.assertEqual(set(self.c.public()), {'epoch','entry_generation','revision','mode','owner'})
        self.assertNotIn('key', str(self.b.public()))
        self.b.public()['members'].clear()
        self.assertEqual(len(self.b.public()['members']), 2)
        self.assertFalse(self.b.permits(self.b.binding(), 'transfer'))
        self.assertFalse(self.a.permits(self.a.binding(), 'leave'))
        self.assertFalse(self.a.permits((4, 1, True, 1), 'transfer'))
        for i in range(2, 51):
            self.assertTrue(self.b.receive(self.b.binding(), 9, 1, i, '消息'))
        self.assertEqual(len(self.b.public()['messages']), 32)
        self.assertFalse(self.b.receive(self.b.binding(), 9, 1, 1, '太迟'))

    def test_transfer_demotes_leader_and_invalidates_competing_leave(self):
        a, b = self.a.binding(), self.b.binding()
        self.assertTrue(self.a.permits(a, 'transfer'))
        self.assertTrue(self.b.permits(b, 'leave'))
        members = (replace(A, leader=False), replace(B, leader=True))
        self.assertTrue(self.a.receive(a, 9, 1, 1, '旧消息'))
        self.assertTrue(self.a.replace(self.sa, 2, roster=Roster(9, '测试', members, frozenset({'leave'}))))
        self.assertTrue(self.b.replace(self.sb, 2, roster=replace(AB, members=members)))
        self.assertFalse(self.a.permits(a, 'transfer'))
        self.assertFalse(self.a.permits(self.a.binding(), 'transfer'))
        self.assertFalse(self.b.permits(b, 'leave'))
        self.assertTrue(self.b.permits(self.b.binding(), 'transfer'))
        self.assertFalse(self.a.receive(a, 9, 2, 2, '晚到'))
        self.assertFalse(self.a.receive(self.a.binding(), 9, 2, 2, '未授权'))
        self.assertEqual(self.a.public()['messages'], [])
        self.assertFalse(self.b.replace(self.sb, 1))
        self.assertEqual(self.b.mode, 'member')
        self.assertTrue(self.a.replace(self.sa, 3))
        self.assertNotIn('members', self.a.public())

    def test_revoke_and_late_accept(self):
        self.assertTrue(self.c.replace(self.sc, 2, invitation=INVITE))
        stale = self.c.binding()
        self.assertTrue(self.c.matches_invitation(stale, 71))
        self.assertNotIn('members', self.c.public())
        self.assertFalse(self.c.receive(stale, 9, 1, 2, '拒绝'))
        self.assertTrue(self.c.replace(self.sc, 3))  # explicit expiry or rejection
        self.assertFalse(self.c.matches_invitation(stale, 71))
        self.assertTrue(self.c.replace(self.sc, 4, invitation=replace(INVITE, ticket=72)))
        self.assertFalse(self.c.matches_invitation(stale, 72))
        self.assertFalse(self.c.matches_invitation(self.c.binding(), 71))
        self.assertFalse(self.b.replace(self.sb, 2, invitation=INVITE))
        self.assertEqual(self.b.mode, 'unknown')
        self.assertNotIn('inviter', self.b.public())

    def test_atomic_invalidations(self):
        for i, members in enumerate([(A, A), (A, replace(B, leader=True)), (B,), (A,),
                                      (replace(A, leader=False), B), (A, replace(B, name='甲')),
                                      (A, replace(B, online=False)), (A, replace(B, name='丙'))], 2):
            data = Roster(9, '测试', members, frozenset({'channel'}))
            self.assertFalse(self.b.replace(self.sb, i, roster=data))
            self.assertEqual(self.b.mode, 'unknown')
            self.assertNotIn('members', self.b.public())
        self.assertFalse(self.a.replace(self.sa, 1, roster=AB))  # exact duplicate
        self.assertEqual(self.a.mode, 'member')
        self.assertFalse(self.a.replace(self.sa, 1, roster=replace(AB, name='冲突')))
        self.assertFalse(self.a.replace(self.sa, 1, roster=AB))
        self.assertEqual(self.a.mode, 'unknown')
        self.assertTrue(self.a.replace(self.sa, 2, roster=AB))

    def test_disconnect_and_old_entry(self):
        before = self.a.binding()
        self.a.close()
        self.assertFalse(self.a.permits(before, 'transfer'))
        self.assertFalse(self.a.replace(self.sa, 2, roster=AB))
        new = GuildView(4, 2, 1, '甲')
        for scope in self.sa, self.sb, (4, 2, True), (3, 2, 1):
            self.assertFalse(new.replace(scope, 3, roster=AB))
        self.assertTrue(new.replace((4, 2, 1), 1, roster=AB))
        self.assertFalse(new.receive(before, 9, 1, 5, '晚到'))
        self.assertFalse(new.replace((4, 2, 1), True, roster=AB))
        self.assertFalse(new.permits(new.binding(), 'transfer'))
