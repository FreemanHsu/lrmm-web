"""Offline T1042 journal tests; all files and packets are synthetic/private."""
import _paths
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import stat
import struct
import tempfile
import unittest
from unittest.mock import patch

import quest_handoff_journal as module
from quest_handoff import HANDOFF_TEXT
from quest_handoff_journal import QuestHandoffJournal, JOURNAL_FILE, MAX_COUNTER


IDENTITY = dict(slot=2, name='synthetic-tree', type=0)
CONTEXT = dict(entry_generation=4, map='017', npc_id=3, npc_cell=[125, 87])
BASELINE = dict(quests={'2': 2}, complete=True, assets={'gold': 20, 'items': []})
RID = '00000000-0000-0000-0000-000000000001'


def rid(index):
    return f'00000000-0000-0000-0000-{index:012x}'


def canonical(value):
    return json.dumps(value, ensure_ascii=True, allow_nan=False, sort_keys=True, separators=(',', ':'))


def envelope(index=1, *, baseline=BASELINE, **changes):
    return dict(epoch=7, request_id=rid(index), npc_key='5:3', expected_resource=251,
                revision=2, baseline_digest=hashlib.sha256(canonical(baseline).encode('ascii')).hexdigest()) | changes


def reply(text=HANDOFF_TEXT, npc=3, extras=()):
    rows = [(0, text)] + list(extras)
    return struct.pack('<BHB', 0xa7, npc, len(rows)) + b''.join(
        struct.pack('<H', item) + (text.encode('gb18030') if type(text) is str else text) + b'\0'
        for item, text in rows)


class TreeJournalTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.directory = self.root / 'handoff'
        self.journal = QuestHandoffJournal(self.directory)
        self.path = self.directory / JOURNAL_FILE
        self.journal.advance_epoch(7)

    def prepare(self, index=1, *, journal=None, identity=IDENTITY, **changes):
        args = dict(context=deepcopy(CONTEXT), baseline=deepcopy(BASELINE), sequence=10)
        args.update(changes)
        return (journal or self.journal).prepare(identity, envelope(index, baseline=args['baseline']), **args)

    def mark(self, *, journal=None, identity=IDENTITY, request_id=RID, sequence=12):
        return (journal or self.journal).mark_may_have_sent(identity, request_id, sequence=sequence)

    def finish(self, *, journal=None, identity=IDENTITY, request_id=RID, **changes):
        return (journal or self.journal).finish(identity, request_id, **(dict(reason='offline_test') | changes))

    def disk(self):
        return json.loads(self.path.read_bytes())

    def first(self, data):
        return next(iter(data['characters'].values()))['records'][0]

    def assertHiddenUnknown(self, record):
        self.assertIsNone(record['receipt']['hidden_count'])
        self.assertIs(record['receipt']['hidden_write_verified'], False)
        self.assertIs(record['receipt']['persistence_verified'], False)
        self.assertGreaterEqual(record['journal_revision'], record['revision'])

    def test_new_directory_private_initialized_and_unknown_identity_is_readonly(self):
        self.assertEqual(stat.S_IMODE(self.directory.stat().st_mode), 0o700)
        self.assertEqual(stat.S_IMODE(self.path.stat().st_mode), 0o600)
        self.assertEqual(self.disk()['profile'], 'npc251-tree-handoff-v1')
        before = self.path.read_bytes()
        self.assertEqual(self.journal.records(IDENTITY), [])
        self.assertIsNone(self.journal.lookup(IDENTITY, RID))
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(self.journal.epoch_high_water, 7)
        self.assertFalse(self.journal.faulted)

    def test_prepare_returns_complete_isolated_record_and_no_tombstone(self):
        value = self.prepare()
        self.assertEqual(set(value), {'identity', 'envelope', 'context', 'baseline', 'receipt',
                                     'delivery', 'reason', 'revision', 'raw', 'prior_session',
                                     'storage_fault', 'journal_revision'})
        self.assertEqual(value['envelope'], envelope())
        self.assertEqual(value['context'], CONTEXT)
        self.assertEqual(value['baseline'], BASELINE)
        self.assertEqual(value['delivery'], 'prepared')
        self.assertEqual(value['receipt']['status'], 'pending')
        self.assertFalse(value['receipt']['may_have_sent'])
        self.assertIsNone(value['raw'])
        self.assertFalse(value['prior_session'])
        self.assertHiddenUnknown(value)
        value['baseline']['quests'].clear()
        value['context']['npc_cell'][0] = 0
        value['receipt']['hidden_write_verified'] = True
        self.assertEqual(self.journal.lookup(IDENTITY, RID)['baseline'], BASELINE)
        self.assertEqual(self.journal.records(IDENTITY)[0]['context'], CONTEXT)

    def test_input_mutation_cannot_change_disk_or_namespace(self):
        identity, body, context, baseline = map(deepcopy, (IDENTITY, envelope(), CONTEXT, BASELINE))
        self.journal.prepare(identity, body, context=context, baseline=baseline, sequence=10)
        identity['name'] = 'other'
        body['revision'] = 100
        context['npc_cell'].clear()
        baseline['assets']['items'].append('changed')
        self.assertEqual(self.journal.lookup(IDENTITY, RID)['envelope'], envelope())
        self.assertEqual(self.journal.records(identity), [])

    def test_same_envelope_lookup_and_prepare_are_readonly_even_after_epoch_changes(self):
        self.prepare()
        self.journal.advance_epoch(8)
        before = self.path.read_bytes()
        result = self.journal.prepare(IDENTITY, envelope(), context=None, baseline=None, sequence=None)
        self.assertEqual(result, self.journal.lookup(IDENTITY, RID, envelope()))
        self.assertEqual(self.path.read_bytes(), before)
        for field, value in [('epoch', 8), ('revision', 3), ('npc_key', '5:4'),
                             ('baseline_digest', '0' * 64)]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.journal.lookup(IDENTITY, RID, envelope(**{field: value}))
        with self.assertRaises(ValueError):
            self.journal.lookup(IDENTITY, RID, envelope(2))

    def test_write_mark_is_durable_one_shot_and_prevents_new_ids(self):
        self.prepare()
        result = self.mark()
        self.assertEqual(self.first(self.disk())['delivery'], 'may_have_sent')
        self.assertEqual(result['receipt']['initial_sequence'], 10)
        self.assertEqual(result['receipt']['write_sequence'], 12)
        self.assertTrue(result['receipt']['may_have_sent'])
        self.assertEqual(next(iter(self.disk()['characters'].values()))['tombstone'], RID)
        before = self.path.read_bytes()
        for seq in (11, 12, 13):
            with self.subTest(sequence=seq), self.assertRaises(ValueError):
                self.mark(sequence=seq)
        with self.assertRaises(ValueError):
            self.prepare(2)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(self.journal.lookup(IDENTITY, RID, envelope()), result)

    def test_mark_rejects_old_epoch_backward_rx_unknown_and_sealed(self):
        self.prepare()
        before = self.path.read_bytes()
        for kw in ({'sequence': 9}, {'request_id': rid(2)}):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                self.mark(**kw)
        self.assertEqual(self.path.read_bytes(), before)
        self.journal.advance_epoch(8)
        with self.assertRaises(ValueError):
            self.mark()
        self.finish()
        with self.assertRaises(ValueError):
            self.mark()

    def test_unsent_finish_allows_a_different_explicit_intent_but_not_same_id_send(self):
        self.prepare()
        result = self.finish(reason='cancelled_before_write')
        self.assertEqual((result['delivery'], result['receipt']['status']), ('not_sent', 'unconfirmed'))
        self.assertFalse(result['receipt']['may_have_sent'])
        self.assertEqual(self.prepare(), result)
        self.prepare(2)
        with self.assertRaises(ValueError):
            self.prepare(3)
        self.assertEqual(len(self.journal.records(IDENTITY)), 2)

    def test_exact_t1035_89byte_reply_checked_from_raw(self):
        self.prepare()
        self.mark()
        wire = reply()
        self.assertEqual(len(wire), 89)
        self.assertEqual(hashlib.sha256(wire).hexdigest(),
                         '1cbc773cfde1e59448a32e16c4e339206f5bf738a4703c1f9db413a6ededb430')
        result = self.finish(status='reply_observed', raw=bytearray(wire), sequence=13)
        self.assertEqual(result['receipt']['observed'], dict(sequence=13, texts=[HANDOFF_TEXT]))
        self.assertEqual(result['raw'], dict(hex=wire.hex(), sequence=13))
        self.assertHiddenUnknown(result)

    def test_other_valid_dialog_only_text_and_cannot_be_called_exact(self):
        for i, wire in enumerate((reply('另一个分支', extras=[(12, '继续'), (12, '重复')]),
                                  reply(HANDOFF_TEXT + ' '), reply(extras=[(0, HANDOFF_TEXT)]),
                                  bytes.fromhex('a7030000'))):
            identity = dict(IDENTITY, name=f'synthetic-{i}')
            self.prepare(identity=identity)
            self.mark(identity=identity)
            with self.assertRaises(ValueError):
                self.finish(identity=identity, status='reply_observed', raw=wire, sequence=13)
            result = self.finish(identity=identity, status='unexpected_reply', raw=wire, sequence=13)
            self.assertNotIn('options', result['receipt']['observed'])
            self.assertNotIn('items', result['receipt']['observed'])
            self.assertHiddenUnknown(result)

    def test_refuses_external_status_without_correct_raw_or_write(self):
        self.prepare()
        with self.assertRaises(ValueError):
            self.finish(status='reply_observed', raw=reply(), sequence=13)
        self.mark()
        before = self.path.read_bytes()
        for args in (dict(status='unexpected_reply', raw=reply(), sequence=13),
                     dict(status='reply_observed', raw=reply(npc=4), sequence=13),
                     dict(status='reply_observed', raw=reply(), sequence=12),
                     dict(status='reply_observed', raw=None, sequence=13),
                     dict(status='reply_observed', raw=b'\x43\0\0\0', sequence=13),
                     dict(status='unconfirmed', raw=reply()),
                     dict(status='unconfirmed', sequence=13), dict(status='confirmed')):
            with self.subTest(args=args), self.assertRaises(ValueError):
                self.finish(**args)
        self.assertEqual(self.path.read_bytes(), before)

    def test_all_raw_truncations_invalid_encoding_tails_and_oversize_are_atomic(self):
        self.prepare()
        self.mark()
        before = self.path.read_bytes()
        bad = [reply()[:end] for end in range(89)]
        bad += [reply(b'\xff'), reply(extras=[(12, b'\x81')]), reply() + b'\0',
                reply('x' * 994), memoryview(reply()), True, 'a7', b'\xa7\x40\x00\0']
        for raw in bad:
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                self.finish(status='reply_observed', raw=raw, sequence=13)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertFalse(self.journal.faulted)

    def test_terminal_latches_ignore_late_arguments_without_writes(self):
        for index, kind in enumerate(('not_sent', 'unconfirmed', 'reply_observed', 'unexpected_reply')):
            identity = dict(IDENTITY, name=f'synthetic-{index}')
            self.prepare(identity=identity)
            if kind != 'not_sent':
                self.mark(identity=identity)
            args = {} if kind in ('not_sent', 'unconfirmed') else dict(
                status=kind, raw=reply('other') if kind == 'unexpected_reply' else reply(), sequence=13)
            result = self.finish(identity=identity, **args)
            before = self.path.read_bytes()
            self.assertEqual(self.finish(identity=identity, status='invented', reason=None, raw=True), result)
            self.assertEqual(self.path.read_bytes(), before)

    def test_restart_seals_prepared_durably_and_never_resumes(self):
        self.prepare()
        old_revision = self.journal.revision
        loaded = QuestHandoffJournal(self.directory)
        result = loaded.lookup(IDENTITY, RID)
        self.assertTrue(result['prior_session'])
        self.assertEqual(result['delivery'], 'not_sent')
        self.assertEqual(result['receipt']['status'], 'unconfirmed')
        self.assertEqual(result['reason'], 'restart_before_write')
        self.assertGreater(loaded.revision, old_revision)
        self.assertEqual(self.first(self.disk())['reason'], 'restart_before_write')
        with self.assertRaises(ValueError):
            self.mark(journal=loaded)
        self.assertEqual(self.prepare(journal=loaded), result)
        self.prepare(2, journal=loaded)

    def test_restart_seals_maybe_sent_retains_tombstone_and_original_watermarks(self):
        self.prepare()
        self.mark()
        loaded = QuestHandoffJournal(self.directory)
        result = loaded.lookup(IDENTITY, RID)
        self.assertEqual(result['reason'], 'restart_after_maybe_write')
        self.assertEqual(result['delivery'], 'may_have_sent')
        self.assertEqual(result['receipt']['status'], 'unconfirmed')
        self.assertEqual((result['receipt']['initial_sequence'], result['receipt']['write_sequence']), (10, 12))
        self.assertEqual(self.finish(journal=loaded, status='reply_observed', raw=reply(), sequence=13), result)
        with self.assertRaises(ValueError):
            self.prepare(2, journal=loaded)
        self.assertHiddenUnknown(result)

    def test_restart_preserves_terminal_and_second_restart_is_readonly(self):
        self.prepare()
        self.mark()
        self.finish(status='reply_observed', raw=reply(), sequence=13)
        before = self.path.read_bytes()
        loaded = QuestHandoffJournal(self.directory)
        result = loaded.lookup(IDENTITY, RID)
        self.assertEqual(result['receipt']['status'], 'reply_observed')
        self.assertTrue(result['prior_session'])
        self.assertEqual(self.path.read_bytes(), before)
        QuestHandoffJournal(self.directory)
        self.assertEqual(self.path.read_bytes(), before)

    def test_recovery_failure_does_not_return_a_usable_journal_or_recreate(self):
        self.prepare()
        before = self.path.read_bytes()
        with patch('durable_json_store.os.replace', side_effect=OSError('synthetic failure')):
            with self.assertRaises(OSError):
                QuestHandoffJournal(self.directory)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(set(p.name for p in self.directory.iterdir()), {JOURNAL_FILE, '.journal.json.lock'})

    def test_character_namespaces_and_same_tuple_recreation_are_conservative(self):
        self.prepare()
        self.mark()
        for identity in (dict(IDENTITY, slot=1), dict(IDENTITY, name='other'), dict(IDENTITY, type=1)):
            self.assertEqual(self.journal.records(identity), [])
            self.prepare(identity=identity)
        self.assertEqual(len(self.disk()['characters']), 4)
        with self.assertRaises(ValueError):
            self.prepare(2, identity=deepcopy(IDENTITY))

    def test_strict_identity_envelope_context_sequence_and_reason_boundaries(self):
        for identity in (None, {}, dict(IDENTITY, extra=1), dict(IDENTITY, slot=True),
                         dict(IDENTITY, slot=3), dict(IDENTITY, name=''), dict(IDENTITY, name='x' * 25),
                         dict(IDENTITY, type=256), dict(IDENTITY, type=False)):
            with self.subTest(identity=identity), self.assertRaises(ValueError):
                self.journal.records(identity)
        for field, value in (('epoch', True), ('epoch', -1), ('epoch', MAX_COUNTER + 1),
                             ('revision', 1.0), ('expected_resource', True), ('expected_resource', 252),
                             ('request_id', 'TREE'), ('request_id', RID.upper().replace('0', 'A', 1)),
                             ('npc_key', '5:03'), ('npc_key', '5:64'), ('baseline_digest', 'A' * 64)):
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                self.journal.prepare(IDENTITY, envelope(**{field: value}), context=CONTEXT,
                                     baseline=BASELINE, sequence=10)
        for context in (dict(CONTEXT, extra=0), dict(CONTEXT, map='057'),
                        dict(CONTEXT, npc_id=4), dict(CONTEXT, npc_id=True),
                        dict(CONTEXT, npc_cell=[0, 256]), dict(CONTEXT, npc_cell=[True, 0]),
                        dict(CONTEXT, npc_cell=(1, 2)), dict(CONTEXT, entry_generation=False)):
            with self.subTest(context=context), self.assertRaises(ValueError):
                self.prepare(context=context)
        self.prepare()
        for value in (True, False, -1, MAX_COUNTER + 1, '12', 12.0, None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.mark(sequence=value)
        for reason in (None, '', 'x' * 161, True, 1):
            with self.subTest(reason=reason), self.assertRaises(ValueError):
                self.finish(reason=reason)
        self.finish(reason='x' * 160)
        self.assertFalse(self.journal.faulted)

    def test_baseline_canonical_digest_strict_json_and_64k_boundary(self):
        for baseline in ({'bad': 1.5}, {'bad': float('nan')}, {'bad': MAX_COUNTER + 1},
                         {1: 'key'}, {'bad': (1, 2)}, {'bad': b'x'}, []):
            with self.subTest(baseline=repr(baseline)), self.assertRaises((ValueError, TypeError)):
                self.journal.prepare(IDENTITY, envelope(), context=CONTEXT, baseline=baseline, sequence=10)
        cycle = {}; cycle['self'] = cycle
        with self.assertRaises(ValueError):
            self.journal.prepare(IDENTITY, envelope(), context=CONTEXT, baseline=cycle, sequence=10)
        with self.assertRaises(ValueError):
            self.journal.prepare(IDENTITY, envelope(baseline_digest='0' * 64), context=CONTEXT,
                                 baseline=BASELINE, sequence=10)
        baseline = {'x': 'a' * (module.MAX_BASELINE_BYTES - len(canonical({'x': ''})))}
        self.assertEqual(len(canonical(baseline)), module.MAX_BASELINE_BYTES)
        self.prepare(baseline=baseline)
        self.finish()
        baseline['x'] += 'a'
        with self.assertRaises(ValueError):
            self.prepare(2, baseline=baseline)

    def test_epoch_strict_monotonic_idempotent_and_prepare_exact_high_water(self):
        before = self.path.read_bytes()
        self.assertEqual(self.journal.advance_epoch(7), 7)
        self.assertEqual(self.path.read_bytes(), before)
        for value in (6, True, -1, MAX_COUNTER + 1, '8', 8.0):
            with self.subTest(epoch=value), self.assertRaises(ValueError):
                self.journal.advance_epoch(value)
        for epoch in (6, 8):
            with self.subTest(epoch=epoch), self.assertRaises(ValueError):
                self.journal.prepare(IDENTITY, envelope(epoch=epoch), context=CONTEXT,
                                     baseline=BASELINE, sequence=10)
        self.journal.advance_epoch(MAX_COUNTER)
        self.assertEqual(QuestHandoffJournal(self.directory).epoch_high_water, MAX_COUNTER)

    def test_per_character_sixteen_record_cap_no_eviction(self):
        for i in range(1, 17):
            self.prepare(i)
            self.finish(request_id=rid(i))
        before = self.path.read_bytes()
        with self.assertRaises(ValueError):
            self.prepare(17)
        self.assertEqual(len(self.journal.records(IDENTITY)), 16)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertIsNotNone(self.journal.lookup(IDENTITY, rid(1)))

    def test_sixty_four_character_cap(self):
        for i in range(64):
            self.prepare(identity=dict(IDENTITY, name=f'char{i}'))
        before = self.path.read_bytes()
        with self.assertRaises(ValueError):
            self.prepare(identity=dict(IDENTITY, name='char64'))
        self.assertEqual(len(self.disk()['characters']), 64)
        self.assertEqual(self.path.read_bytes(), before)

    def test_reserve_is_full_32k_and_covers_1000byte_a7_ascii_expansion(self):
        self.prepare()
        data = self.disk()
        record = self.first(data)
        allocation = module._allocation(record)
        self.assertGreaterEqual(allocation - len(canonical(record)), module.RESERVE_BYTES)
        reserved = module._budget(data)
        self.mark(sequence=MAX_COUNTER - 1)
        # 993 ASCII control characters become 5958 ASCII JSON escape bytes.
        wire = reply('\x01' * 993)
        self.assertEqual(len(wire), 1000)
        result = self.finish(status='unexpected_reply', raw=wire, sequence=MAX_COUNTER, reason='中' * 160)
        self.assertLessEqual(len(canonical(self.first(self.disk()))), allocation)
        self.assertLessEqual(len(self.path.read_bytes()), reserved)
        self.assertEqual(result['raw']['hex'], wire.hex())

    def test_prepare_capacity_rejection_is_before_storage_and_does_not_fault(self):
        before = self.path.read_bytes()
        with patch.object(module, 'MAX_BYTES', 2000):
            with self.assertRaisesRegex(ValueError, 'reserve'):
                self.prepare()
        self.assertEqual(self.path.read_bytes(), before)
        self.assertFalse(self.journal.faulted)

    def test_exact_reservation_budget_survives_mark_and_largest_reply(self):
        self.prepare()
        budget = module._budget(self.disk())
        for offset in (-1, 0):
            with self.subTest(offset=offset):
                journal = QuestHandoffJournal(self.root / f'capacity{offset}')
                journal.advance_epoch(7)
                with patch.object(module, 'MAX_BYTES', budget + offset):
                    if offset < 0:
                        with self.assertRaises(ValueError):
                            self.prepare(journal=journal)
                        self.assertEqual(journal.records(IDENTITY), [])
                    else:
                        self.prepare(journal=journal)
                        self.mark(journal=journal, sequence=MAX_COUNTER - 1)
                        result = self.finish(journal=journal, status='unexpected_reply',
                                             raw=reply('\x01' * 993), sequence=MAX_COUNTER,
                                             reason='中' * 160)
                        self.assertEqual(result['receipt']['status'], 'unexpected_reply')
                self.assertFalse(journal.faulted)

    def test_exact_budget_mark_consumes_reserved_revision_width(self):
        for threshold in (10, 100, 1000):
            with self.subTest(threshold=threshold):
                directory = self.root / f'revision-width-{threshold}'
                QuestHandoffJournal(directory)
                path = directory / JOURNAL_FILE
                data = json.loads(path.read_bytes())
                data.update(revision=threshold - 2, epoch_high_water=7)
                path.write_text(canonical(data))
                journal = QuestHandoffJournal(directory)
                self.prepare(journal=journal)
                self.assertEqual(journal.revision, threshold - 1)
                budget = module._budget(json.loads(path.read_bytes()))
                with patch.object(module, 'MAX_BYTES', budget):
                    self.mark(journal=journal, sequence=MAX_COUNTER - 1)
                    self.assertEqual(journal.revision, threshold)
                    self.assertEqual(module._budget(json.loads(path.read_bytes())), budget)
                    result = self.finish(journal=journal, status='unexpected_reply',
                                         raw=reply('\x01' * 993), sequence=MAX_COUNTER,
                                         reason='中' * 160)
                self.assertEqual(result['receipt']['status'], 'unexpected_reply')
                self.assertFalse(journal.faulted)

    def test_exact_budget_epoch_advance_consumes_reserved_counter_width(self):
        for threshold in (10, 100, 1000):
            with self.subTest(threshold=threshold):
                directory = self.root / f'epoch-width-{threshold}'
                journal = QuestHandoffJournal(directory)
                journal.advance_epoch(threshold - 1)
                journal.prepare(IDENTITY, envelope(epoch=threshold - 1),
                                context=CONTEXT, baseline=BASELINE, sequence=10)
                path = directory / JOURNAL_FILE
                budget = module._budget(json.loads(path.read_bytes()))
                with patch.object(module, 'MAX_BYTES', budget):
                    self.assertEqual(journal.advance_epoch(threshold), threshold)
                    self.assertEqual(module._budget(json.loads(path.read_bytes())), budget)
                    result = self.finish(journal=journal, reason='context_changed')
                self.assertEqual(result['delivery'], 'not_sent')
                self.assertFalse(journal.faulted)

    def test_all_pending_characters_keep_their_terminal_reservations(self):
        self.prepare()
        other = dict(IDENTITY, name='other')
        self.prepare(identity=other)
        data = self.disk()
        allocations = sum(module._allocation(c['records'][0]) - len(canonical(c['records'][0]))
                          for c in data['characters'].values())
        self.assertGreaterEqual(module._budget(data) - len(canonical(data)), allocations)
        reserved = module._budget(data)
        for identity in (IDENTITY, other):
            self.mark(identity=identity)
            self.finish(identity=identity, status='unexpected_reply', raw=reply('\x01' * 993), sequence=13)
        self.assertLessEqual(len(self.path.read_bytes()), reserved)

    def test_existing_empty_directory_corrupt_json_and_missing_file_never_initialize(self):
        empty = self.root / 'empty'; empty.mkdir()
        with self.assertRaises(ValueError):
            QuestHandoffJournal(empty)
        self.assertFalse((empty / JOURNAL_FILE).exists())
        for raw in (b'{', b'null', b'{"schema":1,"schema":2}', b'{"x":NaN}'):
            self.path.write_bytes(raw)
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                QuestHandoffJournal(self.directory)
            self.assertEqual(self.path.read_bytes(), raw)
        self.path.unlink()
        with self.assertRaises(ValueError):
            QuestHandoffJournal(self.directory)
        self.assertFalse(self.path.exists())

    def test_initialization_io_failure_leaves_non_reinitializable_directory(self):
        directory = self.root / 'interrupted'
        with patch('durable_json_store.os.replace', side_effect=OSError('synthetic init failure')):
            with self.assertRaises(OSError):
                QuestHandoffJournal(directory)
        self.assertTrue(directory.is_dir())
        self.assertFalse((directory / JOURNAL_FILE).exists())
        with self.assertRaises(ValueError):
            QuestHandoffJournal(directory)

    def test_stored_receipt_tampering_or_namespace_tombstone_inconsistency_rejected(self):
        self.prepare(); self.mark()
        self.finish(status='reply_observed', raw=reply(), sequence=13)
        original = self.disk()
        mutations = [lambda d: self.first(d)['receipt'].update(hidden_count=1),
                     lambda d: self.first(d)['receipt'].update(hidden_write_verified=True),
                     lambda d: self.first(d)['receipt'].update(persistence_verified=True),
                     lambda d: self.first(d)['receipt'].update(may_have_sent=1),
                     lambda d: self.first(d)['receipt'].pop('write_sequence'),
                     lambda d: self.first(d)['raw'].update(hex=reply('other').hex()),
                     lambda d: self.first(d)['raw'].update(sequence=12),
                     lambda d: next(iter(d['characters'].values())).update(tombstone=None),
                     lambda d: self.first(d)['identity'].update(name='forged'),
                     lambda d: self.first(d)['envelope'].update(epoch=8),
                     lambda d: self.first(d).update(revision=MAX_COUNTER),
                     lambda d: d.update(profile='another-profile')]
        for mutate in mutations:
            data = deepcopy(original); mutate(data)
            self.path.write_text(canonical(data))
            with self.subTest(mutate=mutate), self.assertRaises(ValueError):
                QuestHandoffJournal(self.directory)
        self.path.write_text(canonical(original))

    def test_symlink_directory_parent_file_and_hardlink_rejected(self):
        link = self.root / 'link'; link.symlink_to(self.directory, target_is_directory=True)
        with self.assertRaises((OSError, ValueError)):
            QuestHandoffJournal(link)
        with self.assertRaises((OSError, ValueError)):
            QuestHandoffJournal(link / 'child')
        saved = self.root / 'saved'; self.path.rename(saved); self.path.symlink_to(saved)
        with self.assertRaises((OSError, ValueError)):
            QuestHandoffJournal(self.directory)
        self.path.unlink(); os.link(saved, self.path)
        with self.assertRaises(ValueError):
            QuestHandoffJournal(self.directory)

    def test_unowned_shared_modes_unexpected_files_and_lock_links_rejected(self):
        for target in (self.directory, self.path):
            original = stat.S_IMODE(target.stat().st_mode)
            target.chmod(original | 0o020)
            with self.subTest(target=target), self.assertRaises(ValueError):
                QuestHandoffJournal(self.directory)
            target.chmod(original)
        (self.directory / 'extra').write_text('unexpected')
        with self.assertRaises(ValueError):
            QuestHandoffJournal(self.directory)
        (self.directory / 'extra').unlink()
        lock = self.directory / '.journal.json.lock'; lock.unlink(); lock.symlink_to(self.path)
        with self.assertRaises(ValueError):
            QuestHandoffJournal(self.directory)

    def test_directory_and_same_content_file_replacement_fault_before_write(self):
        self.prepare()
        replacement = self.root / 'replacement'
        replacement.write_bytes(self.path.read_bytes()); replacement.chmod(0o600)
        os.replace(replacement, self.path)
        with self.assertRaises(ValueError):
            self.mark()
        self.assertTrue(self.journal.faulted)
        result = self.journal.lookup(IDENTITY, RID)
        self.assertEqual(result['delivery'], 'may_have_sent')
        self.assertTrue(result['storage_fault'])
        # A distinct instance on another private namespace tests directory identity.
        directory = self.root / 'second'; journal = QuestHandoffJournal(directory)
        directory.rename(self.root / 'renamed'); directory.mkdir(mode=0o700)
        with self.assertRaises(ValueError):
            journal.advance_epoch(1)
        self.assertTrue(journal.faulted)

    def test_external_bytes_change_and_second_writer_cas_latch(self):
        other = QuestHandoffJournal(self.directory)
        self.journal.advance_epoch(8)
        before = self.path.read_bytes()
        with self.assertRaises(ValueError):
            other.advance_epoch(9)
        self.assertTrue(other.faulted)
        self.assertEqual(self.path.read_bytes(), before)
        # Same inode, different bytes: exercise the underlying byte CAS too.
        fresh = QuestHandoffJournal(self.directory)
        self.path.write_bytes(self.path.read_bytes() + b' ')
        with self.assertRaises(ValueError):
            fresh.advance_epoch(9)
        self.assertTrue(fresh.faulted)

    def test_mark_io_failure_before_replace_is_conservative_and_forbids_retry(self):
        self.prepare()
        before = self.path.read_bytes()
        with patch('durable_json_store.os.replace', side_effect=OSError('synthetic replace failure')):
            with self.assertRaises(OSError):
                self.mark()
        self.assertEqual(self.path.read_bytes(), before)
        self.assertTrue(self.journal.faulted)
        result = self.journal.lookup(IDENTITY, RID)
        self.assertEqual(result['delivery'], 'may_have_sent')
        self.assertEqual(result['receipt']['status'], 'unconfirmed')
        self.assertTrue(result['receipt']['may_have_sent'])
        self.assertTrue(result['storage_fault'])
        self.assertHiddenUnknown(result)
        for call in (lambda: self.mark(), lambda: self.prepare(2), lambda: self.finish(),
                     lambda: self.journal.advance_epoch(8)):
            with self.assertRaises(ValueError):
                call()

    def test_mark_directory_fsync_failure_after_replace_does_not_claim_old_cache(self):
        self.prepare()
        original = os.fsync
        def fsync(fd):
            if stat.S_ISDIR(os.fstat(fd).st_mode):
                raise OSError('synthetic directory fsync failure')
            return original(fd)
        with patch('durable_json_store.os.fsync', side_effect=fsync):
            with self.assertRaises(OSError):
                self.mark()
        self.assertEqual(self.first(self.disk())['delivery'], 'may_have_sent')
        result = self.journal.lookup(IDENTITY, RID)
        self.assertEqual(result['delivery'], 'may_have_sent')
        self.assertEqual(result['receipt']['status'], 'unconfirmed')
        self.assertTrue(result['storage_fault'])

    def test_terminal_write_failure_keeps_maybe_sent_and_exposes_storage_fault(self):
        self.prepare(); self.mark()
        with patch('durable_json_store.os.replace', side_effect=OSError('synthetic failure')):
            with self.assertRaises(OSError):
                self.finish(status='reply_observed', raw=reply(), sequence=13)
        result = self.journal.lookup(IDENTITY, RID)
        self.assertEqual(result['delivery'], 'may_have_sent')
        self.assertTrue(result['storage_fault'])
        self.assertEqual(result['receipt']['status'], 'unconfirmed')
        self.assertHiddenUnknown(result)

    def test_valid_zero_and_maximum_fields_and_uuid_without_version_restriction(self):
        journal = QuestHandoffJournal(self.root / 'boundaries')
        identity = dict(slot=0, name='x' * 24, type=255)
        body = envelope(request_id='ffffffff-ffff-ffff-ffff-ffffffffffff', epoch=0,
                        revision=0, npc_key='5:63')
        context = dict(CONTEXT, entry_generation=MAX_COUNTER, npc_id=63, npc_cell=[0, 255])
        result = journal.prepare(identity, body, context=context, baseline=BASELINE, sequence=0)
        self.assertEqual(result['receipt']['initial_sequence'], 0)
        journal.mark_may_have_sent(identity, body['request_id'], sequence=MAX_COUNTER - 1)
        result = journal.finish(identity, body['request_id'], status='reply_observed', reason='observed',
                                raw=reply(npc=63), sequence=MAX_COUNTER)
        self.assertEqual(result['receipt']['observed']['sequence'], MAX_COUNTER)

    def test_revision_exhaustion_latches_without_write(self):
        data = self.disk(); data['revision'] = MAX_COUNTER
        self.path.write_text(canonical(data))
        loaded = QuestHandoffJournal(self.directory)
        before = self.path.read_bytes()
        with self.assertRaises(ValueError):
            loaded.advance_epoch(8)
        self.assertTrue(loaded.faulted)
        self.assertEqual(self.path.read_bytes(), before)


if __name__ == '__main__':
    unittest.main()
