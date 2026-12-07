"""T359 synthetic offline tests; no live report is produced or archived."""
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
from unittest.mock import Mock,patch
from pet_lifecycle import PetLifecycle
from owner_pet_session import _rows
import test_pet_revive_scroll_live_harness as sf

SOURCE=Path(__file__).resolve().parents[1]/'browser/test_pet_management_live.py'
spec=importlib.util.spec_from_file_location('t359_test',SOURCE)
p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
ID=dict(epoch=7,selection_id=1)


def scroll_states():
    a,b=sf.online(),sf.revived()
    for s in (a,b):
        s['epoch']=5;s['world']['player'].update(level=1,entity_id=10)
    for op in (b['pet_revive_scroll_operation'],*b['pet_revive_scroll_operations']):op['epoch']=5
    return a,b


def prior():
    a,b=scroll_states();before=p.reward.public_snapshot(a);after=p.reward.public_snapshot(b)
    body=sf.body(a);body['epoch']=5
    proof=p.scroll.confirmed(b,before,body,a['packet_counts'])
    source={'tests/browser/test_pet_revive_scroll_live.py':'a'*64}
    receipt=p.base.original_receipt(b)
    return dict(tool='T354',status='observed',errors=[],synthetic_events=False,actual_game_server=True,
        ended_offline=True,bounded_scroll_confirmed=True,revived=True,other_assets_unchanged=True,
        original_reward_unchanged=True,source_hashes_stable=True,assets_stable=True,cancel_zero_post=True,
        refresh_zero_c3=True,authorize_one_scroll_consumption_attested=True,before_public=before,
        after_public=after,before_scroll_public=p.copy(before),last_public=p.copy(after),scroll_intent=body,
        confirmation_evidence=proof,refresh_confirmation=p.copy(proof),counts_before=a['packet_counts'],
        closes=[dict(epoch=5,complete=True,roles=['login','manager','zone'])],
        requests=[dict(method='POST',path=x) for x in ('/api/login','/api/characters/select',p.scroll.SCROLL,'/api/logout')],
        original_reward_operation_sha256=p.OPERATION_SHA,original_reward_operation_sha256_after=p.OPERATION_SHA,
        original_receipt_before=receipt,original_receipt_last=p.copy(receipt),source_sha256_start=source,
        source_sha256_end=p.copy(source),source_digest=p.digest(source),commit_start='a'*40,commit_end='a'*40,
        tool_tracked_tree_sha256=p.copy(source))


def recovery_pair():
    original=prior()
    original.update(status='failed',failed_stage='refresh',ended_offline=False,root_action_required=True,
                    closes=[],revived=False,cleanup_error={'type':'HarnessFailure'})
    original['requests']=original['requests'][:-1]
    for key in ('bounded_scroll_confirmed','other_assets_unchanged','original_reward_unchanged',
                'refresh_zero_c3','refresh_confirmation','original_reward_operation_sha256_after'):
        original.pop(key,None)
    before=online()[0];before.update(epoch=9,retry=4)
    before['transport'].update(last_close=dict(epoch=8,complete=True,roles=['login','manager','zone']))
    history=dict(original['confirmation_evidence']['receipt'],prior_session=True)
    before['pet_revive_scroll_operation']=history
    final=sf.fixtures.closed(10,9);final['retry']=4
    final['transport']=dict(last_close=dict(epoch=9,complete=True,roles=['login','manager','zone']),
                           manager_login_result=None,zone_port=None,zone_connections=0,handoffs=[])
    final['packet_counts']=p.copy(before['packet_counts'])
    final.update(pet_revive_scroll_operation=p.copy(history),pet_revive_scroll_operations=[],pet_revive_operation=None)
    closure=dict(tool='T361',tool_sha256=p.T361_TOOL_SHA,status='observed',predecessor_sha256=p.T354_FAILED_SHA,
                 requests=[dict(method='POST',path='/api/logout')],actual_game_server=True,synthetic_events=False,
                 consumption_repeated=False,ended_offline=True,owned_epoch=9,retry=4,before_state=before,final_state=final)
    return original,closure


def online():
    s=sf.online();s['world']['player'].update(level=1,entity_id=20)
    life=PetLifecycle(7)
    for seq,(key,row) in enumerate(s['world']['pets'].items(),1):
        raw=bytearray.fromhex(row['record_hex'])
        if key=='1:1':raw[30]=0;raw[82:86]=raw[86:90]
        life.apply(b'\x67'+raw,7,seq)
    s['world']['pets']=_rows(life.snapshot()['records']);s['world']['inventory']['pocket']['2']['count']=9
    return s,life


def body(path,state):
    return p.intent(path,dict(epoch=7,request_id='synthetic-summon' if path==p.SUMMON else 'synthetic-recall',
        active_slot=0,expected_source=state['world']['pets']['1:1' if path==p.SUMMON else '0:0'],
        **(dict(pocket_slot=1,expected_target=None) if path==p.SUMMON else {})),7,p.reward.public_snapshot(state))


def sequence(rejected=False):
    a,life=online();summon=body(p.SUMMON,a);b=p.copy(a)
    if rejected:
        b['packet_counts'].update({'zone:send:141':1,'zone:receive:144':1})
    else:
        life.apply(bytes((0x8f,1,0)),7,7)
        row=_rows(life.snapshot()['records'])['0:0']
        life.apply(struct.pack('<BB14HB',0xbc,0,*row['stats'],row['synergy']),7,8)
        b['world']['pets']=_rows(life.snapshot()['records'])
        b['packet_counts'].update({'zone:send:141':1,'zone:receive:143':1,'zone:receive:188':1})
        b['latest'].append(dict(slot=1,cell=[110,110],target=[110,110],position_valid=True,generation=2))
    b['world']['pet_operation']=dict(kind='pet_summon',request_id=summon['request_id'],epoch=7,
        source_generation=summon['expected_source']['generation'],pocket_slot=1,active_slot=0,status='rejected' if rejected else 'confirmed')
    if rejected:return a,b,None,summon,None
    recall=body(p.RECALL,b);c=p.copy(b)
    life.apply(bytes((0x53,0)),7,9)
    life.apply(struct.pack('<BBB3I',0x8e,0,0,0,0,0),7,10)
    raw=bytearray.fromhex(a['world']['pets']['1:1']['record_hex']);raw[1]=0
    for offset in (104,110,116):struct.pack_into('<I',raw,offset,0)
    life.apply(b'\x67'+raw,7,11)
    c['world']['pets']=_rows(life.snapshot()['records']);c['latest']=c['latest'][:1]
    c['packet_counts'].update({'zone:send:140':1,'zone:receive:83':1,'zone:receive:142':1,'zone:receive:103':7})
    c['world']['pet_operation']=dict(kind='pet_recall',request_id=recall['request_id'],epoch=7,
        source_generation=recall['expected_source']['generation'],pocket_slot=0,active_slot=0,status='confirmed')
    return a,b,c,summon,recall


class HarnessTests(unittest.TestCase):
    def setUp(self):
        self.stack=contextlib.ExitStack();self.addCleanup(self.stack.close)
        for name in ('socket.socket','socket.create_connection','subprocess.Popen','urllib.request.urlopen'):
            self.stack.enter_context(patch(name,side_effect=AssertionError('forbidden real IO')))
        self.stack.enter_context(patch.object(p.creation,'read_regular',side_effect=AssertionError('forbidden runtime read')))
        self.stack.enter_context(patch.object(p.helper,'static_paths',return_value=p.REQUIRED_STATIC))
        self.stack.enter_context(patch.object(p.base.menu.urllib.request,'build_opener',return_value=Mock()))
        self.stack.enter_context(patch.object(p,'unchanged'))

    def run_fixture(self):
        r=p.Run(Path('/synthetic/var/t359-pet-management-test'),{},'a'*40,'b'*64,6,5,1,'c'*40,{},
                prior=prior(),prior_path='var/synthetic/report.json',prior_sha='d'*64)
        r.epoch,r.identity,r.stage,r.owned=7,p.copy(ID),'summon',True
        r.save=Mock();r.record=Mock();opener=sf.fixtures.FakeOpener();opener.state=online()[0]
        r.opener=p.base.BoundedOpener(opener);r.state=lambda:p.copy(opener.state)
        r.close_observation=(7,7,1);r.baseline=p.current_assets(opener.state,7)
        r.report['cancel_zero_post']=True;r.budget.claim('/api/login')
        return r

    def route(self,r,path=p.SUMMON,payload=None):
        if payload is None:payload=body(path,r.state())
        route=Mock(request=SimpleNamespace(method='POST',url=p.ORIGIN+path,post_data_json=payload))
        r.guard(route);return route

    def execute(self,r):
        with contextlib.redirect_stdout(io.StringIO()):return r.execute()

    def test_prior_requires_real_completion_and_consistent_full_after_evidence(self):
        self.assertEqual(p.validate_prior(prior())['tool'],'T354')
        edits=[('status','failed'),('synthetic_events',True),('ended_offline',False),('bounded_scroll_confirmed',False),
               ('root_action_required',True),('source_digest','b'*64),('closes',[]),('errors',[{}])]
        for key,value in edits:
            r=prior();r[key]=value
            with self.subTest(key=key),self.assertRaises(Exception):p.validate_prior(r)
        for key in ('receipt','target','packet_counts_after'):
            r=prior();r['confirmation_evidence'][key]={}
            with self.subTest(key=key),self.assertRaises(Exception):p.validate_prior(r)
        r=prior();r['after_public']['inventory']['pocket']['2']['count']=8
        with self.assertRaises(Exception):p.validate_prior(r)

    def test_failed_consumption_needs_separate_complete_recovery_without_rewriting_original(self):
        original,closure=recovery_pair()
        prior_copy=p.copy(original);close_copy=p.copy(closure)
        self.assertEqual(p.validate_prior(original,closure)['status'],'failed')
        self.assertEqual(original,prior_copy);self.assertEqual(closure,close_copy)
        self.assertFalse(p.validate_continuation(closure,original)['browser_refresh_verified'])
        with self.assertRaises(Exception):p.validate_prior(original)
        for change in ('sha','requests','retry','epoch','close','count','asset','receipt','repeat','ready','source_status'):
            a,b=recovery_pair()
            if change=='sha':b['predecessor_sha256']='0'*64
            elif change=='requests':b['requests'].append(dict(method='POST',path=p.scroll.SCROLL))
            elif change=='retry':b['before_state']['retry']=0
            elif change=='epoch':b['final_state']['epoch']+=1
            elif change=='close':b['final_state']['transport']['last_close']['roles']=['login','manager']
            elif change=='count':b['before_state']['packet_counts']['zone:send:195']=1
            elif change=='asset':b['before_state']['world']['inventory']['pocket']['2']['count']=8
            elif change=='receipt':b['before_state']['pet_revive_scroll_operation']['prior_session']=False
            elif change=='repeat':b['consumption_repeated']=True
            elif change=='ready':b['before_state']['ready']=False
            else:a['status']='observed'
            with self.subTest(change=change),self.assertRaises(Exception):p.validate_prior(a,b)

    def test_failure_bridge_loader_pins_both_hashes_and_historical_source(self):
        a,b=recovery_pair()
        names={'tests/browser/test_pet_revive_scroll_live.py','gateway/pet_revive_scroll.py','gateway/pet_revive_scroll_session.py'}
        source={name:hashlib.sha256(b'right').hexdigest() for name in names}
        a.update(source_sha256_start=source,source_sha256_end=p.copy(source),source_digest=p.digest(source),tool_tracked_tree_sha256=p.copy(source))
        with patch.object(p,'read_report',side_effect=lambda path,sha:a if path.endswith('report.json') else b),patch.object(p.observe.subprocess,'check_output',side_effect=lambda args,**kwargs:'\n'.join(names) if args[1]=='ls-tree' else b'right'):
            result=p.prior_report('var/synthetic/report.json',p.T354_FAILED_SHA,'var/synthetic/close.json',p.T361_SHA)
            self.assertEqual(result['status'],'failed')
            for original_sha,close_sha in (('0'*64,p.T361_SHA),(p.T354_FAILED_SHA,'0'*64)):
                with self.assertRaises(Exception):p.prior_report('var/synthetic/report.json',original_sha,'var/synthetic/close.json',close_sha)

    def test_prior_path_sha_bound_before_historical_io(self):
        raw=json.dumps(prior()).encode()
        with patch.object(p.creation,'read_regular',return_value=raw),patch.object(p.observe.subprocess,'check_output') as git:
            with self.assertRaises(Exception):p.prior_report('var/synthetic/report.json','0'*64)
            git.assert_not_called()
        for path in ('/tmp/report.json','var/not-report.txt','docs/CURRENT.md'):
            with self.assertRaises(Exception):p.prior_report(path,'d'*64)

    def test_t215_reentry_compares_new_actual_raw_not_old_generation_origin(self):
        old=prior()['after_public'];current=p.current_assets(online()[0],7)
        self.assertTrue(p.compare_reentry(old,current)['matches'])
        self.assertNotEqual(old['pets']['1:1']['origin'],current['pets']['1:1']['origin'])
        for what in ('inventory','unrelated','target_raw','target_projection','generation','player','epoch'):
            b=p.copy(current)
            if what=='inventory':b['inventory']['pocket']['2']['count']=10
            elif what=='unrelated':b['pets']['1:2']['variant']=0
            elif what=='target_raw':b['pets']['1:1']['record_hex']='00'*120
            elif what=='target_projection':b['pets']['1:1']['provenance']='revive'
            elif what=='generation':b['pets']['1:1']['generation']=True
            elif what=='player':b['player']['gold']=1
            else:b['epoch']=5
            with self.subTest(what=what),self.assertRaises(Exception):p.compare_reentry(old,b)

    def test_complete_confirmations_require_8f_bc_then_53_8e_67_and_first_empty_zero(self):
        a,b,c,summon,recall=sequence();public=p.current_assets(a,7)
        p.confirmation(b,public,summon,p.SUMMON,a['packet_counts'])
        self.assertEqual(p.confirmation(c,public,recall,p.RECALL,b['packet_counts'])['receipt']['pocket_slot'],0)
        for state,path,request,counts,keys in ((b,p.SUMMON,summon,a['packet_counts'],('zone:send:141','zone:receive:143','zone:receive:188')),
             (c,p.RECALL,recall,b['packet_counts'],('zone:send:140','zone:receive:83','zone:receive:142','zone:receive:103'))):
            for key in keys:
                bad=p.copy(state);bad['packet_counts'][key]=counts.get(key,0)
                with self.subTest(key=key),self.assertRaises(Exception):p.confirmation(bad,public,request,path,counts)
        bad=p.copy(c);bad['world']['pet_operation']['pocket_slot']=1
        with self.assertRaises(Exception):p.confirmation(bad,public,recall,p.RECALL,b['packet_counts'])

    def test_exact_90_rejection_is_separate_and_never_recall(self):
        a,b,_,summon,_=sequence(True)
        proof=p.confirmation(b,p.current_assets(a,7),summon,p.SUMMON,a['packet_counts'],True)
        self.assertEqual(proof['receipt']['status'],'rejected')
        for key in ('zone:receive:143','zone:receive:188'):
            bad=p.copy(b);bad['packet_counts'][key]=1
            with self.assertRaises(Exception):p.confirmation(bad,p.current_assets(a,7),summon,p.SUMMON,a['packet_counts'],True)
        r=self.run_fixture();self.route(r);r.opener.opener.state=b;r.stage='recall'
        self.route(r,p.RECALL,{}).abort.assert_called_once()
        self.assertNotIn(p.RECALL,r.budget.used)

    def test_asset_changes_fail_including_other_pet_owner_inventory_and_target_identity(self):
        a,b,c,_,_=sequence();public=p.current_assets(a,7)
        for state,phase in ((b,'summoned'),(c,'recalled')):
            for what in ('gold','cell','item','unrelated','identity','count'):
                bad=p.current_assets(state,7)
                if what=='gold':bad['player']['gold']=1
                elif what=='cell':bad['player']['cell'][0]+=1
                elif what=='item':bad['inventory']['pocket']['2']['count']=8
                elif what=='unrelated':bad['pets']['1:2']['generation']+=100
                elif what=='identity':bad['pets']['0:0' if phase=='summoned' else '1:0']['resource']+=1
                else:bad['pets']['1:19']=p.copy(bad['pets']['1:2'])
                with self.subTest(phase=phase,what=what),self.assertRaises(Exception):p.compare_assets(public,bad,phase)

    def test_allowlist_budgets_and_no_unknown_second_dispatch(self):
        r=self.run_fixture();self.route(r).continue_.assert_called_once();self.route(r).abort.assert_called_once()
        self.assertEqual(sum(x['path']==p.SUMMON for x in r.report['requests']),1)
        for path in (p.scroll.SCROLL,'/api/pets/revive/one','/api/move','/api/pets/move','/api/resync','/api/npc/starter-reward'):
            r=self.run_fixture();r.state=Mock(side_effect=AssertionError('must not read'))
            self.route(r,path,{}).abort.assert_called_once();r.state.assert_not_called()
        b=p.Budget();b.claim('/api/logout')
        with self.assertRaises(Exception):b.claim('/api/characters/cancel')
        for stage in ('preview','cancel_preview','refresh','recall'):
            self.assertFalse(p.permitted('POST',p.ORIGIN+p.SUMMON,{},stage,True,body(p.SUMMON,online()[0]),ID,p.current_assets(online()[0],7)))

    def test_guard_revalidates_generation_cancel_assets_and_owner(self):
        for key in ('epoch','generation','count','cancel'):
            r=self.run_fixture()
            if key=='epoch':r.opener.opener.state['epoch']=8
            elif key=='generation':r.opener.opener.state['world']['pets']['1:1']['generation']+=1
            elif key=='count':r.opener.opener.state['world']['inventory']['pocket']['2']['count']=8
            else:r.report['cancel_zero_post']=False
            with self.subTest(key=key):self.route(r).abort.assert_called_once();self.assertNotIn(p.SUMMON,r.budget.used)

    def test_cleanup_captures_final_same_owner_after_response_failure_without_upgrading_success(self):
        for partial in (False,True):
            r=self.run_fixture();a,b,_,_,_=sequence()
            if partial:b.update(phase='reconnecting',ready=False);b['world']['pet_operation']['status']='unconfirmed'
            def fail():
                self.route(r).continue_.assert_called_once();r.opener.opener.state=b
                raise OSError('synthetic private token=never-log')
            r.normal=fail
            self.assertEqual(self.execute(r),1)
            observed=r.report['last_owned_observation']
            self.assertEqual(observed['operation'],b['world']['pet_operation'])
            self.assertEqual(observed['public']['pets'],b['world']['pets'])
            self.assertEqual(r.opener.opener.posts,[p.ORIGIN+'/api/logout'])
            self.assertTrue(r.report['ended_offline']);self.assertNotIn('never-log',json.dumps(r.report))
            self.assertNotIn('after_public',r.report)

    def test_cleanup_never_adopts_replacement_epoch_retry_owner_map_or_retries_close(self):
        for key in ('epoch','retry','name','type','map'):
            r=self.run_fixture();self.route(r);before=p.copy(r.report['last_owned_observation'])
            s=r.opener.opener.state
            if key in ('epoch','retry'):s[key]+=1
            elif key=='map':s['world']['map']='111'
            else:s['world']['player'][key]='other' if key=='name' else 1
            r.normal=Mock(side_effect=OSError('fail'))
            self.assertEqual(self.execute(r),1);self.assertTrue(r.report['root_action_required'])
            self.assertEqual(r.report['last_owned_observation'],before);self.assertEqual(r.opener.opener.posts,[])
        r=self.run_fixture();r.opener.opener.fail_post=True;r.normal=Mock(side_effect=OSError('fail'))
        self.execute(r)
        with self.assertRaises(Exception):r.cleanup()
        self.assertEqual(r.opener.opener.posts,[p.ORIGIN+'/api/logout'])

    def test_import_help_digest_and_incomplete_cli_are_offline(self):
        with patch.object(p.base.menu.urllib.request,'build_opener',side_effect=AssertionError('no transport')):
            spec=importlib.util.spec_from_file_location('t359_import',SOURCE);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        for argv in ([],['--exclusive-root-lease'],['--exclusive-root-lease']*2,['--print-source-digest','--fresh-start']):
            with patch.object(p,'hashes') as hashes,patch.object(p,'Run') as run,self.assertRaises(Exception):p.main(argv)
            hashes.assert_not_called();run.assert_not_called()
        with patch.object(p,'hashes',return_value={'offline':'only'}),patch.object(p,'Run') as run,contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(p.main(['--print-source-digest']),0);run.assert_not_called()
        with patch.object(p,'hashes') as hashes,contextlib.redirect_stdout(io.StringIO()),self.assertRaises(SystemExit) as done:p.main(['--help'])
        self.assertEqual(done.exception.code,0);hashes.assert_not_called()

    def test_cli_requires_frozen_loaded_management_and_fresh_process_for_retry_bridge(self):
        args=['--exclusive-root-lease','--source-commit','a'*40,'--source-digest',p.digest({}),
              '--loaded-gateway-commit','c'*40,'--expected-offline-epoch','40',
              '--revive-report','var/synthetic/report.json','--revive-report-sha256',p.T354_FAILED_SHA,
              '--continuation-report','var/synthetic/close.json','--continuation-sha256',p.T361_SHA,
              '--output','var/t359-pet-management-unit']
        loaded={name:'x' for name in p.PRODUCTION if name.startswith('gateway/')}
        with patch.object(p,'hashes',return_value={}),patch.object(p.selection,'commit',return_value='a'*40),patch.object(p,'tool_tree_sources',return_value={}),patch.object(p.observe,'loaded_gateway_sources',return_value=loaded),patch.object(p,'prior_report',return_value=recovery_pair()[0]),patch.object(p.reentry,'pinned_creation',return_value='d'*64),patch.object(p,'fresh_output',return_value=Mock()),patch.object(p,'Run') as run:
            run.return_value.execute.return_value=0
            self.assertEqual(p.main(args+['--fresh-start','--expected-zone-connections','0']),0)
            self.assertTrue(run.call_args.kwargs['fresh_start'])
            self.assertEqual(run.call_args.kwargs['prior']['status'],'failed')
            run.reset_mock()
            with self.assertRaises(Exception):p.main(args+['--expected-close-epoch','39','--expected-zone-connections','1'])
            run.assert_not_called()
            with patch.object(p.observe,'loaded_gateway_sources',return_value={}):
                with self.assertRaises(Exception):p.main(args+['--fresh-start','--expected-zone-connections','0'])
            run.assert_not_called()

    def test_source_freeze_and_actual_response_hash(self):
        names=set(p.OWN)|p.PRODUCTION;source={name:hashlib.sha256(b'right').hexdigest() for name in names}
        with patch.object(p.observe.subprocess,'check_output',side_effect=lambda args,**kwargs:'\n'.join(names) if args[1]=='ls-tree' else b'right'):
            self.assertEqual(p.tool_tree_sources(source,'a'*40),source)
        r=self.run_fixture();r.source={'web/pet-ui.js':hashlib.sha256(b'right').hexdigest()}
        r.response(SimpleNamespace(url=p.ORIGIN+'/pet-ui.js',status=200,body=lambda:b'wrong'))
        self.assertEqual(r.report['errors'],[dict(source='asset_fingerprint')])
        text=SOURCE.read_text()
        for prohibited in ('.live.post(', 'dispatchEvent(', 'route.fulfill', 'force_own_logout'):
            self.assertNotIn(prohibited,text)
        self.assertIn("locator('#live-refresh').click()",text)

    def test_cleanup_rechecks_owner_after_config_before_close_post(self):
        for key in ('type','map'):
            r=self.run_fixture();replacement=p.copy(r.state())
            if key=='type':replacement['world']['player']['type']=1
            else:replacement['world']['map']='111'
            r.opener.opener.after_config=replacement
            with self.assertRaises(Exception):r.cleanup()
            self.assertEqual(r.opener.opener.posts,[])

    def quiet_fixture(self):
        r=self.run_fixture();a,b,c,_,_=sequence()
        self.route(r).continue_.assert_called_once();r.opener.opener.state=b
        r.report.update(summoned=True,summoned_public=p.current_assets(b,7));r.stage='recall'
        self.route(r,p.RECALL).continue_.assert_called_once();r.opener.opener.state=c
        r.report['after_public']=p.current_assets(c,7);r.stage='online_quiet_observation'
        return r

    def test_quiet_actual_clock_over_100_seconds_zero_posts_and_traffic_classification(self):
        for traffic in (False,True):
            r=self.quiet_fixture();now=[0.0];waits=[];posts=p.copy(r.report['requests'])
            def wait(seconds):
                waits.append(seconds);now[0]+=seconds
                if traffic:r.opener.opener.state['packet_counts']['zone:receive:106']=int(now[0])
            proof=p.observe_online_quiet(r,clock=lambda:now[0],wait=wait)
            self.assertEqual(proof['elapsed_seconds'],105)
            self.assertTrue(all(0<s<=5 for s in waits));self.assertEqual(len(proof['samples']),22)
            self.assertTrue(proof['zero_post']);self.assertTrue(proof['sustained_online_verified'])
            self.assertEqual(proof['pure_zone_silence_verified'],not traffic)
            self.assertFalse(proof['last_zone_receive_available'])
            self.assertEqual(r.report['requests'],posts)

    def test_quiet_slow_first_get_is_excluded_from_full_counter_observation_window(self):
        r=self.quiet_fixture();now=[50.0];waits=[];original_state=r.state;reads=[0]
        def slow_first_read():
            reads[0]+=1
            if reads[0]==1:now[0]+=6
            return original_state()
        r.state=slow_first_read
        def wait(seconds):waits.append(seconds);now[0]+=seconds
        proof=p.observe_online_quiet(r,clock=lambda:now[0],wait=wait)
        self.assertEqual(proof['request_start_monotonic'],50)
        self.assertEqual(proof['first_sample_monotonic'],56)
        self.assertEqual(proof['preflight_delay_seconds'],6)
        self.assertEqual(proof['samples'][0]['elapsed_seconds'],0)
        self.assertEqual(proof['elapsed_seconds'],105)
        self.assertEqual(proof['sampled_zone_quiet_seconds'],105)
        self.assertEqual(now[0],161)  # 6s request delay plus a fresh 105s interval.
        self.assertEqual(sum(waits),105);self.assertEqual(reads[0],22)
        self.assertTrue(proof['pure_zone_silence_verified']);self.assertTrue(proof['zero_post'])

    def test_quiet_disconnect_fails_preserves_final_observation_and_no_extra_action(self):
        r=self.quiet_fixture();now=[0.0];posts=p.copy(r.report['requests'])
        def wait(seconds):
            now[0]+=seconds
            if now[0]>=95:r.opener.opener.state.update(phase='reconnecting',ready=False)
        with self.assertRaises(Exception):p.observe_online_quiet(r,clock=lambda:now[0],wait=wait)
        self.assertFalse(r.report['online_quiet_observation']['sustained_online_verified'])
        self.assertFalse(r.report['last_owned_observation']['ready'])
        self.assertEqual(r.report['requests'],posts)
        self.assertEqual(r.report['online_quiet_observation']['samples'][-1]['phase'],'reconnecting')

    def test_quiet_rejects_asset_operation_counter_and_post_drift_or_stalled_clock(self):
        for change in ('asset','operation','counter','post','clock'):
            r=self.quiet_fixture();now=[0.0]
            def wait(seconds):
                if change!='clock':now[0]+=seconds
                if change=='asset':r.opener.opener.state['world']['inventory']['pocket']['2']['count']=8
                elif change=='operation':r.opener.opener.state['world']['pet_operation']['request_id']='other'
                elif change=='counter':r.opener.opener.state['packet_counts']['zone:send:141']=0
                elif change=='post':r.report['requests'].append(dict(method='POST',path='/api/logout'))
            with self.subTest(change=change),self.assertRaises(Exception):p.observe_online_quiet(r,clock=lambda:now[0],wait=wait)
            self.assertFalse(r.report['online_quiet_observation']['sustained_online_verified'])

    def test_normal_ui_flow_cancel_once_confirm_recall_first_empty_reload_attach_logout(self):
        for rejected in (False,True):
            with self.subTest(rejected=rejected):self.normal_flow(rejected)

    def normal_flow(self,rejected):
        a,b,c,summon,recall=sequence(rejected)
        r=self.run_fixture();r.owned=False;r.epoch=None;r.stage='preflight';r.baseline=None
        r.budget=p.Budget();r.close_observation=None;r.opener.opener.state=sf.fixtures.closed(6,5)
        operation={'immutable':'synthetic'};r.journal=Mock(return_value=(operation,'a'*64));r.shot=Mock()
        r.report['cancel_zero_post']=False
        choices={'source':'','target':'','recall':'','cancelled':False,'attached':True}
        class Element:
            def __init__(self,selector):self.selector=selector
            def check(self):pass
            def get_by_role(self,*args,**kwargs):return self
            def select_option(self,value):
                key='recall' if self.selector=='#pet-recall-source' else 'source' if self.selector.endswith('source') else 'target'
                choices[key]=value;choices['cancelled']=False
            def click(self):
                if self.selector=='[data-panel-target="pets-panel"]':return
                if self.selector=='#live-refresh':choices['attached']=True;return
                if self.selector=='#pet-summon-cancel':choices['cancelled']=True;return
                path={'#character-login':'/api/login','#character-selection':'/api/characters/select',
                      '#pet-summon-confirm':p.SUMMON,'#pet-recall-confirm':p.RECALL,'#live-disconnect':'/api/logout'}[self.selector]
                payload={'/api/login':{'select_character':True},'/api/characters/select':dict(ID,slot=1,name='1707120701'),
                         p.SUMMON:summon,p.RECALL:recall,'/api/logout':{}}[path]
                route=Mock(request=SimpleNamespace(method='POST',url=p.ORIGIN+path,post_data_json=payload))
                r.guard(route)
                if not route.continue_.called:raise AssertionError('Mock route blocked '+str(r.report['errors']))
                if path=='/api/login':
                    state=p.copy(a);state.update(phase='selecting',ready=False,world=None,latest=[],
                        character_selection=dict(ID,status='waiting'),starter_reward=sf.fixtures.reward_summary(False,selecting=True))
                    state['transport']={'zone_connections':0}
                    state['packet_counts']={k:v for k,v in state['packet_counts'].items() if not k.startswith('zone:') and not k.endswith(':6')}
                elif path=='/api/characters/select':state=p.copy(a)
                elif path==p.SUMMON:state=p.copy(b)
                elif path==p.RECALL:state=p.copy(c)
                else:
                    state=sf.fixtures.closed();state['packet_counts']=p.copy((b if rejected else c)['packet_counts'])
                r.opener.opener.state=state;r.response(SimpleNamespace(url=p.ORIGIN+path,status=200))
        class Page:
            def set_default_timeout(self,*args):pass
            def on(self,*args):pass
            def goto(self,*args):
                r.report['responses'].append(dict(path='/api/events',status=200))
                r.report['assets'].update({k:'h' for k in p.REQUIRED_STATIC})
            def reload(self,**kwargs):choices['attached']=False
            def wait_for_function(self,expr,**kwargs):
                if 'worldPreview.live.ready&&petUI.world' in expr:
                    if not choices['attached']:raise AssertionError('Reload must click normal attach')
            def wait_for_timeout(self,*args):pass
            def locator(self,selector):return Element(selector)
            def expect_response(self,*args,**kwargs):return contextlib.nullcontext(SimpleNamespace(value=SimpleNamespace(status=200)))
            def evaluate(self,*args):
                state=r.state();op=state['world']['pet_operation'];cancel=choices['cancelled']
                status='已取消选择，未发送请求' if cancel else ''
                if op:status='服务器拒绝了本次召唤' if op['status']=='rejected' else '服务器已确认'+('收回' if op['kind']=='pet_recall' else '召唤')
                return dict(epoch=7,ready=True,same_world=True,busy=False,source=choices['source'],target=choices['target'],
                            recall=choices['recall'],confirm_disabled=cancel,cancel_disabled=cancel,recall_disabled=False,
                            operation=op,pets=state['world']['pets'],preview='当前首空口袋槽 0',status=status)
        context=Mock();context.new_page.return_value=Page()
        browser=Mock(version='synthetic-browser');browser.new_context.return_value=context
        playwright=Mock();playwright.chromium.launch.return_value=browser
        api=SimpleNamespace(sync_playwright=lambda:SimpleNamespace(start=lambda:playwright))
        real_observe=p.observe_online_quiet;now=[0.0]
        def mock_observe(run):
            return real_observe(run,clock=lambda:now[0],wait=lambda seconds:now.__setitem__(0,now[0]+seconds))
        with patch.dict('sys.modules',{'playwright.sync_api':api}),patch.object(p.reentry,'lobby',return_value=ID),patch.object(p,'OPERATION_SHA',p.digest(operation)),patch.object(p,'observe_online_quiet',side_effect=mock_observe):
            r.normal()
        self.assertEqual(r.report['status'],'observed');self.assertTrue(r.report['ended_offline'])
        self.assertTrue(r.report['cancel_zero_post']);self.assertTrue(r.report['refresh_zero_action'])
        self.assertEqual(r.refreshes,1)
        self.assertEqual(r.report['outcome'],'level_rejected' if rejected else 'summoned_then_recalled')
        self.assertEqual(r.report['bounded_management_confirmed'],not rejected)
        expected=['/api/login','/api/characters/select',p.SUMMON]+([] if rejected else [p.RECALL])+['/api/logout']
        self.assertEqual([x['path'] for x in r.report['requests'] if x['method']=='POST'],expected)


if __name__=='__main__':unittest.main()
