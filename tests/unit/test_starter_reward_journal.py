"""Pure synthetic business evidence and private temporary-directory faults."""
import _paths
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import fcntl
import hashlib
import json
import os
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

from pet_view import PetView
from starter_reward_snapshot import canonical_baseline
from starter_reward_journal import (StarterRewardJournal, MAX_OPERATIONS,
                                    MAX_OBSERVATIONS, MAX_BYTES, _validate)
from test_starter_reward_snapshot import snapshot, destination, manifest, item, pet_packet


def request(request_id='reward_1', epoch=10, generation=20):
    return dict(request_id=request_id, epoch=epoch, entry_generation=generation,
                npc=dict(id=1, resource=383, map='130', cell=[134, 151]),
                menu_revision=2, choice=2)


def event(sequence=51, kind='57', payload=None, epoch=10, generation=20):
    if payload is None:
        payload = {'nickname': 1}
    return dict(epoch=epoch, entry_generation=generation, sequence=sequence,
                kind=kind, payload=payload)


def pet_payload():
    parsed = PetView.from_packet(pet_packet(0, 208)).public()
    result = {key: parsed['origin'][key] for key in ('record_hex', 'raw_hash')}
    result.update({key: parsed['view'][key] for key in ('storage', 'slot', 'resource', 'variant')})
    return result


class StarterRewardJournalTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name).resolve() / 'starter.json'
        self.journal = StarterRewardJournal(self.path)
        self.baseline = canonical_baseline(snapshot())
        self.manifest = manifest()

    def prepare(self, identity='reward_1', journal=None):
        return (journal or self.journal).prepare(request(identity), self.baseline, self.manifest)

    def marked(self):
        self.prepare()
        return self.journal.mark_may_have_sent('reward_1', 50)

    def disk(self):
        return json.loads(self.path.read_bytes())

    def assert_locked(self, journal=None):
        journal = journal or self.journal
        self.assertTrue(journal.faulted)
        self.assertTrue(journal.state()['blocks_actions'])
        with patch.object(journal._store, 'write') as write:
            for action in (lambda: journal.advance_epoch(20),
                           lambda: journal.mark_not_sent('reward_1', 'cancelled'),
                           lambda: journal.mark_may_have_sent('reward_1', 90),
                           lambda: journal.seal_source('reward_1', 'timeout'),
                           lambda: journal.observe_validated('reward_1', event(90)),
                           lambda: journal.record_postcondition('reward_1', destination(), 'reentry'),
                           lambda: self.prepare('new_id', journal)):
                with self.assertRaises(ValueError):
                    action()
            write.assert_not_called()

    def test_prepare_publishes_only_after_synchronous_store_returns(self):
        original = self.journal._store.write
        observations = []
        def write(value):
            observations.append(self.journal.state())
            original(value)
            observations.append(self.journal.state())
        with patch.object(self.journal._store, 'write', side_effect=write):
            result, created = self.prepare()
        self.assertTrue(created)
        self.assertEqual([r['revision'] for r in observations], [0, 0])
        self.assertEqual([r['operations'] for r in observations], [[], []])
        self.assertEqual(result['operation_revision'], 1)
        self.assertEqual(self.disk()['revision'], 1)
        self.assertEqual(os.stat(self.path).st_mode & 0o777, 0o600)
        self.assertEqual(self.journal.epoch_high_water, 10)

    def test_same_id_queries_without_io_but_different_intent_rejected(self):
        self.prepare()
        before = self.path.read_bytes()
        with patch.object(self.journal._store, 'write') as write:
            self.assertFalse(self.prepare()[1])
            write.assert_not_called()
        for mutation in ('menu_revision', 'npc', 'baseline', 'manifest'):
            req, base, config = request(), deepcopy(self.baseline), deepcopy(self.manifest)
            if mutation == 'menu_revision':
                req['menu_revision'] += 1
            elif mutation == 'npc':
                req['npc']['cell'][0] += 1
            elif mutation == 'baseline':
                changed = snapshot()
                changed['world']['player']['cell'][0] += 1
                base = canonical_baseline(changed)
            else:
                config['item_totals'][0]['expected_quantity'] += 1
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                self.journal.prepare(req, base, config)
        self.assertEqual(self.path.read_bytes(), before)

    def test_receipt_has_exact_immutable_public_intent_envelope(self):
        result, _ = self.prepare()
        expected = dict(epoch=10, request_id='reward_1', profile='starter383-first-grant-v1',
                        npc_key='5:1', expected_resource=383, revision=2,
                        baseline_digest=self.baseline['digest'])
        self.assertEqual(result['intent'], expected)
        for field in expected:
            altered = dict(expected, **{field: None})
            self.assertNotEqual(self.journal.get('reward_1')['intent'], altered)
        result['intent'].clear()
        self.assertEqual(self.journal.get('reward_1')['intent'], expected)

    def test_full_baseline_manifest_and_binding_revalidated(self):
        variants = []
        b = deepcopy(self.baseline)
        b['snapshot']['world']['player']['gold'] = 1
        variants.append((request(), b, self.manifest))
        m = deepcopy(self.manifest)
        m['pet_calls'][0]['configuration']['sp'] = 1
        variants.append((request(), self.baseline, m))
        req = request()
        req['entry_generation'] += 1
        variants.append((req, self.baseline, self.manifest))
        for req, base, config in variants:
            with self.assertRaises(ValueError):
                self.journal.prepare(req, base, config)
        self.assertFalse(self.path.exists())

    def test_strict_types_unknown_fields_and_cycles_rejected_without_io(self):
        variants = []
        for field, value in (('epoch', True), ('menu_revision', 0), ('choice', True),
                             ('request_id', 'x' * 81), ('request_id', 'bad id')):
            req = request()
            req[field] = value
            variants.append(req)
        req = request()
        req['credentials'] = 'must not be admitted'
        variants.append(req)
        req = request()
        req['npc']['cell'] = (1, 2)
        variants.append(req)
        req = request()
        req['npc']['cell'] = [req]
        variants.append(req)
        for req in variants:
            with self.assertRaises(ValueError):
                self.journal.prepare(req, self.baseline, self.manifest)
        self.assertFalse(self.journal.faulted)
        self.assertFalse(self.path.exists())

    def test_one_current_prepared_then_not_sent_allows_new_intent(self):
        self.prepare()
        with self.assertRaises(ValueError):
            self.prepare('new_id')
        result = self.journal.mark_not_sent('reward_1', 'guard_rejected')
        self.assertFalse(result['blocks_actions'])
        self.assertFalse(result['prevents_profile_repeat'])
        self.assertTrue(self.prepare('new_id')[1])
        with self.assertRaises(ValueError):
            self.journal.mark_may_have_sent('reward_1', 50)
        self.assertFalse(self.prepare()[1])

    def test_mark_is_permanent_and_duplicate_mark_never_grants_second_write(self):
        result = self.marked()
        self.assertEqual(result['delivery']['state'], 'may_have_sent')
        self.assertTrue(result['prevents_profile_repeat'])
        before = self.path.read_bytes()
        for action in (lambda: self.journal.mark_may_have_sent('reward_1', 51),
                       lambda: self.journal.mark_not_sent('reward_1', 'cancelled'),
                       lambda: self.prepare('bypass')):
            with self.assertRaises(ValueError):
                action()
        self.assertEqual(self.path.read_bytes(), before)
        self.journal.seal_source('reward_1', 'send_failed')
        self.assertEqual(self.journal.get('reward_1')['delivery']['state'], 'may_have_sent')
        self.assertFalse(self.prepare()[1])

    def test_restart_prepared_read_only_not_sent_and_cannot_resume(self):
        self.prepare()
        before = self.path.read_bytes()
        restarted = StarterRewardJournal(self.path)
        result = restarted.get('reward_1')
        self.assertEqual(result['delivery'], dict(state='not_sent', reason='restart_before_write'))
        self.assertEqual(result['stored_delivery']['state'], 'prepared')
        self.assertTrue(result['prior_session'])
        self.assertFalse(result['blocks_actions'])
        self.assertEqual(self.path.read_bytes(), before)
        self.assertFalse(self.prepare(journal=restarted)[1])
        with self.assertRaises(ValueError):
            restarted.mark_may_have_sent('reward_1', 50)
        self.assertTrue(self.prepare('new_id', restarted)[1])
        self.assertEqual(self.disk()['operations'][0]['delivery']['state'], 'prepared')

    def test_restart_marked_is_sealed_no_source_replay_or_profile_repeat(self):
        self.marked()
        self.journal.observe_validated('reward_1', event())
        before = self.path.read_bytes()
        restarted = StarterRewardJournal(self.path)
        result = restarted.get('reward_1')
        self.assertEqual(result['source']['state'], 'sealed')
        self.assertEqual(result['source']['reason'], 'restart')
        self.assertEqual(result['delivery']['state'], 'may_have_sent')
        self.assertEqual(self.path.read_bytes(), before)
        for action in (lambda: restarted.observe_validated('reward_1', event(52)),
                       lambda: self.prepare('bypass', restarted)):
            with self.assertRaises(ValueError):
                action()
        compared = restarted.record_postcondition('reward_1', destination(generation=1), 'reentry')
        self.assertTrue(compared['recorded'])
        self.assertEqual(compared['comparison']['state'], 'visible_targets_match')
        self.assertEqual(compared['receipt']['persistence']['state'], 'unverified')
        self.assertTrue(compared['receipt']['prevents_profile_repeat'])

    def test_source_only_allows_finite_business_shapes_and_monotonic_generation(self):
        self.marked()
        vectors = [event(51, '85', {'slot': 0, 'item': item(0, 8326)}),
                   event(52, '85', {'slot': 0, 'item': None}),
                   event(53, '67', pet_payload()),
                   event(54, '42', {'quest': 65535, 'state': 255}), event(55)]
        for vector in vectors:
            self.journal.observe_validated('reward_1', vector)
        self.assertEqual(self.disk()['operations'][0]['source']['events'], vectors)
        self.assertEqual(self.journal.get('reward_1')['source']['observation_count'], 5)
        before = self.path.read_bytes()
        invalid = [event(55), event(50), event(56, epoch=9), event(56, generation=19),
                   event(56, '43', {}), event(56, '85', {'slot': 0, 'item': item(1, 8326)}),
                   event(56, '57', {'nickname': True}), event(56, '57', {'nickname': 1, 'raw': 'bad'})]
        altered = pet_payload()
        altered['record_hex'] = '00' * 120
        invalid.append(event(56, '67', altered))
        for vector in invalid:
            with self.assertRaises(ValueError):
                self.journal.observe_validated('reward_1', vector)
        self.assertEqual(self.path.read_bytes(), before)
        self.journal.seal_source('reward_1', 'entry_changed')
        with self.assertRaises(ValueError):
            self.journal.observe_validated('reward_1', event(56))

    def test_source_capacity_seals_durably_without_eviction(self):
        self.marked()
        for sequence in range(51, 51 + MAX_OBSERVATIONS):
            self.journal.observe_validated('reward_1', event(sequence))
        previous = deepcopy(self.disk()['operations'][0]['source']['events'])
        result = self.journal.observe_validated('reward_1', event(51 + MAX_OBSERVATIONS))
        self.assertEqual(result['source']['reason'], 'observation_overflow')
        self.assertEqual(result['source']['state'], 'sealed')
        self.assertEqual(self.disk()['operations'][0]['source']['events'], previous)
        self.assertEqual(len(previous), 256)
        with self.assertRaises(ValueError):
            self.journal.observe_validated('reward_1', event(52 + MAX_OBSERVATIONS))

    def test_epoch_high_water_durable_monotonic_and_stale_mark_rejected(self):
        self.journal.advance_epoch(9)
        self.prepare()
        self.journal.advance_epoch(11)
        with self.assertRaises(ValueError):
            self.journal.mark_may_have_sent('reward_1', 50)
        with self.assertRaises(ValueError):
            self.journal.advance_epoch(10)
        restarted = StarterRewardJournal(self.path)
        self.assertEqual(restarted.epoch_high_water, 11)
        with self.assertRaises(ValueError):
            self.prepare('old_epoch', restarted)
        self.assertEqual(self.disk()['epoch_high_water'], 11)

    def test_postconditions_recompute_complete_results_and_keep_axes_independent(self):
        self.marked()
        with self.assertRaises(ValueError):
            self.journal.record_postcondition('reward_1', destination(), 'destination_entry')
        self.journal.seal_source('reward_1', 'entry_changed')
        incomplete = destination()
        incomplete['barriers']['quests43']['complete'] = False
        before = self.path.read_bytes()
        result = self.journal.record_postcondition('reward_1', incomplete, 'destination_entry')
        self.assertFalse(result['recorded'])
        self.assertEqual(result['comparison']['state'], 'incomplete')
        self.assertEqual(self.path.read_bytes(), before)
        result = self.journal.record_postcondition('reward_1', destination(), 'destination_entry')
        self.assertTrue(result['recorded'])
        self.assertEqual(result['comparison']['state'], 'visible_targets_match')
        self.assertFalse(result['receipt']['blocks_actions'])
        self.assertEqual(result['receipt']['delivery']['state'], 'may_have_sent')
        self.assertEqual(result['receipt']['source']['state'], 'sealed')
        for stage, snap in (('destination_entry', destination()), ('reentry', destination())):
            with self.assertRaises(ValueError):
                self.journal.record_postcondition('reward_1', snap, stage)
        partial = destination(epoch=12, generation=1)
        partial['world']['inventory']['pocket'].pop('0')
        result = self.journal.record_postcondition('reward_1', partial, 'reentry')
        self.assertEqual(result['comparison']['state'], 'mismatch')
        self.assertTrue(result['receipt']['blocks_actions'])
        self.assertEqual(result['receipt']['persistence'], {'state': 'unverified'})
        self.assertEqual(StarterRewardJournal(self.path).get('reward_1')['postcondition'], result['receipt']['postcondition'])
        with self.assertRaises(ValueError):
            self.journal.record_postcondition('reward_1', destination(epoch=13), 'reentry')

    def test_followup_after_wearing_and_quest_keeps_both_comparisons_and_tombstone(self):
        self.marked()
        self.journal.seal_source('reward_1', 'entry_changed')
        self.journal.record_postcondition('reward_1', destination(), 'destination_entry')
        later = destination(epoch=12, generation=1)
        world = later['world']
        world.update(map='161', quests={'132': 1}, skill_points=6)
        bag = world['inventory']['pocket']
        key = next(k for k,v in bag.items() if v['item'] == 5905)
        world['inventory']['equipment']['3'] = dict(bag.pop(key), slot=3)
        self.journal.record_postcondition('reward_1', later, 'reentry')
        for journal in (self.journal, StarterRewardJournal(self.path)):
            r = journal.get('reward_1')
            self.assertEqual(r['postcondition']['reentry']['state'], 'mismatch')
            self.assertEqual(r['postcondition']['destination_entry']['state'], 'visible_targets_match')
            self.assertFalse(r['blocks_actions'])
            self.assertTrue(r['prevents_profile_repeat'])
            self.assertEqual(r['persistence']['state'], 'unverified')
            with self.assertRaises(ValueError):
                self.prepare('another', journal)

    def test_progress_does_not_explain_missing_scroll_without_living_pet(self):
        self.marked()
        self.journal.seal_source('reward_1', 'entry_changed')
        self.journal.record_postcondition('reward_1', destination(), 'destination_entry')
        later = destination(epoch=12, generation=1)
        later['world'].update(map='161', quests={'132': 1}, skill_points=6)
        bag = later['world']['inventory']['pocket']
        next(v for v in bag.values() if v['item'] == 8115)['count'] -= 1
        self.journal.record_postcondition('reward_1', later, 'reentry')
        self.assertTrue(self.journal.state()['blocks_actions'])

    def test_inputs_receipts_and_state_are_detached(self):
        req, base, config = request(), deepcopy(self.baseline), deepcopy(self.manifest)
        result, _ = self.journal.prepare(req, base, config)
        req['npc']['cell'].clear()
        base['snapshot']['world'].clear()
        config['item_calls'].clear()
        result['delivery']['state'] = 'may_have_sent'
        state = self.journal.state()
        state['operations'].clear()
        self.assertEqual(len(self.journal.state()['operations']), 1)
        self.assertEqual(self.journal.get('reward_1')['delivery']['state'], 'prepared')
        self.assertNotIn('record_hex', json.dumps(self.journal.get('reward_1')))
        self.journal.mark_may_have_sent('reward_1', 50)
        vector = event()
        self.journal.observe_validated('reward_1', vector)
        vector['payload']['nickname'] = 9
        self.assertEqual(self.disk()['operations'][0]['source']['events'][0]['payload']['nickname'], 1)

    def test_file_and_operation_limits_fail_closed_without_eviction(self):
        self.prepare()
        self.journal.mark_not_sent('reward_1', 'cancelled')
        before = self.path.read_bytes()
        self.assertLess(len(before), MAX_BYTES)
        self.journal._store._max_bytes = len(before) + 10
        with self.assertRaises(ValueError):
            self.prepare('too_large')
        self.assertEqual(self.path.read_bytes(), before)
        self.assert_locked()
        # Independent pure schema bound: the real 1MiB byte limit can stop
        # history earlier, and cannot be raised through a production argument.
        value = json.loads(before)
        value['operations'] = [deepcopy(value['operations'][0]) for _ in range(MAX_OPERATIONS + 1)]
        with self.assertRaises(ValueError):
            _validate(value)
        journal = StarterRewardJournal(self.path)
        journal._data['operations'] = [deepcopy(journal._data['operations'][0]) for _ in range(MAX_OPERATIONS)]
        with patch.object(journal._store, 'write') as write:
            with self.assertRaisesRegex(ValueError, 'capacity'):
                self.prepare('over_count', journal)
            write.assert_not_called()

    def test_prepare_failure_never_publishes_request_or_revision(self):
        with patch('durable_json_store.os.replace', side_effect=OSError('synthetic')):
            with self.assertRaises(OSError):
                self.prepare()
        self.assertEqual(self.journal.state()['revision'], 0)
        self.assertEqual(self.journal.state()['operations'], [])
        self.assertFalse(self.path.exists())
        self.assert_locked()

    def test_mark_faults_preserve_revision_and_conservatively_block(self):
        for failure in ('write', 'file_fsync', 'replace', 'directory_fsync'):
            with self.subTest(failure=failure):
                path = self.path.parent / (failure + '.json')
                journal = StarterRewardJournal(path)
                self.prepare(journal=journal)
                before = path.read_bytes()
                real_sync = os.fsync
                calls = [0]
                def fsync(fd):
                    calls[0] += 1
                    if calls[0] == (1 if failure == 'file_fsync' else 2):
                        raise OSError('synthetic sync fault')
                    return real_sync(fd)
                if failure in ('file_fsync', 'directory_fsync'):
                    mocked = patch('durable_json_store.os.fsync', side_effect=fsync)
                else:
                    mocked = patch('durable_json_store.os.' + failure, side_effect=OSError('synthetic'))
                with mocked, self.assertRaises(OSError):
                    journal.mark_may_have_sent('reward_1', 50)
                result = journal.get('reward_1')
                self.assertEqual(result['operation_revision'], 1)
                self.assertEqual(result['delivery']['state'], 'may_have_sent')
                self.assertEqual(result['stored_delivery']['state'], 'prepared')
                self.assertTrue(result['prevents_profile_repeat'])
                self.assert_locked(journal)
                if failure == 'directory_fsync':
                    self.assertNotEqual(path.read_bytes(), before)
                    self.assertEqual(StarterRewardJournal(path).get('reward_1')['delivery']['state'], 'may_have_sent')
                else:
                    self.assertEqual(path.read_bytes(), before)

    def test_observation_and_seal_failures_cannot_publish_new_evidence(self):
        self.marked()
        before = self.path.read_bytes()
        revision = self.journal.state()['revision']
        with patch('durable_json_store.os.replace', side_effect=OSError('synthetic')):
            with self.assertRaises(OSError):
                self.journal.observe_validated('reward_1', event())
        self.assertEqual(self.journal.state()['revision'], revision)
        result = self.journal.get('reward_1')
        self.assertEqual(result['source']['observation_count'], 0)
        self.assertEqual(result['source']['state'], 'sealed')
        self.assertEqual(self.path.read_bytes(), before)
        self.assert_locked()

    def test_seal_and_postcondition_faults_keep_last_durable_receipt(self):
        self.marked()
        before = self.path.read_bytes()
        with patch('durable_json_store.os.replace', side_effect=OSError('synthetic')):
            with self.assertRaises(OSError):
                self.journal.seal_source('reward_1', 'entry_changed')
        self.assertEqual(self.path.read_bytes(), before)
        self.assert_locked()
        # New instance here represents a separate explicit recovery process;
        # it is never an automatic retry by the failed object.
        recovered = StarterRewardJournal(self.path)
        with patch('durable_json_store.os.replace', side_effect=OSError('synthetic')):
            with self.assertRaises(OSError):
                recovered.record_postcondition('reward_1', destination(), 'reentry')
        self.assertIsNone(recovered.get('reward_1')['postcondition']['reentry'])
        self.assertEqual(self.path.read_bytes(), before)
        self.assert_locked(recovered)

    def test_lock_busy_and_disk_disappearance_fail_closed(self):
        self.prepare()
        before = self.path.read_bytes()
        lock = os.open(self.path.parent / ('.' + self.path.name + '.lock'), os.O_RDWR)
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            with self.assertRaisesRegex(ValueError, 'locked'):
                self.journal.mark_may_have_sent('reward_1', 50)
        finally:
            os.close(lock)
        self.assertEqual(self.path.read_bytes(), before)
        self.assert_locked()
        recovered = StarterRewardJournal(self.path)
        self.path.unlink()  # Test-only fault injection, no production reset API.
        with self.assertRaisesRegex(ValueError, 'changed'):
            recovered.advance_epoch(11)
        self.assertFalse(self.path.exists())
        self.assert_locked(recovered)

    def test_cancellation_is_a_storage_fault_not_a_not_sent_claim(self):
        self.prepare()
        with patch('durable_json_store.os.replace', side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                self.journal.mark_may_have_sent('reward_1', 50)
        self.assertEqual(self.journal.get('reward_1')['delivery']['state'], 'may_have_sent')
        self.assert_locked()

    def test_two_instances_cas_and_same_instance_serialization(self):
        second = StarterRewardJournal(self.path)
        self.prepare()
        with self.assertRaisesRegex(ValueError, 'changed'):
            self.prepare('other', second)
        self.assert_locked(second)
        gate = threading.Barrier(2)
        def mark():
            gate.wait()
            try:
                self.journal.mark_may_have_sent('reward_1', 50)
                return True
            except ValueError:
                return False
        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(lambda _: mark(), range(2)))
        self.assertEqual(sorted(results), [False, True])
        self.assertEqual(self.disk()['revision'], 2)
        self.assertEqual(self.disk()['tombstone'], 'reward_1')

    def test_corrupt_tampered_duplicate_and_linked_startup_fail_closed(self):
        self.marked()
        self.journal.seal_source('reward_1', 'entry_changed')
        self.journal.record_postcondition('reward_1', destination(), 'destination_entry')
        original = self.path.read_bytes()
        variants = [b'{broken', b'{"revision":1,"revision":2}', b'null']
        for mutate in ('tombstone', 'baseline', 'manifest', 'postcondition', 'persistence', 'epoch', 'source'):
            value = json.loads(original)
            op = value['operations'][0]
            if mutate == 'tombstone':
                value['tombstone'] = None
            elif mutate == 'baseline':
                op['baseline']['snapshot']['world']['player']['gold'] = 1
            elif mutate == 'manifest':
                op['manifest']['item_totals'][0]['expected_quantity'] += 1
            elif mutate == 'postcondition':
                post = op['postcondition']['destination_entry']
                post['checks'][0]['matches'] = False
                del post['digest']
                post['digest'] = hashlib.sha256(json.dumps(post, sort_keys=True,
                    separators=(',', ':'), ensure_ascii=True).encode('ascii')).hexdigest()
            elif mutate == 'persistence':
                op['persistence']['state'] = 'verified'
            elif mutate == 'epoch':
                value['epoch_high_water'] = 1
            else:
                op['source']['last_sequence'] = 51
            variants.append(json.dumps(value).encode())
        for data in variants:
            self.path.write_bytes(data)
            with self.assertRaises(ValueError):
                StarterRewardJournal(self.path)
        self.path.write_bytes(original)
        linked = self.path.parent / 'linked.json'
        linked.symlink_to(self.path)
        with self.assertRaises((OSError, ValueError)):
            StarterRewardJournal(linked)
        hard = self.path.parent / 'hard.json'
        os.link(self.path, hard)
        with self.assertRaises(ValueError):
            StarterRewardJournal(self.path)

    def test_reason_text_cannot_smuggle_errors_credentials_or_extra_packets(self):
        self.prepare()
        for reason in ('secret error string', None, True, ['cancelled']):
            with self.assertRaises(ValueError):
                self.journal.mark_not_sent('reward_1', reason)
        self.journal.mark_may_have_sent('reward_1', 50)
        for reason in ('secret error string', 'observation_overflow', None):
            with self.assertRaises(ValueError):
                self.journal.seal_source('reward_1', reason)
        self.assertEqual(self.disk()['operations'][0]['source']['events'], [])


if __name__ == '__main__':
    unittest.main()
