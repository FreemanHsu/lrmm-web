"""T1103 offline fixtures: no execution preimage, browser, network or login."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'tests/browser'), str(ROOT/'gateway')]
import quickbar_member_item_flow as f

MODE = f.DELAYED_MODE
RID = '12345678-1234-4234-8234-123456789012'


def item(slot=18, count=1):
    return dict(slot=slot, item=4376, count=count, option=0, option_level=0, duration=0, synergy=0, synergy_level=0)


def state(*, source=True):
    d = json.loads((ROOT/'docs/evidence/t836-stack-family-actual01/report.json').read_text())
    s = deepcopy(next(r['state'] for r in d['steps'] if r['step'] == 'fresh_entry'))
    s['entry_generation'] = 7
    w = s['world']; w['player']['name'] = '1707120702'; w['player']['type'] = 0
    w['consumable_capabilities'] = dict(profiles=[f.mode_profile(MODE)])
    w['consumable_delay_state'] = dict(profile_id='same-item-client-delay-v1', epoch=s['epoch'],
        blocked_ms=0, capacity_remaining_ms=0, remaining_ms={})
    w['inventory']['pocket'] = {k:v for k,v in w['inventory']['pocket'].items() if v['item'] != 4376}
    w['inventory']['pocket'].pop('18', None)
    if source: w['inventory']['pocket']['18'] = item()
    s['packet_counts'] = {'zone:send:100':1, 'zone:send:105':1}
    s['shop_session'] = dict(catalog=dict(npc=4, resource=90, mode=0, revision=1, request_id='catalog',
        tax_ratio=100, items=[dict(slot=0, kind=2, resource=4376, base_price=50)]))
    s['shop_capabilities'] = {'90': {'purchase_profiles': {'4376': dict(profile_id='ordinary-4376-v1',
        item=4376, max_count=999, generation='ordinary-zero-v1')}}}
    return s


def delta(v, slot=18):
    if v is None: return bytes((0x85, slot, 0))
    return bytes((0x85, v['slot'], 1)) + struct.pack('<HHBBIBB', v['item'], v['count'],
        v['option'], v['option_level'], v['duration'], v['synergy'], v['synergy_level'])


def rows(s, packets):
    return [dict(epoch=s['epoch'], received_ms=s['bridge_ms'], data=p.hex()) for p in packets]


def use(before, v=None):
    v = v or f.choose(before, mode=MODE); s = deepcopy(before); s['bridge_ms'] += 1
    w = s['world']; value = min(w['player']['stats'][11]+20, w['player']['stats'][13])
    w['player']['stats'][11] = value
    if 'mp' in w['player']: w['player']['mp'] = value
    after = f.after_item(v)
    if after is None: w['inventory']['pocket'].pop(str(v['slot']))
    else: w['inventory']['pocket'][str(v['slot'])] = after
    body = dict(epoch=s['epoch'], request_id=RID, source_slot=v['slot'], expected=deepcopy(v))
    w['inventory_operation'] = dict(kind='use_stat', request_id=RID, source_slot=v['slot'], item=deepcopy(v),
        profile_id=f.mode_profile(MODE)['profile_id'], stat='mp', stat_index=11, status='confirmed',
        observed=dict(source=True, stat=True, value=value))
    s['packet_counts']['zone:send:132'] = s['packet_counts'].get('zone:send:132',0)+1
    return s, body, rows(s, [delta(after,v['slot']), b'\xbd\x03\x0b'+value.to_bytes(2,'little')])


def purchase(before):
    row, v, expected = f.purchase_plan(before); s = deepcopy(before); s['bridge_ms'] += 1
    w = s['world']; gold = w['player']['gold']; w['player']['gold'] -= expected['total']
    w['inventory']['pocket'][str(v['slot'])] = deepcopy(v)
    body = dict(epoch=s['epoch'], request_id=RID, npc_key='5:4', expected_resource=90,
        revision=1, slot=row['slot'], expected=expected)
    w['shop_operation'] = dict(kind='shop_purchase', request_id=RID, epoch=s['epoch'], status='confirmed',
        item=4376, quantity=1, unit_price=expected['base_price'], total_price=expected['total'],
        profile_id=expected['profile_id'], gold_before=gold, expected_gold_after=w['player']['gold'],
        inventory_observed=True, gold_observed=True, gold_received=True, slot=v['slot'],
        npc_key='5:4', npc_resource=90, catalog_revision=1, catalog_slot=row['slot'])
    s['packet_counts']['zone:send:157'] = 1
    return s, body, rows(s,[delta(v),b'\xbe'+w['player']['gold'].to_bytes(4,'little')]), v


def selection(s):
    return dict(selection=dict(mode='single', epoch=s['epoch'], entry_generation=s['entry_generation'],
        revision=3, actors=[dict(slot=0,generation=s['latest'][0]['generation'])]),
        binding=dict(kind='item',id=4376,caster=0),page=0)


class Boundaries(unittest.TestCase):
    def test_explicit_mode_identity_actor0_and_old_default(self):
        s = state(); f.current(s,mode=MODE); self.assertEqual(f.choose(s,mode=MODE),item())
        with self.assertRaises(AssertionError): f.choose(s)
        with self.assertRaises(AssertionError): f.mode_profile('4376')
        for mutate in (lambda q:q['world']['player'].update(name='arlen1707'),
                       lambda q:q['world'].update(map='111'),
                       lambda q:q['latest'][0].update(slot=2),
                       lambda q:next(iter(q['world']['pets'].values())).update(storage=0)):
            q=deepcopy(s); mutate(q)
            with self.assertRaises(AssertionError): f.current(q,mode=MODE)
        s['latest'][0]['target']=[1,1]  # Normal move ACK reports old cell and new target.
        f.current(s,mode=MODE)

    def test_first_stack_does_not_skip_bad_first_or_coerce(self):
        s=state(); s['world']['inventory']['pocket']['79']=item(79,7)
        for field,value in [('count',True),('slot','18'),('duration',1),('option',1)]:
            q=deepcopy(s);q['world']['inventory']['pocket']['18'][field]=value
            with self.assertRaises(AssertionError):f.choose(q,mode=MODE)
        s['world']['inventory']['pocket']['18']=item(18,999)
        self.assertEqual(f.choose(s,mode=MODE)['count'],999)

    def test_delay_unknown_positive_capacity_and_old_epoch_reject(self):
        s=state();f.delayed_ready(s)
        for key,value in [('epoch',s['epoch']-1),('blocked_ms',1),('capacity_remaining_ms',1),
                          ('blocked_ms',True),('remaining_ms',{'4376':231}),('remaining_ms',{'4376':None}),
                          ('remaining_ms',None)]:
            q=deepcopy(s);q['world']['consumable_delay_state'][key]=value
            with self.assertRaises(AssertionError):f.delayed_ready(q)
        for key in ('blocked_ms','capacity_remaining_ms','remaining_ms'):
            q=deepcopy(s);del q['world']['consumable_delay_state'][key]
            with self.assertRaises(AssertionError):f.delayed_ready(q)

    def test_purchase_one_first_empty_current_price_and_no_existing(self):
        s=state(source=False); s['world']['inventory']['pocket'].pop('3')
        s['shop_session']['catalog']['items'][0]['base_price']=73
        _,v,e=f.purchase_plan(s); self.assertEqual((v['slot'],v['count'],e['quantity'],e['total']),(3,1,1,73))
        for mutate in (lambda q:q['world']['inventory']['pocket'].update({'79':item(79)}),
                       lambda q:q['shop_session']['catalog'].update(tax_ratio=True),
                       lambda q:q['shop_session']['catalog'].update(tax_ratio=101),
                       lambda q:q['shop_session']['catalog']['items'][0].update(base_price=501),
                       lambda q:q['shop_session']['catalog']['items'][0].update(base_price=True),
                       lambda q:q['world']['player'].update(gold=72)):
            q=deepcopy(s);mutate(q)
            with self.assertRaises(AssertionError):f.purchase_plan(q)

    def test_purchase_receipt_raw85_BE_both_orders_and_wrong_or_duplicate(self):
        s=state(source=False);after,body,raw,v=purchase(s)
        for sequence in (raw,list(reversed(raw))):f.purchase_proof(s,after,body,sequence,v)
        for bad in (raw[:1],raw[1:],raw+[raw[0]],raw+[raw[1]],
                    [dict(r,epoch=s['epoch']-1) for r in raw],
                    [raw[0],dict(raw[1],data='be00000000')]):
            with self.assertRaises(AssertionError):f.purchase_proof(s,after,body,bad,v)
        for field,value in [('request_id','old'),('status','unconfirmed'),('inventory_observed',1),('quantity',2)]:
            q=deepcopy(after);q['world']['shop_operation'][field]=value
            with self.assertRaises(AssertionError):f.purchase_proof(s,q,body,raw,v)
        changed=deepcopy(s);changed['world']['inventory']['pocket'][str(v['slot'])]=item(v['slot'],3)
        with self.assertRaises(AssertionError):f.purchase_proof(changed,after,body,raw,v)

    def test_use_last_source_clear_and_many_both_orders(self):
        for count in (1,2,999):
            s=state();v=item(count=count);s['world']['inventory']['pocket']['18']=v
            after,body,raw=use(s,v)
            for seq in (raw,list(reversed(raw))):
                self.assertFalse(f.receipt_proof(s,after,body,seq,mode=MODE)['send84']['raw84_captured'])
            audit=f.asset_observation(s,s,after,v,consumed=True,mode=MODE,max_seconds=600)
            self.assertEqual(audit['protected_differences'],[])
            self.assertEqual('18' in after['world']['inventory']['pocket'],count>1)

    def test_use_missing_old_epoch_or_duplicate_never_confirms(self):
        s=state();after,body,raw=use(s)
        for bad in (raw[:1],raw[1:],raw+[raw[0]],[dict(r,epoch=s['epoch']-1) for r in raw],
                    [raw[0],dict(raw[1],data='bd000b0f00')], [dict(raw[0],data='680000'),raw[1]]):
            with self.assertRaises(AssertionError):f.receipt_proof(s,after,body,bad,mode=MODE)
        for key,value in [('status','pending'),('request_id','old'),('prior_session',True)]:
            q=deepcopy(after);q['world']['inventory_operation'][key]=value
            with self.assertRaises(AssertionError):f.receipt_proof(s,q,body,raw,mode=MODE)

    def test_buy_use_asset_window_does_not_reset_time_or_ignore_pet_raw(self):
        s=state(source=False);after,_,_,v=purchase(s);used,_,_=use(after,v)
        for previous,now,consumed in ((s,after,False),(after,used,True)):
            audit=f.asset_observation(s,previous,now,v,consumed=consumed,mode=MODE,bought=1,spent=50,max_seconds=600)
            self.assertEqual(audit['protected_differences'],[])
        bad=deepcopy(used);bad['world']['player']['gold']+=1
        self.assertTrue(f.asset_observation(s,after,bad,v,consumed=True,mode=MODE,bought=1,spent=50)['protected_differences'])
        bad=deepcopy(used);bad['epoch']+=1;bad['world']['consumable_delay_state']['epoch']=bad['epoch']
        pet=next(iter(bad['world']['pets'].values()));data=bytearray.fromhex(pet['record_hex']);data[90]^=1
        pet.update(record_hex=data.hex(),raw_hash=hashlib.sha256(data).hexdigest())
        with self.assertRaisesRegex(AssertionError,'opaque'):
            f.asset_observation(s,after,bad,v,consumed=True,mode=MODE,bought=1,spent=50)
        bad=deepcopy(used);bad['bridge_ms']=s['bridge_ms']+600001
        with self.assertRaisesRegex(AssertionError,'window'):
            f.asset_observation(s,after,bad,v,consumed=True,mode=MODE,bought=1,spent=50,max_seconds=600)

    def test_success_receipt_does_not_hide_later_mp_drop_then_rise(self):
        s=state();after,_,raw=use(s);final=deepcopy(after);final['bridge_ms']+=3
        value=after['world']['player']['stats'][11]
        raw+=rows(dict(final,bridge_ms=after['bridge_ms']+1),[b'\xbd\x03\x0b'+(value-1).to_bytes(2,'little')])
        raw+=rows(final,[b'\xbd\x03\x0b'+value.to_bytes(2,'little')])
        self.assertEqual(len(f.owner_vital_window(raw,s,final)['decreases']),1)
        bad=deepcopy(final);bad['world']['player']['stats'][11]-=1
        with self.assertRaisesRegex(AssertionError,'projection'):f.owner_vital_window(raw,s,bad)

    def test_member_revision_target_generation_and_profile_not_coerced(self):
        s=state();frozen=selection(s);f.check_selection(frozen,s,mode=MODE,frozen=frozen)
        for mutate in (lambda q:q['selection'].update(revision=4),
                       lambda q:q['selection']['actors'][0].update(slot=2),
                       lambda q:q['selection']['actors'].append(dict(slot=1,generation=1)),
                       lambda q:q['selection']['actors'][0].update(generation=True),
                       lambda q:q['binding'].update(id=3704)):
            q=deepcopy(frozen);mutate(q)
            with self.assertRaises(AssertionError):f.check_selection(q,s,mode=MODE,frozen=frozen)
        for field,value in [('amount',True),('client_delay_ms',0),('profile_id','ordinary-character-stat-zero-delay-v1')]:
            q=deepcopy(s);q['world']['consumable_capabilities']['profiles'][0][field]=value
            with self.assertRaises(AssertionError):f.choose(q,mode=MODE)

    def test_actual_archived_entry_requires_full43_44_and_every_pet(self):
        d=json.loads((ROOT/'docs/evidence/t836-stack-family-actual01/report.json').read_text())
        s=next(r['state'] for r in d['steps'] if r['step']=='fresh_entry')
        raw=[json.loads(line) for line in (ROOT/'docs/evidence/t836-stack-family-actual01/packets.ndjson').read_text().splitlines()]
        proof=f.entry_proof(raw,s,mode=MODE)
        self.assertEqual(proof['pets67'],6)
        for op in ('43','44','67','68'):
            with self.assertRaises(AssertionError):f.entry_proof([r for r in raw if not r['data'].startswith(op)],s,mode=MODE)


class Node:
    def select_option(self,*a,**k):pass
    def click(self,*a,**k):pass
    def blur(self):pass
    def nth(self,*a):return self
    def get_by_role(self,*a,**k):return self
    def fill(self,*a):pass


class Page:
    def __init__(self,x):self.x=x;self.keyboard=self
    def locator(self,*a):return Node()
    def wait_for_function(self,*a,**k):pass
    def wait_for_timeout(self,*a):pass
    def press(self,key):self.x.keys.append(key)
    def reload(self,**kw):self.x.reloads+=1
    def evaluate(self,script,arg=None):
        if script.startswith('()=>({selection:'):return selection(self.x.s)
        if 'JSON.stringify(quickbarIntegration.ui.bindings' in script:return '{"kind":"item","id":4376,"caster":0}'
        if script == '()=>t1103DelayObserved':return []
        if 'consumableDelayRemaining' in script:return 0


class Session:
    def __init__(self,raw,*,unknown=False,buy=False,purchase_unknown=False):
        self.s=state(source=not buy);self.raw=raw;self.unknown=unknown;self.purchase_unknown=purchase_unknown
        self.keys=[];self.reloads=0;self.stages=[]
        self.catalog=deepcopy(self.s['shop_session']['catalog']);self.s['shop_session']['catalog']=None
        self.page=Page(self);self.report=dict(requests=[],steps=[],errors=[]);self.extra_sources=();self.source={}
    def save(self):pass
    def state(self):return deepcopy(self.s)
    def snapshot(self,label,s=None):
        s=self.state() if s is None else s;self.report['steps'].append(dict(step=label,state=deepcopy(s)));return s
    def quick_item_boundary(self,stage,before,after):self.stages.append(stage);return True
    def panel(self,*a):pass
    def shot(self,*a):pass
    def wait(self,predicate,**kw):
        if not predicate(self.s):raise AssertionError('Timed out; no resend')
        return self.state()
    def click(self,selector,path,body,**kw):return self.write(path,body,lambda:None,**kw)
    def write(self,path,body,action,**kw):
        action();raw=[]
        if path==f.PATH:
            self.s,body,raw=use(self.s)
            if self.unknown:self.s['world']['inventory_operation']['status']='unconfirmed'
        elif path=='/api/shop/open':
            self.s['bridge_ms']+=1;self.s['shop_session']['catalog']=deepcopy(self.catalog)
            self.s['packet_counts']['zone:send:155']=1
            c=self.catalog;raw=rows(self.s,[bytes((0x9c,c['npc'],0,100,1))+struct.pack('<BII',2,4376,50)])
            body=dict(body,request_id=RID)
        elif path=='/api/shop/buy':
            self.s,body,raw,_=purchase(self.s)
            if self.purchase_unknown:self.s['world']['shop_operation']['status']='unconfirmed'
        elif path=='/api/shop/close':self.s['shop_session']['catalog']=None
        elif path=='/api/resync':
            self.s['epoch']+=1;self.s['entry_generation']+=1
            self.s['world']['consumable_delay_state']['epoch']=self.s['epoch']
            self.s['packet_counts']={'zone:send:100':1,'zone:send:105':1}
        else:raise AssertionError('Unexpected action')
        with self.raw.open('a') as stream:
            for row in raw:stream.write(json.dumps(row)+'\n')
        self.report['requests'].append(dict(path=path,body=deepcopy(body)))
        return dict(request_id=RID)


class FlowExecution(unittest.TestCase):
    def test_no_source_full_buy_one_then_F_clear_and_recovery(self):
        with tempfile.TemporaryDirectory() as d:
            raw=Path(d)/'raw';raw.touch();x=Session(raw,buy=True)
            merchant=dict(key='5:4',id=4,kind=5,resource=90,status=0,cell=[100,104])
            with patch.object(f,'source_hashes',return_value={}),patch.object(f,'entry_proof',return_value={}),patch.object(f,'npc',return_value=merchant):
                f.run(x,raw,0,mode=MODE)
            self.assertEqual([r['path'] for r in x.report['requests']],['/api/shop/open','/api/shop/buy','/api/shop/close',f.PATH,'/api/resync'])
            self.assertEqual(x.report['quantity_bought'],1);self.assertEqual(x.report['total_price'],50)
            self.assertFalse(any(v['item']==4376 for v in x.s['world']['inventory']['pocket'].values()))
            self.assertEqual(x.keys,['1','F1']);self.assertEqual(x.reloads,1)

    def test_unknown_purchase_stops_before_use_and_recovery(self):
        with tempfile.TemporaryDirectory() as d:
            raw=Path(d)/'raw';raw.touch();x=Session(raw,buy=True,purchase_unknown=True)
            merchant=dict(key='5:4',id=4,kind=5,resource=90,status=0,cell=[100,104])
            with patch.object(f,'entry_proof',return_value={}),patch.object(f,'npc',return_value=merchant):
                with self.assertRaisesRegex(AssertionError,'purchase85/BE'):f.run(x,raw,0,mode=MODE)
            self.assertEqual([r['path'] for r in x.report['requests']],['/api/shop/open','/api/shop/buy'])
            self.assertEqual(x.keys,[]);self.assertEqual(x.reloads,0)

    def test_existing_source_one_F_one_recovery_missing_delay_is_debt(self):
        with tempfile.TemporaryDirectory() as d:
            raw=Path(d)/'raw';raw.touch();x=Session(raw)
            with patch.object(f,'source_hashes',return_value={}),patch.object(f,'entry_proof',return_value={}):
                f.run(x,raw,0,mode=MODE)
            self.assertEqual([r['path'] for r in x.report['requests']],[f.PATH,'/api/resync'])
            self.assertEqual(x.keys,['1','F1']);self.assertEqual(x.reloads,1)
            self.assertEqual(x.report['quantity_bought'],0);self.assertEqual(x.report['maximum_gp'],0)
            self.assertTrue(x.report['pointer_cancel_zero_POST']);self.assertFalse(x.report['delay_registration_observed'])
            self.assertTrue(x.report['delay_observation_debt']);self.assertEqual(x.stages[-1],'before_close')
            with self.assertRaisesRegex(AssertionError,'no retry'):f.run(x,raw,0,mode=MODE)

    def test_unknown_use_stops_before_reload_resync_and_never_retries(self):
        with tempfile.TemporaryDirectory() as d:
            raw=Path(d)/'raw';raw.touch();x=Session(raw,unknown=True)
            with patch.object(f,'entry_proof',return_value={}):
                with self.assertRaisesRegex(AssertionError,'two-evidence'):f.run(x,raw,0,mode=MODE)
            self.assertEqual([r['path'] for r in x.report['requests']],[f.PATH]);self.assertEqual(x.keys,['1','F1'])
            self.assertEqual(x.reloads,0)

    def test_twelfth_move_arrival_rechecks_near_and_never_sends_thirteenth(self):
        for arrives in (True,False):
            s=state(source=False);merchant=dict(key='5:4',id=4,kind=5,resource=90,status=0,cell=[100,104])
            s['world']['entities']={'5:4':merchant}
            class Approach:
                def __init__(self):self.s=deepcopy(s);self.moves=0;self.stages=[];self.page=Page(self)
                def state(self):return deepcopy(self.s)
                def panel(self,*a):pass
                def quick_item_boundary(self,stage,*a):self.stages.append(stage);return stage!='before_open'
                def write(self,path,body,action,**kw):
                    assert path=='/api/move' and set(body)=={'epoch','actors'} and not kw.get('fresh',False)
                    assert set(body['actors'][0])=={'slot','generation','target'} and body['actors'][0]['slot']==0
                    self.moves+=1;self.s['packet_counts']['zone:send:114']=self.moves
                    self.s['latest'][0].update(target=body['actors'][0]['target'],request_id=str(self.moves))
                    return dict(request_id=str(self.moves))
                def wait(self,predicate,**kw):
                    assert predicate(self.s);return self.state()
            x=Approach()
            def near(q,resource,near=False):
                if near and (not arrives or x.moves<12):raise AssertionError('Not near')
                return merchant
            with patch.object(f,'npc',side_effect=near),patch.object(f,'navigation',return_value=dict(remaining_ms=0,target=[99,104])):
                with self.assertRaisesRegex(AssertionError,'Root shop' if arrives else 'thirteenth'):
                    f.acquire_delayed(x,None,s,lambda *a,**k:None,lambda q:None)
            self.assertEqual(x.moves,12);self.assertEqual('before_open' in x.stages,arrives)


if __name__=='__main__':unittest.main()
