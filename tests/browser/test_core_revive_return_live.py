"""T664 root-only bounded revive/recall/return/C1 preview-cancel/recovery.
T666 --continue-after-t664-actual01 resumes059 without repeating completed C3/8C.
Import/help/digest/unit are offline. No A0, combat, pickup, quest, purchase, SQL.
Unknown dispatched results never retry; root exclusively owns live execution.
"""
import argparse
import base64
from copy import deepcopy
import json
from pathlib import Path
import re
import subprocess
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_synthesis_core_live as core
paid,q,t,old,route,leaf=core.paid,core.q,core.t,core.old,core.route,core.leaf
ROOT,FIELDS,ORIGIN=paid.ROOT,paid.FIELDS,paid.ORIGIN
require,digest,sha,read,head,safe_error=paid.require,paid.digest,paid.sha,paid.read,paid.head,paid.safe_error
adapted,offline=paid.adapted,paid.offline
LOGIN,SELECT,MOVE,RESYNC,LOGOUT=paid.LOGIN,paid.SELECT,paid.MOVE,paid.RESYNC,paid.LOGOUT
SCROLL,RECALL='/api/pets/revive/scroll','/api/pets/recall'
OPEN,QUERY,CLOSE=core.baseline.OPEN,core.baseline.QUERY,core.baseline.CLOSE
POSTS={LOGIN,SELECT,SCROLL,RECALL,MOVE,OPEN,QUERY,CLOSE,RESYNC,LOGOUT}
MAX_MOVES=240
GATES=dict(paid.GATES)
MAPS=(*GATES,'057')
REPORT='docs/evidence/t660-core-actual08/report.json'
PROOF='docs/evidence/t660-root-verification-08.json'
RAW='docs/evidence/t660-core-actual08/transition-packets.ndjson'
PINS={REPORT:'9439dc126e5dd84739e65b0fef621cc928782b7ca2986e834658112bb19f518f',
 PROOF:'c9fc636844ee3c3391fa551616340d75bf7628754f0a55282e47feb1ce787aeb',
 RAW:'3e075b11a28893f8d8d125a2ae024b52f8a767207791e1d01184d77df4e7d8bd'}
OWN=('tests/browser/test_core_revive_return_live.py','tests/unit/test_core_revive_return_live_driver.py','docs/tasks/T664-core-revive-return.md')
CONT_REPORT='docs/evidence/t664-core-return-actual01/report.json'
CONT_PROOF='docs/evidence/t664-root-verification-01.json'
CONT_RAW='docs/evidence/t664-core-return-actual01/transition-packets.ndjson'
CONT_BEFORE='docs/evidence/t664-before-root-close-01.json'
CONT_CLOSE='docs/evidence/t664-root-close-01.json'
CONT_PINS={CONT_REPORT:'e521ce547c09a3f83bd436fbfa2b5ddb6cac8f1887b6f9f4e43beff016d7eaaa',
 CONT_PROOF:'d74d6602bdfe9cf8826830e278f01d931753f25ba62dd5fd916a19c1e06becfa',
 CONT_RAW:'dddf733fe3f734a7629c24f643b0dc2048d0dc3e507d633dbf3a92613704dbbf',
 CONT_BEFORE:'e8b5c1313ae4490cf706bdef1fc74e46bfd930f99d306830c2870cfd698dd5d6',
 CONT_CLOSE:'027ea456359097c854000e9ed2ff54a6822feeee25254a6ef38fb23feda68ab1'}
CONT_DOC='docs/tasks/T666-core-return-continuation.md'


def continuing(a):return getattr(a,'continue_after_t664_actual01',False)


def continuation():
    """Reuse immutable root-audited history, never import its events into this run."""
    require(all(sha(ROOT/p)==v for p,v in CONT_PINS.items()),'Frozen actual01 continuation evidence changed')
    r,p,s,c=(read(ROOT/x) for x in (CONT_REPORT,CONT_PROOF,CONT_BEFORE,CONT_CLOSE))
    require(r['status']=='failed' and r['actual_game_server'] is True and r['real_browser'] is True
        and r['synthetic_events'] is False and r['revive_confirmed'] and r['recall_confirmed']
        and not r['query_verified'] and not r['recovery_verified'] and not r['unresolved_result']
        and p['status']=='verified_revive_recall_before_stale_entry_barrier'
        and p['report_sha256']==CONT_PINS[CONT_REPORT] and p['raw_sha256']==CONT_PINS[CONT_RAW]
        and p['source_commit']==r['source_commit'] and p['full_assets_at_new66_verified']
        and p['revive_A4_85_confirmed'] and p['recall_53_8e_67_confirmed']
        and (p['scroll_before'],p['scroll_after'],p['recall_slot'])==(9,8,6),'Root verified completed C3/8C only')
    paths=[x['path'] for x in r['requests']]
    require(paths.count(SCROLL)==paths.count(RECALL)==1 and set(paths)<={LOGIN,SELECT,SCROLL,RECALL,MOVE},'No historical query/execution/replay')
    for label,path in (('revive',SCROLL),('recall',RECALL)):
        op=r[label];events=[e for e in r['events'] if e['id']<=op['after']['last_event_id']]
        require(operation_result(op['before'],op['after'],op['body'],events,path)==op['receipt'],'Historical receipt replay')
    assets(r['recall']['after']['world'],s,cross_entry=True)
    require(s['epoch']==293 and s['phase']=='transitioning' and s['ready'] is False and s['connected'] is True
        and s['world']['map']=='059' and s['world']['player']['cell']==[30,64]
        and s['world']['player']['name']=='1707120702' and s['world']['player']['type']==0
        and set(s['world']['pets'])=={'1:'+str(i) for i in range(7)}
        and s['world']['inventory']['pocket']['2']['count']==8
        and s['world']['pets']['1:1']['variant']==0 and core.techniques(s)==[0]*10,'Exact blocked059 saved asset baseline')
    require(c['owner']=='root' and c['prior_epoch']==293 and c['prior_phase']=='transitioning'
        and c['request']==LOGOUT and c['response']==dict(offline=True)
        and p['normal_root_offline_epoch']==294 and p['close_attempt']==292,'Root owned normal close')
    offline(c['final_state'],294,attempt=292,zones=1,retry=0)
    return deepcopy(s)
collision=adapted(paid.collision,MAPS=MAPS)
RAW_FIELDS=core.baseline.RAW_FIELDS
# Keep actual flags and both native paths; only exclude occupied click endpoints.
NAV=core.NAV.replace('if(!allowed(target)||prior.path.some(c=>same(c,target)))return null;',
 'if(!allowed(target)||prior.path.some(c=>same(c,target))||(v.occupied||[]).some(c=>same(p(c),target)))return null;')
require(NAV!=core.NAV,'Known native planner required')


def owner(s):
    rows=[m for m in s['latest'] if m['slot']==0];require(len(rows)==1,'Unique actual owner motion required');return rows[0]


def saved_path(s):return adapted(paid.saved_path,collision=collision)({**s,'latest':[owner(s)]})


def undispatched_pointer(before,after,request_count,new_count,prior_selection,ui,errors):
    if not (request_count==new_count and not errors and ui.get('pending')==0
        and ui.get('liveReady') is True and ui.get('sameContext') is True
        and after['epoch']==before['epoch'] and after['retry']==before['retry']
        and after['latest']==before['latest'] and after['pending'] is None
        and after['world']['map']==before['world']['map']):return False
    for key in ('zone:send:114','zone:receive:117'):
        if after['packet_counts'].get(key,0)!=before['packet_counts'].get(key,0):return False
    try:assets(before['world'],after)
    except (AssertionError,ValueError,KeyError):return False
    return True


def historical():
    require(all(sha(ROOT/p)==v for p,v in PINS.items()),'Frozen actual08 evidence changed')
    r,p=read(ROOT/REPORT),read(ROOT/PROOF)
    require(r['status']=='passed' and r['actual_game_server'] is True and r['synthetic_events'] is False
        and r['normal_close_verified'] and r['recovery_verified'] and not r['root_action_required']
        and p['status']=='verified_natural_core_pickup_and_recovery' and p['report_sha256']==PINS[REPORT]
        and p['raw_sha256']==PINS[RAW] and p['full_assets_recovered'] and p['one_pickup_no_replay'],'Root-verified actual08 required')
    offline(r['terminal_state'],291,attempt=290,zones=1,retry=1)
    rows=[x['state'] for x in r['steps'] if x['step']=='before_normal_close'];require(len(rows)==1,'Unique recovered baseline')
    s=rows[0];w=s['world'];a=w['pets']['0:0'];n=w['pets']['1:1']
    require(s['epoch']==290 and w['map']=='023' and w['player']['cell']==[92,188]
        and w['player']['name']=='1707120702' and w['player']['type']==0 and w['player']['level']==15
        and w['player']['gold']==2827812 and w['player']['hp']==59 and w['player']['free_points']==49
        and w['skill_points']==10 and len(w['inventory']['pocket'])==12
        and w['inventory']['pocket']['2']['item']==8115 and w['inventory']['pocket']['2']['count']==9
        and set(w['pets'])=={'0:0',*('1:'+str(i) for i in range(6))}
        and (a['resource'],a['level'],a['sex'],a['variant'],a['hp'],a['experience'])==(208,16,0,0,131,'29269')
        and (n['resource'],n['level'],n['sex'],n['variant'],n['hp'])==(21,9,1,1,39),'Exact Lv15/seven pets/8115x9 baseline')
    require(core.techniques(s)==[0]*10,'Actual08 complete44 required')
    for pet in w['pets'].values():leaf.packet_row(pet)
    return deepcopy(s)


def cross_pets(before,after):
    require(set(before)==set(after),'Seven pet locations must survive entry')
    for key,a in before.items():
        b=after[key];leaf.packet_row(b);raw=bytes.fromhex(a['origin']['record_hex']);fresh=bytes.fromhex(b['record_hex'])
        allowed=set(range(96,100))
        if a['storage']==0:allowed|={0,1,30,61,100,*range(35,61),*range(62,90)}
        elif a['provenance']=='revive':allowed|={30,*range(82,86)}
        require(all(raw[i]==fresh[i] for i in range(120) if i not in allowed),'Unproved raw pet change')
        av=leaf.projection(a)['projection']['view'];bv=leaf.projection(b)['projection']['view']
        if a['storage']==0:av.pop('budget',None);bv.pop('budget',None)
        if 'status' in av and 'status' not in bv:
            require(av['status']==bv['variant'],'State alias changed');av.pop('status')
        require(av==bv,'All functional pet fields must survive entry')


def assets(reference,s,*,cross_entry=False):
    a={k:deepcopy(reference[k]) for k in FIELDS};b={k:deepcopy(s['world'][k]) for k in FIELDS}
    if cross_entry:
        cross_pets(a['pets'],b['pets']);a['pets']=deepcopy(b['pets'])
        for k in ('experience','base_experience','next_experience'):
            if k not in b['player']:a['player'].pop(k,None)
    for v in (a,b):v.pop('map');v['player'].pop('cell');v['player'].pop('entity_id')
    require(a==b,'Full protected asset mismatch')


def rows_since(s,events,floor):return [e for e in events if e.get('epoch')==s['epoch'] and e.get('id',0)>floor]


def pet_ledger(before,after,events,*,action=None):
    """Replay actual lifecycle SSE, never serialize an invented received67."""
    pets=deepcopy(before['world']['pets']);retired={};revision=before['world']['pet_roster_revision'];sequence=0;codes=[]
    target=min(i for i in range(20) if '1:'+str(i) not in pets) if action==RECALL else None;dest='1:'+str(target)
    for e in rows_since(after,events,before['last_event_id']):
        if e['type']!='owner_pets':continue
        require(e.get('revision')==revision+1 and type(e.get('sequence')) is int and e['sequence']>sequence
            and type(e.get('received_ms')) in (int,float),'Contiguous actual owner ledger')
        revision=e['revision'];sequence=e['sequence'];op=e.get('opcode');candidate=e['pets'];expected=deepcopy(pets)
        if op in (0xbc,0xbd):expected=leaf.apply_pet_event(pets,retired,e,None)
        elif op==0xa4 and action==SCROLL:
            require(codes.count(op)==0,'One A4');p=expected['1:1'];require(p['variant']==1,'Current variant1')
            p['variant']=0;p['stats'][10:12]=p['stats'][12:14];p['hp']=p['stats'][10]
            if 'status' in p:p['status']=0
            p['projection_revision']+=1;p['provenance']='revive'
        elif op==0x53 and action==RECALL:
            require(not retired and '0:0' in expected and not codes.count(op),'Unique recall removal');retired['0']=expected.pop('0:0')
        elif op==0x8e and action==RECALL:
            require('0' in retired and dest not in expected and not codes.count(op),'Actual first-empty conversion')
            p=retired.pop('0');r=candidate[dest]
            p.update(storage=1,slot=target,equipment_durations=deepcopy(r['equipment_durations']),generation=r['generation'],
                projection_revision=p['projection_revision']+1,provenance='conversion',stats_current=False)
            require(p['generation']>before['world']['pets']['0:0']['generation'],'Recall generation advances')
            if (p['origin']['storage'],p['origin']['slot'])!=(1,target):p.pop('record_hex',None);p.pop('raw_hash',None)
            expected[dest]=p
        elif op==0x67 and action==RECALL:
            require(dest in expected and expected[dest]['provenance']=='conversion' and not codes.count(op),'Only recalled new67')
            r=candidate[dest];leaf.packet_row(r)
            require(leaf._record_matches(leaf.projection(expected[dest]),leaf.projection(r)) and r['generation']>expected[dest]['generation'],'Actual recalled67 matches projection')
            expected[dest]=deepcopy(r)
        else:raise AssertionError('Unexpected lifecycle opcode in finite action')
        require(expected==candidate,'Pet projection changed outside real packet family');pets=expected;codes.append(op)
    require(not retired and revision==after['world']['pet_roster_revision'] and pets==after['world']['pets'],'Missing owner ledger tail')
    if action==SCROLL:require(codes.count(0xa4)==1,'Actual A4 required')
    if action==RECALL:require([x for x in codes if x not in (0xbc,0xbd)]==[0x53,0x8e,0x67],'Actual53/8E/new67 order')
    return pets


def operation_result(before,after,body,events,path):
    require(before['epoch']==after['epoch']==body['epoch'],'Current operation epoch')
    key='pet_revive_scroll_operation' if path==SCROLL else 'pet_operation';op=after.get(key) if path==SCROLL else after['world'].get(key)
    expected=dict(kind='pet_revive_scroll' if path==SCROLL else 'pet_recall',request_id=body['request_id'],epoch=body['epoch'],source_generation=body['expected_source']['generation'],status='confirmed')
    if path==SCROLL:expected.update(item_slot=2,pocket_slot=1,item_count_before=9,gold_before=body['expected_gold'])
    else:expected.update(active_slot=0,pocket_slot=min(i for i in range(20) if '1:'+str(i) not in before['world']['pets']))
    require(op==expected,'Exact current confirmed receipt')
    rows=rows_since(after,events,before['last_event_id']);require(any(e['type']==key and e.get('operation')==op for e in rows),'Actual receipt SSE')
    a={k:deepcopy(before['world'][k]) for k in FIELDS};a['pets']=pet_ledger(before,after,events,action=path)
    deltas=[e for e in rows if e['type']=='inventory_delta'];wanted={195:1,164:1,133:1} if path==SCROLL else {140:1,83:1,142:1,103:1}
    for code,n in wanted.items():
        name='zone:'+('send:' if code in (195,140) else 'receive:')+str(code)
        require(after['packet_counts'].get(name,0)-before['packet_counts'].get(name,0)==n,'Actual packet delta missing')
    if path==SCROLL:
        item=a['inventory']['pocket']['2'];item['count']-=1
        require(len(deltas)==1 and deltas[0]['slot']==2 and deltas[0]['before']==body['expected_item'] and deltas[0]['item']==item,'Actual one85 nine-to-eight')
        revive=next(e for e in rows if e['type']=='owner_pets' and e.get('opcode')==0xa4);require(revive['id']<deltas[0]['id'],'Actual A4 before85')
    else:require(not deltas,'Recall cannot consume inventory')
    assets(a,after);return deepcopy(op)


def npc(s,*,near=True,allow_missing=False):
    require(s['world']['map']=='057','Current057');cap=s['pet_synthesis_capabilities'].get('28',{})
    require(all(cap.get(k)==v for k,v in dict(map='057',open=True,query=True,execute=True,read_only=False).items()),'Current synthesis capability')
    found=[e for e in s['world']['entities'].values() if e.get('kind')==5 and e.get('resource')==28];require(len(found)<=1,'Ambiguous NPC')
    if not found and allow_missing:return None
    require(len(found)==1,'Current NPC28 absent');n=found[0]
    require(type(n['id']) is int and 0<=n['id']<=63 and n['key']=='5:'+str(n['id']) and type(n['entry_generation']) is int and n['entry_generation']>0,'Fresh keyed NPC')
    if near:require(q.reported_near(owner(s),n['cell'],16,base64.b64decode(collision(s)['flags_b64']),256,256),'Actual owner distance16')
    return n


def service(s):
    f=s['pet_synthesis_service'];v=f['service'];n=npc(s)
    require(v and v['service']=='pet_synthesis' and v['mode']==1 and v['npc']==n['id'] and v['resource']==28
        and type(v['revision']) is int and v['revision']>0 and type(v['tax_ratio_raw']) is int and 0<=v['tax_ratio_raw']<=255
        and f['pending'] is None and not f['uncertain'],'Current accepted mode1 service');return v


def expected_post(path,s,epoch,body,plan=None,choice=None,level=None):
    require(path in POSTS,'Forbidden business POST')
    if path in (LOGIN,SELECT,RESYNC,LOGOUT):return t.expected_post(path,s,epoch,body,level=level)
    require(s['epoch']==epoch and s['ready'] is True and s['phase']=='online' and s['pending'] is None,'Exact ready entry')
    if path==MOVE:
        require(plan and len(s['latest'])==1 and all(p['storage']==1 for p in s['world']['pets'].values()),'Recall before movement')
        return dict(epoch=epoch,actors=[dict(slot=0,generation=owner(s)['generation'],target=plan['target'])])
    if path==CLOSE:return dict(epoch=epoch,request_id=service(s)['request_id'])
    require(type(body.get('request_id')) is str and re.fullmatch(r'[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}',body['request_id']),'Normal UI UUID')
    w=s['world'];base=dict(epoch=epoch,request_id=body['request_id'])
    if path==SCROLL:
        p=w['pets']['1:1'];item=w['inventory']['pocket']['2'];leaf.packet_row(p)
        require(w['map']=='023' and (p['resource'],p['level'],p['sex'],p['variant'])==(21,9,1,1) and p['stats_current']
            and item['item']==8115 and item['count']==9 and all(item[k]==0 for k in ('option','option_level','duration','synergy','synergy_level')),'Dead21 ordinary8115x9')
        return dict(base,item_slot=2,pocket_slot=1,expected_item=deepcopy(item),expected_source=deepcopy(p),expected_gold=w['player']['gold'])
    if path==RECALL:
        p=w['pets']['0:0'];require(w['map']=='023' and (p['resource'],p['level'],p['sex'],p['variant'],p['experience'])==(208,16,0,0,'29269')
            and set(w['pets'])=={'0:0',*('1:'+str(i) for i in range(6))},'Actual active0 and seven pets')
        require(w['pets']['1:1']['variant']==0 and w['inventory']['pocket']['2']['count']==8,'Revival precedes recall')
        return dict(base,active_slot=0,expected_source=deepcopy(p))
    n=npc(s);f=s['pet_synthesis_service']
    if path==OPEN:
        require(f['service'] is None and f['pending'] is None and f['result'] is None and not f['uncertain'],'Fresh service')
        return dict(base,npc_key=n['key'],expected_resource=28)
    v=service(s);a,b=w['pets']['1:0'],w['pets']['1:1']
    for pet in (a,b):leaf.packet_row(pet)
    require(f['result'] is None and (a['resource'],a['level'],a['sex'],b['resource'],b['level'],b['sex'])==(208,17,0,21,9,1)
        and all(p['variant']==0 and p['stats_current'] for p in (a,b)),'New real67 directed208+21')
    return dict(base,expected_service=deepcopy(v),main_slot=0,sub_slot=1,expected_main=deepcopy(a),expected_sub=deepcopy(b))


def query_result(s,body):
    f=s['pet_synthesis_service'];v=service(s);r=f['result']
    binding=dict(request_id=body['request_id'],main_slot=0,sub_slot=1,main_generation=body['expected_main']['generation'],sub_generation=body['expected_sub']['generation'],service_revision=body['expected_service']['revision'])
    require(s['epoch']==body['epoch'] and v==body['expected_service'] and r is not None and set(r)==set(binding)|set(RAW_FIELDS)
        and all(r[k]==value for k,value in binding.items()) and all(type(r[k]) is int and 0<=r[k]<=255 for k in RAW_FIELDS),'Actual bound five-byte C2')
    require(s['world']['pets']['1:0']==body['expected_main'] and s['world']['pets']['1:1']==body['expected_sub'],'Unchanged query sources')
    if not 1<=r['effective_rate']<=100:return dict(eligible=False,reason='actual_C2_unavailable',result=deepcopy(r))
    c=f.get('candidate')
    require(v['tax_ratio_raw']==100 and c and c['fee']==2600 and c['gold']==s['world']['player']['gold'] and c['affordable'] is True
        and c['query_request_id']==r['request_id'] and all(c[k]==r[k] for k in ('main_slot','sub_slot','main_generation','sub_generation'))
        and type(c['price_profile']) is str and bool(c['price_profile']) and type(c['profile_id']) is str and bool(c['profile_id']),'Bound2600GP at actual tax100')
    return dict(eligible=True,result=deepcopy(r),candidate=deepcopy(c),fee_source='current levels and actual9C tax; C2 is not a quote')


class Budget:
    def __init__(self,*,continuation=False):self.counts={};self.ids=set();self.poisoned=False;self.continuation=continuation
    def claim(self,path,body,expected):
        try:
            require(path in POSTS and body==expected and not self.counts.get(LOGOUT),'Unarmed/changed/closed POST');n=self.counts.get(path,0)
            require(not self.continuation or path not in (SCROLL,RECALL),'Completed historical C3/8C must never replay')
            if path==LOGOUT:require(self.counts.get(LOGIN)==1 and body=={},'Only own login may close')
            else:
                require(not self.poisoned,'Unknown result: cleanup only')
                if path==LOGIN:require(not self.counts,'One login')
                elif path==SELECT:require(self.counts=={LOGIN:1},'One slot2 selection')
                else:
                    require(self.counts.get(SELECT)==1 and not self.counts.get(RESYNC),'No old action after resync')
                    require(n<(MAX_MOVES if path==MOVE else 1),'Finite action budget')
                    need={SCROLL:SELECT,RECALL:SCROLL,MOVE:SELECT if self.continuation else RECALL,OPEN:SELECT if self.continuation else RECALL,QUERY:OPEN,CLOSE:QUERY,RESYNC:CLOSE}[path]
                    require(self.counts.get(need)==1,'Required prior stage')
                    if path in (SCROLL,RECALL,MOVE):require(not self.counts.get(OPEN),'No mutation after open')
                if path not in (CLOSE,RESYNC) and 'request_id' in body:
                    require(body['request_id'] not in self.ids,'No request ID reuse');self.ids.add(body['request_id'])
            self.counts[path]=n+1
        except Exception:self.poisoned=True;raise


def navigation(s,goal,*,gate=None,pacing=False,excluded=()):
    c=collision(s);m=owner(s);elapsed=s['bridge_ms']-m['received_ms']
    require(gate is None or c['map'] in GATES and gate==GATES[c['map']][0],'Declared gate')
    require(s['pending'] is None and m.get('position_valid') is True and not m.get('position_requires_resync')
        and 0<=elapsed<=600000 and type(m['budget']) is int and 1<=m['budget']<=32,'Actual owner motion')
    occupied=[e['cell'] for e in s['world']['entities'].values() if e.get('kind') in (4,5)]+[e['cell'] for e in s['world']['drops'].values()]+list(excluded)
    data=dict(flags=c['flags_b64'],metadata=c['metadata_b64'],motion=m,elapsed_ms=elapsed,pacing=pacing,occupied=occupied,
        goal=goal,map=c['map'],gate=gate,approach=gate is None and c['map']=='057',gate_bounds=GATES[c['map']][1] if gate else None)
    plan=json.loads(subprocess.check_output(['node','-e',NAV],input=json.dumps(data),cwd=ROOT,text=True,stderr=subprocess.PIPE,timeout=5))
    require(0<=plan['remaining_ms']<=12000,'Bounded pacing')
    if not pacing:require(2<=len(plan['path'])<=17 and plan['path'][0]==plan['planning_cell'] and plan['path'][-1]==plan['target']
        and plan['target'] not in plan['reported_path'] and plan['target'] not in occupied,'New safe native segment')
    return plan


def transition(before,after):
    source=before['world']['map'];target=GATES[source][2];a=paid.transport(before);b=paid.transport(after)
    delta=lambda k:after['packet_counts'].get(k,0)-before['packet_counts'].get(k,0);b1=delta('zone:receive:177')
    require(after['world']['map']==target and after['epoch']==before['epoch']+1 and after['retry']==before['retry']
        and delta('zone:receive:176')==1 and b1 in (0,1)
        and all(delta(k)==1 for k in ('zone:receive:102','zone:receive:104','zone:receive:67','zone:receive:68','zone:send:105'))
        and delta('zone:receive:103')==7 and delta('zone:send:100')==b1 and delta('zone:receive:101')==b1
        and b['zone_connections']==a['zone_connections']+b1 and b['last_close']==a['last_close']
        and b['handoffs'][:len(a['handoffs'])]==a['handoffs'] and len(b['handoffs'])==len(a['handoffs'])+b1,'New66/seven67/68/43/44 and actual handoff')
    if b1:require(b['handoffs'][-1]['from_port']==a['zone_port'] and b['zone_port']!=a['zone_port'],'Authenticated new port')
    else:require(b['zone_port']==a['zone_port'],'No silent port change')
    require(collision(after)['entry_generation']>collision(before)['entry_generation'],'New collision entry')
    rows=[r for r in after['transitions'] if r['epoch']==after['epoch']]
    require(len(rows)==1 and rows[0]['from_map']==source and rows[0]['to_map']==target and rows[0].get('new_zone_connection',False)==bool(b1),'Actual matching transition')
    return dict(from_map=source,to_map=target,b0=1,b1=b1,entry_cell=deepcopy(after['world']['player']['cell']))


def hashes():
    paths=set()
    for folder,pattern in (('gateway','*.py'),('tests/browser','*.py'),('tools','*.py'),('web','*.js'),('web','*.css'),('web','*.json')):paths.update((ROOT/folder).rglob(pattern))
    paths|={ROOT/p for p in (*OWN,*PINS,*CONT_PINS,CONT_DOC,'README.md','docs/CURRENT.md','docs/CONTRACTS.md','docs/tasks/T348-revive-scroll-behavior.md',
        'docs/tasks/T646-pet-synthesis-contract.md','docs/tasks/T660-synthesis-core-live.md','web/index.html','scripts/start.sh','tools/map-registered-regions.json')}
    if (ROOT/'assets-manifest.json').is_file():paths.add(ROOT/'assets-manifest.json')
    return {p.relative_to(ROOT).as_posix():sha(p) for p in sorted(paths)}


def preflight(a):
    require(30<=a.max_seconds<=1200,'Maximum1200 seconds');source=hashes();current=head();resume=continuing(a);s=continuation() if resume else historical()
    require(re.fullmatch('[0-9a-f]{40}',a.source_commit or '') and a.source_commit==current==a.loaded_gateway_commit and digest(source)==a.source_digest,'Frozen loaded source differs')
    require(type(a.before_epoch) is int and a.before_epoch>=(294 if resume else 291) and type(a.gateway_pid) is int and a.gateway_pid>1 and a.exclusive_root_lease,'Explicit root fresh epoch/PID/lease')
    for n in ('offline_state','root_lease'):require(sha(Path(getattr(a,n)).resolve())==getattr(a,n+'_sha256'),'Frozen root input changed')
    offline(read(Path(a.offline_state).resolve()),a.before_epoch);lease=read(Path(a.root_lease).resolve())
    expected=dict(owner='root',status='active',character='1707120702',slot=2,serial='7716523971272904706',source_commit=current,
        loaded_gateway_commit=current,source_digest=a.source_digest,gateway_pid=a.gateway_pid,before_offline_epoch=a.before_epoch,
        offline_state_sha256=a.offline_state_sha256,account_ref='configured test account (not emitted)',baseline_report_sha256=PINS[REPORT],baseline_proof_sha256=PINS[PROOF])
    if resume:expected.update(baseline_report_sha256=CONT_PINS[CONT_REPORT],baseline_proof_sha256=CONT_PINS[CONT_PROOF],
        continuation_mode='after_t664_actual01',continuation_bindings=CONT_PINS)
    require(all(lease.get(k)==v for k,v in expected.items()) and ('T666' if resume else 'T664') in lease.get('purpose','') and isinstance(lease.get('expected_end'),str) and bool(lease['expected_end']),'Exact active root lease')
    return source,{k:deepcopy(s['world'][k]) for k in FIELDS}


class Run(old.Run):
    """Reuse only named transport/canvas primitives; all task policy is explicit."""
    def __init__(self,a,source,reference,out):
        q.Run.__init__(self,a,source,reference,out)
        self.continuation=continuing(a);self.budget=Budget(continuation=self.continuation);self.current_map='059' if self.continuation else '023';self.gates=0;self.cross_pending=False;self.gate_before=None
        self.auth_cleanup_proof=None;self.entry_pending=True;self.stage='peaceful';self.end=time.monotonic()+a.max_seconds
        self.report.update(tool='T664',historical_bindings=PINS,revive_confirmed=False,recall_confirmed=False,query_verified=False,recovery_verified=False,
            limits=['One C3/one8C/240 moves/one9B/oneC1/one resync; no A0, combat, pickup, task251, SQL.',
                'Normal UI, exact Lv15 slot2 seven-pet baseline; fresh67 after A4 via original gates.',
                'Raw independent replay and selected SQL save are root responsibilities; no unknown replay.'])
        if self.continuation:
            self.report.update(tool='T666',continuation_mode='after_t664_actual01',historical_bindings={**PINS,**CONT_PINS},
                reused_historical_actions=dict(report=CONT_REPORT,revive_confirmed=True,recall_confirmed=True,not_current_run=True),
                limits=['Zero C3/8C; 240 moves/one9B/oneC1/one resync; no A0, combat, pickup, task251, SQL.',
                    'Fresh059 at server66 position, seven pocket pets and8115x8; full actual01 assets and fresh67/44 required.',
                    'Historical failed status unchanged; current events/counts never include historical actions.'])
    frozen=adapted(old.Run.frozen,hashes=hashes)
    fresh_gateway=adapted(t.Run.fresh_gateway,offline=offline)
    guard=adapted(old.Run.guard,POSTS=POSTS,expected_post=expected_post)
    response=adapted(core.baseline.Run.response,POSTS=POSTS)
    def observe(self):
        paid.Run.observe(self)
        self.page.evaluate('''()=>{window.t660Pointers=[];
          for(const type of ['pointerdown','pointerup','pointercancel'])document.addEventListener(type,e=>{
            window.t660Pointers.push({type,target:e.target.id,x:e.clientX,y:e.clientY,buttons:e.buttons,time:performance.now()});
            if(window.t660Pointers.length>30)window.t660Pointers.shift();},true);}''')
    view=adapted(route.Run.view,collision=collision)
    pace=adapted(old.Run.pace,navigation=navigation)
    def navigation_plan(self,s,goal,*,gate=None):
        # The tile may be free while a neighbouring sprite's click box covers
        # it. Choose another native-valid endpoint before arming any request.
        excluded=[]
        for _ in range(8):
            plan=navigation(s,goal,gate=gate,excluded=excluded)
            target=plan['target'];self.center(target)
            clear=self.page.evaluate(r'''cell=>{const w=worldPreview,g=gameplay,p=WorldNavigation.gridToWorld(...cell);
              return !Object.values(w.liveWorld.entities).some(e=>{const q=e.kind===5?WorldNavigation.gridToWorld(...e.cell):g.pos(e.key);
                return q&&((e.kind===5&&Math.abs(q.x-p.x)<30&&p.y>q.y-70&&p.y<q.y+15)||(e.kind===4&&Math.abs(q.x-p.x)<32&&p.y>q.y-80&&p.y<q.y+12))})
                &&!Object.values(w.liveWorld.drops).some(e=>{const q=WorldNavigation.gridToWorld(...e.cell);return Math.abs(q.x-p.x)<24&&Math.abs(q.y-p.y)<30})}''',target)
            if clear:return plan
            excluded.append(target)
        raise AssertionError('No uncovered native endpoint within eight pre-dispatch candidates')
    def walk(self,goal=None):
        return adapted(old.Run.walk,MAX_MOVES=MAX_MOVES,GATES=GATES,navigation=self.navigation_plan,
            collision=collision,transition=transition)(self,goal)
    def canvas_move(self,target):
        try:return adapted(core.Run.canvas_move,undispatched_selection=undispatched_pointer)(self,target)
        finally:
            rows=self.report.pop('undispatched_monster_selections',[])
            if rows:self.report.setdefault('undispatched_pointer_attempts',[]).extend(rows)
    cleanup=adapted(paid.Run.cleanup,offline=offline,transport=paid.transport,GATES=GATES,transition=transition)
    def save(self):
        self.report['stage']=self.stage
        if self.report['status']=='failed':self.report.setdefault('failed_stage',self.stage)
        q.Run.save(self)
    def unresolved(self):
        return any(self.budget.counts.get(path) and not self.report.get(key) for path,key in
            ((SCROLL,'revive_confirmed'),(RECALL,'recall_confirmed'),(QUERY,'query_verified')))
    def remember(self,s):
        self.reference={k:deepcopy(s['world'][k]) for k in FIELDS};self.reference_state=deepcopy(s)
    def sync_events(self,s):
        self.page.wait_for_function('id=>(window.t609LastSeen||0)>=id',arg=s['last_event_id'],timeout=3000);self.collect()
    def audit(self,s):
        tr=paid.transport(s);c=s['packet_counts'];recovered=self.report.get('resync_started',False)
        if self.continuation:
            require(not any(self.budget.counts.get(path) for path in (SCROLL,RECALL)), 'No fabricated historical action budget')
            require(all(c.get('zone:'+direction+':'+str(code),0)==0 for direction,code in
                (('send',195),('send',140),('receive',164),('receive',83),('receive',142))), 'No historical action packet replay')
        count=lambda path:0 if recovered else self.budget.counts.get(path,0)
        expected={'login:send:10':1,'login:send:21':1,'login:send:27':1,'manager:send:0':1,'manager:send:2':1,'manager:send:6':1,
            'zone:send:100':tr['zone_connections'],'zone:send:105':self.gates+1,'zone:send:114':count(MOVE),
            'zone:send:195':count(SCROLL),'zone:send:140':count(RECALL),'zone:send:155':count(OPEN),'zone:send:193':count(QUERY)}
        for key,n in c.items():
            if ':send:' not in key or n==0:continue
            if key=='zone:send:None':require(type(n) is int and 0<=n<=40,'Finite heartbeat budget')
            else:require(key in expected and n==expected[key],'Unexpected transport write')
        require(c.get('zone:receive:102',0)==self.gates+1 and c.get('zone:receive:104',0)==self.gates+1
            and c.get('zone:receive:67',0)==self.gates+1 and c.get('zone:receive:68',0)==self.gates+1,'Complete entry66/68/43/44 counts')
        require(c.get('zone:receive:103',0)==7*(self.gates+1)+count(RECALL),'Exactly seven67 per entry plus recalled67')
        for code in (0xa0,0x81,0x82,0x9f,0xa6,0x8d):require(c.get('zone:send:'+str(code),0)==0,'Forbidden action packet')
        require(c.get('zone:receive:163',0)==0,'No A3 execution result')
    def inspect(self,s):
        require(not self.report['errors'] and time.monotonic()<self.end,'Error/deadline: cleanup only')
        require(s['mode']=='standalone' and s['epoch']==self.epoch and s['retry']==self.retry and s['ready'] is True
            and s['phase']=='online' and s['connected'] is True and s['pending'] is None and s['world']['map']==self.current_map,'Owned ready context')
        w=s['world'];require(w['player']['name']=='1707120702' and w['player']['type']==0 and w['player']['level']==15
            and w['quests']=={'1':2,'2':2} and all(w[k] is True for k in FIELDS[-3:]),'Complete dedicated owner assets')
        require(not w['pickup_pending'] and not w['combat']['target'] and s['quest_action']==dict(operation=None,candidate=None)
            and not s['npc_session']['dialog'] and not s['npc_session']['pending'] and not s['npc_session'].get('uncertain'),'No combat/quest/NPC251')
        require(core.techniques(s)==self.first_techniques,'No technique change without A0')
        if self.stage not in ('scroll','recall'):
            if w['pets']!=self.reference['pets']:
                self.sync_events(s);a=deepcopy(self.reference);a['pets']=pet_ledger(self.reference_state,s,self.report['events']);assets(a,s)
                self.report.setdefault('passive_pet_updates',[]).append(dict(epoch=s['epoch'],from_id=self.reference_state['last_event_id'],to_id=s['last_event_id']))
                self.remember(s)
            assets(self.reference,s);self.audit(s)
        collision(s);return s
    def wait(self,predicate,timeout=20,*,cleanup=False):
        end=time.monotonic()+timeout
        while time.monotonic()<end:
            s=self.state()
            if not cleanup:
                require(not self.report['errors'] and time.monotonic()<self.end,'Browser error/deadline')
                require(s['retry']==self.retry and s['epoch'] in ({self.epoch,self.epoch+1} if self.cross_pending else {self.epoch}),'Unexpected recovery/epoch; no retry')
            if predicate(s):return s
            self.page.wait_for_timeout(100)
        raise AssertionError('Bounded wait expired; no resend')
    def entry(self,s,*,initial=False):
        require(self.entry_pending and s['epoch']==self.epoch,'Expected fresh entry')
        assets(self.reference,s,cross_entry=True);v=core.techniques(s)
        if initial:self.first_techniques=v
        else:require(v==self.first_techniques,'44 changed without execution')
        m=owner(s);require(m['cell']==m['target']==s['world']['player']['cell'] and m.get('position_valid') is True
            and not m.get('position_requires_resync') and 'request_id' not in m,'Fresh66 actual owner position')
        if initial:
            require((s['world']['map'] in ('059','017','003','057') if self.continuation else s['world']['map']=='023')
                and (self.continuation or m['cell']==[92,188]),'Expected initial map and original-mode saved cell')
            if self.continuation:
                require(v==[0]*10,'Continuation initial44 differs from frozen actual01')
                require(s.get('pet_revive_scroll_operation') is None and s['world'].get('pet_operation') is None,'No historical receipts in fresh gateway')
                require(set(s['world']['pets'])=={'1:'+str(i) for i in range(7)}
                and len(s['latest'])==1 and s['world']['inventory']['pocket']['2']['count']==8,'Continuation all-pocket/scroll8 preimage')
                self.current_map=s['world']['map']
        self.sync_events(s);ev=q.entry_events(s,self.report['events']);ev['actual44']=core.technique_entry(s,self.report['events'])
        rows=[e for e in self.report['events'] if e.get('epoch')==s['epoch'] and e['type']=='owner_pets' and e.get('opcode')==0x67]
        require(len(rows)==7 and rows[-1]['pets']==s['world']['pets'],'Seven actual complete67 entry rows')
        for p in s['world']['pets'].values():leaf.packet_row(p)
        self.report.setdefault('entries',[]).append(ev);self.remember(s);self.entry_pending=False;self.stage='peaceful'
        self.inspect(s);self.snapshot('entry_'+str(s['epoch']),s);self.view(s);self.shot('entry-'+str(s['epoch']))
    def operation(self,path):
        require(not self.continuation,'Historical operations cannot execute in continuation')
        before=self.inspect(self.state());self.stage='scroll' if path==SCROLL else 'recall';self.panel('pets-panel')
        if path==SCROLL:
            self.page.locator('#pet-revive-scroll-item').select_option('2');self.page.locator('#pet-revive-scroll-source').select_option('1')
            self.page.wait_for_function('()=>!document.getElementById("pet-revive-scroll-confirm").disabled')
            preview=self.page.locator('#pet-revive-scroll-preview').inner_text()
            require('数量 9 → 8' in preview and '满HP仍会消耗' in preview,'Visible one-scroll preview')
            selector='#pet-revive-scroll-confirm';key='pet_revive_scroll_operation'
        else:
            self.page.locator('#pet-recall-source').select_option('0');selector='#pet-recall-confirm';key='pet_operation'
        self.snapshot('before_'+self.stage,before);self.shot(self.stage+'-preview');self.click(selector,path,before)
        after=self.wait(lambda s:((s.get(key) if path==SCROLL else s['world'].get(key)) or {}).get('status') in ('confirmed','rejected','conflict','unconfirmed'))
        self.sync_events(after);body=next(r['body'] for r in self.report['requests'] if r['path']==path)
        receipt=operation_result(before,after,body,self.report['events'],path)
        label='revive' if path==SCROLL else 'recall';self.report[label]=dict(before=before,after=after,body=body,receipt=receipt)
        self.report[label+'_confirmed']=True;self.remember(after);self.stage='peaceful';self.inspect(after);self.snapshot(label+'_confirmed',after);self.shot(label+'-confirmed')
    def approach(self):
        while self.budget.counts.get(MOVE,0)<MAX_MOVES:
            s=self.inspect(self.state());n=npc(s,near=False,allow_missing=True)
            if n:
                try:npc(s)
                except AssertionError:pass
                else:return
            self.walk(n['cell'] if n else [119,108])
        raise AssertionError('Bounded NPC approach exhausted')
    def query(self):
        self.stage='synthesis_open'
        s=self.inspect(self.state());n=npc(s);self.panel('pet-synthesis-panel')
        self.page.locator('#pet-synthesis-list').select_option(n['key']);self.click('#pet-synthesis-open',OPEN,s)
        s=self.wait(lambda v:bool(v['pet_synthesis_service']['service']));self.inspect(s);service(s)
        for key,slot in (('main','0'),('sub','1')):self.page.locator('#pet-synthesis-'+key).select_option(slot)
        self.page.wait_for_function('()=>!document.getElementById("pet-synthesis-query").disabled')
        self.stage='synthesis_query'
        before=self.inspect(self.state());self.snapshot('before_query',before);self.click('#pet-synthesis-query',QUERY,before)
        body=next(r['body'] for r in self.report['requests'] if r['path']==QUERY)
        after=self.wait(lambda v:v['pet_synthesis_service']['result'] is not None,timeout=12);self.sync_events(after)
        result=query_result(after,body);self.inspect(after)
        ev=[e for e in rows_since(after,self.report['events'],before['last_event_id']) if e['type']=='pet_synthesis_service' and e.get('state',{}).get('result')==result['result']]
        require(ev,'Actual current C2 SSE');require(after['packet_counts'].get('zone:send:193',0)==1 and after['packet_counts'].get('zone:receive:194',0)==1,'Exactly one C1/C2')
        require(after['packet_counts'].get('zone:send:155',0)==1 and after['packet_counts'].get('zone:receive:156',0)==1,'Exactly one9B/9C')
        self.report['query']=dict(before=before,after=after,body=body,evidence=ev,**result);self.report['query_verified']=True
        self.snapshot('query_result',after);self.shot('query-result')
        if result['eligible']:
            self.stage='synthesis_preview_cancel'
            count=len(self.report['requests']);self.page.locator('#pet-synthesis-execute').click()
            self.page.wait_for_function('()=>!document.getElementById("pet-synthesis-confirm").disabled')
            preview=self.page.locator('#pet-synthesis-execution-preview').inner_text();require('2600 GP' in preview,'Actual UI2600 preview')
            self.shot('synthesis-preview');self.page.locator('#pet-synthesis-cancel-execution').click()
            self.page.wait_for_function('()=>document.getElementById("pet-synthesis-confirm").disabled&&!document.getElementById("pet-synthesis-execution-preview").textContent')
            cancelled=self.inspect(self.state());require(len(self.report['requests'])==count and cancelled['packet_counts'].get('zone:send:160',0)==0,'Cancel zero POST/A0')
            self.report.update(cancel_zero_POST=True,cancel_zero_A0=True);self.snapshot('preview_cancelled',cancelled);self.shot('preview-cancelled')
        else:self.report['partial_reason']=result['reason']
        self.stage='synthesis_close'
        self.click('#pet-synthesis-close',CLOSE,self.inspect(self.state()))
        closed=self.wait(lambda v:v['pet_synthesis_service']['service'] is None and v['pet_synthesis_service']['pending'] is None)
        self.inspect(closed);require(closed['pet_synthesis_service']['result'] is None,'Close clears C2')
    def recover(self):
        self.stage='production_resync'
        before=self.inspect(self.state());self.sync_events(before);self.snapshot('before_resync',before)
        previous=dict(epoch=self.attempt,complete=True,roles=['login','manager']+['zone']*before['transport']['zone_connections'])
        self.before=before;self.armed=RESYNC;self.recover_pending=True;count=len(self.report['requests'])
        result=self.page.evaluate('epoch=>worldPreview.live.post("/api/resync",{epoch})',self.epoch)
        require(self.armed is None and result==dict(resyncing=True,epoch=self.epoch),'Unknown owned resync')
        self.report['resync_started']=True
        s,auth=self.wait_auth(start_epoch=self.epoch+1,start_retry=self.retry+1,goal='online',origin_close=previous)
        require([r['path'] for r in self.report['requests'][count:]]==[RESYNC] and s['world']['map']=='057'
            and s['world']['player']['cell'] in saved_path(before),'New66 saved position and no POST replay')
        self.epoch=self.attempt=s['epoch'];self.retry=s['retry'];self.moves=self.gates=0;self.recover_pending=False;self.entry_pending=True
        self.entry(s);f=s['pet_synthesis_service']
        require(f['service'] is None and f['pending'] is None and f['result'] is None and f.get('candidate') is None and not f['uncertain'],'Old service/query/candidate isolated')
        for key,container in (('pet_revive_scroll_operation',s),('pet_operation',s['world'])):
            op=container.get(key)
            if self.continuation:require(op is None,'Fresh gateway cannot inherit historical operation receipt')
            else:
                original=self.report['revive' if key=='pet_revive_scroll_operation' else 'recall']['receipt']
                require(op is None or op==dict(original,prior_session=True),'Old receipt cannot be upgraded or rebound')
        require(s.get('pet_synthesis_operation') is None,'No synthesis execution')
        self.panel('pet-synthesis-panel');self.page.wait_for_function('()=>document.getElementById("pet-synthesis-main").value===""&&document.getElementById("pet-synthesis-sub").value===""&&document.getElementById("pet-synthesis-confirm").disabled')
        self.report['recovery']=dict(authentication=auth,prior_close=previous,no_old_POST_replay=True,full_assets_verified=True,old_query_isolated=True,
            owner_experience_save_verified=False,selected_sql_save_verified=False)
        self.report['recovery_verified']=True;self.snapshot('recovered',s);self.shot('query-recovered')
    def normal(self):
        self.stage='fresh_gateway_and_authentication'
        self.page.goto(ORIGIN+'/',wait_until='domcontentloaded')
        self.page.wait_for_function('()=>!!window.worldPreview&&!!window.gameplay&&!!window.characterSelectionUI&&!!window.petReviveScrollUI&&!!window.petSynthesisUI')
        s=self.state();self.fresh_gateway(s);self.snapshot('fresh_gateway',s);self.observe()
        self.report['raw_capture_boundary']=dict(before_epoch=s['epoch'],first_event_id=s['last_event_id'],gateway_pid=self.args.gateway_pid,
            source_commit=self.args.source_commit,source_digest=digest(self.source),root_archive_required=True)
        self.click('#character-login',LOGIN,s);s,auth=self.wait_auth(start_epoch=self.epoch,start_retry=self.retry,goal='selecting',timeout=45)
        self.epoch=self.attempt=s['epoch'];self.retry=s['retry'];self.snapshot('actual_roster',s)
        expected_post(SELECT,s,self.epoch,{},level=15);self.page.locator('#character-selection input[type="radio"][value="2"]').check()
        self.click('#character-selection button:has-text("进入游戏")',SELECT,s);self.entry(self.wait(lambda v:v['ready'],timeout=45),initial=True)
        if not self.continuation:self.operation(SCROLL);self.operation(RECALL)
        while self.current_map!='057':self.walk()
        self.approach();self.query();self.recover()
        self.stage='normal_owned_logout'
        before=self.inspect(self.state());self.sync_events(before);self.snapshot('before_normal_close',before)
        identity=dict(attempt=self.attempt,public=self.epoch,zones=before['transport']['zone_connections'],retry=self.retry);self.report['close_identity']=identity
        self.click('#live-disconnect',LOGOUT,before);final=self.wait(lambda v:v['phase']=='offline',cleanup=True)
        offline(final,self.epoch+1,attempt=self.attempt,zones=identity['zones'],retry=self.retry);self.owned=False;self.frozen()
        self.report.update(status='passed' if self.report['query']['eligible'] else 'partial',ended_offline=True,normal_close_verified=True,
            terminal_state=final,source_hashes_stable=True,protected_assets_verified=True,actual_A0_verified=False,raw_replay_verified=False,selected_sql_save_verified=False)
        self.report['raw_capture_boundary'].update(terminal_epoch=final['epoch'],last_event_id=final['last_event_id'],entry_epochs=[e['epoch'] for e in self.report['entries']])


def main(argv=None):
    argv=list(sys.argv[1:] if argv is None else argv);flags=[x.split('=',1)[0] for x in argv if x.startswith('--')]
    require(len(flags)==len(set(flags)),'Duplicate options refused');p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for n in ('print-source-digest','preflight-only','execute-core-revive-return-live','exclusive-root-lease','continue-after-t664-actual01'):p.add_argument('--'+n,action='store_true')
    names=('source-commit','source-digest','loaded-gateway-commit','offline-state','offline-state-sha256','root-lease','root-lease-sha256')
    for n in (*names,'output'):p.add_argument('--'+n)
    p.add_argument('--before-epoch',type=int,default=291);p.add_argument('--gateway-pid',type=int);p.add_argument('--max-seconds',type=int,default=1200);a=p.parse_args(argv)
    if a.print_source_digest:
        require(argv==['--print-source-digest'],'Digest cannot execute');print(digest(hashes()));return 0
    require(all(getattr(a,n.replace('-','_')) is not None for n in (*names,'gateway-pid')),'Complete root attestations required');source,reference=preflight(a)
    if a.preflight_only:
        require(not a.execute_core_revive_return_live,'Preflight cannot execute');print(json.dumps(dict(status='offline_preflight_passed',source_digest=digest(source))));return 0
    require(a.execute_core_revive_return_live and a.output,'Explicit execution and fresh output required')
    raw=ROOT/a.output;require(not any(x.is_symlink() for x in (raw,*raw.parents)),'No output symlinks')
    out=raw.resolve();require(out.parent==ROOT/'var' and out.name.startswith('t666-' if continuing(a) else 't664-') and not out.exists(),'Fresh mode-specific var/t664-* or var/t666-* output')
    out.mkdir(parents=True,exist_ok=False);run=Run(a,source,reference,out);run.save();run.execute()
    print(json.dumps({k:run.report.get(k) for k in ('status','partial_reason','ended_offline','root_action_required','error')}))
    return 0 if run.report['status'] in ('passed','partial') else 1


if __name__=='__main__':
    try:raise SystemExit(main())
    except Exception as e:print(json.dumps(dict(status='failed',stage='preflight',error=safe_error(e))));raise SystemExit(1)
