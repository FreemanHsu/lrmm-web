"""T212 offline mocks only; no real HTTP, Chrome, SQL, configuration or Git."""
import base64
import copy
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import types
import unittest
from unittest.mock import patch

SOURCE=Path(__file__).resolve().parents[1]/'browser/test_created_character_reentry_live.py'
def load(path=SOURCE,name='t212_test'):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
p=load()
fixtures=load(Path(__file__).with_name('test_created_character_entry_harness.py'),'t212_fixtures')
IDENTITY,OLD_HASH,ASSETS=fixtures.IDENTITY,fixtures.OLD_HASH,fixtures.ASSETS
Reply,Opener=fixtures.Reply,fixtures.Opener
waiting,offline=fixtures.waiting,fixtures.offline

def fresh_watermark():
    return dict(mode='standalone',phase='offline',connected=False,ready=False,epoch=1,retry=0,
                creation_last_result=copy.deepcopy(p.CREATION_WATERMARK),
                transport=dict(last_close=None,manager_login_result=None,zone_port=None,zone_connections=0,handoffs=[]),
                world=None,map=None,characters=[],character_selection=None,creation_operation=None,
                creation_previous=None,creation_unavailable=False,packet_counts={},latest=[],pending=None,
                transition=None,transitions=[],dialog=None,dropped_old_updates=0)


def online():
    s=fixtures.online()
    s['world']['player']['cell']=[134,157]
    s['latest'][0]['cell']=[134,157]
    return s

def view():
    v=fixtures.view();v['cell']=[134,157];return v

def pet_view():
    return dict(same_world=True,selection_empty=True,busy=False,operation_empty=True,source_values=[''],
                target_values=['','0','1','2'],confirm_disabled=True,cancel_disabled=True,
                source_disabled=False,target_disabled=False,pocket_slots=20,pocket_occupied=0)

def npc_view():
    return dict(status='observed',partial=False,kind=5,resource=383,key='npc:383',source='np028',atlas='npc/383.png',
                profile='1707-npc-original-rgb555-v1',loaded=True,cell=[134,151],texture=0,width=178,height=176,
                crop_kind='loaded_renderer_image_frame_not_world_screenshot',png='data:image/png;base64,'+base64.b64encode(b'\x89PNG\r\n\x1a\nmock').decode())

class HarnessTests(unittest.TestCase):
    def test_inert_import(self):
        with patch('socket.socket',side_effect=AssertionError),patch('urllib.request.build_opener',side_effect=AssertionError),patch('subprocess.check_output',side_effect=AssertionError),patch.object(Path,'read_bytes',side_effect=AssertionError):
            self.assertEqual(load().NEW['slot'],1)

    def test_optins_before_io(self):
        for args in ([],['--exclusive-root-lease'],['--print-source-digest','--expected-offline-epoch','0'],['--allow-first-entry-natural-initialization']):
            with self.subTest(args=args),patch.object(p,'hashes',side_effect=AssertionError),patch('sys.stderr',new_callable=io.StringIO),self.assertRaises(SystemExit):p.main(args)

    def test_digest_offline(self):
        with patch.object(p,'hashes',return_value={'x':'y'}),patch.object(p.selection,'commit',side_effect=AssertionError),patch('urllib.request.build_opener',side_effect=AssertionError),patch('sys.stdout',new_callable=io.StringIO):
            self.assertEqual(p.main(['--print-source-digest']),0)

    def test_offline_identity(self):
        p.offline_preflight(offline(0),0)
        for s,e in ((online(),5),(offline(6),0),(offline(0),True)):
            with self.assertRaises(AssertionError):p.offline_preflight(s,e)
        s=offline(0);s['retry']=1
        with self.assertRaises(AssertionError):p.offline_preflight(s,0)
        s=offline();s['transport']['last_close']['complete']=False
        with self.assertRaises(AssertionError):p.offline_preflight(s,4)

    def test_fresh_watermark_public_only(self):
        with patch.object(p.creation,'read_regular',side_effect=AssertionError),patch('urllib.request.build_opener',side_effect=AssertionError):
            result=p.offline_preflight(fresh_watermark(),1)
        self.assertEqual(result['kind'],'fresh_boot_fixed_creation_watermark')
        self.assertNotIn('request_id',result)

    def test_fresh_watermark_matches_archived_public_record(self):
        raw=p.creation.read_regular(p.entry.CREATION_REPORT,1024*1024)
        self.assertEqual(p.hashlib.sha256(raw).hexdigest(),p.entry.CREATION_SHA)
        self.assertTrue(p.exact_fields(json.loads(raw)['journal']['record'],p.CREATION_WATERMARK))

    def test_fresh_watermark_corrupt_result(self):
        for key,value in [('request_id','wrong'),('epoch',2),('epoch',True),('selection_id',2),('slot',0),
                          ('name','arlen1707'),('head',0),('type',1),('status','unconfirmed'),('phase','awaiting_list'),
                          ('sent',False),('listed',False),('active',False)]:
            state=fresh_watermark();state['creation_last_result'][key]=value
            with self.subTest(key=key,value=value),self.assertRaises(AssertionError):p.offline_preflight(state,1)
        for key in p.CREATION_WATERMARK:
            state=fresh_watermark();state['creation_last_result'].pop(key)
            with self.subTest(missing=key),self.assertRaises(AssertionError):p.offline_preflight(state,1)

    def test_fresh_watermark_game_or_creation_activity(self):
        for key,value in [('world',{}),('map','130'),('characters',[{}]),('character_selection',{}),
                          ('creation_operation',{}),('creation_previous',{}),('creation_unavailable',True),
                          ('packet_counts',{'manager:send:0':1}),('packet_counts',{'zone:send:100':0}),
                          ('latest',[{}]),('pending',{}),('transition',{}),('transitions',[{}]),('dialog',{}),
                          ('dropped_old_updates',1),('connected',True),('ready',True),('retry',1)]:
            state=fresh_watermark();state[key]=value
            with self.subTest(key=key,value=value),self.assertRaises(AssertionError):p.offline_preflight(state,1)
        state=fresh_watermark();state['epoch']=2
        with self.assertRaises(AssertionError):p.offline_preflight(state,2)

    def test_fresh_watermark_prior_connection(self):
        for key,value in [('manager_login_result',1),('zone_port',20170),('zone_connections',1),
                          ('zone_connections',False),('handoffs',[{}]),('last_close',{'complete':False})]:
            state=fresh_watermark();state['transport'][key]=value
            with self.subTest(key=key),self.assertRaises(AssertionError):p.offline_preflight(state,1)
        for key in fresh_watermark()['transport']:
            state=fresh_watermark();state['transport'].pop(key)
            with self.subTest(missing=key),self.assertRaises(AssertionError):p.offline_preflight(state,1)

    def test_real_archives_pinned_offline(self):
        # Exact known archived evidence only; no SQL import or execution.
        a=p.archive_preflight()
        self.assertTrue(a['historical_only']);self.assertFalse(a['sql_reexecuted'])
        self.assertEqual(a['init_layer'],0)
        self.assertNotIn('serial',a)

    def test_static_grid_fixed_cell(self):
        world=dict(map='130',width=256,height=256,flags_b64=base64.b64encode(bytes(65536)).decode())
        self.assertTrue(p.validate_static_map(world)['walkable'])
        flags=bytearray(65536);flags[134*256+157]=1
        world['flags_b64']=base64.b64encode(flags).decode()
        with self.assertRaises(AssertionError):p.validate_static_map(world)

    def test_cli_preflight_redaction(self):
        with patch.object(p,'main',side_effect=RuntimeError('NEVER_REPORT')),patch('sys.stdout',new_callable=io.StringIO) as out:
            self.assertEqual(p.cli(),1)
            self.assertNotIn('NEVER_REPORT',out.getvalue())
            self.assertEqual(json.loads(out.getvalue())['failed_stage'],'preflight')

    def test_archive_byte_drift(self):
        with patch.object(p.creation,'read_regular',return_value=b'{}'),self.assertRaises(AssertionError):p.archive_preflight()

    def test_actual_fixed_cell_and_empty_assets(self):
        self.assertEqual(p.initial_snapshot(online(),5)['asset_sha256'],p.ASSET_SHA)
        for mutate in (lambda s:s['world']['player'].update(cell=[127,128]),lambda s:s['world'].update(map='111'),
                       lambda s:s['world'].update(skill_points=1),lambda s:s['world']['player'].update(gold=1),
                       lambda s:s['world'].update(skills_snapshot_complete=False),lambda s:s.update(epoch=7)):
            s=online();mutate(s)
            with self.assertRaises(AssertionError):p.initial_snapshot(s,5)

    def test_pet_empty_disabled(self):
        p.validate_pet(pet_view())
        for key,value in [('same_world',False),('confirm_disabled',False),('source_values',['','0']),('pocket_occupied',1),('busy',True),('operation_empty',False)]:
            v=pet_view();v[key]=value
            with self.subTest(key=key),self.assertRaises(AssertionError):p.validate_pet(v)

    def test_npc_partial_explicit(self):
        for status in ('not_visible','image_not_ready'):
            self.assertIsNone(p.validate_npc(dict(status=status,partial=True),online(),{}))
        with self.assertRaises(AssertionError):p.validate_npc(dict(status='not_visible',partial=False),online(),{})

    def test_npc_real_identity_resource_crop(self):
        s=online();s['world']['entities']={'5:2':dict(kind=5,resource=383,cell=[134,151])}
        v=npc_view();self.assertTrue(p.validate_npc(v,s,{'/npc/383.png':'hash'}).startswith(b'\x89PNG'))
        self.assertNotIn('png',v)
        for key,value in [('source','mh028'),('kind',4),('resource',372),('loaded',False),('atlas','foreign.png'),('texture',True),('cell',[1,2])]:
            v=npc_view();v[key]=value
            with self.subTest(key=key),self.assertRaises(AssertionError):p.validate_npc(v,s,{'/npc/383.png':'hash'})
        with self.assertRaises(AssertionError):p.validate_npc(npc_view(),online(),{'/npc/383.png':'hash'})

    def test_strict_requests_and_once(self):
        self.assertTrue(p.permitted_request('POST',p.ORIGIN+'/api/login',set(),'login',False,{'select_character':True}))
        for path in ('/api/pets/summon','/api/npc/open','/api/move','/api/characters/create','/api/resync'):
            self.assertFalse(p.permitted_request('POST',p.ORIGIN+path,set(),'select',True,{},IDENTITY))
        self.assertFalse(p.permitted_request('GET',p.ORIGIN+'/api/state?',set(),'login',False))
        self.assertFalse(p.permitted_request('POST',p.ORIGIN+'/api/characters/select',set(),'select',True,dict(IDENTITY,slot=0,name='arlen1707'),IDENTITY))
        b=p.Once()
        for path in ('/api/login','/api/characters/select','/api/logout'):
            b.claim(path)
            with self.assertRaises(AssertionError):b.claim(path)
        with self.assertRaises(AssertionError):b.claim('/api/characters/cancel')

    def test_old02_protected(self):
        p.lobby(waiting(),5,OLD_HASH)
        s=waiting();s['character_selection']['characters'][0]['level']=1
        with self.assertRaises(AssertionError):p.lobby(s,5,OLD_HASH)

    def test_no_action_packets(self):
        for code in (114,152,166,140,141):
            s=online();s['packet_counts'][f'zone:send:{code}']=1
            with self.assertRaises(AssertionError):p.audit_packets(s,selected=True)

    def test_cleanup_ownership_and_budget(self):
        o=Opener(online());posts=[]
        p.cleanup_owned(o,lambda:o.current,5,p.Once(),posts.append)
        self.assertEqual(posts,['/api/logout'])
        o=Opener(online());o.current['epoch']=6
        with self.assertRaises(AssertionError):p.cleanup_owned(o,lambda:o.current,5,p.Once(),lambda _:None)
        self.assertEqual(o.calls,[])
        o=Opener(online());b=p.Once();b.claim('/api/logout')
        with self.assertRaises(AssertionError):p.cleanup_owned(o,lambda:o.current,5,b,lambda _:None)
        self.assertEqual(o.calls,[])

    def test_source_and_head_drift(self):
        with patch.object(p,'hashes',return_value={'x':'y'}),patch.object(p.selection,'commit',return_value='new'),self.assertRaises(AssertionError):p.unchanged({'x':'y'},'old')

    def test_redaction(self):
        self.assertNotIn('NEVER_REPORT',json.dumps(p.safe_state(online())))
        self.assertEqual(p.safe_error(RuntimeError('NEVER_REPORT')),{'type':'RuntimeError'})


class MainMockTests(unittest.TestCase):
    """Run actual main against purely in-memory HTTP/Chrome fixtures."""
    def run_main(self,mode):
        boot_epoch=1 if mode=='fresh_watermark' else 4
        identity=dict(IDENTITY,epoch=boot_epoch+1)
        def waiting_state():
            state=waiting();state['epoch']=boot_epoch+1;state['character_selection']['epoch']=boot_epoch+1;return state
        def online_state():
            state=online();state['epoch']=boot_epoch+1;return state
        current=(fresh_watermark() if mode=='fresh_watermark' else online() if mode=='existing_session' else offline())
        paths=[]
        callbacks={}
        events=[]
        source={k:'x' for k in ('web/maps/130/world.json','web/maps/130/world-data.js','web/npc-assets.js','web/npc/383.png')}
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
                current=offline(boot_epoch+2,['login','manager','zone'] if mode!='lobby_failure' else ['login','manager'])
                return Response(req.full_url)
        def dispatch(path,body):
            nonlocal current
            req=types.SimpleNamespace(method='POST',url=p.ORIGIN+path,post_data_json=body)
            class Route:
                request=req
                def continue_(self):
                    nonlocal current
                    paths.append(path)
                    if path=='/api/login':current=waiting_state()
                    elif path=='/api/characters/select':
                        current=online_state()
                        if mode=='lost_owner':current['epoch']=9
                    else:
                        counts=current['packet_counts']
                        current=offline(boot_epoch+2,['login','manager','zone'])
                        current['packet_counts']=counts
                    callbacks['response'](Response(p.ORIGIN+path))
                def abort(self):events.append('aborted')
            callbacks['route'](Route())
        class Locator:
            def __init__(self,name):self.name=name
            def click(self):
                if self.name=='#character-login':dispatch('/api/login',{'select_character':True})
                elif self.name=='confirmButton':dispatch('/api/characters/select',dict(identity,slot=1,name=p.NEW['name']))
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
                    v=view();v['epoch']=boot_epoch+1
                    if mode=='asset_failure':v['avatar_supported']=False
                    return v
                if script==p.PET_VIEW:return pet_view()
                if script==p.NPC_VIEW:return dict(status='not_visible',partial=True)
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
            args=['--exclusive-root-lease','--allow-passive-reentry','--loaded-source-digest',p.digest(source),
                  '--source-commit','a'*40,'--expected-offline-epoch',str(boot_epoch),'--output','var/mock-t212']
            with patch.object(p,'hashes',return_value=source),patch.object(p.selection,'commit',return_value='a'*40),\
                 patch.object(p,'pinned_creation',return_value=OLD_HASH),patch.object(p.helper,'fresh_output',return_value=out),\
                 patch.object(p.creation,'read_regular',return_value=b'{}'),patch.object(p,'archive_preflight',return_value={}),\
                 patch.object(p.helper,'static_paths',return_value={'/'}),patch.object(p,'validate_view',side_effect=validate),\
                 patch('urllib.request.build_opener',return_value=HTTP()),patch.dict('sys.modules',{'playwright.sync_api':playwright}),\
                 patch('sys.stdout',new_callable=io.StringIO):
                code=p.main(args)
            report=json.loads((out/'report.json').read_text())
        return code,report,paths,events

    def test_main_existing_session_no_post_or_cleanup(self):
        code,report,paths,events=self.run_main('existing_session')
        self.assertEqual(code,1)
        self.assertEqual(paths,[])
        self.assertNotIn('browser_close',events)
        self.assertNotIn('cleanup_error',report)

    def test_main_fresh_watermark_single_round(self):
        code,report,paths,events=self.run_main('fresh_watermark')
        self.assertEqual(code,0)
        self.assertEqual(paths,['/api/login','/api/characters/select','/api/logout'])
        self.assertEqual(report['offline_preflight']['kind'],'fresh_boot_fixed_creation_watermark')
        self.assertEqual(report['initial_public']['epoch'],2)
        self.assertEqual(report['closes'][0]['epoch'],2)
        self.assertTrue(report['ended_offline'])
        self.assertIn('normal_disconnect_complete',events)

    def test_main_success_single_round(self):
        code,report,paths,events=self.run_main('success')
        self.assertEqual(code,0)
        self.assertEqual(paths,['/api/login','/api/characters/select','/api/logout'])
        self.assertIn('normal_disconnect_complete',events)
        self.assertEqual(report['initial_public']['pets'],{})
        self.assertEqual(report['npc_coverage'],'partial_unverified')
        self.assertTrue(report['pet_ui']['confirm_disabled'])
        self.assertNotIn('NEVER_REPORT',json.dumps(report))

    def test_main_visual_failure_preserves_initial_then_logout(self):
        code,report,paths,_=self.run_main('asset_failure')
        self.assertEqual(code,1)
        self.assertEqual(paths,['/api/login','/api/characters/select','/api/logout'])
        self.assertIn('initial_public',report)
        self.assertFalse(report['first_entry'])
        self.assertTrue(report['ended_offline'])

    def test_main_lobby_failure_only_cancel(self):
        code,report,paths,_=self.run_main('lobby_failure')
        self.assertEqual(code,1)
        self.assertEqual(paths,['/api/login','/api/characters/cancel'])
        self.assertFalse(report['first_entry'])

    def test_main_lost_owner_no_cleanup_post(self):
        code,report,paths,_=self.run_main('lost_owner')
        self.assertEqual(code,1)
        self.assertEqual(paths,['/api/login','/api/characters/select'])
        self.assertTrue(report['root_action_required'])
        self.assertFalse(report['ended_offline'])


def urlsplit_local(url):
    return p.urlsplit(url).path

if __name__=='__main__':unittest.main()
