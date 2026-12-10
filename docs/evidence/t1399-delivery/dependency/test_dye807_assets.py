"""Real archived849 entry plus explicit synthetic B0/807 model/recovery fixtures.
No network/browser/configuration loading; builders are NOT actual807 evidence.
"""
from copy import deepcopy
from pathlib import Path
import gzip
import json
import struct
import sys
import unittest
ROOT=Path(__file__).resolve().parents[2]
sys.path.extend([str(ROOT/'tests/browser'),str(ROOT/'gateway')])
import dye807_assets as a
from skill_packet_capture import skill_capture
from pet_lifecycle import PetLifecycle
from owner_pet_session import _rows

BASE=ROOT/'docs/evidence/t1360-learning01'

def historical():
    r=json.loads(gzip.decompress((BASE/'report.json.gz').read_bytes()))
    s=deepcopy(next(x['state'] for x in r['steps'] if x['step']=='recovered'))
    rows=[json.loads(line) for line in (BASE/'packets.ndjson').read_text().splitlines()]
    return s,a.prefix(s,rows)

def append(s,rows,b):
    s['bridge_ms']+=10;row=dict(epoch=s['epoch'],received_ms=s['bridge_ms'],data=b.hex())
    safe=skill_capture(b)
    if safe is not None:rows.append(dict(row,**safe))
    if b[0] not in (0x4a,0x49,0xce):rows.append(row)
    k='zone:receive:'+str(b[0]);s['packet_counts'][k]=s['packet_counts'].get(k,0)+1;s['bridge_ms']+=1

def send(s,requests,path,body):
    requests.append(dict(path=path,body=deepcopy(body)))
    if path in a.SEND:
        k='zone:send:'+str(a.SEND[path]);s['packet_counts'][k]=s['packet_counts'].get(k,0)+1

def menu(before,rows,requests=()):
    s=deepcopy(before);rows=deepcopy(rows);requests=deepcopy(list(requests))
    b=b'\xa7\x02\x00\x02\x00\x00travel\x00\x02\x00yes\x00'
    append(s,rows,b);s['npc_session']['dialog']=dict(a.npc_dialog(b),resource=283,revision=1,request_id='menu')
    s['world']['entities']['5:2']=dict(kind=5,id=2,resource=283,cell=[159,101])
    send(s,requests,'/api/npc/open',dict(epoch=s['epoch'],request_id='menu',npc_key='5:2',expected_resource=283,choice=1))
    return s,rows,requests

def itemwire(r):
    return struct.pack('<HHBBIBB',*(r[k]for k in ('item','count','option','option_level','duration','synergy','synergy_level')))

def inventorywire(inv):
    return b'\x68'+b''.join(bytes([len(inv[k])])+b''.join(bytes([r['slot']])+itemwire(r) for r in inv[k].values()) for k in ('pocket','equipment'))

def new_entry(before,rows,*,gate=False):
    s=deepcopy(before);rows=deepcopy(rows);s['epoch']+=1;s['entry_generation']+=1;s['bridge_ms']+=100
    p=s['world']['player'];p['entity_id']+=1;p['cell']=[130,115]if gate else deepcopy(before['latest'][0]['target'])
    s['world']['map']='111';s['map']='111';s['world']['map_collision']['entry_generation']+=1
    s['world']['skill_effects'].update(epoch=s['epoch'],entity=p['entity_id'],known_absent=[])
    s['npc_session']['dialog']=None;s['shop_session']['catalog']=None;s['world']['entities']={}
    if gate:
        s['transitions'].append(dict(epoch=s['epoch'],previous_epoch=before['epoch'],from_map='057',to_map='111',new_zone_connection=False,cell=p['cell']))
        s['packet_counts']['zone:send:105']+=1
    else:
        s['packet_counts']={'zone:send:100':1,'zone:send:105':1}
        s['world']['inventory_operation']=None
        if s['world']['shop_operation'] is not None:s['world']['shop_operation']['prior_session']=True
    first=next(bytes.fromhex(r['data'])for r in a.prefix(before,rows)if r['data'].startswith('66'))
    b=bytearray(first);struct.pack_into('<H',b,5,p['entity_id']);struct.pack_into('<H',b,21,111);b[23:25]=bytes(p['cell'])
    struct.pack_into('<I',b,27,p['gold']);struct.pack_into('<H',b,31,p['color']);struct.pack_into('<14H',b,58,*p['stats'])
    packets=[bytes(b)];old=a.prefix(before,rows)
    packets+=[next(bytes.fromhex(r['data'])for r in old if r['data'].startswith('43'))]
    life=PetLifecycle(s['epoch'])
    for seq,pet in enumerate(s['world']['pets'].values(),1):
        raw=bytearray.fromhex(pet['record_hex']);raw[96:100]=(s['epoch']).to_bytes(4,'little');packet=b'\x67'+raw
        life.apply(packet,s['epoch'],seq);packets.append(packet)
    s['world']['pets']=_rows(life.snapshot()['records']);s['world']['pet_roster_revision']=life.snapshot()['revision']
    packets+=[inventorywire(s['world']['inventory'])]
    packets +=[next(bytes.fromhex(r['data'])for r in old if r['data'].startswith(op))for op in ('4a','46','44')]
    for packet in packets:append(s,rows,packet)
    s['latest']=[dict(slot=0,cell=deepcopy(p['cell']),target=deepcopy(p['cell']),budget=p['budget'],deadline=int.from_bytes(b[1:5],'little'),received_ms=s['bridge_ms'],delay_ms=0,position_valid=True,generation=0)]
    return s,rows

def transferred(before,rows,requests):
    outgoing=deepcopy(before);rows=deepcopy(rows);requests=deepcopy(requests)
    send(outgoing,requests,'/api/npc/select',dict(epoch=before['epoch'],request_id='select',npc_key='5:2',expected_resource=283,revision=1,choice=2))
    append(outgoing,rows,b'\xb0');s,rows=new_entry(outgoing,rows,gate=True)
    return s,rows,requests

def catalog(before,rows,requests,*,item=807):
    s=deepcopy(before);rows=deepcopy(rows);requests=deepcopy(requests)
    # Duplicate807 rows retained: choose actual slot1, never deduplicate catalog.
    b=b'\x9c\x06\x00\x64\x02'+struct.pack('<BII',2,item,100)*2
    append(s,rows,b);s['shop_session']['catalog']=dict(a.shop_catalog(b),resource=66,revision=1,request_id='open')
    s['world']['entities']['5:6']=dict(kind=5,id=6,resource=66,cell=[175,120])
    send(s,requests,'/api/shop/open',dict(epoch=s['epoch'],request_id='open',npc_key='5:6',expected_resource=66))
    return s,rows,requests

def purchased(before,rows,requests,*,item=807):
    s=deepcopy(before);rows=deepcopy(rows);requests=deepcopy(requests)
    profile=a.ordinary_purchase_profile(item)
    body=dict(epoch=s['epoch'],request_id='buy'+str(item),npc_key='5:6',expected_resource=66,revision=1,slot=0 if item==808 else 1,
        expected=dict(kind=2,resource=item,base_price=100,tax_ratio=100,quantity=1,total=100,profile_id=profile['profile_id']))
    p=s['world']['inventory']['pocket'];slot=next(i for i in range(80)if str(i)not in p)
    record=dict(slot=slot,item=item,count=1,option=0,option_level=0,duration=0,synergy=0,synergy_level=0)
    model=a.OrdinaryPurchase(body['request_id'],p,s['world']['player']['gold'],0,profile=profile,quantity=1,unit_price=100)
    append(s,rows,bytes((0x85,slot,1))+itemwire(record));p[str(slot)]=record;model.observe_inventory(p,slot,1)
    s['world']['player']['gold']-=100;append(s,rows,b'\xbe'+struct.pack('<I',s['world']['player']['gold']));model.observe_gold(s['world']['player']['gold'],2)
    s['world']['shop_operation']=dict(model.public(),epoch=s['epoch'],npc_key='5:6',npc_resource=66,catalog_revision=1,catalog_slot=body['slot'])
    send(s,requests,'/api/shop/buy',body)
    return s,rows,requests,body

def closed(before,rows,requests):
    s=deepcopy(before);requests=deepcopy(requests);s['bridge_ms']+=1;s['shop_session']['catalog']=None
    send(s,requests,'/api/shop/close',dict(epoch=s['epoch'],request_id='open'))
    return s,deepcopy(rows),requests

def dyed(before,rows,requests,*,reverse=False,item=807):
    s=deepcopy(before);rows=deepcopy(rows);requests=deepcopy(requests)
    p=s['world']['inventory']['pocket'];record=next(deepcopy(r)for r in p.values()if r['item']==item);slot=record['slot']
    color=23017 if item==807 else 22176
    body=dict(epoch=s['epoch'],request_id='dye'+str(item),source_slot=slot,expected=record,expected_color=s['world']['player']['color'])
    model=a.DyeItemUse(body['request_id'],slot,record,color_before=body['expected_color'])
    packets=[b'\xfc\x00'+struct.pack('<H',color),bytes((0x85,slot,0))]
    if reverse:packets.reverse()
    for b in packets:
        append(s,rows,b)
        if b[0]==0xfc:s['world']['player']['color']=color;model.observe_color(p,0,color)
        else:p.pop(str(slot));model.observe(p,slot)
    s['world']['inventory_operation']=model.public();send(s,requests,'/api/inventory/use-dye',body)
    return s,rows,requests,body

def chain(*,reverse=False):
    base,raw=historical();guard=a.Dye807Assets(base,raw)
    m,raw,req=menu(base,raw);guard.observe(m,raw,req)
    t,raw,req=transferred(m,raw,req);guard.observe(t,raw,req)
    c,raw,req=catalog(t,raw,req);guard.observe(c,raw,req)
    p,raw,req,pbody=purchased(c,raw,req);guard.purchase=a.purchase_proof(c,p,pbody,raw);guard.observe(p,raw,req)
    cl,raw,req=closed(p,raw,req);guard.observe(cl,raw,req)
    d,raw,req,dbody=dyed(cl,raw,req,reverse=reverse);guard.dye=a.dye_proof(cl,d,dbody,raw);guard.observe(d,raw,req)
    return guard,d,raw,req


def prepared():
    """Synthetic fresh111/807 from archived849 shapes, NOT actual purchased after."""
    old,raw=historical();old['world']['inventory']['pocket']['13']=deepcopy(a.PREPARED_ITEM)
    old['world']['player']['gold']=7982724
    fresh,rows=new_entry(old,raw)
    return fresh,a.prefix(fresh,rows)

class Dye807AssetsTests(unittest.TestCase):
    def test_archived849_complete_original_entry(self):
        s,rows=historical();guard=a.Dye807Assets(s,rows);proof=guard.observe(s,rows)
        self.assertEqual(len(proof['roster']),6);self.assertEqual(s['world']['inventory']['pocket']['0']['duration'],10800)
        self.assertEqual(s['world']['skill_points'],8)

    def test_real_models_complete_chain_both_dye_orders_and_recovery(self):
        for reverse in (False,True):
            with self.subTest(reverse=reverse):
                guard,s,rows,req=chain(reverse=reverse);guard.observe(deepcopy(s),rows,req)
                new,rows=new_entry(s,rows);send(new,req,'/api/resync',dict(epoch=s['epoch']))
                proof=guard.observe(new,rows,req)
                self.assertTrue(proof['dye_confirmed']);self.assertEqual(new['world']['player']['color'],23017)
                self.assertTrue(all(set(v['offsets'])<=set(range(96,100))for v in proof['pet_wire_changes']))

    def test_missing_fc_or85_or_be_and_tampered_proof_fail(self):
        guard,s,rows,req=chain()
        for p,fn,ops in ((guard.purchase,a.purchase_proof,(0x85,0xbe)),(guard.dye,a.dye_proof,(0x85,0xfc))):
            for op in ops:
                bad=[r for r in rows if not(p['before']['bridge_ms']<r['received_ms']<=p['after']['bridge_ms'] and bytes.fromhex(r['data'])[0]==op)]
                with self.subTest(op=op),self.assertRaises(AssertionError):fn(p['before'],p['after'],p['body'],bad)
        guard.purchase['receipt']['total_price']=1
        with self.assertRaises(AssertionError):guard.observe(s,rows,req)

    def test_all_old_assets_and_same_entry_raw_remain_exact(self):
        s,rows=historical()
        for mutate in (lambda x:x['world']['inventory']['pocket']['0'].update(duration=10799),
                       lambda x:x['world']['player']['stats'].__setitem__(11,14),
                       lambda x:x['world']['player'].update(experience='65640'),
                       lambda x:x['world'].update(skill_points=7),
                       lambda x:x['world']['skills'].pop(),lambda x:x['world']['pets']['1:0'].update(generation=999)):
            guard=a.Dye807Assets(s,rows);bad=deepcopy(s);mutate(bad)
            with self.assertRaises((AssertionError,ValueError)):guard.observe(bad,rows)

    def test_actual75_required_and_no_invented_arrival_or_budget(self):
        s,rows=historical();guard=a.Dye807Assets(s,rows);new=deepcopy(s);req=[]
        b=b'\x75'+bytes([105,106,110,106])+struct.pack('<I',123);append(new,rows,b)
        new['latest'][0].update(cell=[105,106],target=[110,106],deadline=123)
        send(new,req,'/api/move',dict(epoch=s['epoch'],actors=[dict(slot=0,generation=0,target=[110,106])]))
        guard.observe(new,rows,req)
        for mutate in (lambda x:x['latest'][0].update(cell=[110,106]),lambda x:x['world']['player'].update(budget=5)):
            bad=deepcopy(new);mutate(bad)
            with self.assertRaises(AssertionError):guard.observe(bad,rows,req)
        with self.assertRaises(AssertionError):a.Dye807Assets(s,a.prefix(s,rows)).observe(new,rows,[])

    def test_bd_tail_before_new66_must_be_preserved_not_repaired_later(self):
        s,rows=historical();first=next(r for r in rows if r['data'].startswith('66'));b=bytearray.fromhex(first['data']);struct.pack_into('<H',b,80,10);first['data']=b.hex();s['world']['player']['stats'][11]=10
        guard=a.Dye807Assets(s,rows);m,rows,req=menu(s,rows);guard.observe(m,rows,req)
        # Tail is not in last observed snapshot; new66 must contain its MP11.
        tail=deepcopy(m);append(tail,rows,b'\xbd\x03\x0b\x0b\x00');tail['world']['player']['stats'][11]=11
        new,rows,req=transferred(tail,rows,req);guard.observe(new,rows,req)
        bad=deepcopy(new);badrows=deepcopy(rows);r=next(r for r in badrows if r['epoch']==bad['epoch']and r['data'].startswith('66'))
        b=bytearray.fromhex(r['data']);struct.pack_into('<H',b,80,10);r['data']=b.hex();append(bad,badrows,b'\xbd\x03\x0b\x0c\x00');bad['world']['player']['stats'][11]=12
        check=a.Dye807Assets(s,a.prefix(s,rows));check.observe(m,a.prefix(m,rows),req[:1])
        with self.assertRaisesRegex(AssertionError,'New66'):check.observe(bad,badrows,req)

    def test_root_auth_prefix_and_retired_tail_are_frozen(self):
        s,rows=historical();auth=[dict(path='/api/login',body={'select_character':True},http_status=200),
            dict(path='/api/characters/select',body=dict(epoch=s['epoch']-1,selection_id=1,slot=2,name='1707120702'),http_status=200)]
        guard=a.Dye807Assets(s,rows);guard.observe(s,rows,auth)
        m,rows,req=menu(s,rows,auth);guard.observe(m,rows,req)
        new,raw,req=transferred(m,rows,req);guard.observe(new,raw,req)
        bad=deepcopy(raw);bad.append(dict(epoch=m['epoch'],received_ms=new['bridge_ms']-0.1,data='bd030b0f00'))
        with self.assertRaisesRegex(AssertionError,'retired'):guard.observe(new,bad,req)
        changed=deepcopy(req);changed[1]['body']['slot']=0
        with self.assertRaises(AssertionError):guard.observe(new,raw,changed)
        empty=a.Dye807Assets(s,a.prefix(s,rows));empty.observe(s,a.prefix(s,rows))
        with self.assertRaises(AssertionError):empty.observe(s,a.prefix(s,rows),auth)

    def test_wrong_generation_missing_b0_and_unknown_requests_stop(self):
        s,rows=historical();m,rows,req=menu(s,rows)
        for change in ('b0','choice','generation','budget'):
            guard=a.Dye807Assets(s,a.prefix(s,rows));guard.observe(m,rows,req)
            new,raw,requests=transferred(m,rows,req)
            if change=='b0':raw=[r for r in raw if r['data']!='b0']
            elif change=='choice':requests[-1]['body']['choice']=3
            elif change=='generation':new['entry_generation']=m['entry_generation']
            else:requests.append(dict(path='/api/attack',body=dict(epoch=new['epoch'])))
            with self.subTest(change=change),self.assertRaises(AssertionError):guard.observe(new,raw,requests)


class Prepared807AssetsTests(unittest.TestCase):
    def test_actual_failed_counter_difference_and_raw_model_only(self):
        base=ROOT/'docs/evidence/t1377-actual01'
        report=json.loads(gzip.decompress((base/'report.json.gz').read_bytes()))
        audit=json.loads((base/'root-failure-audit.json').read_text())
        before=next(x['state']for x in report['steps']if x['step']=='dye807_before_buy')
        terminal=report['terminal_state']
        self.assertEqual(report['status'],'failed');self.assertIs(audit['full_post_purchase_public_snapshot_saved'],False)
        self.assertEqual(before['packet_counts'].get(a.HEARTBEAT,0),0)
        self.assertEqual(terminal['packet_counts'][a.HEARTBEAT],1)
        wanted=a.command_writes(before);wanted['zone:send:157']=1
        self.assertEqual(wanted,a.command_writes(terminal))
        # Only raw/model result: terminal is NOT an actual online after snapshot.
        rows=[json.loads(x)for x in (base/'packets.ndjson').read_text().splitlines()]
        actual=[bytes.fromhex(r['data'])for r in rows if r['data'][:2]in ('85','be','fc')]
        self.assertEqual([b.hex()for b in actual],['850d01270301000000000000000000','be84ce7900'])
        pocket=deepcopy(before['world']['inventory']['pocket'])
        model=a.OrdinaryPurchase('raw-only',pocket,before['world']['player']['gold'],0,
            profile=a.ordinary_purchase_profile(807),quantity=1,unit_price=100)
        slot=a.update_pocket(pocket,actual[0]);model.observe_inventory(pocket,slot,1);model.observe_gold(a.gold_update(actual[1]),2)
        self.assertEqual(model.public()['status'],'confirmed');self.assertEqual(pocket['13'],a.PREPARED_ITEM)

    def test_prepared_real_dye_model_heartbeat_refresh_recovery_no_purchase(self):
        s,rows=prepared();guard=a.Dye807Assets(s,rows,prepared=True);guard.observe(s,rows)
        after,rows,req,body=dyed(s,rows,[]);after['packet_counts'][a.HEARTBEAT]=1
        guard.dye=a.dye_proof(s,after,body,rows);proof=guard.observe(after,rows,req)
        self.assertIsNone(guard.purchase);self.assertFalse(proof['purchase_confirmed']);self.assertTrue(proof['dye_confirmed'])
        guard.observe(deepcopy(after),rows,req)
        recovered,rows=new_entry(after,rows);send(recovered,req,'/api/resync',dict(epoch=after['epoch']))
        guard.observe(recovered,rows,req)
        self.assertEqual(a.heartbeat_count(recovered),0);self.assertEqual(recovered['world']['player']['gold'],7982724)
        self.assertNotIn('13',recovered['world']['inventory']['pocket'])
        with self.assertRaises(AssertionError):guard.observe(recovered,rows,req+[deepcopy(req[-1])])

    def test_prepared_exact_scope_and_no_route_or_purchase(self):
        s,rows=prepared()
        for mutate in (lambda x:x['world']['player'].update(gold=7982824),
                       lambda x:x['world']['inventory']['pocket']['13'].update(count=2),
                       lambda x:x['world']['inventory']['pocket'].update({'14':dict(a.PREPARED_ITEM,slot=14)}),
                       lambda x:x['world'].update(map='057')):
            bad=deepcopy(s);mutate(bad)
            with self.assertRaises(AssertionError):a.Dye807Assets(bad,rows,prepared=True)
        with self.assertRaises(AssertionError):a.Dye807Assets(s,rows,prepared=1)
        for path in ('/api/shop/buy','/api/npc/open','/api/move'):
            guard=a.Dye807Assets(s,rows,prepared=True)
            with self.assertRaises(AssertionError):guard.observe(s,rows,[dict(path=path,body=dict(epoch=s['epoch']))])
        guard=a.Dye807Assets(s,rows,prepared=True);guard.purchase={}
        with self.assertRaises(AssertionError):guard.observe(s,rows)
        guard=a.Dye807Assets(s,rows,prepared=True);late=deepcopy(s);late['bridge_ms']+=300001
        with self.assertRaises(AssertionError):guard.observe(late,rows)

    def test_heartbeat_strict_types_bounds_monotonic_and_unknown_commands(self):
        s,rows=prepared()
        for value in (True,-1,1.0,'1',12):
            bad=deepcopy(s);bad['packet_counts'][a.HEARTBEAT]=value
            with self.subTest(value=value),self.assertRaises(AssertionError):a.Dye807Assets(bad,rows,prepared=True)
        guard=a.Dye807Assets(s,rows,prepared=True);one=deepcopy(s);one['packet_counts'][a.HEARTBEAT]=1
        guard.observe(one,rows)
        with self.assertRaises(AssertionError):guard.observe(s,rows)
        for key,value in (('zone:send:255',1),('zone:send:none',1),('zone:send:132',True)):
            bad=deepcopy(one);bad['packet_counts'][key]=value
            with self.subTest(key=key),self.assertRaises(AssertionError):guard.observe(bad,rows)
        spike=deepcopy(one);spike['packet_counts'][a.HEARTBEAT]=3
        with self.assertRaises(AssertionError):guard.observe(spike,rows)
        # B0 changes public epoch, but retains the connection counter.
        base,raw=historical();base['packet_counts'][a.HEARTBEAT]=1;full=a.Dye807Assets(base,raw)
        m,raw,req=menu(base,raw);full.observe(m,raw,req);new,raw,req=transferred(m,raw,req)
        new['packet_counts'][a.HEARTBEAT]=0
        with self.assertRaises(AssertionError):full.observe(new,raw,req)

    def test_synthetic_purchase_receipt_with_heartbeat_and_missing_business(self):
        base,raw=historical();m,raw,req=menu(base,raw);t,raw,req=transferred(m,raw,req);c,raw,req=catalog(t,raw,req)
        p,raw,req,body=purchased(c,raw,req);p['packet_counts'][a.HEARTBEAT]=1
        self.assertEqual(a.purchase_proof(c,p,body,raw)['receipt']['status'],'confirmed')
        for mutate in (lambda x:x['packet_counts'].update({'zone:send:132':1}),
                       lambda x:x['packet_counts'].update({a.HEARTBEAT:False})):
            bad=deepcopy(p);mutate(bad)
            with self.assertRaises(AssertionError):a.purchase_proof(c,bad,body,raw)
        s,rows=prepared();guard=a.Dye807Assets(s,rows,prepared=True);after,rows,req,body=dyed(s,rows,[])
        bad=[r for r in rows if not(r['received_ms']>s['bridge_ms'] and r['data'].startswith('fc'))]
        with self.assertRaises(AssertionError):a.dye_proof(s,after,body,bad)
        # No new66/68 may replace absent FC/85, even with correct final color.
        recovered,raw=new_entry(after,rows)
        with self.assertRaises(AssertionError):guard.observe(recovered,raw,[dict(path='/api/resync',body=dict(epoch=s['epoch']))])


def fresh808(*,occupied13=False):
    """Explicit synthetic808 fresh built from archived849 shapes, not actual808."""
    old,raw=historical();old['world']['player'].update(gold=7982724,color=23017)
    if occupied13:old['world']['inventory']['pocket']['13']=dict(old['world']['inventory']['pocket']['1'],slot=13)
    fresh,rows=new_entry(old,raw)
    return fresh,a.prefix(fresh,rows)

def chain808(*,reverse=False,occupied13=False):
    fresh,rows=fresh808(occupied13=occupied13);guard=a.Dye807Assets(fresh,rows,item=808);guard.observe(fresh,rows)
    c,rows,req=catalog(fresh,rows,[],item=808);guard.observe(c,rows,req)
    p,rows,req,body=purchased(c,rows,req,item=808);guard.purchase=a.purchase_proof(c,p,body,rows,item=808);guard.observe(p,rows,req)
    cl,rows,req=closed(p,rows,req);guard.observe(cl,rows,req)
    d,rows,req,body=dyed(cl,rows,req,item=808,reverse=reverse);guard.dye=a.dye_proof(cl,d,body,rows,item=808);guard.observe(d,rows,req)
    return guard,d,rows,req

class Dye808AssetsTests(unittest.TestCase):
    def test_closed_modes_and_exact_initial_qualification(self):
        s,rows=fresh808();a.Dye807Assets(s,rows,item=808)
        for item in (True,808.0,'808',806,809):
            with self.subTest(item=item),self.assertRaises(AssertionError):a.Dye807Assets(s,rows,item=item)
            with self.assertRaises(AssertionError):a.purchase_proof(s,s,{},rows,item=item)
        with self.assertRaises(AssertionError):a.Dye807Assets(s,rows,prepared=True,item=808)
        for mutate in (lambda x:x['world']['player'].update(color=8569),lambda x:x['world']['player'].update(gold=7982824),
                       lambda x:x['world'].update(map='057'),lambda x:x['world']['inventory']['pocket'].update({'13':dict(a.PREPARED_ITEM,item=808)})):
            bad=deepcopy(s);mutate(bad)
            with self.assertRaises(AssertionError):a.Dye807Assets(bad,rows,item=808)

    def test_real_models_two_orders_dynamic_first_empty_refresh_recovery(self):
        for reverse,occupied in ((False,False),(True,True)):
            g,s,rows,req=chain808(reverse=reverse,occupied13=occupied)
            self.assertEqual(g.purchase['receipt']['slot'],19 if occupied else 13)
            self.assertEqual(g.purchase['body']['slot'],0)
            self.assertEqual(s['world']['player']['color'],22176);self.assertEqual(s['world']['player']['gold'],7982624)
            g.observe(deepcopy(s),rows,req)
            new,rows=new_entry(s,rows);send(new,req,'/api/resync',dict(epoch=s['epoch']));g.observe(new,rows,req)
            self.assertEqual(len(g.entries),2)
            with self.assertRaises(AssertionError):g.observe(new,rows,req+[deepcopy(req[-1])])

    def test_full_proof_missing_packets_wrong_material_color_and_body(self):
        g,s,rows,req=chain808()
        for proof,fn,ops in ((g.purchase,a.purchase_proof,('85','be')),(g.dye,a.dye_proof,('85','fc'))):
            for op in ops:
                raw=[r for r in rows if not(proof['before']['bridge_ms']<r['received_ms']<=proof['after']['bridge_ms'] and r['data'].startswith(op))]
                with self.subTest(op=op),self.assertRaises(AssertionError):fn(proof['before'],proof['after'],proof['body'],raw,item=808)
            with self.assertRaises(AssertionError):fn(proof['before'],proof['after'],proof['body'],rows)
            body=deepcopy(proof['body']);body['expected']['option']=1
            with self.assertRaises(AssertionError):fn(proof['before'],proof['after'],body,rows,item=808)
        bad=deepcopy(g.dye['after']);bad['world']['player']['color']=23017
        with self.assertRaises(AssertionError):a.dye_proof(g.dye['before'],bad,g.dye['body'],rows,item=808)
        missing=[r for r in rows if r['data'][:2]not in ('fc','85')]
        new,missing=new_entry(s,missing)
        with self.assertRaises(AssertionError):a.Dye807Assets(g.initial,a.prefix(g.initial,rows),item=808).observe(new,missing,[dict(path='/api/resync',body={'epoch':s['epoch']})])

    def test_exact_same_map_scope_order_and_limits(self):
        s,rows=fresh808();guard=a.Dye807Assets(s,rows,item=808)
        for path in ('/api/npc/open','/api/npc/select','/api/return-scroll','/api/skills/learn','/api/shop/buy','/api/inventory/use-dye'):
            with self.subTest(path=path),self.assertRaises(AssertionError):guard.observe(s,rows,[dict(path=path,body=dict(epoch=s['epoch']))])
        late=deepcopy(s);late['bridge_ms']+=300001
        with self.assertRaises(AssertionError):guard.observe(late,rows)
        changed=deepcopy(s);append(changed,rows,b'\xb0')
        with self.assertRaises(AssertionError):guard.observe(changed,rows)
        s,rows=fresh808();guard=a.Dye807Assets(s,rows,item=808);req=[]
        for i in range(13):
            new=deepcopy(s);target=[110+i,107];cell=[100+i,107];deadline=123+i
            append(new,rows,b'\x75'+bytes(cell+target)+struct.pack('<I',deadline));new['latest'][0].update(cell=cell,target=target,deadline=deadline)
            send(new,req,'/api/move',dict(epoch=s['epoch'],actors=[dict(slot=0,generation=s['latest'][0]['generation'],target=target)]))
            if i<12:guard.observe(new,rows,req);s=new
            else:
                with self.assertRaises(AssertionError):guard.observe(new,rows,req)

    def test_heartbeat_and_all_protected_assets_remain_strict(self):
        s,rows=fresh808()
        for mutate in (lambda x:x['world']['inventory']['pocket']['0'].update(duration=10799),
                       lambda x:x['world']['player']['stats'].__setitem__(11,14),lambda x:x['world'].update(skill_points=7),
                       lambda x:x['world'].update(synthesis_techniques=[]),lambda x:x['world']['pets']['1:0'].update(generation=999),
                       lambda x:x['packet_counts'].update({a.HEARTBEAT:12}),lambda x:x['packet_counts'].update({a.HEARTBEAT:True}),
                       lambda x:x['packet_counts'].update({'zone:send:255':1})):
            guard=a.Dye807Assets(s,rows,item=808);bad=deepcopy(s);mutate(bad)
            with self.assertRaises(AssertionError):guard.observe(bad,rows)
        c,rows,req=catalog(s,rows,[],item=808);p,rows,req,body=purchased(c,rows,req,item=808);p['packet_counts'][a.HEARTBEAT]=1
        proof=a.purchase_proof(c,p,body,rows,item=808);g=a.Dye807Assets(s,a.prefix(s,rows),item=808);g.observe(c,rows,req[:1]);g.purchase=proof;g.observe(p,rows,req)
        bad=deepcopy(p);bad['packet_counts'][a.HEARTBEAT]=0
        with self.assertRaises(AssertionError):g.observe(bad,rows,req)

    def test_catalog_quote_and_non_target_changes_reject(self):
        g,s,rows,req=chain808();p=g.purchase
        for mutate in (lambda x:x['shop_session']['catalog'].update(tax_ratio=99),lambda x:x['shop_session']['catalog']['items'][p['body']['slot']].update(base_price=501)):
            before=deepcopy(p['before']);mutate(before)
            with self.assertRaises(AssertionError):a.purchase_proof(before,p['after'],p['body'],rows,item=808)
        for mutate in (lambda x:x['world']['player'].update(gold=7982623),lambda x:x['world']['inventory']['pocket']['1'].update(count=999)):
            after=deepcopy(s);mutate(after)
            with self.assertRaises(AssertionError):g.observe(after,rows,req)

if __name__=='__main__':unittest.main()
