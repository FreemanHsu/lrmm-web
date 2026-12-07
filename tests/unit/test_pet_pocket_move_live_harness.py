"""T292 offline synthetic mocks. No runtime/config/network/process/browser IO."""
import _paths
import contextlib
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import struct
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
from pet_lifecycle import PetLifecycle
from owner_pet_session import _rows
from test_pet_pocket_move import packet
import test_pet_revive_read_live_harness as fixtures

SOURCE = Path(__file__).resolve().parents[1]/'browser/test_pet_pocket_move_live.py'
spec = importlib.util.spec_from_file_location('t292_test',SOURCE)
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)
ID = dict(epoch=7,selection_id=1)


def online():
    s = fixtures.online()
    life = PetLifecycle(7)
    for slot,(resource,level) in enumerate([(208,16)]*3+[(341,38),(327,38),(278,35)]):
        body = bytearray(packet(slot=slot,variant=1,count=0))
        struct.pack_into('<H',body,3,resource)
        struct.pack_into('<H',body,36,level)
        life.apply(bytes(body),7,slot+1)
    s['world']['pets'] = _rows(life.snapshot()['records'])
    for slot,(item,count) in enumerate(p.ITEMS):
        s['world']['inventory']['pocket'][str(slot)] = dict(slot=slot,item=item,count=count,duration=10800 if slot == 0 else 0)
    s['packet_counts'].update({'zone:receive:103':6})
    return s


def body(s=None):
    s = online() if s is None else s
    return dict(epoch=7,request_id='synthetic-move-once',source_slot=0,target_slot=19,
                expected_source=p.copy(s['world']['pets']['1:0']),expected_target=None)


def moved():
    s = online()
    before = s['world']['pets'].pop('1:0')
    raw = bytearray.fromhex(before['record_hex']);raw[1] = 19
    life = PetLifecycle(7);life.apply(b'\x67'+raw,7,1)
    row = _rows(life.snapshot()['records'])['1:19'];row['generation'] = 7
    s['world']['pets']['1:19'] = row
    s['world']['pet_operation'] = dict(kind='pet_pocket_move',epoch=7,request_id=body()['request_id'],
        source_slot=0,target_slot=19,source_generation=before['generation'],target_generation=None,status='confirmed')
    s['packet_counts'].update({'zone:send:131':1,'zone:receive:145':1,'zone:receive:103':7})
    return s


class HarnessTests(unittest.TestCase):
    def setUp(self):
        self.stack = contextlib.ExitStack();self.addCleanup(self.stack.close)
        for name in ('socket.socket','socket.create_connection','subprocess.Popen','urllib.request.urlopen'):
            self.stack.enter_context(patch(name,side_effect=AssertionError('forbidden real IO')))
        self.stack.enter_context(patch.object(p.creation,'read_regular',side_effect=AssertionError('forbidden runtime read')))
        self.stack.enter_context(patch.object(p.helper,'static_paths',return_value={'/','/pet-ui.js'}))
        self.stack.enter_context(patch.object(p.menu.urllib.request,'build_opener',return_value=Mock()))
        self.stack.enter_context(patch.object(p,'unchanged'))

    def run_fixture(self):
        r = p.Run(Path('/synthetic/var/t292-pet-pocket-move-test'),{},'a'*40,'b'*64,6,5,1,'c'*40,{})
        r.epoch,r.identity,r.stage,r.owned = 7,p.copy(ID),'submit',True
        r.save = Mock();r.record = Mock()
        opener = fixtures.FakeOpener();opener.state = online()
        r.opener = p.base.BoundedOpener(opener)
        r.state = lambda:p.copy(opener.state)
        r.close_observation = (7,7,1)
        r.baseline = p.initial_assets(opener.state,7)
        r.report['cancel_zero_post'] = True
        return r

    def execute(self,r):
        with contextlib.redirect_stdout(io.StringIO()):return r.execute()

    def route(self,r,b=None,path=p.MOVE):
        route = Mock(request=SimpleNamespace(method='POST',url=p.ORIGIN+path,post_data_json=body() if b is None else b))
        r.guard(route)
        return route

    def test_fresh_full_initial_snapshot_and_current_record_integrity(self):
        s = online();self.assertEqual(len(p.initial_assets(s,7)['pets']),6)
        mutations = [('record_hex','00'*120),('raw_hash','f'*64),('generation',True),
                     ('provenance','conversion'),('stats_current',False),('projection_revision',1),('hp',True)]
        for key,value in mutations:
            bad = p.copy(s);bad['world']['pets']['1:0'][key] = value
            with self.subTest(key=key),self.assertRaises(Exception):p.initial_assets(bad,7)
        for key,value in [('gold',1),('type',True),('name','old-role')]:
            bad=p.copy(s);bad['world']['player'][key]=value
            with self.subTest(key=key),self.assertRaises(Exception):p.initial_assets(bad,7)
        bad=p.copy(s);bad['world']['inventory']['pocket']['1']['count']=98
        with self.assertRaises(Exception):p.initial_assets(bad,7)
        bad=p.copy(s);bad['world']['pets']['1:19']=bad['world']['pets'].pop('1:5')
        with self.assertRaises(Exception):p.initial_assets(bad,7)

    def test_full_exact_before_after_and_all_118_non_address_bytes(self):
        a = p.initial_assets(online(),7);b = p.reward.public_snapshot(moved())
        p.compare_assets(a,b,moved=True)
        for i in range(2,120):
            bad = p.copy(b);raw = bytearray.fromhex(bad['pets']['1:19']['record_hex']);raw[i] ^= 1
            life=PetLifecycle(7);life.apply(b'\x67'+raw,7,1)
            row=_rows(life.snapshot()['records'])['1:19'];row['generation']=7
            bad['pets']['1:19']=row
            with self.subTest(byte=i),self.assertRaises(Exception):p.compare_assets(a,bad,moved=True)
        for section in ('player','inventory','skills','skill_points','quests'):
            bad=p.copy(b)
            if section=='player':bad[section]['cell']=[99,99]
            elif section=='inventory':bad[section]['pocket']['0']['count']=0
            elif section=='skill_points':bad[section]=1
            elif section=='skills':bad[section]=[{}]
            else:bad[section]={'unexpected':1}
            with self.subTest(section=section),self.assertRaises(Exception):p.compare_assets(a,bad,moved=True)
        bad=p.copy(b);bad['pets']['1:1']['level']=17
        with self.assertRaises(Exception):p.compare_assets(a,bad,moved=True)
        bad=p.copy(b);bad['pets']['1:19']['generation']=1
        with self.assertRaises(Exception):p.compare_assets(a,bad,moved=True)

    def test_source_removal_alone_is_only_pending_not_success(self):
        a=p.initial_assets(online(),7);b=p.copy(a);del b['pets']['1:0']
        p.compare_assets(a,b,partial=True)
        with self.assertRaises(Exception):p.compare_assets(a,b,moved=True)
        bad=p.copy(a);bad['pets']['1:19']=p.reward.public_snapshot(moved())['pets']['1:19']
        with self.assertRaises(Exception):p.compare_assets(a,bad,partial=True)

    def test_authoritative_receipt_two_receive_deltas_required(self):
        a=p.initial_assets(online(),7);s=moved()
        proof=p.confirmed(s,a,body(),online()['packet_counts'])
        self.assertFalse(proof['raw_wire_capture'])
        for key,value in [('status','pending'),('status','conflict'),('request_id','old-id'),('target_slot',18),('source_generation',2),('target_generation',1)]:
            bad=p.copy(s);bad['world']['pet_operation'][key]=value
            with self.subTest(key=key,value=value),self.assertRaises(Exception):p.confirmed(bad,a,body(),online()['packet_counts'])
        for key in ('zone:send:131','zone:receive:145','zone:receive:103'):
            bad=p.copy(s);bad['packet_counts'][key]-=1
            with self.subTest(key=key),self.assertRaises(Exception):p.confirmed(bad,a,body(),online()['packet_counts'])

    def test_guard_exact_once_consumed_before_unknown_response(self):
        r=self.run_fixture();route=self.route(r)
        route.continue_.assert_called_once();self.assertIn(p.MOVE,r.budget.used)
        self.route(r).abort.assert_called_once()
        self.assertEqual(len(r.report['requests']),1)
        self.assertEqual(r.report['move_intent'],body())

    def test_guard_rejects_changed_source_target_epoch_and_nested_bool(self):
        for change in ('epoch','target','source','bool','cancel'):
            r=self.run_fixture();b=body()
            if change=='epoch':r.opener.opener.state['epoch']=8
            elif change=='target':r.opener.opener.state['world']['pets']['1:19']=p.copy(b['expected_source'])
            elif change=='source':r.opener.opener.state['world']['pets']['1:0']['generation']=2
            elif change=='bool':b['expected_source']['variant']=True
            else:r.report['cancel_zero_post']=False
            with self.subTest(change=change):
                self.route(r,b).abort.assert_called_once();self.assertNotIn(p.MOVE,r.budget.used)

    def test_allowlist_no_extra_actions_or_payload_fields(self):
        for path in ('/api/move','/api/pets/summon','/api/pets/recall','/api/pets/revive/open',
                     '/api/pets/revive','/api/npc/starter-reward','/api/inventory/move','/api/resync'):
            r=self.run_fixture();r.state=Mock(side_effect=AssertionError('must not read'))
            self.route(r,path=path).abort.assert_called_once();r.state.assert_not_called()
        for key,value in [('source_slot',1),('target_slot',0),('expected_target',{}),('request_id',p.base.REWARD_ID),('count',1)]:
            r=self.run_fixture();b=body();b[key]=value
            with self.subTest(key=key):self.route(r,b).abort.assert_called_once()
        for stage in ('preview','cancel_preview','logout'):
            r=self.run_fixture();r.stage=stage
            self.route(r).abort.assert_called_once()

    def test_only_entry_and_unique83_game_transmit_allowed(self):
        p.audit(moved(),True,complete=True)
        for opcode in (114,155,159,139,140,166,131):
            s=moved();s['packet_counts'][f'zone:send:{opcode}']=2 if opcode==131 else 1
            with self.subTest(opcode=opcode),self.assertRaises(Exception):p.audit(s,True)

    def test_failure_preserves_changed_assets_and_closes_without_second_move(self):
        r=self.run_fixture();self.route(r)
        r.opener.opener.state=moved();r.opener.opener.state['world']['inventory']['pocket']['1']['count']=98
        r.normal=lambda:r.inspect(r.state())
        self.assertEqual(self.execute(r),1)
        self.assertEqual(r.report['last_public']['inventory']['pocket']['1']['count'],98)
        self.assertTrue(r.report['ended_offline'])
        self.assertEqual(r.opener.opener.posts,[p.ORIGIN+'/api/logout'])
        self.assertEqual(sum(v['path']==p.MOVE for v in r.report['requests']),1)

    def test_cleanup_unknown_close_not_retried_and_errors_redacted(self):
        r=self.run_fixture();r.opener.opener.fail_post=True
        r.normal=Mock(side_effect=OSError('token=secret-private-url'))
        self.assertEqual(self.execute(r),1)
        self.assertTrue(r.report['root_action_required'])
        with self.assertRaises(Exception):r.cleanup()
        self.assertEqual(r.opener.opener.posts,[p.ORIGIN+'/api/logout'])
        self.assertNotIn('secret-private-url',json.dumps(r.report))
        self.assertNotIn('synthetic-token-only',json.dumps(r.report))

    def test_cleanup_never_adopts_other_epoch_or_role(self):
        for change in ('epoch','retry','role'):
            r=self.run_fixture()
            if change=='role':r.opener.opener.state['world']['player']['type']=1
            else:r.opener.opener.state[change]=8 if change=='epoch' else 1
            with self.subTest(change=change),self.assertRaises(Exception):r.cleanup()
            self.assertEqual(r.opener.opener.posts,[])

    def test_already_closed_cleanup_zero_config_and_zero_post(self):
        r=self.run_fixture();r.opener.opener.state=fixtures.closed();r.budget.used.add('close')
        r.cleanup()
        self.assertEqual(r.opener.opener.gets,[]);self.assertEqual(r.opener.opener.posts,[])

    def test_unknown_existing_session_never_opens_browser_or_journal(self):
        r=self.run_fixture();r.owned=False;r.epoch=None;r.baseline=None;r.stage='preflight'
        r.journal=Mock(side_effect=AssertionError('must not read'))
        self.assertEqual(self.execute(r),1)
        r.journal.assert_not_called();self.assertIsNone(r.browser)
        self.assertEqual(r.report['requests'],[])

    def test_import_is_inert_under_forbidden_io(self):
        with patch.object(p.menu.urllib.request,'build_opener',side_effect=AssertionError('must not build transport')):
            spec=importlib.util.spec_from_file_location('t292_import_check',SOURCE)
            module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
            self.assertTrue(callable(module.main))

    def test_source_failure_is_retained_at_end_and_close_is_still_owned(self):
        r=self.run_fixture();r.normal=Mock(side_effect=RuntimeError('private-message'))
        with patch.object(p,'unchanged',side_effect=AssertionError('changed-private-source')):
            self.assertEqual(self.execute(r),1)
        self.assertTrue(r.report['ended_offline']);self.assertFalse(r.report['source_hashes_stable'])
        self.assertNotIn('private',json.dumps(r.report))

    def test_permanent_reward_operation_requires_tombstone_and_exact_watermark(self):
        op={'request':{'request_id':p.base.REWARD_ID},'delivery':{'state':'may_have_sent','reason':None},
            'baseline':{'snapshot':{'identity':{'slot':1,'name':'1707120701','type':0}}},
            'postcondition':{k:{'state':'visible_targets_match','snapshot':{'epoch':2}} for k in ('destination_entry','reentry')}}
        checked={'epoch_high_water':6,'tombstone':p.base.REWARD_ID,'operations':[op]}
        with patch.object(p.observe,'validate_journal',return_value=checked):
            self.assertEqual(p.base.journal_operation({},6),op)
            checked['tombstone']=None
            with self.assertRaises(Exception):p.base.journal_operation({},6)
            checked['tombstone']=p.base.REWARD_ID
            with self.assertRaises(Exception):p.base.journal_operation({},7)
            checked['operations'].append(p.copy(op))
            with self.assertRaises(Exception):p.base.journal_operation({},6)

    def test_main_guards_and_digest_are_inert(self):
        for args in ([],['--allow-pocket-move'],['--exclusive-root-lease'],
                     ['--print-source-digest','--allow-pocket-move'],['--allow-pocket-move']*2):
            with self.subTest(args=args),patch.object(p,'hashes') as hashes,patch.object(p,'Run') as run:
                with self.assertRaises(Exception):p.main(args)
                hashes.assert_not_called();run.assert_not_called()
        with patch.object(p,'hashes',return_value={'offline':'only'}),patch.object(p,'Run') as run,contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(p.main(['--print-source-digest']),0);run.assert_not_called()
        with patch.object(p,'hashes') as hashes,contextlib.redirect_stdout(io.StringIO()),self.assertRaises(SystemExit) as done:
            p.main(['--help'])
        self.assertEqual(done.exception.code,0);hashes.assert_not_called()

    def test_main_valid_frozen_closed_and_fresh_routes_no_real_io(self):
        common=['--exclusive-root-lease','--allow-pocket-move','--source-commit','a'*40,
                '--source-digest','b'*64,'--loaded-gateway-commit','c'*40,
                '--expected-offline-epoch','13','--output','var/t292-pet-pocket-move-unit']
        for suffix in (['--expected-close-epoch','12','--expected-zone-connections','1'],
                       ['--fresh-start','--expected-zone-connections','0']):
            with patch.object(p,'hashes',return_value={}),patch.object(p,'digest',return_value='b'*64),patch.object(p.selection,'commit',return_value='a'*40),patch.object(p,'ui_sources') as ui,patch.object(p,'tool_tree_sources',return_value={}),patch.object(p.observe,'loaded_gateway_sources',return_value={'gateway/pet_pocket_move.py':'x'}),patch.object(p.reentry,'pinned_creation',return_value='d'*64),patch.object(p,'fresh_output',return_value=Mock()),patch.object(p,'Run') as run:
                run.return_value.execute.return_value=0
                self.assertEqual(p.main(common+suffix),0);ui.assert_called_once();run.assert_called_once()
        with patch.object(p,'hashes') as hashes,self.assertRaises(Exception):
            p.main(common+['--fresh-start','--expected-close-epoch','12','--expected-zone-connections','0'])
        hashes.assert_not_called()

    def test_tool_tree_byte_mismatch_and_required_tracked_files_fail_closed(self):
        names=['tests/browser/test_pet_pocket_move_live.py','tests/unit/test_pet_pocket_move_live_harness.py',
               'web/pet-ui.js','web/index.html','gateway/pet_pocket_move.py','gateway/pet_pocket_move_session.py']
        source={name:hashlib.sha256(b'right').hexdigest() for name in names}
        def git(args,**kwargs):return '\n'.join(names) if args[1]=='ls-tree' else b'right'
        with patch.object(p.observe.subprocess,'check_output',side_effect=git):
            self.assertEqual(p.tool_tree_sources(source,'a'*40),source)
        with patch.object(p.observe.subprocess,'check_output',side_effect=lambda args,**kwargs:'\n'.join(names) if args[1]=='ls-tree' else b'changed'):
            with self.assertRaises(Exception):p.tool_tree_sources(source,'a'*40)
        with patch.object(p.observe.subprocess,'check_output',return_value='web/index.html'):
            with self.assertRaises(Exception):p.tool_tree_sources(source,'a'*40)

    def test_confirmed_after_state_cannot_revert_or_refresh_generation(self):
        for change in ('revert','generation'):
            r=self.run_fixture();self.route(r);r.report['after_public']=p.reward.public_snapshot(moved())
            r.opener.opener.state=moved()
            if change=='revert':r.opener.opener.state['world']['pets']=online()['world']['pets']
            else:r.opener.opener.state['world']['pets']['1:19']['generation']=8
            with self.subTest(change=change),self.assertRaises(Exception):r.inspect(r.state())

    def test_missing_t290_blocks_before_any_live_object(self):
        source={('web/index.html' if v=='/' else 'web'+v):'h' for v in p.REQUIRED_STATIC}
        with patch.object(p.creation,'read_regular',return_value=b'pre-T290'):
            with self.assertRaises(Exception):p.ui_sources(source)
        for flag in ('--url','--sql','--journal','--gateway-pid','--restore','--retry'):
            with contextlib.redirect_stderr(io.StringIO()),self.assertRaises(SystemExit):p.parser().parse_args([flag,'x'])

    def test_source_chain_and_actual_loaded_response_bytes(self):
        with patch.object(p.base,'hashes',return_value={'web/pet-ui.js':'h'}),patch.object(p.creation,'read_regular',return_value=b'synthetic'):
            source=p.hashes()
        self.assertIn('tests/unit/test_pet_pocket_move_live_harness.py',source)
        self.assertIn('tests/browser/test_pet_pocket_move_live.py',source)
        r=self.run_fixture();r.source={'web/pet-ui.js':hashlib.sha256(b'expected').hexdigest()}
        r.response(SimpleNamespace(url=p.ORIGIN+'/pet-ui.js',status=200,body=lambda:b'changed'))
        self.assertEqual(r.report['actual_loaded_static_sha256']['/pet-ui.js'],hashlib.sha256(b'changed').hexdigest())
        self.assertEqual(r.report['errors'],[dict(source='asset_fingerprint')])

    def test_fresh_start_and_permanent_journal_validation_are_not_bypassed(self):
        r=self.run_fixture();r.fresh_start=True;r.close_epoch=None;r.prior_zones=0
        s=fixtures.closed(epoch=6,prior=5)
        r.journal=Mock()
        with self.assertRaises(Exception):r.offline_preflight(s)
        r.journal.assert_not_called()
        r.initial_operation={'immutable':1};r.normal=Mock(side_effect=RuntimeError('secret'))
        r.journal=Mock(return_value=({'immutable':2},'b'*64))
        self.assertEqual(self.execute(r),1)
        self.assertIn('reward_integrity_error',r.report)

    def test_output_and_own_panel_only_actions(self):
        for path in ('var/other','var/t292-pet-pocket-move-../escape','/tmp/t292-pet-pocket-move-x'):
            with self.subTest(path=path),self.assertRaises(Exception):p.fresh_output(path)
        text=SOURCE.read_text()
        self.assertIn("locator('#pet-move-panel').screenshot",text)
        self.assertNotIn('.live.post(',text);self.assertNotIn('dispatchEvent(',text)
        self.assertNotIn('route.fulfill',text);self.assertNotIn('force_own_logout',text)

    def test_full_normal_ui_through_real_guard_with_mock_transport(self):
        r=self.run_fixture();r.owned=False;r.epoch=None;r.stage='preflight';r.close_observation=None;r.baseline=None
        r.opener.opener.state=fixtures.closed(6,5)
        r.journal=Mock(return_value=({'immutable':'original'},'a'*64));r.shot=Mock()
        r.report['cancel_zero_post']=False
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
                    s=online();s.update(phase='selecting',ready=False,world=None,latest=[],character_selection=dict(ID,status='waiting'),starter_reward=fixtures.reward_summary(False,selecting=True))
                    s['transport']={'zone_connections':0}
                    s['packet_counts']={k:v for k,v in s['packet_counts'].items() if not k.startswith('zone:') and not k.endswith(':6')}
                elif path=='/api/characters/select':s=online()
                elif path==p.MOVE:s=moved()
                else:s=fixtures.closed();s['packet_counts']=moved()['packet_counts']
                r.opener.opener.state=s
                r.response(SimpleNamespace(url=p.ORIGIN+path,status=200))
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
                    preview='整只移动：槽 0「合成宠」→ 空口袋槽 19。',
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
        self.assertEqual(r.report['after_public']['pets']['1:19']['record_hex'][4:],body()['expected_source']['record_hex'][4:])
        self.assertTrue(r.report['ended_offline']);self.assertTrue(r.report['original_reward_unchanged'])


if __name__=='__main__':unittest.main()
