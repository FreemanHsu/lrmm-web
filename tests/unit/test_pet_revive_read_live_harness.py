"""T266 pure mocked harness checks; no runtime/config/socket/browser execution."""
import _paths
import contextlib
import importlib.util
import io
import json
import hashlib
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
from starter_reward_session import StarterRewardSession

SOURCE = Path(__file__).resolve().parents[1]/'browser/test_pet_revive_read_live.py'
spec = importlib.util.spec_from_file_location('t266_test', SOURCE)
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)
ID = {'epoch':7, 'selection_id':1}
NPC = dict(key='5:3', id=3, kind=5, resource=28, cell=[120,110])


def reward_summary(selected, selecting=False):
    # Run the REAL production phase/identity projection with an in-memory journal.
    session=object.__new__(StarterRewardSession)
    row=dict(request_id=p.REWARD_ID,profile='starter383-first-grant-v1',
        delivery={'state':'may_have_sent'},prevents_profile_repeat=True,persistence={'state':'unverified'},
        identity={'slot':1,'name':'1707120701','type':0},blocks_actions=False,journal_revision=1)
    state=dict(operations=[row],storage_fault=False,tombstone=p.REWARD_ID,uncertain_mark=None,revision=1)
    session.starter_reward_journal=SimpleNamespace(state=lambda:p.copy(state),faulted=False)
    session.client=SimpleNamespace(character=p.copy(row['identity'])) if selected else SimpleNamespace(character=None) if selecting else None
    session._starter_reward_init_error=session._starter_reward_fault=None
    return session.starter_reward_summary()


def online():
    counts = {f'manager:{d}:{op}':1 for d in ('send','receive') for op in (0,2,6)}
    counts.update({'manager:receive:7':1, 'zone:send:100':1, 'zone:send:105':1})
    return dict(mode='standalone',phase='online',connected=True,ready=True,epoch=7,retry=0,
        character_selection=None,packet_counts=counts,transport={'zone_connections':1},pending=None,
        latest=[dict(slot=0,cell=[110,110],target=[110,110],position_valid=True,generation=1)],
        starter_reward=reward_summary(True),
        pet_revive_capabilities={'28':dict(map='057',name='恢复宠物',open=True,read_only=True)},
        pet_revive_service=dict(service=None,pending=None,uncertain=False),
        npc_session=dict(dialog=None,pending=None,uncertain=False),
        shop_session=dict(catalog=None,pending=None,uncertain=False),
        world=dict(map='057',player=dict(name='1707120701',type=0,cell=[110,110],direction=0,gold=0,
            hp=100,max_hp=100,stats=[0]*14,nickname=1,appearance={'head':8569}),
            inventory=dict(pocket={str(i):dict(slot=i,item=8000+i,count=1) for i in range(12)},equipment={}),
            pets={f'1:{i}':dict(storage=1,slot=i,variant=1,resource=208,record_hex='00'*120,raw_hash='a'*64) for i in range(6)},
            entities={NPC['key']:p.copy(NPC)},skills=[],skill_points=0,quests={},combat={'target':None},pickup_pending={},
            inventory_operation=None,skill_operation=None,shop_operation=None,pet_operation=None,
            pets_snapshot_complete=True,skills_snapshot_complete=True,quests_snapshot_complete=True))


def closed(epoch=8, prior=7, zones=1):
    s = online()
    s.update(phase='offline',connected=False,ready=False,epoch=epoch,world=None,latest=[],starter_reward=reward_summary(False))
    s['transport'] = dict(zone_connections=0,last_close=dict(epoch=prior,complete=True,roles=['login','manager']+['zone']*zones))
    return s


def service_state():
    s = online()
    s['pet_revive_service']['service'] = dict(service='pet_revive',npc=3,resource=28,mode=0,tax_ratio_raw=123,revision=1,request_id='read-1')
    s['packet_counts'].update({'zone:send:155':1,'zone:receive:156':1})
    return s


class Reply(io.BytesIO):
    status = 200
    def __init__(self, url, body):
        super().__init__(json.dumps(body).encode())
        self.url = url
    def geturl(self):
        return self.url


class FakeOpener:
    def __init__(self):
        self.state, self.gets, self.posts = online(), [], []
        self.fail_post, self.after_config = False, None
    def open(self, req, timeout):
        if isinstance(req, str):
            assert req == p.ORIGIN+'/api/config'
            self.gets.append(req)
            if self.after_config is not None:
                self.state = self.after_config
            return Reply(req, {'token':'synthetic-token-only'})
        self.posts.append(req.full_url)
        if self.fail_post:
            raise OSError('synthetic secret must not appear')
        self.state = closed()
        return Reply(req.full_url, {})


class HarnessTests(unittest.TestCase):
    def setUp(self):
        self.stack = contextlib.ExitStack()
        self.addCleanup(self.stack.close)
        # Any accidental network, process, runtime or credentials read fails.
        for name in ('socket.socket','socket.create_connection','subprocess.Popen','urllib.request.urlopen'):
            self.stack.enter_context(patch(name, side_effect=AssertionError('forbidden real IO')))
        self.stack.enter_context(patch.object(p.creation,'read_regular',side_effect=AssertionError('forbidden runtime/config read')))
        self.stack.enter_context(patch.object(p.helper,'static_paths',return_value={'/','/index.html'}))
        self.stack.enter_context(patch.object(p.menu.urllib.request,'build_opener',return_value=Mock()))
        self.stack.enter_context(patch.object(p,'unchanged'))

    def run_fixture(self, opener=None):
        r = p.Run(Path('/synthetic/var/t266-pet-revive-read-test'),{},'a'*40,'b'*64,6,5,1,'c'*40,{})
        r.epoch, r.identity, r.npc, r.stage, r.owned = 7,p.copy(ID),p.copy(NPC),'open',True
        r.save = Mock()
        r.record = Mock()
        r.opener = p.BoundedOpener(opener or FakeOpener())
        r.state = lambda:p.copy(r.opener.opener.state)
        r.close_observation = (7,7,1)
        return r

    def execute(self, r):
        with contextlib.redirect_stdout(io.StringIO()):
            return r.execute()

    def test_current_target_does_not_assume_historical_coordinates(self):
        s = online()
        self.assertEqual(p.target(s,7),NPC)
        s['world']['entities']['5:3']['cell'] = [44,99]
        self.assertEqual(p.target(s,7)['cell'],[44,99])

    def test_no_target_duplicate_or_other_resource_stops(self):
        for entities in ({},{'5:1':dict(NPC,key='5:1',id=1,resource=16)},
                         {'5:3':NPC,'5:4':dict(NPC,key='5:4',id=4)}):
            s=online();s['world']['entities']=entities
            with self.assertRaises(Exception):p.target(s,7)

    def test_wrong_map_old_epoch_retry_and_unknown_range_stop(self):
        for change in (dict(epoch=6),dict(epoch=8),dict(retry=1),dict(phase='reconnecting')):
            s=online();s.update(change)
            with self.assertRaises(Exception):p.target(s,7)
        s=online();s['world']['map']='111'
        with self.assertRaises(Exception):p.target(s,7)
        s=online();s['latest'][0]['position_valid']=False
        with self.assertRaises(Exception):p.near(s,NPC)

    def test_motion_missing_taint_is_valid_initial_entry(self):
        self.assertTrue(p.near(online(),NPC))
        s=online();s['latest'][0]['position_requires_resync']=True
        with self.assertRaises(Exception):p.motion(s)

    def test_range_uses_whole_motion_bound_not_time_or_target_alone(self):
        s=online();s['latest'][0].update(cell=[90,110],target=[116,110],deadline=0)
        self.assertFalse(p.near(s,NPC))
        s['latest'][0].update(cell=[108,110],target=[114,110])
        self.assertTrue(p.near(s,NPC))
        s['latest'][0].update(cell=[104,104],target=[110,110])
        self.assertFalse(p.near(s,NPC))

    def test_assets_complete_and_changed_fields_fail(self):
        before=p.public_assets(online(),7)
        for section in ('pets','inventory','skills','quests','player'):
            after=p.copy(before)
            if section=='pets':after[section]['1:0']['record_hex']='ff'*120
            elif section=='inventory':after[section]['pocket']['0']['count']=2
            elif section=='skills':after[section]=[dict(skill=1,level=1)]
            elif section=='quests':after[section]={'1':{}}
            else:after[section]['hp']=99
            with self.subTest(section=section),self.assertRaises(Exception):p.assert_assets(before,after)
        after=p.copy(before);after['player'].update(cell=[111,110],direction=3)
        p.assert_assets(before,after)

    def test_cardinality_variant_barrier_and_gold_gates(self):
        for mutate in (lambda s:s['world']['pets'].pop('1:0'),
                       lambda s:s['world']['pets']['1:0'].update(variant=0),
                       lambda s:s['world']['player'].update(gold=False),
                       lambda s:s['world'].update(quests_snapshot_complete=False)):
            s=online();mutate(s)
            with self.assertRaises(Exception):p.public_assets(s,7)

    def test_service_requires_current_identity_raw_integer_tax_and_actual_counts(self):
        self.assertEqual(p.received(service_state(),7,NPC,'read-1')['tax_ratio_raw'],123)
        for key,value in [('npc',4),('resource',16),('mode',1),('request_id','old'),('tax_ratio_raw',True),('tax_ratio_raw',256),('revision',0)]:
            s=service_state();s['pet_revive_service']['service'][key]=value
            with self.subTest(key=key),self.assertRaises(Exception):p.received(s,7,NPC,'read-1')
        s=service_state();s['packet_counts']['zone:receive:156']=0
        with self.assertRaises(Exception):p.received(s,7,NPC,'read-1')

    def test_actual_packet_audit_forbids_9f_reward_summon_and_repeated_read(self):
        p.audit(service_state(),0,True,complete=True)
        for opcode in (159,166,161,152,155):
            s=online();s['packet_counts'][f'zone:send:{opcode}']=2 if opcode==155 else 1
            with self.subTest(opcode=opcode),self.assertRaises(Exception):p.audit(s,0,True)

    def allowed(self,path,body,stage='open',**extra):
        return p.permitted('POST',p.ORIGIN+path,{'/'},stage,True,body,ID,NPC,'read-1',**extra)

    def test_request_allowlist_and_exact_fields(self):
        body=dict(epoch=7,request_id='read-1',npc_key='5:3',expected_resource=28)
        self.assertTrue(self.allowed(p.OPEN,body))
        for key,value in [('epoch',6),('epoch',True),('npc_key','5:4'),('expected_resource',16),('mode',0)]:
            modified=dict(body);modified[key]=value
            self.assertFalse(self.allowed(p.OPEN,modified))
        self.assertTrue(self.allowed(p.CLOSE,dict(epoch=7,request_id='read-1'),'close_service'))
        self.assertFalse(self.allowed(p.CLOSE,dict(epoch=7,request_id='old'),'close_service'))
        for path in ('/api/npc/open','/api/npc/select',p.reward.REWARD,'/api/pets/revive','/api/pets/summon','/api/resync','/api/fault'):
            self.assertFalse(self.allowed(path,{}))

    def test_origin_and_read_paths_fixed(self):
        for url in ('http://localhost:18800/api/state','http://127.0.0.1:18801/api/state',p.ORIGIN+'/api/state?x=1',p.ORIGIN+'/api/state#x','https://example.com/',p.ORIGIN+'/api/unknown'):
            self.assertFalse(p.permitted('GET',url,{'/'},'observe',True))
        self.assertTrue(p.permitted('GET',p.ORIGIN+'/api/state',{'/'},'observe',True))

    def test_move_exact_player_only_both_production_shapes(self):
        plans=[dict(epoch=7,targets=[[111,110]]),dict(epoch=7,actors=[dict(slot=0,generation=1,target=[111,110])])]
        for body in plans:
            self.assertTrue(self.allowed(p.MOVE,body,'walk',planned=body))
            self.assertFalse(self.allowed(p.MOVE,body,'open',planned=body))
        for body in (dict(epoch=7,targets=[[111,110],[111,111]]),dict(epoch=True,targets=[[111,110]]),
                     dict(epoch=7,actors=[dict(slot=1,generation=1,target=[111,110])]),
                     dict(epoch=7,actors=[dict(slot=0,generation=True,target=[111,110])])):
            self.assertFalse(self.allowed(p.MOVE,body,'walk',planned=body))

    def test_one_attempt_budget_close_shared_and_move_limit(self):
        b=p.Budget()
        for path in ('/api/login','/api/characters/select',p.OPEN,p.CLOSE,'/api/logout'):
            b.claim(path)
            with self.assertRaises(Exception):b.claim(path)
        with self.assertRaises(Exception):b.claim('/api/characters/cancel')
        for _ in range(p.MAX_MOVES):b.claim(p.MOVE)
        with self.assertRaises(Exception):b.claim(p.MOVE)

    def test_closed_zero_config_or_post_even_if_close_already_budgeted(self):
        o=FakeOpener();o.state=closed();r=self.run_fixture(o);r.budget.claim('/api/logout')
        r.cleanup()
        self.assertTrue(r.report['ended_offline']);self.assertEqual(o.gets,[]);self.assertEqual(o.posts,[])

    def test_cleanup_one_authenticated_owned_close(self):
        o=FakeOpener();r=self.run_fixture(o);r.cleanup()
        self.assertEqual(o.posts,[p.ORIGIN+'/api/logout']);self.assertEqual(len(o.gets),1)
        r.cleanup()
        self.assertEqual(len(o.posts),1)

    def test_unknown_close_never_retries(self):
        o=FakeOpener();o.fail_post=True;r=self.run_fixture(o)
        with self.assertRaises(Exception):r.cleanup()
        with self.assertRaises(Exception):r.cleanup()
        self.assertEqual(len(o.posts),1)

    def test_foreign_epoch_retry_or_incomplete_close_not_touched(self):
        states=[dict(online(),epoch=8),dict(online(),retry=1),closed()]
        states[-1]['transport']['last_close']['complete']=False
        for s in states:
            o=FakeOpener();o.state=s;r=self.run_fixture(o)
            with self.assertRaises(Exception):r.cleanup()
            self.assertEqual(o.gets,[]);self.assertEqual(o.posts,[])

    def test_closed_during_auth_zero_post_replacement_during_auth_refused(self):
        o=FakeOpener();o.after_config=closed();r=self.run_fixture(o);r.cleanup();self.assertEqual(o.posts,[])
        o=FakeOpener();o.after_config=dict(online(),epoch=8);r=self.run_fixture(o)
        with self.assertRaises(Exception):r.cleanup()
        self.assertEqual(o.posts,[])

    def test_missing_target_failure_cleans_owned_only_and_remains_failed(self):
        o=FakeOpener();r=self.run_fixture(o)
        s=online();s['world']['entities']={}
        r.normal=lambda:p.target(s,7)
        self.assertEqual(self.execute(r),1)
        self.assertTrue(r.report['ended_offline']);self.assertEqual(len(o.posts),1)
        self.assertNotIn('tax_observed',r.report)

    def test_asset_change_retained_before_failure_cleanup(self):
        o=FakeOpener();r=self.run_fixture(o)
        r.baseline=p.public_assets(o.state,7)
        o.state['world']['inventory']['pocket']['0']['count']=2
        r.normal=lambda:r.inspect(r.state())
        self.assertEqual(self.execute(r),1)
        self.assertEqual(r.report['last_public']['inventory']['pocket']['0']['count'],2)
        self.assertTrue(r.report['ended_offline'])

    def test_cleanup_failure_report_redacts_exception_and_requests_root(self):
        o=FakeOpener();o.fail_post=True;r=self.run_fixture(o)
        r.normal=Mock(side_effect=RuntimeError('password=synthetic'))
        self.assertEqual(self.execute(r),1)
        self.assertTrue(r.report['root_action_required'])
        self.assertNotIn('password=synthetic',json.dumps(r.report))
        self.assertNotIn('synthetic secret must not appear',json.dumps(r.report))
        self.assertNotIn('synthetic-token-only',json.dumps(r.report))

    def test_journal_current_envelope_and_immutable_historical_operation(self):
        op=dict(request={'request_id':p.REWARD_ID},delivery={'state':'may_have_sent','reason':None},
                baseline={'snapshot':{'identity':{'slot':1,'name':'1707120701','type':0}}},
                postcondition={k:dict(state='visible_targets_match',snapshot={'epoch':e}) for k,e in [('destination_entry',3),('reentry',5)]})
        data=dict(epoch_high_water=6,tombstone=p.REWARD_ID,operations=[op])
        with patch.object(p.observe,'validate_journal',side_effect=lambda v:v):
            self.assertEqual(p.journal_operation(data,6),op)
            for mutate in (lambda d:d.update(epoch_high_water=5),lambda d:d.update(tombstone='old'),
                           lambda d:d['operations'][0]['postcondition'].update(reentry=None)):
                changed=p.copy(data);mutate(changed)
                with self.assertRaises(Exception):p.journal_operation(changed,6)

    def test_failed_run_still_checks_original_operation_after_owned_close(self):
        r=self.run_fixture();r.initial_operation={'a':1};r.journal=Mock(return_value=({'a':2},'h'))
        r.normal=Mock(side_effect=RuntimeError())
        self.assertEqual(self.execute(r),1)
        self.assertIn('reward_integrity_error',r.report)
        self.assertEqual(r.report['original_reward_operation_sha256_after'],p.digest({'a':2}))

    def test_original_public_receipt_preserved_except_envelope_revision(self):
        r=self.run_fixture();r.initial_receipt=p.original_receipt(r.state())
        r.opener.opener.state['starter_reward']['operations'][0]['journal_revision']=2
        r.inspect(r.state())
        r.opener.opener.state['starter_reward']['operations'][0]['operation_revision']=100
        with self.assertRaises(Exception):r.inspect(r.state())
        self.assertEqual(r.report['original_receipt_last']['operation_revision'],100)

    def test_real_production_summary_hides_receipts_without_selected_identity(self):
        self.assertEqual(reward_summary(False)['operations'],[])
        self.assertEqual(reward_summary(False,selecting=True)['operations'],[])
        self.assertEqual(len(reward_summary(True)['operations']),1)
        p.unselected_receipts(closed())
        with self.assertRaises(Exception):p.original_receipt(closed())
        selecting=closed();selecting['phase']='selecting';p.unselected_receipts(selecting)
        with self.assertRaises(Exception):p.original_receipt(selecting)
        self.assertEqual(p.original_receipt(online())['request_id'],p.REWARD_ID)

    def test_http_and_deadline_limits(self):
        o=Mock();b=p.BoundedOpener(o);b.remaining=0
        with self.assertRaises(Exception):b.open(p.ORIGIN+'/api/state')
        b.remaining=1;b.end=0
        with self.assertRaises(Exception):b.open(p.ORIGIN+'/api/state')
        o.open.assert_not_called()

    def test_guard_blocks_unknown_endpoint_before_forward_or_state_read(self):
        r=self.run_fixture();r.state=Mock(side_effect=AssertionError('should not read'))
        route=Mock(request=SimpleNamespace(method='POST',url=p.ORIGIN+'/api/pets/summon',post_data_json={}))
        r.guard(route);route.abort.assert_called_once();route.continue_.assert_not_called();r.state.assert_not_called()

    def test_guard_claims_open_once_and_refuses_second_unknown_delivery(self):
        r=self.run_fixture()
        body=dict(epoch=7,request_id='read-1',npc_key='5:3',expected_resource=28)
        req=SimpleNamespace(method='POST',url=p.ORIGIN+p.OPEN,post_data_json=body)
        route=Mock(request=req);r.guard(route);route.continue_.assert_called_once()
        second=Mock(request=req);r.guard(second);second.abort.assert_called_once()
        self.assertEqual([v['path'] for v in r.report['requests']],[p.OPEN])

    def test_guard_old_epoch_blocks_open(self):
        r=self.run_fixture();r.opener.opener.state['epoch']=6
        body=dict(epoch=7,request_id='read-1',npc_key='5:3',expected_resource=28)
        route=Mock(request=SimpleNamespace(method='POST',url=p.ORIGIN+p.OPEN,post_data_json=body))
        r.guard(route);route.abort.assert_called_once();self.assertNotIn(p.OPEN,r.budget.used)

    def test_cli_never_executes_without_complete_explicit_authorization(self):
        for args in ([],['--exclusive-root-lease'],['--read-only-service'],
                     ['--print-source-digest','--read-only-service'],['--read-only-service','--read-only-service']):
            with self.subTest(args=args),patch.object(p,'hashes') as h,patch.object(p,'Run') as run:
                with self.assertRaises(Exception):p.main(args)
                h.assert_not_called();run.assert_not_called()

    def test_cli_has_no_url_sql_or_runtime_override(self):
        for flag in ('--url','--sql','--setup-doc','--journal','--live','--gateway-pid'):
            with contextlib.redirect_stderr(io.StringIO()),self.assertRaises(SystemExit):p.parser().parse_args([flag,'x'])

    def test_production_actions_only_ui_and_no_private_sender_eval(self):
        text=SOURCE.read_text()
        self.assertIn("locator('#world').click",text)
        self.assertIn("get_by_role('button', name='进入游戏'",text)
        self.assertNotIn('w.command(',p.PLAN)
        self.assertNotIn('.live.post(',text)
        self.assertNotIn('.live.move(',text)
        self.assertNotIn('dispatchEvent(',text)
        self.assertNotIn('route.fulfill',text)
        self.assertNotIn('force_own_logout',text)
        self.assertNotIn('119,108',p.PLAN)

    def test_source_digest_covers_helper_chain_and_new_unit_file(self):
        with patch.object(p.observe,'hashes',return_value={'prior.py':'h'}),patch.object(p.creation,'read_regular',return_value=b'synthetic'):
            result=p.hashes()
        self.assertIn('prior.py',result)
        self.assertIn('tests/browser/test_pet_revive_read_live.py',result)
        self.assertIn('tests/unit/test_pet_revive_read_live_harness.py',result)

    def test_actual_http_static_bytes_compared_to_frozen_disk_not_substituted(self):
        r=self.run_fixture();r.static={'/'}
        r.source={'web/index.html':hashlib.sha256(b'expected').hexdigest()}
        reply=SimpleNamespace(url=p.ORIGIN+'/',status=200,body=lambda:b'changed')
        r.response(reply)
        self.assertEqual(r.report['assets']['/'],hashlib.sha256(b'changed').hexdigest())
        self.assertEqual(r.report['errors'],[dict(source='asset_fingerprint')])
        r.report['errors']=[]
        reply.body=lambda:b'expected';r.response(reply)
        self.assertEqual(r.report['errors'],[])

    def test_full_normal_ui_sequence_with_only_mocked_browser_and_http(self):
        r=self.run_fixture();r.owned=False;r.epoch=None;r.stage='preflight';r.close_observation=None
        r.opener.opener.state=closed(6,5)
        r.journal=Mock(return_value=({'immutable':'original'},'a'*64))
        r.shot=Mock()
        class Element:
            def __init__(self, selector):self.selector=selector
            def check(self):pass
            def select_option(self, value):self.value=value
            def get_by_role(self,*args,**kwargs):return self
            def click(self,**kwargs):
                path={'#character-login':'/api/login','#character-selection':'/api/characters/select',
                      '#pet-revive-open':p.OPEN,'#pet-revive-close':p.CLOSE,'#live-disconnect':'/api/logout'}[self.selector]
                body={'/api/login':{'select_character':True},'/api/characters/select':dict(ID,slot=1,name='1707120701'),
                      p.OPEN:dict(epoch=7,request_id='read-1',npc_key='5:3',expected_resource=28),
                      p.CLOSE:dict(epoch=7,request_id='read-1'),'/api/logout':{}}[path]
                route=Mock(request=SimpleNamespace(method='POST',url=p.ORIGIN+path,post_data_json=body))
                r.guard(route)
                if not route.continue_.called:raise AssertionError('Mock route blocked')
                if path=='/api/login':
                    s=online();s.update(phase='selecting',ready=False,world=None,latest=[],character_selection=dict(ID,status='waiting'),starter_reward=reward_summary(False,selecting=True))
                    s['transport']={'zone_connections':0}
                    s['packet_counts']={k:v for k,v in s['packet_counts'].items() if not k.startswith('zone:') and not k.endswith(':6')}
                elif path=='/api/characters/select':s=online()
                elif path==p.OPEN:s=service_state()
                elif path==p.CLOSE:
                    s=service_state();s['pet_revive_service']['service']=None
                else:
                    s=closed();s['packet_counts']=service_state()['packet_counts']
                r.opener.opener.state=s
        class Page:
            def set_default_timeout(self,*args):pass
            def on(self,*args):pass
            def goto(self,*args):r.report['responses'].append(dict(path='/api/events',status=200))
            def wait_for_function(self,*args,**kwargs):pass
            def wait_for_timeout(self,*args):pass
            def evaluate(self,*args,**kwargs):return True
            def locator(self,selector):return Element(selector)
            def expect_response(self,*args,**kwargs):
                return contextlib.nullcontext(SimpleNamespace(value=SimpleNamespace(status=200)))
        page=Page();context=Mock();context.new_page.return_value=page
        browser=Mock(version='mock-browser');browser.new_context.return_value=context
        playwright=Mock();playwright.chromium.launch.return_value=browser
        sync_api=SimpleNamespace(sync_playwright=lambda:SimpleNamespace(start=lambda:playwright))
        with patch.dict('sys.modules',{'playwright.sync_api':sync_api}),patch.object(p.reentry,'lobby',return_value=ID):
            self.assertEqual(self.execute(r),0)
        self.assertEqual([row['path'] for row in r.report['requests'] if row['method']=='POST'],
                         ['/api/login','/api/characters/select',p.OPEN,p.CLOSE,'/api/logout'])
        self.assertEqual(r.report['service']['tax_ratio_raw'],123)
        self.assertTrue(r.report['original_reward_unchanged'])
        self.assertTrue(r.report['assets_unchanged'])
        self.assertTrue(r.report['ended_offline'])
        self.assertEqual(r.shot.call_count,2)
        browser.close.assert_called_once();playwright.stop.assert_called_once()

    def test_output_requires_new_direct_child_and_refuses_symlinks(self):
        with patch.object(Path,'is_symlink',return_value=False),patch.object(Path,'exists',return_value=False):
            self.assertEqual(p.fresh_output('var/t266-pet-revive-read-01').name,'t266-pet-revive-read-01')
            for value in ('var/t266-pet-revive-read-01/nested','var/other','../elsewhere','/tmp/t266-pet-revive-read-01'):
                with self.assertRaises(Exception):p.fresh_output(value)
        with patch.object(Path,'is_symlink',return_value=True):
            with self.assertRaises(Exception):p.fresh_output('var/t266-pet-revive-read-01')
        with patch.object(Path,'is_symlink',return_value=False),patch.object(Path,'exists',return_value=True):
            with self.assertRaises(Exception):p.fresh_output('var/t266-pet-revive-read-01')


if __name__ == '__main__':
    unittest.main()
