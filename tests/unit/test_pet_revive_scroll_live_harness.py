"""T354 synthetic offline harness. Real network/config/process/browser forbidden."""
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

SOURCE = Path(__file__).resolve().parents[1]/'browser/test_pet_revive_scroll_live.py'
spec = importlib.util.spec_from_file_location('t354_test',SOURCE)
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)
ID = dict(epoch=7,selection_id=1)


def online():
    state = fixtures.online()
    life = PetLifecycle(7)
    profiles = {1:(208,16),2:(208,16),3:(208,16),4:(327,38),5:(278,35),19:(341,38)}
    for sequence,(slot,(resource,level)) in enumerate(profiles.items(),1):
        raw = bytearray(packet(slot=slot,variant=1,count=0))
        struct.pack_into('<H',raw,3,resource)
        struct.pack_into('<H',raw,36,level)
        life.apply(bytes(raw),7,sequence)
    state['world']['pets'] = _rows(life.snapshot()['records'])
    state['world']['inventory']['pocket'] = {
        str(slot):dict(slot=slot,item=item,count=count,option=0,option_level=0,
                       duration=10800 if slot == 0 else 0,synergy=0,synergy_level=0)
        for slot,(item,count) in enumerate(p.ITEMS)}
    state['pet_revive_service']['quotes'] = []
    state.update(pet_revive_operation=None,pet_revive_scroll_operation=None,pet_revive_scroll_operations=[])
    state['packet_counts'].update({'zone:receive:102':1,'zone:receive:103':6,'zone:receive:104':1})
    return state


def body(state=None):
    state = online() if state is None else state
    return dict(epoch=7,request_id='synthetic-scroll-once',item_slot=2,pocket_slot=1,
                expected_item=p.copy(state['world']['inventory']['pocket']['2']),
                expected_source=p.copy(state['world']['pets']['1:1']),expected_gold=0)


def revived():
    state = online()
    state['world']['pets']['1:1'] = p.revived_row(state['world']['pets']['1:1'])
    state['world']['inventory']['pocket']['2']['count'] = 9
    result = dict(kind='pet_revive_scroll',epoch=7,request_id=body()['request_id'],item_slot=2,
                  pocket_slot=1,source_generation=body()['expected_source']['generation'],
                  item_count_before=10,gold_before=0,status='confirmed')
    state.update(pet_revive_scroll_operation=result,pet_revive_scroll_operations=[p.copy(result)])
    state['packet_counts'].update({'zone:send:195':1,'zone:receive:164':1,'zone:receive:133':1})
    return state


class HarnessTests(unittest.TestCase):
    def setUp(self):
        self.stack = contextlib.ExitStack();self.addCleanup(self.stack.close)
        for name in ('socket.socket','socket.create_connection','subprocess.Popen','urllib.request.urlopen'):
            self.stack.enter_context(patch(name,side_effect=AssertionError('forbidden real IO')))
        self.stack.enter_context(patch.object(p.creation,'read_regular',side_effect=AssertionError('forbidden runtime read')))
        self.stack.enter_context(patch.object(p.helper,'static_paths',return_value={'/','/pet-revive-scroll-ui.js'}))
        self.stack.enter_context(patch.object(p.menu.urllib.request,'build_opener',return_value=Mock()))
        self.stack.enter_context(patch.object(p,'unchanged'))

    def run_fixture(self):
        run = p.Run(Path('/synthetic/var/t354-pet-revive-scroll-test'),{},'a'*40,'b'*64,6,5,1,'c'*40,{})
        run.epoch,run.identity,run.stage,run.owned = 7,p.copy(ID),'submit',True
        run.save = Mock();run.record = Mock()
        opener = fixtures.FakeOpener();opener.state = online()
        run.opener = p.base.BoundedOpener(opener)
        run.state = lambda:p.copy(opener.state)
        run.close_observation = (7,7,1)
        run.baseline = p.initial_assets(opener.state,7)
        run.report['cancel_zero_post'] = True
        return run

    def route(self,run,payload=None,path=p.SCROLL):
        route = Mock(request=SimpleNamespace(method='POST',url=p.ORIGIN+path,
                                             post_data_json=body() if payload is None else payload))
        run.guard(route)
        return route

    def execute(self,run):
        with contextlib.redirect_stdout(io.StringIO()):
            return run.execute()

    def test_initial_exact_target_raw_owner_record_and_scroll_shape(self):
        state = online()
        self.assertEqual(p.initial_assets(state,7)['pets']['1:1']['resource'],208)
        edits = [('record_hex','00'*120),('raw_hash','f'*64),('generation',True),
                 ('stats_current',False),('provenance','revive'),('projection_revision',1),('hp',True)]
        for key,value in edits:
            bad=p.copy(state);bad['world']['pets']['1:1'][key]=value
            with self.subTest(key=key),self.assertRaises(Exception):p.initial_assets(bad,7)
        for key,value in [('count',9),('duration',1),('option',1),('slot',True)]:
            bad=p.copy(state);bad['world']['inventory']['pocket']['2'][key]=value
            with self.subTest(key=key),self.assertRaises(Exception):p.initial_assets(bad,7)
        for key,value in [('gold',1),('type',True),('name','wrong')]:
            bad=p.copy(state);bad['world']['player'][key]=value
            with self.subTest(key=key),self.assertRaises(Exception):p.initial_assets(bad,7)

    def test_actual_t345_sanitized_preimage_slots_and_full_origin_records(self):
        raw=(_paths.ROOT/'docs/evidence/t345-revive-quotes-live-01/report.json').read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),
                         '85abec118c7f112f9f26ec895486d8d9456ecfbdf4ca3a7477d47f245a5a1062')
        public=json.loads(raw)['before_public']
        state=online();state['epoch']=public['epoch']
        state['world'].update({k:p.copy(v) for k,v in public.items() if k!='epoch'})
        checked=p.initial_assets(state,public['epoch'])
        self.assertEqual(checked,public)
        self.assertEqual((checked['pets']['1:3']['resource'],checked['pets']['1:3']['hp']),(208,136))
        self.assertEqual((checked['pets']['1:19']['resource'],checked['pets']['1:19']['hp']),(341,689))
        after=p.copy(public);after['pets']['1:1']=p.revived_row(public['pets']['1:1'])
        after['inventory']['pocket']['2']['count']=9
        p.compare_assets(public,after,revived=True)

    def test_full_assets_only_a4_then_exact_one_scroll_difference(self):
        before=p.initial_assets(online(),7);after=p.reward.public_snapshot(revived())
        p.compare_assets(before,after,revived=True)
        partial=p.copy(before);partial['pets']['1:1']=p.copy(after['pets']['1:1'])
        p.compare_assets(before,partial,partial=True)
        with self.assertRaises(Exception):p.compare_assets(before,partial,revived=True)
        reverse=p.copy(before);reverse['inventory']['pocket']['2']['count']=9
        with self.assertRaises(Exception):p.compare_assets(before,reverse,partial=True)
        for section in ('player','inventory','pets','skills','skill_points','quests','epoch'):
            bad=p.copy(after)
            if section=='player':bad['player']['cell']=[99,99]
            elif section=='inventory':bad['inventory']['pocket']['1']['count']=98
            elif section=='pets':bad['pets']['1:2']['hp']-=1
            elif section=='skills':bad['skills']=[{}]
            elif section=='quests':bad['quests']={'unexpected':1}
            else:bad[section]=1
            with self.subTest(section=section),self.assertRaises(Exception):p.compare_assets(before,bad,revived=True)
        for key,value in [('generation',999),('raw_hash','a'*64),('origin',{}),('variant',1),('hp',0),('projection_revision',2)]:
            bad=p.copy(after);bad['pets']['1:1'][key]=value
            with self.subTest(key=key),self.assertRaises(Exception):p.compare_assets(before,bad,revived=True)
        bad=p.copy(after);bad['pets']['1:1']['stats'][11]-=1
        with self.assertRaises(Exception):p.compare_assets(before,bad,revived=True)

    def test_confirmed_receipt_requires_actual_c3_a4_85_and_complete_assets(self):
        before=p.initial_assets(online(),7);state=revived();counts=online()['packet_counts']
        self.assertFalse(p.confirmed(state,before,body(),counts)['raw_wire_capture'])
        for key in ('zone:send:195','zone:receive:164','zone:receive:133'):
            for value in (0,2):
                bad=p.copy(state);bad['packet_counts'][key]=value
                with self.subTest(key=key,value=value),self.assertRaises(Exception):p.confirmed(bad,before,body(),counts)
        for key,value in [('status','pending'),('status','rejected'),('request_id','stale'),
                          ('source_generation',999),('gold_before',1),('item_count_before',9),('item_slot',3)]:
            bad=p.copy(state);bad['pet_revive_scroll_operation'][key]=value
            with self.subTest(key=key),self.assertRaises(Exception):p.confirmed(bad,before,body(),counts)
        bad=p.copy(state);bad['pet_revive_scroll_operations'].append(p.copy(bad['pet_revive_scroll_operation']))
        with self.assertRaises(Exception):p.confirmed(bad,before,body(),counts)

    def test_allowlist_rejects_extra_actions_foreign_urls_stages_and_fields(self):
        baseline=p.initial_assets(online(),7)
        self.assertTrue(p.permitted('POST',p.ORIGIN+p.SCROLL,{},'submit',True,body(),ID,baseline))
        for path in ('/api/move','/api/pets/summon','/api/pets/recall','/api/pets/move',
                     '/api/pets/revive/open','/api/pets/revive/one','/api/npc/starter-reward',
                     '/api/inventory/move','/api/resync'):
            run=self.run_fixture();run.state=Mock(side_effect=AssertionError('must not read'))
            self.route(run,path=path).abort.assert_called_once();run.state.assert_not_called()
        for stage in ('preview','cancel_preview','refresh','logout'):
            self.assertFalse(p.permitted('POST',p.ORIGIN+p.SCROLL,{},stage,True,body(),ID,baseline))
        for url in ('http://localhost:18800'+p.SCROLL,p.ORIGIN+p.SCROLL+'?x=1','https://example.com'+p.SCROLL):
            self.assertFalse(p.permitted('POST',url,{},'submit',True,body(),ID,baseline))
        for key,value in [('item_slot',3),('pocket_slot',2),('expected_gold',True),('count',1),('request_id',p.base.REWARD_ID)]:
            value_body=body();value_body[key]=value
            self.assertFalse(p.permitted('POST',p.ORIGIN+p.SCROLL,{},'submit',True,value_body,ID,baseline))
        value_body=body();value_body['expected_source']['variant']=True
        self.assertFalse(p.permitted('POST',p.ORIGIN+p.SCROLL,{},'submit',True,value_body,ID,baseline))

    def test_budget_consumed_before_forward_and_unknown_never_resends(self):
        run=self.run_fixture();self.route(run).continue_.assert_called_once()
        self.assertIn(p.SCROLL,run.budget.used)
        self.route(run).abort.assert_called_once()
        self.assertEqual(len(run.report['requests']),1)
        budget=p.Budget();budget.claim('/api/logout')
        with self.assertRaises(Exception):budget.claim('/api/characters/cancel')
        with self.assertRaises(Exception):budget.claim('/api/pets/revive/one')

    def test_guard_checks_fresh_assets_cancel_and_current_owner(self):
        for change in ('epoch','pet','item','cancel','reward'):
            run=self.run_fixture()
            if change=='epoch':run.opener.opener.state['epoch']=8
            elif change=='pet':run.opener.opener.state['world']['pets']['1:1']['generation']=999
            elif change=='item':run.opener.opener.state['world']['inventory']['pocket']['2']['count']=9
            elif change=='cancel':run.report['cancel_zero_post']=False
            else:
                run.initial_receipt=p.base.original_receipt(run.state())
                run.opener.opener.state['starter_reward']['operations'][0]['blocks_actions']=True
            with self.subTest(change=change):
                self.route(run).abort.assert_called_once();self.assertNotIn(p.SCROLL,run.budget.used)

    def test_audit_forbids_second_c3_npc_payment_and_other_game_sends(self):
        p.audit(revived(),True,complete=True)
        for opcode in (114,131,139,140,155,159,166,195):
            state=revived();state['packet_counts'][f'zone:send:{opcode}']=2 if opcode==195 else 1
            with self.subTest(opcode=opcode),self.assertRaises(Exception):p.audit(state,True)
        state=revived();state['packet_counts']['zone:receive:104']=2
        with self.assertRaises(Exception):p.audit(state,True)

    def test_unknown_recovery_preserves_observation_and_closes_same_owned_connection(self):
        run=self.run_fixture();self.route(run)
        state=revived();state.update(phase='reconnecting',ready=False)
        state['pet_revive_scroll_operation']['status']='unconfirmed'
        run.opener.opener.state=state
        run.normal=lambda:run.inspect(run.state())
        self.assertEqual(self.execute(run),1)
        observed=run.report['last_owned_observation']
        self.assertEqual(observed['operation']['status'],'unconfirmed')
        self.assertEqual(observed['public']['inventory']['pocket']['2']['count'],9)
        self.assertTrue(run.report['ended_offline'])
        self.assertEqual(run.opener.opener.posts,[p.ORIGIN+'/api/logout'])
        self.assertEqual(sum(r['path']==p.SCROLL for r in run.report['requests']),1)

    def test_ui_failure_after_c3_preserves_cleanup_first_get_confirmed_or_partial(self):
        for partial in (False,True):
            with self.subTest(partial=partial):
                run=self.run_fixture()
                final=revived()
                if partial:
                    final['world']['inventory']['pocket']['2']['count']=10
                    final['packet_counts'].pop('zone:receive:133')
                    final['pet_revive_scroll_operation']['status']='pending'
                    final['pet_revive_scroll_operations'][0]['status']='pending'
                    final.update(ready=False,phase='reconnecting')
                def fail_after_dispatch():
                    self.route(run).continue_.assert_called_once()
                    self.assertEqual(run.report['last_owned_observation']['public']['inventory']['pocket']['2']['count'],10)
                    self.assertIsNone(run.report['last_owned_observation']['operation'])
                    run.opener.opener.state=p.copy(final)
                    # Same control flow as click/expect_response failure: no
                    # inspect call occurs between server handling and cleanup.
                    raise OSError('synthetic private response timeout')
                run.normal=fail_after_dispatch
                self.assertEqual(self.execute(run),1)
                observed=run.report['last_owned_observation']
                self.assertEqual(observed['public']['inventory'],final['world']['inventory'])
                self.assertEqual(observed['public']['pets'],final['world']['pets'])
                self.assertEqual(observed['operation'],final['pet_revive_scroll_operation'])
                self.assertEqual(observed['packet_counts'],final['packet_counts'])
                self.assertEqual(observed['ready'],final['ready'])
                self.assertEqual(run.report['status'],'failed')
                self.assertNotIn('after_public',run.report)
                self.assertTrue(run.report['ended_offline'])
                self.assertEqual(run.opener.opener.posts,[p.ORIGIN+'/api/logout'])
                self.assertEqual([r['path'] for r in run.report['requests']],[p.SCROLL,'/api/logout'])
                self.assertNotIn('private response timeout',json.dumps(run.report))

    def test_cleanup_first_get_does_not_record_or_close_replacement_owner(self):
        for change in ('epoch','retry','name','type','map'):
            with self.subTest(change=change):
                run=self.run_fixture()
                self.route(run).continue_.assert_called_once()
                before=p.copy(run.report['last_owned_observation'])
                replacement=revived()
                if change in ('epoch','retry'):replacement[change]+=1
                elif change=='map':replacement['world']['map']='111'
                else:replacement['world']['player'][change]='other' if change=='name' else 1
                run.opener.opener.state=replacement
                run.normal=Mock(side_effect=OSError('synthetic response timeout'))
                self.assertEqual(self.execute(run),1)
                self.assertEqual(run.report['last_owned_observation'],before)
                self.assertTrue(run.report['root_action_required'])
                self.assertEqual(run.opener.opener.posts,[])

    def test_cleanup_never_adopts_new_epoch_role_or_retries_unknown_close(self):
        for change in ('epoch','retry','type'):
            run=self.run_fixture()
            if change=='type':run.opener.opener.state['world']['player']['type']=1
            else:run.opener.opener.state[change]=8 if change=='epoch' else 1
            with self.subTest(change=change),self.assertRaises(Exception):run.cleanup()
            self.assertEqual(run.opener.opener.posts,[])
        run=self.run_fixture();run.opener.opener.fail_post=True
        run.normal=Mock(side_effect=OSError('token=private-secret'))
        self.assertEqual(self.execute(run),1)
        self.assertTrue(run.report['root_action_required'])
        with self.assertRaises(Exception):run.cleanup()
        self.assertEqual(run.opener.opener.posts,[p.ORIGIN+'/api/logout'])
        self.assertNotIn('private-secret',json.dumps(run.report))
        self.assertNotIn('synthetic-token-only',json.dumps(run.report))

    def test_help_import_and_authorization_gates_inert(self):
        with patch.object(p.menu.urllib.request,'build_opener',side_effect=AssertionError('must not construct transport')):
            spec=importlib.util.spec_from_file_location('t354_import_check',SOURCE)
            module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
            self.assertTrue(callable(module.main))
        for args in ([],['--exclusive-root-lease'],['--authorize-one-scroll-consumption'],
                     ['--print-source-digest','--authorize-one-scroll-consumption'],['--exclusive-root-lease']*2):
            with patch.object(p,'hashes') as hashes,patch.object(p,'Run') as run,self.assertRaises(Exception):
                p.main(args)
            hashes.assert_not_called();run.assert_not_called()
        with patch.object(p,'hashes',return_value={'offline':'only'}),patch.object(p,'Run') as run,contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(p.main(['--print-source-digest']),0);run.assert_not_called()
        with patch.object(p,'hashes') as hashes,contextlib.redirect_stdout(io.StringIO()),self.assertRaises(SystemExit) as end:
            p.main(['--help'])
        self.assertEqual(end.exception.code,0);hashes.assert_not_called()

    def test_frozen_cli_loaded_commit_and_fresh_closed_parameters(self):
        args=['--exclusive-root-lease','--authorize-one-scroll-consumption','--source-commit','a'*40,
              '--source-digest','b'*64,'--loaded-gateway-commit','c'*40,'--expected-offline-epoch','13',
              '--output','var/t354-pet-revive-scroll-unit']
        loaded={'gateway/pet_revive_scroll.py':'x','gateway/pet_revive_scroll_session.py':'y'}
        for suffix in (['--expected-close-epoch','12','--expected-zone-connections','1'],
                       ['--fresh-start','--expected-zone-connections','0']):
            with patch.object(p,'hashes',return_value={}),patch.object(p,'digest',return_value='b'*64),patch.object(p.selection,'commit',return_value='a'*40),patch.object(p,'ui_sources'),patch.object(p,'tool_tree_sources',return_value={}),patch.object(p.observe,'loaded_gateway_sources',return_value=loaded),patch.object(p.reentry,'pinned_creation',return_value='d'*64),patch.object(p,'fresh_output',return_value=Mock()),patch.object(p,'Run') as run:
                run.return_value.execute.return_value=0
                self.assertEqual(p.main(args+suffix),0);run.assert_called_once()
        for suffix in ([],['--fresh-start','--expected-close-epoch','12','--expected-zone-connections','0']):
            with patch.object(p,'hashes') as hashes,self.assertRaises(Exception):p.main(args+suffix)
            hashes.assert_not_called()

    def test_source_tree_and_served_bytes_fail_closed(self):
        names=['tests/browser/test_pet_revive_scroll_live.py','tests/unit/test_pet_revive_scroll_live_harness.py',
               'web/pet-revive-scroll-ui.js','web/index.html','gateway/pet_revive_scroll.py','gateway/pet_revive_scroll_session.py']
        source={name:hashlib.sha256(b'right').hexdigest() for name in names}
        with patch.object(p.observe.subprocess,'check_output',side_effect=lambda args,**kwargs:'\n'.join(names) if args[1]=='ls-tree' else b'right'):
            self.assertEqual(p.tool_tree_sources(source,'a'*40),source)
        with patch.object(p.observe.subprocess,'check_output',return_value='web/index.html'),self.assertRaises(Exception):
            p.tool_tree_sources(source,'a'*40)
        run=self.run_fixture();run.source={'web/pet-revive-scroll-ui.js':hashlib.sha256(b'right').hexdigest()}
        run.response(SimpleNamespace(url=p.ORIGIN+'/pet-revive-scroll-ui.js',status=200,body=lambda:b'wrong'))
        self.assertEqual(run.report['errors'],[dict(source='asset_fingerprint')])

    def test_own_panel_only_and_no_direct_game_post_or_fake_state(self):
        text=SOURCE.read_text()
        self.assertIn("locator('#pet-revive-scroll-panel').screenshot",text)
        self.assertIn("locator('[data-panel-target=\"pets-panel\"]').click()",text)
        for forbidden in ('.live.post(', 'dispatchEvent(', 'route.fulfill', 'force_own_logout'):
            self.assertNotIn(forbidden,text)
        for value in ('var/other','/tmp/t354-pet-revive-scroll-test','var/t354-pet-revive-scroll-../x'):
            with self.assertRaises(Exception):p.fresh_output(value)

    def test_normal_ui_cancel_once_submit_reload_and_logout_through_real_guard(self):
        run=self.run_fixture();run.owned=False;run.epoch=None;run.stage='preflight'
        run.close_observation=None;run.baseline=None
        run.opener.opener.state=fixtures.closed(6,5)
        run.journal=Mock(return_value=({'immutable':'original'},'a'*64));run.shot=Mock()
        run.report['cancel_zero_post']=False
        selected={'item':'','source':'','cancelled':False}
        class Element:
            def __init__(self,selector):self.selector=selector
            def check(self):pass
            def select_option(self,value):
                selected['item' if self.selector.endswith('item') else 'source']=value
                selected['cancelled']=False
            def get_by_role(self,*args,**kwargs):return self
            def click(self):
                if self.selector=='[data-panel-target="pets-panel"]':return
                if self.selector=='#pet-revive-scroll-cancel':
                    selected['cancelled']=True
                    selected['item']=selected['source']=''
                    return
                path={'#character-login':'/api/login','#character-selection':'/api/characters/select',
                      '#pet-revive-scroll-confirm':p.SCROLL,'#live-disconnect':'/api/logout'}[self.selector]
                payload={'/api/login':{'select_character':True},'/api/characters/select':dict(ID,slot=1,name='1707120701'),
                         p.SCROLL:body(),'/api/logout':{}}[path]
                route=Mock(request=SimpleNamespace(method='POST',url=p.ORIGIN+path,post_data_json=payload))
                run.guard(route)
                if not route.continue_.called:raise AssertionError('Mock route blocked')
                if path=='/api/login':
                    state=online();state.update(phase='selecting',ready=False,world=None,latest=[],
                        character_selection=dict(ID,status='waiting'),starter_reward=fixtures.reward_summary(False,selecting=True))
                    state['transport']={'zone_connections':0}
                    state['packet_counts']={k:v for k,v in state['packet_counts'].items()
                                            if not k.startswith('zone:') and not k.endswith(':6')}
                elif path=='/api/characters/select':state=online()
                elif path==p.SCROLL:state=revived()
                else:
                    state=fixtures.closed();state['packet_counts']=revived()['packet_counts']
                run.opener.opener.state=state
                run.response(SimpleNamespace(url=p.ORIGIN+path,status=200))
        class Page:
            def set_default_timeout(self,*args):pass
            def on(self,*args):pass
            def goto(self,*args):
                run.report['responses'].append(dict(path='/api/events',status=200))
                run.report['assets'].update({k:'h' for k in p.REQUIRED_STATIC})
            def reload(self,**kwargs):
                self.goto()
                # Unrelated receive counters can advance without another C3.
                run.opener.opener.state['packet_counts']['zone:receive:1']=1
            def wait_for_function(self,*args,**kwargs):pass
            def wait_for_timeout(self,*args):pass
            def evaluate(self,*args,**kwargs):
                state=run.state();operation=state['pet_revive_scroll_operation'];cancel=selected['cancelled']
                return dict(epoch=7,ready=True,same_world=True,busy=False,item=selected['item'],source=selected['source'],
                    confirm_disabled=cancel,cancel_disabled=cancel,operation=operation,
                    pets=state['world']['pets'],inventory=state['world']['inventory'],
                    preview='为口袋槽 1复活，消耗物品槽 2，数量 10 → 9。满HP仍会消耗。',
                    status='服务器已完整确认' if operation else '已取消预览，未发送卷轴复活请求' if cancel else '')
            def locator(self,selector):return Element(selector)
            def expect_response(self,*args,**kwargs):
                return contextlib.nullcontext(SimpleNamespace(value=SimpleNamespace(status=200)))
        context=Mock();context.new_page.return_value=Page()
        browser=Mock(version='synthetic-browser');browser.new_context.return_value=context
        playwright=Mock();playwright.chromium.launch.return_value=browser
        api=SimpleNamespace(sync_playwright=lambda:SimpleNamespace(start=lambda:playwright))
        with patch.dict('sys.modules',{'playwright.sync_api':api}),patch.object(p.reentry,'lobby',return_value=ID):
            run.normal()
        self.assertEqual(run.report['status'],'observed')
        self.assertTrue(run.report['cancel_zero_post']);self.assertTrue(run.report['refresh_zero_c3'])
        self.assertTrue(run.report['ended_offline']);self.assertEqual(run.refreshes,1)
        self.assertEqual([row['path'] for row in run.report['requests'] if row['method']=='POST'],
                         ['/api/login','/api/characters/select',p.SCROLL,'/api/logout'])
        self.assertEqual(run.shot.call_count,4)


if __name__=='__main__':unittest.main()
