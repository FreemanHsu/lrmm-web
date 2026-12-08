"""T424: synthetic snapshots and private temporary journals only."""
import _paths
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from durable_json_store import AtomicJSONStore
from starter_reward_snapshot import canonical_baseline, character_baseline, compare_postcondition
from starter_reward_journal import (StarterRewardJournal, CharacterStarterRewardJournal,
                                    CHARACTER_SCHEMA, _validate, _validate_character)
from test_starter_reward_snapshot import snapshot, destination, manifest, item
from test_starter_reward_journal import request, event

IDENTITY = dict(slot=2, name='1707120702', type=0)
OTHER = dict(slot=0, name='synthetic_other', type=1)


def selected(value, identity=IDENTITY, gold=12000, points=5):
    value['identity'] = deepcopy(identity)
    value['world']['player'].update(name=identity['name'], type=identity['type'], gold=gold)
    value['world']['skill_points'] = points
    return value


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                    ensure_ascii=True).encode('ascii')).hexdigest()


class CharacterBaselineTests(unittest.TestCase):
    def test_legacy_bytes_are_unchanged(self):
        baseline = canonical_baseline(snapshot())
        old_destination = destination()
        # This fixture intentionally models the pre-T619 serialized schema.
        # New live projections have named growth fields; legacy digests stay.
        for pet in old_destination['world']['pets'].values():
            for field in ('experience', 'base_experience', 'next_experience'):pet.pop(field)
        result = compare_postcondition(baseline, old_destination, manifest(), 'destination_entry')
        self.assertEqual(baseline['digest'], '4b97d15774e8f9656f821857743e70f644bc5553158daf502755e1b6e62130c4')
        self.assertEqual(digest(baseline), 'ca33c7d45df655bd316c68fe45a5d0946b44e70c369c3129d8471044a65f3933')
        self.assertEqual(result['digest'], '33e65732d6a30fdc205890a70ad54ea5d0a16eeff04e0167f175e90698b11207')
        self.assertEqual(digest(result), '8fd809e3f1b9e8bd862687c906d05b75f8e51cfd9d1dc690de52569334a8e63b')
        with self.assertRaises(ValueError):
            canonical_baseline(selected(snapshot()))

    def test_saved_balances_and_all_selected_slots(self):
        for identity in (IDENTITY, OTHER, snapshot()['identity']):
            for gold, points in ((12000, 5), (0, 0), (0xffffffff, 65535)):
                with self.subTest(identity=identity, gold=gold, points=points):
                    source = selected(snapshot(), identity, gold, points)
                    baseline = character_baseline(source)
                    self.assertEqual(baseline['schema'], 'lrmm-starter-character-baseline-v1')
                    self.assertEqual(baseline['snapshot']['world']['player']['gold'], gold)
                    self.assertEqual(baseline['snapshot']['world']['skill_points'], points)
                    result = compare_postcondition(baseline, selected(destination(), identity, gold, points),
                                                   manifest(), 'destination_entry')
                    self.assertEqual(result['state'], 'visible_targets_match')
                    source['world']['player']['gold'] = 1
                    self.assertEqual(baseline['snapshot']['world']['player']['gold'], gold)

    def test_changed_balances_and_identity_are_explicit_differences(self):
        baseline = character_baseline(selected(snapshot()))
        result = compare_postcondition(baseline, selected(destination(), OTHER, 11999, 4),
                                       manifest(), 'destination_entry')
        self.assertEqual({d['path']: d['expected'] for d in result['differences']},
                         {'identity': IDENTITY, 'player.gold': 12000, 'skill_points': 5})
        altered = deepcopy(baseline)
        altered['snapshot']['world']['player']['gold'] = 11999
        with self.assertRaises(ValueError):
            compare_postcondition(altered, selected(destination()), manifest(), 'destination_entry')

    def test_strict_balances_complete_barriers_and_empty_assets(self):
        for field, bad_values in (('gold', (True, None, -1, 0x100000000)),
                                  ('skill_points', (True, None, -1, 65536))):
            for bad in bad_values:
                source = selected(snapshot())
                target = source['world']['player'] if field == 'gold' else source['world']
                target[field] = bad
                with self.subTest(field=field, bad=bad), self.assertRaises(ValueError):
                    character_baseline(source)
        for mutate in (
            lambda s: s['world'].update(map='057'),
            lambda s: s['world']['player'].update(nickname=1),
            lambda s: s['world']['inventory']['pocket'].update({'0': item(0, 5904)}),
            lambda s: s['world']['inventory']['equipment'].update({'0': item(0, 5904)}),
            lambda s: s['world'].update(skills=[dict(skill=1, level=1, allocated_sp=0)]),
            lambda s: s['world'].update(quests={'1': 1}),
            lambda s: s['barriers']['gold'].update(current=False),
            lambda s: s['owner'].update(retired_count=1),
        ):
            source = selected(snapshot())
            mutate(source)
            with self.assertRaises(ValueError):
                character_baseline(source)

    def test_precise_schema_dispatch_and_digest_required(self):
        baseline = character_baseline(selected(snapshot()))
        for field, value in (('schema', 'unknown'), ('schema', 'lrmm-starter-baseline-v1'),
                             ('digest', '0' * 64), ('profile', 'unknown')):
            altered = deepcopy(baseline)
            altered[field] = value
            with self.assertRaises(ValueError):
                compare_postcondition(altered, selected(destination()), manifest(), 'reentry')


class CharacterJournalTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.path = Path(temporary.name).resolve() / 'character.json'
        self.baseline = character_baseline(selected(snapshot()))
        self.manifest = manifest()

    def create(self, path=None, identity=IDENTITY):
        return CharacterStarterRewardJournal(path or self.path, identity, create=True)

    def prepare(self, journal):
        return journal.prepare(request(), self.baseline, self.manifest)

    def test_explicit_creation_is_durable_and_identity_detached(self):
        with self.assertRaises(ValueError):
            CharacterStarterRewardJournal(self.path, IDENTITY)
        self.assertFalse(self.path.exists())
        identity = deepcopy(IDENTITY)
        journal = self.create(identity=identity)
        raw = self.path.read_bytes()
        identity['name'] = 'mutated'
        journal.identity['name'] = 'also_mutated'
        self.assertEqual(journal.identity, IDENTITY)
        self.assertEqual(journal.state()['identity'], IDENTITY)
        self.assertEqual(journal.state()['schema'], CHARACTER_SCHEMA)
        self.assertEqual(json.loads(raw)['identity'], IDENTITY)
        self.assertEqual(journal.state()['revision'], 0)
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)
        self.assertEqual(CharacterStarterRewardJournal(self.path, IDENTITY).state(), journal.state())
        with self.assertRaises(ValueError):
            self.create()
        self.assertEqual(self.path.read_bytes(), raw)

    def test_exact_identity_and_create_types_required(self):
        for bad in (None, dict(IDENTITY, slot=True), dict(IDENTITY, type=True),
                    dict(IDENTITY, name=''), dict(IDENTITY, extra=1)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.create(identity=bad)
        for create in (1, None, 'true'):
            with self.assertRaises(ValueError):
                CharacterStarterRewardJournal(self.path, IDENTITY, create=create)
        self.assertFalse(self.path.exists())

    def test_schema_separation_and_legacy_tombstone_preserved(self):
        legacy_path = self.path.with_name('legacy.json')
        legacy = StarterRewardJournal(legacy_path)
        legacy.prepare(request(), canonical_baseline(snapshot()), self.manifest)
        legacy.mark_may_have_sent('reward_1', 50)
        old = legacy_path.read_bytes()
        self.assertEqual(_validate(json.loads(old))['tombstone'], 'reward_1')
        with self.assertRaises(ValueError):
            CharacterStarterRewardJournal(legacy_path, snapshot()['identity'])
        journal = self.create()
        self.prepare(journal)
        with self.assertRaises(ValueError):
            _validate(json.loads(self.path.read_bytes()))
        with self.assertRaises(ValueError):
            StarterRewardJournal(self.path)
        with self.assertRaises(ValueError):
            legacy.prepare(request('new'), self.baseline, self.manifest)
        self.assertEqual(legacy_path.read_bytes(), old)

    def test_wrong_identity_rejected_when_empty_prepared_or_marked(self):
        journal = self.create()
        for stage in ('empty', 'prepared', 'marked'):
            if stage == 'prepared':
                self.prepare(journal)
            if stage == 'marked':
                journal.mark_may_have_sent('reward_1', 50)
            raw = self.path.read_bytes()
            with self.assertRaises(ValueError):
                CharacterStarterRewardJournal(self.path, OTHER)
            with self.assertRaises(ValueError):
                journal.prepare(request(), character_baseline(selected(snapshot(), OTHER)), self.manifest)
            self.assertEqual(self.path.read_bytes(), raw)
        journal.seal_source('reward_1', 'entry_changed')
        raw = self.path.read_bytes()
        with self.assertRaises(ValueError):
            journal.record_postcondition('reward_1', selected(destination(), OTHER), 'destination_entry')
        self.assertEqual(self.path.read_bytes(), raw)

    def test_same_request_across_journals_is_independent(self):
        first = self.create()
        second = self.create(self.path.with_name('other.json'), OTHER)
        self.prepare(first)
        first.mark_may_have_sent('reward_1', 50)
        second.prepare(request(), character_baseline(selected(snapshot(), OTHER, 4, 8)), self.manifest)
        self.assertEqual(second.get('reward_1')['delivery']['state'], 'prepared')
        self.assertIsNone(second.state()['tombstone'])
        second.mark_may_have_sent('reward_1', 60)
        self.assertEqual(first.get('reward_1')['identity'], IDENTITY)
        self.assertEqual(second.get('reward_1')['identity'], OTHER)
        self.assertEqual(first.get('reward_1')['source']['write_sequence'], 50)
        for journal, identity in ((first, IDENTITY), (second, OTHER)):
            with self.assertRaises(ValueError):
                journal.prepare(request('again'), character_baseline(selected(snapshot(), identity)), self.manifest)

    def test_restart_prepared_is_unsendable_and_marked_is_permanent(self):
        journal = self.create()
        self.prepare(journal)
        raw = self.path.read_bytes()
        loaded = CharacterStarterRewardJournal(self.path, IDENTITY)
        self.assertEqual(loaded.get('reward_1')['delivery'],
                         dict(state='not_sent', reason='restart_before_write'))
        with self.assertRaises(ValueError):
            loaded.mark_may_have_sent('reward_1', 50)
        self.assertEqual(self.path.read_bytes(), raw)
        journal.mark_may_have_sent('reward_1', 50)
        loaded = CharacterStarterRewardJournal(self.path, IDENTITY)
        self.assertEqual(loaded.get('reward_1')['source']['reason'], 'restart')
        with self.assertRaises(ValueError):
            loaded.observe_validated('reward_1', event())
        result = loaded.record_postcondition('reward_1', selected(destination()), 'destination_entry')
        self.assertEqual(result['comparison']['state'], 'visible_targets_match')
        loaded.record_postcondition('reward_1', selected(destination(epoch=12)), 'reentry')
        raw = self.path.read_bytes()
        again = CharacterStarterRewardJournal(self.path, IDENTITY)
        self.assertTrue(again.get('reward_1')['prevents_profile_repeat'])
        self.assertEqual(_validate_character(json.loads(raw), IDENTITY), json.loads(raw))
        self.assertEqual(self.path.read_bytes(), raw)

    def test_corrupt_or_swapped_files_are_never_recreated(self):
        self.create()
        valid = json.loads(self.path.read_bytes())
        for bad in (b'{broken', b'null', json.dumps(dict(valid, identity=OTHER)).encode(),
                    json.dumps(dict(valid, identity=dict(IDENTITY, slot=True))).encode()):
            self.path.write_bytes(bad)
            for create in (False, True):
                with self.assertRaises(ValueError):
                    CharacterStarterRewardJournal(self.path, IDENTITY, create=create)
            self.assertEqual(self.path.read_bytes(), bad)

    def test_persisted_operation_binding_cannot_be_relabelled(self):
        journal = self.create()
        self.prepare(journal)
        stored = json.loads(self.path.read_bytes())
        altered = deepcopy(stored)
        altered['operations'][0]['baseline'] = character_baseline(selected(snapshot(), OTHER))
        with self.assertRaises(ValueError):
            _validate_character(altered, IDENTITY)
        journal.mark_may_have_sent('reward_1', 50)
        journal.seal_source('reward_1', 'entry_changed')
        journal.record_postcondition('reward_1', selected(destination()), 'destination_entry')
        stored = json.loads(self.path.read_bytes())
        for malformed in (None, [], {}):
            altered = deepcopy(stored)
            altered['operations'][0]['postcondition']['destination_entry']['snapshot'] = malformed
            with self.assertRaises(ValueError):
                _validate_character(altered, IDENTITY)
        altered = deepcopy(stored)
        altered['operations'][0]['postcondition']['destination_entry'] = compare_postcondition(
            self.baseline, selected(destination(), OTHER), self.manifest, 'destination_entry')
        with self.assertRaises(ValueError):
            _validate_character(altered, IDENTITY)

    def test_new_schema_is_not_accepted_by_legacy_even_for_legacy_identity(self):
        legacy_path = self.path.with_name('legacy.json')
        legacy = StarterRewardJournal(legacy_path)
        with self.assertRaises(ValueError):
            legacy.prepare(request(), character_baseline(snapshot()), self.manifest)
        self.assertFalse(legacy_path.exists())
        journal = self.create()
        with self.assertRaises(ValueError):
            journal.prepare(request(), canonical_baseline(snapshot()), self.manifest)
        self.assertEqual(journal.state()['operations'], [])

    def test_creation_cas_does_not_overwrite_racing_creator(self):
        original = AtomicJSONStore.write
        winner = []
        def race(store, value):
            with patch.object(AtomicJSONStore, 'write', original):
                winner.append(self.create())
            return original(store, value)
        with patch.object(AtomicJSONStore, 'write', race), self.assertRaises(ValueError):
            self.create()
        self.assertEqual(len(winner), 1)
        self.assertEqual(json.loads(self.path.read_bytes())['identity'], IDENTITY)

    def test_stale_instance_cas_failure_latches_without_overwriting(self):
        journal = self.create()
        stale = CharacterStarterRewardJournal(self.path, IDENTITY)
        journal.advance_epoch(9)
        raw = self.path.read_bytes()
        with self.assertRaises(ValueError):
            stale.advance_epoch(8)
        self.assertTrue(stale.faulted)
        self.assertEqual(self.path.read_bytes(), raw)
        with self.assertRaises(ValueError):
            self.prepare(stale)

    def test_mark_atomic_failures_preserve_uncertain_lock(self):
        for failure in ('write', 'file_fsync', 'replace', 'directory_fsync'):
            with self.subTest(failure=failure):
                path = self.path.with_name(failure + '.json')
                journal = self.create(path)
                self.prepare(journal)
                raw = path.read_bytes()
                original_sync = os.fsync
                count = [0]
                def fsync(fd):
                    count[0] += 1
                    if count[0] == (1 if failure == 'file_fsync' else 2):
                        raise OSError('synthetic fsync')
                    return original_sync(fd)
                mocked = (patch('durable_json_store.os.fsync', side_effect=fsync)
                          if 'fsync' in failure else
                          patch('durable_json_store.os.' + failure, side_effect=OSError('synthetic')))
                with mocked, self.assertRaises(OSError):
                    journal.mark_may_have_sent('reward_1', 50)
                self.assertTrue(journal.faulted)
                self.assertEqual(journal.state()['uncertain_mark'], 'reward_1')
                self.assertTrue(journal.get('reward_1')['prevents_profile_repeat'])
                with self.assertRaises(ValueError):
                    journal.mark_may_have_sent('reward_1', 51)
                if failure != 'directory_fsync':
                    self.assertEqual(path.read_bytes(), raw)
                else:
                    self.assertEqual(json.loads(path.read_bytes())['tombstone'], 'reward_1')

    def test_initialization_failure_propagates_without_empty_fallback(self):
        with patch('durable_json_store.os.replace', side_effect=OSError('synthetic')):
            with self.assertRaises(OSError):
                self.create()
        self.assertFalse(self.path.exists())
        with self.assertRaises(ValueError):
            CharacterStarterRewardJournal(self.path, IDENTITY)


if __name__ == '__main__':
    unittest.main()
