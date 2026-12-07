"""T356 synthetic-only parser/guest/transport/CLI tests; no real sockets or reads."""
import contextlib
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tools'))
import check_summon_locale as driver


def records(mode='korea'):
    return [f'T356_ROW\t{pid}\t{driver.ZONE_SHA}\t/root/mm2/server/zs{i+1}\t'+ 'a'*64+'\t'+mode for i,pid in enumerate(driver.ZONE_PIDS)]


class ParserTests(unittest.TestCase):
    def test_explicit_enum_only_and_missing_never_defaults(self):
        for mode in ('korea','china','japan'):
            for row in (f'LOCALE_MODE {mode}',f'LOCALE_MODE = {mode}\r\n',f' LOCALE_MODE\t{mode} # note'):
                self.assertEqual(driver.parse_mode('OTHER SECRET\n'+row),mode)
        for text in ('','# LOCALE_MODE china\nOTHER SECRET','//LOCALE_MODE japan',';LOCALE_MODE korea'):
            self.assertEqual(driver.parse_mode(text),'unknown')
        self.assertIsNone(driver.parse_records(records('unknown'))[0]['rule_level_delta'])
        self.assertEqual(driver.parse_records(records('china'))[0]['rule_level_delta'],5)

    def test_ambiguous_duplicate_and_unrecognized_values_fail_without_echo(self):
        for text in ('LOCALE_MODE china\nLOCALE_MODE china','LOCALE_MODE=SECRET','LOCALE_MODE korea EXTRA',
                     'xLOCALE_MODE korea','LOCALE_MODE: korea','LOCALE_MODE "korea"','LOCALE_MODE 1',
                     '\x00','x'*65537,None):
            with self.subTest(text=str(text)[:30]),self.assertRaises(ValueError) as caught:
                driver.parse_mode(text)
            self.assertNotIn('SECRET',str(caught.exception))

    def test_records_are_fixed_exact_order_image_and_nonsecret_path(self):
        self.assertEqual([r['pid'] for r in driver.parse_records(records())],[4894,4895])
        base=records()
        cases=[base[:1],base*2,list(reversed(base)),[base[0],base[0]]]
        for old,new in [('4894','4896'),(driver.ZONE_SHA,'0'*64),('/root/mm2/server/zs1','/root/SECRET'),('korea','SECRET'),('zs1','../zs1')]:
            cases.append([base[0].replace(old,new),base[1]])
        for value in cases:
            with self.assertRaises(ValueError) as caught:driver.parse_records(value)
            self.assertNotIn('SECRET',str(caught.exception))


class Guest:
    def __init__(self,mode='LOCALE_MODE korea\nDB_PASSWORD SECRET\n',bad_image=False,symlink=False,drift=False,missing=False):
        self.config=mode;self.bad_image=bad_image;self.symlink=symlink;self.drift=drift;self.missing=missing
        self.calls=[];self.sha_count={};self.out=io.StringIO()
    def stat(self,path):
        self.calls.append(('stat',path))
        config=path.endswith('zs.cfg')
        if config and self.missing:raise OSError('SECRET missing')
        return SimpleNamespace(st_dev=1,st_ino=2,st_size=len(self.config) if config else 4096,st_mtime=3,st_ctime=3,st_mode=0o120000 if config and self.symlink else 0o100000)
    def lstat(self,path):return self.stat(path)
    def readlink(self,path):
        self.calls.append(('readlink',path));return '/root/mm2/server/zs'+('1' if '4894' in path else '2')
    def popen(self,cmd,mode):
        self.calls.append(('popen',cmd));path=cmd.split()[1];self.sha_count[path]=self.sha_count.get(path,0)+1
        digest=('b'*64 if self.bad_image else driver.ZONE_SHA) if path.endswith('exe') else ('b'*64 if self.drift and self.sha_count[path]>1 else 'a'*64)
        return io.StringIO(digest+'  '+path+'\n')
    def open(self,path,mode):
        self.calls.append(('open',path,mode));return io.StringIO(self.config)
    def execute(self):
        actual=__import__
        fake_signal=SimpleNamespace(SIGALRM=1,signal=lambda *a:None,alarm=lambda *a:None)
        fake_resource=SimpleNamespace(RLIMIT_CORE=1,RLIMIT_CPU=2,RLIMIT_FSIZE=3,setrlimit=lambda *a:None)
        def importing(name,*args):
            return {'posix':self,'sys':SimpleNamespace(stdout=self.out),'signal':fake_signal,'resource':fake_resource}.get(name) or actual(name,*args)
        import builtins
        scope={'__builtins__':{**vars(builtins),'__import__':importing,'open':self.open}}
        exec(driver.build_guest(),scope)
        return self.out.getvalue().splitlines()


class GuestTests(unittest.TestCase):
    def test_guest_hashes_fixed_images_before_cwd_and_reads_only_bounded_config(self):
        guest=Guest();lines=guest.execute();self.assertEqual(lines[0],'T356_RESULT')
        self.assertEqual(driver.parse_records(lines[1:])[0]['locale_mode'],'korea')
        self.assertNotIn('SECRET','\n'.join(lines))
        self.assertEqual([c for c in guest.calls if c[0]=='open'],[('open','/proc/4894/cwd/zs.cfg','rb'),('open','/proc/4895/cwd/zs.cfg','rb')])
        for pid in driver.ZONE_PIDS:
            first=guest.calls.index(('popen',f'sha256sum /proc/{pid}/exe 2>/dev/null'))
            self.assertLess(first,guest.calls.index(('readlink',f'/proc/{pid}/cwd')))
        self.assertNotIn('system.dat',driver.build_guest());self.assertNotIn('/cmdline',driver.build_guest());self.assertNotIn('/environ',driver.build_guest())

    def test_image_mismatch_never_reads_cwd_or_config(self):
        guest=Guest(bad_image=True);self.assertEqual(guest.execute(),['T356_RESULT','T356_FAIL\timage'])
        self.assertFalse(any(c[0] in ('readlink','open') for c in guest.calls))

    def test_guest_ambiguity_limits_symlink_missing_and_drift_fail_without_partial_rows(self):
        for guest in (Guest(mode='LOCALE_MODE SECRET'),Guest(mode='LOCALE_MODE korea\nLOCALE_MODE china'),Guest(mode='x'*65537),Guest(symlink=True),Guest(drift=True),Guest(missing=True)):
            output=guest.execute();self.assertEqual(output,['T356_RESULT','T356_FAIL\tconfiguration']);self.assertNotIn('SECRET','\n'.join(output))
        guest=Guest(mode='OTHER SECRET');self.assertEqual(driver.parse_records(guest.execute()[1:])[0]['locale_mode'],'unknown')


class Socket:
    def __init__(self,fail_logout=False,existing=False):
        self.queue=[];self.sent=[];self.closed=False;self.fail_logout=fail_logout;self.existing=existing;self.logins=0
    def settimeout(self,*a):pass
    def connect(self,path):self.path=path
    def sendall(self,data):
        value=data.decode().rstrip('\n');self.sent.append(value);shell='[root@test ~]# '
        if value=='':reply=shell if self.existing else 'host login: '
        elif value=='root':reply='Password: '
        elif value=='SECRET':reply=shell
        elif value.startswith('command -v '):reply='T356_CAP:0\r\n'+shell
        elif 'T356_SETUP:' in value:reply=re.search(r'T356_SETUP:[0-9]+',value)[0]+'\r\n'+shell
        elif value.startswith('printf '):reply='T356_BEGIN\r\n'+shell
        elif value.startswith('python '):reply='T356_RESULT\r\n'+'\r\n'.join(records())+'\r\nT356_DONE:0\r\n'+shell
        elif value=='exit':reply='' if self.fail_logout else 'host login: '
        else:raise AssertionError('Unexpected synthetic command')
        self.queue.append(reply.encode())
    def recv(self,size):return self.queue.pop(0) if self.queue else b''
    def close(self):self.closed=True


class TransportTests(unittest.TestCase):
    def remote(self,socket):
        payload={'system_user':'root','system_password':'SECRET'}
        with patch('socket.socket',return_value=socket),patch.object(driver,'GUEST',driver.build_guest(),create=True),contextlib.redirect_stdout(io.StringIO()) as out:
            driver.remote_main(payload)
        self.assertEqual(payload,{});self.assertTrue(socket.closed);self.assertNotIn('SECRET',out.getvalue())
        return json.loads(out.getvalue())
    def test_owned_console_short_commands_fixed_guest_and_logout(self):
        sock=Socket();result=self.remote(sock);self.assertTrue(result['console_logged_out']);self.assertTrue(result['read_dispatched'])
        self.assertEqual(driver.parse_records(result['records'])[0]['locale_mode'],'korea')
        self.assertTrue(all(len(v.encode())+1<=192 for v in sock.sent));self.assertEqual(sock.sent[-1],'exit')
        self.assertEqual(sock.path,'/Users/jun/lrmm-1707/console.sock')
    def test_existing_console_refused_and_logout_failure_is_not_success(self):
        sock=Socket(existing=True);result=self.remote(sock);self.assertFalse(result['console_logged_out']);self.assertNotIn('exit',sock.sent);self.assertFalse(result['read_dispatched'])
        result=self.remote(Socket(fail_logout=True));self.assertFalse(result['console_logged_out']);self.assertIn('error',result)
    def test_ssh_only_stdin_credentials_and_safe_output(self):
        metadata=self.remote(Socket());credentials={'system_user':'root','system_password':'SECRET','db_password':'UNUSED_SECRET'}
        with patch.object(driver.subprocess,'run',return_value=SimpleNamespace(returncode=0,stdout=json.dumps(metadata))) as run:
            value=driver.run_console(credentials)
        self.assertEqual(value['observations'][0]['locale_mode'],'korea');self.assertNotIn('SECRET',json.dumps(value))
        self.assertNotIn('SECRET',str(run.call_args.args));self.assertIn('SECRET',run.call_args.kwargs['input']);self.assertNotIn('UNUSED_SECRET',run.call_args.kwargs['input'])
        compile(run.call_args.kwargs['input'],'<synthetic remote>','exec')
    def test_guest_failure_preserves_logout_without_raw_configuration(self):
        metadata=self.remote(Socket());metadata['records']=['T356_FAIL\tconfiguration']
        with patch.object(driver.subprocess,'run',return_value=SimpleNamespace(returncode=0,stdout=json.dumps(metadata))):value=driver.run_console({'system_user':'root','system_password':'SECRET'})
        self.assertTrue(value['console_logged_out']);self.assertEqual(value['guest_failure_stage'],'configuration');self.assertNotIn('observations',value)
    def test_malformed_output_and_credentials_never_echo_secrets(self):
        for password in ('','SECRET\ncommand',None):
            with patch.object(driver.subprocess,'run') as run,self.assertRaises(ValueError):driver.run_console({'system_user':'root','system_password':password})
            run.assert_not_called()
        with patch.object(driver.subprocess,'run',return_value=SimpleNamespace(returncode=1,stdout='SECRET',stderr='SECRET')),self.assertRaises(ValueError) as caught:
            driver.run_console({'system_user':'root','system_password':'SECRET'})
        self.assertNotIn('SECRET',str(caught.exception))


class DriverTests(unittest.TestCase):
    def setUp(self):
        self.sources={'synthetic':'a'*64};self.credentials={'system_user':'root','system_password':'SECRET'}
        self.result={};self.args=SimpleNamespace(setup_doc=Path('unused'))
        self.stack=contextlib.ExitStack();self.addCleanup(self.stack.close)
        self.hashes=self.stack.enter_context(patch.object(driver,'source_fingerprints',return_value=self.sources))
        self.state=self.stack.enter_context(patch.object(driver,'offline_state',return_value=driver.expected_offline()))
        self.load=self.stack.enter_context(patch.object(driver.prior,'load_credentials',return_value=self.credentials))
        self.console=self.stack.enter_context(patch.object(driver,'run_console',return_value={'console_logged_in':True,'console_logged_out':True,'read_dispatched':True,'observations':driver.parse_records(records())}))
        self.stack.enter_context(patch.object(driver.prior,'no_symlink',side_effect=lambda p:p))
    def test_fresh_offline_no_close_supported_and_credentials_cleared(self):
        driver.run(self.result,self.args,self.sources)
        self.assertEqual(self.result['status'],'configuration_observed');self.assertEqual(self.credentials,{})
        self.assertEqual(self.state.call_count,2);self.console.assert_called_once();self.assertNotIn('SECRET',json.dumps(self.result))
    def test_offline_mismatch_never_reads_credentials_or_console(self):
        for key,value in [('epoch',35),('epoch',True),('retry',1),('ready',True),('connected',True),('world',{}),('phase','online'),('transport',{}),('transport',{'last_close':{'complete':True}})]:
            self.state.return_value={**driver.expected_offline(),key:value}
            with self.assertRaises(ValueError):driver.run({},self.args,self.sources)
        self.load.assert_not_called();self.console.assert_not_called()
    def test_source_drift_and_post_read_state_change_never_publish_observation(self):
        for index in range(5):
            self.hashes.side_effect=[self.sources]*index+[{}]*10;result={}
            with self.assertRaises(ValueError):driver.run(result,self.args,self.sources)
            self.assertNotIn('observations',result)
        self.hashes.side_effect=None;self.state.side_effect=[driver.expected_offline(),{**driver.expected_offline(),'epoch':35}]
        with self.assertRaises(ValueError):driver.run({},self.args,self.sources)
    def test_transport_timeout_no_retry_no_exception_text(self):
        self.console.side_effect=subprocess.TimeoutExpired('SECRET',75)
        with self.assertRaises(subprocess.TimeoutExpired):driver.run(self.result,self.args,self.sources)
        self.console.assert_called_once();self.assertEqual(self.credentials,{});self.assertNotIn('SECRET',json.dumps(self.result));self.assertEqual(self.state.call_count,2)
    def test_cli_missing_arbitrary_and_mixed_options_refused_offline(self):
        for argv in ([],['--pid','4894'],['--query','SECRET'],['--print-source-digest','--read-only'],['--print-source-digest','--print-source-digest']):
            with contextlib.redirect_stdout(io.StringIO()) as out,contextlib.redirect_stderr(io.StringIO()) as err:self.assertEqual(driver.main(argv),1)
            self.assertNotIn('SECRET',out.getvalue()+err.getvalue())
        self.load.assert_not_called();self.console.assert_not_called();self.state.assert_not_called()
    def test_digest_mode_never_reads_runtime(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:self.assertEqual(driver.main(['--print-source-digest']),0)
        self.assertEqual(out.getvalue().strip(),driver.prior.source_digest(self.sources));self.load.assert_not_called();self.state.assert_not_called();self.console.assert_not_called()
    def test_stale_gateway_loaded_commit_or_digest_refused_before_runtime(self):
        base=['--exclusive-root-lease','--read-only','--gateway-pid','43715','--loaded-source-commit','60693f5','--source-commit','abcdef1','--source-digest',driver.prior.source_digest(self.sources),'--setup-doc','unused','--output',str(driver.ROOT/'var/t356-unwritten-unit.json')]
        for flag,value in [('--gateway-pid','43716'),('--loaded-source-commit','abcdef1'),('--source-digest','0'*64)]:
            args=list(base);args[args.index(flag)+1]=value
            with contextlib.redirect_stdout(io.StringIO()):self.assertEqual(driver.main(args),1)
        self.load.assert_not_called();self.state.assert_not_called();self.console.assert_not_called()
    def test_cli_report_suppresses_transport_exception(self):
        with tempfile.TemporaryDirectory() as tmp:
            output=Path(tmp)/'report.json'
            args=['--exclusive-root-lease','--read-only','--gateway-pid','43715','--loaded-source-commit','60693f5','--source-commit','abcdef1','--source-digest',driver.prior.source_digest(self.sources),'--setup-doc','unused','--output',str(output)]
            self.console.side_effect=RuntimeError('SECRET transport')
            with patch.object(driver.prior,'validate_output',return_value=output),contextlib.redirect_stdout(io.StringIO()) as out:self.assertEqual(driver.main(args),1)
            report=json.loads(output.read_text());self.assertEqual(report['status'],'failed');self.assertNotIn('observations',report);self.assertNotIn('SECRET',output.read_text()+out.getvalue())


if __name__=='__main__':unittest.main()
