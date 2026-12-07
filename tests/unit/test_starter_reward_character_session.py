"""Selected-character owner integration; synthetic transport and temp files only."""
import _paths
import asyncio
from copy import deepcopy
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

import test_starter_reward_session as old
from starter_reward_session import StarterRewardSession
from starter_reward_journal import StarterRewardJournal
from test_starter_reward_snapshot import manifest

FIRST = dict(slot=2, name='1707120702', type=0)
SECOND = dict(slot=0, name='synthetic02', type=0)
LEGACY = dict(slot=1, name='1707120701', type=0)


class Host(old.Host):
    def __init__(self, path):
        super().__init__(path)
        # Legacy Host setup does not write its empty in-memory journal.
        self.init_starter_reward_session(path, directory=path.parent / 'characters')
        self.select(FIRST, 8)

    def select(self, identity, epoch):
        self.invalidate_starter_reward('logout')
        self.client = old.Sender(deepcopy(identity))
        self.epoch = epoch
        self.advance_starter_reward_epoch()
        self.install_entry(epoch)
        self.complete()
        self.receive(b'\x46' + struct.pack('<H', 5))
        self.open_menu()

    def install_entry(self, epoch, **kwargs):
        original = old.entry_packet
        def packet():
            body = bytearray(original())
            identity = self.client.character
            body[7:20] = identity['name'].encode().ljust(13, b'\0')
            body[20] = identity['type']
            struct.pack_into('<I', body, 27, 12000)
            return bytes(body)
        with patch.object(old, 'entry_packet', packet):
            super().install_entry(epoch, **kwargs)

    def complete(self, omit=None):
        for packet in (b'\x68\0\0', b'\x4a\0', b'\x46\x05\0', b'\x43\0\0'):
            if packet[0] != omit:
                self.receive(packet)
        return self

    def reward_entry(self, epoch=9, **kwargs):
        super().reward_entry(epoch, omit=0x46, **kwargs)
        self.receive(b'\x46\x05\0')


class CharacterSessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name).resolve() / 'legacy.json'
        with patch('starter_reward_session.load_starter_configuration', return_value={'manifest': manifest()}):
            self.host = Host(self.path)

    async def asyncTearDown(self):
        for task in tuple(self.host.tasks):
            task.cancel()
        await asyncio.gather(*self.host.tasks, return_exceptions=True)

    async def test_candidate_reads_do_not_register_and_preserve_saved_balances(self):
        host = self.host
        files = sorted((self.path.parent / 'characters').iterdir())
        for _ in range(3):
            self.assertTrue(host.starter_reward_summary()['available'])
            host.check_starter_reward_idle()
        self.assertEqual(files, sorted((self.path.parent / 'characters').iterdir()))
        self.assertIsNone(host.starter_reward_journal)
        baseline = host.current_starter_baseline()
        self.assertEqual(baseline['snapshot']['world']['player']['gold'], 12000)
        self.assertEqual(baseline['snapshot']['world']['skill_points'], 5)
        receipt = await host.starter_reward_action(host.request('first'))
        self.assertEqual(receipt['identity'], FIRST)
        self.assertEqual(receipt['delivery']['state'], 'may_have_sent')
        self.assertEqual(len(host.client.writes), 1)
        self.assertFalse(host.starter_reward_summary()['available'])

    async def test_old_blocked_sender_cannot_write_or_fault_another_character(self):
        host = self.host
        sender = host.client
        sender.proceed.clear()
        request = host.request('same-id')
        pending = asyncio.create_task(host.starter_reward_action(request))
        await sender.before.wait()
        operation = host._starter_reward_operation
        journal = operation['journal']
        host.select(SECOND, 9)
        new = await host.starter_reward_action(host.request('same-id'))
        current = host.starter_reward_journal
        self.assertIsNot(current, journal)
        sender.proceed.set()
        previous = await pending
        self.assertEqual(previous['delivery']['state'], 'not_sent')
        self.assertEqual(sender.writes, [])
        self.assertEqual(len(host.client.writes), 1)
        self.assertEqual(new['identity'], SECOND)
        self.assertEqual(current.get('same-id')['delivery']['state'], 'may_have_sent')
        host._starter_reward_fail('observation_unavailable', operation)
        self.assertIsNone(host._starter_reward_fault)
        self.assertEqual(host.client.aborts, 0)

    async def test_late_drain_failure_only_returns_original_receipt(self):
        host = self.host
        sender = host.client
        sender.drained.clear()
        pending = asyncio.create_task(host.starter_reward_action(host.request('a')))
        await sender.before.wait()
        operation = host._starter_reward_operation
        host.select(SECOND, 9)
        before = len(host.events)
        sender.fail_after_write = True
        sender.drained.set()
        receipt = await pending
        self.assertEqual(receipt['identity'], FIRST)
        self.assertEqual(receipt['delivery']['state'], 'may_have_sent')
        self.assertEqual(host.client.aborts, 0)
        self.assertEqual(len(host.events), before)
        self.assertIsNone(host.starter_reward_journal)
        host.check_starter_reward_idle()
        host.select(FIRST, 10)
        self.assertIs(host.starter_reward_journal, operation['journal'])
        self.assertFalse(host.starter_reward_summary()['available'])
        with self.assertRaises(ValueError):
            host.check_starter_reward_idle()

    async def test_legacy_identity_stays_reserved_and_old_envelope_cannot_cross_identity(self):
        host = self.host
        old_request = host.request('a')
        host.select(LEGACY, 9)
        self.assertFalse(host.starter_reward_summary()['available'])
        host.check_starter_reward_idle()
        with self.assertRaises(ValueError):
            await host.starter_reward_action(old_request)
        self.assertFalse(self.path.exists())
        self.assertEqual(host.client.writes, [])

    async def test_registry_failure_does_not_interrupt_owner_logout(self):
        host = self.host
        await host.starter_reward_action(host.request('a'))
        registry = host._starter_reward_registry
        with patch.object(registry, 'advance_epoch', side_effect=OSError('synthetic disk failure')):
            host.epoch += 1
            self.assertFalse(host.advance_starter_reward_epoch())
        host.invalidate_starter_reward('logout')
        self.assertEqual(host._starter_reward_fault, 'storage_unavailable')
        self.assertEqual(len(host.client.writes), 1)

    async def test_matching_return_to_original_character_clears_only_observer_fault(self):
        host = self.host
        await host.starter_reward_action(host.request('a'))
        operation = host._starter_reward_operation
        journal = host.starter_reward_journal
        host.select(SECOND, 9)
        host._starter_reward_fail('observation_unavailable', operation)
        host.invalidate_starter_reward('logout')
        host.client = old.Sender(deepcopy(FIRST))
        host.epoch = 10
        self.assertTrue(host.advance_starter_reward_epoch())
        host.reward_entry(10, match=True)
        self.assertIs(host.starter_reward_journal, journal)
        receipt = journal.get('a')
        self.assertEqual(receipt['postcondition']['reentry']['state'], 'visible_targets_match')
        self.assertIsNone(host._starter_reward_fault)
        self.assertEqual(journal.state()['tombstone'], 'a')
        host.check_starter_reward_idle()
        self.assertFalse(host.starter_reward_summary()['available'])
        self.assertEqual(host.client.writes, [])


if __name__ == '__main__':
    unittest.main()
