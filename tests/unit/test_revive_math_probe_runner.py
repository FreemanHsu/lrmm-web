"""T338 synthetic protocol/process tests: never execute original math or SSH."""
import ast
import hashlib
import io
import json
import re
from pathlib import Path
import struct
import subprocess
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools'))
import run_revive_math_probe as runner


DIRECTORY = '/tmp/lrmm-t338-' + 'a' * 32


class Guest:
    """An in-memory OS. fork/wait never start a process; output is synthetic."""
    def __init__(self, damage=False, status=0, cleanup_error=False):
        self.stdout = io.StringIO()
        self.library = 'L' * 206372
        self.files = {'/lib/libm-2.5.so': self.library}
        self.modes, self.fds = {}, {}
        self.cwd, self.created, self.removed = '/', False, False
        self.status, self.cleanup_error = status, cleanup_error
        self.kills = []
        self.child_actions = []
        self.fork_result, self.child_branch = 4242, False
        rows = []
        for mode, cw in enumerate(runner.CONTROL_WORDS):
            block = bytearray()
            for level in range(65536):
                # One intentional cross-mode difference tests the full-domain
                # summary; these are fabricated parser records, NOT x^2.5.
                if level == 16:
                    bits, integer = 0x40800000, 4
                elif level == 35:
                    bits, integer = 0x3fc00000, 1
                elif level == 38:
                    bits, integer = 0x4f800001, 4294967808
                else:
                    integer = 1 if mode == 11 and level == 20 else 0
                    bits = 0x3f800000 if integer else 0
                block += struct.pack('<HHIQ', cw, level, bits, integer)
            rows.append(block)
        output = bytearray(b'H' * 64 + b''.join(rows))
        if damage:
            output[-16:-14] = b'\x00\x00'
        self.output = bytes(output).decode('latin1')
        self.os = SimpleNamespace(lstat=self.stat, popen=self.popen, umask=lambda n: None,
            mkdir=self.mkdir, chdir=self.chdir, open=self.open_fd, write=self.write,
            close=lambda n: None, chmod=lambda p, n: self.modes.update({p: n}),
            O_WRONLY=1, O_CREAT=64, O_EXCL=128, fork=self.fork,
            waitpid=lambda pid, options: (pid, self.status), kill=self.kill,
            times=lambda: (0, 0, 0, 0, 10), unlink=self.unlink, rmdir=self.rmdir)

    def path(self, path):
        return path if path.startswith('/') else self.cwd + '/' + path

    def stat(self, path):
        return SimpleNamespace(st_dev=1, st_ino=2, st_size=len(self.files[self.path(path)]),
                               st_mtime=3, st_ctime=4, st_mode=0o100644)

    def popen(self, command, mode):
        assert mode == 'r' and command.startswith('sha256sum ') and command.endswith(' 2>/dev/null')
        path = command[len('sha256sum '):-len(' 2>/dev/null')]
        digest = hashlib.sha256(self.files[path].encode('latin1')).hexdigest()
        return io.StringIO(digest + '  ' + path + '\n')

    def mkdir(self, path, mode):
        assert path == DIRECTORY and mode == 0o700 and not self.created
        self.created = True

    def chdir(self, path):
        assert path in ('/', DIRECTORY)
        self.cwd = path

    def open_fd(self, path, flags, mode):
        assert path in ('probe', 'output') and flags == 193 and mode == 0o600
        full = self.path(path)
        assert full not in self.files
        self.files[full] = ''
        fd = len(self.fds) + 3
        self.fds[fd] = full
        return fd

    def write(self, fd, data):
        self.files[self.fds[fd]] += data
        return len(data)

    def fork(self):
        self.files[DIRECTORY + '/output'] = self.output
        self.child_branch = self.fork_result == 0
        return self.fork_result

    def kill(self, pid, sig):
        assert pid == 4242 and sig == 9
        self.kills.append(pid)

    def unlink(self, path):
        assert path in (DIRECTORY + '/probe', DIRECTORY + '/output')
        if self.cleanup_error:
            raise OSError(13, 'Synthetic cleanup failure')
        del self.files[path]

    def rmdir(self, path):
        assert path == DIRECTORY
        self.removed = True

    def run(self, child_mode=False, resource_missing=False):
        class ImageReplaced(BaseException): pass
        class ChildStopped(BaseException): pass
        def execve(path, argv, env):
            self.child_actions.append(('execve', path, argv, env))
            raise ImageReplaced()
        def stopped(code):
            self.child_actions.append(('exit', code))
            raise ChildStopped()
        self.fork_result = 0 if child_mode else 4242
        self.os.execve = execve
        self.os._exit = stopped
        self.os.dup2 = lambda fd, target: self.child_actions.append(('dup2', fd, target))
        self.os.close = lambda fd: self.child_actions.append(('close', fd)) if self.child_branch else None
        modules = {'sys': SimpleNamespace(stdout=self.stdout, exc_info=sys.exc_info),
                   'posix': self.os,
                   'time': getattr(self, 'clock', SimpleNamespace(time=lambda: 10, sleep=lambda seconds: None)),
                   'struct': SimpleNamespace(unpack=lambda fmt, data: struct.unpack(fmt, data.encode('latin1'))),
                   'resource': SimpleNamespace(RLIMIT_CORE=4, RLIMIT_CPU=0, RLIMIT_FSIZE=1,
                       setrlimit=lambda kind, values: self.child_actions.append(('limit', kind, values)))}
        def imported(name, *args, **kwargs):
            if name == 'resource' and resource_missing:
                raise ImportError('Synthetic missing resource')
            assert name in modules, name
            return modules[name]
        import builtins
        built = dict(vars(builtins), __import__=imported,
                     open=lambda path, mode: io.StringIO(self.files[self.path(path)]))
        constants = dict(DIRECTORY=DIRECTORY,
            LIBSHA=hashlib.sha256(self.library.encode()).hexdigest(),
            ELFSIZE=4, ELFSHA=hashlib.sha256(b'TEST').hexdigest(),
            PARTS=[(0, '54455354')], OUTPUTSIZE=runner.OUTPUT_SIZE,
            CWS=runner.CONTROL_WORDS, HEADER='H'*64, __builtins__=built)
        exec(runner.GUEST_BODY, constants)
        return runner.parse_records(self.stdout.getvalue().splitlines()[1:])


class RunnerTests(unittest.TestCase):
    def remote(self, existing=False, fail_probe=False):
        class Socket:
            def __init__(self):
                self.sent = []; self.pending = b''; self.closed = False
            def settimeout(self, value): pass
            def connect(self, path):
                assert path == '/Users/jun/lrmm-1707/console.sock'
            def sendall(self, raw):
                value = raw.decode().rstrip('\n'); self.sent.append(value)
                shell = '[root@fixture ~]# '
                if value == '': self.pending = (shell if existing else 'login: ').encode()
                elif value == 'fixture-user': self.pending = b'Password: '
                elif value == 'fixture-password': self.pending = shell.encode()
                elif value == 'exit': self.pending = b'login: '
                else:
                    assert len(raw) <= 192
                    if value.startswith('command -v '):
                        reply = 'T338_CAP:0\r\n'
                    elif value.startswith('LRMM_P='):
                        reply = 'T338_SETUP:' + re.search(r'T338_SETUP:(\d+)', value)[1] + '\r\n'
                    elif value.startswith('python -S '):
                        if fail_probe: raise OSError('Synthetic connection loss')
                        reply = 'T338_RESULT\r\nT338_META\tchild\t1\t1\t18944\t0\t1\t0\r\n\r\nT338_DONE:0\r\n'
                    else: reply = 'T338_BEGIN\r\n'
                    self.pending = (reply + shell).encode()
            def recv(self, size):
                result = self.pending; self.pending = b''; return result
            def close(self): self.closed = True
        sock = Socket()
        module = SimpleNamespace(socket=lambda family: sock, AF_UNIX=1, timeout=TimeoutError)
        with patch.dict(sys.modules, socket=module), \
             patch.object(runner, 'GUEST', 'pass', create=True), \
             patch('sys.stdout', new_callable=io.StringIO) as output:
            runner.remote_main(dict(system_user='fixture-user', system_password='fixture-password'))
        return runner.parse_transport(output.getvalue(), True), sock

    def test_console_protocol_owned_exit_and_existing_shell_refusal(self):
        result, sock = self.remote()
        self.assertTrue(result['console_logged_out'])
        self.assertTrue(result['guest_cleanup_confirmed'])
        self.assertEqual(sock.sent.count('exit'), 1)
        self.assertTrue(sock.closed)
        result, sock = self.remote(existing=True)
        self.assertEqual(result['error'], 'existing_console_refused')
        self.assertEqual(result['failure_stage'], 'initial_prompt')
        self.assertFalse(result['console_logged_in'])
        self.assertNotIn('exit', sock.sent)

    def test_console_failure_does_not_blind_exit(self):
        result, sock = self.remote(fail_probe=True)
        self.assertTrue(result['console_logged_in'])
        self.assertTrue(result['probe_dispatched'])
        self.assertFalse(result['console_logged_out'])
        self.assertEqual(result['failure_stage'], 'probe')
        self.assertNotIn('exit', sock.sent)

    def test_guest_full_synthetic_parse_and_own_cleanup(self):
        guest = Guest()
        result = guest.run()
        self.assertTrue(result['guest_probe_complete'])
        self.assertEqual(result['records_checked'], 786432)
        self.assertEqual(len(result['targets']), 36)
        self.assertEqual([row['base_integer'] for row in result['targets']], [4, 1, 4294967808]*12)
        self.assertEqual(result['output_sha256'], hashlib.sha256(guest.output.encode('latin1')).hexdigest())
        self.assertEqual(result['base_u32_mode_agreement'], dict(consistent_levels=65535,
            inconsistent_levels=1, first_inconsistent_level=20,
            first_base_u32_by_control_word=[0]*11+[1]))
        self.assertTrue(guest.removed)
        self.assertEqual(guest.modes['probe'], 0o700)
        self.assertEqual(list(guest.files), ['/lib/libm-2.5.so'])
        self.assertEqual(guest.kills, [])

    def test_guest_rejects_last_record_damage_and_cleans(self):
        result = Guest(damage=True).run()
        self.assertFalse(result['guest_probe_complete'])
        self.assertEqual(result['guest_stage'], 'output')
        self.assertTrue(result['guest_cleanup_confirmed'])
        self.assertTrue(result['targets_verified'])
        self.assertFalse(result['full_domain_verified'])
        self.assertEqual(len(result['targets']), 36)
        self.assertEqual(result['output_diagnostic']['check'], 'record_order')
        self.assertEqual(result['output_diagnostic']['records_checked'], 786431)

    def test_output_length_header_unpack_and_deadline_are_distinguishable(self):
        for kind in ('size', 'header', 'deadline'):
            with self.subTest(kind=kind):
                guest = Guest()
                if kind == 'size':
                    guest.output = guest.output[:-1]
                elif kind == 'header':
                    guest.output = 'X' + guest.output[1:]
                else:
                    times = iter((10, 10, 10, 31, 31))
                    guest.clock = SimpleNamespace(time=lambda: next(times), sleep=lambda seconds: None)
                result = guest.run()
                diagnostic = result['output_diagnostic']
                self.assertFalse(result['guest_probe_complete'])
                self.assertTrue(result['guest_cleanup_confirmed'])
                self.assertEqual(diagnostic['exception_kind'], 'Rejected')
                self.assertEqual(diagnostic['check'], {'size': 'output_size', 'header': 'output_header',
                                                       'deadline': 'parse_deadline'}[kind])
                if kind == 'size':
                    self.assertEqual(diagnostic['observed_size'], runner.OUTPUT_SIZE - 1)
                elif kind == 'header':
                    self.assertIs(diagnostic['header_match'], False)
                else:
                    self.assertEqual(diagnostic['records_checked'], 4097)
                    self.assertEqual(diagnostic['parse_millis'], 21000)
                    self.assertIs(diagnostic['header_match'], True)
                    self.assertEqual(diagnostic['observed_sha256'], hashlib.sha256(guest.output.encode('latin1')).hexdigest())
                    self.assertEqual(diagnostic['targets_checked'], 36)
                    self.assertTrue(result['targets_verified'])
                    self.assertFalse(result['full_domain_verified'])
                    self.assertEqual([row['base_integer'] for row in result['targets']], [4, 1, 4294967808]*12)
        guest = Guest()
        with patch.object(struct, 'unpack', side_effect=struct.error('Synthetic old struct failure')):
            diagnostic = guest.run()['output_diagnostic']
        self.assertEqual((diagnostic['check'], diagnostic['exception_kind'], diagnostic['records_checked']),
                         ('target_unpack', 'error', 0))

    def test_child_failure_and_cleanup_failure_are_distinct(self):
        result = Guest(status=74 << 8, cleanup_error=True).run()
        self.assertEqual(result['child_wait_status'], 74 << 8)
        self.assertTrue(result['child_reaped'])
        self.assertFalse(result['guest_cleanup_confirmed'])
        self.assertFalse(result['guest_probe_complete'])

    def test_guest_python24_subset_and_fixed_side_effects(self):
        tree = ast.parse(runner.GUEST_BODY)
        banned = (ast.IfExp, ast.With, ast.AsyncFunctionDef, ast.SetComp,
                  ast.DictComp, ast.JoinedStr, ast.NamedExpr)
        self.assertFalse(any(isinstance(node, banned) for node in ast.walk(tree)))
        self.assertFalse(any(isinstance(node, ast.Try) and node.handlers and node.finalbody for node in ast.walk(tree)))
        self.assertNotIn('/proc', runner.GUEST_BODY)
        self.assertNotIn('ZoneServer', runner.GUEST_BODY)
        self.assertIn('resource.RLIMIT_FSIZE,(13631488,13631488)', runner.GUEST_BODY)
        self.assertNotIn('/bin/sh', runner.GUEST_BODY)

    def test_owned_child_limits_precede_fixed_exec_and_missing_resource_refuses(self):
        guest = Guest()
        guest.run(child_mode=True)
        self.assertEqual(guest.child_actions, [
            ('limit', 4, (0, 0)), ('limit', 0, (20, 20)),
            ('limit', 1, (13631488, 13631488)),
            ('dup2', 4, 1), ('dup2', 4, 2), ('close', 4),
            ('execve', DIRECTORY+'/probe', [DIRECTORY+'/probe'], {'LC_ALL': 'C'})])
        missing = Guest()
        missing.run(child_mode=True, resource_missing=True)
        self.assertEqual(missing.child_actions, [('exit', 125)])
        result = runner.parse_records(['T338_META\tchild\t1\t1\t32000\t0\t1\t0'])
        self.assertTrue(result['child_resource_unavailable'])
        self.assertTrue(result['probe_not_executed'])

    def test_explicit_retry_and_null_world(self):
        expected = runner.expected_offline(32, 31, 1)
        self.assertEqual(expected['retry'], 1)
        self.assertIsNone(expected['world'])
        for args in ((None, 31, 1), (32, 31, None), (32, 30, 1), (True, 0, 0)):
            with self.assertRaises(ValueError):
                runner.expected_offline(*args)

    def test_transport_partial_preserves_login_and_unknowns(self):
        checkpoint = dict(kind='checkpoint', stage='probe', console_logged_in=True,
                          console_logged_out=False, probe_dispatched=True)
        result = runner.parse_transport(json.dumps(checkpoint)+'\n{"partial', False)
        self.assertTrue(result['console_logged_in'])
        self.assertTrue(result['probe_dispatched'])
        self.assertIsNone(result['console_logged_out'])
        self.assertEqual(result['stage'], 'probe')
        empty = runner.parse_transport('', False)
        self.assertIsNone(empty['console_logged_in'])
        invalid = runner.parse_transport(json.dumps(checkpoint)+'\n{"kind":"bad"}', False)
        self.assertTrue(invalid['console_logged_in'])

    def test_bad_records_do_not_erase_confirmed_logout(self):
        value = dict(kind='final', stage='logout', console_logged_in=True,
                     console_logged_out=True, probe_dispatched=True,
                     received_bytes=100, records=['bad'])
        result = runner.parse_transport(json.dumps(value), True)
        self.assertTrue(result['console_logged_out'])
        self.assertEqual(result['error'], 'invalid_probe_reply')

    def test_ssh_timeout_retains_checkpoint_without_credentials(self):
        checkpoint = dict(kind='checkpoint', stage='probe', console_logged_in=True,
                          console_logged_out=False, probe_dispatched=True)
        error = subprocess.TimeoutExpired(['ssh'], 135, output=json.dumps(checkpoint).encode())
        credentials = dict(system_user='fixture-user', system_password='fixture-secret',
                           db_user='DB-USER-NEVER-SENT', db_password='DB-SECRET-NEVER-SENT')
        with patch.object(runner.subprocess, 'run', side_effect=error) as mock:
            result = runner.run_console(credentials, 'pass')
        self.assertTrue(result['console_logged_in'])
        self.assertNotIn('DB-SECRET', mock.call_args.kwargs['input'])
        self.assertNotIn('fixture-secret', repr(mock.call_args.args))
        self.assertNotIn('secret', json.dumps(result))

    def test_after_sample_runs_on_console_failure(self):
        args = SimpleNamespace(expected_offline_epoch=32, expected_close_epoch=31,
                               expected_retry=1, setup_doc=Path('not-read'))
        expected = runner.expected_offline(32, 31, 1)
        result = {}
        with patch.object(runner, 'source_fingerprints', return_value={}), \
             patch.object(runner, 'offline_state', return_value=expected) as sample, \
             patch.object(runner.prior, 'load_credentials', return_value={}), \
             patch.object(runner, 'run_console', return_value={'error': 'ssh_incomplete'}):
            with self.assertRaises(ValueError):
                runner.run(result, args, {}, 'pass')
        self.assertEqual(sample.call_count, 2)
        self.assertEqual(result['offline_after'], expected)

    def test_cli_without_full_attestations_has_no_io(self):
        with patch.object(runner, 'offline_state', side_effect=AssertionError), \
             patch.object(runner.prior, 'load_credentials', side_effect=AssertionError), \
             patch.object(runner, 'run_console', side_effect=AssertionError), \
             patch('sys.stdout', new_callable=io.StringIO):
            self.assertEqual(runner.main(['--execute-fixed-probe']), 1)


if __name__ == '__main__':
    unittest.main()
