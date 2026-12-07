"""Offline T474 safety/partial-evidence checks; never a live acceptance result."""
import _paths
import base64
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import socket
import tempfile
import types
import unittest
from unittest.mock import patch

spec=importlib.util.spec_from_file_location('t474_driver',_paths.ROOT/'tools/check_storage_reentry.py')
d=importlib.util.module_from_spec(spec); spec.loader.exec_module(d)
EP=103


def budget():
    b=d.Budget(); b.claim(d.LOGIN); b.claim(d.SELECT); return b


def online():
    reference,_,_=d.pinned_prior(); w=d.copy(reference); w.pop('epoch')
    w['player'].update(entity_id=33,cell=[75,92]); w['player']['stats'][11]=12
    w.update(combat={'target':None},pickup_pending={})
    n=dict(key='5:17',id=17,kind=5,resource=84,cell=[72,82],status=0)
    w['entities']={n['key']:n}
    w['map_collision']=dict(status='active',epoch=EP,map='057',width=256,height=256,flags_b64=base64.b64encode(bytes(65536)).decode())
    counts={f'zone:{direction}:{op}':1 for direction,op in (('send',100),('send',105),('receive',102),('receive',104),('receive',74),('receive',70),('receive',67))}
    counts.update({f'manager:send:{op}':1 for op in (0,2,6)}); counts['zone:receive:103']=6
    flow=dict(session_id='opened',generation=1,npc_key=n['key'],resource=84,closed=False,uncertain=False,pending=None,quote=None,
        state=dict(epoch=EP,generation=1,npc_key=n['key'],resource=84,revision=1,complete=True,catalog=d.copy(d.CATALOG),item_details={},invalid_reason=None))
    return dict(mode='standalone',epoch=EP,retry=0,connected=True,ready=True,phase='online',map='057',world=w,
        transport={'zone_connections':1},character_selection=None,packet_counts=counts,pending=None,last_event_id=10,
        latest=[dict(slot=0,cell=[75,92],target=[75,92],position_valid=True)],storage_session=flow,
        storage_capabilities={'84':dict(open=True,map='057',item_ids=[5904])},
        storage_operation=None,storage_operations=[],storage_purchase_operation=None,storage_purchase_operations=[])


def runner(s):
    r=object.__new__(d.Run); r.epoch=EP; r.actor=33; r.budget=budget()
    r.reference,r.protected,r.prior_receipts=d.pinned_prior(); r.baseline=None; r.receipt_baseline=None
    r.report=dict(errors=[],requests=[],assets={},closes=[],ui=[]); r.save=lambda:None; r.state=lambda:s
    return r


def attempt_fixture():
    current=online(); current['world']['player']['cell']=[75,92]
    close=dict(epoch=103,complete=True,roles=['login','manager','zone'])
    _,protected,_=d.pinned_prior()
    r=dict(tool='T474',status='failed',failed_stage='select',
        error=dict(type='HarnessFailure',message='Unique actual kind5 NPC84 required'),
        actual_game_server=True,synthetic_events=False,prior_report_sha256=d.PRIOR_SHA,expected_offline_epoch=102,
        commit_start=d.ATTEMPT_COMMIT,commit_end=d.ATTEMPT_COMMIT,source_hashes_stable=True,assets_stable=True,
        ended_offline=True,errors=[],post_counts={d.LOGIN:1,d.SELECT:1,'close':1},
        requests=[dict(method='POST',path=p) for p in (d.LOGIN,d.SELECT,d.LOGOUT)],
        final_packet_counts=current['packet_counts'],closes=[close],last_public=d.public(current,103),
        listed_full_rows=protected+[dict(slot=2)],
        last_terminal_state=dict(mode='standalone',phase='offline',epoch=104,retry=0,connected=False,ready=False,world=None,
            transport=dict(last_close=close,zone_connections=0)))
    v=dict(report_sha256=d.ATTEMPT_SHA,source_commit=d.ATTEMPT_COMMIT,status='failed_before_warehouse_read',
        zero_economic_and_movement=True,post_counts=d.copy(r['post_counts']),normal_close=close,offline_epoch=104,lease='released')
    return r,v


class StorageReentryTests(unittest.TestCase):
    def test_pinned_failed_refresh_bridges_only_verified_final_assets(self):
        reference,protected,receipts=d.pinned_prior()
        self.assertEqual(reference['player']['gold'],9000)
        self.assertEqual(reference['inventory']['pocket']['3']['item'],5904)
        self.assertEqual([r['slot'] for r in protected],[0,1]); self.assertEqual(len(receipts),2)
        raw=d.base.read_regular(d.ROOT/d.PRIOR); report=json.loads(raw); report['failed_stage']='deposit'
        mutated=json.dumps(report).encode(); original=d.base.read_regular
        with patch.object(d,'PRIOR_SHA',d.hashlib.sha256(mutated).hexdigest()), patch.object(d.base,'read_regular',side_effect=lambda path:mutated if path==d.ROOT/d.PRIOR else original(path)):
            with self.assertRaises(d.helper.HarnessFailure): d.pinned_prior()

    def test_prior_hash_tampering_fails(self):
        with patch.object(d,'PRIOR_SHA','0'*64):
            with self.assertRaises(d.helper.HarnessFailure): d.pinned_prior()

    def test_exact_two_reads_and_two_local_closes_no_economic_budget(self):
        b=budget()
        for i in range(2): b.claim(d.OPEN,{'request_id':str(i)}); b.claim(d.CLOSE)
        for path in (d.OPEN,d.CLOSE,d.LOGIN,d.SELECT,d.storage.ITEM,d.storage.PURCHASE,d.storage.QUOTE,d.storage.DETAIL,d.storage.MOVE,d.entry.CANCEL,'/api/skill/self-evasion','/api/fault'):
            with self.assertRaises(d.helper.HarnessFailure): b.claim(path,{'request_id':'extra'})
        b.claim(d.LOGOUT)
        with self.assertRaises(d.helper.HarnessFailure): b.claim(d.LOGOUT)

    def test_unknown_stops_even_reads_but_allows_one_logout(self):
        b=budget(); b.claim(d.OPEN,{'request_id':'first'}); b.poisoned=True
        for p in (d.OPEN,d.CLOSE,d.SELECT):
            with self.assertRaises(d.helper.HarnessFailure): b.claim(p,{'request_id':'retry'})
        b.claim(d.LOGOUT); self.assertEqual(b.counts['close'],1)

    def test_allowlist_blocks_all_posts_during_reload_and_economic_routes_everywhere(self):
        for p in d.POSTS: self.assertFalse(d.permitted('POST',d.ORIGIN+p,set(),'refresh',True,{}))
        for p in (d.storage.ITEM,d.storage.PURCHASE,d.storage.QUOTE,d.storage.DETAIL,d.storage.MOVE,'/api/fault','/api/skill/self-evasion'):
            for stage in ('open','deposit','withdraw','purchase','move','select'):
                self.assertFalse(d.permitted('POST',d.ORIGIN+p,set(),stage,True,{}))
        for p in d.helper.READ_API: self.assertTrue(d.permitted('GET',d.ORIGIN+p,set(),'refresh',True))
        for suffix in ('?x=1','#x'):
            self.assertFalse(d.permitted('GET',d.ORIGIN+'/api/state'+suffix,set(),'refresh',True))

    def test_full_reentry_allows_only_natural_mp_new_identity_and_position(self):
        s=online(); r=runner(s); r.inspect(s); self.assertEqual(d.public(s,EP)['player']['cell'],[75,92])
        for mutate in ('bag','pet','gp','skills','stats','missingpet'):
            bad=d.copy(s)
            if mutate=='bag': bad['world']['inventory']['pocket']['1']['count']-=1
            elif mutate=='pet': bad['world']['pets']['1:0']['stats'][11]-=1
            elif mutate=='gp': bad['world']['player']['gold']-=1
            elif mutate=='skills': bad['world']['skills'][0]['allocated_sp']=3
            elif mutate=='stats': bad['world']['player']['stats'][1]+=1
            else: bad['world']['pets'].pop('1:0')
            with self.assertRaises((d.helper.HarnessFailure,ValueError)): r.inspect(bad)

    def test_actual_near16_and_complete_entry_packet_requirements(self):
        s=online(); self.assertEqual(d.storage.npc_target(s,True)['id'],17); d.audit(s,budget(),True)
        s['latest'][0].update(cell=[92,112],target=[92,112])
        with self.assertRaises(d.helper.HarnessFailure): d.storage.npc_target(s,True)
        for key,value in (('zone:receive:103',5),('zone:receive:102',2),('zone:send:114',1),('zone:send:152',1),('zone:send:247',1)):
            s=online(); s['packet_counts'][key]=value
            with self.assertRaises(d.helper.HarnessFailure): d.audit(s,budget(),True)

    def test_receipts_absent_or_exact_prior_only_and_frozen_across_reload(self):
        s=online(); r=runner(s); self.assertIsNone(d.receipts(s,r.prior_receipts)['storage_operation'])
        rows=[dict(op,prior_session=True) for op in r.prior_receipts.values()]
        s['storage_operations']=rows; s['storage_operation']=rows[-1]; d.receipts(s,r.prior_receipts)
        r.receipt_baseline=d.receipts(s,r.prior_receipts); r.inspect(s)
        for field,value in (('prior_session',False),('epoch',EP),('status','unconfirmed')):
            bad=d.copy(s); bad['storage_operations'][-1][field]=value
            with self.assertRaises(d.helper.HarnessFailure): d.receipts(bad,r.prior_receipts)
        s['storage_operation']=None; s['storage_operations']=[]
        with self.assertRaises(d.helper.HarnessFailure): r.inspect(s)

    def test_real_guard_aborts_economic_route_and_poison_prevents_open(self):
        s=online(); r=runner(s); r.stage='deposit'; r.owned=True; r.source={}; r.head='test'; r.static=set(); r.bounded=lambda:None
        r.npc=d.storage.npc_target(s,True)
        q=types.SimpleNamespace(request=types.SimpleNamespace(method='POST',url=d.ORIGIN+d.storage.ITEM,post_data_json={}),sent=0,blocked=0)
        q.continue_=lambda:setattr(q,'sent',q.sent+1); q.abort=lambda:setattr(q,'blocked',q.blocked+1)
        r.guard(q); self.assertTrue(r.budget.poisoned)
        r.stage='open'; q.request.url=d.ORIGIN+d.OPEN
        q.request.post_data_json=dict(epoch=EP,request_id='open',npc_key=r.npc['key'],expected_resource=84)
        with patch.object(d,'unchanged'): r.guard(q)
        self.assertEqual((q.sent,q.blocked),(0,2))

    def test_cli_hash_source_and_paths_stay_offline(self):
        with patch.object(socket,'create_connection',side_effect=AssertionError('offline only')):
            self.assertTrue(set(d.OWN)<=d.hashes().keys())
            for argv in ([],['--execute','--execute'],['--print-source-digest','--execute']):
                with self.assertRaises(d.helper.HarnessFailure): d.main(argv)
            with patch.object(d.selection,'commit',return_value='a'*40):
                with self.assertRaises(d.helper.HarnessFailure): d.unchanged({},'a'*40)
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder).resolve(); (root/'var').mkdir(); (root/'var/t474-old').mkdir()
            with patch.object(d,'ROOT',root):
                self.assertEqual(d.fresh_output('var/t474-new'),root/'var/t474-new')
                for value in ('var/t474-old','var/../t474-escape','var/t471-wrong'):
                    with self.assertRaises(d.helper.HarnessFailure): d.fresh_output(value)
                (root/'var/t474-link').symlink_to(root/'var/t474-old',target_is_directory=True)
                with self.assertRaises(d.helper.HarnessFailure): d.fresh_output('var/t474-link')

    def test_final_schema_rejects_missing_reload_evidence_or_economic_claims(self):
        r=dict(ended_offline=True,errors=[],source_hashes_stable=True,assets_stable=True,reentry_matches=True,
            refresh_zero_post=True,refresh_same_connection=True,normal_ui_matches=True,
            requests=[dict(method='POST',path=p) for p in (d.LOGIN,d.SELECT,d.OPEN,d.CLOSE,d.OPEN,d.CLOSE,d.LOGOUT)],
            post_counts={d.LOGIN:1,d.SELECT:1,d.OPEN:2,d.CLOSE:2,'close':1},final_packet_counts={'zone:send:247':2},
            persistence_verified=False,assets={k:'sha' for k in d.STATIC},responses=[dict(path='/api/events',status=200,stage='refresh')])
        d.validate_report(r)
        for key,value in (('responses',[]),('refresh_same_connection',False),('persistence_verified',True),('ended_offline',False)):
            bad=d.copy(r); bad[key]=value
            with self.assertRaises(d.helper.HarnessFailure): d.validate_report(bad)
        r['requests'].insert(3,dict(method='POST',path=d.storage.ITEM))
        with self.assertRaises(d.helper.HarnessFailure): d.validate_report(r)

    def test_normal_ui_projection_must_match_actual_api(self):
        s=online(); r=runner(s); r.stage='open'
        view=dict(epoch=EP,ready=True,same_world=True,world=d.copy(s['world']),flow=d.copy(s['storage_session']),
            operation=None,busy=False,content_hidden=False,confirm_disabled=True,item_rows=0,
            bag=[{k:row[k] for k in ('slot','item','count')} for _,row in sorted(s['world']['inventory']['pocket'].items(),key=lambda pair:int(pair[0]))],
            gold='金币 9,000 GP',bag_count='背包 12/80 · 槽位编号 0–79',role_name='1707120702',role_level='6',
            summary='物品容量 40，已用 0；宠物容量 40。',receipt_text='')
        r.page=types.SimpleNamespace(wait_for_function=lambda *a,**k:None,evaluate=lambda *a:d.copy(view))
        r.check_ui(s,False)
        historical=dict(r.prior_receipts['withdraw'],prior_session=True)
        s['storage_operation']=historical; view['operation']=d.copy(historical)
        with self.assertRaises(d.helper.HarnessFailure): r.check_ui(s,False)
        view['receipt_text']='上次操作记录：仓库与背包变更已确认。'; r.check_ui(s,False)
        view['world']['inventory']['pocket']['3']['item']=5905
        with self.assertRaises(d.helper.HarnessFailure): r.check_ui(s,False)
        view['world']=d.copy(s['world']); view['flow']['state']['catalog']['stored_gold']-=1
        with self.assertRaises(d.helper.HarnessFailure): r.check_ui(s,False)

    def test_cleanup_refuses_replaced_epoch_before_token_or_post(self):
        s=online(); r=runner(s); s['epoch']=EP+1
        calls=[]; r.opener=types.SimpleNamespace(open=lambda *a,**k:calls.append(a))
        with self.assertRaises(d.helper.HarnessFailure): r.cleanup()
        self.assertEqual(calls,[]); self.assertNotIn('close',r.budget.used)

    def test_npc_wait_accepts_late_spawn_and_preserves_candidate_observations(self):
        final=online(); missing=d.copy(final); missing['world']['entities']={}
        r=runner(missing); states=iter([missing,final]); r.state=lambda:next(states)
        waits=[]; r.page=types.SimpleNamespace(wait_for_timeout=lambda ms:waits.append(ms))
        self.assertIs(r.wait_for_npc(),final)
        self.assertEqual(r.npc['key'],'5:17'); self.assertEqual(waits,[100])
        self.assertEqual([len(x['candidates']) for x in r.report['npc_observations']],[0,1])

    def test_npc_wait_rejects_duplicates_and_bad_identity_without_retry(self):
        for kind in ('duplicate','bad_cell','bad_id','bad_near'):
            s=online()
            if kind=='duplicate': s['world']['entities']['5:18']=dict(s['world']['entities']['5:17'],key='5:18',id=18)
            elif kind=='bad_cell': s['world']['entities']['5:17']['cell']=[73,82]
            elif kind=='bad_id': s['world']['entities']['5:17']['id']=99
            else: s['latest'][0]['position_requires_resync']=True
            r=runner(s); calls=[]; r.page=types.SimpleNamespace(wait_for_timeout=lambda ms:calls.append(ms))
            with self.assertRaises(d.helper.HarnessFailure): r.wait_for_npc()
            self.assertEqual(calls,[]); self.assertEqual(len(r.report['npc_observations']),1)

    def test_absent_npc_times_out_with_existing_wait_deadline(self):
        s=online(); s['world']['entities']={}; r=runner(s)
        r.page=types.SimpleNamespace(wait_for_timeout=lambda ms:None)
        with patch.object(d.base.time,'monotonic',side_effect=[0,0,26]):
            with self.assertRaises(d.helper.HarnessFailure): r.wait_for_npc()
        self.assertEqual(r.report['npc_observations'][0]['candidates'],[])
        self.assertNotIn(d.OPEN,r.budget.used)

    def test_only_root_verified_zero_business_attempt_can_bridge_to104(self):
        r,v=attempt_fixture(); d.validate_attempt(r,v)
        for kind in ('economic','move','unclosed','wrong_failure','wrong_asset','unverified','lease'):
            bad,verify=d.copy(r),d.copy(v)
            if kind=='economic': bad['final_packet_counts']['zone:send:247']=1
            elif kind=='move': bad['final_packet_counts']['zone:send:114']=1
            elif kind=='unclosed': bad['last_terminal_state']['epoch']=105
            elif kind=='wrong_failure': bad['failed_stage']='open'
            elif kind=='wrong_asset': bad['last_public']['inventory']['pocket']['1']['count']-=1
            elif kind=='unverified': verify['zero_economic_and_movement']=False
            else: verify['lease']='active'
            with self.assertRaises(d.helper.HarnessFailure): d.validate_attempt(bad,verify)
        with patch.object(d.base,'read_regular',return_value=b'altered'):
            with self.assertRaises(d.helper.HarnessFailure): d.pinned_attempt()

    def test_followup_boundary_cannot_authorize_arbitrary_retries(self):
        for follow,epoch,close,valid in ((False,102,101,True),(True,104,103,True),(False,104,103,False),(True,102,101,False),(True,106,105,False)):
            args=types.SimpleNamespace(after_t474_01=follow,expected_offline_epoch=epoch,expected_close_epoch=close,expected_zone_connections=1)
            if valid: self.assertEqual(d.runtime_boundary(args),(epoch,close))
            else:
                with self.assertRaises(d.helper.HarnessFailure): d.runtime_boundary(args)
        with patch.object(d,'pinned_attempt',side_effect=d.helper.HarnessFailure('missing pinned report')):
            with self.assertRaises(d.helper.HarnessFailure): d.hashes(True)

    def test_failure_cleanup_is_independent_bounded_and_never_upgrades_failed_report(self):
        s=online(); r=runner(s); r.stage='refresh'; r.owned=True; r.browser=r.playwright=None; r.source={}; r.head='test'
        r.report.update(status='running',ended_offline=False); r.normal=lambda:(_ for _ in ()).throw(d.helper.HarnessFailure('reload timeout'))
        def cleanup():
            self.assertTrue(r.budget.poisoned); self.assertEqual(r.remaining,8); r.budget.claim(d.LOGOUT)
            return dict(epoch=EP,complete=True,roles=['login','manager','zone'])
        r.cleanup=cleanup
        with patch.object(d,'unchanged'), contextlib.redirect_stdout(io.StringIO()): self.assertEqual(r.execute(),1)
        self.assertEqual(r.report['status'],'failed'); self.assertEqual(r.report['failed_stage'],'refresh')
        self.assertTrue(r.report['ended_offline']); self.assertEqual(r.budget.counts['close'],1)


if __name__ == '__main__': unittest.main()
