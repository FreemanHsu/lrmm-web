"""Offline storage tests confined to private temporary directories."""
import _paths
from concurrent.futures import ThreadPoolExecutor
import fcntl
import json
import os
from pathlib import Path
import stat
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from durable_json_store import AtomicJSONStore, MAX_BYTES


def validate(value):
    if (type(value) is not dict or set(value) != {'revision', 'payload'}
            or type(value['revision']) is not int or value['revision'] < 0
            or type(value['payload']) is not list):
        raise ValueError('invalid test schema')
    return value


def record(revision=1):
    return {'revision': revision, 'payload': [{'text': '原值', 'flags': [True, None]}]}


def identity(value):
    return value


class AtomicJSONStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        # /var on macOS is a symlink; production must also use canonical parents.
        self.directory = Path(self.temp.name).resolve()
        self.path = self.directory / 'store.json'
        self.store = AtomicJSONStore(self.path, validate)

    def assert_faulted(self, store):
        self.assertTrue(store.faulted)
        with patch('durable_json_store.os.open') as opening:
            with self.assertRaisesRegex(ValueError, 'further writes forbidden'):
                store.write(record(99))
        opening.assert_not_called()

    def test_missing_initial_value_and_private_durable_roundtrip(self):
        self.assertIsNone(self.store.value)
        self.assertFalse(self.store.faulted)
        self.assertFalse(self.path.exists())
        self.assertIsNone(self.store.write(record()))
        self.assertEqual(self.store.value, record())
        self.assertEqual(json.loads(self.path.read_bytes()), record())
        self.assertEqual(stat.S_IMODE(self.path.stat().st_mode), 0o600)
        lock = self.directory / '.store.json.lock'
        self.assertEqual(stat.S_IMODE(lock.stat().st_mode), 0o600)
        self.assertLess(self.path.stat().st_size, MAX_BYTES)
        before = self.path.read_bytes()
        self.assertEqual(AtomicJSONStore(self.path, validate).value, record())
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(list(self.directory.glob('.*.tmp')), [])

    def test_input_output_and_validator_objects_are_isolated(self):
        external = record()
        received = []
        def validator(value):
            received.append(value)
            value['payload'].append('validator edit')
            return external
        store = AtomicJSONStore(self.path, validator)
        caller = record(2)
        store.write(caller)
        self.assertEqual(caller, record(2))
        external['payload'][0]['flags'].append(False)
        received[0]['payload'].clear()
        visible = store.value
        visible['payload'][0]['text'] = 'changed'
        self.assertEqual(store.value, record())
        self.assertEqual(json.loads(self.path.read_bytes()), record())

    def test_schema_normalization_and_restart_are_read_only(self):
        def normalize(value):
            value = validate(value)
            return dict(value, payload=sorted(value['payload']))
        self.path.write_text('{"revision":1,"payload":["b","a"]}')
        before = self.path.read_bytes()
        store = AtomicJSONStore(self.path, normalize)
        self.assertEqual(store.value, {'revision': 1, 'payload': ['a', 'b']})
        self.assertEqual(self.path.read_bytes(), before)
        store.write({'revision': 2, 'payload': ['b', 'a']})
        self.assertEqual(AtomicJSONStore(self.path, normalize).value, store.value)

    def test_invalid_configuration_and_schema_do_not_touch_data(self):
        for limit in (True, False, 0, -1, 1.5, '100'):
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                AtomicJSONStore(self.path, validate, max_bytes=limit)
        with self.assertRaises(ValueError):
            AtomicJSONStore(self.path, None)
        with self.assertRaises(ValueError):
            AtomicJSONStore('/', validate)
        for invalid in (None, [], {}, dict(record(), revision=True),
                        dict(record(), credential='extra')):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                self.store.write(invalid)
        self.assertFalse(self.store.faulted)
        self.assertFalse(self.path.exists())
        self.store.write(record())

    def test_non_json_values_and_nonfinite_numbers_rejected_before_io(self):
        store = AtomicJSONStore(self.path, identity)
        cycle = []
        cycle.append(cycle)
        for value in (float('nan'), float('inf'), -float('inf'),
                      {'nested': [float('nan')]}, {1: 'coerced key'},
                      (1, 2), b'bytes', {1, 2}, cycle, object()):
            with self.subTest(kind=type(value)), self.assertRaises(ValueError):
                store.write(value)
        self.assertFalse(store.faulted)
        self.assertFalse(self.path.exists())

    def test_validator_bad_output_is_rejected_before_io(self):
        store = AtomicJSONStore(self.path, lambda value: {'number': float('nan')})
        with self.assertRaises(ValueError):
            store.write(record())
        self.assertFalse(store.faulted)
        self.assertFalse(self.path.exists())

    def test_exact_size_boundary_and_oversize_do_not_latch(self):
        store = AtomicJSONStore(self.path, identity, max_bytes=8)
        store.write('12345')  # quotes + content + newline = eight bytes
        self.assertEqual(len(self.path.read_bytes()), 8)
        with self.assertRaises(ValueError):
            store.write('123456')
        self.assertFalse(store.faulted)
        self.assertEqual(store.value, '12345')
        self.assertEqual(AtomicJSONStore(self.path, identity, max_bytes=8).value, '12345')
        self.path.write_bytes(b' ' * 9)
        with self.assertRaises(ValueError):
            AtomicJSONStore(self.path, identity, max_bytes=8)

    def test_bad_disk_json_is_never_missing(self):
        for raw in (b'', b'{', b'[]', b'null', b'\xff', b'NaN', b'Infinity',
                    b'-Infinity', b'1e999', b'{"x":1,"x":2}',
                    b'{"revision":1,"payload":[{"x":1,"x":2}]}',
                    b'{"revision":true,"payload":[]}', b' ' * (MAX_BYTES + 1)):
            self.path.write_bytes(raw)
            with self.subTest(raw=raw[:60]), self.assertRaises(ValueError):
                AtomicJSONStore(self.path, validate)
            self.assertEqual(self.path.read_bytes(), raw)

    def test_utf8_disk_input_reads_without_rewriting(self):
        raw = json.dumps(record(), ensure_ascii=False).encode('utf-8')
        self.path.write_bytes(raw)
        store = AtomicJSONStore(self.path, validate)
        self.assertEqual(store.value, record())
        self.assertEqual(self.path.read_bytes(), raw)
        store.write(record(2))
        self.path.read_bytes().decode('ascii')

    def test_read_permission_or_io_failure_is_not_empty(self):
        self.path.write_text(json.dumps(record()))
        original = os.open
        def denied(path, *args, **kwargs):
            if path == self.path.name:
                raise PermissionError('injected unreadable file')
            return original(path, *args, **kwargs)
        with patch('durable_json_store.os.open', side_effect=denied):
            with self.assertRaises(PermissionError):
                AtomicJSONStore(self.path, validate)
        with patch('durable_json_store.os.read', side_effect=OSError('read failed')):
            with self.assertRaises(OSError):
                self.store.write(record())
        self.assert_faulted(self.store)

    def test_read_is_bounded_even_if_stat_reports_smaller_size(self):
        self.path.write_text(json.dumps(record()))
        calls = []
        def growing(fd, count):
            calls.append(count)
            return b' ' * count
        with patch('durable_json_store.os.read', side_effect=growing):
            with self.assertRaises(ValueError):
                AtomicJSONStore(self.path, validate, max_bytes=128)
        self.assertEqual(calls, [129])

    def test_target_and_every_parent_symlink_rejected(self):
        target = self.directory / 'untouched.json'
        target.write_text(json.dumps(record()))
        self.path.symlink_to(target)
        with self.assertRaises(OSError):
            AtomicJSONStore(self.path, validate)
        linked = self.directory / 'linked'
        linked.symlink_to(self.directory, target_is_directory=True)
        nested = self.directory / 'nested'
        nested.mkdir()
        for path in (linked / 'other.json', linked / 'nested' / 'other.json'):
            with self.subTest(path=path), self.assertRaises(OSError):
                AtomicJSONStore(path, validate)
        with self.assertRaises(OSError):
            self.store.write(record(2))
        self.assert_faulted(self.store)
        self.assertEqual(json.loads(target.read_text()), record())

    def test_data_and_lock_hardlinks_and_nonregular_files_rejected(self):
        target = self.directory / 'untouched.json'
        target.write_text(json.dumps(record()))
        target.chmod(0o644)
        for name in ('data.json', '.other.json.lock'):
            linked = self.directory / name
            os.link(target, linked)
            store_path = linked if name == 'data.json' else self.directory / 'other.json'
            with self.subTest(name=name), self.assertRaises(ValueError):
                AtomicJSONStore(store_path, validate)
            linked.unlink()
        self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o644)
        os.mkfifo(self.path)
        with self.assertRaises(ValueError):
            AtomicJSONStore(self.path, validate)
        self.path.unlink()
        self.path.mkdir()
        with self.assertRaises(ValueError):
            AtomicJSONStore(self.path, validate)
        os.mkfifo(self.directory / '.fifo.json.lock')
        with self.assertRaises(ValueError):
            AtomicJSONStore(self.directory / 'fifo.json', validate)

    def test_symlink_lock_cannot_modify_target(self):
        target = self.directory / 'untouched.json'
        target.write_text('unchanged')
        target.chmod(0o644)
        (self.directory / '.linked.json.lock').symlink_to(target)
        with self.assertRaises(OSError):
            AtomicJSONStore(self.directory / 'linked.json', validate)
        self.assertEqual(target.read_text(), 'unchanged')
        self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o644)

    def test_stale_instances_and_missing_vs_json_null(self):
        stale = AtomicJSONStore(self.path, validate)
        self.store.write(record())
        with self.assertRaisesRegex(ValueError, 'changed'):
            stale.write(record(2))
        self.assert_faulted(stale)
        other = self.directory / 'null.json'
        absent = AtomicJSONStore(other, identity)
        writer = AtomicJSONStore(other, identity)
        writer.write(None)
        self.assertIsNone(absent.value)
        self.assertIsNone(writer.value)
        with self.assertRaisesRegex(ValueError, 'changed'):
            absent.write('must not replace null')
        self.assertEqual(other.read_bytes(), b'null\n')
        self.assert_faulted(absent)

    def test_byte_cas_detects_formatting_and_type_changes_after_normalization(self):
        for old, changed in ((b'{"n":1}', b'{ "n":1 }'),
                             (b'{"n":1}', b'{"n":true}')):
            self.path.write_bytes(old)
            store = AtomicJSONStore(self.path, lambda value: {'normalized': 1})
            self.path.write_bytes(changed)
            with self.assertRaisesRegex(ValueError, 'changed'):
                store.write({})
            self.assertEqual(self.path.read_bytes(), changed)
            self.assert_faulted(store)

    def test_deletion_corruption_or_hardlink_after_load_latches(self):
        for action in ('delete', 'corrupt', 'hardlink'):
            path = self.directory / (action + '.json')
            store = AtomicJSONStore(path, validate)
            store.write(record())
            if action == 'delete':
                path.unlink()
            elif action == 'corrupt':
                path.write_bytes(b'{')
            else:
                os.link(path, self.directory / 'extra-link')
            with self.subTest(action=action), self.assertRaises(ValueError):
                store.write(record(2))
            self.assertEqual(store.value, record())
            self.assert_faulted(store)

    def test_concurrent_instances_have_one_winner_and_one_faulted_loser(self):
        second = AtomicJSONStore(self.path, validate)
        ready = threading.Barrier(2)
        def write(store, revision):
            ready.wait(timeout=3)
            try:
                store.write(record(revision))
                return True
            except ValueError:
                return False
        with ThreadPoolExecutor(max_workers=2) as pool:
            first = pool.submit(write, self.store, 1)
            other = pool.submit(write, second, 2)
            results = [first.result(timeout=5), other.result(timeout=5)]
        self.assertEqual(sorted(results), [False, True])
        self.assertEqual(AtomicJSONStore(self.path, validate).value,
                         record(1 if results[0] else 2))
        self.assert_faulted(second if results[0] else self.store)

    def test_nonblocking_busy_lock_fails_startup_and_latches_write(self):
        with (self.directory / '.store.json.lock').open('r+b') as held:
            fcntl.flock(held, fcntl.LOCK_EX | fcntl.LOCK_NB)
            with self.assertRaisesRegex(ValueError, 'locked'):
                AtomicJSONStore(self.path, validate)
            with self.assertRaisesRegex(ValueError, 'locked'):
                self.store.write(record())
        self.assertFalse(self.path.exists())
        self.assert_faulted(self.store)

    def test_storage_faults_preserve_old_value_clean_temporary_and_latch(self):
        for operation in ('write', 'fchmod', 'fsync', 'replace'):
            path = self.directory / (operation + '.json')
            store = AtomicJSONStore(path, validate)
            store.write(record())
            before = path.read_bytes()
            with patch('durable_json_store.os.' + operation,
                       side_effect=OSError('injected storage fault')):
                with self.subTest(operation=operation), self.assertRaises(OSError):
                    store.write(record(2))
            self.assertEqual(path.read_bytes(), before)
            self.assertEqual(store.value, record())
            self.assert_faulted(store)
        self.assertEqual(list(self.directory.glob('.*.tmp')), [])

    def test_partial_writes_are_completed_and_zero_progress_fails(self):
        original = os.write
        def short_write(fd, data):
            return original(fd, data[:3])
        with patch('durable_json_store.os.write', side_effect=short_write):
            self.store.write(record())
        self.assertEqual(json.loads(self.path.read_bytes()), record())
        with patch('durable_json_store.os.write', return_value=0):
            with self.assertRaises(OSError):
                self.store.write(record(2))
        self.assert_faulted(self.store)
        self.assertEqual(json.loads(self.path.read_bytes()), record())
        self.assertEqual(list(self.directory.glob('.*.tmp')), [])

    def test_temporary_creation_and_permission_faults_latch_without_data(self):
        original_open, original_fchmod = os.open, os.fchmod
        for failure in ('create', 'chmod'):
            path = self.directory / (failure + '.json')
            store = AtomicJSONStore(path, validate)
            chmod_calls = []
            def opening(name, *args, **kwargs):
                if failure == 'create' and str(name).endswith('.tmp'):
                    raise OSError('temporary creation failed')
                return original_open(name, *args, **kwargs)
            def chmod(fd, mode):
                chmod_calls.append(mode)
                if failure == 'chmod' and len(chmod_calls) == 2:
                    raise OSError('temporary chmod failed')
                return original_fchmod(fd, mode)
            with patch('durable_json_store.os.open', side_effect=opening), \
                    patch('durable_json_store.os.fchmod', side_effect=chmod):
                with self.subTest(failure=failure), self.assertRaises(OSError):
                    store.write(record())
            self.assertFalse(path.exists())
            self.assertIsNone(store.value)
            self.assert_faulted(store)
        self.assertEqual(list(self.directory.glob('.*.tmp')), [])

    def test_exclusive_temporary_collision_does_not_delete_other_file(self):
        temporary = self.directory / '.store.json.fixed.tmp'
        temporary.write_text('untouched')
        with patch('durable_json_store.uuid.uuid4', return_value=SimpleNamespace(hex='fixed')):
            with self.assertRaises(FileExistsError):
                self.store.write(record())
        self.assertEqual(temporary.read_text(), 'untouched')
        self.assertFalse(self.path.exists())
        self.assert_faulted(self.store)

    def test_file_fsync_then_replace_then_directory_fsync_before_return(self):
        events = []
        original_fsync, original_replace = os.fsync, os.replace
        def fsync(fd):
            events.append('directory' if stat.S_ISDIR(os.fstat(fd).st_mode) else 'file')
            original_fsync(fd)
        def replace(*args, **kwargs):
            events.append('replace')
            return original_replace(*args, **kwargs)
        with patch('durable_json_store.os.fsync', side_effect=fsync), \
                patch('durable_json_store.os.replace', side_effect=replace):
            self.store.write(record())
            events.append('returned')
        self.assertEqual(events, ['file', 'replace', 'directory', 'returned'])

    def test_directory_fsync_uncertainty_keeps_old_cache_and_forbids_further_io(self):
        self.store.write(record())
        original = os.fsync
        def fsync(fd):
            if stat.S_ISDIR(os.fstat(fd).st_mode):
                raise OSError('directory durability is unknown')
            original(fd)
        with patch('durable_json_store.os.fsync', side_effect=fsync):
            with self.assertRaises(OSError):
                self.store.write(record(2))
        self.assertEqual(json.loads(self.path.read_bytes()), record(2))
        self.assertEqual(self.store.value, record())
        self.assert_faulted(self.store)
        self.assertEqual(list(self.directory.glob('.*.tmp')), [])

    def test_baseexception_storage_failure_also_latches(self):
        with patch('durable_json_store.os.fsync', side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                self.store.write(record())
        self.assert_faulted(self.store)
        self.assertFalse(self.path.exists())
        self.assertEqual(list(self.directory.glob('.*.tmp')), [])


if __name__ == '__main__':
    unittest.main()
