"""Closed807/808 full-asset/original-RX proof; no transport or authentication.

Replay ordinals are local indices, never captured skill_rx_seq. All inventory
and equipment durations are exact. No active-pet or vital tolerance.
"""
from copy import deepcopy
from collections import Counter
import counter_learning_assets as common
from live_owned_session import require, stable_assets
from counter_learning_assets import (clock, prefix, logical_rows, raw_equal, equal,
    natural, map_entry, inventory_entry, skill_list, skill_points,
    parse_quest_snapshot, parse_synthesis_techniques, matches_transfer_record,
    decode_update, npc_dialog)
from gameplay import inventory_delta
from shop import shop_catalog, gold_update
from shop_purchase import OrdinaryPurchase, purchase_quote
from shop_purchase_profile import ordinary_purchase_profile
from dye_item import DyeItemUse, character_color
from dye_profiles import ordinary_dye
from pet_lifecycle import PetLifecycle
from owner_pet_session import _rows
from npc300_guidance_flow import transition_proof, GATES
from test_pet_heal_live import writes as _business_writes

EXTRA = (__file__, 'tests/unit/test_dye807_assets.py',
         'tests/browser/counter_learning_assets.py', 'tests/browser/npc300_guidance_flow.py',
         'docs/tasks/T1371-dye807-shared-contract.md', 'docs/tasks/T1375-dye807-assets.md',
         'docs/evidence/t1360-learning01/report.json.gz',
         'docs/evidence/t1360-learning01/packets.ndjson',
         'tests/browser/test_pet_heal_live.py', 'docs/tasks/T1385-dye807-prepared-contract.md',
         'docs/tasks/T1385-dye807-assets-implementation.md',
         'docs/evidence/t1377-actual01/report.json.gz',
         'docs/evidence/t1377-actual01/packets.ndjson',
         'docs/evidence/t1377-actual01/root-failure-audit.json',
         'docs/tasks/T1396-dye808-shared-contract.md', 'docs/tasks/T1398-dye808-assets.md')
BUSINESS = {0x85, 0xbe, 0xfc}
COUNTED = {0x66,0x67,0x68,0x43,0x44,0x4a,0x46,0x75,0x85,0xbe,0xfc,0x9c,0xa7,0xb0}
PATHS = {'/api/move':24,'/api/npc/open':1,'/api/npc/select':1,
         '/api/shop/open':1,'/api/shop/buy':1,'/api/shop/close':1,
         '/api/inventory/use-dye':1,'/api/resync':1}
SEND = {'/api/move':0x72,'/api/npc/open':0xa6,'/api/npc/select':0xa6,
        '/api/shop/open':0x9b,'/api/shop/buy':0x9d,'/api/inventory/use-dye':0x84}


ITEM808_PATHS = {'/api/move':12,'/api/shop/open':1,'/api/shop/buy':1,'/api/shop/close':1,
                 '/api/inventory/use-dye':1,'/api/resync':1}

def _colors(item):
    require(type(item)is int and item in (807,808),'Only fixed ordinary807/808 allowed')
    return (8569,23017) if item==807 else (23017,22176)


PREPARED_PATHS = {'/api/inventory/use-dye':1,'/api/resync':1}
PREPARED_ITEM = dict(slot=13,item=807,count=1,option=0,option_level=0,duration=0,synergy=0,synergy_level=0)
HEARTBEAT = 'zone:send:None'


def command_writes(state):
    """Reuse the established exact-None exclusion, with strict numeric input."""
    counts=state['packet_counts'];require(type(counts)is dict,'Packet counters required')
    for key,value in counts.items():
        require(type(key)is str,'String packet counter key required')
        if key.startswith('zone:send:'):
            op=key[len('zone:send:'):]
            require(key==HEARTBEAT or op.isascii() and op.isdecimal() and str(int(op))==op and 0<=int(op)<=255,
                    'Unknown send-counter opcode shape')
            require(type(value)is int and 0<=value<=4294967295,'True nonnegative bounded send count required')
    return _business_writes(state)


def heartbeat_count(state,limit=21):
    command_writes(state)
    value=state['packet_counts'].get(HEARTBEAT,0)
    require(type(value)is int and 0<=value<=limit,'Finite empty-heartbeat count required')
    return value


def heartbeat_progress(before,after,*,limit=21,reset=False):
    """30s empty payload only; reset is supplied after completed-entry proof.

    21/11 and the one-boundary allowance are task budgets, not game rules.
    B0 public epoch changes do not reset this connection's cumulative count.
    """
    old,new=heartbeat_count(before,limit),heartbeat_count(after,limit)
    elapsed=clock(after['bridge_ms'])-clock(before['bridge_ms'])
    require(elapsed>=0,'Heartbeat observation clock regressed')
    require(type(reset)is bool,'Explicit heartbeat reset flag required')
    if not reset:require(old<=new<=old+int(elapsed//30000)+1,'Empty-heartbeat count regressed or exceeded interval budget')
    else:require(new<=int(elapsed//30000)+1,'New-connection heartbeat exceeded recovery interval')


def current(s):
    require(s['world']['map'] in ('057','111'), 'Only057/111 allowed')
    # Common structural/PetView checks, with the two intentionally different
    # route/service conditions validated against original state separately.
    probe=deepcopy(s);probe['world']['map']='057';probe['shop_session']['catalog']=None
    common.current(probe)
    require(equal(s['world']['player']['level'],20) and equal(s['world']['inventory']['equipment'],{}), 'Slot2 level20 empty equipment required')
    return s


def delta(before,after,key):
    return after['packet_counts'].get(key,0)-before['packet_counts'].get(key,0)


def interval(before,after,rows):
    current(before);current(after)
    require(equal(before['epoch'],after['epoch']) and equal(before['entry_generation'],after['entry_generation'])
            and equal(before['world']['player']['entity_id'],after['world']['player']['entity_id'])
            and clock(before['bridge_ms']) < clock(after['bridge_ms']), 'Same actual transaction entry required')
    return [r for r in prefix(after,rows) if r['received_ms']>before['bridge_ms']]


def update_pocket(pocket,b):
    slot,item=inventory_delta(b)
    if item is None:pocket.pop(str(slot),None)
    else:pocket[str(slot)]=item
    return slot


def receipt_result(before,after,body,rows,kind,*,item=807):
    old_color,new_color=_colors(item)
    raw=interval(before,after,rows)
    require(type(body) is dict and equal(body.get('epoch'),before['epoch']), 'True current request epoch required')
    packets=[bytes.fromhex(r['data']) for r in logical_rows(raw) if bytes.fromhex(r['data'])[0] in BUSINESS]
    pocket=deepcopy(before['world']['inventory']['pocket']); p=before['world']['player']
    if kind=='purchase':
        require(set(body)=={'epoch','request_id','npc_key','expected_resource','revision','slot','expected'}, 'Exact purchase body')
        c=before['shop_session']['catalog']; e=body['expected']
        require(c is not None and before['world']['map']=='111' and equal(c['resource'],66) and equal(c['mode'],0)
                and equal(c['tax_ratio'],100) and equal(body['expected_resource'],66)
                and equal(body['revision'],c['revision']) and body['npc_key']=='5:'+str(c['npc'])
                and type(body['slot']) is int and 0<=body['slot']<len(c['items']), 'Current NPC66 catalog identity required')
        n=before['world']['entities'].get(body['npc_key'])
        require(n is not None and equal(n['kind'],5) and equal(n['resource'],66) and equal(n['id'],c['npc']), 'Current merchant required')
        row=c['items'][body['slot']]; profile=ordinary_purchase_profile(item)
        require(profile is not None and equal(row['kind'],2) and equal(row['resource'],item)
                and type(row['base_price']) is int and 0<row['base_price']<=500, 'Approved dye/positive quote<=500 required')
        quote=purchase_quote(profile,1,row['base_price'],p['gold'])
        expected=dict(kind=2,resource=item,base_price=row['base_price'],tax_ratio=100,quantity=1,total=quote['total_price'],profile_id=profile['profile_id'])
        require(equal(e,expected) and not any(v['item']==item for v in pocket.values()), 'Exact single dye quote and absent source required')
        catalogs=[shop_catalog(bytes.fromhex(r['data'])) for r in prefix(before,rows) if bytes.fromhex(r['data'])[0]==0x9c]
        require(len(catalogs)==1 and all(equal(c[k],catalogs[0][k]) for k in catalogs[0]), 'One full current raw9C required')
        require([b[0] for b in packets]==[0x85,0xbe], 'Exact purchase85 thenBE required')
        model=OrdinaryPurchase(body['request_id'],pocket,p['gold'],0,profile=profile,quantity=1,unit_price=row['base_price'])
        slot=update_pocket(pocket,packets[0]);require(slot==next(i for i in range(80) if str(i)not in before['world']['inventory']['pocket']), 'Actual first empty slot required')
        model.observe_inventory(pocket,slot,1);model.observe_gold(gold_update(packets[1]),2)
        wanted=dict(model.public(),epoch=before['epoch'],npc_key=body['npc_key'],npc_resource=66,catalog_revision=c['revision'],catalog_slot=body['slot'])
        actual=after['world']['shop_operation']; opcode=0x9d
        require(equal(after['world']['player']['gold'],p['gold']-quote['total_price']), 'Actual exact purchase debit required')
    else:
        require(set(body)=={'epoch','request_id','source_slot','expected','expected_color'} and type(body['source_slot']) is int, 'Exact dye body')
        record=pocket.get(str(body['source_slot']));profile=ordinary_dye(record,body['source_slot'])
        require(profile is not None and equal(record['item'],item) and equal(body['expected'],record)
                and equal(body['expected_color'],p['color']) and equal(p['color'],old_color), 'Exact current ordinary dye/old color required')
        require(sorted(b[0] for b in packets)==[0x85,0xfc], 'Exactly one actualFC and source85 required')
        model=DyeItemUse(body['request_id'],body['source_slot'],record,color_before=p['color'])
        for b in packets:
            if b[0]==0x85:
                require(b==bytes((0x85,body['source_slot'],0)), 'Exact source85 removal required')
                model.observe(pocket,update_pocket(pocket,b))
            else:model.observe_color(pocket,**character_color(b))
        wanted=model.public();actual=after['world']['inventory_operation'];opcode=0x84
        require(equal(after['world']['player']['gold'],p['gold']) and equal(after['world']['player']['color'],new_color), 'Actual fixed color and unchanged gold required')
    require(wanted['status']=='confirmed' and equal(actual,wanted), 'Real model/public confirmed receipt differs')
    require(equal(pocket,after['world']['inventory']['pocket']), 'Full pocket after real deltas differs')
    for op in BUSINESS:
        require(equal(delta(before,after,'zone:receive:'+str(op)),sum(b[0]==op for b in packets)), 'Business RX count mismatch')
    heartbeat_progress(before,after,limit=11 if item==808 else 21)
    before_w=command_writes(before);after_w=command_writes(after)
    before_w['zone:send:'+str(opcode)]=before_w.get('zone:send:'+str(opcode),0)+1
    require(equal(before_w,after_w), 'Exactly one transaction write required')
    return dict(before=deepcopy(before),after=deepcopy(after),body=deepcopy(body),receipt=deepcopy(actual),raw=deepcopy(raw))


def purchase_proof(before,after,body,rows,*,item=807):return receipt_result(before,after,body,rows,'purchase',item=item)
def dye_proof(before,after,body,rows,*,item=807):return receipt_result(before,after,body,rows,'dye',item=item)


def entry_proof(s,rows,moves=()):
    current(s); selected=logical_rows(prefix(s,rows));packets=[bytes.fromhex(r['data']) for r in selected]
    def one(op):
        found=[b for b in packets if b[0]==op];require(len(found)==1,'One complete entry '+hex(op));return found[0]
    original=map_entry(one(0x66),0);w=s['world'];role=deepcopy(original['player'])
    role.update(hp=role['stats'][10],max_hp=role['stats'][12])
    if 'mp'in w['player']:role['mp']=role['stats'][11]
    require(original['map']==w['map'], 'Actual66 map differs')
    inv=inventory_entry(one(0x68)); roster=[b[1:].hex() for b in packets if b[0]==0x67]
    require(len(roster)==6 and sorted(roster)==sorted(p['record_hex'] for p in w['pets'].values()), 'Six full raw67 required')
    life=PetLifecycle(s['epoch'])
    for seq,b in enumerate((b for b in packets if b[0]==0x67),1):life.apply(b,s['epoch'],seq)
    require(equal(_rows(life.snapshot()['records']),w['pets']) and equal(life.snapshot()['revision'],w['pet_roster_revision']), 'Actual new67 lifecycle/generation differs')
    require(equal(parse_quest_snapshot(one(0x43)),w['quests']) and equal(skill_list(one(0x4a)),w['skills'])
            and equal(skill_points(one(0x46)),w['skill_points']), 'Complete quests/skills/SP changed')
    catalog=s['shop_session']['catalog']
    if catalog is not None:
        raw_catalog=shop_catalog(one(0x9c))
        require(w['map']=='111' and equal(catalog.get('resource'),66)
                and all(equal(catalog.get(k),v) for k,v in raw_catalog.items()), 'Full current raw9C catalog projection differs')
    b44=one(0x44)
    require(equal(parse_synthesis_techniques(b44),w['synthesis_techniques'])
            and equal(w['initial_sections']['0x44'],dict(bytes=len(b44)-1,payload_hex=b44[1:].hex())), 'Complete synthesis44 differs')
    motion=None;index=0;seen=False
    for b in packets:
        op=b[0]
        require(op in common.ENTRY|common.VISIBILITY|{0xbd,0x75,0xa7,0x9c,0xb0}|BUSINESS, 'Unexpected asset/owner RX')
        if op==0x66:seen=True
        elif op==0xbd:require(seen,'BD before66');natural(role,b)
        elif op==0x75:
            motion=decode_update(b)
            require(seen and motion is not None and index<len(moves) and equal(motion['target'],moves[index]), 'Actual75/current move mismatch');index+=1
        elif op==0x85:update_pocket(inv['pocket'],b)
        elif op==0xbe:role['gold']=gold_update(b)
        elif op==0xfc:role['color']=character_color(b)['color']
    require(index==len(moves),'Missing actual75')
    require(equal(inv,w['inventory']) and equal(role,w['player']), 'Full68/85 and66/BD/BE/FC replay differs')
    m=s['latest'][0];expected=motion or dict(slot=0,cell=role['cell'],target=role['cell'],deadline=original['clock']['server_tick'])
    require(all(equal(m[k],expected[k])for k in ('slot','cell','target','deadline')) and equal(m['budget'],role['budget']), 'Latest must equal actual66/75, no invented arrival/budget')
    return dict(epoch=s['epoch'],raw_count=len(prefix(s,rows)),player66=original['player'],roster=roster,inventory68=inventory_entry(one(0x68)))


class Dye807Assets:
    def __init__(self,fresh,rows,*,prepared=False,item=807):
        old_color,self.new_color=_colors(item)
        require(type(prepared)is bool,'Explicit boolean prepared mode required')
        require(not prepared or item==807,'Prepared is fixed807 only')
        self.prepared=prepared;self.item=item;self.short=prepared or item==808
        current(fresh);w=fresh['world'];p=w['player']
        require(w['map']==('111' if self.short else '057') and equal(p['color'],old_color) and equal(p['gold'],7982724 if self.short else 7982824) and equal(w['skill_points'],8)
                and sum(equal(r,dict(skill=3,level=0,allocated_sp=0)) for r in w['skills'])==1
                and len(w['inventory']['pocket'])<80, 'Frozen fresh slot2 qualification')
        items=[r for r in w['inventory']['pocket'].values()if r['item']==item]
        require(equal(items,[PREPARED_ITEM] if prepared else []),'Frozen ordinary dye source qualification')
        if self.short:
            require(equal(command_writes(fresh),{'zone:send:100':1,'zone:send:105':1}), 'Prepared fresh entry has no business writes')
        self.initial=deepcopy(fresh);self.previous=deepcopy(fresh);self.purchase=None;self.dye=None
        self.entries={fresh['epoch']:deepcopy(fresh)};self.prefixes={};self.requests=[];self.handoff_b1=0;self.auth=()
        self.observe(fresh,rows)
        # Constructor validates assets; the first caller observation freezes
        # the root-owned authentication log (or explicit empty offline prefix).
        self.auth=None

    def observe(self,state,rows,requests=()):
        current(state);a=self.initial;old=self.previous;w=state['world'];e=state['epoch'];entries=deepcopy(self.entries);handoff_b1=self.handoff_b1
        require(clock(a['bridge_ms'])<=clock(old['bridge_ms'])<=clock(state['bridge_ms'])<=clock(a['bridge_ms'])+(300000 if self.short else 600000),'Finite prepared300/full600-second monotonic window')
        require(raw_equal(list(requests)[:len(self.requests)],self.requests),'Owned request prefix changed')
        auth=self.auth
        if auth is None:
            auth=[]
            if requests and requests[0]['path']=='/api/login':
                require(raw_equal(state,a) and len(requests)==2,'Authentication log only at initial fresh observation')
                login,select=requests
                require(set(login)==set(select)=={'path','body','http_status'}
                        and login['path']=='/api/login' and equal(login['body'],{'select_character':True})
                        and select['path']=='/api/characters/select' and equal(login['http_status'],200) and equal(select['http_status'],200), 'Exact root authentication log prefix')
                b=select['body']
                require(set(b)=={'epoch','selection_id','slot','name'} and type(b['epoch'])is int and b['epoch']>0
                        and type(b['selection_id'])is int and b['selection_id']>0 and equal(b['slot'],2) and b['name']=='1707120702', 'Exact root slot2 selection log')
                auth=deepcopy(list(requests))
        require(raw_equal(list(requests)[:len(auth)],list(auth)), 'Frozen root authentication log changed')
        limits=PREPARED_PATHS if self.prepared else ITEM808_PATHS if self.item==808 else PATHS
        require(not self.prepared or self.purchase is None,'Prepared mode cannot fabricate purchase proof')
        if self.prepared:
            require(w['map']=='111' and state['shop_session']['catalog'] is None and state['npc_session']['dialog'] is None,'Prepared mode has no route or open service')
        if self.item==808:
            require(w['map']=='111' and state['npc_session']['dialog'] is None,'808 has no NPC or transition')
            business=[r['path'] for r in requests[len(auth):] if r['path']!='/api/move']
            order=['/api/shop/open','/api/shop/buy','/api/shop/close','/api/inventory/use-dye','/api/resync']
            require(business==order[:len(business)],'808 exact purchase/close/dye/recovery order')
            opened=False
            for r in requests[len(auth):]:
                opened|=r['path']=='/api/shop/open'
                require(not opened or r['path']!='/api/move','808 approach precedes service')
        bypath={k:[] for k in PATHS};moves={}
        for r in requests[len(auth):]:
            path=r['path'];body=r['body'];require(path in limits,'Unexpected business path');bypath[path].append(body)
            require(type(body.get('epoch'))is int and body['epoch'] in set(self.entries)|{e},'Unowned request epoch')
            if path=='/api/move':
                ent=self.entries.get(body['epoch'],state);actors=body.get('actors')
                require(set(body)=={'epoch','actors'} and type(actors)is list and len(actors)==1 and set(actors[0])=={'slot','generation','target'}
                        and equal(actors[0]['slot'],0) and equal(actors[0]['generation'],ent['latest'][0]['generation']), 'Only mapped current owner move')
                moves.setdefault(body['epoch'],[]).append(actors[0]['target'])
        require(all(len(v)<=limits.get(k,0) for k,v in bypath.items()) and all(len(v)<=12 for v in moves.values()),'Finite action/24 total and12 per-map budgets')
        for proof,fn,path in ((self.purchase,purchase_proof,'/api/shop/buy'),(self.dye,dye_proof,'/api/inventory/use-dye')):
            if proof is not None:
                require(raw_equal(proof,fn(proof['before'],proof['after'],proof['body'],rows,item=self.item)), 'Stored proof changed')
                require(equal(bypath[path],[proof['body']]),'Unique actual request must match proof')
        if self.dye and self.prepared:
            require(equal(self.dye['body']['source_slot'],13) and equal(self.dye['body']['expected'],a['world']['inventory']['pocket']['13']), 'Prepared dye must consume original fixed13 source')
        elif self.dye:
            require(self.purchase is not None and self.purchase['after']['bridge_ms']<=self.dye['before']['bridge_ms']
                    and equal(self.dye['body']['source_slot'],self.purchase['receipt']['slot'])
                    and equal(self.dye['body']['expected'],self.purchase['after']['world']['inventory']['pocket'][str(self.purchase['receipt']['slot'])]), 'Dye must consume this actual purchase')
        observed=prefix(state,rows)
        if self.item==808:require(not any(r['data'][:2]in ('a7','b0') for r in observed),'808 forbids unsolicited NPC/gate evidence')
        for epoch,known in self.prefixes.items():
            present=prefix(dict(epoch=epoch,bridge_ms=state['bridge_ms']),rows)
            require(raw_equal(present[:len(known)],known),'Original observed RX prefix changed')
        proof=entry_proof(state,rows,moves.get(e,()))
        if e==old['epoch']:
            require(equal(state['entry_generation'],old['entry_generation']) and equal(state['latest'][0]['generation'],old['latest'][0]['generation'])
                    and equal(w['player']['entity_id'],old['world']['player']['entity_id']), 'Same-entry identity/generation changed')
            require(equal(w['pets'],old['world']['pets']), 'Same-entry complete pet projection/raw changed')
        else:
            require(e==old['epoch']+1 and state['entry_generation']>old['entry_generation'],'Only immediate next complete entry')
            first=next(r for r in observed if bytes.fromhex(r['data'])[0]==0x66)
            tail=[r for r in prefix(dict(epoch=old['epoch'],bridge_ms=state['bridge_ms']),rows) if r['received_ms']>old['bridge_ms']]
            role=deepcopy(old['world']['player']);gate=old['world']['map']=='057' and w['map']=='111'
            for r in tail:
                require(r['received_ms']<first['received_ms'],'Late retired-entry packet')
                b=bytes.fromhex(r['data'])
                if b[0]==0xbd:natural(role,b)
                else:require(b[0]in common.VISIBILITY|({0xb0}if gate else set()),'Unexpected old-entry tail')
            newrole=deepcopy(proof['player66']);expected={k:v for k,v in role.items()if k not in ('hp','max_hp','mp')}
            expected['entity_id']=newrole['entity_id'];expected['cell']=newrole['cell'] if gate else old['latest'][0]['target']
            require(equal(expected,newrole),'New66 differs from last original owner including BD tail')
            if gate:
                require(self.purchase is None and self.dye is None and not bypath['/api/resync'], 'Only pre-business283 transfer')
                require(len([r for r in tail if r['data']=='b0'])==1,'One exact outgoingB0 required')
                bodies=bypath['/api/npc/select'];d=old['npc_session']['dialog']
                require(len(bodies)==1 and d is not None,'Current283 menu and unique choice required')
                b=bodies[0];n=old['world']['entities'].get(b.get('npc_key'))
                require(n is not None and equal(n['resource'],283) and equal(b.get('expected_resource'),283) and equal(b.get('choice'),2)
                        and equal(b.get('epoch'),old['epoch']) and equal(b.get('revision'),d['revision']) and equal(d['resource'],283)
                        and sum(equal(o['id'],2)for o in d['options'])==1,'Current283 choice2 identity differs')
                dialogs=[npc_dialog(bytes.fromhex(r['data'])) for r in prefix(old,rows)if r['data'].startswith('a7')]
                require(len(dialogs)==1 and all(equal(d[k],dialogs[0][k]) for k in ('npc','text','text_encoding_valid','options')), 'Full current rawA7 required')
                handoff_b1=transition_proof(old,state,GATES['057'][3])['b1']
            else:
                require(old['world']['map']==w['map']=='111' and self.dye is not None and len(bypath['/api/resync'])==1
                        and equal(bypath['/api/resync'][0],dict(epoch=old['epoch'])) and len(self.entries)==(1 if self.short else 2),'One completed recovery only')
            entries[e]=deepcopy(state)
        expected=stable_assets(a['world']);actual=stable_assets(w)
        expected['map']=w['map'];expected['player']['color']=self.new_color if self.dye else a['world']['player']['color']
        if self.prepared and self.dye:expected['inventory']['pocket'].pop('13')
        if self.purchase:
            expected['player']['gold']=self.purchase['after']['world']['player']['gold']
            if not self.dye:
                slot=str(self.purchase['receipt']['slot']);expected['inventory']['pocket'][slot]=deepcopy(self.purchase['after']['world']['inventory']['pocket'][slot])
        expected['player']['stats'][10]=actual['player']['stats'][10];expected['player']['hp']=actual['player']['hp']
        require(equal(expected,actual),'Full non-target assets changed; all durations strict')
        require(equal(w['player']['budget'],a['world']['player']['budget']),'No unsupported owner budget change')
        wire=[]
        for key,p in a['world']['pets'].items():
            q=w['pets'][key]
            require(equal(p,q) if e==a['epoch'] else matches_transfer_record(p['record_hex'],q['record_hex']),'Pocket raw/generation mismatch')
            if p['record_hex']!=q['record_hex']:wire.append(dict(key=key,before=p['record_hex'],after=q['record_hex'],offsets=[i for i,(x,y)in enumerate(zip(bytes.fromhex(p['record_hex']),bytes.fromhex(q['record_hex'])))if x!=y]))
        for retired in list(entries)[:-1]:
            next_epoch=retired+1
            first66=next(r for r in prefix(dict(epoch=next_epoch,bridge_ms=state['bridge_ms']),rows)if r['data'].startswith('66'))
            require(all(r['received_ms']<first66['received_ms'] for r in prefix(dict(epoch=retired,bridge_ms=state['bridge_ms']),rows)), 'Late retired-entry RX after current66')
        recovered=len(entries)==(2 if self.short else 3)
        heartbeat_progress(old,state,limit=11 if self.short else 21,reset=recovered and e!=old['epoch'])
        active_epochs=[e] if recovered else list(entries)
        logical=[]
        for ep in active_epochs:logical+=logical_rows(prefix(dict(epoch=ep,bridge_ms=state['bridge_ms']),rows))
        counts=Counter(bytes.fromhex(r['data'])[0]for r in logical)
        require(all(equal(state['packet_counts'].get('zone:receive:'+str(op),0),counts[op])for op in COUNTED),'Raw/count mismatch')
        business=[r for r in rows if r['epoch']in entries and r['received_ms']<=state['bridge_ms'] and bytes.fromhex(r['data'])[0]in BUSINESS]
        allowed=[r for p in (self.purchase,self.dye) if p for r in p['raw'] if bytes.fromhex(r['data'])[0]in BUSINESS]
        require(raw_equal(business,allowed),'Unproved economic/color RX outside frozen receipts')
        source=a['packet_counts'] if not recovered else {'zone:send:100':1,'zone:send:105':1}
        writes=command_writes({'packet_counts':source})
        if not recovered:
            if len(entries)==2:
                writes['zone:send:105']=writes.get('zone:send:105',0)+1
                if handoff_b1:writes['zone:send:100']=writes.get('zone:send:100',0)+1
            for path,bs in bypath.items():
                if path in SEND and bs:writes['zone:send:'+str(SEND[path])]=writes.get('zone:send:'+str(SEND[path]),0)+len(bs)
        require(equal(writes,command_writes(state)),'Unexpected send/retry or missing mapped write')
        for p,key in ((self.purchase,'shop_operation'),(self.dye,'inventory_operation')):
            op=w.get(key)
            if p:
                want=deepcopy(p['receipt'])
                if e!=p['after']['epoch']:want['prior_session']=True
                require(equal(op,want) or key=='inventory_operation' and e!=p['after']['epoch'] and op is None,'Completed receipt changed/filled by recovery')
        self.entries=entries;self.handoff_b1=handoff_b1;self.previous=deepcopy(state)
        self.prefixes={ep:deepcopy(prefix(dict(epoch=ep,bridge_ms=state['bridge_ms']),rows)) for ep in entries}
        self.requests=deepcopy(list(requests));self.auth=deepcopy(auth)
        return dict(proof,pet_wire_changes=wire,purchase_confirmed=self.purchase is not None,dye_confirmed=self.dye is not None)
