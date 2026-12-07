"""T308 synthetic offline mocks; never runtime/config/network/process/browser IO."""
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
import test_pet_pocket_swap_live_driver as fixture
import test_created_character_entry_harness as lobby_fixture

SOURCE = Path(__file__).resolve().parents[1]/'browser/test_pet_pocket_swap_reentry_live.py'
spec = importlib.util.spec_from_file_location('t308_test',SOURCE)
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)
original_f = fixture.f
ID = dict(epoch=21,selection_id=1)


def online():
    s = fixture.swapped()
    s['epoch'] = 21
    s['world']['pet_operation'] = None
    s['packet_counts'] = fixture.online()['packet_counts']
    s['packet_counts'].update({'zone:receive:102':1,'zone:receive:104':1})
    for i,row in enumerate(s['world']['pets'].values(),1):row['generation'] = i
    return s


def closed(epoch=22, prior=21, zones=1):
    return original_f.closed(epoch,prior,zones)


class FakeOpener(original_f.FakeOpener):
    def open(self, req, timeout):
        response = super().open(req,timeout)
        if not isinstance(req,str):self.state = closed(zones=getattr(self,'close_zones',1))
        return response


f = SimpleNamespace(FakeOpener=FakeOpener,closed=closed,reward_summary=original_f.reward_summary)


def prior():
    s = online()
    public = p.reward.public_snapshot(s)
    public['epoch'] = 19
    public['player']['entity_id'] = 21
    for row in public['pets'].values():row['generation'] += 10
    return dict(after_public=public,original_receipt_before=p.base.original_receipt(s))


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
        r = p.Run(Path('/synthetic/var/t308/pet-pocket-swap-reentry-test'),{},'a'*40,'b'*64,20,19,1,'c'*40,{},prior=prior())
        r.epoch,r.identity,r.stage,r.owned = 21,p.copy(ID),'observe',True
        r.save = Mock();r.record = Mock()
        opener = f.FakeOpener();opener.state = online()
        r.opener = p.base.BoundedOpener(opener)
        r.state = lambda:p.copy(opener.state)
        r.close_observation = (21,21,1)
        r.budget.used.update(['/api/login','/api/characters/select'])
        return r

    def execute(self,r):
        with contextlib.redirect_stdout(io.StringIO()):return r.execute()

    def route(self,r,path,body=None,method='POST',url=None):
        route=Mock(request=SimpleNamespace(method=method,url=url or p.ORIGIN+path,post_data_json={} if body is None else body))
        r.guard(route)
        return route

    def test_reentry_normalizes_only_three_explicit_session_fields(self):
        a,b=prior()['after_public'],p.reward.public_snapshot(online())
        proof=p.compare_reentry(a,b)
        self.assertEqual(proof['normalized_fields'],['epoch','player.entity_id','pets.*.generation'])
        self.assertFalse(proof['database_persistence_verified'])
        self.assertEqual(p.stable_public(a),p.stable_public(b))
        for section in ('player','inventory','skills','skill_points','quests','pets_snapshot_complete','extra'):
            bad=p.copy(b)
            if section=='player':bad[section]['cell']=[99,99]
            elif section=='inventory':bad[section]['pocket']['0']['duration']-=1
            elif section=='skills':bad[section]=[{}]
            elif section=='skill_points':bad[section]=True
            elif section=='quests':bad[section]={'1':{}}
            elif section=='extra':bad['clock']={}
            else:bad[section]=False
            with self.subTest(section=section),self.assertRaises(Exception):p.compare_reentry(a,bad)

    def test_all_118_non_address_bytes_rejected_for_every_pet(self):
        a=prior()['after_public'];b=p.reward.public_snapshot(online())
        for key in b['pets']:
            for i in range(2,120):
                bad=p.copy(b);raw=bytearray.fromhex(bad['pets'][key]['record_hex']);raw[i]^=1
                try:
                    life=PetLifecycle(7);life.apply(b'\x67'+raw,7,1)
                    row=_rows(life.snapshot()['records'])[key];row['generation']=bad['pets'][key]['generation']
                    bad['pets'][key]=row
                except ValueError:
                    continue  # Parser itself rejects invalid record; never accepted.
                with self.subTest(key=key,byte=i),self.assertRaises(Exception):p.compare_reentry(a,bad)

    def test_slots_counts_full_origin_generation_and_projected_fields(self):
        a=prior()['after_public'];b=p.reward.public_snapshot(online())
        for change in ('slot0','missing','extra','origin','hash','generation_bool','duplicate','projection','stats_current'):
            bad=p.copy(b)
            if change=='slot0':bad['pets']['1:0']=bad['pets'].pop('1:19')
            elif change=='missing':del bad['pets']['1:1']
            elif change=='extra':bad['pets']['1:18']=p.copy(bad['pets']['1:19'])
            elif change=='origin':bad['pets']['1:19']['origin']['slot']=0
            elif change=='hash':bad['pets']['1:19']['raw_hash']='0'*64
            elif change=='generation_bool':bad['pets']['1:19']['generation']=True
            elif change=='duplicate':bad['pets']['1:19']['generation']=bad['pets']['1:1']['generation']
            elif change=='projection':bad['pets']['1:19']['projection_revision']=1
            else:bad['pets']['1:19']['stats_current']=False
            with self.subTest(change=change),self.assertRaises(Exception):p.compare_reentry(a,bad)

    def test_same_entry_cannot_silently_change_generation_or_entity_id(self):
        for change in ('generation','entity_id'):
            r=self.run_fixture();r.baseline=p.reward.public_snapshot(r.state())
            if change=='generation':r.opener.opener.state['world']['pets']['1:19']['generation']=90
            else:r.opener.opener.state['world']['player']['entity_id']=90
            with self.subTest(change=change),self.assertRaises(Exception):r.inspect(r.state())
            self.assertIn('last_public',r.report)

    def test_no_83_or_other_game_action_even_before_state_read(self):
        for path in ('/api/pets/move','/api/move','/api/pets/summon','/api/pets/recall',
                     '/api/pets/revive/open','/api/pets/revive','/api/npc/starter-reward',
                     '/api/inventory/move','/api/resync','/api/login'):
            r=self.run_fixture();r.state=Mock(side_effect=AssertionError('must not read'))
            self.route(r,path).abort.assert_called_once();r.state.assert_not_called()
        for op in (131,114,139,140,155,159,166):
            s=online();s['packet_counts'][f'zone:send:{op}']=1
            with self.subTest(op=op),self.assertRaises(Exception):p.reentry.audit_packets(s,selected=True)

    def test_passive_guard_exact_payload_origin_and_close_budget(self):
        for url in (p.ORIGIN+'/api/logout?x',p.ORIGIN+'/api/logout#x','http://localhost:18800/api/logout'):
            r=self.run_fixture();r.stage='logout'
            self.route(r,'/api/logout',url=url).abort.assert_called_once()
        r=self.run_fixture();r.stage='logout'
        self.route(r,'/api/logout',{'extra':1}).abort.assert_called_once()
        r=self.run_fixture();r.stage='logout'
        first=self.route(r,'/api/logout');first.continue_.assert_called_once()
        self.route(r,'/api/logout').abort.assert_called_once()
        self.assertIn('close',r.budget.used)
        for order in (('/api/logout','/api/characters/cancel'),('/api/characters/cancel','/api/logout')):
            budget=p.reentry.Once();budget.claim(order[0])
            with self.assertRaises(Exception):budget.claim(order[1])

    def test_unknown_login_delivery_consumes_lease_and_never_retries(self):
        r=self.run_fixture();r.owned=False;r.stage='login';r.budget=p.reentry.Once()
        r.opener.opener.state=f.closed(20,19)
        r.initial_operation={'same':1};r.journal=Mock(return_value=({'same':1},'x'))
        route=Mock(request=SimpleNamespace(method='POST',url=p.ORIGIN+'/api/login',post_data_json={'select_character':True}))
        route.continue_.side_effect=OSError('private-secret')
        r.guard(route)
        self.assertTrue(r.owned);self.assertIn('/api/login',r.budget.used)
        self.route(r,'/api/login',{'select_character':True}).abort.assert_called_once()
        self.assertNotIn('private-secret',json.dumps(r.report))

    def test_asset_difference_preserved_then_one_owned_cleanup(self):
        r=self.run_fixture();r.opener.opener.state['world']['inventory']['pocket']['1']['count']-=1
        r.normal=lambda:r.inspect(r.state())
        self.assertEqual(self.execute(r),1)
        self.assertEqual(r.report['last_public']['inventory']['pocket']['1']['count'],98)
        self.assertTrue(r.report['ended_offline'])
        self.assertEqual(r.opener.opener.posts,[p.ORIGIN+'/api/logout'])

    def test_cleanup_no_other_epoch_retry_role_or_selection(self):
        for change in ('epoch','retry','name','type','selection'):
            r=self.run_fixture();s=r.opener.opener.state
            if change in ('epoch','retry'):s[change]+=1
            elif change=='selection':s['character_selection']=dict(ID,selection_id=2)
            else:s['world']['player'][change]='wrong' if change=='name' else 1
            with self.subTest(change=change),self.assertRaises(Exception):r.cleanup()
            self.assertEqual(r.opener.opener.posts,[])

    def test_cleanup_rechecks_owner_after_config_read(self):
        for change in ('epoch','retry','name','type','selection'):
            r=self.run_fixture();s=p.copy(r.state())
            if change in ('epoch','retry'):s[change]+=1
            elif change=='selection':s['character_selection']=dict(ID,selection_id=2)
            else:s['world']['player'][change]='wrong' if change=='name' else 1
            r.opener.opener.after_config=s
            with self.subTest(change=change),self.assertRaises(Exception):r.cleanup()
            self.assertEqual(r.opener.opener.posts,[])

    def test_unknown_close_never_repeated_and_redacted(self):
        r=self.run_fixture();r.opener.opener.fail_post=True
        r.normal=Mock(side_effect=OSError('private-secret'))
        self.assertEqual(self.execute(r),1)
        self.assertTrue(r.report['root_action_required'])
        with self.assertRaises(Exception):r.cleanup()
        self.assertEqual(r.opener.opener.posts,[p.ORIGIN+'/api/logout'])
        self.assertNotIn('private-secret',json.dumps(r.report));self.assertNotIn('synthetic-token',json.dumps(r.report))

    def test_already_closed_zero_config_and_bad_order_rejected(self):
        r=self.run_fixture();r.opener.opener.state=f.closed();r.budget.used.add('close')
        r.cleanup();self.assertEqual(r.opener.opener.gets,[]);self.assertEqual(r.opener.opener.posts,[])
        r=self.run_fixture();r.opener.opener.state=f.closed()
        r.opener.opener.state['transport']['last_close']['roles'].reverse()
        with self.assertRaises(Exception):r.cleanup()
        self.assertEqual(r.opener.opener.gets,[]);self.assertEqual(r.opener.opener.posts,[])

    def test_unknown_existing_session_no_journal_browser_or_close(self):
        r=self.run_fixture();r.owned=False;r.epoch=None;r.stage='preflight';r.close_observation=None
        r.journal=Mock(side_effect=AssertionError('must not read'))
        self.assertEqual(self.execute(r),1);r.journal.assert_not_called()
        self.assertIsNone(r.browser);self.assertEqual(r.report['requests'],[])

    def test_journal_requires_exact_original_operation_and_online_receipt(self):
        r=self.run_fixture()
        with patch.object(p.base.Run,'journal',return_value=({'mutated':1},'raw')):
            with self.assertRaises(Exception):r.journal(20)
        r.opener.opener.state['starter_reward']['operations'][0]['delivery']['state']='changed'
        with self.assertRaises(Exception):r.inspect(r.state())

    def test_source_error_and_actual_http_body_fingerprint_fail_closed(self):
        r=self.run_fixture();r.normal=Mock(side_effect=RuntimeError('secret'))
        with patch.object(p,'unchanged',side_effect=AssertionError('source-secret')):
            self.assertEqual(self.execute(r),1)
        self.assertFalse(r.report['source_hashes_stable']);self.assertTrue(r.report['ended_offline'])
        r=self.run_fixture();r.source={'web/pet-ui.js':hashlib.sha256(b'right').hexdigest()}
        r.response(SimpleNamespace(url=p.ORIGIN+'/pet-ui.js',status=200,body=lambda:b'wrong'))
        self.assertEqual(r.report['assets']['/pet-ui.js'],hashlib.sha256(b'wrong').hexdigest())
        self.assertEqual(r.report['errors'],[dict(source='asset_fingerprint')])

    def test_frozen_tree_requires_new_tool_tests_and_pinned_evidence(self):
        required={'tests/browser/test_pet_pocket_swap_reentry_live.py':'h',
                  'tests/unit/test_pet_pocket_swap_reentry_driver.py':'h',p.PRIOR:p.PRIOR_SHA}
        with patch.object(p.swap,'tool_tree_sources',return_value=required):
            self.assertEqual(p.tool_tree_sources({},'c'),required)
        for key in required:
            with patch.object(p.swap,'tool_tree_sources',return_value={k:v for k,v in required.items() if k!=key}):
                with self.assertRaises(Exception):p.tool_tree_sources({},'c')
        names=['tests/browser/test_pet_pocket_move_live.py','tests/unit/test_pet_pocket_move_live_harness.py',
               'web/pet-ui.js','web/index.html','gateway/pet_pocket_move.py','gateway/pet_pocket_move_session.py']+list(required)
        source={n:hashlib.sha256(b'right').hexdigest() for n in names}
        with patch.object(p.observe.subprocess,'check_output',side_effect=lambda args,**kw:'\n'.join(names) if args[1]=='ls-tree' else b'wrong'):
            with self.assertRaises(Exception):p.tool_tree_sources(source,'c')

    def test_import_help_digest_inert_and_invalid_cli_no_execution(self):
        with patch.object(p.menu.urllib.request,'build_opener',side_effect=AssertionError('must not build')):
            spec=importlib.util.spec_from_file_location('t308_inert',SOURCE)
            module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        for args in ([],['--allow-passive-reentry'],['--exclusive-root-lease'],
                     ['--print-source-digest','--allow-passive-reentry'],['--allow-passive-reentry']*2):
            with self.subTest(args=args),patch.object(p,'hashes') as hashes,patch.object(p,'Run') as run:
                with self.assertRaises(Exception):p.main(args)
                hashes.assert_not_called();run.assert_not_called()
        with patch.object(p,'hashes',return_value={'offline':'only'}),patch.object(p,'Run') as run,contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(p.main(['--print-source-digest']),0);run.assert_not_called()
        with patch.object(p,'hashes') as hashes,contextlib.redirect_stdout(io.StringIO()),self.assertRaises(SystemExit) as done:p.main(['--help'])
        self.assertEqual(done.exception.code,0);hashes.assert_not_called()
        for flag in ('--url','--sql','--journal','--gateway-pid','--restore','--retry','--fresh-start','--allow-pocket-move'):
            with contextlib.redirect_stderr(io.StringIO()),self.assertRaises(SystemExit):p.parser().parse_args([flag])

    def test_source_chain_pins_report_hash_and_output_scope(self):
        with patch.object(p.swap,'hashes',return_value={}),patch.object(p.creation,'read_regular',return_value=b'wrong'):
            with self.assertRaises(Exception):p.hashes()
        for path in ('var/other','var/t308/pet-pocket-swap-reentry-../escape','/tmp/pet-pocket-swap-reentry-x'):
            with self.subTest(path=path),self.assertRaises(Exception):p.fresh_output(path)
        with self.assertRaises(Exception):p.pinned_prior(b'changed')

    def test_main_valid_frozen_route_and_old_lobby_pin(self):
        args=['--exclusive-root-lease','--allow-passive-reentry','--source-commit','a'*40,
              '--source-digest','b'*64,'--loaded-gateway-commit','c'*40,'--expected-offline-epoch','20',
              '--expected-close-epoch','19','--expected-zone-connections','1','--output','var/t308/pet-pocket-swap-reentry-unit']
        with patch.object(p,'hashes',return_value={}),patch.object(p,'digest',return_value='b'*64),patch.object(p.selection,'commit',return_value='a'*40),patch.object(p.move,'ui_sources'),patch.object(p,'tool_tree_sources',return_value={}),patch.object(p.observe,'loaded_gateway_sources',return_value={}),patch.object(p.reentry,'pinned_creation',return_value='d'*64),patch.object(p,'pinned_prior',return_value=dict(prior(),protected_full_public_row_sha256='d'*64)),patch.object(p,'historical_sources',return_value={}),patch.object(p,'fresh_output',return_value=Mock()),patch.object(p,'Run') as run:
            run.return_value.execute.return_value=0
            self.assertEqual(p.main(args),0);run.assert_called_once()
            with patch.object(p.reentry,'pinned_creation',return_value='e'*64),self.assertRaises(Exception):p.main(args)

    def test_full_normal_three_post_ui_path_with_real_guard(self):
        r=self.run_fixture();r.owned=False;r.epoch=None;r.stage='preflight';r.close_observation=None;r.budget=p.reentry.Once()
        r.opener.opener.state=f.closed(20,19)
        r.journal=Mock(return_value=({'immutable':'original'},'a'*64))
        class Element:
            def __init__(self,selector):self.selector=selector
            def check(self):self.checked=True
            def get_by_role(self,*args,**kwargs):return self
            def click(self):
                path={'#character-login':'/api/login','#character-selection':'/api/characters/select','#live-disconnect':'/api/logout'}[self.selector]
                payload={'/api/login':{'select_character':True},'/api/characters/select':dict(ID,slot=1,name='1707120701'),'/api/logout':{}}[path]
                route=Mock(request=SimpleNamespace(method='POST',url=p.ORIGIN+path,post_data_json=payload))
                r.guard(route)
                if not route.continue_.called:raise AssertionError('Mock route blocked')
                if path=='/api/login':
                    s=online();s.update(phase='selecting',ready=False,world=None,latest=[],character_selection=dict(ID,status='waiting'),starter_reward=f.reward_summary(False,selecting=True))
                    s['transport']={'zone_connections':0}
                    s['packet_counts']={k:v for k,v in s['packet_counts'].items() if not k.startswith('zone:') and not k.endswith(':6')}
                elif path=='/api/characters/select':s=online()
                else:s=f.closed();s['packet_counts']=online()['packet_counts']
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
            def locator(self,selector):return Element(selector)
            def expect_response(self,*args,**kwargs):return contextlib.nullcontext(SimpleNamespace(value=SimpleNamespace(status=200)))
        context=Mock();context.new_page.return_value=Page()
        browser=Mock(version='synthetic-browser');browser.new_context.return_value=context
        playwright=Mock();playwright.chromium.launch.return_value=browser
        api=SimpleNamespace(sync_playwright=lambda:SimpleNamespace(start=lambda:playwright))
        with patch.dict('sys.modules',{'playwright.sync_api':api}),patch.object(p.reentry,'lobby',return_value=ID):r.normal()
        self.assertEqual(r.report['status'],'observed');self.assertTrue(r.report['passive_reentry_matches'])
        self.assertEqual([v['path'] for v in r.report['requests'] if v['method']=='POST'],['/api/login','/api/characters/select','/api/logout'])
        self.assertTrue(r.report['ended_offline']);self.assertFalse(r.report['moved'])
        context=online()
        self.assertEqual(r.report['reentry_context'],{k:p.copy(context[k]) for k in ('mode','phase','connected','ready','epoch','retry','transport','packet_counts','latest','pending')})
        self.assertFalse(r.report['current_starter_snapshot_available'])
        self.assertEqual(set(r.report['reentry_public']['pets']),{'1:1','1:2','1:3','1:4','1:5','1:19'})

    def test_exact_six_entry_packets_missing_extra_delete_or_repeat_rejected(self):
        p.audit_packets(online(),selected=True,complete=True)
        for key,value in (('zone:receive:103',5),('zone:receive:103',7),
                          ('zone:receive:102',0),('zone:receive:102',2),
                          ('zone:receive:104',0),('zone:receive:104',2),
                          ('zone:receive:145',1),('zone:send:131',1),('manager:send:6',2)):
            bad=online();bad['packet_counts'][key]=value
            with self.subTest(key=key,value=value),self.assertRaises(Exception):
                p.audit_packets(bad,selected=True,complete=True)
        for key in online()['packet_counts']:
            if key.startswith('zone:'):
                with self.assertRaises(Exception):p.audit_packets(online(),selected=False,complete=False)
                break

    def test_old_entry_and_late_http_cannot_replace_current_world(self):
        r=self.run_fixture();r.baseline=p.reward.public_snapshot(r.state())
        before=p.copy(r.baseline)
        for epoch in (19,20,22):
            bad=r.state();bad['epoch']=epoch
            with self.subTest(epoch=epoch),self.assertRaises(Exception):r.inspect(bad)
        for path in ('/api/login','/api/characters/select','/api/logout'):
            r.response(SimpleNamespace(url=p.ORIGIN+path,status=200,
                body=Mock(side_effect=AssertionError('Do not read API state from late HTTP'))))
        self.assertEqual(r.baseline,before)
        self.assertEqual(p.reward.public_snapshot(r.state()),before)
        bad=p.copy(before);bad['epoch']=19
        with self.assertRaises(Exception):p.compare_reentry(prior()['after_public'],bad)

    def test_every_public_field_is_compared_and_prior_swap_addresses_required(self):
        a=prior()['after_public'];b=p.reward.public_snapshot(online())
        for key in b:
            if key=='epoch':continue
            bad=p.copy(b)
            bad[key]=None
            with self.subTest(key=key),self.assertRaises(Exception):p.compare_reentry(a,bad)
        restored=p.reward.public_snapshot(fixture.online());restored['epoch']=21
        with self.assertRaises(Exception):p.compare_reentry(a,restored)
        for key in ('1:3','1:19'):
            for byte in (0,1):
                bad=p.copy(b);raw=bytearray.fromhex(bad['pets'][key]['record_hex']);raw[byte]^=1
                bad['pets'][key]['record_hex']=raw.hex()
                with self.subTest(key=key,byte=byte),self.assertRaises(Exception):p.compare_reentry(a,bad)

    def test_normal_closed_constructor_and_cli_precede_journal_or_browser(self):
        args=(Path('/synthetic'),{},'a'*40,'b'*64,20,19,1,'c'*40,{})
        with self.assertRaises(Exception):p.Run(*args,prior=prior(),fresh_start=True)
        for offline,close,zones in ((18,17,1),(20,17,1),(20,19,0),(True,19,1)):
            bad=(*args[:4],offline,close,zones,*args[7:])
            with self.subTest(offline=offline,close=close,zones=zones),self.assertRaises(Exception):
                p.Run(*bad,prior=prior())
        r=self.run_fixture();r.owned=False;r.epoch=None;r.stage='preflight';r.close_observation=None
        r.opener.opener.state=f.closed(20,19);r.opener.opener.state['transport']['last_close']['complete']=False
        r.journal=Mock(side_effect=AssertionError('must not read'))
        self.assertEqual(self.execute(r),1);r.journal.assert_not_called()
        self.assertEqual(r.opener.opener.posts,[])

    def test_cleanup_zone_regression_and_budget_are_bounded(self):
        r=self.run_fixture();r.opener.opener.state['transport']['zone_connections']=0
        with self.assertRaises(Exception):r.cleanup()
        self.assertEqual(r.opener.opener.posts,[])
        r=self.run_fixture();r.opener.opener.after_config=p.copy(r.state())
        r.opener.opener.after_config['transport']['zone_connections']=2
        with self.assertRaises(Exception):r.cleanup()
        self.assertEqual(r.opener.opener.posts,[])
        self.assertLessEqual(r.opener.remaining,8)

    def test_actual_pinned_public_archive_validation_without_runtime_or_git(self):
        allowed={p.PRIOR,p.passive.PRIOR,*p.swap.PINS}
        def read_public(path,limit):
            name=Path(path).relative_to(p.ROOT).as_posix()
            self.assertIn(name,allowed)
            raw=(p.ROOT/name).read_bytes();self.assertLessEqual(len(raw),limit)
            return raw
        with patch.object(p.creation,'read_regular',side_effect=read_public):
            report=p.pinned_prior()
        self.assertEqual(report['after_public']['pets']['1:3']['resource'],208)
        self.assertEqual(report['after_public']['pets']['1:19']['resource'],341)
        self.assertEqual(report['after_public']['epoch'],19)
        self.assertFalse(report['current_starter_snapshot_available'])

    def test_historical_sources_bind_each_frozen_git_tree_not_current_docs(self):
        raw=b'frozen historical source';sha=hashlib.sha256(raw).hexdigest()
        reports={}
        for name,(commit,required) in p.HISTORY.items():
            source={required:sha,'docs/changed-since-report.md':sha}
            reports[name]=dict(source_sha256_start=source,source_sha256_end=source,
                commit_start=commit,commit_end=commit,source_digest=p.digest(source),tool_tracked_tree_sha256=source)
        history=dict(prior=reports[p.passive.PRIOR],reentry=reports[p.swap.REENTRY],save={})
        seen=[]
        def git(args,**kwargs):
            seen.append(args)
            commit=args[-1].split(':')[0]
            expected=next(required for _,(head,required) in p.HISTORY.items() if head==commit)
            return expected+'\ndocs/changed-since-report.md' if args[1]=='ls-tree' else raw
        with patch.object(p.swap,'pinned_history',return_value=history),patch.object(p.swap,'historical_save_sources',return_value={}),patch.object(p.observe.subprocess,'check_output',side_effect=git):
            result=p.historical_sources(reports[p.PRIOR])
            self.assertEqual(set(result),set(p.HISTORY)|{p.swap.SAVE})
            self.assertEqual(len(seen),9)
            bad=p.copy(reports[p.PRIOR]);bad['commit_end']='0'*40
            with self.assertRaises(Exception):p.historical_sources(bad)
            with patch.object(p.observe.subprocess,'check_output',side_effect=lambda args,**kw:git(args,**kw) if args[1]=='ls-tree' else b'changed'):
                with self.assertRaises(Exception):p.historical_sources(reports[p.PRIOR])

    def test_actual_lobby_validator_protects_old_full_row_and_current_selection(self):
        for change in (None,'old_tail','new_name','new_type','selection'):
            r=self.run_fixture();r.stage='select';r.baseline=None;r.old_hash=lobby_fixture.OLD_HASH
            r.budget.used.discard('/api/characters/select')
            state=lobby_fixture.waiting()
            state['epoch']=state['character_selection']['epoch']=21
            state['character_selection']['selection_id']=1
            self.assertEqual(p.reentry.lobby(state,21,r.old_hash),ID)
            rows=state['character_selection']['characters']
            if change=='old_tail':rows[0]['opaque_added']='changed'
            elif change=='new_name':rows[1]['name']='different'
            elif change=='new_type':rows[1]['type']=True
            elif change=='selection':state['character_selection']['selection_id']=2
            r.opener.opener.state=state
            route=self.route(r,'/api/characters/select',dict(ID,slot=1,name='1707120701'))
            if change is None:route.continue_.assert_called_once()
            else:
                route.continue_.assert_not_called();route.abort.assert_called_once()
                self.assertNotIn('/api/characters/select',r.budget.used)

    def test_request_count_and_deadline_stop_before_network_dispatch(self):
        r=self.run_fixture();r.stage='logout';r.http_count=1200
        route=self.route(r,'/api/logout')
        route.continue_.assert_not_called();route.abort.assert_called_once()
        self.assertNotIn('close',r.budget.used)
        r=self.run_fixture();r.stage='logout';r.opener.end=0
        route=self.route(r,'/api/logout')
        route.continue_.assert_not_called();route.abort.assert_called_once()
        self.assertNotIn('close',r.budget.used)

    def test_failed_owned_lobby_uses_one_cancel_and_rechecks_after_config(self):
        def waiting():
            state=lobby_fixture.waiting()
            state['epoch']=state['character_selection']['epoch']=21
            state['character_selection']['selection_id']=1
            return state
        r=self.run_fixture();r.stage='cleanup';r.close_observation=(21,21,0)
        r.opener.opener.state=waiting();r.opener.opener.close_zones=0
        r.cleanup()
        self.assertEqual(r.opener.opener.posts,[p.ORIGIN+'/api/characters/cancel'])
        self.assertTrue(r.report['ended_offline']);self.assertIn('close',r.budget.used)
        r.cleanup()
        self.assertEqual(len(r.opener.opener.posts),1)
        for change in ('epoch','selection','zone'):
            r=self.run_fixture();r.stage='cleanup';r.close_observation=(21,21,0)
            r.opener.opener.state=waiting();bad=waiting()
            if change=='epoch':bad['epoch']=22
            elif change=='selection':bad['character_selection']['selection_id']=2
            else:bad['transport']['zone_connections']=1
            r.opener.opener.after_config=bad
            with self.subTest(change=change),self.assertRaises(Exception):r.cleanup()
            self.assertEqual(r.opener.opener.posts,[])
            self.assertNotIn('close',r.budget.used)


class RecoveryTests(unittest.TestCase):
    setUp = HarnessTests.setUp
    run_fixture = HarnessTests.run_fixture
    execute = HarnessTests.execute

    def bridge_raws(self):
        # The only real reads in these tests are these three public frozen reports.
        return {name:(p.ROOT/name).read_bytes() for name in p.BRIDGE_PINS}

    def reports(self):
        return p.pinned_retry_bridge(self.bridge_raws())

    def retry_run(self):
        reports=self.reports();r=self.run_fixture()
        r.old_hash=reports[p.FAILURE]['protected_full_public_row_sha256']
        r.identity=r.close_observation=r.baseline=None
        r.stage='login';r.report['status']='failed';r.budget.used={'/api/login'}
        r.report['requests']=[dict(method='POST',path='/api/login')]
        r.opener.opener.state=p.copy(reports[p.CANCEL]['before'])
        original_open=r.opener.opener.open
        def open_(req,timeout):
            response=original_open(req,timeout)
            if not isinstance(req,str):r.opener.opener.state=p.copy(reports[p.CANCEL]['after'])
            return response
        r.opener.opener.open=open_
        return r

    def fresh_run(self,epoch=29,synthetic_assets=False):
        reports=self.reports();historical=prior()
        historical['after_public']=historical['after_public'] if synthetic_assets else reports[p.FAILURE]['prior_after_public']
        if synthetic_assets:reports[p.FAILURE]['prior_after_public']=p.copy(historical['after_public'])
        historical['original_reward_operation_sha256']=p.OPERATION_SHA
        with patch.object(p,'pinned_retry_bridge',return_value=reports):
            r=p.Run(Path('/synthetic'),{},'a'*40,reports[p.FAILURE]['protected_full_public_row_sha256'],
                    epoch,None,0,'c'*40,{},prior=historical,
                    fresh_after_retry_close=True,root_fresh_process_attested=True)
        r.save=Mock();r.record=Mock();r.journal=Mock(return_value=({'original':'operation'},'h'))
        return r

    def fresh_state(self,epoch=29):
        s=closed(epoch,epoch-1,0)
        s.update(creation_last_result=p.copy(p.reentry.CREATION_WATERMARK),
            transport=dict(last_close=None,manager_login_result=None,zone_port=None,zone_connections=0,handoffs=[]),
            world=None,map=None,characters=[],character_selection=None,creation_operation=None,
            creation_previous=None,creation_unavailable=False,packet_counts={},latest=[],pending=None,
            transition=None,transitions=[],dialog=None,dropped_old_updates=0)
        return s

    def test_actual_bridge_pin_and_original_reports_unchanged(self):
        raws=self.bridge_raws();reports=p.pinned_retry_bridge(raws)
        self.assertEqual(reports[p.CANCEL]['status'],'failed')
        self.assertEqual(reports[p.CLOSURE]['state']['retry'],3)
        for key in raws:
            bad=dict(raws);bad[key]+=b' '
            with self.subTest(key=key),self.assertRaises(Exception):p.pinned_retry_bridge(bad)
        self.assertEqual(raws,self.bridge_raws())

    def test_bridge_semantics_fail_even_with_recomputed_synthetic_pins(self):
        baseline={k:json.loads(v) for k,v in self.bridge_raws().items()}
        changes=[(p.FAILURE,lambda r:r.update(status='observed')),
            (p.FAILURE,lambda r:r['requests'].append(dict(method='POST',path='/api/characters/select'))),
            (p.FAILURE,lambda r:r.update(original_reward_operation_sha256='0'*64)),
            (p.CANCEL,lambda r:r.update(post_dispatched=False)),
            (p.CANCEL,lambda r:r['after'].update(retry=0)),
            (p.CANCEL,lambda r:r['after']['transport']['last_close']['roles'].append('zone')),
            (p.CANCEL,lambda r:r['before_dispatch']['character_selection'].update(selection_id=8)),
            (p.CLOSURE,lambda r:r.update(post_count=1)),
            (p.CLOSURE,lambda r:r.update(original_operation_sha256='0'*64)),
            (p.CLOSURE,lambda r:r['state'].update(epoch=26))]
        for key,change in changes:
            reports=p.copy(baseline);change(reports[key]);raws={k:json.dumps(v).encode() for k,v in reports.items()}
            with self.subTest(key=key),patch.object(p,'BRIDGE_PINS',{k:hashlib.sha256(v).hexdigest() for k,v in raws.items()}),self.assertRaises(Exception):
                p.pinned_retry_bridge(raws)

    def test_fresh_actual_epoch_and_no_fabricated_close(self):
        for epoch in (26,29,101):
            r=self.fresh_run(epoch);proof,close=r.offline_preflight(self.fresh_state(epoch))
            self.assertEqual(proof['epoch'],epoch);self.assertFalse(proof['prior_close_observed']);self.assertIsNone(close)
            self.assertEqual(r.report['start_mode'],'fresh_after_retry_close')
            self.assertTrue(r.report['fresh_start_attested']);self.assertTrue(r.report['root_fresh_process_attested'])
            self.assertTrue(r.report['loaded_gateway_is_root_attestation'])
            r.journal.assert_called_once_with(epoch)
        for epoch in (1,20,25,True):
            with self.subTest(epoch=epoch),self.assertRaises(Exception):self.fresh_run(epoch)

    def test_fresh_empty_transport_creation_reward_and_watermark_required(self):
        mutations=[('epoch',28),('retry',3),('world',{}),('characters',[{}]),('packet_counts',{'login:send:10':1}),
            ('character_selection',{}),('creation_operation',{}),('creation_last_result',{}),('latest',[{}]),
            ('pending',{}),('connected',True),('ready',True),('map','057')]
        for key,value in mutations:
            r=self.fresh_run();s=self.fresh_state();s[key]=value
            with self.subTest(key=key),self.assertRaises(Exception):r.offline_preflight(s)
            r.journal.assert_not_called()
        for key,value in [('last_close',dict(epoch=24,complete=True,roles=['login','manager'])),('zone_connections',1),('handoffs',[{}]),('manager_login_result',1)]:
            r=self.fresh_run();s=self.fresh_state();s['transport'][key]=value
            with self.subTest(key=key),self.assertRaises(Exception):r.offline_preflight(s)
        r=self.fresh_run();r.journal.side_effect=ValueError('watermark mismatch')
        with self.assertRaises(Exception):r.offline_preflight(self.fresh_state())
        r=self.fresh_run();r.initial_operation={'different':'operation'}
        with self.assertRaises(Exception):r.offline_preflight(self.fresh_state())
        r=self.fresh_run();s=self.fresh_state();s['starter_reward']['operations']=[{}]
        with self.assertRaises(Exception):r.offline_preflight(s)

    def test_fresh_constructor_requires_explicit_attestation_and_fixed_bridge(self):
        reports=self.reports();args=(Path('/synthetic'),{},'a'*40,'b'*64,29,None,0,'c'*40,{})
        for opts in ({'fresh_after_retry_close':True},{'root_fresh_process_attested':True},
                     {'fresh_after_retry_close':True,'root_fresh_process_attested':True}):
            with self.subTest(opts=opts),patch.object(p,'pinned_retry_bridge',return_value=reports),self.assertRaises(Exception):
                p.Run(*args,prior=prior(),**opts)
        normal=self.run_fixture()
        with self.assertRaises(Exception):normal.offline_preflight(self.fresh_state(20))

    def test_fresh_cli_mode_mix_rejected_before_sources(self):
        args=['--exclusive-root-lease','--allow-passive-reentry','--source-commit','a'*40,'--source-digest','b'*64,
              '--loaded-gateway-commit','c'*40,'--expected-offline-epoch','29','--output','var/t308/pet-pocket-swap-reentry-fresh']
        for tail in (['--fresh-after-retry-close','--expected-zone-connections','0'],
            ['--root-fresh-process-attested','--expected-zone-connections','0'],
            ['--fresh-after-retry-close','--root-fresh-process-attested','--expected-zone-connections','1'],
            ['--fresh-after-retry-close','--root-fresh-process-attested','--expected-zone-connections','0','--expected-close-epoch','24']):
            with self.subTest(tail=tail),patch.object(p,'hashes') as hashes,self.assertRaises(Exception):p.main(args+tail)
            hashes.assert_not_called()
        with contextlib.ExitStack() as stack:
            for obj,name,value in [(p,'hashes',{}),(p,'digest','b'*64),(p.selection,'commit','a'*40),
                (p.move,'ui_sources',None),(p,'tool_tree_sources',{k:'h' for k in p.BRIDGE_PINS}),
                (p.observe,'loaded_gateway_sources',{}),(p.reentry,'pinned_creation','d'*64),
                (p,'pinned_prior',dict(prior(),protected_full_public_row_sha256='d'*64)),
                (p,'historical_sources',{}),(p,'pinned_retry_bridge',{}),(p,'historical_retry_sources',{}),
                (p,'fresh_output',Mock())]:stack.enter_context(patch.object(obj,name,return_value=value))
            run=stack.enter_context(patch.object(p,'Run'));run.return_value.execute.return_value=0
            self.assertEqual(p.main(args+['--fresh-after-retry-close','--root-fresh-process-attested','--expected-zone-connections','0']),0)
            self.assertTrue(run.call_args.kwargs['fresh_after_retry_close']);self.assertTrue(run.call_args.kwargs['root_fresh_process_attested'])

    def test_retry_cancel_preserves_failure_retry_and_complete_close(self):
        r=self.retry_run();self.assertEqual(self.execute_with_failure(r),1)
        self.assertEqual(r.opener.opener.posts,[p.ORIGIN+'/api/characters/cancel'])
        self.assertEqual(r.report['status'],'failed');self.assertTrue(r.report['ended_offline'])
        self.assertEqual(r.report['retry_cleanup_close'],dict(initial_attempt_epoch=21,retry=3,
            close=dict(epoch=24,complete=True,roles=['login','manager']),offline_epoch=25))
        self.assertEqual(r.report['requests'][-1]['body'],dict(epoch=24,selection_id=7))
        self.assertIn('close',r.budget.used);self.assertNotIn('synthetic-token',json.dumps(r.report))
        with self.assertRaises(Exception):r.cleanup()
        self.assertEqual(len(r.opener.opener.posts),1)

    def execute_with_failure(self,r):
        r.normal=Mock(side_effect=ValueError('synthetic login rejection'))
        return self.execute(r)

    def test_same_chain_already_closed_is_zero_config_zero_post(self):
        r=self.retry_run();r.opener.opener.state=p.copy(self.reports()[p.CANCEL]['after'])
        r.cleanup();self.assertTrue(r.report['ended_offline']);self.assertEqual(r.closed_epoch,25)
        self.assertEqual(r.opener.opener.gets,[]);self.assertEqual(r.opener.opener.posts,[])
        self.assertEqual(r.report['status'],'failed')

    def test_retry_unknown_dispatch_consumes_budget_and_never_retries(self):
        r=self.retry_run();r.opener.opener.fail_post=True
        self.assertEqual(self.execute_with_failure(r),1);self.assertTrue(r.report['root_action_required'])
        self.assertIn('close',r.budget.used);self.assertEqual(len(r.opener.opener.posts),1)
        with self.assertRaises(Exception):r.cleanup()
        self.assertEqual(len(r.opener.opener.posts),1)

    def test_retry_only_login_ownership_budget_and_no_captured_selection(self):
        for change in ('unowned','select_budget','select_request','game_request','identity','zone','baseline','close'):
            r=self.retry_run()
            if change=='unowned':r.owned=False
            elif change=='select_budget':r.budget.used.add('/api/characters/select')
            elif change=='select_request':r.report['requests'].append(dict(method='POST',path='/api/characters/select'))
            elif change=='game_request':r.report['requests'].append(dict(method='POST',path='/api/pets/move'))
            elif change=='identity':r.identity=dict(epoch=21,selection_id=1)
            elif change=='zone':r.close_observation=(21,21,1)
            elif change=='baseline':r.baseline=prior()['after_public']
            else:r.budget.used.add('close')
            with self.subTest(change=change),self.assertRaises(Exception):r.cleanup()
            self.assertEqual(r.opener.opener.posts,[]);self.assertEqual(r.opener.opener.gets,[])

    def test_retry_harmful_states_before_and_after_config(self):
        mutations=[lambda s:s.update(epoch=25),lambda s:s.update(retry=0),lambda s:s.update(retry=True),
            lambda s:s.update(retry=6,epoch=27),lambda s:s.update(world={}),lambda s:s.update(phase='reconnecting'),
            lambda s:s.update(ready=True),lambda s:s.update(connected=False),lambda s:s.update(pending={}),
            lambda s:s['transport'].update(zone_connections=1),lambda s:s['transport'].update(handoffs=[{}]),
            lambda s:s['transport']['last_close'].update(complete=False),
            lambda s:s['transport']['last_close'].update(roles=['manager','login']),
            lambda s:s['character_selection'].update(selection_id=8),
            lambda s:s['character_selection'].update(status='selected'),
            lambda s:s['characters'][0].update(status_time=1),lambda s:s['characters'][1].update(stats=[1,2,3]),
            lambda s:s['character_selection']['characters'][1].update(status=2),
            lambda s:s['creation_last_result'].update(sent=False),
            lambda s:s['packet_counts'].update({'zone:send:100':1}),
            lambda s:s['packet_counts'].update({'zone:receive:102':0}),
            lambda s:s['packet_counts'].update({'manager:send:6':1}),
            lambda s:s['packet_counts'].update({'manager:send:5':1}),
            lambda s:s['packet_counts'].update({'login:send:99':1})]
        for after in (False,True):
            for i,change in enumerate(mutations):
                # A different initial selection is valid only on the first read.
                if not after and i==13:continue
                r=self.retry_run();bad=p.copy(r.opener.opener.state);change(bad)
                if after:r.opener.opener.after_config=bad
                else:r.opener.opener.state=bad
                with self.subTest(after=after,index=i),self.assertRaises(Exception):r.cleanup()
                self.assertEqual(r.opener.opener.posts,[]);self.assertNotIn('close',r.budget.used)

    def test_closed_after_config_and_retry_drift_are_distinguished(self):
        r=self.retry_run();r.opener.opener.after_config=p.copy(self.reports()[p.CANCEL]['after'])
        r.cleanup();self.assertEqual(r.opener.opener.posts,[]);self.assertTrue(r.report['ended_offline'])
        for change in (lambda s:s.update(retry=2),lambda s:s.update(epoch=26),
                       lambda s:s['transport']['last_close'].update(roles=['login','manager','zone']),
                       lambda s:s.update(character_selection={})):
            r=self.retry_run();bad=p.copy(self.reports()[p.CANCEL]['after']);change(bad);r.opener.opener.after_config=bad
            with self.assertRaises(Exception):r.cleanup()
            self.assertEqual(r.opener.opener.posts,[])

    def test_retry_validator_accepts_only_finite_actual_chain(self):
        reports=self.reports();old=reports[p.FAILURE]['protected_full_public_row_sha256']
        for initial in (21,30,103):
            for retry in (1,2,3,4,5):
                s=p.copy(reports[p.CANCEL]['before']);epoch=initial+retry
                s.update(epoch=epoch,retry=retry);s['character_selection']['epoch']=epoch
                s['transport']['last_close']['epoch']=epoch-1
                self.assertEqual(p.retry_chain(s,initial,old)['epoch'],epoch)
                s=p.copy(reports[p.CANCEL]['after']);s.update(epoch=epoch+1,retry=retry)
                s['transport']['last_close']['epoch']=epoch
                self.assertEqual(p.retry_chain(s,initial,old,closed=True)['retry'],retry)

    def test_historical_retry_sources_frozen_blobs_independent_from_current(self):
        raw=b'old frozen source';sha=hashlib.sha256(raw).hexdigest();source={k:sha for k in p.OWN}
        reports={p.FAILURE:dict(source_sha256_start=source,source_sha256_end=source,source_digest=p.digest(source),
            commit_start=p.FAILURE_COMMIT,commit_end=p.FAILURE_COMMIT,tool_tracked_tree_sha256=source),
            p.CANCEL:dict(source_sha256=sha),p.CLOSURE:dict(source_sha256=sha)}
        def git(args,**kw):return '\n'.join(p.OWN) if args[1]=='ls-tree' else raw
        with patch.object(p.observe.subprocess,'check_output',side_effect=git) as mock:
            result=p.historical_retry_sources(reports);self.assertEqual(set(result),set(p.BRIDGE_PINS))
            self.assertEqual(mock.call_count,5)
        for key in p.OWN:
            with patch.object(p.observe.subprocess,'check_output',side_effect=lambda args,**kw:b'wrong' if args[-1].endswith(':'+key) else git(args,**kw)),self.assertRaises(Exception):
                p.historical_retry_sources(reports)
        reports[p.FAILURE]['commit_end']='0'*40
        with self.assertRaises(Exception):p.historical_retry_sources(reports)

    def test_full_fresh_three_post_ui_path_with_real_guard(self):
        r=self.fresh_run(29,synthetic_assets=True)
        opener=f.FakeOpener();r.opener=p.base.BoundedOpener(opener);r.state=lambda:p.copy(opener.state)
        current_id=dict(epoch=30,selection_id=1)
        def entry_state():
            state=online();state['epoch']=30
            return state
        r.owned=False;r.epoch=None;r.stage='preflight';r.close_observation=None;r.budget=p.reentry.Once()
        r.opener.opener.state=self.fresh_state(29)
        r.journal=Mock(return_value=({'immutable':'original'},'a'*64))
        class Element:
            def __init__(self,selector):self.selector=selector
            def check(self):self.checked=True
            def get_by_role(self,*args,**kwargs):return self
            def click(self):
                path={'#character-login':'/api/login','#character-selection':'/api/characters/select','#live-disconnect':'/api/logout'}[self.selector]
                payload={'/api/login':{'select_character':True},'/api/characters/select':dict(current_id,slot=1,name='1707120701'),'/api/logout':{}}[path]
                route=Mock(request=SimpleNamespace(method='POST',url=p.ORIGIN+path,post_data_json=payload))
                r.guard(route)
                if not route.continue_.called:raise AssertionError('Mock route blocked')
                if path=='/api/login':
                    s=entry_state();s.update(phase='selecting',ready=False,world=None,latest=[],character_selection=dict(current_id,status='waiting'),starter_reward=f.reward_summary(False,selecting=True))
                    s['transport']={'zone_connections':0}
                    s['packet_counts']={k:v for k,v in s['packet_counts'].items() if not k.startswith('zone:') and not k.endswith(':6')}
                elif path=='/api/characters/select':s=entry_state()
                else:s=f.closed(31,30);s['packet_counts']=entry_state()['packet_counts']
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
            def locator(self,selector):return Element(selector)
            def expect_response(self,*args,**kwargs):return contextlib.nullcontext(SimpleNamespace(value=SimpleNamespace(status=200)))
        context=Mock();context.new_page.return_value=Page()
        browser=Mock(version='synthetic-browser');browser.new_context.return_value=context
        playwright=Mock();playwright.chromium.launch.return_value=browser
        api=SimpleNamespace(sync_playwright=lambda:SimpleNamespace(start=lambda:playwright))
        with patch.dict('sys.modules',{'playwright.sync_api':api}),patch.object(p.reentry,'lobby',return_value=current_id):r.normal()
        self.assertEqual(r.report['status'],'observed');self.assertTrue(r.report['passive_reentry_matches'])
        self.assertEqual([v['path'] for v in r.report['requests'] if v['method']=='POST'],['/api/login','/api/characters/select','/api/logout'])
        self.assertTrue(r.report['ended_offline']);self.assertFalse(r.report['moved'])
        context=entry_state()
        self.assertEqual(r.report['reentry_context'],{k:p.copy(context[k]) for k in ('mode','phase','connected','ready','epoch','retry','transport','packet_counts','latest','pending')})
        self.assertFalse(r.report['current_starter_snapshot_available'])
        self.assertEqual(set(r.report['reentry_public']['pets']),{'1:1','1:2','1:3','1:4','1:5','1:19'})

        self.assertEqual(r.report['start_mode'],'fresh_after_retry_close')
        self.assertIsNone(r.report['prior_close'])
        self.assertEqual(r.report['offline_preflight']['epoch'],29)
        self.assertEqual(r.report['reentry_public']['epoch'],30)


if __name__=='__main__':unittest.main()
