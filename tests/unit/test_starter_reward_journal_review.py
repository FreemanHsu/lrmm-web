"""T240 independent interface checks; synthetic packets and temporary stores only."""
import _paths
import asyncio
import base64
import copy
import json
from pathlib import Path
import struct
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import bridge
import standalone
from starter_reward_journal import StarterRewardJournal
from starter_reward_snapshot import canonical_baseline, normalize_snapshot
import test_starter_reward_journal as journal_vectors
import test_starter_reward_snapshot as vectors


def entry(map_id=130, nickname=0):
    record = bytearray(106)
    record[:10] = b'1707120701'
    struct.pack_into('<H', record, 14, map_id)
    record[16:18] = bytes((134, 157) if map_id == 130 else (90, 110))
    struct.pack_into('<H', record, 104, nickname)
    return b'\x66' + struct.pack('<IH', 777, 9) + record + b'\0' * 7


def inventory_packet(rows):
    body = bytearray((0x68, len(rows)))
    for row in rows:
        body += bytes((row['slot'],)) + struct.pack(
            '<HHBBIBB', *(row[key] for key in ('item', 'count', 'option',
                'option_level', 'duration', 'synergy', 'synergy_level')))
    return bytes(body) + b'\0'


class JournalReview(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name).resolve() / 'reward.json'
        self.journal = StarterRewardJournal(self.path)
        self.request = journal_vectors.request()
        self.baseline = canonical_baseline(vectors.snapshot())
        self.manifest = vectors.manifest()
        self.journal.prepare(self.request, self.baseline, self.manifest)

    def test_stale_loaded_prepared_and_original_owner_cannot_both_mark(self):
        loaded = StarterRewardJournal(self.path)
        self.assertFalse(loaded.prepare(self.request, self.baseline, self.manifest)[1])
        with self.assertRaises(ValueError):
            loaded.mark_may_have_sent('reward_1', 50)
        loaded.prepare(journal_vectors.request('replacement'), self.baseline, self.manifest)
        loaded.mark_may_have_sent('replacement', 50)
        with self.assertRaisesRegex(ValueError, 'changed'):
            self.journal.mark_may_have_sent('reward_1', 50)
        self.assertTrue(self.journal.get('reward_1')['storage_fault'])
        self.assertEqual(StarterRewardJournal(self.path).state()['tombstone'], 'replacement')

    def test_first_complete_mismatch_then_reentry_match_preserves_all_axes(self):
        self.journal.mark_may_have_sent('reward_1', 50)
        self.journal.seal_source('reward_1', 'disconnected')
        wrong = vectors.destination()
        wrong['world']['inventory']['pocket'].clear()
        first = self.journal.record_postcondition('reward_1', wrong, 'destination_entry')
        self.assertEqual(first['comparison']['state'], 'mismatch')
        with self.assertRaises(ValueError):
            self.journal.record_postcondition('reward_1', vectors.destination(), 'destination_entry')
        restart = StarterRewardJournal(self.path)
        result = restart.record_postcondition('reward_1', vectors.destination(epoch=12, generation=1), 'reentry')
        receipt = result['receipt']
        self.assertEqual(receipt['delivery']['state'], 'may_have_sent')
        self.assertEqual(receipt['source']['reason'], 'disconnected')
        self.assertEqual(receipt['postcondition']['destination_entry']['state'], 'mismatch')
        self.assertEqual(receipt['postcondition']['reentry']['state'], 'visible_targets_match')
        self.assertFalse(receipt['blocks_actions'])
        self.assertTrue(receipt['prevents_profile_repeat'])
        self.assertEqual(receipt['persistence'], {'state': 'unverified'})
        self.assertEqual(receipt['postcondition']['reentry']['revive'], 'unknown')

    def test_reentry_first_forbids_later_destination_and_keeps_id_readonly(self):
        self.journal.mark_may_have_sent('reward_1', 50)
        restarted = StarterRewardJournal(self.path)
        restarted.record_postcondition('reward_1', vectors.destination(), 'reentry')
        before = self.path.read_bytes()
        with self.assertRaises(ValueError):
            restarted.record_postcondition('reward_1', vectors.destination(epoch=12), 'destination_entry')
        self.assertFalse(restarted.prepare(self.request, self.baseline, self.manifest)[1])
        for identity in ('reward_1', 'new_id'):
            with self.assertRaises(ValueError):
                restarted.mark_may_have_sent(identity, 60)
        self.assertEqual(before, self.path.read_bytes())


class DispatcherJournalReview(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name).resolve()
        self.runtime = root / 'runtime'
        web = root / 'web'
        (web / 'maps/130').mkdir(parents=True)
        map_bytes = json.dumps({'width': 256, 'height': 256,
            'flags_b64': base64.b64encode(bytes(65536)).decode()})
        (web / 'world.json').write_text(map_bytes)
        (web / 'maps/130/world.json').write_text(map_bytes)
        for module, name, value in ((bridge, 'RUNTIME', self.runtime),
                                    (standalone, 'RUNTIME', self.runtime),
                                    (standalone, 'WEB', web)):
            mocked = patch.object(module, name, value)
            mocked.start()
            self.addCleanup(mocked.stop)
        self.b = standalone.StandaloneBridge()
        if not getattr(self, 'character_scoped', False):
            # These original adapter vectors explicitly test the legacy schema.
            # Production API/Connection subclasses below use the new registry.
            self.b.init_starter_reward_session(self.runtime / 'starter-reward-journal.json')
        self.b.epoch, self.b.entry_generation = 10, 20
        self.b.advance_starter_reward_epoch()
        self.sent = []
        async def send(payload, guard):
            if not guard():
                raise ValueError('Synthetic stale guard')
            self.sent.append(payload)
        identity = dict(slot=2, name='1707120702', type=0) if getattr(self, 'character_scoped', False) else dict(slot=1, name='1707120701', type=0)
        self.b.client = SimpleNamespace(zone=object(), characters=[],
            character=dict(identity, pets=[]),
            send_guarded=send)
        if getattr(self, 'character_scoped', False):
            from starter_reward_registry import _key
            self.journal_path = self.runtime / 'starter-reward-characters' / (_key(identity) + '.json')
        self.journal = StarterRewardJournal(self.runtime / 'reward.json')

    async def asyncTearDown(self):
        for task in self.b.tasks:
            task.cancel()
        await asyncio.gather(*self.b.tasks, return_exceptions=True)

    async def receive(self, packets):
        for body in packets:
            if body[0] == 0x66 and getattr(self, 'character_scoped', False):
                body = bytearray(body)
                body[7:20] = self.b.client.character['name'].encode().ljust(13, b'\0')
                body[20] = self.b.client.character['type']
                body = bytes(body)
            await self.b.on_packet(body, 100)

    async def baseline(self):
        await self.receive([entry(), b'\x68\0\0', b'\x4a\0', b'\x46\0\0',
                            b'\x43\0\0', b'\x44\x0a' + bytes(20), b'\xce'])
        self.journal.prepare(journal_vectors.request(), self.b.current_starter_baseline(), vectors.manifest())
        self.journal.mark_may_have_sent('reward_1', self.b.skill_rx_seq)

    async def destination(self, quest=True):
        target = vectors.destination()
        await self.receive([entry(57, 1)] + [vectors.pet_packet(i, r, i)
            for i, r in enumerate((208, 208, 208, 341, 327, 278))] + [
            inventory_packet(target['world']['inventory']['pocket'].values()),
            b'\x4a\0', b'\x46\0\0', b'\x44\x0a' + bytes(20), b'\xce'])
        if quest:
            await self.receive([b'\x43\0\0'])

    async def test_actual_destination_missing_43_does_not_consume_first_complete_stage(self):
        await self.baseline()
        self.journal.seal_source('reward_1', 'entry_changed')
        await self.destination(quest=False)
        self.assertTrue(self.b.ready)
        before = self.journal.state()['revision']
        partial = self.journal.record_postcondition('reward_1', self.b.current_starter_snapshot(), 'destination_entry')
        self.assertFalse(partial['recorded'])
        self.assertEqual(self.journal.state()['revision'], before)
        self.assertEqual(partial['comparison']['differences'], [])
        await self.receive([b'\x43\0\0'])
        complete = self.journal.record_postcondition('reward_1', self.b.current_starter_snapshot(), 'destination_entry')
        self.assertEqual(complete['comparison']['state'], 'visible_targets_match')
        self.assertEqual(complete['receipt']['source']['observation_count'], 0)
        self.assertEqual(self.sent, [b'\x69', b'\x69'])

    async def test_five_coordinate_replacements_never_create_complete_proof(self):
        await self.baseline()
        old = (self.b.epoch, self.b.client, self.b.world, self.b.client.zone, self.b.entry_generation)
        for coordinate in range(5):
            with self.subTest(coordinate=coordinate):
                if coordinate == 0: self.b.epoch += 1
                elif coordinate == 1: self.b.client = copy.copy(self.b.client)
                elif coordinate == 2: self.b.world = copy.deepcopy(self.b.world)
                elif coordinate == 3: self.b.client.zone = object()
                else: self.b.entry_generation += 1
                with self.assertRaises(ValueError):
                    self.b.current_starter_snapshot()
                self.b.epoch, self.b.client, self.b.world, zone, self.b.entry_generation = old
                self.b.client.zone = zone

    async def test_observer_failure_does_not_stop_later_authoritative_reducers(self):
        await self.baseline()
        with patch.object(self.b, 'observe_starter_snapshot_packet', side_effect=ValueError('synthetic')):
            await self.receive([b'\xbe\x01\0\0\0'])
        await self.receive([b'\x42\xa1\0\x02', b'\x57\x01\0',
            vectors.pet_packet(0, 208),
            b'\x85\0\x01' + struct.pack('<HHBBIBB', 8593, 99, 0, 0, 0, 0, 0)])
        self.assertEqual(self.b.world['player']['gold'], 1)
        self.assertEqual(self.b.world['player']['nickname'], 1)
        self.assertEqual(self.b.world['quests'], {'161': 2})
        self.assertEqual(self.b.world['pets']['1:0']['resource'], 208)
        self.assertEqual(self.b.world['inventory']['pocket']['0']['count'], 99)
        self.assertEqual(sum(e['type'] == 'starter_snapshot_unavailable' for e in self.b.events), 1)
        with self.assertRaises(ValueError):
            self.b.current_starter_snapshot()
        self.assertEqual(self.sent, [b'\x69'])

    async def test_journal_fault_is_separate_from_existing_dispatcher_projection(self):
        await self.baseline()
        await self.receive([b'\x57\x01\0'])
        with patch.object(self.journal._store, 'write', side_effect=OSError('synthetic')):
            with self.assertRaises(OSError):
                self.journal.observe_validated('reward_1', journal_vectors.event(
                    sequence=self.b.skill_rx_seq))
        await self.receive([b'\x42\xa1\0\x02', vectors.pet_packet(0, 208)])
        self.assertTrue(self.journal.faulted)
        self.assertTrue(self.journal.state()['blocks_actions'])
        self.assertEqual(self.journal.get('reward_1')['source']['observation_count'], 0)
        self.assertEqual(self.b.world['quests'], {'161': 2})
        self.assertEqual(self.b.world['pets']['1:0']['resource'], 208)
        self.assertTrue(normalize_snapshot(self.b.current_starter_snapshot())['complete'])


if __name__ == '__main__':
    unittest.main()
