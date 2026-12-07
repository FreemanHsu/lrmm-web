"""T274 synthetic libraries only; guest/HTTP/SSH/socket/credentials are mocked."""
import ast
import builtins
import contextlib
import copy
import hashlib
import io
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
import extract_runtime_math_libraries as check
sys.path.pop(0)
from test_runtime_math_identity import GuestFS, FakeSocket, header, version_line

REAL_LIBRARIES = check.LIBRARIES
PAYLOADS = {kind: header() + bytes([index + 10]) * (size - 52)
            for index, (kind, path, size, digest) in enumerate(REAL_LIBRARIES)}
TEST_LIBRARIES = tuple((kind, path, size, hashlib.sha256(PAYLOADS[kind]).hexdigest())
                       for kind, path, size, digest in REAL_LIBRARIES)


def guest_source():
    source = check.GUEST
    for actual, mock in zip(REAL_LIBRARIES, TEST_LIBRARIES):
        source = source.replace(actual[3], mock[3])
    return source


def records():
    lines = []
    for pid, cwd in zip(('555', '666'), check.identity.ZONE_CWDS):
        lines.append('\t'.join(('T264_PROCESS', pid, check.identity.ZONE_PATHS[0],
                                '12345', check.identity.ZONE_SHA, cwd)))
        for kind, path, size, digest in TEST_LIBRARIES:
            lines.append('\t'.join(('T264_LIBRARY', pid, kind, path, str(size), digest, header().hex())))
    lines.append('T264_IDENTITY_STABLE')
    for kind, path, size, digest in TEST_LIBRARIES:
        for index, offset in enumerate(range(0, size, 512)):
            lines.append('T274_HEX\t%s\t%d\t%s' % (kind, index, PAYLOADS[kind][offset:offset+512].hex()))
    return lines + ['T274_EXTRACT_STABLE']


def reply():
    return dict(records=records(), read_only=True, console_logged_in=True, console_logged_out=True,
                failure_stage='result', probe_dispatched=True, received_bytes=550000,
                guest_python_version=[2, 4, 3])


class ExtractFS(GuestFS):
    def __init__(self):
        super().__init__()
        self.links['/proc/666/exe'] = check.identity.ZONE_PATHS[0]
        replacements = (('/guest/libm-2.3.2.so', REAL_LIBRARIES[0][1]),
                        ('/guest/libgcc_s.so.1', REAL_LIBRARIES[1][1]))
        for old, new in replacements:
            self.files.pop(old); self.stats.pop(old)
            for pid in ('555', '666'):
                p = '/proc/' + pid + '/maps'
                self.files[p] = self.files[p].replace(old.encode(), new.encode())
        for index, (kind, path, size, digest) in enumerate(TEST_LIBRARIES):
            self.files[path] = PAYLOADS[kind]
            self.stats[path] = os.stat_result((0o100644, (index+1)*100, os.makedev(8, 1), 1, 0, 0, size, 1, 1, 1))
        self.read_limits = []

    def open(self, path, mode):
        stream = super().open(path, mode)
        read = stream.read
        def bounded(size=-1):
            self.read_limits.append((path, size))
            return read(size)
        stream.read = bounded
        return stream

    def popen(self, command, mode):
        self.calls.append(command)
        assert mode == 'r' and command.startswith('sha256sum ') and command.endswith(' 2>/dev/null')
        path = command[len('sha256sum '):-len(' 2>/dev/null')]
        assert path in self.files
        digest = check.identity.ZONE_SHA if path.endswith('/exe') else hashlib.sha256(self.files[path]).hexdigest()
        stream = io.StringIO(digest + '  ' + path + '\n')
        stream.close = lambda: None
        return stream

    def run(self, source=None, extra_globals=None):
        return super().run(guest_source() if source is None else source, extra_globals)


class GuestTests(unittest.TestCase):
    def setUp(self):
        self.constants = patch.object(check, 'LIBRARIES', TEST_LIBRARIES)
        self.constants.start(); self.addCleanup(self.constants.stop)

    def rejected(self, fs):
        output = fs.run()
        self.assertEqual(fs.exit_code, 1)
        self.assertNotIn('T274_HEX', output)
        self.assertNotIn('T264_PROCESS', output)
        fields = output.splitlines()[-1].split('\t')
        diagnostic = dict(stage=fields[1], check=fields[2], target_ordinal=int(fields[3]),
                          library_kind=fields[4], exception_kind=fields[5])
        check.checked_guest_diagnostic(diagnostic)
        return diagnostic

    def test_success_single_payload_each_after_two_rounds_then_postchecks(self):
        fs = ExtractFS(); out = fs.run()
        self.assertEqual(fs.exit_code, 0)
        self.assertEqual(out.splitlines(), ['T264_RESULT', version_line()] + records())
        processes, payloads = check.validate_records(out.splitlines()[2:])
        self.assertEqual(payloads, PAYLOADS)
        self.assertEqual([p['pid'] for p in processes], [555, 666])
        for kind, path, size, digest in TEST_LIBRARIES:
            self.assertEqual(fs.read_limits.count((path, size+1)), 1)
            indices = [i for i, item in enumerate(fs.read_limits) if item == (path, 52)]
            payload_index = fs.read_limits.index((path, size+1))
            self.assertEqual(sum(i < payload_index for i in indices), 4)
            self.assertEqual(sum(i > payload_index for i in indices), 2)
        self.assertEqual(len(fs.calls), 18)
        self.assertFalse(any('/777/' in x or 'cmdline' in x or 'environ' in x for x in fs.reads))

    def test_wrong_fixed_library_path_hash_size_rejects_before_payload(self):
        for mode in ('path', 'hash', 'size'):
            fs = ExtractFS(); path = TEST_LIBRARIES[0][1]
            if mode == 'path':
                fs.files['/proc/555/maps'] = fs.files['/proc/555/maps'].replace(path.encode(), b'/lib/libm-9.9.so')
            elif mode == 'hash': fs.files[path] = fs.files[path][:-1] + b'x'
            else:
                st = list(fs.stats[path]); st[6] -= 1; fs.stats[path] = os.stat_result(st)
            with self.subTest(mode=mode):
                self.rejected(fs)
                self.assertFalse(any(limit > 52 and p.startswith('/lib/') for p, limit in fs.read_limits))
                self.assertNotIn('/lib/libm-9.9.so', fs.reads)

    def test_exact04_exe_and_dynamic_cwd_roles(self):
        fs = ExtractFS(); fs.links['/proc/666/exe'] = check.identity.ZONE_PATHS[1]
        self.rejected(fs)
        fs = ExtractFS(); fs.links['/proc/666/cwd'] = check.identity.ZONE_CWDS[0]
        self.rejected(fs)
        fs = ExtractFS()
        fs.links['/proc/555/cwd'], fs.links['/proc/666/cwd'] = reversed(check.identity.ZONE_CWDS)
        out = fs.run(); self.assertEqual(fs.exit_code, 0)
        self.assertEqual([x['pid'] for x in check.validate_records(out.splitlines()[2:])[0]], [666, 555])

    def test_maps_cwd_starttime_and_file_changes_after_payload_no_partial(self):
        for mode in ('maps', 'cwd', 'starttime', 'file'):
            fs = ExtractFS(); path = TEST_LIBRARIES[1][1]
            def mutate(f, p, mode=mode):
                # Sixth open is the first post-payload header read for libgcc.
                if p == path and f.reads.count(path) == 5:
                    if mode == 'maps':
                        m='/proc/555/maps'; f.files[m]=f.files[m].replace(b'1000-2000', b'1000-2100')
                    elif mode == 'cwd': f.links['/proc/555/cwd'] = check.identity.ZONE_CWDS[1]
                    elif mode == 'starttime':
                        s='/proc/555/stat'; f.files[s]=f.files[s].replace(b'12345', b'12346')
                    else: f.files[TEST_LIBRARIES[0][1]] = b'BAD' + PAYLOADS['libm'][3:]
            fs.mutation = mutate
            with self.subTest(mode=mode): self.rejected(fs)

    def test_payload_short_long_and_fstat_drift(self):
        for mode in ('short', 'long', 'stamp'):
            fs = ExtractFS(); path = TEST_LIBRARIES[0][1]
            def mutate(f, p, mode=mode):
                if p == path and f.reads.count(path) == 5:
                    if mode == 'short': f.files[p] = f.files[p][:-1]
                    elif mode == 'long': f.files[p] += b'x'
                    else:
                        st=list(f.stats[p]); st[8] += 1; f.stats[p]=os.stat_result(st)
            fs.mutation = mutate
            with self.subTest(mode=mode): self.rejected(fs)

    def test_payload_exception_is_enum_only(self):
        fs = ExtractFS(); path = TEST_LIBRARIES[0][1]
        def mutate(f, p):
            if p == path and f.reads.count(path) == 5: raise IOError('SECRET password raw maps')
        fs.mutation = mutate
        diagnostic = self.rejected(fs)
        self.assertEqual(diagnostic['stage'], 'library_payload')
        self.assertNotIn('SECRET', json.dumps(diagnostic))

    def test_no_modern_guest_syntax_no_import_or_write_expansion(self):
        tree=ast.parse(check.GUEST)
        self.assertEqual([a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names], ['sys','posix'])
        for n in ast.walk(tree):
            self.assertNotIsInstance(n, (ast.With, ast.IfExp, ast.Set, ast.SetComp, ast.DictComp, ast.JoinedStr, ast.AnnAssign))
            if isinstance(n, ast.Try): self.assertFalse(n.handlers and n.finalbody)
            if isinstance(n, ast.ExceptHandler): self.assertIsNone(n.name)
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == 'open':
                self.assertEqual(ast.literal_eval(n.args[1]), 'rb')
        self.assertNotIn('.index(', check.GUEST)
        self.assertNotIn('.decode(', check.GUEST)
        # Core file identity, ELF and hashing algorithms reused unchanged.
        names={'identity','stamp','fingerprint','read','digits','hexnum','safe','exception_kind'}
        functions=lambda s:{n.name:ast.dump(n, include_attributes=False) for n in ast.parse(s).body if isinstance(n,ast.FunctionDef) and n.name in names}
        self.assertEqual(functions(check.GUEST),functions(check.identity.GUEST))


class HostTests(unittest.TestCase):
    def setUp(self):
        self.constants=patch.object(check, 'LIBRARIES', TEST_LIBRARIES)
        self.constants.start(); self.addCleanup(self.constants.stop)

    def test_corrupt_duplicate_missing_reordered_extra_or_wrong_library(self):
        mutations=(lambda r:r.pop(7),lambda r:r.insert(7,r[7]),
                   lambda r:r.__setitem__(7,r[7][:-1]+'f'),
                   lambda r:r.__setitem__(slice(7,9),[r[8],r[7]]),
                   lambda r:r.__setitem__(7,r[7].replace('libm','libgcc_s')),
                   lambda r:r.__setitem__(7,r[7].replace('\t0\t','\t00\t')),
                   lambda r:r.__setitem__(7,r[7]+'00'),lambda r:r.append('SECRET'),
                   lambda r:r.__setitem__(7,r[7].replace('0a','0A')),
                   lambda r:r.__setitem__(1,r[1].replace('/lib/','/tmp/')),
                   lambda r:r.__setitem__(0,r[0].replace('/zs1/','/zs2/')),
                   lambda r:r.__setitem__(1,r[1].replace('7f454c4601','7f454c4602')),
                   lambda r:r.__setitem__(1,r[1].replace(TEST_LIBRARIES[0][3],'0'*64)))
        for mutation in mutations:
            rows=records(); mutation(rows)
            with self.subTest(mutation=mutation),self.assertRaises(ValueError): check.validate_records(rows)

    def test_exit_unconfirmed_unknown_fields_and_diagnostic_strict(self):
        for key,value in (('console_logged_out',False),('read_only',False),('received_bytes',True),
                          ('raw_maps','SECRET'),('guest_python_version',[2,4,True])):
            bad=reply(); bad[key]=value
            with self.assertRaises(ValueError):check.checked_reply(bad)
        diagnostic=dict(stage='library_payload',check='payload_read',target_ordinal=-1,library_kind='libm',exception_kind='IOError')
        check.checked_guest_diagnostic(diagnostic)
        for key in diagnostic:
            bad=dict(diagnostic);bad[key]='SECRET'
            with self.assertRaises(ValueError): check.checked_guest_diagnostic(bad)

    def test_two_offline_gets_final_drift_no_publish_and_credentials_cleared(self):
        expected=check.identity.expected_offline(8,7)
        for changed in (expected,check.identity.expected_offline(10,9)):
            result={}; credentials=dict(system_user='mock',system_password='SECRET',db_password='DBSECRET')
            with patch.object(check,'source_fingerprints',return_value={}), \
                 patch.object(check.prior,'offline_state',side_effect=[expected,changed]) as get, \
                 patch.object(check.prior,'load_credentials',return_value=credentials), \
                 patch.object(check,'run_console',return_value=reply()) as console:
                if changed==expected:
                    self.assertEqual(check.inspect(result,{},Path('/unused'),8,7),PAYLOADS)
                else:
                    with self.assertRaises(ValueError):check.inspect(result,{},Path('/unused'),8,7)
                    self.assertNotIn('processes',result)
                self.assertEqual(get.call_count,2);self.assertEqual(console.call_count,1)
                self.assertEqual(credentials,{})
                self.assertNotIn('SECRET',json.dumps(result));self.assertNotIn('T274_HEX',json.dumps(result))

    def test_failed_console_still_final_get_without_partial(self):
        failed=reply();failed.pop('records');failed['error']='console_timeout';failed['console_logged_out']=False
        failed.pop('guest_python_version');failed['failure_stage']='probe'
        result={}
        with patch.object(check,'source_fingerprints',return_value={}), \
             patch.object(check.prior,'offline_state',return_value=check.identity.expected_offline(8,7)) as get, \
             patch.object(check.prior,'load_credentials',return_value={}), \
             patch.object(check,'run_console',return_value=failed):
            with self.assertRaises(ValueError):check.inspect(result,{},Path('/unused'),8,7)
        self.assertEqual(get.call_count,2);self.assertNotIn('processes',result)

    def test_source_drift_and_offline_mismatch_stop_before_auth(self):
        for mode in ('sources','offline'):
            with patch.object(check,'source_fingerprints',return_value={'changed':'sha'} if mode=='sources' else {}), \
                 patch.object(check.prior,'offline_state',return_value=check.identity.expected_offline(10,9)), \
                 patch.object(check.prior,'load_credentials') as auth,patch.object(check,'run_console') as console:
                with self.assertRaises(ValueError):check.inspect({}, {},Path('/unused'),8,7)
                auth.assert_not_called();console.assert_not_called()

    def test_publication_atomic_bundle_and_no_overwrite_symlink_or_partial(self):
        result=dict(status='bytes_verified',console_logged_out=True,identity_consistent=True)
        work = ROOT / 'var/t274-math-extract-work'
        work.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=work, prefix='publish-') as tmp:
            root=Path(tmp);(root/'var').mkdir()
            with patch.object(check,'ROOT',root):
                out=root/'var/t274-complete'
                report=check.publish(out,result,PAYLOADS)
                self.assertTrue(report['library_bytes_archived'])
                self.assertEqual(set(x.name for x in out.iterdir()),{'artifacts'})
                for kind,path,size,digest in TEST_LIBRARIES:
                    self.assertEqual((out/'artifacts'/Path(path).name).read_bytes(),PAYLOADS[kind])
                with self.assertRaises(ValueError):check.publish(out,result,PAYLOADS)
                link=root/'var/t274-link';link.symlink_to(out,target_is_directory=True)
                with self.assertRaises(ValueError):check.publish(link,result,PAYLOADS)
                with self.assertRaises(ValueError):check.publish(root/'var/arbitrary',result,PAYLOADS)
                with self.assertRaises(ValueError):check.publish(root/'var/t274-a/../t274-b',result,PAYLOADS)
                failure=root/'var/t274-failed'
                with patch.object(check.os,'fsync',side_effect=[None,OSError('SECRET write failure')]):
                    with self.assertRaises(OSError):check.publish(failure,result,PAYLOADS)
                self.assertFalse(failure.exists())
                bad=dict(PAYLOADS);bad['libm']=bad['libm'][:-1]
                with self.assertRaises(ValueError):check.publish(failure,result,bad)
                self.assertFalse(failure.exists())

    def test_cli_no_defaults_duplicates_arbitrary_paths_or_mixed_mode(self):
        base=['--exclusive-root-lease','--read-only','--gateway-pid','54500',
              '--loaded-source-commit',check.LOADED_COMMIT,'--source-commit','a'*40,'--source-digest','b'*64,
              '--setup-doc','/unused','--output','var/t274-test']
        for args in ([],base,base+['--expected-offline-epoch','8'],
                     base+['--expected-offline-epoch','8','--expected-close-epoch','5'],
                     base+['--expected-offline-epoch','08','--expected-close-epoch','7'],
                     ['--read-only','--read-only'],['--print-source-digest','--read-only'],
                     ['--path','/lib/libm-2.5.so'],['--pid','4894'],['--query','SELECT 1'],['--read']):
            with patch.object(check,'source_fingerprints') as sources,patch.object(check,'inspect') as inspect,contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(check.main(args),1);sources.assert_not_called();inspect.assert_not_called()

    def test_cli_success_and_failures_publish_no_partial_or_secret(self):
        work=ROOT/'var/t274-math-extract-work';work.mkdir(exist_ok=True)
        for mode in ('success','bad_payload','final_offline','logout','ssh'):
            with tempfile.TemporaryDirectory(dir=work,prefix='cli-') as tmp:
                root=Path(tmp);(root/'var').mkdir();output=root/'var/t274-cli'
                args=['--exclusive-root-lease','--read-only','--gateway-pid','54500',
                      '--loaded-source-commit',check.LOADED_COMMIT,'--source-commit','a'*40,
                      '--source-digest',check.prior.source_digest({}),
                      '--expected-offline-epoch','8','--expected-close-epoch','7',
                      '--setup-doc','/unused','--output',str(output)]
                response=reply();state=check.identity.expected_offline(8,7)
                if mode=='bad_payload':response['records'][7]=response['records'][7][:-1]+'f'
                if mode=='logout':response['console_logged_out']=False
                if mode=='ssh':
                    response.pop('records');response.pop('guest_python_version')
                    response.update(error='ssh_failed',failure_stage='transport',console_logged_in=False,console_logged_out=False)
                credentials=dict(system_user='SECRET',system_password='SECRET',db_password='DBSECRET')
                stdout=io.StringIO()
                with patch.object(check,'ROOT',root),patch.object(check,'source_fingerprints',return_value={}), \
                     patch.object(check.prior,'load_credentials',return_value=credentials), \
                     patch.object(check.prior,'offline_state',side_effect=[state,check.identity.expected_offline(10,9) if mode=='final_offline' else state]) as get, \
                     patch.object(check,'run_console',return_value=response) as console,contextlib.redirect_stdout(stdout):
                    code=check.main(args)
                self.assertEqual(code,0 if mode=='success' else 1)
                self.assertEqual(get.call_count,2);self.assertEqual(console.call_count,1);self.assertEqual(credentials,{})
                report_path=output/'artifacts/report.json' if mode=='success' else output/'report.json'
                report=json.loads(report_path.read_text())
                self.assertEqual(report['library_bytes_archived'],mode=='success')
                self.assertFalse(report['exact_target_fee_verified']);self.assertFalse(report['fpu_state_known'])
                self.assertFalse(report['library_functions_verified'])
                self.assertNotIn('SECRET',report_path.read_text()+stdout.getvalue())
                self.assertNotIn('T274_HEX',report_path.read_text())
                if mode!='success':
                    self.assertEqual([p.name for p in output.iterdir()],['report.json'])
                    self.assertNotIn('processes',report)

    def test_frozen_cli_gate_and_duplicate_epochs_stop_preflight(self):
        base=['--exclusive-root-lease','--read-only','--gateway-pid','54500',
              '--loaded-source-commit',check.LOADED_COMMIT,'--source-commit','a'*40,'--source-digest','b'*64,
              '--setup-doc','/unused','--output','var/t274-test','--expected-offline-epoch','8','--expected-close-epoch','7']
        variants=[]
        for key,wrong in (('--gateway-pid','1'),('--loaded-source-commit','a'*40),('--source-commit','short'),('--source-digest','x')):
            args=list(base);args[args.index(key)+1]=wrong;variants.append(args)
        variants.append(base+['--expected-close-epoch','7'])
        for args in variants:
            with patch.object(check,'source_fingerprints') as sources,patch.object(check,'inspect') as inspect,contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(check.main(args),1);sources.assert_not_called();inspect.assert_not_called()



class ConsoleTests(unittest.TestCase):
    def setUp(self):
        self.constants=patch.object(check,'LIBRARIES',TEST_LIBRARIES)
        self.constants.start();self.addCleanup(self.constants.stop)

    def remote(self, mode=None, body=None, code='0'):
        sock=FakeSocket(mode);sock.probe_body='\n'.join(records()) if body is None else body;sock.probe_code=code
        out=io.StringIO();credentials=dict(system_user='system-user',system_password='system-secret')
        with patch.object(socket,'socket',return_value=sock),contextlib.redirect_stdout(out): check.remote_main(credentials)
        self.assertEqual(credentials,{})
        value=check.checked_reply(json.loads(out.getvalue()))
        self.assertNotIn('system-secret',out.getvalue())
        return value,sock

    def test_single_login_exit_short_setup_exact_program(self):
        value,sock=self.remote()
        self.assertEqual(value['records'],records());self.assertEqual(sock.sent.count('exit'),1)
        self.assertEqual(ast.literal_eval(sock.program),check.GUEST)
        self.assertTrue(all(len((x+'\n').encode())<=192 for x in sock.sent))
        self.assertTrue(sock.closed);self.assertLess(value['received_bytes'],check.MAX_BYTES)

    def test_existing_shell_and_bad_marker_do_not_exit(self):
        for mode in ('existing','marker','echo'):
            value,sock=self.remote(mode)
            self.assertFalse(value['console_logged_out']);self.assertNotIn('exit',sock.sent)
            self.assertNotIn('records',value)
            if mode=='existing':self.assertEqual(sock.sent,[''])

    def test_logout_unknown_once_no_payload_and_known_failure_exits(self):
        value,sock=self.remote('logout');self.assertFalse(value['console_logged_out'])
        self.assertEqual(sock.sent.count('exit'),1);self.assertNotIn('records',value)
        body='T264_FAILURE\tlibrary_payload\tpayload_read\t-1\tlibm\tIOError'
        value,sock=self.remote(body=body,code='1')
        self.assertTrue(value['console_logged_out']);self.assertEqual(sock.sent.count('exit'),1)
        self.assertEqual(value['guest_diagnostic']['stage'],'library_payload')

    def test_remote_rejects_unknown_or_oversize_payload(self):
        for body in ('\n'.join(records())+'\nSECRET','SECRET'*400000,
                     'T264_FAILURE\tlibrary_payload\tpayload_read\t-1\tlibm\tSECRET'):
            value,sock=self.remote(body=body,code='1' if body.startswith('T264_FAILURE') else '0')
            self.assertNotIn('records',value);self.assertNotIn('SECRET',json.dumps(value))
            if len(body)>check.MAX_BYTES:self.assertNotIn('exit',sock.sent)

    def test_serialized_remote_all_dependencies_and_no_db_credentials(self):
        sock=FakeSocket();sock.probe_body='\n'.join(records());sock.probe_code='0'
        captured={}
        def transport(argv,**kwargs):
            captured.update(argv=argv,**kwargs);out=io.StringIO()
            with patch.object(socket,'socket',return_value=sock),contextlib.redirect_stdout(out):exec(kwargs['input'],{})
            return types.SimpleNamespace(returncode=0,stdout=out.getvalue())
        credentials=dict(system_user='system-user',system_password='system-secret',db_user='DBUSER',db_password='DBSECRET')
        with patch.object(subprocess,'run',side_effect=transport):value=check.run_console(credentials)
        self.assertTrue(value['console_logged_out']);self.assertIn('records',value)
        self.assertEqual(captured['timeout'],135)
        self.assertNotIn('DBUSER',captured['input']);self.assertNotIn('DBSECRET',captured['input'])
        self.assertNotIn('system-secret',str(captured['argv']))
        self.assertEqual(captured['argv'],['ssh','-o','BatchMode=yes','mini','python3','-B','-S','-'])


class FixedScopeTests(unittest.TestCase):
    def test_exact_archive_and_fixed_constants(self):
        check.validate_evidence()
        self.assertEqual(sum(x[2] for x in check.LIBRARIES),251436)
        self.assertEqual(len(check.LIBRARIES),2)
        for kind,path,size,digest in REAL_LIBRARIES:
            self.assertIn(repr(path),check.GUEST);self.assertIn(str(size),check.GUEST);self.assertIn(digest,check.GUEST)
        self.assertNotIn('4894',check.GUEST);self.assertNotIn('4895',check.GUEST)
        self.assertIn(" + shell + r'\\Z', 100)",check.pyinspect.getsource(check.remote_main))
        self.assertEqual(check.prior.TOTAL_TIMEOUT_SECONDS,180)
        self.assertEqual(check.MAX_BYTES,2097152)

    def test_changed_archive_rejected(self):
        with patch.object(check.prior,'no_symlink',return_value=types.SimpleNamespace(read_bytes=lambda:b'SECRET')):
            with self.assertRaises(ValueError):check.validate_evidence()

    def test_source_fingerprint_closure(self):
        sources=check.source_fingerprints()
        self.assertEqual(len(sources),16)
        self.assertTrue({'tools/extract_runtime_math_libraries.py','tests/unit/test_runtime_math_extract.py',
                         'docs/tasks/T274-runtime-math-extract.md',check.EVIDENCE,
                         'tools/check_runtime_math_identity.py','docs/tasks/T271-runtime-zone-binding.md',
                         'tools/check_created_character_save.py','tools/check_inventory_save.py',
                         'tools/check_creation_slot.py'}<=set(sources))
        self.assertEqual(sources[check.EVIDENCE],check.EVIDENCE_SHA)


if __name__=='__main__':unittest.main()
