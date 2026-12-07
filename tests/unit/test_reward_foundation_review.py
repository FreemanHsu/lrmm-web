"""T235 independent review: synthetic snapshots and private temporary storage.

These assertions do not execute the reward journal, adapter, or any network.
The packet builders are explicitly synthetic T233 fixture helpers.
"""
import _paths
import copy
import json
import os
from pathlib import Path
import stat
import tempfile
import unittest
from unittest.mock import patch

from durable_json_store import AtomicJSONStore
from starter_reward_snapshot import canonical_baseline, compare_postcondition, normalize_snapshot
import test_starter_reward_snapshot as vectors


def integer_paths(value, path=()):
    if type(value) is int:
        yield path, value
    elif type(value) is dict:
        for key, child in value.items():
            yield from integer_paths(child, path + (key,))
    elif type(value) is list:
        for key, child in enumerate(value):
            yield from integer_paths(child, path + (key,))


def at_path(value, path):
    for key in path:
        value = value[key]
    return value


class RewardSnapshotReviewTests(unittest.TestCase):
    def test_every_integer_in_full_snapshot_rejects_bool_and_float(self):
        original = vectors.destination()
        for path, value in integer_paths(original):
            for invalid in (bool(value), float(value)):
                changed = copy.deepcopy(original)
                at_path(changed, path[:-1])[path[-1]] = invalid
                with self.subTest(path=path, invalid_type=type(invalid).__name__):
                    with self.assertRaises(ValueError):
                        normalize_snapshot(changed)

    def test_exact_schema_nodes_reject_extra_fields_and_missing_fields(self):
        original = vectors.destination()
        paths = [(), ('identity',), ('world',), ('world', 'player'),
                 ('world', 'inventory'), ('owner',), ('barriers',),
                 ('world', 'inventory', 'pocket', '0'),
                 ('world', 'pets', '1:0'), ('world', 'pets', '1:0', 'origin')]
        paths += [('barriers', name) for name in original['barriers']]
        for path in paths:
            for operation in ('extra', 'missing'):
                changed = copy.deepcopy(original)
                target = at_path(changed, path)
                if operation == 'extra':
                    target['unexpected'] = None
                else:
                    del target[next(iter(target))]
                with self.subTest(path=path, operation=operation):
                    with self.assertRaises(ValueError):
                        normalize_snapshot(changed)

    def test_one_missing_barrier_prevents_all_postcondition_claims(self):
        baseline = canonical_baseline(vectors.snapshot())
        for name in vectors.snapshot()['barriers']:
            after = vectors.destination()
            after['barriers'][name]['complete'] = False
            after['world']['inventory']['pocket'].clear()
            after['world']['player']['gold'] = 123
            result = compare_postcondition(baseline, after, vectors.manifest(), 'reentry')
            with self.subTest(barrier=name):
                self.assertEqual(result['state'], 'incomplete')
                self.assertEqual(result['checks'], [])
                self.assertEqual(result['differences'], [])
                self.assertEqual(result['snapshot']['world']['player']['gold'], 123)
                self.assertEqual(result['persistence'], 'unverified')
                self.assertEqual(result['revive'], 'unknown')

    def test_all_origin_bytes_survive_without_becoming_individual_identity(self):
        after = vectors.destination()
        packets = []
        for slot, resource in enumerate((208, 208, 208, 341, 327, 278)):
            packet = bytearray(vectors.pet_packet(slot, resource, marker=slot + 10))
            # Opaque/raw fields and equipment durations retain their actual bytes.
            packet[1 + 97] = 160 + slot
            packet[1 + 119] = 200 + slot
            packets.append(bytes(packet))
        vectors.install_pets(after, packets)
        result = compare_postcondition(canonical_baseline(vectors.snapshot()),
                                       after, vectors.manifest(), 'destination_entry')
        self.assertEqual(result['state'], 'visible_targets_match')
        for slot, packet in enumerate(packets):
            row = result['snapshot']['world']['pets'][f'1:{slot}']
            self.assertEqual(bytes.fromhex(row['origin']['record_hex']), packet[1:])
            self.assertEqual(row, after['world']['pets'][f'1:{slot}'])
        self.assertIn('no_permanent_pet_identity', result['evidence_limits'])

    def test_every_manifest_integer_rejects_bool_even_with_recomputed_digest(self):
        baseline, after, original = (canonical_baseline(vectors.snapshot()),
                                     vectors.destination(), vectors.manifest())
        import hashlib
        for path, value in integer_paths(original):
            changed = copy.deepcopy(original)
            at_path(changed, path[:-1])[path[-1]] = bool(value)
            del changed['digest']
            changed['digest'] = hashlib.sha256(json.dumps(changed, sort_keys=True,
                separators=(',', ':'), ensure_ascii=True).encode('ascii')).hexdigest()
            with self.subTest(path=path), self.assertRaises(ValueError):
                compare_postcondition(baseline, after, changed, 'reentry')


class DurableStorageReviewTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name).resolve() / 'review.json'
        self.store = AtomicJSONStore(self.path, lambda value: value)
        self.store.write({'revision': 1})

    def assert_latched_without_io(self):
        self.assertTrue(self.store.faulted)
        with patch('durable_json_store.os.open') as opening:
            with self.assertRaisesRegex(ValueError, 'further writes forbidden'):
                self.store.write({'revision': 3})
        opening.assert_not_called()

    def test_same_semantics_different_utf8_bytes_conflict_before_replace(self):
        self.path.write_bytes(b'{"word":"\\u4e2d"}\n')
        store = AtomicJSONStore(self.path, lambda value: value)
        changed = '{"word":"中"}\n'.encode('utf-8')
        self.path.write_bytes(changed)
        with patch('durable_json_store.os.replace') as replacing:
            with self.assertRaisesRegex(ValueError, 'changed'):
                store.write({'word': 'next'})
        replacing.assert_not_called()
        self.assertEqual(self.path.read_bytes(), changed)
        self.assertTrue(store.faulted)

    def test_replace_then_exception_is_uncertain_and_never_authorizes_send(self):
        original_replace = os.replace
        sent = []

        def replace_then_interrupt(*args, **kwargs):
            original_replace(*args, **kwargs)
            raise KeyboardInterrupt('synthetic interruption after replacement')

        with patch('durable_json_store.os.replace', side_effect=replace_then_interrupt):
            with self.assertRaises(KeyboardInterrupt):
                self.store.write({'revision': 2})
                sent.append('synthetic-send')
        self.assertEqual(sent, [])
        self.assertEqual(json.loads(self.path.read_bytes()), {'revision': 2})
        self.assertEqual(self.store.value, {'revision': 1})
        self.assert_latched_without_io()

    def test_file_and_directory_sync_both_precede_synthetic_send(self):
        original_fsync = os.fsync
        events = []

        def fsync(fd):
            events.append('directory-fsync' if stat.S_ISDIR(os.fstat(fd).st_mode)
                          else 'file-fsync')
            original_fsync(fd)

        with patch('durable_json_store.os.fsync', side_effect=fsync):
            self.store.write({'revision': 2})
            events.append('synthetic-send')
        self.assertEqual(events, ['file-fsync', 'directory-fsync', 'synthetic-send'])

    def test_invalid_disk_during_cas_never_reaches_replace(self):
        self.path.write_bytes(b'{"revision":1,"revision":2}')
        with patch('durable_json_store.os.replace') as replacing:
            with self.assertRaisesRegex(ValueError, 'duplicate'):
                self.store.write({'revision': 2})
        replacing.assert_not_called()
        self.assertEqual(self.store.value, {'revision': 1})
        self.assert_latched_without_io()


if __name__ == '__main__':
    unittest.main()
