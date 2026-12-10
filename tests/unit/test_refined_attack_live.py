"""T1166: original793 entry and synthetic real-model transactions; no live I/O."""
import _paths
from copy import deepcopy
import gzip
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch
from contextlib import ExitStack

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'tests/browser'))
import test_equipment_enchant_live as d
from enchant_profiles import enchant_capabilities, enchant_capability
from equipment_enchant import EquipmentEnchant, enchant_result
from gameplay import inventory_delta
from shop import shop_catalog
from shop_purchase import OrdinaryPurchase
from shop_purchase_profile import ordinary_purchase_profile


def archived():
    folder=ROOT/'docs/evidence/t1149-unequip-actual01/actual'
    report=json.loads(gzip.decompress((folder/'report.json.gz').read_bytes()))
    s=deepcopy(next(v['state'] for v in report['steps'] if v['step']=='pet_unequip_before_close'))
    rows=[json.loads(line) for line in gzip.decompress((folder/'packets.ndjson.gz').read_bytes()).splitlines()]
    return s,rows


def fresh(*, prepared=True, count=10, map_id='057'):
    s,_=archived();s['map']=s['world']['map']=map_id
    s['world']['map_collision']['map']=map_id
    s['enchant_capabilities']=enchant_capabilities();s['enchant_capability']=enchant_capability()
    s['world']['inventory']['pocket']['15']=dict(d.ordinary(15,876),count=count)
    if prepared:s['world']['inventory']['pocket']['23']=d.ordinary(23,201)
    s['world']['inventory_operation']=None
    s['world']['entities']={'5:8':dict(key='5:8',id=8,kind=5,resource=33,cell=s['world']['player']['cell'],status=0)}
    return s


def encode(record, slot=None):
    if record is None:return bytes((0x85,slot,0))
    return bytes((0x85,record['slot'],1))+struct.pack('<HHBBIBB',*(record[k] for k in ('item','count',*d.FIELDS)))


def transact(before, *, result=1, omit=None, wrong_option=False):
    after=deepcopy(before);body=dict(d.refined_selection(before),request_id='b18257d2-4986-4bc7-9c3c-9f8fed1701af')
    pure=EquipmentEnchant(body['request_id'],body['material_slot'],body['expected_material'],body['target_slot'],body['expected_target'])
    wanted=pure.public()['expected_after'];target=deepcopy(wanted['target'])
    if wrong_option:target['option']=1
    packets=[encode(wanted['material'],body['material_slot']),bytes((0xc4,result,0,body['target_slot'])) if result==1 else bytes((0xc4,result,0)),encode(target)]
    rows=[];pocket=after['world']['inventory']['pocket']
    for i,b in enumerate(packets):
        if omit==i:continue
        after['bridge_ms']+=1;rows.append(dict(epoch=after['epoch'],received_ms=after['bridge_ms'],data=b.hex()))
        if b[0]==0x85:
            slot,value=inventory_delta(b)
            if value is None:pocket.pop(str(slot),None)
            else:pocket[str(slot)]=value
            pure.observe(pocket,slot)
        else:pure.observe_result(pocket,enchant_result(b))
    after['packet_counts']['zone:send:195']=1
    after['world']['inventory_operation']=pure.public()
    return after,body,rows


class Locator:
    def __init__(self,page,name):self.page,self.name=page,name
    def click(self):self.page.ui.append(self.name)
    def select_option(self,value):self.page.ui.append((self.name,value))
    def nth(self,index):return self
    def get_by_role(self,*args,**kwargs):return self
    def is_disabled(self):return True
    def input_value(self):return '1'


class Page:
    def __init__(self):self.ui=[];self.reloads=0
    def locator(self,name):return Locator(self,name)
    def wait_for_function(self,*args,**kwargs):pass
    def reload(self,**kwargs):self.reloads+=1
    def evaluate(self,*args,**kwargs):return None


class Owned(d.OwnedSession):
    def __init__(self,s,raw):
        self.s=deepcopy(s);self.raw=raw;self.page=Page();self.extra_sources=();self.source={}
        self.report=dict(requests=[],steps=[],errors=[]);self.boundaries=[];self.assets=[]
        self.failure=None;self.frozen=False;self.price=2500
    def save(self):pass
    def state(self):return deepcopy(self.s)
    def snapshot(self,label,state=None):
        s=self.state() if state is None else state
        self.report['steps'].append(dict(step=label,state=deepcopy(s)));return s
    def shot(self,*a):pass
    def panel(self,*a):pass
    def refined_attack_boundary(self,stage,before,after):
        self.boundaries.append(stage)
        if stage.endswith('_confirmed'):
            assert self.report['refined_attack_receipts'][-1]['after']==after
        return self.failure!=stage
    def wait(self,predicate,**kwargs):
        if not predicate(self.state()):raise AssertionError('Finite pending timeout')
        return self.state()
    def add(self,packet):
        self.s['bridge_ms']+=1
        row=dict(epoch=self.s['epoch'],received_ms=self.s['bridge_ms'],data=packet.hex())
        with self.raw.open('a') as f:f.write(json.dumps(row)+'\n')
        key='zone:receive:'+str(packet[0]);self.s['packet_counts'][key]=self.s['packet_counts'].get(key,0)+1
    def click(self,selector,path,expected,*,fresh=False):
        body=deepcopy(expected)
        if fresh:body['request_id']='mock-'+str(len(self.report['requests']))
        self.report['requests'].append(dict(path=path,body=body,http_status=200))
        self.page.ui.append(selector)
        if path=='/api/inventory/enchant':
            after,actual,rows=transact(self.s, result=2 if self.failure=='result2' else 1)
            after['world']['inventory_operation']['request_id']=body['request_id']
            self.s=after
            with self.raw.open('a') as f:
                for row in rows:f.write(json.dumps(row)+'\n')
        elif path=='/api/shop/open':
            packet=bytes((0x9c,8,0,100,1))+struct.pack('<BII',2,201,self.price)
            self.add(packet)
            self.s['packet_counts']['zone:send:155']=self.s['packet_counts'].get('zone:send:155',0)+1
            c=dict(shop_catalog(packet),resource=33,request_id=body['request_id'],revision=1)
            self.s['shop_session'].update(catalog=c,pending=None,uncertain=False)
        elif path=='/api/shop/close':self.s['shop_session']['catalog']=None
        elif path=='/api/shop/buy':
            w=self.s['world'];c=self.s['shop_session']['catalog']
            pure=OrdinaryPurchase(body['request_id'],w['inventory']['pocket'],w['player']['gold'],0,
                profile=ordinary_purchase_profile(201),quantity=1,unit_price=self.price)
            slot=next(i for i in range(80) if str(i) not in w['inventory']['pocket'])
            item=d.ordinary(slot,201);w['inventory']['pocket'][str(slot)]=item;self.add(encode(item))
            pure.observe_inventory(w['inventory']['pocket'],slot,1)
            w['player']['gold']-=self.price;self.add(b'\xbe'+struct.pack('<I',w['player']['gold']))
            pure.observe_gold(w['player']['gold'],2)
            w['shop_operation']=dict(pure.public(),epoch=self.s['epoch'],npc_key='5:8',npc_resource=33,catalog_revision=c['revision'],catalog_slot=0)
            self.s['packet_counts']['zone:send:157']=1
        else:raise AssertionError(path)
    def write(self,path,body,action,*,fresh=False):
        assert path=='/api/resync'
        self.report['requests'].append(dict(path=path,body=body,http_status=200))
        self.s['epoch']+=1;self.s['entry_generation']+=1;self.s['bridge_ms']+=1
        self.s['world']['map_collision']['epoch']=self.s['epoch']
        self.s['world']['map_collision']['entry_generation']=self.s['entry_generation']
        self.s['packet_counts']={'zone:send:100':1,'zone:send:105':1}
        self.s['world']['inventory_operation']=None
    def approach(self,*args,**kwargs):raise AssertionError('Fixture NPC already nearby')


class RefinedLiveTests(unittest.TestCase):
    def test_original793_complete_entry_and_missing_section_refused(self):
        s,rows=archived();proof=d.refined_entry_proof(rows,s)
        self.assertEqual(proof['pets67'],8)
        for opcode in (0x67,0x44,0x4a,0x46):
            reduced=[r for r in rows if r['epoch']!=s['epoch'] or int(r['data'][:2],16)!=opcode]
            with self.subTest(opcode=opcode),self.assertRaises(AssertionError):d.refined_entry_proof(reduced,s)

    def test_selection_rejects_wrong_owner_map_profiles_and_ambiguous_sources(self):
        base=fresh();self.assertEqual(d.refined_selection(base)['expected_material']['count'],10)
        changes=[lambda s:s['world']['player'].update(name='1707120702'),lambda s:s.update(map='111'),
                 lambda s:s['world']['inventory']['pocket'].update({'22':d.ordinary(22,876)}),
                 lambda s:s['world']['inventory']['pocket']['23'].update(item=170),
                 lambda s:s['world']['inventory']['pocket']['15'].update(count=True),
                 lambda s:s['enchant_capabilities'].update(profiles=s['enchant_capabilities']['profiles'][:3]),
                 lambda s:s['enchant_capabilities']['profiles'][-1].update(option=1)]
        for change in changes:
            s=deepcopy(base);change(s)
            with self.subTest(change=change),self.assertRaises(AssertionError):d.refined_selection(s)

    def test_actual_model_count1_and_multi_three_proofs_and_no_mutation(self):
        for count in (1,10,999):
            before=fresh(count=count);frozen=deepcopy(before);after,body,rows=transact(before)
            proof=d.refined_enchant_proof(before,after,body,rows)
            self.assertEqual(proof['model']['status'],'confirmed');self.assertEqual(before,frozen)
            self.assertEqual(after['world']['inventory']['pocket'].get('15'),dict(d.ordinary(15,876),count=count-1) if count>1 else None)

    def test_missing_wrong_random_late_and_duplicate_proofs_stop(self):
        before=fresh();after,body,rows=transact(before)
        for kwargs in ({'result':2},{'result':3},{'result':4},{'wrong_option':True},{'omit':0},{'omit':1},{'omit':2}):
            a,b,r=transact(before,**kwargs)
            with self.subTest(kwargs=kwargs),self.assertRaises(AssertionError):d.refined_enchant_proof(before,a,b,r)
        for bad in (rows+rows[:1],[*rows[:2],dict(rows[2],received_ms=after['bridge_ms']+1)],list(reversed(rows))):
            with self.assertRaises(AssertionError):d.refined_enchant_proof(before,after,body,bad)
        a=deepcopy(after);a['world']['player']['gold']-=1
        with self.assertRaises(AssertionError):d.refined_enchant_proof(before,a,body,rows)

    def stack(self,owned):
        stack=ExitStack()
        stack.enter_context(patch.object(d,'refined_entry_proof',return_value={'offline_entry_boundary_mock':True}))
        stack.enter_context(patch.object(d,'source_hashes',return_value={}))
        def assets(initial,previous,state,receipts):
            owned.assets.append((deepcopy(receipts),deepcopy(state)))
            self.assertLessEqual(previous['bridge_ms'],state['bridge_ms'])
            if receipts:self.assertIn(receipts[-1]['kind']+'_confirmed' if receipts[-1]['kind']!='return_scroll' else 'return_confirmed',owned.boundaries)
            return {'contract_interface_mock':True}
        stack.enter_context(patch.object(d,'_refined_assets',side_effect=assets))
        return stack

    def test_prepared_normal_ui_cancel_one_cast_refresh_recovery_and_root_close(self):
        with tempfile.TemporaryDirectory() as folder:
            raw=Path(folder)/'raw';raw.write_text('');x=Owned(fresh(),raw)
            with self.stack(x):d.run_refined_prepared(x,raw,0)
            self.assertEqual([r['path'] for r in x.report['requests']],['/api/inventory/enchant','/api/resync'])
            self.assertEqual(x.boundaries,['fresh','cancelled','enchant_confirmed','reloaded','before_resync','recovered','before_close'])
            self.assertIn('#enchant-cancel',x.page.ui);self.assertEqual(x.page.reloads,1)
            self.assertEqual(x.report['refined_attack_receipts'][0]['receipt']['status'],'confirmed')
            self.assertIsNone(x.s['world']['inventory_operation'])
            with self.stack(x),self.assertRaises(AssertionError):d.run_refined_prepared(x,raw,0)

    def test_unknown_or_root_reject_never_resync_or_repeat(self):
        for failure in ('result2','enchant_confirmed','fresh'):
            with self.subTest(failure=failure),tempfile.TemporaryDirectory() as folder:
                raw=Path(folder)/'raw';raw.write_text('');x=Owned(fresh(),raw);x.failure=failure
                with self.stack(x),self.assertRaises(AssertionError):d.run_refined_prepared(x,raw,0)
                self.assertNotIn('/api/resync',[r['path'] for r in x.report['requests']])
                self.assertLessEqual(len(x.report['requests']),1)

    def test_acquisition_reuses_actual_old_buy_once_and_two_current_catalogs(self):
        with tempfile.TemporaryDirectory() as folder:
            raw=Path(folder)/'raw';raw.write_text('');x=Owned(fresh(prepared=False),raw)
            with self.stack(x),patch.object(d,'npc',return_value=x.s['world']['entities']['5:8']):
                d.run_refined_acquisition(x,raw,0)
            self.assertEqual([r['path'] for r in x.report['requests']],['/api/shop/open','/api/shop/close','/api/shop/open','/api/shop/buy','/api/shop/close'])
            self.assertEqual([r['kind'] for r in x.report['refined_attack_receipts']],['purchase'])
            self.assertEqual(x.report['refined_attack_receipts'][0]['before']['shop_session']['catalog']['resource'],33)
            self.assertIn('#shop-buy-cancel',x.page.ui)

    def test_acquisition_no_funding_no_capacity_or_existing_target_stops_before_travel(self):
        for change in (lambda s:s['world']['player'].update(gold=2499),
                       lambda s:s['world']['inventory']['pocket'].update({'23':d.ordinary(23,201)}),
                       lambda s:s['world']['inventory']['pocket'].pop('15')):
            with tempfile.TemporaryDirectory() as folder:
                raw=Path(folder)/'raw';raw.write_text('');s=fresh(prepared=False,map_id='111');change(s);x=Owned(s,raw)
                with self.stack(x),self.assertRaises(AssertionError):d.run_refined_acquisition(x,raw,0)
                self.assertEqual(x.report['requests'],[])

    def test_budget_and_deadline_reject_before_next_action(self):
        with tempfile.TemporaryDirectory() as folder:
            raw=Path(folder)/'raw';raw.write_text('');x=Owned(fresh(),raw)
            with self.stack(x):
                f=d.RefinedFlow(x,raw,0,prepared=True);f.initialize()
                for path in ('/api/move','/api/shop/buy','/api/inventory/use-return-scroll','/api/login'):
                    x.report['requests']=[{'path':path}]
                    with self.assertRaises(AssertionError):f.check(x.state())
                x.report['requests']=[];f.deadline=0
                with self.assertRaises(AssertionError):f.enchant()
                self.assertEqual(x.report['requests'],[])

    def test_route_suffixes_do_not_replay_scroll_on003_or057(self):
        for map_id,expected in (('111',['return','gate','purchase']),('003',['gate','purchase']),('057',['purchase'])):
            calls=[]
            class Fake:
                def __init__(self,x,*args,**kwargs):self.x=x
                def initialize(self):return self.x.state()
                def return_scroll(self):calls.append('return');self.x.s['world']['map']='003'
                def gate(self):calls.append('gate');self.x.s['world']['map']='057'
                def purchase(self):calls.append('purchase')
                def finish(self):return self.x.state()
            x=Owned(fresh(prepared=False,map_id=map_id),Path('/unused'))
            with patch.object(d,'RefinedFlow',Fake):d.run_refined_acquisition(x,None,0)
            self.assertEqual(calls,expected)

    def test_current_accepts_actual_reported_motion_but_prepared_requires_stationary(self):
        s=fresh();s['latest'][0]['target']=[s['latest'][0]['cell'][0]+1,s['latest'][0]['cell'][1]]
        self.assertIs(d.refined_current(s),s)
        with self.assertRaises(AssertionError):d.refined_selection(s)
        for change in (lambda s:s['latest'][0].update(position_requires_resync=True),
                       lambda s:s['latest'][0].update(target=[999,0]),
                       lambda s:s['world']['map_collision'].update(epoch=0)):
            q=deepcopy(s);change(q)
            with self.assertRaises(AssertionError):d.refined_current(q)

    def test_return_preserves_capture_order_and_root_adopts_before_assets(self):
        import test_return_scroll_live as scroll
        import test_owner_weaken_live as owner
        with tempfile.TemporaryDirectory() as folder:
            raw=Path(folder)/'raw';raw.write_text('');x=Owned(fresh(prepared=False,map_id='111'),raw)
            received=[]
            def send(selector,path,body,*,fresh=False):
                self.assertEqual(path,'/api/inventory/use-return-scroll')
                self.assertIn('#return-scroll-cancel',x.page.ui)
                x.report['requests'].append(dict(path=path,body=dict(body,request_id='return-offline')))
                old=x.s['epoch'];x.s['epoch']+=1;x.s['entry_generation']+=1;x.s['bridge_ms']+=10
                x.s['world']['inventory']['pocket']['1']['count']-=1
                x.s['world']['map']=x.s['map']=x.s['world']['map_collision']['map']='057'
                x.s['world']['map_collision']['epoch']=x.s['epoch']
                x.s['return_scroll_operation']=dict(status='confirmed',request_id='return-offline')
                x.s['packet_counts']['zone:send:132']=1
                # Deliberate old/new interleaving: flow must not sort or group capture rows.
                rows=[dict(epoch=e,received_ms=x.s['bridge_ms']-5+i,data=b) for i,(e,b) in enumerate(((old,'b0'),(old+1,'850101'),(old,'be00000000')))]
                raw.write_text(''.join(json.dumps(r)+'\n' for r in rows));received.extend(rows)
            def proof(rows,*args):
                self.assertEqual(rows,received);return {'actual_order_preserved_mock':True}
            with self.stack(x),patch.object(x,'click',side_effect=send),patch.object(scroll,'proofs',side_effect=proof),patch.object(owner,'return_receipt'):
                f=d.RefinedFlow(x,raw,0,prepared=False);f.initialize();f.return_scroll()
                self.assertEqual(f.context[0],x.s['epoch'])
                self.assertEqual(x.boundaries,['fresh','cancelled','return_confirmed'])
                with self.assertRaises(AssertionError):f.return_scroll()
            self.assertEqual(len(x.report['requests']),1)

    def test_gate_composes_existing_walk_with60_limit_and_root_boundary_before_adoption(self):
        import base64
        import test_map113_live as walking
        import npc300_guidance_flow as gate
        with tempfile.TemporaryDirectory() as folder:
            raw=Path(folder)/'raw';raw.write_text('');s=fresh(prepared=False,map_id='003')
            metadata=[0]*65536
            for a in range(19,22):
                for b in range(179,188):metadata[a*256+b]=103
            s['world']['map_collision']['metadata_b64']=base64.b64encode(struct.pack('<65536H',*metadata)).decode()
            x=Owned(s,raw)
            def walk(inner,*,gate,limit):
                self.assertTrue(gate);self.assertEqual(limit,60)
                before=x.state();inner.check(before)
                x.s['epoch']+=1;x.s['entry_generation']+=1;x.s['bridge_ms']+=2
                x.s['map']=x.s['world']['map']=x.s['world']['map_collision']['map']='057'
                x.s['world']['map_collision']['epoch']=x.s['epoch']
                raw.write_text(json.dumps(dict(epoch=before['epoch'],received_ms=before['bridge_ms']+1,data='b0'))+'\n')
                inner.moves=60;inner.check(x.state())
                self.assertNotIn('gate_arrived',x.boundaries)
                inner.validate_gate_arrival(before,x.state(),(173,177,81,89))
                return x.state()
            with self.stack(x),patch.object(walking.Flow,'walk',walk),patch.object(gate,'transition_proof',return_value={'mock':True}):
                f=d.RefinedFlow(x,raw,0,prepared=False);f.initialize();f.gate()
                self.assertEqual(f.gate_moves,60);self.assertEqual(f.context[0],x.s['epoch'])
                with self.assertRaises(AssertionError):f.gate()
            self.assertEqual(x.boundaries,['fresh','gate_arrived'])
