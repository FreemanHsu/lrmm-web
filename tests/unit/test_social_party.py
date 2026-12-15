"""Synthetic C9 fixtures only, real Connection lock, no network or accounts."""
import _paths
import asyncio
import csv
import json
import struct
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from chat_session import ChatSession
from client import ProtocolError
from entry import entity_entry
from social_party import party_event, party_request, private_actor
from social_party_session import SocialPartySession
from test_chat_session import Client

ME = 123456789
PEER = 234567891
OTHER = 345678912


def member(index, uid, name, actor, role, slot=0):
    row = bytearray([0x99] * 40)
    struct.pack_into('<BBH2xHIBxHBB', row, 0, index, role, actor, 57, uid, slot, 31, 53, 27)
    raw = name.encode('gb18030') + b'\0'
    row[18:18+len(raw)] = raw
    struct.pack_into('<H2xH', row, 32, 150, 108)
    return bytes(row)


OWNER = member(0, ME, 'Owner', 22, 2, 2)
FRIEND = member(1, PEER, '同伴', 25, 1)
THIRD = member(2, OTHER, 'Guest', 26, 1)
LIST = b'\xc9\x09\x01\x35\x00\x02' + OWNER + FRIEND
INVITE = struct.pack('<BBHI', 0xc9, 1, 25, PEER) + '同伴'.encode('gb18030') + b'\0'
ADD = b'\xc9\x04\x35\x00\x03\x02' + THIRD
REMOVE = struct.pack('<BBBBI', 0xc9, 5, 2, 2, OTHER)
LEADER = struct.pack('<BBBI', 0xc9, 6, 1, PEER)


def visible(generation=1, uid=PEER, actor=25, name='同伴', op=0x6b):
    packed = (3 << 13) | (actor if op == 0x6c else actor << 3)
    prefix = struct.pack('<BHHB2B', op, packed, 5, 0, 10, 11)
    body = (prefix + (bytes(6) if op == 0x6c else b'')
            + struct.pack('<HIB', 31, uid, 0) + name.encode('gb18030') + b'\0'
            + bytes(55 if op == 0x6a else 52))
    entity = dict(entity_entry(body), entry_generation=generation)
    return body, entity


class Codec(unittest.TestCase):
    def test_private_actor_all_layouts(self):
        for op in (0x6a, 0x6b, 0x6c):
            body, entity = visible(op=op)
            self.assertEqual(private_actor(body, entity), (PEER, 0))
            for changes in (dict(kind=2), dict(id=26), dict(name='Old'), dict(entry_generation=True)):
                with self.assertRaises(ValueError):
                    private_actor(body, entity | changes)

    def test_moving_party_target_preserves_thirteen_bits(self):
        for actor in (1023, 1024, 8191):
            body, entity = visible(op=0x6c, actor=actor)
            self.assertEqual((entity['id'], entity['key']), (actor, f'3:{actor}'))
            self.assertEqual(private_actor(body, entity), (PEER, 0))
            self.assertEqual(party_request('invite', ME, None, entity['id'], PEER),
                             b'\xc9\x04' + struct.pack('<IHHI', ME, 0, actor, PEER))

    def test_exact_requests(self):
        self.assertEqual(party_request('invite', ME, None, 25, PEER),
                         b'\xc9\x04' + struct.pack('<IHHI', ME, 0, 25, PEER))
        for action, accepted in [('decline', 0), ('accept', 1)]:
            self.assertEqual(party_request(action, ME, None, 25, PEER),
                             b'\xc9\x01' + struct.pack('<IBHI', ME, accepted, 25, PEER))
        self.assertEqual(party_request('transfer', ME, 53, 25, PEER, 1),
                         b'\xc9\x06' + struct.pack('<IHHIB', ME, 53, 25, PEER, 1))
        self.assertEqual(party_request('leave', ME, 53), b'\xc9\x02' + struct.pack('<IH', ME, 53))
        for args in [('kick', ME, 53, 25, PEER, 1), ('leave', ME, 1500), ('invite', True, 0, 25, ME),
                     ('transfer', ME, 12, 25, PEER, 4), ('invite', ME, 0, 25, ME)]:
            with self.assertRaises(ValueError):
                party_request(*args)

    def test_strict_lengths_and_no_chat(self):
        for frame in (INVITE, LIST, ADD, REMOVE, LEADER, b'\xc9\x02', b'\xc9\x03', b'\xc9\x0b\x00',
                      b'\xc9\x07\x01\x90\x00\x70\x00', b'\xc9\x08\x01\x03\x00\x0a\x0b',
                      b'\xc9\x0e\x01\x03\x00', b'\xc9\x11\x01\x13\x00'):
            self.assertEqual(party_event(frame)['op'], frame[1])
            for bad in [frame[:n] for n in range(len(frame))] + [frame + b'\0']:
                with self.assertRaises(ValueError):
                    party_event(bad)
        with self.assertRaises(ValueError):
            party_event(b'\xc9\x0aA\0text\0')


class ExperienceEvidence(unittest.TestCase):
    """Small integer examples from the static tables, never a client award."""

    @staticmethod
    def table(name, key, column):
        path = _paths.ROOT / 'research' / 's0' / 'c' / (name + '.csv')
        with path.open(encoding='utf-8', newline='') as source:
            return {int(r[key]): int(r[column]) for r in csv.DictReader(source) if r['status'] == 'verified'}

    @staticmethod
    def adjust(pool, delta):
        if delta >= 15:
            return pool * 2
        if delta >= 8:
            return pool + pool // 2
        if delta < -8:
            return pool // 4
        return pool // 2 if delta <= -4 else pool

    def test_monster_level_thresholds(self):
        # M 8072224 / 807237d and Z 80b4f29 / 80b4fc4.
        deltas = [-9, -8, -4, -3, 7, 8, 14, 15]
        self.assertEqual([self.adjust(131, d) for d in deltas], [32, 65, 65, 131, 131, 196, 196, 262])

    def test_two_equal_members_and_solo_example(self):
        # Synthetic single contributor, level 30, monster multiplier 1,
        # no spread penalty, post-truncation multiplier 100. See party.md.
        monsters = self.table('monster', 'type', 'start_base_level')
        bases = self.table('LvMonInfo', 'Lv', 'GiveExp')
        rates = self.table('PartyExpRate', 'member_count', 'exp_add_rate')
        self.assertEqual(rates, {1: 0, 2: 30, 3: 60, 4: 100})
        for kind, level, base, split, award in [(153, 9, 130, 16, 400),
                                                (197, 11, 176, 22, 600),
                                                (247, 11, 176, 22, 600)]:
            self.assertEqual((monsters[kind], bases[level]), (level, base))
            # M 80721dd truncates the percentage *before* multiplication.
            pool = base + max(1, base * (rates[2] // 100))
            per_member = max(1, self.adjust(pool, level - 30) // 2)
            self.assertEqual(per_member, split)
            self.assertEqual((per_member * 30 // 100) * 100, award)
        solo = self.adjust(bases[monsters[197]], monsters[197] - 30)
        self.assertEqual((solo * 30 // 100) * 100, 1300)


class Host(SocialPartySession, ChatSession):
    def __init__(self):
        self.epoch, self.entry_generation = 18, 5
        self.client = Client()
        self.client.zone.envelope = struct.pack('<IB', ME, 2)
        self.request_lock = asyncio.Lock()
        self.social_allowed_names = frozenset(('Owner', '同伴', 'Guest'))
        self.events = []
        self.phase = 'online'
        self.ready = True
        self.init_social_party()
        self.init_chat_session()
        self.enter()

    def emit(self, kind, **data):
        self.events.append(dict(type=kind, **data))

    def enter(self):
        self.world = dict(map='057', player=dict(entity_id=22, name='Owner'), entities={})
        self.reset_chat_entry()
        self.reset_party_entry()

    def peer(self, generation=1, **fields):
        packet, entity = visible(generation, **fields)
        self.world['entities'][entity['key']] = entity
        self.bind_party_entity(packet, entity)
        return {k: entity[k] for k in ('key', 'name', 'entry_generation')}

    def intent(self, action, request_id='first', **fields):
        return dict(epoch=self.epoch, entry_generation=self.entry_generation,
                    revision=self.party_snapshot()['revision'], action=action,
                    request_id=request_id, **fields)


class PartySession(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.b = Host()
        self.peer = self.b.peer()

    async def test_invite_refusal_new_invitation_and_private_projection(self):
        b = self.b
        obj = b.intent('invite', target=self.peer)
        first = await b.party_action(obj)
        self.assertEqual(first['operation']['status'], 'sent_unconfirmed')
        self.assertEqual(first['party']['members'], [])
        await b.party_action(obj)
        self.assertEqual(len(b.client.writer.frames), 1)
        self.assertTrue(b.observe_party(b'\xc9\x0b\x00'))
        self.assertFalse(b.party_snapshot()['members'])
        self.assertIn('拒绝', b.party_snapshot()['notice'])
        second = await b.party_action(b.intent('invite', 'again', target=self.peer))
        self.assertEqual(second['operation']['status'], 'sent_unconfirmed')
        self.assertIsNone(second['party']['notice'])
        self.assertEqual(len(b.client.writer.frames), 2)
        # Reopening the first result cannot put its notice on the second card.
        self.assertEqual((await b.party_action(obj))['party'], second['party'])
        self.assertEqual(len(b.client.writer.frames), 2)
        self.assertTrue(b.observe_party(LIST))
        snap = b.party_snapshot()
        self.assertEqual(snap['operation']['status'], 'observed')
        self.assertEqual(snap['leader'], 'Owner')
        self.assertEqual([m['name'] for m in snap['members']], ['Owner', '同伴'])
        self.assertEqual((snap['members'][1]['hp'], snap['members'][1]['max_hp']), (108, 150))
        self.assertTrue(b.party_chat_member('同伴'))
        self.assertFalse(b.party_chat_member('Guest'))
        snap['members'][1]['cell'][0] = 99
        self.assertEqual(b.party_snapshot()['members'][1]['cell'], [53, 27])
        for secret in (str(ME), str(PEER), 'identity', 'envelope', 'uid', 'number'):
            self.assertNotIn(secret, json.dumps(b.events))

    async def test_invitation_projection_is_scoped_to_one_appearance(self):
        b = self.b
        self.assertTrue(b.observe_party(INVITE))
        first = b.party_snapshot()['invitation']
        self.assertEqual(first['peer_entry_generation'], self.peer['entry_generation'])
        self.assertEqual(set(first), {'id','entity_id','name','peer_entry_generation','local_answer_until_ms'})
        old = b.intent('decline', invitation_id=first['id'])
        # The world can change before the party removal callback is delivered.
        entity = b.world['entities'][self.peer['key']]
        entity['entry_generation'] += 1
        current = b.party_snapshot()
        self.assertIsNone(current['invitation'])
        self.assertFalse(any(current['capabilities'].values()))
        self.assertNotIn('收到组队邀请', current['notice'] or '')
        with self.assertRaises(ValueError):
            await b.party_action(old)
        b.peer(generation=2)
        self.assertTrue(b.observe_party(INVITE))
        again = b.party_snapshot()['invitation']
        self.assertEqual(again['peer_entry_generation'], 2)
        self.assertNotEqual(first['id'],again['id'])
        with self.assertRaises(ValueError):
            await b.party_action(old)
        self.assertFalse(b.client.writer.frames)
        b.invalidate_party_context()

    async def test_incoming_decline_and_accept(self):
        b = self.b
        self.assertFalse(b.observe_party(INVITE.replace(struct.pack('<I', PEER), struct.pack('<I', OTHER))))
        self.assertTrue(b.observe_party(INVITE))
        self.assertFalse(b.observe_party(INVITE))
        invitation = b.party_snapshot()['invitation']
        self.assertEqual(invitation['name'], '同伴')
        decline = b.intent('decline', invitation_id=invitation['id'])
        reply = await b.party_action(decline)
        self.assertIsNone(b.party_snapshot()['invitation'])
        self.assertEqual(reply['operation']['status'], 'sent_unconfirmed')
        self.assertIn('已提交拒绝组队', reply['party']['notice'])
        last = [e['party'] for e in b.events if e['type'] == 'party_state'][-1]
        self.assertEqual(last, reply['party'])
        self.assertEqual(b.client.attempts[-1], party_request('decline', ME, None, 25, PEER))
        b.observe_party(INVITE)
        current = b.party_snapshot()['invitation']['id']
        self.assertNotEqual(current, invitation['id'])
        # A retry of the old request must not consume the newer invitation.
        await b.party_action(decline)
        self.assertEqual(b.party_snapshot()['invitation']['id'], current)
        self.assertEqual(len(b.client.writer.frames), 1)
        with self.assertRaises(ValueError):
            await b.party_action(b.intent('accept', 'other', invitation_id=invitation['id']))
        await b.party_action(b.intent('accept', 'ok', invitation_id=current))
        self.assertFalse(b.party_snapshot()['members'])
        self.assertIn('等待原服名单', b.party_snapshot()['notice'])
        self.assertFalse(b.party_chat_guard())
        b.observe_party(LIST)
        self.assertTrue(b.party_chat_guard())

    async def test_answer_preserves_newer_notice_or_roster_during_drain(self):
        for event, status, text in [(LIST, 'observed', '已更新队伍名单'),
                                    (b'\xc9\x0b\x02', 'sent_unconfirmed', '人数已满')]:
            b = Host()
            b.peer()
            b.observe_party(INVITE)

            async def early_reply():
                self.assertTrue(b.observe_party(event))

            b.client.writer.drain_hook = early_reply
            reply = await b.party_action(b.intent('accept', invitation_id=b.party_snapshot()['invitation']['id']))
            self.assertIsNone(reply['party']['invitation'])
            self.assertIn(text, reply['party']['notice'])
            self.assertEqual(reply['operation']['status'], status)

    async def test_decline_disconnect_no_stale_notice_or_retry(self):
        b = self.b
        b.observe_party(INVITE)

        async def fail():
            raise ProtocolError('synthetic disconnect')

        b.client.writer.drain_hook = fail
        obj = b.intent('decline', invitation_id=b.party_snapshot()['invitation']['id'])
        reply = await b.party_action(obj)
        self.assertIsNone(reply['party']['invitation'])
        self.assertIn('结果不明', reply['party']['notice'])
        self.assertTrue(b.observe_party(b'\xc9\x0b\x00'))
        self.assertIn('待核', b.party_snapshot()['notice'])
        self.assertFalse(any(b.party_snapshot()['capabilities'].values()))
        self.assertEqual(reply['operation']['status'], 'unconfirmed')
        await b.party_action(obj)
        self.assertEqual(len(b.client.writer.frames), 1)

    async def test_appearance_replacement_and_old_entry(self):
        b = self.b
        b.observe_party(INVITE)
        obj = b.intent('accept', invitation_id=b.party_snapshot()['invitation']['id'])
        b.peer(generation=2)
        self.assertIsNone(b.party_snapshot()['invitation'])
        with self.assertRaises(ValueError):
            await b.party_action(obj)
        with self.assertRaises(ValueError):
            await b.party_action(b.intent('invite', target=self.peer))
        self.assertFalse(b.client.attempts)

    async def test_two_inviters_keep_first_target_and_deadline_until_answer(self):
        b = self.b
        b.peer(uid=OTHER, actor=26, name='Guest')
        other = struct.pack('<BBHI', 0xc9, 1, 26, OTHER) + b'Guest\0'
        self.assertTrue(b.observe_party(INVITE))
        first = b.party_snapshot()
        timer = b.party_context.answer_timer
        self.assertFalse(b.observe_party(other))
        self.assertEqual(b.party_snapshot(), first)
        self.assertIs(b.party_context.answer_timer, timer)
        self.assertFalse(b.client.attempts)
        old = first['invitation']['id']
        async with b.client.zone.lock:
            task = asyncio.create_task(b.party_action(b.intent('decline', invitation_id=old)))
            await asyncio.wait_for(b.client.entered.wait(), 1)
            self.assertFalse(b.observe_party(other))
            self.assertEqual(b.party_snapshot()['invitation'], first['invitation'])
        self.assertEqual((await task)['operation']['status'], 'sent_unconfirmed')
        self.assertEqual(b.client.attempts, [party_request('decline', ME, None, 25, PEER)])
        self.assertIsNone(b.party_snapshot()['invitation'])
        self.assertTrue(timer.cancelled())
        # A new event may create a new ticket. It must never inherit the old answer.
        self.assertTrue(b.observe_party(other))
        second = b.party_snapshot()['invitation']
        self.assertEqual(second['name'], 'Guest')
        self.assertNotEqual(second['id'], old)
        with self.assertRaises(ValueError):
            await b.party_action(b.intent('accept', 'stale', invitation_id=old))
        self.assertEqual(b.party_snapshot()['invitation'], second)
        self.assertEqual(len(b.client.writer.frames), 1)

    async def test_written_answer_survives_departure_and_reappearance(self):
        for action in ('accept', 'decline'):
            for failure in (False, True):
                with self.subTest(action=action, failure=failure):
                    b = Host()
                    peer = b.peer()
                    b.observe_party(INVITE)
                    ticket = b.party_context.invitation
                    obj = b.intent(action, invitation_id=ticket['id'])
                    mid = []

                    async def depart():
                        b.remove_party_entity(peer['key'])
                        b.peer(generation=2)
                        b._check_answer_window(b.party_context, ticket)
                        mid.append(b.party_snapshot())
                        if failure:
                            raise ProtocolError('lost transport')

                    b.client.writer.drain_hook = depart
                    reply = await b.party_action(obj)
                    self.assertEqual(len(mid), 1)
                    self.assertIsNone(mid[0]['invitation'])
                    self.assertIsNone(b.party_context.answer_timer)
                    self.assertFalse(any(mid[0]['capabilities'].values()))
                    self.assertNotIn('失效', mid[0]['notice'] or '')
                    snap = reply['party']
                    self.assertIsNone(snap['invitation'])
                    self.assertIn('结果不明' if failure else '已提交', snap['notice'])
                    self.assertEqual(reply['operation']['status'], 'unconfirmed' if failure else 'sent_unconfirmed')
                    self.assertEqual(snap['capabilities']['invite'], not failure and action=='decline')
                    await b.party_action(obj)
                    self.assertEqual(len(b.client.writer.frames), 1)
                    if action=='accept':
                        b.observe_party(LIST)
                        self.assertEqual(b.party_snapshot()['operation']['status'], 'observed')
                        self.assertTrue(b.party_chat_guard())

    async def test_full_notice_before_departure_is_not_lost_in_drain(self):
        b = self.b
        b.observe_party(INVITE)
        accept = b.intent('accept', invitation_id=b.party_context.invitation['id'])

        async def full_then_depart():
            self.assertTrue(b.observe_party(b'\xc9\x0b\x02'))
            b.remove_party_entity(self.peer['key'])

        b.client.writer.drain_hook = full_then_depart
        snap = (await b.party_action(accept))['party']
        self.assertIn('人数已满', snap['notice'])
        self.assertIn('结果待核', snap['notice'])
        self.assertFalse(any(snap['capabilities'].values()))
        self.assertEqual(len(b.client.writer.frames), 1)

    async def test_answer_departure_cannot_erase_a_roster_or_relabel_a_decline(self):
        for action in ('accept', 'decline'):
            b = Host()
            peer = b.peer()
            b.observe_party(INVITE)
            obj = b.intent(action, invitation_id=b.party_context.invitation['id'])

            async def depart():
                b.remove_party_entity(peer['key'])
                if action=='accept':
                    b.observe_party(LIST)
                else:
                    b.observe_party(b'\xc9\x0b\x00')

            b.client.writer.drain_hook = depart
            snap = (await b.party_action(obj))['party']
            if action=='accept':
                self.assertEqual(snap['operation']['status'], 'observed')
                self.assertIn('原服已更新队伍名单', snap['notice'])
            else:
                self.assertIn('已提交拒绝组队', snap['notice'])
                for code in (0,1,2):
                    b.observe_party(bytes([201,11,code]))
                    self.assertEqual(b.party_snapshot()['notice'],snap['notice'])
                b.peer(generation=2)
                self.assertTrue(b.observe_party(INVITE))
                self.assertIn('本地答复时限',b.party_snapshot()['notice'])
            self.assertEqual(len(b.client.writer.frames),1)

    async def test_invitation_loss_before_writer_and_unbound_late_notice(self):
        b = self.b
        b.observe_party(INVITE)
        old = b.party_snapshot()['invitation']['id']
        async with b.client.zone.lock:
            task = asyncio.create_task(b.party_action(b.intent('accept', invitation_id=old)))
            await asyncio.wait_for(b.client.entered.wait(), 1)
            b.remove_party_entity(self.peer['key'])
        self.assertEqual((await task)['operation']['status'], 'invalidated')
        self.assertIn('邀请失效', b.party_snapshot()['notice'])
        self.assertFalse(b.client.writer.frames)
        b.peer(generation=2)
        self.assertTrue(b.observe_party(INVITE))
        fresh = b.party_snapshot()['invitation']
        self.assertNotEqual(fresh['id'], old)
        self.assertTrue(b.observe_party(b'\xc9\x0b\x00'))
        self.assertEqual(b.party_snapshot()['invitation'], fresh)
        self.assertIn('本地答复时限', b.party_snapshot()['notice'])
        self.assertTrue(b.party_snapshot()['capabilities']['decline'])
        for action in ('accept', 'decline'):
            with self.assertRaises(ValueError):
                await b.party_action(b.intent(action, action, invitation_id=old))
        self.assertFalse(b.client.writer.frames)

    async def test_local_expiry_no_answer_no_extension_or_stale_callback(self):
        b = self.b
        b.observe_party(INVITE)
        p = b.party_context
        old, timer = p.invitation, p.answer_timer
        answer_until = int(old['deadline'] * 1000)
        self.assertNotIn('deadline', b.party_snapshot()['invitation'])
        self.assertEqual(b.party_snapshot()['invitation']['local_answer_until_ms'], answer_until)
        with patch('social_party_session.monotonic', return_value=old['deadline'] - 1):
            self.assertEqual(b.party_snapshot()['invitation']['local_answer_until_ms'], answer_until)
            self.assertTrue(b.party_snapshot()['capabilities']['decline'])
        self.assertIn('本地答复时限', b.party_snapshot()['notice'])
        self.assertFalse(b.observe_party(INVITE))
        self.assertIs(timer, p.answer_timer)
        with patch('social_party_session.monotonic', return_value=old['deadline']):
            self.assertFalse(b.party_snapshot()['capabilities']['accept'])
            self.assertFalse(b.party_snapshot()['capabilities']['decline'])
            for action in ('accept', 'decline'):
                with self.assertRaises(ValueError):
                    await b.party_action(b.intent(action, invitation_id=old['id']))
            b._check_answer_window(p, old)
        self.assertTrue(timer.cancelled())
        self.assertIsNone(b.party_snapshot()['invitation'])
        self.assertIn('本地组队邀请已过期', b.party_snapshot()['notice'])
        self.assertTrue(b.observe_party(INVITE))
        current = b.party_snapshot()
        b._check_answer_window(p, old)
        self.assertEqual(b.party_snapshot(), current)
        new_timer, ticket = p.answer_timer, p.invitation
        b.enter()
        b._check_answer_window(p, ticket)
        self.assertTrue(new_timer.cancelled())
        self.assertIsNone(b.party_snapshot()['notice'])
        self.assertFalse(b.client.writer.frames)

    async def test_answer_deadline_while_waiting_on_socket_lock(self):
        b = self.b
        b.observe_party(INVITE)
        ticket = b.party_context.invitation
        async with b.client.zone.lock:
            task = asyncio.create_task(b.party_action(b.intent('accept', invitation_id=ticket['id'])))
            await asyncio.wait_for(b.client.entered.wait(), 1)
            ticket['deadline'] = 0  # timer callback has not run yet
        self.assertEqual((await task)['operation']['status'], 'invalidated')
        self.assertFalse(b.client.writer.frames)
        b._check_answer_window(b.party_context, ticket)
        self.assertIsNone(b.party_snapshot()['invitation'])

    async def test_written_answer_cannot_expire_during_drain(self):
        b = self.b
        b.observe_party(INVITE)
        p = b.party_context
        ticket = p.invitation

        async def during_drain():
            ticket['deadline'] = 0
            b._check_answer_window(p, ticket)

        b.client.writer.drain_hook = during_drain
        result = await b.party_action(b.intent('decline', invitation_id=ticket['id']))
        self.assertIn('已提交拒绝', result['party']['notice'])
        self.assertEqual(len(b.client.writer.frames), 1)
        self.assertIsNone(p.answer_timer)

    async def test_reject_notice_does_not_expire_written_answer_or_hide_decline(self):
        for action, text in [('accept','人数已满'),('decline','已提交拒绝')]:
            b = Host()
            b.peer()
            b.observe_party(INVITE)
            p = b.party_context
            ticket = p.invitation

            async def during_drain():
                self.assertTrue(b.observe_party(b'\xc9\x0b\x02'))
                ticket['deadline'] = 0
                b._check_answer_window(p, ticket)
                self.assertIs(p.invitation, ticket)

            b.client.writer.drain_hook = during_drain
            obj = b.intent(action, invitation_id=ticket['id'])
            result = await b.party_action(obj)
            self.assertIsNone(p.answer_timer)
            self.assertIsNone(p.invitation)
            self.assertIn(text, result['party']['notice'])
            self.assertEqual(len(b.client.writer.frames), 1)

    async def test_unknown_invite_keeps_lock_after_unbound_notice(self):
        b = self.b

        async def fail():
            raise ProtocolError('synthetic disconnect')

        b.client.writer.drain_hook = fail
        obj = b.intent('invite', target=self.peer)
        await b.party_action(obj)
        for code in (0, 1, 2):
            self.assertTrue(b.observe_party(bytes([201, 11, code])))
            snap = b.party_snapshot()
            self.assertEqual(snap['operation']['status'], 'unconfirmed')
            self.assertFalse(any(snap['capabilities'].values()))
            self.assertIn('待核', snap['notice'])
        await b.party_action(obj)
        with self.assertRaises(ValueError):
            await b.party_action(b.intent('invite','again',target=self.peer))
        self.assertEqual(len(b.client.writer.frames), 1)
        self.assertTrue(b.observe_party(LIST))
        self.assertEqual(b.party_snapshot()['operation']['status'], 'observed')

    async def test_unbound_notice_during_failing_accept_does_not_allow_retry(self):
        b = self.b
        b.observe_party(INVITE)
        ticket = b.party_context.invitation
        async def fail():
            b.observe_party(b'\xc9\x0b\x02')
            raise ProtocolError('synthetic disconnect')

        b.client.writer.drain_hook = fail
        result = await b.party_action(b.intent('accept', invitation_id=ticket['id']))
        self.assertEqual(result['operation']['status'], 'unconfirmed')
        self.assertFalse(any(result['party']['capabilities'].values()))
        self.assertIn('待核', result['party']['notice'])
        self.assertTrue(b.observe_party(LIST[:5] + b'\x03' + LIST[6:] + THIRD))
        self.assertFalse(b.party_chat_guard())
        self.assertTrue(b.party_chat_member('Guest'))
        self.assertEqual(len(b.client.writer.frames), 1)

    async def test_roster_changes_position_leadership_and_leave(self):
        b = self.b
        b.observe_party(LIST)
        self.assertTrue(b.observe_party(ADD))
        self.assertFalse(b.observe_party(ADD))
        self.assertTrue(b.party_chat_member('Guest'))
        self.assertTrue(b.observe_party(REMOVE))
        self.assertFalse(b.observe_party(REMOVE))
        self.assertFalse(b.party_chat_member('Guest'))
        b.observe_party(b'\xc9\x0e\x01\x03\x00')
        self.assertIsNone(b.party_snapshot()['members'][1]['cell'])
        with self.assertRaises(ValueError):
            await b.party_action(b.intent('transfer', target=self.peer))
        b.observe_party(b'\xc9\x08\x01\x39\x00\x07\x06')
        b.observe_party(b'\xc9\x07\x01\x99\x00\x71\x00')
        b.observe_party(b'\xc9\x11\x01\x20\x00')
        row = b.party_snapshot()['members'][1]
        self.assertEqual((row['cell'], row['level'], row['max_hp'], row['hp']), ([7, 6], 32, 153, 113))
        await b.party_action(b.intent('transfer', target=self.peer))
        self.assertFalse(b.party_chat_guard())
        self.assertFalse(b.observe_party(LEADER[:-4] + struct.pack('<I', OTHER)))
        self.assertTrue(b.observe_party(LEADER))
        self.assertEqual(b.party_snapshot()['leader'], '同伴')
        self.assertFalse(b.party_snapshot()['capabilities']['transfer'])
        await b.party_action(b.intent('leave', 'leave'))
        b.observe_party(b'\xc9\x02')
        self.assertFalse(b.party_chat_guard())
        self.assertEqual(b.party_snapshot()['operation']['status'], 'observed')

    async def test_last_place_taken_while_inviting_no_fifth_write_or_stale_replay(self):
        b = self.b
        b.social_allowed_names |= {'Fourth', 'Visitor'}
        target = b.peer(uid=55555, actor=28, name='Visitor')
        b.observe_party(LIST)
        b.observe_party(ADD)
        invite = b.intent('invite', target=target)
        zone = b.client.zone
        async with zone.lock:
            queued = asyncio.create_task(b.party_action(invite))
            await asyncio.wait_for(b.client.entered.wait(), 1)
            fourth = member(3, 44444, 'Fourth', 27, 1)
            self.assertTrue(b.observe_party(b'\xc9\x04\x35\x00\x04\x03' + fourth))
        self.assertEqual((await queued)['operation']['status'], 'invalidated')
        full = b.party_snapshot()
        self.assertEqual((len(full['members']), full['capacity']), (4, 4))
        self.assertFalse(full['capabilities']['invite'])
        self.assertTrue(full['capabilities']['transfer'] and full['capabilities']['leave'])
        self.assertTrue(b.party_chat_member('Fourth'))
        self.assertFalse(b.party_chat_member('Visitor'))
        with self.assertRaises(ValueError):
            await b.party_action(b.intent('invite', 'full', target=target))
        self.assertTrue(b.observe_party(struct.pack('<BBBBI', 0xc9, 5, 3, 3, 44444)))
        self.assertTrue(b.party_snapshot()['capabilities']['invite'])
        self.assertFalse(b.party_chat_member('Fourth'))
        await b.party_action(invite)
        self.assertFalse(b.client.writer.frames)

    async def test_unbound_notice_cannot_open_an_invite_before_accept_roster(self):
        for code in (0, 1, 2):
            for in_drain in (False, True):
                with self.subTest(code=code, in_drain=in_drain):
                    b = Host()
                    target = b.peer()
                    b.observe_party(INVITE)
                    answer = b.intent('accept', invitation_id=b.party_snapshot()['invitation']['id'])
                    notice = bytes([201, 11, code])

                    async def receive():
                        self.assertTrue(b.observe_party(notice))
                        self.assertFalse(any(b.party_snapshot()['capabilities'].values()))

                    if in_drain:
                        b.client.writer.drain_hook = receive
                    await b.party_action(answer)
                    if not in_drain:
                        await receive()
                    state = b.party_snapshot()
                    self.assertFalse(any(state['capabilities'].values()))
                    self.assertIsNone(state['invitation'])
                    self.assertIn('待核', state['notice'])
                    self.assertIn('勿重发', state['notice'])
                    self.assertEqual(state['operation']['status'], 'sent_unconfirmed')
                    self.assertFalse(b.observe_party(INVITE))
                    self.assertTrue(b.observe_party(notice))
                    with self.assertRaises(ValueError):
                        await b.party_action(b.intent('invite', 'wrong', target=target))
                    await b.party_action(answer)
                    self.assertEqual(len(b.client.writer.frames), 1)
                    self.assertTrue(b.observe_party(LIST))
                    resolved = b.party_snapshot()
                    self.assertEqual(resolved['operation']['status'], 'observed')
                    self.assertTrue(resolved['capabilities']['leave'])
                    self.assertNotIn('待核', resolved['notice'])

    async def test_unbound_notice_cannot_release_late_join_during_or_after_accept(self):
        roster = LIST[:5] + b'\x03' + LIST[6:] + THIRD
        for code in (0, 1, 2):
            for in_drain in (False, True):
                with self.subTest(code=code, in_drain=in_drain):
                    b = Host()
                    b.peer()
                    self.assertTrue(b.observe_party(INVITE))
                    answer = b.intent('accept', invitation_id=b.party_snapshot()['invitation']['id'])

                    async def receive():
                        self.assertTrue(b.observe_party(bytes([201, 11, code])))
                        self.assertTrue(b.observe_party(roster))

                    if in_drain:
                        b.client.writer.drain_hook = receive
                    await b.party_action(answer)
                    if not in_drain:
                        await receive()
                    snap = b.party_snapshot()
                    self.assertEqual(snap['operation']['status'], 'observed')
                    self.assertIsNone(snap['invitation'])
                    self.assertIn('重新登录', snap['notice'])
                    self.assertFalse(any(snap['capabilities'].values()))
                    self.assertIsNone(b.chat_snapshot()['channels']['party_revision'])
                    self.assertTrue(b.party_chat_member('Guest'))
                    self.assertFalse(b.party_chat_member('Visitor'))
                    self.assertTrue(b.observe_party(REMOVE))
                    self.assertFalse(b.party_chat_guard())
                    self.assertFalse(b.party_chat_member('Guest'))
                    with self.assertRaises(ValueError):
                        await b.party_action(b.intent('leave', 'blocked'))
                    await b.party_action(answer)
                    self.assertEqual(len(b.client.writer.frames), 1)
                    self.assertTrue(b.observe_party(b'\xc9\x03'))
                    self.assertTrue(b.party_snapshot()['capabilities']['invite'])

    async def test_two_person_roster_consumes_accept_before_later_growth(self):
        b = self.b
        self.assertTrue(b.observe_party(INVITE))
        await b.party_action(b.intent('accept', invitation_id=b.party_snapshot()['invitation']['id']))
        self.assertTrue(b.observe_party(b'\xc9\x0b\x02'))
        self.assertTrue(b.observe_party(LIST))
        self.assertTrue(b.party_chat_guard())
        self.assertTrue(b.observe_party(LIST[:5] + b'\x03' + LIST[6:] + THIRD))
        self.assertTrue(b.party_chat_guard())
        self.assertTrue(b.party_snapshot()['capabilities']['leave'])

    async def test_unwritten_accept_does_not_restrict_a_separate_roster(self):
        b = self.b
        self.assertTrue(b.observe_party(INVITE))
        async with b.client.zone.lock:
            obj = b.intent('accept', invitation_id=b.party_snapshot()['invitation']['id'])
            task = asyncio.create_task(b.party_action(obj))
            await asyncio.wait_for(b.client.entered.wait(), 1)
            self.assertTrue(b.observe_party(b'\xc9\x0b\x02'))
        self.assertEqual((await task)['operation']['status'], 'invalidated')
        self.assertFalse(b.client.writer.frames)
        self.assertTrue(b.observe_party(LIST[:5] + b'\x03' + LIST[6:] + THIRD))
        self.assertTrue(b.party_chat_guard())
        self.assertTrue(b.party_snapshot()['capabilities']['leave'])

    async def test_existing_party_join_is_receive_only_until_fresh_entry(self):
        b = self.b
        self.assertTrue(b.observe_party(INVITE))
        await b.party_action(b.intent('accept', invitation_id=b.party_snapshot()['invitation']['id']))
        owner = member(2, ME, 'Owner', 22, 1, 2)
        leader = member(0, PEER, '同伴', 25, 2)
        guest = member(1, OTHER, 'Guest', 26, 1)
        roster = b'\xc9\x09\x01\x35\x00\x03' + leader + guest + owner
        self.assertTrue(b.observe_party(roster))
        self.assertFalse(b.observe_party(roster))
        def guarded():
            snap = b.party_snapshot()
            self.assertIn('重新登录', snap['notice'])
            self.assertEqual(snap['operation']['status'], 'observed')
            self.assertFalse(any(snap['capabilities'].values()))
            self.assertIsNone(b.chat_snapshot()['channels']['party_revision'])
        guarded()
        reply = b'\xc9\x0aGuest\0hello\0'
        self.assertTrue(b.observe_chat(reply))
        self.assertFalse(b.observe_chat(b'\xc9\x0aVisitor\0test\0'))
        self.assertTrue(b.observe_party(struct.pack('<BBBI', 201, 6, 2, ME)))
        self.assertEqual(b.party_snapshot()['leader'], 'Owner')
        guarded()
        with self.assertRaises(ValueError):
            await b.party_action(b.intent('transfer', 'blocked', target=self.peer))
        self.assertTrue(b.observe_party(struct.pack('<BBBBI', 201, 5, 2, 1, OTHER)))
        self.assertFalse(b.observe_chat(reply))
        guarded()
        with self.assertRaises(ValueError):
            await b.party_action(b.intent('leave', 'blocked-leave'))
        request = dict(epoch=b.epoch, entry_generation=b.entry_generation,
                       party_revision=b.party_snapshot()['revision'], request_id='msg',
                       channel='party', text='test')
        with self.assertRaises(ValueError):
            await b.channel_chat(request)
        self.assertEqual(len(b.client.writer.frames), 1)
        b.entry_generation += 1
        b.enter()
        self.assertFalse(b.party_chat_guard())
        self.assertTrue(b.observe_party(roster))
        self.assertTrue(b.party_chat_guard())
        self.assertTrue(b.party_snapshot()['capabilities']['leave'])
        self.assertEqual(len(b.client.writer.frames), 1)

    async def test_late_join_clears_on_disband_without_revoking_existing_members(self):
        b = self.b
        b.observe_party(INVITE)
        await b.party_action(b.intent('accept', invitation_id=b.party_snapshot()['invitation']['id']))
        self.assertTrue(b.observe_party(LIST[:5] + b'\x03' + LIST[6:] + THIRD))
        self.assertFalse(b.party_chat_guard())
        self.assertTrue(b.observe_party(b'\xc9\x03'))
        self.assertTrue(b.party_snapshot()['capabilities']['invite'])
        self.assertTrue(b.observe_party(LIST))
        self.assertTrue(b.observe_party(ADD))
        self.assertTrue(b.party_chat_guard())
        self.assertTrue(b.party_snapshot()['capabilities']['transfer'])

    async def test_cross_map_death_does_not_imply_zero_hp_after_revival(self):
        b = self.b
        b.observe_party(LIST)
        hp = b'\xc9\x07\x01' + struct.pack('<HH',595,0)
        member = lambda: b.party_snapshot()['members'][1]
        self.assertTrue(b.observe_party(hp))
        self.assertTrue(b.observe_party(b'\xc9\x0e\x01\x73\x00'))
        self.assertTrue(member()['hp_pending'])
        self.assertEqual(member()['hp'],0)
        self.assertTrue(b.observe_party(b'\xc9\x08\x01\x73\x00\x07\x06'))
        self.assertTrue(member()['hp_pending'])
        self.assertTrue(b.observe_party(hp))
        self.assertNotIn('hp_pending',member())
        self.assertFalse(b.observe_party(hp))
        self.assertTrue(b.observe_party(b'\xc9\x08\x01\x39\x00\x01\x02'))
        self.assertTrue(member()['hp_pending'])
        self.assertTrue(b.observe_party(b'\xc9\x07\x01' + struct.pack('<HH',595,595)))
        self.assertNotIn('hp_pending',member())
        self.assertEqual(member()['hp'],595)
        b.observe_party(b'\xc9\x0e\x01\x73\x00')
        self.assertTrue(b.observe_party(LIST))
        self.assertNotIn('hp_pending',member())

    async def test_cross_map_drops_privileges_and_waits_for_roster(self):
        b = self.b
        b.observe_party(LIST)
        old = b.party_context
        b.invalidate_party_context()
        b.epoch += 1
        b.entry_generation += 1
        b.enter()
        self.assertFalse(b.observe_party(LIST, context=old))
        self.assertFalse(b.party_chat_guard())
        self.assertFalse(any(b.party_snapshot()['capabilities'].values()))
        self.assertTrue(b.observe_party(LIST))
        self.assertTrue(b.party_chat_guard())
        self.assertTrue(b.observe_party(b'\xc9\x03'))
        self.assertFalse(b.party_chat_guard())

    async def test_nonmember_and_malformed_roster_close_channel(self):
        b = self.b
        b.observe_party(LIST)
        for bad in (LIST[:-1], LIST[:6] + THIRD + FRIEND, LIST[:6] + OWNER * 2,
                    LIST[:6] + OWNER + member(1, PEER, 'Visitor', 25, 1)):
            self.assertFalse(b.observe_party(bad))
            self.assertFalse(b.party_chat_guard())
            self.assertFalse(b.party_snapshot()['members'])
            self.assertTrue(b.observe_party(LIST))
        del b.social_allowed_names
        self.assertFalse(b.party_chat_guard())
        self.assertFalse(b.party_snapshot()['members'])
        self.assertFalse(b.observe_party(LIST))

    async def test_socket_recheck_and_late_completion(self):
        for change in ('peer', 'names', 'zone', 'entry'):
            b = Host()
            target = b.peer()
            zone = b.client.zone
            await zone.lock.acquire()
            obj = b.intent('invite', target=target)
            task = asyncio.create_task(b.party_action(obj))
            await asyncio.wait_for(b.client.entered.wait(), 1)
            if change == 'peer':
                b.peer(generation=2)
            elif change == 'names':
                b.social_allowed_names = frozenset(('Owner',))
            elif change == 'zone':
                b.client.zone = SimpleNamespace(envelope=zone.envelope)
            else:
                b.enter()
            zone.lock.release()
            await task
            self.assertFalse(b.client.writer.frames)
        b = self.b
        async def observed():
            b.observe_party(LIST)
        b.client.writer.drain_hook = observed
        result = await b.party_action(b.intent('invite', target=self.peer))
        self.assertEqual(result['operation']['status'], 'observed')

    async def test_unknown_never_replayed_or_upgraded_by_transport(self):
        b = self.b
        async def fail():
            raise ProtocolError('synthetic disconnect')
        b.client.writer.drain_hook = fail
        obj = b.intent('invite', target=self.peer)
        result = await b.party_action(obj)
        self.assertEqual(result['operation']['status'], 'unconfirmed')
        await b.party_action(obj)
        with self.assertRaises(ValueError):
            await b.party_action(b.intent('invite', 'replacement', target=self.peer))
        self.assertEqual(len(b.client.writer.frames), 1)

    async def test_roster_before_writer_does_not_prove_intent(self):
        b = self.b
        zone = b.client.zone
        await zone.lock.acquire()
        try:
            task = asyncio.create_task(b.party_action(b.intent('invite', target=self.peer)))
            await asyncio.wait_for(b.client.entered.wait(), 1)
            b.observe_party(LIST)
        finally:
            zone.lock.release()
        result = await task
        self.assertFalse(b.client.writer.frames)
        self.assertEqual(result['operation']['status'], 'invalidated')
        self.assertTrue(b.party_chat_guard())
        b.ready = False
        self.assertFalse(b.party_chat_guard())

    async def test_only_exact_current_intents(self):
        b = self.b
        obj = b.intent('invite', target=self.peer)
        for invalid in [obj | {'uid': PEER}, obj | {'action': 'kick'}, obj | {'epoch': True},
                        obj | {'revision': 2}, obj | {'request_id': ''},
                        obj | {'target': self.peer | {'entry_generation': True}}]:
            with self.assertRaises(ValueError):
                await b.party_action(invalid)
        self.assertEqual(b.client.attempts, [])
