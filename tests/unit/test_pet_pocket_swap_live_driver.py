"""T304 offline synthetic mocks. Never config, runtime journal, browser or network."""
import _paths
import contextlib
import hashlib
import importlib.util
import io
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
from pet_lifecycle import PetLifecycle
from owner_pet_session import _rows
import test_pet_pocket_reentry_live_harness as fixture

SOURCE = Path(__file__).resolve().parents[1]/'browser/test_pet_pocket_swap_live.py'
spec = importlib.util.spec_from_file_location('t304_test',SOURCE)
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)
f = fixture.f
ID = dict(epoch=7,selection_id=1)


def online():
    return fixture.online()


def history():
    prior = fixture.prior()
    return dict(reentry=dict(reentry_public=prior['after_public'],original_receipt_before=prior['original_receipt_before']),
                prior=dict(move_intent=dict(request_id='synthetic-old-move')))


def body():
    pets = online()['world']['pets']
    return dict(epoch=7,request_id='synthetic-swap-once',source_slot=19,target_slot=3,
                expected_source=p.copy(pets['1:19']),expected_target=p.copy(pets['1:3']))


def replaced(row,slot,generation):
    raw = bytearray.fromhex(row['record_hex']);raw[1] = slot
    life = PetLifecycle(7);life.apply(b'\x67'+raw,7,1)
    result = _rows(life.snapshot()['records'])[f'1:{slot}'];result['generation'] = generation
    return result


def swapped(partial=False):
    s = online();pets = s['world']['pets'];before = p.copy(pets)
    pets['1:19'] = replaced(before['1:3'],19,7)
    if not partial:pets['1:3'] = replaced(before['1:19'],3,8)
    s['world']['pet_operation'] = dict(kind='pet_pocket_move',epoch=7,request_id=body()['request_id'],
        source_slot=19,target_slot=3,source_generation=before['1:19']['generation'],
        target_generation=before['1:3']['generation'],status='pending' if partial else 'confirmed')
    s['packet_counts'].update({'zone:send:131':1,'zone:receive:103':7 if partial else 8})
    return s


class DriverTests(unittest.TestCase):
    def setUp(self):
        self.stack = contextlib.ExitStack();self.addCleanup(self.stack.close)
        for name in ('socket.socket','socket.create_connection','subprocess.Popen','urllib.request.urlopen'):
            self.stack.enter_context(patch(name,side_effect=AssertionError('forbidden real IO')))
        self.stack.enter_context(patch.object(p.creation,'read_regular',side_effect=AssertionError('forbidden runtime read')))
        self.stack.enter_context(patch.object(p.helper,'static_paths',return_value={'/','/pet-ui.js'}))
        self.stack.enter_context(patch.object(p.menu.urllib.request,'build_opener',return_value=Mock()))
        self.stack.enter_context(patch.object(p,'unchanged'))

    def run_fixture(self):
        r = p.Run(Path('/synthetic/var/t304/pet-pocket-swap-test'),{},'a'*40,'b'*64,6,5,1,'c'*40,{},history=history())
        r.epoch,r.identity,r.stage,r.owned = 7,p.copy(ID),'submit',True
        r.save = Mock();r.record = Mock()
        opener = f.FakeOpener();opener.state = online()
        r.opener = p.base.BoundedOpener(opener)
        r.state = lambda:p.copy(opener.state)
        r.close_observation = (7,7,1)
        r.baseline = p.initial_assets(opener.state,7,r.history)
        r.report['cancel_zero_post'] = True
        r.budget.used.update(['/api/login','/api/characters/select'])
        return r

    def execute(self,r):
        with contextlib.redirect_stdout(io.StringIO()):return r.execute()

    def route(self,r,b=None,path=p.MOVE,method='POST',url=None):
        route = Mock(request=SimpleNamespace(method=method,url=url or p.ORIGIN+path,post_data_json=body() if b is None else b))
        r.guard(route)
        return route

    def test_entry_matches_prior_except_three_session_fields(self):
        s=online();p.initial_assets(s,7,history())
        for change in ('oldmove','resource','item','position','generation','name','epoch','field'):
            bad=p.copy(s)
            if change=='oldmove':bad['world']['pets']['1:0']=bad['world']['pets'].pop('1:19')
            elif change=='resource':bad['world']['pets']['1:3']['resource']=208
            elif change=='item':bad['world']['inventory']['pocket']['0']['duration']-=1
            elif change=='position':bad['world']['player']['cell']=[1,1]
            elif change=='generation':bad['world']['pets']['1:3']['generation']=True
            elif change=='name':bad['world']['player']['name']='other'
            elif change=='epoch':bad['epoch']=5
            else:bad['world']['pets']['1:19']['unexpected']=0
            with self.subTest(change=change),self.assertRaises(Exception):p.initial_assets(bad,7,history())

    def test_both_full_118_byte_records_and_other_assets(self):
        a=p.reward.public_snapshot(online());b=p.reward.public_snapshot(swapped())
        p.compare_assets(a,b,moved=True)
        for key in ('1:19','1:3'):
            for i in range(2,120):
                bad=p.copy(b);raw=bytearray.fromhex(bad['pets'][key]['record_hex']);raw[i]^=1
                try:
                    life=PetLifecycle(7);life.apply(b'\x67'+raw,7,1)
                    row=_rows(life.snapshot()['records'])[key];row['generation']=bad['pets'][key]['generation']
                    bad['pets'][key]=row
                except ValueError:continue
                with self.subTest(key=key,byte=i),self.assertRaises(Exception):p.compare_assets(a,bad,moved=True)
        for section in ('player','inventory','skills','skill_points','quests','pets'):
            bad=p.copy(b)
            if section=='player':bad[section]['cell']=[0,0]
            elif section=='inventory':bad[section]['pocket']['1']['count']-=1
            elif section=='skills':bad[section]=[{}]
            elif section=='skill_points':bad[section]=True
            elif section=='quests':bad[section]={'1':{}}
            else:bad['pets']['1:1']['generation']=9
            with self.subTest(section=section),self.assertRaises(Exception):p.compare_assets(a,bad,moved=True)

    def test_partial_source67_only_is_pending_reverse_order_rejected(self):
        a=p.reward.public_snapshot(online());half=p.reward.public_snapshot(swapped(True))
        p.compare_assets(a,half,partial=True)
        with self.assertRaises(Exception):p.compare_assets(a,half,moved=True)
        reverse=p.copy(a);reverse['pets']['1:3']=p.reward.public_snapshot(swapped())['pets']['1:3']
        with self.assertRaises(Exception):p.compare_assets(a,reverse,partial=True)
        for change in ('remove','duplicate','oldgen','samegen','revert'):
            bad=p.reward.public_snapshot(swapped())
            if change=='remove':del bad['pets']['1:19']
            elif change=='duplicate':bad['pets']['1:0']=p.copy(bad['pets']['1:19'])
            elif change=='oldgen':bad['pets']['1:19']['generation']=6
            elif change=='samegen':bad['pets']['1:3']['generation']=7
            else:bad=p.copy(a)
            with self.subTest(change=change),self.assertRaises(Exception):p.compare_assets(a,bad,moved=True)

    def test_current_receipt_plus_exact_two67_and_no91(self):
        a=p.reward.public_snapshot(online());s=swapped()
        proof=p.confirmed(s,a,body(),online()['packet_counts'])
        self.assertFalse(proof['raw_wire_capture']);self.assertFalse(proof['permanent_pet_identity_inferred'])
        for key,value in [('status','pending'),('status','conflict'),('request_id','old'),('target_generation',None),
                          ('target_slot',19),('source_slot',0),('extra',1)]:
            bad=p.copy(s);bad['world']['pet_operation'][key]=value
            with self.subTest(key=key),self.assertRaises(Exception):p.confirmed(bad,a,body(),online()['packet_counts'])
        for key,value in [('zone:send:131',0),('zone:send:131',2),('zone:receive:103',7),
                          ('zone:receive:103',9),('zone:receive:145',1),('zone:send:159',1)]:
            bad=p.copy(s);bad['packet_counts'][key]=value
            with self.subTest(key=key,value=value),self.assertRaises(Exception):p.confirmed(bad,a,body(),online()['packet_counts'])

    def test_exact_once_and_unknown_delivery_consumes_budget(self):
        r=self.run_fixture();route=self.route(r);route.continue_.assert_called_once()
        self.route(r).abort.assert_called_once();self.assertEqual(len(r.report['requests']),1)
        r=self.run_fixture()
        route=Mock(request=SimpleNamespace(method='POST',url=p.ORIGIN+p.MOVE,post_data_json=body()))
        route.continue_.side_effect=OSError('unknown-delivery')
        r.guard(route);self.assertIn(p.MOVE,r.budget.used)
        self.route(r).abort.assert_called_once()
        self.assertEqual(len(r.report['requests']),1)

    def test_full_both_current_preimages_cancel_and_fresh_id(self):
        for change in ('epoch','target','source','bool','cancel','empty','oldmove','count','rewardid','oldid'):
            r=self.run_fixture();b=body()
            if change=='epoch':r.opener.opener.state['epoch']=8
            elif change in ('target','source'):r.opener.opener.state['world']['pets']['1:3' if change=='target' else '1:19']['generation']=90
            elif change=='bool':b['expected_target']['variant']=True
            elif change=='cancel':r.report['cancel_zero_post']=False
            elif change=='empty':b['expected_target']=None
            elif change=='oldmove':b.update(source_slot=0,target_slot=19)
            elif change=='count':b['count']=1
            else:b['request_id']=p.base.REWARD_ID if change=='rewardid' else r.history['prior']['move_intent']['request_id']
            with self.subTest(change=change):
                self.route(r,b).abort.assert_called_once();self.assertNotIn(p.MOVE,r.budget.used)

    def test_allowlist_before_read_and_cancel_stage_no_requests(self):
        for path in ('/api/move','/api/pets/summon','/api/pets/recall','/api/pets/revive/open',
                     '/api/npc/starter-reward','/api/inventory/move','/api/resync'):
            r=self.run_fixture();r.state=Mock(side_effect=AssertionError('must not read'))
            self.route(r,path=path).abort.assert_called_once();r.state.assert_not_called()
        for method,url in [('PUT',p.ORIGIN+p.MOVE),('GET',p.ORIGIN+p.MOVE),('POST',p.ORIGIN+p.MOVE+'?x'),
                           ('POST','http://localhost:18800'+p.MOVE),('POST',p.ORIGIN+p.MOVE+'#x')]:
            r=self.run_fixture();r.state=Mock(side_effect=AssertionError('must not read'))
            self.route(r,method=method,url=url).abort.assert_called_once();r.state.assert_not_called()
        for stage in ('preview','cancel_preview','logout'):
            r=self.run_fixture();r.stage=stage;self.route(r).abort.assert_called_once()

    def test_changed_state_preserved_cleanup_never_swaps_back(self):
        r=self.run_fixture();self.route(r)
        r.opener.opener.state=swapped();r.opener.opener.state['world']['inventory']['pocket']['1']['count']=98
        r.normal=lambda:r.inspect(r.state())
        self.assertEqual(self.execute(r),1)
        self.assertEqual(r.report['last_public']['inventory']['pocket']['1']['count'],98)
        self.assertTrue(r.report['ended_offline'])
        self.assertEqual(r.opener.opener.posts,[p.ORIGIN+'/api/logout'])
        self.assertEqual(sum(v['path']==p.MOVE for v in r.report['requests']),1)

    def test_confirmed_state_cannot_revert_or_refresh_generation(self):
        for change in ('revert','generation'):
            r=self.run_fixture();self.route(r);r.report['after_public']=p.reward.public_snapshot(swapped())
            r.opener.opener.state=swapped()
            if change=='revert':r.opener.opener.state['world']['pets']=online()['world']['pets']
            else:r.opener.opener.state['world']['pets']['1:19']['generation']=90
            with self.subTest(change=change),self.assertRaises(Exception):r.inspect(r.state())

    def test_cleanup_unknown_close_never_retries_and_redacts(self):
        r=self.run_fixture();r.opener.opener.fail_post=True;r.normal=Mock(side_effect=OSError('token=private'))
        self.assertEqual(self.execute(r),1);self.assertTrue(r.report['root_action_required'])
        with self.assertRaises(Exception):r.cleanup()
        self.assertEqual(r.opener.opener.posts,[p.ORIGIN+'/api/logout'])
        self.assertNotIn('token=private',json.dumps(r.report));self.assertNotIn('synthetic-token-only',json.dumps(r.report))

    def test_cleanup_after_config_rechecks_role_epoch_retry(self):
        for change in ('epoch','retry','name','type'):
            r=self.run_fixture();original=r.opener.opener.open
            def altered(req,*args,**kwargs):
                result=original(req,*args,**kwargs)
                if req.full_url.endswith('/api/config'):
                    s=r.opener.opener.state
                    if change in ('epoch','retry'):s[change]=9
                    else:s['world']['player'][change]='other' if change=='name' else 1
                return result
            r.opener.opener.open=altered
            with self.subTest(change=change),self.assertRaises(Exception):r.cleanup()
            self.assertEqual(r.opener.opener.posts,[])

    def test_closed_cleanup_zero_config_and_shared_close_budget(self):
        r=self.run_fixture();r.opener.opener.state=f.closed();r.budget.used.add('close');r.cleanup()
        self.assertEqual(r.opener.opener.gets,[]);self.assertEqual(r.opener.opener.posts,[])
        for a,b in (('/api/logout','/api/characters/cancel'),('/api/characters/cancel','/api/logout')):
            budget=p.Budget();budget.claim(a)
            with self.assertRaises(Exception):budget.claim(b)

    def test_unknown_existing_session_no_journal_browser(self):
        r=self.run_fixture();r.owned=False;r.epoch=None;r.baseline=None;r.stage='preflight'
        r.journal=Mock(side_effect=AssertionError('must not read'))
        self.assertEqual(self.execute(r),1);r.journal.assert_not_called();self.assertIsNone(r.browser)

    def test_fixed_reward_operation_and_end_source_check(self):
        r=self.run_fixture()
        with patch.object(p.base.Run,'journal',return_value=({'different':1},'x')):
            with self.assertRaises(Exception):r.journal(6)
        r.initial_operation={'immutable':1};r.journal=Mock(return_value=({'immutable':2},'x'))
        r.normal=Mock(side_effect=RuntimeError('private'))
        with patch.object(p,'unchanged',side_effect=AssertionError('source changed')):
            self.assertEqual(self.execute(r),1)
        self.assertTrue(r.report['ended_offline']);self.assertIn('reward_integrity_error',r.report)
        self.assertFalse(r.report['source_hashes_stable'])

    def test_actual_static_and_move_http_body_are_independent_evidence(self):
        r=self.run_fixture();r.source={'web/pet-ui.js':hashlib.sha256(b'expected').hexdigest()}
        r.response(SimpleNamespace(url=p.ORIGIN+'/pet-ui.js',status=200,body=lambda:b'changed'))
        self.assertEqual(r.report['errors'],[dict(source='asset_fingerprint')])
        r=self.run_fixture();r.move_intent=body();raw=json.dumps(swapped()['world']['pet_operation']).encode()
        r.response(SimpleNamespace(url=p.ORIGIN+p.MOVE,status=200,body=lambda:raw))
        self.assertEqual(r.report['responses'][-1]['body_sha256'],hashlib.sha256(raw).hexdigest())
        self.assertEqual(r.report['responses'][-1]['body'],swapped()['world']['pet_operation'])
        r.response(SimpleNamespace(url=p.ORIGIN+p.MOVE,status=409,body=lambda:b'{"error":"private"}'))
        self.assertNotIn('private',json.dumps(r.report))

    def test_inert_import_help_digest_and_no_restart_or_target_options(self):
        with patch.object(p.menu.urllib.request,'build_opener',side_effect=AssertionError('no transport')):
            spec=importlib.util.spec_from_file_location('t304_import',SOURCE)
            module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
            self.assertTrue(callable(module.main))
        for args in ([],['--allow-pocket-swap'],['--exclusive-root-lease'],
                     ['--print-source-digest','--allow-pocket-swap'],['--allow-pocket-swap']*2):
            with self.subTest(args=args),patch.object(p,'hashes') as hashes,patch.object(p,'Run') as run:
                with self.assertRaises(Exception):p.main(args)
                hashes.assert_not_called();run.assert_not_called()
        with patch.object(p,'hashes',return_value={'offline':'only'}),patch.object(p,'Run') as run,contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(p.main(['--print-source-digest']),0);run.assert_not_called()
        with patch.object(p,'hashes') as hashes,contextlib.redirect_stdout(io.StringIO()),self.assertRaises(SystemExit) as done:p.main(['--help'])
        self.assertEqual(done.exception.code,0);hashes.assert_not_called()
        for flag in ('--fresh-start','--source-slot','--target-slot','--url','--sql','--journal','--gateway-pid','--restore','--retry'):
            with contextlib.redirect_stderr(io.StringIO()),self.assertRaises(SystemExit):p.parser().parse_args([flag])

    def test_output_rejects_existing_wrong_directory_and_traversal(self):
        for path in ('var/t304','var/t304/pet-pocket-swap-../escape','/tmp/pet-pocket-swap-x','var/t292-pet-pocket-move-new'):
            with self.subTest(path=path),self.assertRaises(Exception):p.fresh_output(path)
        with patch.object(Path,'exists',return_value=True),self.assertRaises(Exception):p.fresh_output('var/t304/pet-pocket-swap-used')
        with patch.object(Path,'is_symlink',return_value=True),self.assertRaises(Exception):p.fresh_output('var/t304/pet-pocket-swap-new')
        text=SOURCE.read_text();self.assertNotIn('move.Run.normal(',text);self.assertNotIn('passive.Run.normal(',text)
        self.assertNotIn('.live.post(',text);self.assertNotIn('dispatchEvent(',text);self.assertNotIn('route.fulfill',text)

    def test_historical_sources_use_archived_git_not_current_files(self):
        names=['tools/check_pet_pocket_save.py','tools/pet_pocket_save_model.py','docs/tasks/T300-pet-pocket-save-driver.md']
        source={n:hashlib.sha256(b'historical').hexdigest() for n in names}
        report=dict(source_sha256_start=source,source_sha256_end=source,source_commit_attested=p.SAVE_COMMIT,source_digest=p.digest(source))
        def git(args,**kwargs):
            self.assertIn(p.SAVE_COMMIT,args[-1]);return '\n'.join(names) if args[1]=='ls-tree' else b'historical'
        with patch.object(p.observe.subprocess,'check_output',side_effect=git):self.assertEqual(p.historical_save_sources(report),source)
        with patch.object(p.observe.subprocess,'check_output',side_effect=lambda args,**kwargs:'\n'.join(names) if args[1]=='ls-tree' else b'changed'):
            with self.assertRaises(Exception):p.historical_save_sources(report)

    def test_actual_pinned_archives_pure_comparison_not_new_sql(self):
        # Public repository evidence only. Explicit whitelist excludes runtime/config/cache.
        allowed={p.ROOT/name for name in (*p.PINS,p.passive.PRIOR)}
        def read(path,limit):
            self.assertIn(path,allowed)
            raw=path.read_bytes();self.assertLessEqual(len(raw),limit);return raw
        with patch.object(p.creation,'read_regular',side_effect=read):
            result=p.pinned_history()
            self.assertEqual(result['save']['comparison']['state'],'compared_fields_match')
            self.assertEqual(result['save']['persistence'],'partial_field_observation')
            raws={name:read(p.ROOT/name,4*1024*1024) for name in p.PINS}
            for name in p.PINS:
                wrong=dict(raws);wrong[name]+=b' '
                with self.subTest(name=name),self.assertRaises(Exception):p.pinned_history(wrong)

    def test_source_closure_and_required_tracked_new_files(self):
        raw=b'synthetic source'
        with patch.object(p.passive,'hashes',return_value={'older':'hash'}),patch.object(p.creation,'read_regular',return_value=raw),patch.object(p,'PINS',{name:hashlib.sha256(raw).hexdigest() for name in p.PINS}):
            result=p.hashes()
            self.assertTrue(set(p.OWN)|set(p.PINS) <= result.keys())
        names=set(p.OWN)|set(p.PINS)
        with patch.object(p.passive,'tool_tree_sources',return_value={n:'h' for n in names}):
            self.assertEqual(set(p.tool_tree_sources({},'a'*40)),names)
        for name in names:
            with patch.object(p.passive,'tool_tree_sources',return_value={n:'h' for n in names-{name}}),self.assertRaises(Exception):
                p.tool_tree_sources({},'a'*40)
        with self.assertRaises(Exception):
            p.Run(None,{},'a'*40,'b'*64,18,17,1,'c'*40,{},history=history(),fresh_start=True)

    def test_main_frozen_closed_path_and_no_other_mode(self):
        args=['--exclusive-root-lease','--allow-pocket-swap','--source-commit','a'*40,
              '--source-digest','b'*64,'--loaded-gateway-commit','c'*40,'--expected-offline-epoch','18',
              '--expected-close-epoch','17','--expected-zone-connections','1','--output','var/t304/pet-pocket-swap-unit']
        hist=history();hist['reentry']['protected_full_public_row_sha256']='d'*64;hist['save']={'comparison':{}}
        with patch.object(p,'hashes',return_value={}),patch.object(p,'digest',return_value='b'*64),patch.object(p.selection,'commit',return_value='a'*40),patch.object(p.move,'ui_sources'),patch.object(p,'tool_tree_sources',return_value={}),patch.object(p.observe,'loaded_gateway_sources',return_value={}),patch.object(p,'pinned_history',return_value=hist),patch.object(p,'historical_save_sources',return_value={}),patch.object(p.reentry,'pinned_creation',return_value='d'*64),patch.object(p,'fresh_output',return_value=Mock()),patch.object(p,'Run') as run:
            run.return_value.execute.return_value=0
            self.assertEqual(p.main(args),0);run.assert_called_once()
        for value in ('0','2'):
            bad=list(args);bad[bad.index('--expected-zone-connections')+1]=value
            with patch.object(p,'hashes') as hashes,self.assertRaises(Exception):p.main(bad)
            hashes.assert_not_called()

    def test_full_normal_ui_through_real_guard_with_mock_transport(self):
        r=self.run_fixture();r.owned=False;r.epoch=None;r.stage='preflight';r.close_observation=None;r.baseline=None
        r.opener.opener.state=f.closed(6,5)
        r.journal=Mock(return_value=({'immutable':'original'},'a'*64));r.shot=Mock()
        r.report['cancel_zero_post']=False;r.budget=p.Budget()
        selected={'source':'','target':'','cancelled':False}
        class Element:
            def __init__(self,selector):self.selector=selector
            def check(self):pass
            def select_option(self,value):
                selected['source' if self.selector.endswith('source') else 'target']=value
                selected['cancelled']=False
            def get_by_role(self,*args,**kwargs):return self
            def click(self):
                if self.selector=='#pet-move-cancel':selected['cancelled']=True;return
                path={'#character-login':'/api/login','#character-selection':'/api/characters/select',
                      '#pet-move-confirm':p.MOVE,'#live-disconnect':'/api/logout'}[self.selector]
                payload={'/api/login':{'select_character':True},'/api/characters/select':dict(ID,slot=1,name='1707120701'),p.MOVE:body(),'/api/logout':{}}[path]
                route=Mock(request=SimpleNamespace(method='POST',url=p.ORIGIN+path,post_data_json=payload))
                r.guard(route)
                if not route.continue_.called:raise AssertionError('Mock route blocked')
                if path=='/api/login':
                    s=online();s.update(phase='selecting',ready=False,world=None,latest=[],character_selection=dict(ID,status='waiting'),starter_reward=f.reward_summary(False,selecting=True))
                    s['transport']={'zone_connections':0}
                    s['packet_counts']={k:v for k,v in s['packet_counts'].items() if not k.startswith('zone:') and not k.endswith(':6')}
                elif path=='/api/characters/select':s=online()
                elif path==p.MOVE:s=swapped()
                else:s=f.closed();s['packet_counts']=swapped()['packet_counts']
                r.opener.opener.state=s
                r.response(SimpleNamespace(url=p.ORIGIN+path,status=200,body=lambda:json.dumps(s['world']['pet_operation']).encode()))
        class Page:
            def set_default_timeout(self,*args):pass
            def on(self,*args):pass
            def goto(self,*args):
                r.report['responses'].append(dict(path='/api/events',status=200))
                r.report['assets'].update({k:'h' for k in p.REQUIRED_STATIC})
            def wait_for_function(self,*args,**kwargs):pass
            def wait_for_timeout(self,*args):pass
            def evaluate(self,*args,**kwargs):
                s=r.state();op=s['world']['pet_operation'];cancel=selected['cancelled']
                return dict(epoch=7,ready=True,same_world=True,busy=False,source=selected['source'],target=selected['target'],
                    confirm_disabled=cancel,cancel_disabled=cancel,operation=op,pets=s['world']['pets'],
                    preview='交换双方：槽 19「合成源」→ 槽 3；槽 3「合成目标」→ 槽 19。',
                    status='服务器已确认' if op else '已取消选择，未发送请求' if cancel else '')
            def locator(self,selector):return Element(selector)
            def expect_response(self,*args,**kwargs):return contextlib.nullcontext(SimpleNamespace(value=SimpleNamespace(status=200)))
        context=Mock();context.new_page.return_value=Page()
        browser=Mock(version='synthetic-browser');browser.new_context.return_value=context
        playwright=Mock();playwright.chromium.launch.return_value=browser
        api=SimpleNamespace(sync_playwright=lambda:SimpleNamespace(start=lambda:playwright))
        with patch.dict('sys.modules',{'playwright.sync_api':api}),patch.object(p.reentry,'lobby',return_value=ID):
            # Invoke the real normal flow. execute's source-end bytes are separately tested.
            r.normal()
        self.assertEqual(r.report['status'],'observed');self.assertTrue(r.report['cancel_zero_post'])
        self.assertEqual([v['path'] for v in r.report['requests'] if v['method']=='POST'],
                         ['/api/login','/api/characters/select',p.MOVE,'/api/logout'])
        self.assertEqual(r.shot.call_count,3)
        self.assertEqual(r.report['after_public']['pets']['1:19']['record_hex'][4:],body()['expected_target']['record_hex'][4:])
        self.assertTrue(r.report['ended_offline']);self.assertTrue(r.report['original_reward_unchanged'])


if __name__=='__main__':unittest.main()
