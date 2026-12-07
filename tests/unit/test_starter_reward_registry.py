"""T426: registry persistence with synthetic files in private temporary roots."""
import _paths
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from starter_reward_journal import StarterRewardJournal, CharacterStarterRewardJournal
from starter_reward_registry import (StarterRewardRegistry, LEGACY_IDENTITY,
                                     MAX_CHARACTERS, REGISTRY_FILE, _key)
from starter_reward_snapshot import canonical_baseline, character_baseline
from test_starter_reward_snapshot import snapshot, manifest
from test_starter_reward_journal import request
from test_starter_reward_character import selected, IDENTITY, OTHER


class RewardRegistryTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.legacy_path = self.root / 'legacy.json'
        self.directory = self.root / 'characters'

    def registry(self):
        return StarterRewardRegistry(self.legacy_path, self.directory)

    def registry_data(self):
        return json.loads((self.directory / REGISTRY_FILE).read_bytes())

    def store_data(self, data):
        (self.directory / REGISTRY_FILE).write_text(json.dumps(data))

    def child_path(self, identity=IDENTITY):
        return self.directory / (_key(identity) + '.json')

    def prepare(self, child, identity=IDENTITY, epoch=9):
        source = selected(snapshot(epoch=epoch), identity)
        req = request(epoch=epoch)
        return child.prepare(req, character_baseline(source), manifest())

    def legacy(self):
        legacy = StarterRewardJournal(self.legacy_path)
        legacy.prepare(request(), canonical_baseline(snapshot()), manifest())
        legacy.mark_may_have_sent('reward_1', 50)
        legacy.advance_epoch(20)
        return legacy

    def test_legacy_tombstone_bytes_digest_and_mutations_preserved(self):
        self.legacy()
        raw = self.legacy_path.read_bytes()
        registry = self.registry()
        self.assertEqual(registry.epoch_high_water, 20)
        view = registry.journal(LEGACY_IDENTITY, create=True)
        self.assertIs(registry.journal(deepcopy(LEGACY_IDENTITY)), view)
        self.assertTrue(registry.is_legacy(LEGACY_IDENTITY))
        self.assertFalse(registry.is_legacy(IDENTITY))
        self.assertEqual(view.state()['tombstone'], 'reward_1')
        self.assertTrue(view.get('reward_1')['prevents_profile_repeat'])
        self.assertEqual(self.registry_data()['legacy_digest'], hashlib.sha256(raw).hexdigest())
        for method in ('advance_epoch', 'prepare', 'mark_may_have_sent', 'mark_not_sent',
                       'observe_validated', 'seal_source', 'record_postcondition'):
            with self.subTest(method=method), self.assertRaises(ValueError):
                getattr(view, method)()
        registry.advance_epoch(21)
        registry.journal(IDENTITY, create=True)
        self.assertEqual(view.epoch_high_water, 20)
        self.assertEqual(self.legacy_path.read_bytes(), raw)
        self.assertEqual(self.registry().journal(LEGACY_IDENTITY).state(), view.state())

    def test_absent_legacy_is_reserved_readonly_without_creating_file(self):
        registry = self.registry()
        self.assertIsNone(self.registry_data()['legacy_digest'])
        view = registry.journal(LEGACY_IDENTITY, create=True)
        self.assertEqual(view.state()['operations'], [])
        self.assertFalse(view.faulted)
        with self.assertRaises(ValueError):
            view.advance_epoch(1)
        self.assertEqual(self.registry_data()['characters'], {})
        self.assertFalse(self.legacy_path.exists())
        self.assertFalse((self.root / '.legacy.json.lock').exists())
        self.assertEqual(self.registry().epoch_high_water, 0)

    def test_legacy_change_removal_or_appearance_never_adopted(self):
        for mode in ('change', 'removal', 'appearance'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory(dir=self.root) as temp:
                legacy_path, directory = Path(temp) / 'old.json', Path(temp) / 'registry'
                if mode != 'appearance':
                    StarterRewardJournal(legacy_path).advance_epoch(1)
                registry = StarterRewardRegistry(legacy_path, directory)
                if mode == 'removal':
                    legacy_path.unlink()
                elif mode == 'change':
                    legacy_path.write_bytes(legacy_path.read_bytes() + b' ')
                else:
                    StarterRewardJournal(legacy_path).advance_epoch(1)
                with self.assertRaises(ValueError):
                    registry.advance_epoch(2)
                self.assertTrue(registry.faulted)
                with self.assertRaises(ValueError):
                    StarterRewardRegistry(legacy_path, directory)

    def test_strict_legacy_validator_rejects_new_schema_or_invalid_json(self):
        CharacterStarterRewardJournal(self.legacy_path, IDENTITY, create=True)
        raw = self.legacy_path.read_bytes()
        with self.assertRaises(ValueError):
            self.registry()
        self.assertEqual(self.legacy_path.read_bytes(), raw)
        self.assertFalse(self.directory.exists())
        self.legacy_path.write_bytes(b'{"schema":1,"schema":2}')
        with self.assertRaises(ValueError):
            self.registry()

    def test_distinct_identities_have_stable_children_and_independent_tombstones(self):
        registry = self.registry()
        registry.advance_epoch(9)
        first = registry.journal(IDENTITY, create=True)
        second = registry.journal(OTHER, create=True)
        self.assertIs(registry.journal(deepcopy(IDENTITY), create=True), first)
        self.assertIsNot(first, second)
        self.assertIsInstance(first, CharacterStarterRewardJournal)
        self.prepare(first)
        first.mark_may_have_sent('reward_1', 50)
        self.prepare(second, OTHER)
        self.assertIsNone(second.state()['tombstone'])
        second.mark_may_have_sent('reward_1', 51)
        reopened = self.registry()
        for identity in (IDENTITY, OTHER):
            child = reopened.journal(identity)
            self.assertEqual(child.identity, identity)
            self.assertEqual(child.state()['tombstone'], 'reward_1')
            with self.assertRaises(ValueError):
                child.mark_may_have_sent('reward_1', 52)
        self.assertEqual(len(self.registry_data()['characters']), 2)

    def test_create_false_only_reads_cache_no_disk_or_registration(self):
        registry = self.registry()
        before = {p.name: p.read_bytes() for p in self.directory.iterdir()}
        with patch('starter_reward_registry.os.open', side_effect=AssertionError('disk read')):
            self.assertIsNone(registry.journal(IDENTITY))
            self.assertIsNotNone(registry.journal(LEGACY_IDENTITY))
        self.assertEqual(before, {p.name: p.read_bytes() for p in self.directory.iterdir()})
        child = registry.journal(IDENTITY, create=True)
        with patch('starter_reward_registry.os.open', side_effect=AssertionError('disk read')):
            self.assertIs(registry.journal(IDENTITY), child)

    def test_identity_hash_never_interprets_a_name_as_a_path(self):
        registry = self.registry()
        identity = dict(slot=0, name='../some/path', type=255)
        child = registry.journal(identity, create=True)
        self.assertEqual(child.identity, identity)
        self.assertEqual(self.child_path(identity).name, _key(identity) + '.json')
        self.assertEqual(len(_key(identity)), 64)
        self.assertFalse((self.root / 'some').exists())
        identity['name'] = 'changed'
        self.assertNotEqual(child.identity, identity)

    def test_existing_directory_missing_or_corrupt_record_never_reinitialized(self):
        self.directory.mkdir()
        with self.assertRaises(ValueError):
            self.registry()
        self.assertFalse((self.directory / REGISTRY_FILE).exists())
        for raw in (b'null', b'{broken', b'{"schema":1,"schema":2}'):
            (self.directory / REGISTRY_FILE).write_bytes(raw)
            with self.assertRaises(ValueError):
                self.registry()
            self.assertEqual((self.directory / REGISTRY_FILE).read_bytes(), raw)

    def test_missing_corrupt_and_relabelled_children_fail_startup(self):
        registry = self.registry()
        registry.journal(IDENTITY, create=True)
        path = self.child_path()
        raw = path.read_bytes()
        path.unlink()
        with self.assertRaises(ValueError):
            self.registry()
        self.assertFalse(path.exists())
        for bad in (b'{broken', json.dumps(dict(json.loads(raw), identity=OTHER)).encode()):
            path.write_bytes(bad)
            with self.assertRaises(ValueError):
                self.registry()
            self.assertEqual(path.read_bytes(), bad)

    def test_registration_identity_digest_and_reserved_identity_checked(self):
        registry = self.registry()
        registry.journal(IDENTITY, create=True)
        original = self.registry_data()
        for identity in (OTHER, LEGACY_IDENTITY, dict(IDENTITY, slot=True)):
            data = deepcopy(original)
            data['characters'][_key(IDENTITY)]['identity'] = identity
            self.store_data(data)
            with self.assertRaises(ValueError):
                self.registry()
        data = deepcopy(original)
        data['characters']['../escape'] = data['characters'].pop(_key(IDENTITY))
        self.store_data(data)
        with self.assertRaises(ValueError):
            self.registry()

    def test_orphan_journal_not_adopted(self):
        registry = self.registry()
        CharacterStarterRewardJournal(self.child_path(), IDENTITY, create=True)
        with self.assertRaises(ValueError):
            self.registry()
        with self.assertRaises(ValueError):
            registry.journal(IDENTITY, create=True)
        self.assertTrue(registry.faulted)
        self.assertEqual(self.registry_data()['characters'], {})

    def test_interrupted_creation_is_persisted_before_child_and_never_retried(self):
        registry = self.registry()
        with patch('starter_reward_registry._RegisteredJournal', side_effect=OSError('synthetic')):
            with self.assertRaises(OSError):
                registry.journal(IDENTITY, create=True)
        self.assertEqual(self.registry_data()['characters'][_key(IDENTITY)]['state'], 'creating')
        self.assertFalse(self.child_path().exists())
        self.assertTrue(registry.faulted)
        with self.assertRaises(ValueError):
            registry.journal(IDENTITY, create=True)
        with self.assertRaises(ValueError):
            self.registry()
        self.assertFalse(self.child_path().exists())

    def test_ready_registration_failure_leaves_child_cached_but_unusable(self):
        registry = self.registry()
        write = registry._store.write
        def fail_ready(value):
            if any(e['state'] == 'ready' for e in value['characters'].values()):
                raise OSError('synthetic final registration')
            return write(value)
        with patch.object(registry._store, 'write', side_effect=fail_ready):
            with self.assertRaises(OSError):
                registry.journal(IDENTITY, create=True)
        child = registry.journal(IDENTITY)
        self.assertIsNotNone(child)
        self.assertIs(registry.journal(IDENTITY, create=True), child)
        with self.assertRaises(ValueError):
            child.advance_epoch(1)
        self.assertTrue(registry.faulted)
        self.assertEqual(self.registry_data()['characters'][_key(IDENTITY)]['state'], 'creating')
        with self.assertRaises(ValueError):
            self.registry()

    def test_global_epoch_reopen_advances_all_children_and_new_namespaces(self):
        registry = self.registry()
        first = registry.journal(IDENTITY, create=True)
        registry.journal(OTHER, create=True)
        registry.advance_epoch(9)
        self.prepare(first)
        registry.advance_epoch(10)
        with self.assertRaises(ValueError):
            first.mark_may_have_sent('reward_1', 50)
        self.assertEqual(registry.epoch_high_water, 10)
        reopened = self.registry()
        self.assertEqual(set(reopened._children), {_key(IDENTITY), _key(OTHER)})
        reopened.advance_epoch(11)
        for identity in (IDENTITY, OTHER):
            self.assertEqual(reopened.journal(identity).epoch_high_water, 11)
        third = dict(slot=2, name='future_role', type=3)
        self.assertEqual(reopened.journal(third, create=True).epoch_high_water, 11)
        for bad in (10, 0, True, MAX_CHARACTERS / 2):
            with self.assertRaises(ValueError):
                reopened.advance_epoch(bad)
        self.assertFalse(reopened.faulted)
        with self.assertRaises(ValueError):
            reopened.journal(OTHER).advance_epoch(12)
        self.assertEqual(reopened.journal(OTHER).epoch_high_water, 11)

    def test_other_registry_epoch_invalidates_preexisting_child_writer_by_cas(self):
        registry = self.registry()
        registry.advance_epoch(9)
        child = registry.journal(IDENTITY, create=True)
        self.prepare(child)
        other = self.registry()
        other.advance_epoch(10)
        raw = self.child_path().read_bytes()
        with self.assertRaises(ValueError):
            child.mark_may_have_sent('reward_1', 50)
        self.assertTrue(child.faulted)
        self.assertTrue(registry.faulted)
        self.assertEqual(self.child_path().read_bytes(), raw)
        self.assertIs(registry.journal(IDENTITY, create=True), child)
        with self.assertRaises(ValueError):
            registry.journal(OTHER, create=True)

    def test_changed_registry_same_epoch_also_invalidates_child_writer(self):
        registry = self.registry()
        registry.advance_epoch(9)
        child = registry.journal(IDENTITY, create=True)
        self.prepare(child)
        other = self.registry()
        other.journal(OTHER, create=True)
        raw = self.child_path().read_bytes()
        with self.assertRaises(ValueError):
            child.mark_may_have_sent('reward_1', 50)
        self.assertTrue(registry.faulted)
        self.assertEqual(self.child_path().read_bytes(), raw)

    def test_stale_registry_even_same_epoch_cas_latches(self):
        registry = self.registry()
        registry.advance_epoch(9)
        stale = self.registry()
        registry.advance_epoch(10)
        raw = (self.directory / REGISTRY_FILE).read_bytes()
        with self.assertRaises(ValueError):
            stale.advance_epoch(9)
        self.assertTrue(stale.faulted)
        with self.assertRaises(ValueError):
            stale.advance_epoch(11)
        self.assertEqual((self.directory / REGISTRY_FILE).read_bytes(), raw)

    def test_interrupted_epoch_advance_is_not_automatically_repaired(self):
        registry = self.registry()
        child = registry.journal(IDENTITY, create=True)
        with patch.object(child, 'advance_epoch', side_effect=OSError('synthetic')):
            with self.assertRaises(OSError):
                registry.advance_epoch(9)
        self.assertTrue(registry.faulted)
        self.assertEqual(self.registry_data()['epoch_state'], 'advancing')
        self.assertEqual(self.registry_data()['epoch_high_water'], 9)
        with self.assertRaises(ValueError):
            self.registry()

    def test_epoch_mismatch_and_legacy_lower_bound_rejected(self):
        self.legacy()
        registry = self.registry()
        registry.journal(IDENTITY, create=True)
        original = self.registry_data()
        for epoch in (19, 21):
            self.store_data(dict(original, epoch_high_water=epoch))
            with self.assertRaises(ValueError):
                self.registry()

    def test_capacity_is_finite_and_never_evicts(self):
        registry = self.registry()
        with patch('starter_reward_registry.MAX_CHARACTERS', 2):
            registry.journal(IDENTITY, create=True)
            registry.journal(OTHER, create=True)
            raw = (self.directory / REGISTRY_FILE).read_bytes()
            with self.assertRaises(ValueError):
                registry.journal(dict(slot=2, name='extra', type=0), create=True)
            self.assertFalse(registry.faulted)
            self.assertEqual((self.directory / REGISTRY_FILE).read_bytes(), raw)
        self.assertEqual(MAX_CHARACTERS, 256)

    def test_parent_directory_and_child_symlinks_are_rejected(self):
        actual = self.root / 'actual'
        actual.mkdir()
        link = self.root / 'link'
        link.symlink_to(actual, target_is_directory=True)
        for directory in (link, link / 'nested'):
            with self.assertRaises((OSError, ValueError)):
                StarterRewardRegistry(self.legacy_path, directory)
        self.assertEqual(list(actual.iterdir()), [])
        registry = self.registry()
        registry.journal(IDENTITY, create=True)
        path = self.child_path()
        other = self.root / 'target.json'
        path.rename(other)
        path.symlink_to(other)
        raw = other.read_bytes()
        with self.assertRaises((OSError, ValueError)):
            self.registry()
        with self.assertRaises((OSError, ValueError)):
            registry.advance_epoch(1)
        self.assertTrue(registry.faulted)
        self.assertEqual(other.read_bytes(), raw)

    def test_registry_lock_legacy_symlink_and_hardlinks_are_rejected(self):
        legacy = self.root / 'other.json'
        StarterRewardJournal(legacy).advance_epoch(1)
        self.legacy_path.symlink_to(legacy)
        with self.assertRaises((OSError, ValueError)):
            self.registry()
        self.legacy_path.unlink()
        self.directory.mkdir()
        (self.directory / '.registry.json.lock').symlink_to(legacy)
        raw = legacy.read_bytes()
        with self.assertRaises((OSError, ValueError)):
            self.registry()
        self.assertEqual(legacy.read_bytes(), raw)
        (self.directory / '.registry.json.lock').unlink()
        os.link(legacy, self.legacy_path)
        with self.assertRaises(ValueError):
            self.registry()

    def test_directory_or_child_unsafe_ownership_and_permissions_fail_closed(self):
        registry = self.registry()
        registry.journal(IDENTITY, create=True)
        self.child_path().chmod(0o666)
        with self.assertRaises(ValueError):
            self.registry()
        self.child_path().chmod(0o600)
        self.directory.chmod(0o777)
        with self.assertRaises(ValueError):
            self.registry()
        self.directory.chmod(0o700)
        with patch('starter_reward_registry.os.geteuid', return_value=os.geteuid() + 1):
            with self.assertRaises(ValueError):
                self.registry()

    def test_replaced_directory_cannot_become_same_live_namespace(self):
        registry = self.registry()
        old = self.root / 'old'
        self.directory.rename(old)
        self.directory.mkdir()
        with self.assertRaises(ValueError):
            registry.advance_epoch(1)
        self.assertTrue(registry.faulted)
        self.assertEqual(list(self.directory.iterdir()), [])

    def test_directory_initialization_fsync_failure_leaves_fail_closed_marker(self):
        with patch('starter_reward_registry.os.fsync', side_effect=OSError('synthetic')):
            with self.assertRaises(OSError):
                self.registry()
        self.assertTrue(self.directory.exists())
        self.assertFalse((self.directory / REGISTRY_FILE).exists())
        with self.assertRaises(ValueError):
            self.registry()

    def test_storage_write_replace_and_directory_sync_failures_latch(self):
        for phase in ('write', 'replace', 'file_fsync', 'directory_fsync'):
            with self.subTest(phase=phase), tempfile.TemporaryDirectory(dir=self.root) as temp:
                registry = StarterRewardRegistry(self.legacy_path, Path(temp) / 'registry')
                original = os.fsync
                calls = [0]
                def fsync(fd):
                    calls[0] += 1
                    if calls[0] == (1 if phase == 'file_fsync' else 2):
                        raise OSError('synthetic')
                    return original(fd)
                mocked = (patch('durable_json_store.os.fsync', side_effect=fsync)
                          if 'fsync' in phase else
                          patch('durable_json_store.os.' + phase, side_effect=OSError('synthetic')))
                with mocked, self.assertRaises(OSError):
                    registry.advance_epoch(1)
                self.assertTrue(registry.faulted)
                with self.assertRaises(ValueError):
                    registry.advance_epoch(2)
                self.assertIsNone(registry.journal(IDENTITY))

    def test_strict_input_types_before_namespace_changes(self):
        registry = self.registry()
        raw = (self.directory / REGISTRY_FILE).read_bytes()
        for identity in (None, {}, dict(IDENTITY, slot=True), dict(IDENTITY, extra=1)):
            with self.assertRaises(ValueError):
                registry.journal(identity, create=True)
        for create in (None, 1, 'yes'):
            with self.assertRaises(ValueError):
                registry.journal(IDENTITY, create=create)
        self.assertEqual((self.directory / REGISTRY_FILE).read_bytes(), raw)


if __name__ == '__main__':
    unittest.main()
