"""T264 mocks only; no real filesystem outside source, HTTP, SSH or console."""
import ast
import builtins
import contextlib
import hashlib
import copy
import io
import json
import os
from pathlib import Path
import re
import shlex
import socket
import struct
import subprocess
import sys
import types
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
import check_runtime_math_identity as check
sys.path.pop(0)


def header(kind=3):
    data = bytearray(52)
    data[:7] = b'\x7fELF\x01\x01\x01'
    struct.pack_into('<HHI', data, 16, kind, 3, 1)
    struct.pack_into('<H', data, 40, 52)
    return bytes(data)


def version_line():
    return 'T264_VERSION\t%d\t%d\t%d' % sys.version_info[:3]


def records():
    rows = []
    for pid, path in zip(('555', '666'), check.ZONE_PATHS):
        rows.append('\t'.join(('T264_PROCESS', pid, path, '12345', check.ZONE_SHA)))
        for kind, path in (('libm', '/guest/libm-2.3.2.so'), ('libgcc_s', '/guest/libgcc_s.so.1')):
            rows.append('\t'.join(('T264_LIBRARY', pid, kind, path, '128', 'a' * 64, header().hex())))
    return rows + ['T264_IDENTITY_STABLE']


def reply():
    return dict(records=records(), read_only=True, console_logged_in=True, console_logged_out=True,
                failure_stage='result', probe_dispatched=True, received_bytes=1500,
                guest_python_version=list(sys.version_info[:3]))


class GuestFS:
    """Execute the reviewed guest code with every I/O surface replaced."""
    def __init__(self):
        self.links = {'/proc/555/exe': check.ZONE_PATHS[0], '/proc/666/exe': check.ZONE_PATHS[1],
                      '/proc/777/exe': '/unrelated/program'}
        self.files = {}
        self.stats = {}
        self.reads = []
        self.calls = []
        self.mutation = None
        for pid in ('555', '666'):
            self.files['/proc/' + pid + '/exe'] = header(2) + b'\0' * 76
            self.files['/proc/' + pid + '/stat'] = (pid + ' (Zone Server) S ' + '0 ' * 18 + '12345 0\n').encode()
            self.files['/proc/' + pid + '/maps'] = (
                '1000-2000 r-xp 00000000 08:01 100 /guest/libm-2.3.2.so\n'
                '2000-3000 r--p 00001000 08:01 100 /guest/libm-2.3.2.so\n'
                '3000-4000 r-xp 00000000 08:01 200 /guest/libgcc_s.so.1\n'
                '4000-5000 rw-p 00000000 00:00 0 [heap]\n').encode()
        for path in ('/guest/libm-2.3.2.so', '/guest/libgcc_s.so.1'):
            self.files[path] = header() + b'\0' * 76
        for path, data in self.files.items():
            inode = 100 if 'libm-' in path else 200 if 'libgcc' in path else 300
            self.stats[path] = os.stat_result((0o100644, inode, os.makedev(8, 1), 1, 0, 0, len(data), 1, 1, 1))
        self.fds = {}

    def open(self, path, mode):
        self.reads.append(path)
        if self.mutation:
            self.mutation(self, path)
        obj = io.StringIO(self.files[path].decode('latin1'))
        descriptor = len(self.fds) + 1
        self.fds[descriptor] = self.stats[path]
        obj.fileno = lambda: descriptor
        return obj

    def popen(self, command, mode):
        self.calls.append(command)
        assert mode == 'r' and command.startswith('sha256sum ') and command.endswith(' 2>/dev/null')
        path = command[len('sha256sum '):-len(' 2>/dev/null')]
        assert path in self.files
        digest = check.ZONE_SHA if path.endswith('/exe') else 'a' * 64
        stream = io.StringIO(digest + '  ' + path + '\n')
        stream.close = lambda: None
        return stream

    def run(self, source=None, extra_globals=None):
        output = io.StringIO()
        fake = types.ModuleType('posix')
        fake.listdir = lambda p: ['555', '666', '777', 'self'] if p == '/proc' else self.fail()
        fake.readlink = lambda p: self.links[p]
        fake.stat = lambda p: self.stats[p]
        fake.fstat = lambda fd: self.fds[fd]
        fake.major, fake.minor = os.major, os.minor
        fake.popen = lambda *a, **kw: self.popen(*a, **kw)
        with patch.dict(sys.modules, {'posix': fake}), \
             patch.object(builtins, 'open', side_effect=self.open), \
             contextlib.redirect_stdout(output):
            try:
                # Fake file reads return Python 2 byte strings (Python 3 str);
                # guest functions themselves execute unchanged.
                exec(check.GUEST if source is None else source, dict(extra_globals or {}))
            except SystemExit as exc:
                self.exit_code = exc.code
            else:
                self.exit_code = 0
        return output.getvalue()


class GuestTests(unittest.TestCase):
    def assert_rejected(self, fs):
        out = fs.run()
        self.assertEqual(fs.exit_code, 1)
        lines = out.splitlines()
        self.assertEqual(len(lines), 3)
        self.assertEqual(lines[0], 'T264_RESULT')
        self.assertEqual(lines[1], version_line())
        fields = lines[2].split('\t')
        self.assertEqual(fields[0], 'T264_FAILURE')
        self.assertEqual(len(fields), 6)
        diagnostic = dict(stage=fields[1], check=fields[2], target_ordinal=int(fields[3]), library_kind=fields[4], exception_kind=fields[5])
        check.checked_guest_diagnostic(diagnostic)
        return diagnostic

    def test_success_binds_new_pids_and_only_reads_allowed_paths(self):
        fs = GuestFS()
        out = fs.run()
        self.assertEqual(fs.exit_code, 0)
        self.assertEqual(out.splitlines(), ['T264_RESULT', version_line()] + records())
        self.assertEqual([p['pid'] for p in check.validate_records(out.splitlines()[2:])], [555, 666])
        self.assertFalse(any('777' in p or 'cmdline' in p or 'environ' in p for p in fs.reads))
        self.assertEqual(len(fs.calls), 12)

    def test_wrong_executable_path_never_reads_its_maps(self):
        fs = GuestFS(); fs.links['/proc/555/exe'] = '/other/ZoneServer'
        self.assert_rejected(fs)
        self.assertFalse(any('/maps' in p for p in fs.reads))

    def test_missing_ambiguous_deleted_or_unsafe_library(self):
        for transform in (
            lambda x: x.replace(b'libm-2.3.2.so', b'libc.so.6'),
            lambda x: x.replace(b'libm-2.3.2.so', b'libm-2.3.2.so (deleted)'),
            lambda x: x + b'6000-7000 r-xp 00000000 08:01 100 /other/libm.so.6\n',
            lambda x: x.replace(b'08:01 100', b'08:01 999'),
            lambda x: x.replace(b'/guest/', b'/guest/../guest/'),
        ):
            fs = GuestFS(); fs.files['/proc/555/maps'] = transform(fs.files['/proc/555/maps'])
            with self.subTest(transform=transform):
                self.assert_rejected(fs)
                self.assertFalse(any('/guest/' in call for call in fs.calls))

    def test_restart_maps_hash_and_header_drift_fail_without_partial_rows(self):
        for mode in ('starttime', 'maps', 'header', 'hash'):
            fs = GuestFS()
            def mutate(f, path, mode=mode):
                if mode == 'starttime' and path == '/proc/555/stat' and f.reads.count(path) == 4:
                    f.files[path] = f.files[path].replace(b'12345', b'12346')
                if mode == 'maps' and path == '/proc/555/maps' and f.reads.count(path) == 2:
                    f.files[path] = f.files[path].replace(b'1000-2000', b'1000-2100')
                if mode == 'header' and path == '/guest/libm-2.3.2.so':
                    f.files[path] = b'BAD!' + f.files[path][4:]
                if mode == 'hash' and path == '/guest/libm-2.3.2.so' and f.reads.count(path) == 2:
                    f.popen = lambda *a, **kw: types.SimpleNamespace(read=lambda count: '', close=lambda: 256)
            fs.mutation = mutate
            with self.subTest(mode=mode):
                # Popen patch dispatches dynamically to permit hash drift.
                self.assert_rejected(fs)

    def test_duplicate_target_and_elf64_are_rejected(self):
        fs = GuestFS(); fs.links['/proc/777/exe'] = check.ZONE_PATHS[0]
        self.assert_rejected(fs)
        fs = GuestFS(); fs.files['/proc/555/exe'] = b'\x7fELF\x02' + fs.files['/proc/555/exe'][5:]
        self.assert_rejected(fs)

    def test_builtin_only_imports_and_old_popen_status_contract(self):
        tree = ast.parse(check.GUEST)
        imports = [alias.name for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names]
        self.assertEqual(imports, ['sys', 'posix'])
        self.assertNotIn('.decode(', check.GUEST)
        for status in (0, 256, -1):
            fs = GuestFS()
            fs.popen = lambda *a, status=status: types.SimpleNamespace(
                read=lambda limit: check.ZONE_SHA + '  /proc/555/exe\n', close=lambda: status)
            self.assert_rejected(fs)

    def test_shell_metacharacters_never_reach_popen(self):
        for suffix in ("'", ';', ' ', '$', '`', '\\'):
            fs = GuestFS()
            fs.files['/proc/555/maps'] = fs.files['/proc/555/maps'].replace(
                b'/guest/libm-2.3.2.so', ('/guest' + suffix + '/libm-2.3.2.so').encode())
            self.assert_rejected(fs)
            self.assertFalse(any('/guest' in command for command in fs.calls))

    def test_legacy_tuple_without_index_completes_guest(self):
        class LegacyTuple(tuple):
            def __getattribute__(self, name):
                if name == 'index': raise AttributeError('tuple has no index')
                return tuple.__getattribute__(self, name)
        paths = LegacyTuple(check.ZONE_PATHS)
        with self.assertRaises(AttributeError): paths.index(check.ZONE_PATHS[0])
        declaration = "paths=('/root/mm2/server/zs1/ZoneServer','/root/mm2/server/zs2/ZoneServer')"
        self.assertEqual(check.GUEST.count(declaration), 1)
        source = check.GUEST.replace(declaration, 'paths=legacy_paths', 1)
        fs = GuestFS()
        out = fs.run(source, {'legacy_paths': paths})
        self.assertEqual(fs.exit_code, 0)
        self.assertEqual(out.splitlines(), ['T264_RESULT', version_line()] + records())

    def test_guest_legacy_syntax_and_builtin_surface(self):
        tree = ast.parse(check.GUEST)
        # Syntax introduced after Python 2.4 must not enter the guest string.
        forbidden = (ast.IfExp, ast.With, ast.AsyncWith, ast.AsyncFor, ast.AsyncFunctionDef,
                     ast.AnnAssign, ast.NamedExpr, ast.JoinedStr, ast.Set, ast.SetComp,
                     ast.DictComp, ast.Nonlocal, ast.Raise)
        for node in ast.walk(tree):
            if isinstance(node, ast.Raise):
                self.assertIsNone(node.cause)
                continue
            self.assertNotIsInstance(node, forbidden)
            if isinstance(node, ast.Try):
                # Combined try/except/finally syntax arrived in Python 2.5.
                self.assertFalse(node.handlers and node.finalbody)
            if isinstance(node, ast.ExceptHandler): self.assertIsNone(node.name)
        attributes = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
        self.assertEqual(attributes, {
            'append', 'args', 'builtin_module_names', 'close', 'endswith', 'exc_info', 'exit',
            'fileno', 'find', 'fstat', 'join', 'keys', 'listdir', 'major', 'minor', 'popen',
            'read', 'readlink', 'rfind', 'rsplit', 'split', 'splitlines', 'st_ctime', 'st_dev',
            'st_ino', 'st_mode', 'st_mtime', 'st_size', 'startswith', 'stat', 'stdout', 'strip', 'write', 'version_info'})
        self.assertNotIn('index', attributes)
        imports = [alias.name for n in ast.walk(tree) if isinstance(n, ast.Import) for alias in n.names]
        self.assertEqual(imports, ['sys', 'posix'])

    def test_original_32_validation_predicates_unchanged(self):
        predicates = [ast.dump(n.args[0], include_attributes=False)
                      for n in ast.walk(ast.parse(check.GUEST)) if isinstance(n, ast.Call)
                      and isinstance(n.func, ast.Name) and n.func.id == 'need']
        self.assertEqual(len(predicates), 32)
        self.assertEqual(hashlib.sha256('\n'.join(sorted(predicates)).encode()).hexdigest(),
                         '970fe98ee16e271f3ffba8968d830fc82b52e8267396e8d5cb761164c5d618cd')

    def test_actual_guest_diagnostics_identify_stage_target_and_library(self):
        cases = []
        fs = GuestFS(); fs.links['/proc/555/exe'] = '/other/ZoneServer'
        cases.append((fs, ('discovery', 'process_discovery', -1, 'none')))
        fs = GuestFS(); fs.files['/proc/666/exe'] = b'BAD!' + fs.files['/proc/666/exe'][4:]
        cases.append((fs, ('exe_initial', 'elf_header', 1, 'none')))
        fs = GuestFS(); fs.files['/proc/555/maps'] = fs.files['/proc/555/maps'].replace(b'08:01 100', b'08:01 999')
        cases.append((fs, ('maps_initial', 'maps_device_inode', 0, 'libm')))
        fs = GuestFS(); fs.files['/proc/555/maps'] = fs.files['/proc/555/maps'].replace(b'libm-2.3.2.so', b'libc.so.6')
        cases.append((fs, ('maps_initial', 'library_cardinality', 0, 'none')))
        fs = GuestFS(); fs.files['/guest/libgcc_s.so.1'] = b'BAD!' + fs.files['/guest/libgcc_s.so.1'][4:]
        cases.append((fs, ('library_initial', 'elf_header', 0, 'libgcc_s')))
        fs = GuestFS()
        def mutate(f, path):
            if path == '/proc/555/maps' and f.reads.count(path) == 2:
                f.files[path] = f.files[path].replace(b'1000-2000', b'1000-2100')
        fs.mutation = mutate
        cases.append((fs, ('maps_final', 'stability', 0, 'none')))
        for fs, expected in cases:
            with self.subTest(expected=expected):
                value = self.assert_rejected(fs)
                self.assertEqual(tuple(value[k] for k in ('stage', 'check', 'target_ordinal', 'library_kind')), expected)

    def test_guest_unexpected_exception_has_no_exception_text(self):
        fs = GuestFS()
        def mutate(f, path):
            if path == '/proc/555/maps': raise OSError('SECRET unknown-path password command raw-maps')
        fs.mutation = mutate
        value = self.assert_rejected(fs)
        self.assertEqual(value, dict(stage='maps_initial', check='maps_parse', target_ordinal=0, library_kind='none', exception_kind='OSError'))
        self.assertNotIn('SECRET', json.dumps(value))


class FakeSocket:
    prompt = '[root@guest ~]# '
    def __init__(self, fail=None):
        self.fail = fail
        self.sent = []
        self.pending = b''
        self.program = ''
        self.closed = False
        self.probe_body = None
        self.probe_code = '1'
    def settimeout(self, value): pass
    def connect(self, path): self.path = path
    def close(self): self.closed = True
    def sendall(self, data):
        value = data.decode().rstrip('\n'); self.sent.append(value)
        response = ''
        if value == '': response = self.prompt if self.fail == 'existing' else 'guest login: '
        elif value == 'system-user': response = 'Password: '
        elif value == 'system-secret': response = self.prompt
        elif value.startswith('command -v'):
            response = '\nT264_CAP:' + ('1' if self.fail == 'cap' else '0') + '\r\n' + self.prompt
        elif value.startswith('LRMM_P='):
            marker = re.search(r'T264_SETUP:[0-9]+', value)[0]
            tokens = shlex.split(value)
            fragment = tokens[0].split('=', 1)[1]
            if fragment.startswith('$LRMM_P'): fragment = fragment[len('$LRMM_P'):]
            self.program += fragment
            response = '\r\n' + marker + '\r\n' + self.prompt
            if self.fail == 'marker': response = '\r\nT264_SETUP:999\r\n' + self.prompt
            if self.fail == 'echo': response = value + '\r\n' + self.prompt
        elif value == "printf '\\nT264_BEGIN\\n'":
            response = '\r\nT264_BEGIN\r\n' + self.prompt
        elif value.startswith('python -S -c '):
            body = '\r\n'.join(records())
            code = '0'
            if self.fail == 'identity': body, code = 'T264_FAILURE\tmap' + 's_initial\tlibrary_cardinality\t0\tnone\tnone', '1'
            if self.fail == 'stdlib': body, code = 'T264_GAP:posix_builtin', '1'
            if self.fail == 'bytecode': body, code = 'T264_GAP:posix_popen', '1'
            if self.probe_body is not None: body, code = self.probe_body.rstrip('\r\n'), self.probe_code
            if not body.startswith('T264_VERSION'):
                body = version_line() + '\r\n' + body
            response = '\r\nT264_RESULT\r\n' + body + '\r\n\r\nT264_DONE:' + code + '\r\n' + self.prompt
        elif value == 'exit': response = 'guest login: ' if self.fail != 'logout' else 'unknown'
        else: raise AssertionError('Unexpected command')
        self.pending += response.encode()
    def recv(self, count):
        if not self.pending: raise OSError('mock ended')
        chunk, self.pending = self.pending[:count], self.pending[count:]
        return chunk


class ConsoleTests(unittest.TestCase):
    def run_console(self, fail=None, probe_body=None):
        sock = FakeSocket(fail)
        sock.probe_body = probe_body
        out = io.StringIO()
        with patch.object(socket, 'socket', return_value=sock), contextlib.redirect_stdout(out):
            check.remote_main(dict(system_user='system-user', system_password='system-secret'))
        return check.checked_reply(json.loads(out.getvalue())), sock

    def test_one_login_one_exit_short_commands_exact_source(self):
        data, sock = self.run_console()
        self.assertEqual(data['records'], records())
        self.assertEqual(ast.literal_eval(sock.program), check.GUEST)
        self.assertEqual(sock.sent.count('exit'), 1)
        self.assertEqual(sock.sent.count('system-secret'), 1)
        self.assertTrue(all(len((s + '\n').encode()) <= 192 for s in sock.sent))
        self.assertTrue(sock.closed)

    def test_real_bash_assembles_single_line_literal_without_executing_probe(self):
        _, sock = self.run_console()
        commands = [s for s in sock.sent if s.startswith('LRMM_P=')]
        self.assertTrue(commands)
        self.assertTrue(all('\n' not in s and '\r' not in s for s in commands))
        script = '\n'.join(commands) + "\nprintf '\\nT264_ASSEMBLED\\n%s' \"$LRMM_P\"\n"
        result = subprocess.run(['/bin/bash', '--noprofile', '--norc'], input=script,
                                text=True, capture_output=True, timeout=5,
                                env={'PATH': '/usr/bin:/bin'})
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stderr, '')
        literal = result.stdout.split('T264_ASSEMBLED\n', 1)[1]
        self.assertEqual(ast.literal_eval(literal), check.GUEST)
        self.assertEqual(eval(literal, {'__builtins__': {}}, {}), check.GUEST)

    def test_existing_shell_refused_without_credentials_or_exit(self):
        data, sock = self.run_console('existing')
        self.assertEqual(sock.sent, [''])
        self.assertEqual(data['error'], 'existing_console_refused')

    def test_marker_missing_or_command_echo_never_runs_probe_or_exit(self):
        for mode in ('marker', 'echo'):
            data, sock = self.run_console(mode)
            self.assertFalse(data['probe_dispatched'])
            self.assertNotIn('exit', sock.sent)
            self.assertEqual(sum(s.startswith('LRMM_P=') for s in sock.sent), 1)

    def test_known_dependency_or_identity_failure_exits_once(self):
        for mode, error in (('cap', 'guest_python_missing'),
                            ('stdlib', 'guest_posix_builtin_missing'), ('bytecode', 'guest_posix_popen_missing'),
                            ('identity', 'identity_rejected')):
            data, sock = self.run_console(mode)
            self.assertEqual(data['error'], error)
            self.assertTrue(data['console_logged_out'])
            self.assertEqual(sock.sent.count('exit'), 1)
            self.assertNotIn('records', data)

    def test_logout_unknown_is_not_retried(self):
        data, sock = self.run_console('logout')
        self.assertFalse(data['console_logged_out'])
        self.assertEqual(sock.sent.count('exit'), 1)
        self.assertNotIn('records', data)

    def test_actual_guest_failure_reaches_remote_whitelist_after_logout(self):
        fs = GuestFS()
        fs.files['/guest/libm-2.3.2.so'] = b'BAD!' + fs.files['/guest/libm-2.3.2.so'][4:]
        output = fs.run()
        self.assertEqual(fs.exit_code, 1)
        value, sock = self.run_console(probe_body=output.split('T264_RESULT\n', 1)[1])
        self.assertEqual(value['guest_diagnostic'], dict(stage='library_initial', check='elf_header',
                                                       target_ordinal=0, library_kind='libm', exception_kind='none'))
        self.assertEqual(value['error'], 'identity_rejected')
        self.assertTrue(value['console_logged_out'])
        self.assertEqual(sock.sent.count('exit'), 1)
        self.assertNotIn('records', value)

    def test_direct_guest_exception_kinds_reach_remote_and_host(self):
        class LegacyIOError(Exception): pass  # Python 2 IOError is distinct from OSError.
        cases = ((AssertionError, 'AssertionError'), (AttributeError, 'AttributeError'),
                 (NameError, 'NameError'), (TypeError, 'TypeError'), (OSError, 'OSError'),
                 (LegacyIOError, 'IOError'), (ValueError, 'ValueError'), (RuntimeError, 'other'))
        for exception, expected in cases:
            fs = GuestFS()
            def mutate(f, path, exception=exception):
                if path == '/proc/555/maps': raise exception('SECRET unknown path command map password')
            fs.mutation = mutate
            output = fs.run(extra_globals={'IOError': LegacyIOError})
            self.assertEqual(fs.exit_code, 1)
            self.assertNotIn('SECRET', output)
            value, sock = self.run_console(probe_body=output.split('T264_RESULT\n', 1)[1])
            self.assertEqual(value['guest_diagnostic'], dict(stage='maps_initial', check='maps_parse',
                target_ordinal=0, library_kind='none', exception_kind=expected))
            self.assertEqual(value['error'], 'identity_rejected')
            self.assertEqual(sock.sent.count('exit'), 1)
            self.assertTrue(value['console_logged_out'])
            self.assertNotIn('SECRET', json.dumps(value))

    def test_guest_version_success_and_clear_failure_are_retained(self):
        value, _ = self.run_console()
        self.assertEqual(value['guest_python_version'], list(sys.version_info[:3]))
        fs = GuestFS()
        def unavailable_sorted(*args): raise NameError('SECRET missing builtin')
        with patch.object(sys, 'version_info', (2, 3, 4, 'final', 0)):
            output = fs.run(extra_globals={'sorted': unavailable_sorted})
        self.assertEqual(fs.exit_code, 1)
        value, _ = self.run_console(probe_body=output.split('T264_RESULT\n', 1)[1])
        self.assertEqual(value['guest_python_version'], [2, 3, 4])
        self.assertEqual(value['guest_diagnostic']['exception_kind'], 'NameError')
        self.assertTrue(value['console_logged_out'])
        self.assertNotIn('SECRET', json.dumps(value))

    def test_remote_and_host_version_bounds_are_strict(self):
        failure = 'T264_FAILURE\tdiscovery\tprocess_discovery\t-1\tnone\tnone'
        for line in ('T264_VERSION\t256\t3\t4', 'T264_VERSION\t2\t-1\t4',
                     'T264_VERSION\t2\t3', 'T264_VERSION\t2\t3\tSECRET',
                     'T264_VERSION\t2\t3\t4\t0'):
            value, _ = self.run_console(probe_body=line + '\n' + failure)
            self.assertEqual(value['error'], 'invalid_probe_reply')
            self.assertNotIn('guest_python_version', value)
            self.assertNotIn('SECRET', json.dumps(value))
        for version in ([True, 3, 4], [2, 3, 256], [2, -1, 4], (2, 3, 4), [2, 3], ['2', 3, 4]):
            with self.assertRaises(ValueError): check.checked_guest_version(version)
        check.checked_guest_version([0, 255, 0])

    def test_remote_rejects_unknown_or_extra_diagnostic_bytes(self):
        valid = 'T264_FAILURE\tmaps_initial\tmaps_parse\t0\tnone\tnone'
        for body in (valid.replace('maps_initial', 'SECRET'), valid.replace('maps_parse', 'secret'),
                     valid.replace('\t0\t', '\t2\t'), valid.replace('none', 'secret'),
                     valid + '\nSECRET', valid + '\n' + valid, 'T264_REJECTED',
                     valid.rsplit('\t', 1)[0] + '\tKeyError', valid.rsplit('\t', 1)[0]):
            value, sock = self.run_console(probe_body=body)
            self.assertEqual(value['error'], 'invalid_probe_reply')
            self.assertNotIn('guest_diagnostic', value)
            self.assertNotIn('SECRET', json.dumps(value))
            self.assertEqual(sock.sent.count('exit'), 1)

    def test_serialized_adapter_retains_whitelist_without_local_globals(self):
        sock = FakeSocket('identity')
        def transport(argv, **kwargs):
            out = io.StringIO()
            with patch.object(socket, 'socket', return_value=sock), contextlib.redirect_stdout(out):
                exec(kwargs['input'], {})
            return types.SimpleNamespace(returncode=0, stdout=out.getvalue())
        with patch.object(subprocess, 'run', side_effect=transport):
            value = check.run_console(dict(system_user='system-user', system_password='system-secret'))
        self.assertEqual(value['guest_diagnostic'], dict(stage='maps_initial', check='library_cardinality',
                                                       target_ordinal=0, library_kind='none', exception_kind='none'))
        self.assertTrue(value['console_logged_out'])

    def test_no_db_secrets_in_ssh_payload_or_argv(self):
        credentials = dict(system_user='system-user', system_password='system-secret',
                           db_user='db-must-not-transmit', db_password='db-secret-must-not-transmit')
        with patch.object(subprocess, 'run', return_value=types.SimpleNamespace(returncode=0, stdout=json.dumps(reply()))) as run:
            check.run_console(credentials)
        self.assertEqual(run.call_args.args[0], ['ssh', '-o', 'BatchMode=yes', 'mini', 'python3', '-B', '-S', '-'])
        self.assertNotIn('db-must-not-transmit', run.call_args.kwargs['input'])
        self.assertNotIn('db-secret-must-not-transmit', run.call_args.kwargs['input'])


class HostTests(unittest.TestCase):
    def test_record_mutations_rejected(self):
        mutations = [lambda r: r.pop(), lambda r: r.append('SECRET'),
                     lambda r: r.__setitem__(0, r[0].replace(check.ZONE_SHA, '0' * 64)),
                     lambda r: r.__setitem__(3, r[3].replace('666', '555')),
                     lambda r: r.__setitem__(1, r[1].replace('/guest/', '/guest/../')),
                     lambda r: r.__setitem__(1, r[1].replace('7f454c4601', '7f454c4602')),
                     lambda r: r.__setitem__(1, r[1].replace('\t128\t', '\t99999999\t'))]
        for mutation in mutations:
            rows = records(); mutation(rows)
            with self.assertRaises(ValueError): check.validate_records(rows)

    def test_inspect_single_console_two_gets_no_partial_on_drift(self):
        for drift in (False, True):
            sources = {'source': 'hash'}
            result = {}
            credentials = dict(system_user='system-user', system_password='system-secret', db_password='db-secret')
            state = check.expected_offline(); changed = copy.deepcopy(state); changed['epoch'] = 7
            with patch.object(check, 'source_fingerprints', return_value=sources), \
                 patch.object(check.prior, 'offline_state', side_effect=[state, changed if drift else state]) as get, \
                 patch.object(check.prior, 'load_credentials', return_value=credentials), \
                 patch.object(check, 'run_console', return_value=reply()) as console:
                if drift:
                    with self.assertRaises(ValueError): check.inspect(result, sources, Path('unused'))
                    self.assertNotIn('processes', result)
                else:
                    check.inspect(result, sources, Path('unused'))
                    self.assertEqual(result['status'], 'identity_observed')
                self.assertEqual(get.call_count, 2); self.assertEqual(console.call_count, 1)
                self.assertEqual(credentials, {})
                self.assertNotIn('secret', json.dumps(result))

    def test_failed_console_still_checks_final_offline(self):
        failed = reply(); failed.pop('records'); failed['error'] = 'identity_rejected'
        failed['guest_diagnostic'] = dict(stage='maps_initial', check='library_cardinality', target_ordinal=0, library_kind='none', exception_kind='none')
        result = {}
        with patch.object(check, 'source_fingerprints', return_value={}), \
             patch.object(check.prior, 'offline_state', side_effect=check.expected_offline) as get, \
             patch.object(check.prior, 'load_credentials', return_value={}), \
             patch.object(check, 'run_console', return_value=failed):
            with self.assertRaises(ValueError): check.inspect(result, {}, Path('unused'))
        self.assertEqual(get.call_count, 2)
        self.assertEqual(result['guest_diagnostic'], failed['guest_diagnostic'])
        self.assertNotIn('processes', result)

    def test_cli_refuses_without_any_external_work(self):
        for args in ([], ['--read-only'], ['--path', '/lib/libm.so.6'], ['--query', 'SELECT 1'],
                     ['--read-only', '--read-only'], ['--print-source-digest', '--read-only']):
            with patch.object(check, 'inspect') as inspect, patch.object(check, 'source_fingerprints') as sources, \
                 contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(check.main(args), 1)
                inspect.assert_not_called(); sources.assert_not_called()

    def test_source_drift_stops_before_credentials_and_console(self):
        with patch.object(check, 'source_fingerprints', return_value={'changed': 'hash'}), \
             patch.object(check.prior, 'load_credentials') as credentials, \
             patch.object(check, 'run_console') as console, \
             patch.object(check.prior, 'offline_state') as state:
            with self.assertRaises(ValueError): check.inspect({}, {}, Path('unused'))
        credentials.assert_not_called(); console.assert_not_called(); state.assert_not_called()

    def test_frozen_gate_rejects_stale_gateway_and_digest(self):
        base = ['--exclusive-root-lease', '--read-only', '--gateway-pid', str(check.GATEWAY_PID),
                '--loaded-source-commit', check.LOADED_COMMIT, '--source-commit', 'a' * 40,
                '--source-digest', 'b' * 64, '--setup-doc', '/unused', '--output', 'var/test.json']
        for key, wrong in (('--gateway-pid', '1'), ('--loaded-source-commit', 'old'),
                           ('--source-commit', 'short'), ('--source-digest', 'c' * 64)):
            args = list(base); args[args.index(key) + 1] = wrong
            with patch.object(check.prior, 'validate_output', return_value=Path('/tmp/unused')), \
                 patch.object(check.prior, 'no_symlink'), \
                 patch.object(check, 'source_fingerprints', return_value={}), \
                 patch.object(check, 'inspect') as inspect, \
                 contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(check.main(args), 1)
                inspect.assert_not_called()

    def test_host_diagnostic_whitelist_types_and_context(self):
        valid = dict(stage='maps_initial', check='library_cardinality', target_ordinal=0, library_kind='none', exception_kind='none')
        for key, bad in (('stage', 'SECRET'), ('check', 'raw'), ('target_ordinal', True),
                         ('target_ordinal', 2), ('library_kind', '/secret'), ('extra', 'SECRET'),
                         ('exception_kind', 'KeyError'), ('exception_kind', None)):
            value = dict(valid); value[key] = bad
            with self.assertRaises(ValueError): check.checked_guest_diagnostic(value)
        failed = reply(); failed.pop('records')
        failed.update(error='identity_rejected', guest_diagnostic=valid)
        check.checked_reply(failed)
        for key, bad in (('error', 'ssh_failed'), ('console_logged_out', False),
                         ('probe_dispatched', False), ('failure_stage', 'transport')):
            value = copy.deepcopy(failed); value[key] = bad
            with self.assertRaises(ValueError): check.checked_reply(value)
        success = reply(); success['guest_diagnostic'] = valid
        with self.assertRaises(ValueError): check.checked_reply(success)

    def test_reply_unknown_text_and_duplicate_keys_rejected(self):
        bad = reply(); bad['raw_maps'] = 'SECRET'
        with self.assertRaises(ValueError): check.checked_reply(bad)
        with self.assertRaises(ValueError): check.unique_pairs([('x', 1), ('x', 2)])


if __name__ == '__main__':
    unittest.main()
