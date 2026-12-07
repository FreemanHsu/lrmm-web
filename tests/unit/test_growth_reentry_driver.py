"""T419 offline guards and failure cleanup; no real server/browser/credentials."""
import _paths
import importlib.util
import json
import types
import unittest
from unittest.mock import patch

spec=importlib.util.spec_from_file_location('t419_driver',_paths.ROOT/'tools/check_growth_reentry.py')
d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)
PRIOR=json.loads((_paths.ROOT/d.PRIOR).read_text())
EPOCH=73


def online():
    world=d.copy(PRIOR['allocation_before']);world.pop('epoch');world['combat']={'target':None,'events':[]};world['entities']={}
    world['player'].update(entity_id=99,cell=[68,135],budget=8)
    counts={f'zone:{direction}:{op}':1 for direction,op in (('send',100),('send',105),('receive',102),('receive',104),('receive',74),('receive',70))}
    counts.update({f'manager:{direction}:{op}':1 for direction in ('send','receive') for op in (0,2,6)})
    counts['manager:receive:7']=1
    return dict(mode='standalone',epoch=EPOCH,retry=0,connected=True,ready=True,phase='online',map='130',world=world,
        transport=dict(zone_connections=1),character_selection=None,packet_counts=counts,pending=None,
        latest=[dict(slot=0,generation=0,cell=[68,135],target=[68,135])],growth_operation=None,growth_operations=[])


def waiting():
    s=online();s.update(phase='selecting',ready=False,world=None);s['transport']['zone_connections']=0
    third=dict(slot=2,name='1707120702',type=0,level=6,stats=[8569,0,0],status=0,status_time=123,pets=[])
    s['character_selection']=dict(epoch=EPOCH,selection_id=7,status='waiting',characters=d.copy(PRIOR['protected_full_rows'])+[third],creation_operation=None,creation_previous=None)
    return s


def intent(s):
    return dict(epoch=EPOCH,request_id='new-power-id',attribute='power',expected={k:d.copy(s['world']['player'][k]) for k in ('level','free_points','stats')})


def confirmed():
    s=online();before=d.public(s,EPOCH);body=intent(s);counts=d.copy(s['packet_counts'])
    p=s['world']['player'];p['free_points']=24;p['stats'][1]=9  # Actual derived value need not be +1.
    op=dict(body,kind='allocate_stat',status='confirmed',observed={k:d.copy(p[k]) for k in ('stats','free_points','budget')})
    s.update(growth_operation=op,growth_operations=[op]);s['packet_counts'].update({'zone:send:187':1,'zone:receive:188':1})
    return s,before,body,counts,op


def allocation_report():
    s,before,body,counts,op=confirmed()
    return dict(tool='T419',mode='allocate',status='observed',actual_game_server=True,synthetic_events=False,ended_offline=True,errors=[],natural_growth_saved=True,
        cancel_zero_post=True,source_hashes_stable=True,assets_stable=True,protected_full_rows=PRIOR['protected_full_rows'],
        allocation_before=before,after_public=d.public(s,EPOCH),allocation_intent=body,allocation_receipt=op,
        allocation_counts_before=counts,packet_counts=s['packet_counts'],requests=[{'path':p} for p in d.POSTS],
        closes=[dict(epoch=EPOCH,complete=True,roles=['login','manager','zone'])])


def run_fixture(state=None,mode='allocate'):
    s=online() if state is None else state
    r=object.__new__(d.Run);r.args=types.SimpleNamespace(mode=mode);r.stage='allocate';r.owned=True;r.epoch=EPOCH
    r.actor=99;r.static=set();r.source={};r.head='head';r.prior=PRIOR;r.allocation_file=None
    r.budget=d.Budget(mode);r.budget.claim(d.LOGIN);r.budget.claim(d.SELECT)
    r.baseline=d.public(online(),EPOCH);r.body=None;r.settled=None;r.entry_counts=d.copy(online()['packet_counts'])
    r.report=dict(errors=[],requests=[],closes=[],assets={},cancel_zero_post=True,status='running')
    r.save=lambda:None;r.bounded=lambda:None;r.state=lambda:s
    return r


def guard(r,state,path,body,stage='allocate'):
    r.state=lambda:state;r.stage=stage
    route=types.SimpleNamespace(request=types.SimpleNamespace(method='POST',url=d.ORIGIN+path,post_data_json=body),sent=0,blocked=0)
    route.continue_=lambda:setattr(route,'sent',route.sent+1)
    route.abort=lambda:setattr(route,'blocked',route.blocked+1)
    with patch.object(d,'unchanged'):r.guard(route)
    return route


class DriverTests(unittest.TestCase):
    def test_lobby_selects_current_level_six_and_preserves_complete_old_rows(self):
        s=waiting();body=d.lobby(s,EPOCH,PRIOR['protected_full_rows'])
        self.assertEqual(body,dict(epoch=EPOCH,selection_id=7,slot=2,name='1707120702'))
        for change in ('level1','oldpet','oldstats','missingfield','old_epoch','no02','wronghero','fourth'):
            bad=d.copy(s);rows=bad['character_selection']['characters']
            if change=='level1':rows[2]['level']=1
            if change=='oldpet':rows[0]['pets'].pop()
            if change=='oldstats':rows[1]['stats'][0]=0
            if change=='missingfield':rows[2].pop('status_time')
            if change=='old_epoch':bad['character_selection']['epoch']-=1
            if change=='no02':bad['packet_counts']['manager:receive:2']=0
            if change=='wronghero':rows[2]['name']='arlen1707'
            if change=='fourth':rows.append(rows[2])
            with self.assertRaises(d.helper.HarnessFailure,msg=change):d.lobby(bad,EPOCH,PRIOR['protected_full_rows'])

    def test_saved_growth_uses_durable_fields_not_old_cell_actor_budget_or_timing(self):
        current=d.public(online(),EPOCH);current['player']['status_time']=17
        d.saved(current,PRIOR['allocation_before'])
        for path in ('stats','level','free_points','gold','inventory','pets','skills','skill_points','quests'):
            bad=d.copy(current)
            if path=='stats':bad['player']['stats'][1]+=1
            elif path in ('level','free_points','gold'):bad['player'][path]+=1
            else:bad[path]={'changed':1}
            with self.assertRaises(d.helper.HarnessFailure,msg=path):d.saved(bad,PRIOR['allocation_before'])

    def test_guard_blocks_wrong_owner_epoch_map_actor_incomplete_assets_and_active_combat(self):
        s=online();body=intent(s)
        self.assertEqual(guard(run_fixture(),s,d.ALLOCATE,body).sent,1)
        for change in ('hero','type','epoch','actor','map','retry','no4a','noquests','no46','dead','combat','pending','gp','sp'):
            bad=d.copy(s);p=bad['world']['player']
            if change=='hero':p['name']='arlen1707'
            if change=='type':p['type']=1
            if change=='epoch':bad['epoch']-=1
            if change=='actor':p['entity_id']=100
            if change=='map':bad['world']['map']='111'
            if change=='retry':bad['retry']=1
            if change=='no4a':bad['packet_counts']['zone:receive:74']=0
            if change=='no46':bad['packet_counts']['zone:receive:70']=0
            if change=='noquests':bad['world']['quests_snapshot_complete']=False
            if change=='dead':p['hp']=p['stats'][10]=0
            if change=='combat':bad['world']['combat']['target']='4:8'
            if change=='pending':bad['pending']={'id':3}
            if change=='gp':p['gold']+=1
            if change=='sp':bad['world']['skill_points']+=1
            r=run_fixture();route=guard(r,bad,d.ALLOCATE,body)
            self.assertEqual((route.sent,route.blocked),(0,1),change);self.assertNotIn(d.ALLOCATE,r.budget.used)

    def test_allocation_requires_cancel_exact_expected_new_id_and_no_prior_receipt(self):
        s=online();body=intent(s)
        for change in ('cancel','stale_expected','old_epoch','old_id','old_receipt','other_attribute','bool_epoch'):
            r=run_fixture();bad=d.copy(s);request=d.copy(body)
            if change=='cancel':r.report['cancel_zero_post']=False
            if change=='stale_expected':request['expected']['stats'][2]+=1
            if change=='old_epoch':request['epoch']-=1
            if change=='old_id':request['request_id']=PRIOR['allocation_intent']['request_id']
            if change=='old_receipt':bad['growth_operation']={'prior_session':True,'status':'confirmed'}
            if change=='other_attribute':request['attribute']='quick'
            if change=='bool_epoch':request['epoch']=True
            self.assertEqual(guard(r,bad,d.ALLOCATE,request).sent,0,change)
        r=run_fixture();self.assertEqual(guard(r,s,d.ALLOCATE,body).sent,1)
        self.assertEqual(guard(r,s,d.ALLOCATE,body).sent,0)

    def test_receipt_needs_unique_current_bc_and_bb_not_http_or_points_alone(self):
        s,before,body,counts,op=confirmed()
        self.assertEqual(d.confirmation(s,EPOCH,body,counts,before),op)
        for change in ('no_bc','double_bb','no_bb','old_epoch','old_receipt','duplicate','another_receipt','unconfirmed','stats_mismatch','no_decrement','gp'):
            bad=d.copy(s)
            if change=='no_bc':bad['packet_counts']['zone:receive:188']=0
            if change=='double_bb':bad['packet_counts']['zone:send:187']=2
            if change=='no_bb':bad['packet_counts']['zone:send:187']=0
            if change=='old_epoch':bad['epoch']-=1
            if change=='old_receipt':bad['growth_operation']['prior_session']=True
            if change=='duplicate':bad['growth_operations'].append(d.copy(op))
            if change=='another_receipt':bad['growth_operations'].append(dict(op,request_id='other'))
            if change=='unconfirmed':bad['growth_operation']['status']='unconfirmed'
            if change=='stats_mismatch':bad['world']['player']['stats'][1]+=1
            if change=='no_decrement':bad['world']['player']['free_points']=25
            if change=='gp':bad['world']['player']['gold']+=1
            with self.assertRaises(d.helper.HarnessFailure,msg=change):d.confirmation(bad,EPOCH,body,counts,before)

    def test_independent_growth_or_unrelated_assets_stop_followup(self):
        for change in ('b6','b8','inventory','free','stats','cell'):
            s=online();r=run_fixture()
            if change in ('b6','b8'):s['packet_counts']['zone:receive:'+('182' if change=='b6' else '184')]=1
            if change=='inventory':s['world']['inventory']['pocket']['1']={'item':1}
            if change=='free':s['world']['player']['free_points']=24
            if change=='stats':s['world']['player']['stats'][1]+=1
            if change=='cell':s['world']['player']['cell'][0]+=1
            with self.assertRaises(d.helper.HarnessFailure,msg=change):r.inspect(s)

    def test_passive_reentry_requires_successful_pinned_consumption_evidence(self):
        report=allocation_report();self.assertEqual(d.prior_allocation(report,PRIOR)['player']['free_points'],24)
        for change in ('failed','synthetic','not_offline','no_bc','wrong_close','no_cancel','no_protection','old_points','not_real_receipt'):
            bad=d.copy(report)
            if change=='failed':bad['status']='failed'
            if change=='synthetic':bad['synthetic_events']=True
            if change=='not_offline':bad['ended_offline']=False
            if change=='no_bc':bad['packet_counts']['zone:receive:188']=0
            if change=='wrong_close':bad['closes'][0]['epoch']-=1
            if change=='no_cancel':bad['cancel_zero_post']=False
            if change=='no_protection':bad['protected_full_rows']=[]
            if change=='old_points':bad['after_public']['player']['free_points']=25
            if change=='not_real_receipt':bad['allocation_receipt']['status']='pending'
            with self.assertRaises(d.helper.HarnessFailure,msg=change):d.prior_allocation(bad,PRIOR)
        s=online();r=run_fixture(mode='reentry');self.assertEqual(guard(r,s,d.ALLOCATE,intent(s)).sent,0)

    def test_post_and_wire_budgets_exclude_every_other_action_and_retries(self):
        for mode in ('allocate','reentry'):
            b=d.Budget(mode);b.claim(d.LOGIN);b.claim(d.SELECT)
            if mode=='allocate':b.claim(d.ALLOCATE)
            with self.assertRaises(d.helper.HarnessFailure):b.claim(d.ALLOCATE)
            b.claim(d.LOGOUT)
            for path in (*d.POSTS,d.entry.CANCEL):
                with self.assertRaises(d.helper.HarnessFailure):b.claim(path)
        for path in ('/api/move','/api/attack','/api/characters/create','/api/skill/allocate','/api/pickup','/api/resync','/api/fault'):
            self.assertFalse(d.permitted('POST',d.ORIGIN+path,set(),'allocate',True,{}))
        for op in (5,72,74,114,122,136,187):
            s=online();s['packet_counts'][f'zone:send:{op}']=1
            with self.assertRaises(d.helper.HarnessFailure):d.audit(s,d.Budget(),True)
        self.assertFalse(d.permitted('GET',d.ORIGIN+'/api/state?x=1',set(),'role',True))

    def test_timeout_execute_uses_separate_bounded_cleanup_once_without_resending(self):
        r=run_fixture();r.browser=r.playwright=None;r.opener=object();r.remaining=0;r.end=0
        r.budget.claim(d.ALLOCATE)
        def timeout():raise TimeoutError('result unknown')
        r.normal=timeout
        def cleanup(opener,read,epoch,budget,record):
            self.assertEqual((r.stage,r.remaining),('cleanup',8));self.assertGreater(r.end,d.time.monotonic())
            self.assertIn(d.ALLOCATE,budget.used);budget.claim(d.LOGOUT);record(d.LOGOUT)
            return dict(epoch=EPOCH,complete=True,roles=['login','manager','zone'])
        with patch.object(d,'unchanged'),patch.object(d.entry,'cleanup_owned',side_effect=cleanup) as close,patch('builtins.print'):
            self.assertEqual(r.execute(),1)
        close.assert_called_once();self.assertTrue(r.report['ended_offline']);self.assertFalse(r.owned)
        self.assertEqual([x['path'] for x in r.report['requests']],[d.LOGOUT])

    def test_cleanup_double_reads_ownership_and_never_adopts_replacement(self):
        current=online();replacement=d.copy(current);replacement['epoch']+=1
        class Reply:
            status=200
            def __enter__(self):return self
            def __exit__(self,*_):pass
            def geturl(self):return d.ORIGIN+'/api/config'
            def read(self,_):return b'{"token":"OFFLINE_TEST_TOKEN"}'
        calls=[]
        def open_request(request,timeout):calls.append(request);return Reply()
        reads=iter([current,replacement])
        with self.assertRaises(d.helper.HarnessFailure):d.entry.cleanup_owned(types.SimpleNamespace(open=open_request),lambda:next(reads),EPOCH,d.Budget(),lambda _:None)
        self.assertEqual(calls,[d.ORIGIN+'/api/config'])


if __name__=='__main__':unittest.main()
