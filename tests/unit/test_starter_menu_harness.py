"""T216 offline mocks only. No real HTTP/Chrome/config/SQL/Git/cache access."""
import copy
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import types
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]


def load(path, name):
    spec = importlib.util.spec_from_file_location(name,path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


p = load(ROOT/'tests/browser/test_starter_menu_live.py','t216_test')
f = load(Path(__file__).with_name('test_created_character_reentry_harness.py'),'t216_fixtures')
NPC = dict(key='5:7',kind=5,id=7,resource=383,cell=[134,151])
ITEMS = [dict(id=0,text='SYNTHETIC@menu',text_encoding_valid=True),
         dict(id=2,text='SYNTHETIC option',text_encoding_valid=True)]
RID = 'mock-request-id'


def online():
    s = f.online()
    s['world'].update(quests={},quests_snapshot_complete=True)
    s['world']['player']['nickname']=0
    s['packet_counts']['zone:receive:67']=1
    s['world']['entities']['5:7'] = copy.deepcopy(NPC)
    s['latest'][0].update(target=[134,157],position_valid=True)
    s.update(npc_session=dict(dialog=None,pending=None,uncertain=False),npc_capabilities={'383':dict(open=True,choices=[])})
    return s


def menu(s=None):
    s = online() if s is None else s
    s['packet_counts'].update({'zone:send:166':1,'zone:receive:167':1})
    s['npc_session']['dialog'] = dict(npc=7,resource=383,revision=1,request_id=RID,
        items=copy.deepcopy(ITEMS),text=ITEMS[0]['text'],text_encoding_valid=True,options=copy.deepcopy(ITEMS[1:]))
    return s


def view(s):
    d = s['npc_session']['dialog']
    return dict(epoch=s['epoch'],ready=True,same_world=True,busy=False,flow=copy.deepcopy(s['npc_session']),
        quests={},quests_complete=True,nickname=s['world']['player']['nickname'],
        selected='5:7',capability=dict(open=True,choices=[]),motion_safe=True,hidden=False,
        close_disabled=False,text_mode='a7-at-lines-v1',text=d['text'].replace('@','\n'),
        options=[dict(id=2,text=ITEMS[1]['text'],disabled=True)])


class HarnessTests(unittest.TestCase):
    def test_dispatched_selection_can_retain_lobby_projection_before_manager_reply(self):
        state=f.waiting()
        state['packet_counts']['manager:send:6']=1
        p.passive_packet_projection(state,complete=False)
        state['packet_counts']['manager:send:5']=1
        with self.assertRaises(AssertionError):p.passive_packet_projection(state,complete=False)

    def test_empty_quest_evidence_requires_complete_actual_packet_and_title(self):
        for mutate in (lambda s:s['world'].update(quests_snapshot_complete=False),
                       lambda s:s['world'].update(quests={'161':1}),
                       lambda s:s['packet_counts'].pop('zone:receive:67'),
                       lambda s:s['world']['player'].update(nickname=True)):
            state=online();mutate(state)
            with self.assertRaises(AssertionError):p.snapshot(state,5)
        state=menu();actual=view(state)
        for patch in ({'quests_complete':False},{'quests':{'161':2}},{'nickname':1}):
            with self.assertRaises(AssertionError):
                p.validate_menu_view(dict(actual,**patch),5,NPC,state['npc_session']['dialog'],0)

    def test_import_inert_and_optins_before_io(self):
        with patch('socket.socket',side_effect=AssertionError), patch('subprocess.check_output',side_effect=AssertionError),\
             patch('urllib.request.build_opener',side_effect=AssertionError),patch.object(Path,'read_bytes',side_effect=AssertionError):
            self.assertEqual(load(Path(p.__file__),'t216_inert').NEW['slot'],1)
        for args in ([],['--exclusive-root-lease'],['--print-source-digest','--allow-starter-menu'],['--allow-passive-reentry']):
            with self.subTest(args=args),patch.object(p,'hashes',side_effect=AssertionError),\
                 patch('sys.stderr',new_callable=io.StringIO),self.assertRaises(SystemExit):p.main(args)

    def test_digest_mode_no_git_network(self):
        with patch.object(p,'hashes',return_value={'x':'y'}),patch.object(p.selection,'commit',side_effect=AssertionError),\
             patch('urllib.request.build_opener',side_effect=AssertionError),patch('sys.stdout',new_callable=io.StringIO):
            self.assertEqual(p.main(['--print-source-digest']),0)

    def test_original_menu_repository_archive_only(self):
        with patch.object(p.archive,'full_source_check',side_effect=AssertionError):items=p.original_menu()
        self.assertEqual([i['id'] for i in items],[0,2])
        self.assertEqual(items[1]['text'],'传送至 马吉利塔.')
        self.assertIn('亲爱的玩家:',items[0]['text'])
        self.assertTrue(all(i['text_encoding_valid'] for i in items))

    def test_exact_open_close_allowlist(self):
        body=dict(epoch=5,npc_key='5:7',expected_resource=383,request_id=RID)
        allowed=lambda b,stage='open',url=p.ORIGIN+'/api/npc/open',owned=True:p.permitted_request('POST',url,set(),stage,owned,b,f.IDENTITY,NPC,RID)
        self.assertTrue(allowed(body))
        for b in (dict(body,choice=2),dict(body,revision=1),dict(body,epoch=True),dict(body,epoch=4),
                  dict(body,expected_resource=True),dict(body,expected_resource=283),dict(body,npc_key='5:383'),dict(body,request_id='!'),{}):
            with self.subTest(body=b):self.assertFalse(allowed(b))
        for url in ('http://evil.test/api/npc/open',p.ORIGIN+'/api/npc/open?',p.ORIGIN+'/api/npc/open#',p.ORIGIN+'/api/npc/select'):
            self.assertFalse(allowed(body,url=url))
        self.assertFalse(allowed(body,owned=False));self.assertFalse(allowed(body,stage='close'))
        self.assertTrue(allowed(dict(epoch=5,request_id=RID),stage='close',url=p.ORIGIN+'/api/npc/close'))
        self.assertFalse(allowed(dict(epoch=5,request_id='another'),stage='close',url=p.ORIGIN+'/api/npc/close'))
        for path in ('/api/move','/api/attack','/api/pickup','/api/pet/summon','/api/characters/create','/api/resync','/api/npc/select'):
            self.assertFalse(allowed({},url=p.ORIGIN+path))

    def test_once_open_close_and_shared_logout_budget(self):
        b=p.Once()
        for path in ('/api/login','/api/characters/select','/api/npc/open','/api/npc/close','/api/logout'):
            b.claim(path)
            with self.assertRaises(AssertionError):b.claim(path)
        with self.assertRaises(AssertionError):b.claim('/api/characters/cancel')
        with self.assertRaises(AssertionError):b.claim('/api/npc/select')

    def test_target_real_identity_position_and_assets(self):
        self.assertEqual(p.target(online(),5),NPC)
        for mutate in (
            lambda s:s['world']['player'].update(name='wrong'),
            lambda s:s['world']['player'].update(gold=1),
            lambda s:s['world']['player'].update(hp=0),
            lambda s:s['world'].update(map='057'),
            lambda s:s['latest'][0].update(target=[134,158]),
            lambda s:s['latest'][0].update(position_valid=False),
            lambda s:s['latest'][0].update(position_requires_resync=True),
            lambda s:s.update(pending={0:{}}),
            lambda s:s['world']['entities']['5:7'].update(id=64),
            lambda s:s['world']['entities']['5:7'].update(kind=4),
            lambda s:s['world']['entities']['5:7'].update(resource=283),
            lambda s:s['world']['entities']['5:7'].update(cell=[134,140]),
            lambda s:s['world'].update(pet_operation={'status':'pending'}),
            lambda s:s['npc_capabilities']['383'].update(choices=[2]),
        ):
            state=online();mutate(state)
            with self.assertRaises(AssertionError):p.target(state,5)

    def test_packet_a6_a7_budget_and_no_other_actions(self):
        s=menu();p.snapshot(s,5,True)
        with self.assertRaises(AssertionError):p.snapshot(s,5,False)
        for counts in ({'zone:send:166':2},{'zone:receive:167':2},{'zone:send:166':0},
                       {'zone:send:167':1},{'zone:send:155':1},{'zone:send:114':1},{'zone:send:166':True}):
            bad=menu();bad['packet_counts'].update(counts)
            with self.subTest(counts=counts),self.assertRaises(AssertionError):p.snapshot(bad,5,True)
        self.assertEqual(p.snapshot(s,5,True)['packet_counts']['zone:send:166'],1)

    def test_menu_identity_original_text_options_and_encoding(self):
        s=menu();d=p.validate_menu(s,5,NPC,RID,ITEMS)
        self.assertEqual(d['items'],ITEMS)
        for key,value in (('npc',8),('resource',283),('revision',True),('request_id','other'),
                          ('text','unexpected secret'),('text_encoding_valid',False),('items',[]),('options',[])):
            bad=menu();bad['npc_session']['dialog'][key]=value
            with self.subTest(key=key),self.assertRaises(AssertionError):p.validate_menu(bad,5,NPC,RID,ITEMS)
        for key,value in (('pending',{}),('uncertain',True)):
            bad=menu();bad['npc_session'][key]=value
            with self.assertRaises(AssertionError):p.validate_menu(bad,5,NPC,RID,ITEMS)

    def test_menu_ui_disabled_choice_and_text_rendering(self):
        s=menu();d=s['npc_session']['dialog'];p.validate_menu_view(view(s),5,NPC,d,0)
        for key,value in (('epoch',6),('ready',False),('busy',True),('hidden',True),('motion_safe',False),
                          ('text_mode','literal-fallback'),('text','wrong'),('selected','5:8'),
                          ('options',[dict(id=2,text=ITEMS[1]['text'],disabled=False)])):
            v=view(s);v[key]=value
            with self.subTest(key=key),self.assertRaises(AssertionError):p.validate_menu_view(v,5,NPC,d,0)

    def run_main(self, mode='success'):
        callbacks,paths,events={},[],[]
        boot_epoch=1 if mode=='fresh_watermark' else 4
        current=f.fresh_watermark() if boot_epoch==1 else f.offline(4)
        if mode=='existing_session':current=online()
        source={'tests/browser/test_starter_menu_live.py':'mock'}
        def in_epoch(s):
            s['epoch']=boot_epoch+1
            if s.get('character_selection'):s['character_selection']['epoch']=s['epoch']
            return s
        def apply(path):
            nonlocal current
            paths.append(path)
            if path=='/api/login':current=in_epoch(f.waiting())
            elif path=='/api/characters/select':
                current=in_epoch(online())
                if mode=='lost_owner':current['epoch']=99
                if mode=='asset_change':current['world']['player']['gold']=1
            elif path=='/api/npc/open':
                current=menu(current)
                if mode=='wrong_menu':current['npc_session']['dialog']['text']='NEVER_REPORT'
                if mode=='no_a7':
                    current['npc_session']['pending']={'request_id':RID,'npc':7,'resource':383}
                    current['npc_session']['dialog']=None
                    current['packet_counts'].pop('zone:receive:167')
                if mode=='repeat_open':
                    dispatch('/api/npc/open',dict(epoch=current['epoch'],npc_key='5:7',expected_resource=383,request_id='repeat'))
                if mode=='reconnected':current['epoch']+=1
            elif path=='/api/npc/close':
                current['npc_session']['dialog']=None
                if mode=='close_sends_a6':current['packet_counts']['zone:send:166']+=1
            else:
                roles=['login','manager','zone'] if current.get('phase')=='online' else ['login','manager']
                counts=current['packet_counts'];current=f.offline(boot_epoch+2,roles);current['packet_counts']=counts
        class Response(io.BytesIO):
            status=200
            def __init__(self,url):
                self.url=url
                data={'token':'NEVER_REPORT'} if url.endswith('/api/config') else current if url.endswith('/api/state') else {}
                super().__init__(json.dumps(data).encode())
            def geturl(self):return self.url
        class HTTP:
            def open(self,req,timeout):
                if isinstance(req,str):return Response(req)
                apply(p.urlsplit(req.full_url).path)
                return Response(req.full_url)
        def dispatch(path,body):
            req=types.SimpleNamespace(method='POST',url=p.ORIGIN+path,post_data_json=body)
            class Route:
                request=req
                def continue_(self):
                    apply(path);callbacks['response'](Response(req.url))
                def abort(self):events.append('aborted')
            callbacks['route'](Route())
        class Locator:
            def __init__(self,name):self.name=name
            def check(self):events.append('explicit_slot1')
            def select_option(self,value):events.append('npc_selected:'+value)
            def screenshot(self,path):Path(path).write_bytes(b'MOCK screenshot only');events.append(self.name)
            def click(self):
                if self.name=='#character-login':dispatch('/api/login',{'select_character':True})
                elif self.name=='confirm':dispatch('/api/characters/select',dict(epoch=boot_epoch+1,selection_id=7,slot=1,name=p.NEW['name']))
                elif self.name=='#npc-open':dispatch('/api/npc/open',dict(epoch=boot_epoch+1,npc_key='5:7',expected_resource=383,request_id=RID))
                elif self.name=='#npc-close':dispatch('/api/npc/close',dict(epoch=boot_epoch+1,request_id=RID))
                elif self.name=='#live-disconnect':dispatch('/api/logout',{})
                else:raise AssertionError('Unexpected click')
        class Page:
            def set_default_timeout(self,_):pass
            def on(self,name,callback):callbacks[name]=callback
            def goto(self,url):
                callbacks['route'](types.SimpleNamespace(request=types.SimpleNamespace(method='GET',url=p.ORIGIN+'/api/events'),continue_=lambda:None,abort=lambda:None))
                callbacks['response'](Response(p.ORIGIN+'/api/events'))
            def wait_for_function(self,script,arg=None):
                if 'confirmButton.disabled' in script and mode=='lobby_failure':raise RuntimeError('NEVER_REPORT')
            def wait_for_timeout(self,ms):raise RuntimeError('Mock terminal failure, no polling')
            def locator(self,name):return Locator(name)
            def evaluate_handle(self,script):return types.SimpleNamespace(as_element=lambda:Locator('confirm'))
            def evaluate(self,script):
                if script==p.reentry.NPC_VIEW:return {'status':'observed'}
                if script==p.MENU_VIEW:
                    v=view(current)
                    if mode=='enabled_choice':v['options'][0]['disabled']=False
                    return v
                return True
            def expect_response(self,predicate):
                class Expect:
                    value=types.SimpleNamespace(status=200)
                    def __enter__(self):return self
                    def __exit__(self,*args):return False
                return Expect()
        class Context:
            def route(self,pattern,callback):callbacks['route']=callback
            def route_web_socket(self,*args):pass
            def new_page(self):return Page()
        class Browser:
            version='MOCK ONLY'
            def new_context(self,**kwargs):return Context()
            def close(self):events.append('browser_closed')
        def launch(**kwargs):events.append('browser_launched');return Browser()
        runtime=types.SimpleNamespace(chromium=types.SimpleNamespace(launch=launch),stop=lambda:None)
        playwright=types.ModuleType('playwright.sync_api')
        playwright.sync_playwright=lambda:types.SimpleNamespace(start=lambda:runtime)
        with tempfile.TemporaryDirectory() as temp:
            out=Path(temp)/'report'
            args=['--exclusive-root-lease','--allow-starter-menu','--loaded-source-digest',p.digest(source),
                  '--source-commit','a'*40,'--expected-offline-epoch',str(boot_epoch),'--output','var/mock-t216']
            with patch.object(p,'hashes',return_value=source),patch.object(p.selection,'commit',return_value='a'*40),\
                 patch.object(p.reentry,'pinned_creation',return_value=f.OLD_HASH),patch.object(p.helper,'fresh_output',return_value=out),\
                 patch.object(p.reentry,'archive_preflight',return_value={}),patch.object(p,'original_menu',return_value=ITEMS),\
                 patch.object(p.helper,'static_paths',return_value={'/'}),patch.object(p.reentry,'validate_npc',return_value=b'MOCK'),\
                 patch('urllib.request.build_opener',return_value=HTTP()),patch.dict('sys.modules',{'playwright.sync_api':playwright}),\
                 patch('sys.stdout',new_callable=io.StringIO):code=p.main(args)
            report=json.loads((out/'report.json').read_text())
        self.assertNotIn('NEVER_REPORT',json.dumps(report))
        return code,report,paths,events

    def test_main_success_single_normal_menu_round(self):
        code,r,paths,events=self.run_main()
        self.assertEqual((code,r['status']),(0,'passed'))
        self.assertEqual(paths,['/api/login','/api/characters/select','/api/npc/open','/api/npc/close','/api/logout'])
        self.assertEqual(r['actual_a7']['items'],ITEMS)
        self.assertEqual(r['local_close']['a6_after'],1)
        self.assertTrue(r['ended_offline'])
        self.assertEqual(r['initial_public']['asset_sha256'],r['before_logout_public']['asset_sha256'])
        self.assertIn('#npc-dialog',events)

    def test_main_fresh_boot_watermark(self):
        code,r,paths,_=self.run_main('fresh_watermark')
        self.assertEqual(code,0);self.assertEqual(r['offline_preflight']['kind'],'fresh_boot_fixed_creation_watermark')
        self.assertEqual(r['closes'][0]['epoch'],2);self.assertEqual(len(paths),5)

    def test_main_existing_session_zero_posts_zero_browser(self):
        code,r,paths,events=self.run_main('existing_session')
        self.assertEqual(code,1);self.assertEqual(paths,[]);self.assertNotIn('browser_launched',events)
        self.assertNotIn('cleanup_error',r)

    def test_main_wrong_menu_never_records_text_and_only_logout(self):
        code,r,paths,events=self.run_main('wrong_menu')
        self.assertEqual(code,1);self.assertNotIn('actual_a7',r);self.assertNotIn('#npc-dialog',events)
        self.assertEqual(paths,['/api/login','/api/characters/select','/api/npc/open','/api/logout'])

    def test_main_ui_enabled_choice_never_clicked(self):
        code,r,paths,_=self.run_main('enabled_choice')
        self.assertEqual(code,1);self.assertTrue(r['ended_offline']);self.assertEqual(paths[-1],'/api/logout')
        self.assertNotIn('/api/npc/select',paths)

    def test_main_no_a7_no_retry_only_owned_logout(self):
        code,r,paths,events=self.run_main('no_a7')
        self.assertEqual(code,1);self.assertTrue(r['ended_offline'])
        self.assertEqual(paths,['/api/login','/api/characters/select','/api/npc/open','/api/logout'])
        self.assertNotIn('actual_a7',r);self.assertNotIn('#npc-dialog',events)

    def test_main_second_open_zero_forwarding(self):
        code,r,paths,events=self.run_main('repeat_open')
        self.assertEqual(code,1);self.assertEqual(paths.count('/api/npc/open'),1);self.assertIn('aborted',events)
        self.assertEqual(paths[-1],'/api/logout')

    def test_main_unexpected_asset_never_open(self):
        code,r,paths,_=self.run_main('asset_change')
        self.assertEqual(code,1);self.assertEqual(paths,['/api/login','/api/characters/select','/api/logout'])

    def test_main_lobby_failure_only_cancel(self):
        code,r,paths,_=self.run_main('lobby_failure')
        self.assertEqual(code,1);self.assertEqual(paths,['/api/login','/api/characters/cancel'])
        self.assertTrue(r['ended_offline'])

    def test_main_lost_owner_or_recovery_no_cleanup(self):
        for mode in ('lost_owner','reconnected'):
            code,r,paths,_=self.run_main(mode)
            self.assertEqual(code,1);self.assertTrue(r['root_action_required']);self.assertFalse(r['ended_offline'])
            self.assertNotIn('/api/logout',paths);self.assertNotIn('/api/characters/cancel',paths)

    def test_main_close_extra_a6_rejected(self):
        code,r,paths,_=self.run_main('close_sends_a6')
        self.assertEqual(code,1);self.assertTrue(r['ended_offline']);self.assertEqual(paths[-1],'/api/logout')


if __name__ == '__main__':unittest.main()
