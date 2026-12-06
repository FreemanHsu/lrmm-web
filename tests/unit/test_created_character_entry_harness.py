"""T193 bounded offline mocks; never Chrome, config, network, SQL, Git or cache."""
import copy
from datetime import datetime, timedelta, timezone
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import types
import unittest
from unittest.mock import patch

SOURCE=Path(__file__).resolve().parents[1]/'browser/test_created_character_entry_live.py'
def load():
    spec=importlib.util.spec_from_file_location('t193_test',SOURCE)
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod
p=load()
IDENTITY=dict(epoch=5,selection_id=7)
OLD=dict(p.selection.TARGET,stats=[1,2,3],status=0,status_time=0,pets=[])
OLD_HASH=p.digest(OLD)

def waiting():
    return dict(mode='standalone',phase='selecting',connected=True,ready=False,epoch=5,retry=0,
        world=None,latest=[],packet_counts={**{f'manager:{d}:{op}':1 for d in ('send','receive') for op in (0,2)},'manager:receive:7':1},
        transport=dict(manager_login_result=1,zone_connections=0),character_selection=dict(IDENTITY,status='waiting',
            characters=[copy.deepcopy(OLD),dict(p.NEW,stats=[1,2,3],status=0,status_time=0,pets=[])],creation_previous=None,creation_unavailable=False))

def offline(epoch=4,roles=None):
    s=waiting()
    s.update(epoch=epoch,phase='offline',connected=False,ready=False,character_selection=None)
    s['transport']['last_close']=dict(epoch=epoch-1,complete=True,roles=roles or ['login','manager'])
    return s

def online():
    s=waiting()
    s.update(phase='online',ready=True,character_selection=None,latest=[dict(slot=0,generation=0,cell=[10,20])])
    s['transport']['zone_connections']=1
    s['packet_counts'].update({'manager:send:6':1,'manager:receive:6':1,'zone:send:100':1,'zone:send:105':1})
    s['world']=dict(map='130',player=dict(name=p.NEW['name'],type=0,level=1,cell=[10,20],gold=0,budget=4,
        stats=[0]*14,color=8569,appearance=0,hp=1,max_hp=1,guild={'name':'NEVER_REPORT'}),
        pets={},pet_roster_revision=0,pets_snapshot_complete=True,skills_snapshot_complete=True,
        inventory=dict(pocket={},equipment={}),skills=[],skill_points=0,entities={'foreign':{'name':'NEVER_REPORT'}},
        initial_sections={'unknown':'NEVER_REPORT'})
    return s

def view():
    return dict(epoch=5,ready=True,revision=0,map='130',registered=True,cell=[10,20],motion=[dict(slot=0,generation=0)],
        sim=[dict(slot=0,generation=0)],pets={},skills=[],skill_points=0,gold=0,avatar_key='0:0:0:8569',
        avatar_supported=True,avatar_loaded=True,ground='ground.png',objects='objects.png',atlas='avatar.png',bag=[],equipment=[],
        pet_assets=[],pocket_icon_slots=[],item_icons_ready=True,skill_rows=[],bag_slots=80,pet_slots=20,gold_hud=True,own_hud=True,position_hud=True)

ASSETS={'/ground.png':'sha','/objects.png':'sha','/avatar.png':'sha'}

def preflight():
    now=datetime.now(timezone.utc)
    source={'gateway/client.py':'x','web/index.html':'x','tools/check_created_character_save.py':'x'}
    before=offline()
    state={k:before[k] for k in ('mode','phase','connected','ready','epoch','retry')}
    state['transport']={'last_close':before['transport']['last_close']}
    value=dict(tool='T190',status='stored_creation_observed',read_only=True,console_logged_out=True,inspection_stage='complete',
        creation_fields_match=True,creation_report_sha256=p.CREATION_SHA,exclusive_root_lease_attested=True,
        loaded_source_attested_by_root=True,game_actions=False,creation_authorized=False,uid=1,slot=1,
        observed_start_utc=(now-timedelta(seconds=30)).isoformat(),observed_end_utc=(now-timedelta(seconds=10)).isoformat(),
        source_sha256_start=source,source_sha256_end=source,source_digest=p.digest(source),offline_before=state,offline_after=state,
        counts={t[0]:int(t[0]=='u_hero') for t in p.creation.TABLES},hero_count_after=1,
        hero=dict(id_idx=1,hero_order=1,hero_type=0,avatar_head=8569,baselevel=1,str=6,dex=5,aim=5,luck=5,skill_point=0,serial=1,name_exact_match=True))
    return value,source,now,before

class Reply(io.BytesIO):
    status=200

class Opener:
    def __init__(self,current=None):
        self.current=current or waiting()
        self.calls=[]
    def open(self,req,timeout):
        self.calls.append(req)
        if isinstance(req,str):
            return Reply(b'{"token":"NEVER_REPORT"}')
        was_online=self.current.get('phase')=='online'
        self.current=offline(6,['login','manager','zone'] if was_online else ['login','manager'])
        return Reply(b'{}')

class HarnessTests(unittest.TestCase):
    def test_inert_import(self):
        with patch('socket.socket',side_effect=AssertionError),patch('urllib.request.build_opener',side_effect=AssertionError),patch('subprocess.check_output',side_effect=AssertionError),patch.object(Path,'read_bytes',side_effect=AssertionError):
            self.assertEqual(load().NEW['slot'],1)

    def test_optins_before_io(self):
        for args in ([],['--exclusive-root-lease'],['--print-source-digest','--exclusive-root-lease']):
            with self.subTest(args=args),patch.object(p,'hashes',side_effect=AssertionError),patch('sys.stderr',new_callable=io.StringIO),self.assertRaises(SystemExit):
                p.main(args)

    def test_offline_digest(self):
        with patch.object(p,'hashes',return_value={'x':'y'}),patch.object(p.selection,'commit',side_effect=AssertionError),patch('urllib.request.build_opener',side_effect=AssertionError),patch('sys.stdout',new_callable=io.StringIO) as output:
            self.assertEqual(p.main(['--print-source-digest']),0)
            self.assertEqual(output.getvalue().strip(),p.digest({'x':'y'}))

    def test_sources_and_head_drift(self):
        for source,head in (({'x':'z'},'a'),({'x':'y'},'b')):
            with patch.object(p,'hashes',return_value=source),patch.object(p.selection,'commit',return_value=head),self.assertRaises(AssertionError):
                p.unchanged({'x':'y'},'a')

    def test_exact_select_body(self):
        body=dict(IDENTITY,slot=1,name=p.NEW['name'])
        allowed=lambda b:p.permitted_request('POST',p.ORIGIN+'/api/characters/select',set(),'select',True,b,IDENTITY)
        self.assertTrue(allowed(body))
        for bad in (dict(body,slot=0),dict(body,slot=True),dict(body,name='unknown'),dict(body,epoch=True),dict(body,extra=1),dict(body,selection_id=8)):
            self.assertFalse(allowed(bad))

    def test_request_allowlist(self):
        allow=lambda method,url,stage='login',owned=False,body=None:p.permitted_request(method,url,{'/'},stage,owned,body,IDENTITY)
        self.assertTrue(allow('POST',p.ORIGIN+'/api/login',body={'select_character':True}))
        for suffix in ('/api/characters/create','/api/characters/templates','/api/move','/api/attack','/api/fault','/api/resync','/api/shop/open','/api/skill/self-heal'):
            self.assertFalse(allow('POST',p.ORIGIN+suffix,'select',True,{}))
        for url in ('https://127.0.0.1:18800/api/state','http://evil.test/api/state',p.ORIGIN+'/api/state?',p.ORIGIN+'/api/state#',p.ORIGIN+'/api/state?x=1'):
            self.assertFalse(allow('GET',url))
        self.assertFalse(allow('POST',p.ORIGIN+'/api/login','second_login',False,{'select_character':True}))

    def test_one_login_one_select_shared_close(self):
        b=p.Once()
        for path in ('/api/login','/api/characters/select','/api/characters/cancel'):
            b.claim(path)
            with self.assertRaises(AssertionError): b.claim(path)
        with self.assertRaises(AssertionError):b.claim('/api/logout')
        with self.assertRaises(AssertionError):b.claim('/api/characters/create')

    def test_pinned_creation(self):
        raw=b'{}'
        with patch.object(p.creation,'read_regular',return_value=raw),self.assertRaises(AssertionError):
            p.pinned_creation()

    def test_future_save_report(self):
        value,source,now,before=preflight()
        self.assertEqual(p.validate_save(value,source,now,before)['offline_epoch'],4)

    def test_entry66_stats_do_not_require_later_optional_bc(self):
        current = online()
        current['world']['player'].pop('hp')
        current['world']['player'].pop('max_hp')
        result = p.initial_snapshot(current, 5)
        self.assertEqual(result['player']['stats'], [0] * 14)
        self.assertNotIn('hp', result['player'])
        self.assertNotIn('max_hp', result['player'])

    def test_save_evidence_binds_backend_but_entry_separately_pins_presentation(self):
        value, source, now, before = preflight()
        current = dict(source, **{'web/index.html': 'new-verified-presentation'})
        self.assertEqual(p.validate_save(value, current, now, before)['offline_epoch'], 4)
        for key in ('gateway/client.py', 'tools/check_created_character_save.py'):
            with self.subTest(key=key), self.assertRaises(AssertionError):
                p.validate_save(value, dict(current, **{key: 'changed'}), now, before)

    def test_save_failures(self):
        value,source,now,before=preflight()
        changes=[lambda v:v.update(status='failed'),lambda v:v.update(console_logged_out=False),
            lambda v:v.update(slot=True),lambda v:v.update(creation_report_sha256='wrong'),
            lambda v:v.update(observed_start_utc=(now-timedelta(hours=1)).isoformat()),
            lambda v:v.update(observed_end_utc=(now+timedelta(seconds=1)).isoformat()),
            lambda v:v['hero'].update(name_exact_match=False),lambda v:v['hero'].update(avatar_head=0),
            lambda v:v['counts'].update(u_hero=True),lambda v:v['offline_after'].update(epoch=9),
            lambda v:v.update(source_sha256_end={'other':'wrong'}),lambda v:v.update(game_actions=True)]
        for change in changes:
            bad=copy.deepcopy(value);change(bad)
            with self.subTest(change=change),self.assertRaises((AssertionError,ValueError)):
                p.validate_save(bad,source,now,before)

    def test_exact_lobby_protects_old_row(self):
        self.assertEqual(p.lobby(waiting(),5,OLD_HASH),IDENTITY)
        for change in (lambda s:s['character_selection']['characters'][0].update(stats=[9]),
                       lambda s:s['character_selection']['characters'][1].update(name='foreign'),
                       lambda s:s.update(retry=1),lambda s:s['character_selection']['characters'].pop()):
            s=waiting();change(s)
            with self.assertRaises(AssertionError):p.lobby(s,5,OLD_HASH)

    def test_zero_complete_assets_and_redaction(self):
        row=p.initial_snapshot(online(),5)
        self.assertEqual(row['pets'],{})
        self.assertEqual(row['skills'],[])
        self.assertEqual(row['inventory'],{'pocket':{},'equipment':{}})
        self.assertNotIn('NEVER_REPORT',json.dumps(row))
        p.validate_view(row,view(),ASSETS)

    def test_nonzero_owned_pet_and_item(self):
        s=online();raw=bytearray(120);raw[0:4]=bytes([1,0,4,0])
        pet=dict(storage=1,slot=0,resource=4,name='own pet',generation=1,projection_revision=0,provenance='packet',stats_current=True,
            stats=[0]*14,origin=dict(storage=1,slot=0,record_hex=raw.hex(),raw_hash=p.hashlib.sha256(raw).hexdigest()))
        s['world'].update(pets={'1:0':pet},pet_roster_revision=1)
        s['world']['inventory']['pocket']['2']={k:0 for k in p.helper.ITEM_FIELDS}
        s['world']['inventory']['pocket']['2'].update(slot=2,item=44,count=1)
        self.assertEqual(p.initial_snapshot(s,5)['pets']['1:0']['resource'],4)

    def test_barrier_identity_retries(self):
        for change in (lambda s:s['world'].update(pets_snapshot_complete=False),lambda s:s['world'].update(skills_snapshot_complete=False),
                       lambda s:s['world']['player'].update(name='foreign'),lambda s:s.update(retry=1),lambda s:s.update(epoch=6)):
            s=online();change(s)
            with self.assertRaises(AssertionError):p.initial_snapshot(s,5)

    def test_packets_all_actions_rejected(self):
        p.audit_packets(online(),selected=True)
        for key in ('zone:send:114','zone:send:152','zone:send:166','manager:send:3','manager:send:4','manager:send:5','manager:receive:5'):
            s=online();s['packet_counts'][key]=1
            with self.assertRaises(AssertionError):p.audit_packets(s,selected=True)
        s=online();s['packet_counts']['manager:send:6']=2
        with self.assertRaises(AssertionError):p.audit_packets(s,selected=True)
        with self.assertRaises(AssertionError):p.audit_packets(online(),selected=False)

    def test_assets_map_hud_fail_closed(self):
        row=p.initial_snapshot(online(),5)
        for key,value in (('item_icons_ready',False),('avatar_supported',False),('avatar_loaded',False),('map','111'),('cell',[0,0]),('own_hud',False),('gold',1),('bag_slots',79),('avatar_key','demo')):
            bad=view();bad[key]=value
            with self.subTest(key=key),self.assertRaises(AssertionError):p.validate_view(row,bad,ASSETS)
        with self.assertRaises(AssertionError):p.validate_view(row,view(),{})

    def test_matching_current_fullclose(self):
        p.validate_closed(offline(6,['login','manager','zone']),5,['login','manager','zone'])
        for change in (lambda s:s.update(epoch=7),lambda s:s.update(retry=1),lambda s:s['transport']['last_close'].update(epoch=3),lambda s:s['transport']['last_close'].update(complete=False)):
            s=offline(6);change(s)
            with self.assertRaises(AssertionError):p.validate_closed(s,5)
        with self.assertRaises(AssertionError):p.validate_closed(offline(6),5,['login','manager','zone'])

    def test_cleanup_waiting_cancel_and_redacted(self):
        opener=Opener();posts=[]
        p.cleanup_owned(opener,lambda:opener.current,5,p.Once(),posts.append)
        self.assertEqual(posts,['/api/characters/cancel'])
        self.assertEqual(json.loads(opener.calls[-1].data),IDENTITY)
        self.assertNotIn('NEVER_REPORT',json.dumps(p.safe_state(waiting())))

    def test_cleanup_online_logout(self):
        opener=Opener(online());posts=[]
        p.cleanup_owned(opener,lambda:opener.current,5,p.Once(),posts.append)
        self.assertEqual(posts,['/api/logout'])

    def test_cleanup_changed_owner_no_requests(self):
        for change in ({'epoch':6},{'retry':1}):
            s=waiting();s.update(change);opener=Opener(s)
            with self.assertRaises(AssertionError):p.cleanup_owned(opener,lambda:opener.current,5,p.Once(),lambda _:None)
            self.assertEqual(opener.calls,[])

    def test_cleanup_change_during_token_no_post(self):
        opener=Opener();changed=waiting();changed['epoch']=6
        with self.assertRaises(AssertionError):
            p.cleanup_owned(opener,iter([waiting(),changed]).__next__,5,p.Once(),lambda _:None)
        self.assertEqual(len(opener.calls),1)

    def test_cleanup_close_consumed_no_resend(self):
        b=p.Once();b.claim('/api/logout');opener=Opener()
        with self.assertRaises(AssertionError):p.cleanup_owned(opener,lambda:opener.current,5,b,lambda _:None)
        self.assertEqual(opener.calls,[])

    def test_external_error_redacted(self):
        self.assertEqual(p.safe_error(RuntimeError('NEVER_REPORT')),{'type':'RuntimeError'})


class MainMockTests(unittest.TestCase):
    """Run actual main against purely in-memory HTTP/Chrome fixtures."""
    def run_main(self,mode):
        current=offline()
        paths=[]
        callbacks={}
        events=[]
        source={'web/maps/130/world.json':'x','web/maps/130/world-data.js':'x'}
        class Response(Reply):
            def __init__(self,url,data=b'{}'):
                super().__init__(data);self.url=url
            def geturl(self):return self.url
        class HTTP:
            def open(self,req,timeout):
                nonlocal current
                if isinstance(req,str):
                    if req.endswith('/api/state'):return Response(req,json.dumps(current).encode())
                    return Response(req,b'{"token":"NEVER_REPORT"}')
                paths.append(urlsplit_local(req.full_url))
                current=offline(6,['login','manager','zone'] if mode!='lobby_failure' else ['login','manager'])
                return Response(req.full_url)
        def dispatch(path,body):
            nonlocal current
            req=types.SimpleNamespace(method='POST',url=p.ORIGIN+path,post_data_json=body)
            class Route:
                request=req
                def continue_(self):
                    nonlocal current
                    paths.append(path)
                    if path=='/api/login':current=waiting()
                    elif path=='/api/characters/select':
                        current=online()
                        if mode=='lost_owner':current['epoch']=9
                    else:
                        counts=current['packet_counts']
                        current=offline(6,['login','manager','zone'])
                        current['packet_counts']=counts
                    callbacks['response'](Response(p.ORIGIN+path))
                def abort(self):events.append('aborted')
            callbacks['route'](Route())
        class Locator:
            def __init__(self,name):self.name=name
            def click(self):
                if self.name=='#character-login':dispatch('/api/login',{'select_character':True})
                elif self.name=='confirmButton':dispatch('/api/characters/select',dict(IDENTITY,slot=1,name=p.NEW['name']))
                elif self.name=='#live-disconnect':dispatch('/api/logout',{})
                events.append(self.name)
            def check(self):events.append('explicit_slot1')
            def screenshot(self,path):Path(path).write_bytes(b'mock crop, not real evidence')
        class Page:
            def set_default_timeout(self,_):pass
            def on(self,name,callback):callbacks[name]=callback
            def goto(self,url):
                callbacks['route'](types.SimpleNamespace(request=types.SimpleNamespace(method='GET',url=p.ORIGIN+'/api/events'),continue_=lambda:None,abort=lambda:None))
                callbacks['response'](Response(p.ORIGIN+'/api/events'))
            def wait_for_function(self,script,arg=None):
                if 'confirmButton.disabled' in script and mode=='lobby_failure':raise RuntimeError('NEVER_REPORT')
                if '已退出在线预览' in script:events.append('normal_disconnect_complete')
            def locator(self,name):return Locator(name)
            def evaluate_handle(self,script,field):return types.SimpleNamespace(as_element=lambda:Locator(field))
            def evaluate(self,script):
                if script==p.VIEW:
                    v=view()
                    if mode=='asset_failure':v['avatar_supported']=False
                    return v
                return True
            def expect_response(self,predicate):
                class Expect:
                    value=types.SimpleNamespace(status=200)
                    def __enter__(self):return self
                    def __exit__(self,*args):return False
                return Expect()
            def wait_for_timeout(self,ms):raise AssertionError('No polling expected')
        class Context:
            def route(self,pattern,callback):callbacks['route']=callback
            def route_web_socket(self,*args):pass
            def new_page(self):return Page()
        class Browser:
            version='MOCK ONLY'
            def new_context(self,**kwargs):return Context()
            def close(self):events.append('browser_close')
        runtime=types.SimpleNamespace(chromium=types.SimpleNamespace(launch=lambda **kw:Browser()),stop=lambda:None)
        playwright=types.ModuleType('playwright.sync_api')
        playwright.sync_playwright=lambda:types.SimpleNamespace(start=lambda:runtime)
        original_validate=p.validate_view
        def validate(row,value,assets):original_validate(row,value,ASSETS)
        with tempfile.TemporaryDirectory() as temp:
            out=Path(temp)/'output'
            args=['--exclusive-root-lease','--allow-first-entry-natural-initialization','--loaded-source-digest',p.digest(source),
                  '--save-preflight',str(p.ROOT/'var/mock-t190.json'),'--save-preflight-sha256',p.hashlib.sha256(b'{}').hexdigest(),'--output','var/mock-t193']
            with patch.object(p,'hashes',return_value=source),patch.object(p.selection,'commit',return_value='mockhead'),\
                 patch.object(p,'pinned_creation',return_value=OLD_HASH),patch.object(p.helper,'fresh_output',return_value=out),\
                 patch.object(p.creation,'read_regular',return_value=b'{}'),patch.object(p,'validate_save',return_value={}),\
                 patch.object(p.helper,'static_paths',return_value={'/'}),patch.object(p,'validate_view',side_effect=validate),\
                 patch('urllib.request.build_opener',return_value=HTTP()),patch.dict('sys.modules',{'playwright.sync_api':playwright}),\
                 patch('sys.stdout',new_callable=io.StringIO):
                code=p.main(args)
            report=json.loads((out/'report.json').read_text())
        return code,report,paths,events

    def test_main_success_single_round(self):
        code,report,paths,events=self.run_main('success')
        self.assertEqual(code,0)
        self.assertEqual(paths,['/api/login','/api/characters/select','/api/logout'])
        self.assertIn('normal_disconnect_complete',events)
        self.assertEqual(report['initial_public']['pets'],{})
        self.assertNotIn('NEVER_REPORT',json.dumps(report))

    def test_main_visual_failure_preserves_initial_then_logout(self):
        code,report,paths,_=self.run_main('asset_failure')
        self.assertEqual(code,1)
        self.assertEqual(paths,['/api/login','/api/characters/select','/api/logout'])
        self.assertIn('initial_public',report)
        self.assertTrue(report['first_entry_may_have_initialized'])
        self.assertTrue(report['ended_offline'])

    def test_main_lobby_failure_only_cancel(self):
        code,report,paths,_=self.run_main('lobby_failure')
        self.assertEqual(code,1)
        self.assertEqual(paths,['/api/login','/api/characters/cancel'])
        self.assertFalse(report['first_entry_may_have_initialized'])

    def test_main_lost_owner_no_cleanup_post(self):
        code,report,paths,_=self.run_main('lost_owner')
        self.assertEqual(code,1)
        self.assertEqual(paths,['/api/login','/api/characters/select'])
        self.assertTrue(report['root_action_required'])
        self.assertFalse(report['ended_offline'])


def urlsplit_local(url):
    return p.urlsplit(url).path

if __name__=='__main__':unittest.main()
