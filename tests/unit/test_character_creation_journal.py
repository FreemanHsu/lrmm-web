"""Real temporary files only; no server, account, configuration or SQL."""
import _paths
import asyncio
from concurrent.futures import ThreadPoolExecutor
import json
import fcntl
import os
from pathlib import Path
import stat
import tempfile
import threading
import unittest
from unittest.mock import patch

from character_creation_draft import CharacterCreationDraft
from character_creation_intent import CharacterCreationIntent
from character_creation_journal import CreationJournal, MAX_BYTES
from manager_creation_command import ManagerCreationCommand


def snapshot(status='prepared', **changes):
    phase, sent, active, listed = {
        'prepared': ('queued', False, True, False),
        'cancelled': ('closed', False, False, False),
        'pending': ('awaiting_result', True, True, False),
        'unconfirmed': ('failed', True, False, False),
        'created_unverified': ('awaiting_list', True, True, False),
        'name_taken': ('completed', True, True, False),
        'slot_occupied': ('completed', True, True, False),
    }[status]
    return dict(dict(epoch=7, selection_id=3, request_id='request-a', slot=1,
                     type=0, head=8569, name='Test123', status=status,
                     phase=phase, sent=sent, active=active, listed=listed), **changes)


class CreationJournalTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        # macOS /var is itself a symlink; fixed production paths must likewise
        # be canonical. Test the symlink rejection explicitly below.
        self.directory = Path(self.temp.name).resolve()
        self.path = self.directory / 'creation.json'
        self.journal = CreationJournal(self.path)

    def pending(self):
        self.journal.record(snapshot())
        self.journal.record(snapshot('pending'))

    def test_missing_and_exact_private_schema_and_independent_copy(self):
        self.assertFalse(self.journal.blocked)
        self.assertIsNone(self.journal.public())
        self.assertFalse(self.path.exists())
        state = snapshot()
        self.journal.record(state)
        state['name'] = 'Mutated'
        visible = self.journal.public()
        visible['name'] = 'Changed'
        self.assertEqual(self.journal.public(), snapshot())
        self.assertEqual(json.loads(self.path.read_text()), snapshot())
        self.assertEqual(stat.S_IMODE(self.path.stat().st_mode), 0o600)
        self.assertEqual(stat.S_IMODE((self.directory / '.creation.json.lock').stat().st_mode), 0o600)
        self.assertLess(self.path.stat().st_size, MAX_BYTES)

    def test_restart_pending_is_unknown_without_rewrite_or_retry(self):
        self.pending()
        before = self.path.read_bytes()
        restarted = CreationJournal(self.path)
        self.assertTrue(restarted.blocked)
        self.assertEqual(restarted.public(), snapshot('unconfirmed'))
        self.assertEqual(self.path.read_bytes(), before)
        for state in (snapshot(), snapshot('pending'), snapshot('name_taken'),
                      snapshot(request_id='new', epoch=8)):
            with self.subTest(state=state), self.assertRaises(ValueError):
                restarted.record(state)
        self.assertEqual(self.path.read_bytes(), before)

    def test_unconfirmed_and_created_without_list_block_replacement(self):
        for outcome in ('unconfirmed', 'created_unverified'):
            with self.subTest(outcome=outcome):
                path = self.directory / (outcome + '.json')
                journal = CreationJournal(path)
                journal.record(snapshot())
                journal.record(snapshot('pending'))
                journal.record(snapshot(outcome))
                self.assertTrue(journal.blocked)
                self.assertTrue(CreationJournal(path).blocked)
                with self.assertRaises(ValueError):
                    journal.record(snapshot(request_id='replacement', epoch=8))

    def test_known_rejections_allow_new_session_but_old_records_cannot_return(self):
        for outcome in ('name_taken', 'slot_occupied'):
            with self.subTest(outcome=outcome):
                path = self.directory / (outcome + '.json')
                journal = CreationJournal(path)
                journal.record(snapshot())
                journal.record(snapshot('pending'))
                journal.record(snapshot(outcome))
                self.assertFalse(CreationJournal(path).blocked)
                for bad in (snapshot(), snapshot('pending'),
                            snapshot(request_id='next'), snapshot(request_id='next', epoch=6)):
                    with self.assertRaises(ValueError):
                        journal.record(bad)
                current = snapshot(request_id='next', selection_id=4)
                journal.record(current)
                with self.assertRaises(ValueError):
                    journal.record(snapshot())
                self.assertEqual(journal.public(), current)

    def test_listed_is_terminal_memory_evidence_not_saved(self):
        self.pending()
        self.journal.record(snapshot('created_unverified'))
        listed = snapshot('created_unverified', listed=True, phase='completed')
        self.journal.record(listed)
        self.assertFalse(self.journal.blocked)
        self.assertEqual(CreationJournal(self.path).public()['status'], 'created_unverified')
        with self.assertRaises(ValueError):
            self.journal.record(snapshot('created_unverified'))
        self.journal.record(snapshot(request_id='next', epoch=8))

    def test_prepared_and_cancelled_do_not_block(self):
        self.journal.record(snapshot())
        self.assertFalse(CreationJournal(self.path).blocked)
        self.journal.record(snapshot('cancelled'))
        self.assertFalse(CreationJournal(self.path).blocked)
        with self.assertRaises(ValueError):
            self.journal.record(snapshot())
        self.journal.record(snapshot(request_id='next', epoch=8))

    def test_identity_cannot_change_and_terminal_cannot_reopen(self):
        self.pending()
        for key, value in (('name', 'Other123'), ('slot', 2), ('type', 1),
                           ('head', 23017), ('epoch', 8), ('selection_id', 4)):
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.journal.record(snapshot('pending', **{key: value}))
        self.journal.record(snapshot('unconfirmed'))
        for state in (snapshot('pending'), snapshot('name_taken'),
                      snapshot('created_unverified'), snapshot('unconfirmed', phase='closed')):
            with self.assertRaises(ValueError):
                self.journal.record(state)

    def test_strict_types_bounds_and_no_sensitive_extra_fields(self):
        for key, values in {
            'epoch': [True, -1, 2**63, '7'], 'selection_id': [False, 0],
            'slot': [True, 3], 'type': [True, 4], 'head': [True, 65536],
            'request_id': ['', 'x' * 81, 'space id'], 'name': ['a', '中文', 'a' * 13],
            'status': ['idle', 'saved', [], None], 'phase': ['idle', []],
            'sent': [0, 1], 'listed': [0, True], 'active': [1, False],
        }.items():
            for value in values:
                with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                    self.journal.record(dict(snapshot(), **{key: value}))
        for state in (None, [], {}, dict(snapshot(), payload=b'secret'),
                      dict(snapshot(), account='secret'), dict(snapshot(), ticket='secret')):
            with self.assertRaises(ValueError):
                self.journal.record(state)
        self.assertFalse(self.path.exists())
        self.assertFalse(self.journal.blocked)

    def test_corrupt_duplicate_oversize_and_unknown_schema_fail_startup(self):
        valid = json.dumps(snapshot())
        malformed = ('', '{', '[]', 'null', '{"epoch":7,' + valid[1:],
                     json.dumps(dict(snapshot(), schema=2)),
                     json.dumps(dict(snapshot(), epoch=True)),
                     json.dumps(dict(snapshot(), status='unexpected')),
                     ' ' * (MAX_BYTES + 1))
        for data in malformed:
            self.path.write_text(data)
            with self.subTest(data=data[:60]), self.assertRaises(ValueError):
                CreationJournal(self.path)
        self.path.write_bytes(b'\xff')
        with self.assertRaises(UnicodeError):
            CreationJournal(self.path)

    def test_target_directory_ancestor_and_lock_symlinks_rejected(self):
        target = self.directory / 'untouched.json'
        target.write_text(json.dumps(snapshot()))
        self.path.symlink_to(target)
        with self.assertRaises(OSError):
            CreationJournal(self.path)
        self.path.unlink()
        linked = self.directory / 'linked'
        linked.symlink_to(self.directory, target_is_directory=True)
        for path in (linked / 'creation.json', linked / 'nested' / 'creation.json'):
            with self.assertRaises(OSError):
                CreationJournal(path)
        lock = self.directory / '.other.json.lock'
        lock.symlink_to(target)
        with self.assertRaises(OSError):
            CreationJournal(self.directory / 'other.json')
        self.assertEqual(json.loads(target.read_text()), snapshot())

    def test_target_replaced_by_symlink_after_startup_fails_closed(self):
        target = self.directory / 'untouched'
        target.write_text('unchanged')
        self.path.symlink_to(target)
        with self.assertRaises(OSError):
            self.journal.record(snapshot())
        self.assertTrue(self.journal.blocked)
        self.assertEqual(target.read_text(), 'unchanged')

    def test_nonregular_and_hardlink_files_rejected_without_hanging(self):
        os.mkfifo(self.path)
        with self.assertRaises(ValueError):
            CreationJournal(self.path)
        self.path.unlink()
        target = self.directory / 'regular'
        target.write_text(json.dumps(snapshot()))
        os.link(target, self.path)
        with self.assertRaises(ValueError):
            CreationJournal(self.path)

    def test_stale_instance_cannot_overwrite_durable_pending(self):
        stale = CreationJournal(self.path)
        self.pending()
        before = self.path.read_bytes()
        with self.assertRaises(ValueError):
            stale.record(snapshot(request_id='other', epoch=8))
        self.assertTrue(stale.blocked)
        self.assertEqual(self.path.read_bytes(), before)

    def test_concurrent_instances_only_one_can_create_current_record(self):
        second = CreationJournal(self.path)
        ready = threading.Barrier(2)
        def record(journal, request):
            ready.wait(timeout=2)
            try:
                journal.record(snapshot(request_id=request))
            except ValueError:
                return False
            return True
        with ThreadPoolExecutor(max_workers=2) as pool:
            first = pool.submit(record, self.journal, 'first')
            other = pool.submit(record, second, 'second')
            results = [first.result(timeout=3), other.result(timeout=3)]
        self.assertEqual(sorted(results), [False, True])
        winner = 'first' if results[0] else 'second'
        self.assertEqual(CreationJournal(self.path).public()['request_id'], winner)
        self.assertTrue((second if results[0] else self.journal).blocked)

    def test_busy_local_lock_rejects_without_waiting_on_other_process(self):
        lockpath = self.directory / ('.' + self.path.name + '.lock')
        with lockpath.open('r+b') as held:
            fcntl.flock(held, fcntl.LOCK_EX | fcntl.LOCK_NB)
            with self.assertRaisesRegex(ValueError, '其他实例'):
                self.journal.record(snapshot())
            self.assertTrue(self.journal.blocked)
            self.assertFalse(self.path.exists())

    def test_removal_or_corruption_after_load_blocks_record(self):
        self.journal.record(snapshot())
        self.path.unlink()
        with self.assertRaises(ValueError):
            self.journal.record(snapshot('pending'))
        self.assertTrue(self.journal.blocked)

    def test_replace_and_file_fsync_failures_preserve_old_file_and_latch(self):
        for operation in ('replace', 'fsync'):
            with self.subTest(operation=operation):
                journal = CreationJournal(self.directory / (operation + '.json'))
                journal.record(snapshot())
                before = journal._path.read_bytes()
                with patch('character_creation_journal.os.' + operation,
                           side_effect=OSError('injected write error')):
                    with self.assertRaises(OSError):
                        journal.record(snapshot('pending'))
                self.assertTrue(journal.blocked)
                self.assertEqual(journal._path.read_bytes(), before)
                with self.assertRaises(ValueError):
                    journal.record(snapshot('pending'))
        self.assertEqual(list(self.directory.glob('*.tmp')), [])

    def test_directory_fsync_failure_can_leave_pending_but_never_returns_success(self):
        self.journal.record(snapshot())
        original = os.fsync
        def fsync(fd):
            if stat.S_ISDIR(os.fstat(fd).st_mode):
                raise OSError('directory fsync failed')
            original(fd)
        with patch('character_creation_journal.os.fsync', side_effect=fsync):
            with self.assertRaises(OSError):
                self.journal.record(snapshot('pending'))
        self.assertTrue(self.journal.blocked)
        self.assertTrue(CreationJournal(self.path).blocked)
        self.assertEqual(json.loads(self.path.read_text())['status'], 'pending')


class JournalCommandTests(unittest.IsolatedAsyncioTestCase):
    async def test_actual_command_callback_durable_before_write_and_failed_write_aborts(self):
        for fail in (False, True):
            with self.subTest(fail=fail), tempfile.TemporaryDirectory() as temporary:
                path = Path(temporary).resolve() / 'creation.json'
                journal = CreationJournal(path)
                templates = [dict(type=i, str=1, dex=1, aim=1, luck=1, points=0)
                             for i in range(4)]
                draft = CharacterCreationDraft(7, 3, 1, [], templates)
                with patch('character_creation_intent.validate_creation_name', return_value=b'Test123'):
                    intent = CharacterCreationIntent('request-a', draft, 'Test123', object())
                command = ManagerCreationCommand(7, 3, on_change=journal.record)
                command.queue(intent, 7, 3)
                writes = []
                def send():
                    command.mark_sending(intent, 7, 3)
                    self.assertEqual(json.loads(path.read_text())['status'], 'pending')
                    writes.append(command.payload)
                if fail:
                    with patch('character_creation_journal.os.replace', side_effect=OSError('disk full')):
                        with self.assertRaises(OSError):
                            send()
                    self.assertFalse(command.active)
                    self.assertFalse(command.pending)
                    self.assertEqual(writes, [])
                    self.assertTrue(journal.blocked)
                    with self.assertRaises(OSError):
                        await command.wait(intent, 7, 3)
                else:
                    send()
                    command.accept_result(b'\x05\x01', intent, 7, 3)
                    result = await command.wait(intent, 7, 3)
                    self.assertEqual(result['status'], 'name_taken')
                    self.assertEqual(len(writes), 1)
                    self.assertFalse(journal.blocked)
                await asyncio.sleep(0)


if __name__ == '__main__':
    unittest.main()
