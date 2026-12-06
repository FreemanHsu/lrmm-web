"""T186 offline mocks only. No actual HTTP, Chrome, journal, SQL or process calls."""
import copy
from datetime import datetime, timedelta, timezone
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import types
import unittest
from unittest.mock import Mock, patch

SOURCE = Path(__file__).resolve().parents[1] / 'browser/test_character_creation_live.py'


def load():
    spec = importlib.util.spec_from_file_location('t186_offline', SOURCE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


probe = load()
IDENTITY = {'epoch': 17, 'selection_id': 5}
REQUEST = dict(IDENTITY, slot=1, type=0, head=8569, attributes=probe.ATTRIBUTES,
               name=probe.NEW['name'], request_id='00000000-0000-4000-8000-000000000001')
ORIGINAL = dict(probe.TARGET, stats=[101, 102, 103], status=0, status_time=0,
                pets=[{'slot': 0, 'resource': 1318}])


def waiting(prepared=False, created=False, relogin=False):
    counts = {f'manager:{d}:{op}': 1 for d in ('send','receive') for op in (0,2)}
    counts.update({'manager:receive:7':1, 'manager:receive:9':2})
    for d in ('send','receive'):
        counts[f'manager:{d}:3'] = int(prepared)
        counts[f'manager:{d}:5'] = int(created)
        counts[f'manager:{d}:2'] += int(created)
    rows = [copy.deepcopy(ORIGINAL)]
    if created or relogin:
        rows.append(dict(probe.NEW, stats=[1,2,3], status=0, status_time=0, pets=[]))
    lobby = dict(IDENTITY, status='waiting', characters=rows,
                 creation_previous=None, creation_unavailable=False)
    if prepared and not created:
        lobby['creation_templates'] = dict(status='ready', templates=copy.deepcopy(probe.prepare.TEMPLATES))
    if created:
        lobby['selection_id'] = 6
        lobby['creation_last_result'] = completed()
    return dict(mode='standalone', phase='selecting', connected=True, ready=False, epoch=17, retry=0,
                world=None, latest=[], packet_counts=counts, character_selection=lobby,
                transport=dict(manager_login_result=1, zone_connections=0))


def completed():
    return {**{k:REQUEST[k] for k in ('epoch','selection_id','request_id','slot','type','head','name')},
            'status':'created_unverified','listed':True,'sent':True,'phase':'completed','active':True}


def closed():
    state = waiting()
    state.update(epoch=18, phase='offline', connected=False, character_selection=None)
    state['transport']['last_close'] = dict(epoch=17, complete=True, roles=['login','manager'])
    return state


def preflight():
    # Archived sanitized schema fixture ONLY. Fresh dates are synthetic test input.
    value = json.loads((probe.ROOT / 'docs/evidence/t167-creation-slot-readonly-04.json').read_text())
    now = datetime(2030, 1, 1, tzinfo=timezone.utc)
    value['observed_start_utc'] = (now-timedelta(seconds=30)).isoformat()
    value['observed_end_utc'] = (now-timedelta(seconds=10)).isoformat()
    sources = {k:v for k,v in value['source_sha256_start'].items() if not k.startswith('docs/')}
    return value, sources, now


class Reply(io.BytesIO):
    status = 200


class FakeOpener:
    def __init__(self, initial=None):
        self.current = initial or waiting()
        self.calls = []

    def open(self, request, timeout):
        if type(request) is str:
            self.calls.append(('GET', request))
            return Reply(b'{"token":"DO_NOT_REPORT_SECRET"}')
        self.calls.append(('POST',request.full_url,json.loads(request.data)))
        self.current = closed()
        return Reply(b'{}')


class CreationLiveHarnessTests(unittest.TestCase):
    def test_import_inert(self):
        with patch('socket.socket', side_effect=AssertionError('No network')), \
             patch('urllib.request.build_opener', side_effect=AssertionError('No HTTP')), \
             patch('subprocess.check_output', side_effect=AssertionError('No process')), \
             patch.object(Path,'read_bytes',side_effect=AssertionError('No files')):
            self.assertEqual(load().NEW['slot'],1)

    def test_optins_required_before_io(self):
        for args in ([], ['--exclusive-root-lease'], ['--allow-single-test-character'],
                     ['--print-source-digest','--allow-single-test-character']):
            with self.subTest(args=args), patch.object(probe,'hashes',side_effect=AssertionError('No source reads')), \
                 patch('urllib.request.build_opener',side_effect=AssertionError('No HTTP')), \
                 patch('sys.stderr',new_callable=io.StringIO), self.assertRaises(SystemExit):
                probe.main(args)

    def test_digest_only_is_offline(self):
        with patch.object(probe,'hashes',return_value={'helper':'sha'}), \
             patch.object(probe.selection,'commit',side_effect=AssertionError('No git')), \
             patch.object(probe,'journal_absent',side_effect=AssertionError('No journal')), \
             patch('urllib.request.build_opener',side_effect=AssertionError('No HTTP')), \
             patch('sys.stdout',new_callable=io.StringIO) as stdout:
            self.assertEqual(probe.main(['--print-source-digest']),0)
            self.assertEqual(stdout.getvalue().strip(),probe.digest({'helper':'sha'}))

    def test_source_and_head_change_fail(self):
        for source, head in (({'x':'changed'},'head'),({'x':'sha'},'changed')):
            with patch.object(probe,'hashes',return_value=source), patch.object(probe.selection,'commit',return_value=head), self.assertRaises(AssertionError):
                probe.unchanged({'x':'sha'},'head')

    def test_fixed_body_and_uuid(self):
        self.assertTrue(probe.creation_body(REQUEST,IDENTITY))
        cases = [dict(REQUEST,slot=0),dict(REQUEST,type=True),dict(REQUEST,head=23017),dict(REQUEST,name='other'),
                 dict(REQUEST,epoch=True),dict(REQUEST,request_id='unsafe'),dict(REQUEST,extra=0),
                 dict(REQUEST,attributes=dict(probe.ATTRIBUTES,str=True)),dict(REQUEST,attributes=dict(probe.ATTRIBUTES,points=0))]
        for body in cases:
            self.assertFalse(probe.creation_body(body,IDENTITY))

    def test_exact_url_stage_and_no_selection_or_remote(self):
        allow = lambda method,url,stage,owned,body: probe.permitted_request(method,url,{'/','/index.html'},stage,owned,body,IDENTITY)
        self.assertTrue(allow('POST',probe.ORIGIN+'/api/characters/create','create',True,REQUEST))
        self.assertTrue(allow('POST',probe.ORIGIN+'/api/login','login_second',False,{'select_character':True}))
        self.assertTrue(allow('POST',probe.ORIGIN+'/api/characters/cancel','cancel_second',True,IDENTITY))
        for suffix in ('/api/characters/select','/api/fault','/api/login?old=1','/api/login?','/api/login#','/api/logout'):
            self.assertFalse(allow('POST',probe.ORIGIN+suffix,'create',True,REQUEST))
        for url in ('https://127.0.0.1:18800/api/state','http://localhost:18800/api/state','http://evil.example/api/state',probe.ORIGIN+'/api/state?epoch=16',probe.ORIGIN+'/api/state?'):
            self.assertFalse(allow('GET',url,'create',True,None))
        self.assertFalse(allow('POST',probe.ORIGIN+'/api/login','login_first',False,{}))
        self.assertFalse(allow('POST',probe.ORIGIN+'/api/characters/create','login_second',True,REQUEST))
        self.assertFalse(allow('GET',probe.ORIGIN+'/api/characters/create','create',True,None))

    def test_once_consumed_even_unknown_and_close_shared(self):
        budget = probe.Once()
        budget.claim(1,'/api/characters/create')
        with self.assertRaises(AssertionError):
            budget.claim(1,'/api/characters/create')
        with self.assertRaises(AssertionError):
            budget.claim(2,'/api/characters/create')
        budget.claim(1,'/api/characters/cancel')
        with self.assertRaises(AssertionError):
            budget.claim(1,'/api/logout')
        budget.claim(2,'/api/login')
        with self.assertRaises(AssertionError):
            budget.claim(2,'/api/login')

    def test_preflight_original_schema_passes_synthetic_fresh(self):
        value,source,now = preflight()
        result = probe.validate_preflight(value,source,now,4)
        self.assertEqual(result['offline_epoch'],4)
        self.assertIn('T167 has no retry field',result['current_retry_source'])
        self.assertEqual(set(result['counts']),{t[0] for t in probe.TABLES})

    def test_preflight_stale_future_epoch_source_and_schema_fail(self):
        value,source,now = preflight()
        mutations = [lambda x:x.update(observed_start_utc=(now-timedelta(minutes=16)).isoformat()),
            lambda x:x.update(observed_end_utc=(now+timedelta(seconds=1)).isoformat()),
            lambda x:x['offline_before'].update(epoch=3),lambda x:x['offline_after'].update(retry=0),
            lambda x:x['counts'].update(u_hero=1),lambda x:x['counts'].update(u_hero=False),
            lambda x:x.update(console_logged_out=False),lambda x:x['schema'][0].update(type='varchar'),
            lambda x:x['schema'].pop(),lambda x:x['base_tables'].pop(),lambda x:x.update(secret='MUST_NOT_RETAIN'),
            lambda x:x['source_sha256_end'].update(**{'gateway/client.py':'wrong'}),
            lambda x:x['queries'].append('SELECT secret;')]
        for mutate in mutations:
            bad = copy.deepcopy(value)
            mutate(bad)
            with self.subTest(mutate=mutate), self.assertRaises((AssertionError,ValueError)):
                probe.validate_preflight(bad,source,now,4)
        with self.assertRaises(AssertionError):
            probe.validate_preflight(value,{**source,'gateway/new.py':'new'},now,4)

    def test_preflight_archived_original_is_stale_now(self):
        value,source,now = preflight()
        value['observed_start_utc']='2026-12-06T21:23:00.546577+00:00'
        value['observed_end_utc']='2026-12-06T21:23:06.376595+00:00'
        with self.assertRaises(AssertionError):
            probe.validate_preflight(value,source,now,4)

    def test_lobby_old_full_row_and_new_exact(self):
        self.assertEqual(probe.validate_lobby(waiting(),17),IDENTITY)
        self.assertEqual(probe.validate_lobby(waiting(True),17,ORIGINAL,prepared=True),IDENTITY)
        self.assertEqual(probe.validate_lobby(waiting(True,True),17,ORIGINAL,prepared=True,created=True)['selection_id'],6)
        probe.validate_lobby(waiting(relogin=True),17,ORIGINAL,relogin=True)
        for change in (lambda s:s['character_selection']['characters'][0]['stats'].__setitem__(0,999),
                       lambda s:s['character_selection']['characters'][1].update(level=2),
                       lambda s:s.update(retry=1),lambda s:s['transport'].update(zone_connections=1)):
            current=waiting(True,True)
            change(current)
            with self.assertRaises(AssertionError):
                probe.validate_lobby(current,17,ORIGINAL,prepared=True,created=True)

    def test_template_actual_four_original_required(self):
        for mutation in (lambda v:v['templates'].pop(),lambda v:v['templates'][3].update(points=6),
                         lambda v:v['templates'][0].update(str=True)):
            current=waiting(True)
            mutation(current['character_selection']['creation_templates'])
            with self.assertRaises(AssertionError):
                probe.validate_lobby(current,17,ORIGINAL,prepared=True)

    def test_packet_strict_counts_no06_zone_no_second03(self):
        probe.audit_packets(waiting(True,True),prepared=True,created=True)
        for key,value in (('manager:send:5',2),('manager:receive:5',0),('manager:send:2',1),
                          ('manager:send:6',1),('manager:receive:6',1),('zone:receive:100',1),
                          ('manager:receive:7',0),('manager:receive:9',65),('manager:receive:None',1)):
            current=waiting(True,True)
            current['packet_counts'][key]=value
            with self.subTest(key=key),self.assertRaises(AssertionError):
                probe.audit_packets(current,prepared=True,created=True)
        with self.assertRaises(AssertionError):
            probe.audit_packets(waiting(True))

    def test_operation_not_saved_exact_identity_and_whitelist(self):
        self.assertEqual(probe.operation(completed(),REQUEST)['status'],'created_unverified')
        for change in ({'status':'saved'},{'listed':False},{'sent':False},{'request_id':'other'},
                       {'phase':'failed'},{'active':1},{'secret':'MUST_NOT_RETAIN'}):
            with self.subTest(change=change),self.assertRaises(AssertionError):
                probe.operation({**completed(),**change},REQUEST)

    def test_journal_exact_fixed_path_hash_and_no_write(self):
        raw=json.dumps(completed()).encode()
        with patch.object(probe,'read_regular',return_value=raw) as read:
            result=probe.verify_journal(REQUEST)
            read.assert_called_once_with(probe.JOURNAL,4096)
        self.assertEqual(result['sha256'],probe.hashlib.sha256(raw).hexdigest())
        with patch.object(probe,'read_regular',return_value=raw),self.assertRaises(AssertionError):
            probe.journal_absent()
        with patch.object(probe,'read_regular',return_value=None):
            probe.journal_absent()

    def test_regular_reader_only_temporary_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory).resolve()
            file=root/'record.json'
            file.write_bytes(b'{}')
            self.assertEqual(probe.read_regular(file,20),b'{}')
            with self.assertRaises(AssertionError):
                probe.read_regular(file,1)
            alias=root/'alias.json'
            alias.symlink_to(file)
            with self.assertRaises(OSError):
                probe.read_regular(alias,20)
            self.assertIsNone(probe.read_regular(root/'missing.json',20,missing=True))
        with self.assertRaises(AssertionError):
            json.loads('{"x":1,"x":2}',object_pairs_hook=probe.unique_pairs)

    def test_cleanup_prefers_identity_cancel_and_complete(self):
        opener=FakeOpener()
        recorded=[]
        close=probe.cleanup_owned(opener,lambda:opener.current,17,probe.Once(),1,recorded.append)
        self.assertTrue(close['complete'])
        self.assertEqual(opener.calls[-1],('POST',probe.ORIGIN+'/api/characters/cancel',IDENTITY))
        self.assertEqual(recorded,['/api/characters/cancel'])
        self.assertNotIn('DO_NOT_REPORT_SECRET',json.dumps(recorded))

    def test_cleanup_unknown_epoch_retry_or_replacement_no_post(self):
        for key,value in (('epoch',19),('retry',1)):
            opener=FakeOpener()
            opener.current[key]=value
            with self.assertRaises(AssertionError):
                probe.cleanup_owned(opener,lambda:opener.current,17,probe.Once(),1,Mock())
            self.assertEqual(opener.calls,[])
        opener=FakeOpener()
        changed=waiting()
        changed['character_selection']['selection_id']=6
        states=iter([waiting(),changed])
        with self.assertRaises(AssertionError):
            probe.cleanup_owned(opener,lambda:next(states),17,probe.Once(),1,Mock())
        self.assertEqual(len(opener.calls),1)  # token GET only, never post into replacement.

    def test_cleanup_uncertain_close_never_resends(self):
        opener=FakeOpener()
        budget=probe.Once()
        budget.claim(1,'/api/characters/cancel')
        with self.assertRaises(AssertionError):
            probe.cleanup_owned(opener,lambda:opener.current,17,budget,1,Mock())
        self.assertEqual(opener.calls,[])

    def test_cleanup_offline_requires_matching_complete_close(self):
        opener=FakeOpener(closed())
        self.assertTrue(probe.cleanup_owned(opener,lambda:opener.current,17,probe.Once(),1,Mock())['complete'])
        self.assertEqual(opener.calls,[])
        for mutation in ({'complete':False},{'epoch':18},{'roles':['login','manager','zone']}):
            current=closed()
            current['transport']['last_close'].update(mutation)
            with self.assertRaises(AssertionError):
                probe.validate_closed(current,17)

    def test_cleanup_fallback_logout_only_owned_without_lobby(self):
        current=waiting()
        current['character_selection']=None
        opener=FakeOpener(current)
        probe.cleanup_owned(opener,lambda:opener.current,17,probe.Once(),1,Mock())
        self.assertEqual(opener.calls[-1],('POST',probe.ORIGIN+'/api/logout',{}))

    def test_public_report_drops_other_names_raw_packets_and_secrets(self):
        current=waiting()
        current.update(token='SECRET',raw02='SECRET',config='SECRET')
        current['transport']['ticket']='SECRET'
        current['character_selection']['characters'].append(dict(probe.NEW,name='SECRET'))
        result=json.dumps(probe.safe_state(current))
        self.assertNotIn('SECRET',result)
        self.assertNotIn('pets',result)
        self.assertEqual(probe.safe_error(RuntimeError('SECRET')),{'type':'RuntimeError'})


    def test_main_offline_mock_success_and_failure_never_second_login(self):
        for outcome in ('success', 'unconfirmed', 'tool_exception', 'lost_ownership'):
            with self.subTest(outcome=outcome), tempfile.TemporaryDirectory() as directory:
                out = Path(directory).resolve() / 'result'
                sim = BrowserSimulation(outcome)
                sources = {'synthetic-source':'offline'}
                with patch.object(probe,'hashes',return_value=sources), \
                     patch.object(probe.selection,'commit',return_value='offline-head'), \
                     patch.object(probe.helper,'fresh_output',return_value=out), \
                     patch.object(probe.helper,'static_paths',return_value={'/'}), \
                     patch.object(probe,'read_regular',return_value=b'{}'), \
                     patch.object(probe,'journal_absent'), \
                     patch.object(probe,'verify_journal',return_value={'sha256':'offline','record':completed()}), \
                     patch.object(probe,'validate_preflight',return_value={'synthetic':True}), \
                     patch('urllib.request.build_opener',return_value=sim), \
                     patch.dict('sys.modules',{'playwright.sync_api':types.SimpleNamespace(sync_playwright=lambda:sim)}), \
                     patch('sys.stdout',new_callable=io.StringIO):
                    result = probe.main(['--exclusive-root-lease','--allow-single-test-character',
                        '--loaded-source-digest',probe.digest(sources),'--slot-preflight',str(probe.ROOT/'var/fake-preflight.json'),
                        '--output',str(out)])
                report=json.loads((out/'report.json').read_text())
                self.assertEqual(result,0 if outcome=='success' else 1,report)
                self.assertEqual(sim.posts.count('/api/characters/create'),1)
                self.assertEqual(sim.posts.count('/api/login'),2 if outcome=='success' else 1)
                self.assertNotIn('/api/characters/select',sim.posts)
                self.assertNotIn('SECRET',json.dumps(report))
                if outcome=='success':
                    self.assertTrue(report['relogin_listed'])
                    self.assertTrue(report['creation_http']['old_context_409_expected'])
                    self.assertEqual(len(report['closes']),2)
                    self.assertEqual(sim.disconnect_finished_waits,2)
                    self.assertTrue(sim.second_login_after_disconnect)
                elif outcome=='lost_ownership':
                    self.assertTrue(report['root_action_required'])
                    self.assertEqual(sim.posts.count('/api/characters/cancel'),0)
                else:
                    self.assertTrue(report['ended_offline'])
                    self.assertEqual(sim.posts.count('/api/characters/cancel'),1)


class BrowserSimulation:
    """Full main orchestration through synchronous fakes; zero browser/network."""
    version='offline-fake'
    def __init__(self,outcome):
        self.outcome=outcome
        self.current=closed()
        self.current['epoch']=16
        self.posts=[]
        self.handlers={}
        self.last_status=200
        self.chromium=self
        self.disconnect_finished_waits=0
        self.second_login_after_disconnect=False
    def start(self): return self
    def stop(self): pass
    def launch(self,**kwargs): return self
    def new_context(self,**kwargs): return self
    def route(self,pattern,guard): self.guard=guard
    def route_web_socket(self,*args): pass
    def new_page(self): return self
    def set_default_timeout(self,*args): pass
    def new_cdp_session(self,*args): return self
    def send(self,*args): pass
    def on(self,name,handler): self.handlers[name]=handler
    def goto(self,*args): pass
    def wait_for_function(self,*args,**kwargs):
        if args and '已退出在线预览并释放独立游戏会话' in args[0]:
            self.disconnect_finished_waits+=1
    def wait_for_timeout(self,*args): pass
    def evaluate(self,*args): return True
    def close(self): pass
    def locator(self,name): return FakeLocator(self,name)
    def expect_response(self,*args,**kwargs): return FakeExpected(self)
    def emit_response(self,path,status=200):
        self.last_status=status
        self.handlers['response'](types.SimpleNamespace(url=probe.ORIGIN+path,status=status))
    def dispatch(self,path,body):
        request=types.SimpleNamespace(method='POST',url=probe.ORIGIN+path,post_data_json=body)
        self.guard(types.SimpleNamespace(request=request,continue_=lambda:self.deliver(path,body),abort=lambda:None))
    def deliver(self,path,body):
        self.posts.append(path)
        epoch=self.current['epoch']
        if path=='/api/login':
            second=self.posts.count(path)==2
            if second:
                self.second_login_after_disconnect=self.disconnect_finished_waits==1
                if not self.second_login_after_disconnect:
                    raise AssertionError('Second login raced unfinished disconnectOnline')
            self.current=waiting(relogin=second)
            self.current['epoch']=epoch+1
            self.current['character_selection']['epoch']=epoch+1
            if second: self.current['character_selection']['selection_id']=7
            self.emit_response(path)
            self.emit_response('/api/events')
        elif path.endswith('/templates'):
            self.current=waiting(True)
            self.emit_response(path)
        elif path.endswith('/create'):
            if self.outcome=='tool_exception':
                raise RuntimeError('SECRET')
            if self.outcome=='lost_ownership':
                self.current['epoch']+=10
            elif self.outcome=='unconfirmed':
                self.current['character_selection']['creation_operation']={'status':'unconfirmed'}
            else:
                self.current=waiting(True,True)
                event={'type':'character_selection','epoch':17,'selection':self.current['character_selection']}
                self.handlers['Network.eventSourceMessageReceived']({'data':json.dumps(event)})
            self.emit_response(path,409)
        elif path.endswith('/cancel') or path.endswith('/logout'):
            prior=copy.deepcopy(self.current)
            self.current=closed()
            self.current['epoch']=epoch+1
            self.current['transport']['last_close']['epoch']=epoch
            self.current['packet_counts']=prior['packet_counts']
            self.emit_response(path)
    def open(self,request,timeout):
        if type(request) is str:
            if request.endswith('/api/config'): return Reply(b'{"token":"SECRET"}')
            result=Reply(json.dumps(self.current).encode())
            result.geturl=lambda:probe.ORIGIN+'/api/state'
            return result
        self.deliver(request.full_url.removeprefix(probe.ORIGIN),json.loads(request.data))
        return Reply(b'{}')


class FakeExpected:
    def __init__(self,sim): self.sim=sim
    def __enter__(self): return self
    def __exit__(self,*args): pass
    @property
    def value(self): return types.SimpleNamespace(status=self.sim.last_status)


class FakeLocator:
    def __init__(self,sim,name): self.sim,self.name=sim,name
    def locator(self,name): return FakeLocator(self.sim,name)
    def get_by_role(self,role,name,**kwargs): return FakeLocator(self.sim,name)
    def get_by_label(self,name,**kwargs): return FakeLocator(self.sim,name)
    def check(self): pass
    def select_option(self,*args): pass
    def fill(self,*args): pass
    def screenshot(self,path): Path(path).write_bytes(b'offline fake screenshot, not image evidence')
    def click(self):
        identity={k:self.sim.current['character_selection'][k] for k in ('epoch','selection_id')} if self.sim.current.get('character_selection') else None
        if self.name=='#character-login': self.sim.dispatch('/api/login',{'select_character':True})
        elif self.name=='准备创建角色': self.sim.dispatch('/api/characters/templates',identity)
        elif self.name=='提交创建请求': self.sim.dispatch('/api/characters/create',copy.deepcopy(REQUEST))
        elif self.name=='取消选角': self.sim.dispatch('/api/characters/cancel',identity)


if __name__ == '__main__':
    unittest.main()
