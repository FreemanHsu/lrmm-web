"""1707 friend packets and private entry-local filtering. No login or socket."""
import _paths
import asyncio
from copy import deepcopy
import unittest
from social_contacts import parse_contact, contact_request
from test_chat_session import Owner


def record(name='Peer'):
    return b'\x01\x39\x00'+name.encode().ljust(13, b'\0')


class FriendWire(unittest.TestCase):
    def test_directional_bytes_and_fail_closed_input(self):
        for action, sub in [('invite', b'\1'), ('accept', b'\2\1'), ('decline', b'\2\2')]:
            self.assertEqual(contact_request(action, 'Peer'), b'\xf5'+sub+b'Peer\0')
        for action, name in [('delete','Peer'), ('invite',''), ('accept','Other\0'),
                             ('decline','a'*13), ('invite','a/b')]:
            with self.assertRaises(ValueError):
                contact_request(action, name)
        self.assertEqual(parse_contact(b'\xf6\7\1'+record()),
                         ('list', [dict(name='Peer', map=57, status=1)]))
        for packet in (b'\xf6\2Peer\0', b'\xf6\3\2Peer\0', b'\xf6\5'+record(),
                       b'\xf6\6Peer\0\2', b'\xf6\7\1'+record()):
            for i in range(len(packet)):
                with self.assertRaises(ValueError):
                    parse_contact(packet[:i])
            with self.assertRaises(ValueError):
                parse_contact(packet+b'\0')
        for packet in (b'\xf6\7\2'+record()*2, b'\xf6\7\x33'+record()*51, b'\xf6\2\x81\0',
                       b'\xf6\5'+b'X'*16, b'\xf6\2\0', b'\xf5\1Peer\0', b'\xf6\4Peer\0'):
            with self.assertRaises(ValueError):
                parse_contact(packet)


class FriendSession(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.owner = Owner()
        self.owner.social_allowed_names = frozenset(('Owner','Peer','Spare'))
        self.owner.online()
        self.owner.client.zone.envelope = b'FAKE\x01'
        self.entity = dict(kind=3, id=7, key='3:7', name='Peer', entry_generation=41)
        self.owner.world['entities'] = {'3:7': self.entity}
        self.request = dict(action='invite', name='Peer', request_id='one',
                            epoch=7, entry_generation=3, revision=1, key='3:7', generation=41)

    def state(self):
        return self.owner.chat_snapshot()['contacts']

    def action(self, action, name='Peer'):
        rev = self.state()['revision']
        return dict(epoch=7, entry_generation=3, revision=rev, action=action,
                    request_id=f'friend-{rev}', name=name)

    async def test_invite_once_only_then_wait_for_server_membership(self):
        owner = self.owner
        calls = [owner.contact_chat(self.request) for _ in range(2)]
        await asyncio.gather(*calls)
        self.assertEqual(owner.client.attempts, [b'\xf5\1Peer\0'])
        self.assertEqual(self.state()['pending'], ['Peer'])
        self.assertEqual(self.state()['friends'], [])
        with self.assertRaises(ValueError):
            await owner.contact_chat(self.request | {'request_id':'two', 'revision':self.state()['revision']})
        self.assertTrue(owner.observe_chat(b'\xf6\3\2Peer\0'))
        self.assertIn('拒绝', self.state()['notice'])
        self.assertEqual(self.state()['pending'], [])
        owner.observe_chat(b'\xf6\5'+record())
        self.assertEqual(self.state()['friends'][0]['name'], 'Peer')
        owner.observe_chat(b'\xf6\6Peer\0\3')
        self.assertEqual(self.state()['friends'][0]['status'], 3)
        owner.observe_chat(b'\xf6\7\2'+record()+record('Unknown'))
        self.assertTrue(self.state()['known'])
        self.assertNotIn('Unknown', repr(owner.events))
        self.assertNotIn('FAKE', repr(owner.events))

    async def test_accept_incoming_snapshot_during_write_and_decline(self):
        owner = self.owner
        before = self.state()
        self.assertFalse(owner.observe_chat(b'\xf6\2Other\0'))
        self.assertEqual(self.state(), before)
        self.assertTrue(owner.observe_chat(b'\xf6\2Peer\0'))
        stale = self.action('accept')
        owner.observe_chat(b'\xf6\2Peer\0')
        with self.assertRaises(ValueError):
            await owner.contact_chat(stale)
        async def during_write():
            owner.observe_chat(b'\xf6\5'+record())
        owner.client.writer.drain_hook = during_write
        await owner.contact_chat(self.action('accept'))
        self.assertEqual(self.state()['invitations'], [])
        self.assertIn('加入好友名单', self.state()['notice'])
        self.assertEqual(self.state()['pending'], [])
        owner.client.writer.drain_hook = None
        owner.observe_chat(b'\xf6\2Spare\0')
        await owner.contact_chat(self.action('decline','Spare'))
        self.assertEqual(self.state()['pending'], [])
        self.assertEqual(owner.client.attempts, [b'\xf5\2\1Peer\0', b'\xf5\2\2Spare\0'])
        self.assertEqual(self.state()['invitations'], [])

    async def test_block_is_local_only_before_journal_and_ends_at_new_entry(self):
        owner = self.owner
        await owner.contact_chat(self.action('block'))
        self.assertFalse(owner.observe_chat(b'\x7ePeer\0blocked-content\0'))
        self.assertTrue(owner.observe_chat(b'\x7eSpare\0other\0'))
        self.assertNotIn('blocked-content', repr(owner.events))
        self.assertNotIn('blocked-content', repr(owner.chat_snapshot()))
        await owner.contact_chat(self.action('unblock'))
        self.assertTrue(owner.observe_chat(b'\x7ePeer\0fresh\0'))
        await owner.contact_chat(self.action('block'))
        self.assertEqual(owner.client.attempts, [])
        owner.replace()
        self.assertIsNone(self.state())
        self.assertNotIn('Peer', repr(owner.chat_snapshot()))

    async def test_malformed_stale_or_unknown_targets_never_send(self):
        owner = self.owner
        for changes in (dict(name='Other'),dict(name='Owner'),dict(revision=True),
                        dict(request_id=''),dict(epoch=6),dict(entry_generation=None),
                        dict(generation=40),dict(key='0:7'),dict(action='delete'),dict(extra='x')):
            with self.assertRaises(ValueError):
                await owner.contact_chat(self.request | changes)
        before = deepcopy(self.state())
        self.assertFalse(owner.observe_chat(b'\xf6\7\1private-malformed'))
        self.assertEqual(before, self.state())
        self.assertNotIn('private-malformed', repr(owner.events))
        owner.social_allowed_names = frozenset()
        with self.assertRaises(ValueError):
            await owner.contact_chat(self.request)
        self.assertEqual(owner.client.attempts, [])

    async def test_queued_answer_uses_only_reserved_fields(self):
        owner = self.owner
        self.assertTrue(owner.observe_chat(b'\xf6\2Peer\0'))
        obj = self.action('accept')
        async with owner.client.zone.lock:
            task = asyncio.create_task(owner.contact_chat(obj))
            await asyncio.wait_for(owner.client.entered.wait(), 1)
            obj['action'] = 'decline'
        await task
        self.assertEqual(owner.client.attempts, [b'\xf5\2\1Peer\0'])
        self.assertEqual(self.state()['pending'], ['Peer'])
        with self.assertRaises(ValueError):
            await owner.contact_chat(obj)

    async def test_unwritten_invitation_is_not_a_pending_membership(self):
        owner = self.owner
        async with owner.client.zone.lock:
            task = asyncio.create_task(owner.contact_chat(self.request))
            await asyncio.wait_for(owner.client.entered.wait(), 1)
            queued = self.state()
            self.assertTrue(owner.observe_chat(b'\xf6\7\1'+record('Spare')))
        await task
        self.assertEqual(queued['pending'], [])
        self.assertEqual(self.state()['pending'], [])
        self.assertTrue(self.state()['known'])
        self.assertEqual([r['name'] for r in self.state()['friends']], ['Spare'])
        await owner.contact_chat(self.request)
        self.assertEqual(owner.client.writer.frames, [])
        await owner.contact_chat(self.request | dict(request_id='new', revision=self.state()['revision']))
        self.assertEqual(len(owner.client.writer.frames), 1)

    async def test_cancel_before_write_keeps_incoming_prompt_and_request_dedup(self):
        owner = self.owner
        self.assertTrue(owner.observe_chat(b'\xf6\2Peer\0'))
        answer = self.action('accept')
        async with owner.client.zone.lock:
            task = asyncio.create_task(owner.contact_chat(answer))
            await asyncio.wait_for(owner.client.entered.wait(), 1)
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task
        self.assertEqual(self.state()['invitations'], ['Peer'])
        self.assertEqual(self.state()['pending'], [])
        self.assertIn('未发送', self.state()['notice'])
        await owner.contact_chat(answer)
        self.assertFalse(owner.client.writer.frames)

    async def test_failed_drain_keeps_target_frozen_and_revisions_distinct(self):
        owner = self.owner
        async def fail():
            self.assertEqual(self.state()['pending'], ['Peer'])
            raise OSError()
        owner.client.writer.drain_hook = fail
        result = await owner.contact_chat(self.request)
        self.assertIn('结果不明', self.state()['notice'])
        self.assertEqual(result['chat']['contacts']['revision'], 3)
        self.assertEqual(self.state()['pending'], ['Peer'])
        await owner.contact_chat(self.request)
        with self.assertRaises(ValueError):
            await owner.contact_chat(self.request | dict(request_id='two', revision=3))
        self.assertEqual(len(owner.client.writer.frames), 1)
        self.assertTrue(owner.observe_chat(b'\xf6\5'+record()))
        self.assertEqual(self.state()['pending'], [])

    async def test_pending_peer_cannot_replace_another_invitation_or_be_answered_twice(self):
        owner = self.owner
        owner.observe_chat(b'\xf6\2Peer\0')
        await owner.contact_chat(self.action('accept'))
        owner.observe_chat(b'\xf6\2Spare\0')
        before = self.state()
        self.assertFalse(owner.observe_chat(b'\xf6\2Peer\0'))
        self.assertEqual(self.state(), before)
        for action in ('accept', 'decline'):
            with self.assertRaises(ValueError):
                await owner.contact_chat(self.action(action))
        self.assertEqual(owner.client.attempts, [b'\xf5\2\1Peer\0'])
        self.assertTrue(owner.observe_chat(b'\xf6\3\2Peer\0'))
        self.assertTrue(owner.observe_chat(b'\xf6\2Peer\0'))

    async def test_decline_write_failure_stays_pending_across_unrelated_member_status(self):
        owner = self.owner
        owner.observe_chat(b'\xf6\5'+record('Spare'))
        owner.observe_chat(b'\xf6\2Peer\0')
        async def fail():
            owner.observe_chat(b'\xf6\6Spare\0\3')
            raise OSError()
        owner.client.writer.drain_hook = fail
        await owner.contact_chat(self.action('decline'))
        self.assertEqual(self.state()['pending'], ['Peer'])
        self.assertIn('结果不明', self.state()['notice'])
        self.assertFalse(owner.observe_chat(b'\xf6\2Peer\0'))
        self.assertEqual(owner.client.attempts, [b'\xf5\2\2Peer\0'])

    async def test_reused_player_and_late_previous_entry_cannot_send_or_retry(self):
        owner = self.owner
        old = owner.client
        await old.zone.lock.acquire()
        task = asyncio.create_task(owner.contact_chat(self.request))
        await old.entered.wait()
        owner.world['entities']['3:7'] = dict(self.entity)
        old.zone.lock.release()
        await task
        await owner.contact_chat(self.request)
        self.assertIn('未发送', self.state()['notice'])
        self.assertEqual(self.state()['pending'], [])
        self.assertEqual(old.writer.frames, [])
        owner.replace()
        with self.assertRaises(ValueError):
            await owner.contact_chat(self.request)
