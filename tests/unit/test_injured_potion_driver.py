"""T398 targeted offline tests; no browser, HTTP, SQL or credentials."""
import importlib.util
import hashlib
from pathlib import Path
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
_spec=importlib.util.spec_from_file_location('t398_driver',ROOT/'tools/check_injured_potion.py')
d=importlib.util.module_from_spec(_spec); _spec.loader.exec_module(d)


def item(slot=18,item=3704,count=4,duration=0):
    return dict(slot=slot,item=item,count=count,duration=duration,option=0,option_level=0,synergy=0,synergy_level=0)


def public():
    values=[0]*14; values[10:14]=[80,20,100,30]
    raw=bytearray(120); raw[:4]=bytes((0,0,208,0)); sha=hashlib.sha256(raw).hexdigest()
    pet=dict(storage=0,slot=0,resource=208,generation=1,level=16,stats=values[:],hp=80,max_hp=100,
        origin=dict(storage=0,slot=0,record_hex=raw.hex(),raw_hash=sha),record_hex=raw.hex(),raw_hash=sha,
        projection_revision=0,provenance='packet',stats_current=True,equipment_durations=[0,0,0])
    return dict(epoch=55,map='111',player=dict(name='arlen1707',type=0,level=200,entity_id=23,gold=100,
        hp=80,max_hp=100,stats=values[:],cell=[176,116],free_points=0),inventory=dict(
        pocket={'18':item(),'0':item(0,8115,3,500)},equipment={'11':item(11,9485,1,900)}),pets={'0:0':pet},
        skills=[],skill_points=0,quests={},pets_snapshot_complete=True,skills_snapshot_complete=True,quests_snapshot_complete=True)


def state(before=None):
    value=d.copy(before or public()); epoch=value.pop('epoch')
    value.update(inventory_operation=None,pickup_pending={},combat={'target':None,'events':[]})
    return dict(mode='standalone',phase='online',epoch=epoch,retry=0,connected=True,ready=True,world=value,
        pending=None,character_selection=None,transport={'zone_connections':1},packet_counts={})


def body(before=None):
    before=before or public()
    return dict(epoch=before['epoch'],request_id='fresh-one',source_slot=18,expected=d.copy(before['inventory']['pocket']['18']))


def confirmed():
    before=public(); request=body(before); s=state(before)
    s['world']['inventory']['pocket']['18']['count']-=1
    s['world']['player']['hp']=s['world']['player']['stats'][10]=100
    s['world']['inventory_operation']=dict(kind='use_hp',request_id=request['request_id'],source_slot=18,item=request['expected'],status='confirmed')
    s['packet_counts']={'zone:send:132':1,'zone:receive:133':1,'zone:receive:189':1}
    return before,request,s


def run_fixture(s):
    run=object.__new__(d.Run); run.epoch=55; run.baseline=public(); run.before=None
    run.request=None; run.frozen_hash=None; run.source={}; run.head='frozen'; run.owned=True
    run.stage='use'; run.budget=d.Budget(); run.static=set(); run.identity=None
    run.report=dict(errors=[],requests=[],assets={}); run.save=lambda:None
    run.bounded=lambda:None; run.state=lambda:d.copy(s)
    return run


class Route:
    def __init__(self,body,path=d.USE):
        self.request=type('Request',(),dict(method='POST',url=d.ORIGIN+path,post_data_json=body))()
        self.sent=False; self.aborted=False
    def continue_(self): self.sent=True
    def abort(self): self.aborted=True


class InjuredPotionDriverTests(unittest.TestCase):
    def test_budget_duplicate_forbidden_and_exact_wire(self):
        budget=d.Budget()
        for path in d.POSTS: budget.claim(path)
        for path in d.POSTS+['/api/equipment/equip','/api/move','/api/login?again']:
            with self.assertRaises(AssertionError): budget.claim(path)
        s=state(); s['packet_counts']={'zone:send:132':2}
        with self.assertRaises(AssertionError): d.audit(s,budget.used)
        s['packet_counts']={'zone:send:112':1}
        with self.assertRaises(AssertionError): d.audit(s,budget.used)

    def test_guard_fresh_hp_update_freezes_boundary_not_entry(self):
        s=state(); s['world']['player']['hp']=s['world']['player']['stats'][10]=86
        run=run_fixture(s); route=Route(body())
        with patch.object(d,'unchanged'): run.guard(route)
        self.assertTrue(route.sent); self.assertEqual(run.before['player']['hp'],86)
        self.assertEqual(run.frozen_hash,d.digest(run.before)); self.assertEqual(run.budget.used,{d.USE})
        s['world']['player']['hp']=90
        self.assertEqual(run.before['player']['hp'],86)
        with patch.object(d,'unchanged'): run.guard(Route(body()))
        self.assertEqual(len(run.report['requests']),1)

    def test_guard_full_hp_zero_send_and_source_change_fail(self):
        for mutation in ('full','source','epoch','retry','dead','pending'):
            s=state()
            if mutation=='full': s['world']['player']['hp']=s['world']['player']['stats'][10]=100
            elif mutation=='source': s['world']['inventory']['pocket']['18']['count']-=1
            elif mutation=='epoch': s['epoch']=53
            elif mutation=='retry': s['retry']=1
            elif mutation=='dead': s['world']['player']['hp']=s['world']['player']['stats'][10]=0
            else: s['pending']={'id':1}
            run=run_fixture(s); route=Route(body())
            with patch.object(d,'unchanged'): run.guard(route)
            self.assertFalse(route.sent,mutation); self.assertTrue(route.aborted,mutation)
            self.assertNotIn(d.USE,run.budget.used); self.assertIsNone(run.request)

    def test_guard_frozen_source_changed_blocks_before_read_or_send(self):
        run=run_fixture(state()); route=Route(body()); run.state=lambda:self.fail('must not read state')
        with patch.object(d,'unchanged',side_effect=AssertionError('Frozen sources changed')): run.guard(route)
        self.assertTrue(route.aborted); self.assertFalse(route.sent); self.assertEqual(run.budget.used,set())

    def test_complete_source_strict_types_old_epoch_extra_keys(self):
        before=public()
        for update in ({'epoch':53},{'epoch':True},{'source_slot':19},{'target_slot':3},
                       {'expected':dict(item(),count=True)},{'expected':dict(item(),option=1)}):
            with self.assertRaises(AssertionError): d.intent(dict(body(),**update),before)

    def test_current_dual_confirmation_and_actual_hp_and_source(self):
        before,request,s=confirmed(); result=d.confirmation(s,before,request,{})
        self.assertEqual(result['net_hp'],20)
        for mutation in ('pending','old','prior','no_hp','no_qty','hp_only','qty_only','double','epoch'):
            bad=d.copy(s)
            if mutation=='pending': bad['world']['inventory_operation']['status']='pending'
            elif mutation=='old': bad['world']['inventory_operation']['request_id']='old'
            elif mutation=='prior': bad['world']['inventory_operation']['prior_session']=True
            elif mutation=='no_hp': del bad['packet_counts']['zone:receive:189']
            elif mutation=='no_qty': del bad['packet_counts']['zone:receive:133']
            elif mutation=='hp_only': bad['world']['inventory']['pocket']['18']['count']=4
            elif mutation=='qty_only': bad['world']['player']['hp']=bad['world']['player']['stats'][10]=80
            elif mutation=='double': bad['world']['inventory']['pocket']['18']['count']=2
            else: bad['epoch']=56
            with self.subTest(mutation=mutation), self.assertRaises(AssertionError): d.confirmation(bad,before,request,{})

    def test_unknown_asset_changes_fail_full_pet_and_role_protected(self):
        before,request,s=confirmed()
        for path in (('player','gold'),('player','free_points'),('pets','0:0','level'),
                     ('pets','0:0','generation'),('inventory','equipment','11','count'),('inventory','pocket','0','count')):
            bad=d.copy(s); value=bad['world']
            for key in path[:-1]: value=value[key]
            value[path[-1]]+=1
            with self.subTest(path=path),self.assertRaises(AssertionError): d.confirmation(bad,before,request,{})
        bad=d.copy(s); bad['world']['player']['unknown_new']=1
        with self.assertRaises(AssertionError): d.confirmation(bad,before,request,{})

    def test_retained_timer_and_natural_vitals_are_explicit_diffs(self):
        before,request,s=confirmed(); w=s['world']
        w['inventory']['pocket']['0']['duration']-=1; w['inventory']['equipment']['11']['duration']-=2
        w['player']['stats'][11]+=1
        pet=w['pets']['0:0']; pet['hp']=pet['stats'][10]=81
        pet.update(provenance='stat_delta',projection_revision=1)
        result=d.confirmation(s,before,request,{})
        self.assertTrue(any(r['path']==['inventory','equipment','11','duration'] for r in result['changes']))
        self.assertTrue(any(r['path']==['pets','0:0','hp'] for r in result['changes']))
        for value in (0,901):
            bad=d.copy(s); bad['world']['inventory']['equipment']['11']['duration']=value
            with self.assertRaises(AssertionError): d.confirmation(bad,before,request,{})
        bad=d.copy(s); bad['world']['pets']['0:0']['stats'][1]+=1
        with self.assertRaises(AssertionError): d.confirmation(bad,before,request,{})

    def test_last_bottle_and_partial_observation(self):
        before,request,s=confirmed(); before['inventory']['pocket']['18']['count']=1
        request=body(before); s['world']['inventory_operation']['item']=request['expected']; del s['world']['inventory']['pocket']['18']
        self.assertNotIn('18',d.confirmation(s,before,request,{})['public']['inventory']['pocket'])
        self.assertEqual(d.asset_changes(before,before,partial=True),[])
        with self.assertRaises(AssertionError): d.asset_changes(before,before,consumed=True)

    def test_fresh_start_no_close_and_output_boundary(self):
        run=object.__new__(d.Run)
        run.args=d.base.parser().parse_args(['--fresh-start','--expected-offline-epoch','54','--expected-zone-connections','0'])
        offline=dict(mode='standalone',phase='offline',epoch=54,retry=0,world=None,connected=False,ready=False,
            pending=None,character_selection=None,transport={'zone_connections':0,'last_close':None})
        run.preflight(offline)
        offline['transport']['last_close']={'epoch':53}
        with self.assertRaises(AssertionError): run.preflight(offline)
        self.assertEqual(d.fresh_output('var/t398-injured-potion-offline-test-never-created').parent,d.ROOT/'var')
        with self.assertRaises(AssertionError): d.fresh_output('/tmp/t398-injured-potion-x')

    def test_frozen_preimage_tampering_fails_finalization(self):
        run=run_fixture(state()); run.before=public(); run.frozen_hash=d.digest(run.before)
        run.before['player']['gold']+=1; run.owned=False; run.browser=run.playwright=None
        run.normal=lambda:run.report.update(status='observed'); run.report.update(closes=[],ended_offline=True)
        with patch.object(d,'unchanged'),patch('builtins.print'):
            self.assertEqual(run.execute(),1)
        self.assertIn('Frozen preimage changed',run.report['source_error']['message'])

    def test_fingerprints_include_driver_and_helpers(self):
        result=d.hashes()
        self.assertTrue(set(d.OWN)<=result.keys())
        self.assertIn('tools/check_equipment_live.py',result)
        self.assertIn('gateway/consumables.py',result)


if __name__=='__main__': unittest.main()
