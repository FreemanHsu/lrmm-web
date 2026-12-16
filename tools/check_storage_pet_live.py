"""T531 root-only normal Chrome pet5 -> store0 -> pet5. Offline unless --execute.
One login/slot2, three explicit directories, one detail, two unique pet intents.
Unknown/non-time raw differences stop; no retry, compensation, movement, SQL or credentials.
"""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys
import time
import uuid
from urllib.parse import urlsplit

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import check_storage_gold_live as gold
sys.path.pop(0)
stack,storage=gold.stack,gold.storage
base,entry,selection,helper,first=gold.base,gold.entry,gold.selection,gold.helper,gold.first
require,copy,digest,safe_error,ORIGIN=gold.require,gold.copy,gold.digest,gold.safe_error,gold.ORIGIN
LOGIN,SELECT,LOGOUT,OPEN,CLOSE=gold.LOGIN,gold.SELECT,gold.LOGOUT,gold.OPEN,gold.CLOSE
PET,DETAIL='/api/storage/pet','/api/storage/pet_detail'
POSTS=(LOGIN,SELECT,OPEN,PET,DETAIL,CLOSE,LOGOUT)
OWN=('tools/check_storage_pet_live.py','tests/unit/test_storage_pet_live.py','docs/tasks/T527-storage-pet-live.md','docs/tasks/T531-storage-pet-live-followup.md')
PRIOR='docs/evidence/t527-root-recovery-observation-02.json'
PROOF='docs/evidence/t527-root-partial-verification.json'
FAILED='docs/evidence/t527-pet-live-01/report.json'
PINNED={PRIOR:'5509502f702ebd2150b24dc6991789ead4a5d30820e2c19829971a97a6ef6bcd',
 PROOF:'519a9650bfa40a7782dfce435ec970ac58350de929de7107b44cd14d59a9b2f2',
 FAILED:'74ee62586f4001f284a82229076b29e64365af192da759ee56972349b0d03d5c'}
USED_IDS={'4aa8ab78-7882-40a7-a09c-1713c429c241','5cbc2aef-8682-46ce-8eac-2e8b29c8d332'}
CAPABILITIES={k:dict(v,pet_transfer=True,pet_ids=[208,278,327,341]) for k,v in gold.CAPABILITIES.items()}
# Historical snapshots have two keepers. Accept the complete four-town
# projection as a second exact version, without changing the NPC84 target.
FRONTIER_CAPABILITIES={**CAPABILITIES, '86':dict(CAPABILITIES['84'],map='060'),
                       '88':dict(CAPABILITIES['84'],map='067')}
# Phase 8 adds a single glove to all four keepers together. No mixed versions.
PHASE8_CAPABILITIES={k:dict(v,item_ids=[5904,5917,8115]) for k,v in FRONTIER_CAPABILITIES.items()}
PHASE8H_CAPABILITIES={k:dict(v,pet_ids=[197,208,278,327,341]) for k,v in PHASE8_CAPABILITIES.items()}
STATIC=gold.STATIC
OTHER_KEYS=gold.RECEIPT_KEYS
RECEIPT_KEYS=(*OTHER_KEYS,'storage_pet_operation','storage_pet_operations')
OBSERVE=gold.OBSERVE.replace("'storage_gold_operation'", "'storage_gold_operation','storage_pet_operation'")
flow,lobby=storage.flow,gold.lobby
ORDER=(LOGIN,SELECT,OPEN,PET,OPEN,DETAIL,PET,OPEN,CLOSE)


def hashes():
    result=gold.hashes()
    for name in (*OWN,*PINNED):result[name]=hashlib.sha256(base.read_regular(ROOT/name)).hexdigest()
    require(all(result[n]==sha for n,sha in PINNED.items()),'Pinned T527 evidence changed')
    return result


def unchanged(source,head):
    require(hashes()==source and selection.commit()==head,'Frozen sources changed')


def prior():
    for n,sha in PINNED.items():require(hashlib.sha256(base.read_regular(ROOT/n)).hexdigest()==sha,'Pinned T527 changed')
    r=json.loads(base.read_regular(ROOT/PRIOR));p=json.loads(base.read_regular(ROOT/PROOF));t=r['terminal_state']
    failed=json.loads(base.read_regular(ROOT/FAILED))
    require(r['status']=='current_assets_observed' and all(r[k] is True for k in ('actual_game_server','normal_close_verified',
        'complete_raw_pets_restored','empty_warehouse_observed','old_conflict_unchanged','no_economic_replay'))
        and p['status']=='partial_deposit_and_recovery_observed_not_roundtrip_accepted'
        and p['current_recovery_observation_sha256']==PINNED[PRIOR]
        and r['failed_report_sha256']==p['failed_report_sha256']==PINNED[FAILED]
        and failed['status']=='failed' and failed['actual_game_server'] is True and failed['synthetic_events'] is False,
        'Verified real T527 recovery required; original run remains failed')
    require(helper.is_offline(t) and t['epoch']==137 and t['retry']==1 and t['world'] is None
        and t['transport']['zone_connections']==0 and t['transport']['last_close']==dict(epoch=136,complete=True,roles=['login','manager','zone']),
        'Historical offline137/close136 required')
    current=r['before_normal_close']
    require(current['epoch']==136 and current['retry']==1 and current['ready'] is True and current['phase']=='online'
        and current['storage_session']['state']['complete'] is True and current['storage_session']['state']['catalog']==catalog(),
        'Latest recovered full game preimage required')
    v=dict({k:copy(current['world'][k]) for k in base.FIELDS},epoch=current['epoch'])
    require(v['player']['gold']==9100 and v['player']['cell']==[75,91] and len(v['pets'])==6,'Latest game assets differ')
    target(v['pets']['1:5'],1,5)
    return v


def catalog(pets=None):
    return dict(unowned=0,pet_capacity=60,pets=pets or {},item_capacity=60,items={},stored_gold=4199999900)


def target(row,container,slot):
    raw=row.get('record_hex');require(type(raw) is str and re.fullmatch('[0-9a-f]{240}',raw),'Complete raw120 required')
    b=bytes.fromhex(raw)
    require(b[:2]==bytes((container,slot)) and row.get('storage')==container and row.get('slot')==slot
        and row.get('resource')==278 and row.get('level')==35 and row.get('variant')==1
        and row.get('equipment_slots')==0 and row.get('equipment_items')==[0,0,0]
        and row.get('equipment_durations')==[0,0,0] and row.get('raw_hash')==hashlib.sha256(b).hexdigest(),'Only original ordinary pet5 resource278 allowed')
    return raw


def public(state,epoch,actor=None):
    # Old storage.public hardcodes six pets, while the intentional deposit has five.
    require(entry.owner(state,epoch)==1 and state.get('connected') is True and state.get('ready') is True
        and state.get('phase')=='online' and state.get('character_selection') is None,'Complete owned entry required')
    w=state['world'];p=w['player'];base.stats(p)
    require(p.get('name')=='1707120702' and type(p.get('type')) is int and p['type']==0 and p.get('level')==6
        and p.get('free_points')==24 and (actor is None or p.get('entity_id')==actor)
        and w.get('map')==state.get('map')=='057' and all(w.get(k) is True for k in base.FIELDS[-3:])
        and storage.reward.walk.healthy(dict(player=p)) and not w.get('pickup_pending') and w.get('combat',{}).get('target') is None,'Dedicated complete healthy slot2 required')
    storage.reward._inventory(w['inventory']);storage.reward._pets(w['pets']);storage.reward._quests(w['quests'])
    require(p['gold']==9100 and p['cell']==[75,91] and p.get('effects')==[] and p['stats'][10]==22
        and 0<=p['stats'][11]<=p['stats'][13] and w['skills']==[dict(skill=1,level=1,allocated_sp=4)] and w['skill_points']==1
        and len(w['inventory']['pocket'])==12 and w['inventory']['pocket']['2']==stack.ordinary(2,10)
        and storage.ordinary(w['inventory']['pocket'].get('3'),3) and not w['inventory']['equipment']
        and set(w['pets']) in ({'1:'+str(i) for i in range(6)},{'1:'+str(i) for i in range(5)})
        and all(r['storage']==1 for r in w['pets'].values()),'Dedicated assets or fixed position changed')
    if '1:5' in w['pets']:target(w['pets']['1:5'],1,5)
    return dict({k:copy(w[k]) for k in base.FIELDS},epoch=epoch)


def record_bytes(raw):
    require(type(raw) is str and re.fullmatch('[0-9a-f]{240}',raw),'Strict original raw120 required')
    value=bytes.fromhex(raw)
    require((value[0]==1 and value[1]<20) or (value[0]==2 and value[1]<60),'Valid pet record address required')
    return value


def record_comparison(original,actual,*,destination):
    # Independent T530 acceptance: callers bind the destination; only96..99 may vary.
    a,b=record_bytes(original),record_bytes(actual)
    require(type(destination) is tuple and len(destination)==2 and all(type(v) is int for v in destination)
        and tuple(b[:2])==destination,'Strict actual destination address required')
    differences=[i for i in range(120) if a[i]!=b[i]]
    require(all(i<2 or 96<=i<100 for i in differences),'Non-time raw pet fields changed')
    return dict(original_record_hex=original,actual_record_hex=actual,differing_offsets=differences,
        address_offsets=[i for i in differences if i<2],packet_time_offsets=[i for i in differences if 96<=i<100],
        excluded_packet_time_range=[96,100],full120_equal=original==actual)


def pet_continuity(before,after):
    comparison=record_comparison(before['record_hex'],after['record_hex'],destination=(before['storage'],before['slot']))
    a,b=copy(before),copy(after)
    for row in (a,b):
        raw=record_bytes(row['record_hex']);sha=hashlib.sha256(raw).hexdigest()
        require(row['raw_hash']==sha and (row['storage'],row['slot'])==tuple(raw[:2]),'Pet raw/hash/address projection differs')
        if 'origin' in row:
            require(digest(row['origin'])==digest(dict(record_hex=row['record_hex'],raw_hash=sha,storage=row['storage'],slot=row['slot'])),
                'Pet origin must retain its actual complete raw')
        growth={k:str(int.from_bytes(raw[o:o+8],'little')) for k,o in
            (('experience',37),('base_experience',45),('next_experience',53))}
        if not any(k in row for k in growth):row.update(growth)
        require(all(row.get(k)==v for k,v in growth.items()),'Pet growth fields differ from actual120B')
        for key in ('generation','projection_revision','provenance','origin','record_hex','raw_hash'):row.pop(key,None)
    require(digest(a)==digest(b),'Target/historical pet business fields changed')
    return comparison


def stable(before,after,*,pet=False,historical=False):
    a,b=copy(before),copy(after);comparisons={}
    if historical:
        require(a['pets'].keys()==b['pets'].keys(),'Historical pet ownership changed')
        for key in a['pets']:comparisons[key]=pet_continuity(a['pets'][key],b['pets'][key])
        # Business and raw continuity were checked above, including all non-time bytes.
        a['pets']=b['pets']={}
        for v in (a,b):v['player'].pop('entity_id',None)
    for v in (a,b):
        v.pop('epoch',None);v['player']['stats'][11]=0
        if pet:v['pets'].pop('1:5',None)
    require(digest(a)==digest(b),'Non-target complete assets changed')
    return comparisons


def npc_target(state,near=False):
    caps=state.get('storage_capabilities')
    require(caps in (CAPABILITIES,FRONTIER_CAPABILITIES) or
            any(caps==v and digest(caps)==digest(v) for v in (PHASE8_CAPABILITIES,PHASE8H_CAPABILITIES)),
            'Exact ordinary pet capability required')
    s=copy(state);s['storage_capabilities']=gold.CAPABILITIES
    return gold.npc_target(s,near)


def endpoints(state,npc,stored=False,detail=False):
    f=flow(state,npc,details=True);s=f['state'];c=s['catalog'];pets=c['pets']
    require(c==catalog(pets) and set(pets)==({'0'} if stored else set()) and s['item_details']=={}
        and set(s.get('pet_details',{}))==({'0'} if detail else set()),'Exact current warehouse endpoints required')
    require(('1:5' not in state['world']['pets'])==stored,'Actual owner endpoint differs')
    if stored:
        p=pets['0'];require(p['slot']==0 and p['resource']==278 and p['level']==35 and p['variant']==1,'Actual directory pet0 differs')
    if detail:target(s['pet_details']['0'],2,0)
    return f


class Budget:
    def __init__(self):
        self.used=set();self.counts={};self.ids=set();self.index=0;self.completed=[];self.poisoned=False
    def claim(self,path,body=None):
        body=body or {};require('close' not in self.used,'Close already attempted')
        if path in (LOGOUT,entry.CANCEL):
            require(LOGIN in self.used,'Only owned cleanup allowed');self.used.add('close');self.counts['close']=1;return
        require(not self.poisoned and self.index<len(ORDER) and path==ORDER[self.index],'Only next bounded action allowed')
        if self.index>=4:require('deposit' in self.completed,'Verified deposit required')
        if self.index>=7:require('withdraw' in self.completed,'Verified withdrawal required')
        if path==PET:
            direction='deposit' if self.index==3 else 'withdraw'
            require(body.get('direction')==direction and type(body.get('source_slot')) is int
                and body['source_slot']==(5 if direction=='deposit' else 0)
                and not {'quantity','target_slot','amount','serial'}&body.keys(),'Exact pet-only intent required')
        if path==DETAIL:require(type(body.get('slot')) is int and body['slot']==0,'Only actual store0 detail allowed')
        if path in (OPEN,PET,DETAIL):
            rid=first.request_id(body)
            require(str(uuid.UUID(rid))==rid and uuid.UUID(rid).version==4 and rid not in self.ids and rid not in USED_IDS,'Unique new UUID4 required')
            self.ids.add(rid)
        self.used.add(path);self.counts[path]=self.counts.get(path,0)+1;self.index+=1
    def terminal(self,direction,op):
        valid=(direction==('deposit' if not self.completed else 'withdraw') and len(self.completed)<2
            and self.counts.get(PET)==len(self.completed)+1 and op.get('status')=='confirmed'
            and op.get('source_observed') is True and op.get('destination_observed') is True and op.get('raw_result') is None)
        if not valid:self.poisoned=True
        require(valid,'Unexpected/unknown result; cleanup only');self.completed.append(direction)


def permitted(method,url,static,stage,owned,body=None):
    u=urlsplit(url)
    if u.scheme!='http' or u.netloc!='127.0.0.1:18800' or '?' in url or '#' in url:return False
    if method=='GET':return u.path in helper.READ_API or u.path in static and not u.path.startswith('/api')
    if method!='POST' or type(body) is not dict or u.path not in POSTS:return False
    if u.path==PET:return owned and stage in ('deposit','withdraw') and stage==body.get('direction')
    if u.path==DETAIL:return owned and stage=='pet_detail'
    return storage.permitted(method,url,static,stage,owned,body)


def request(state,path,body,npc):
    require(npc_target(state,True)==npc,'Bound NPC changed')
    if path==OPEN:expected=dict(epoch=state['epoch'],request_id=first.request_id(body),npc_key=npc['key'],expected_resource=84)
    else:
        f=flow(state,npc,details=True);s=f['state'];expected=dict(epoch=state['epoch'],session_id=f['session_id'])
        if path!=CLOSE:expected.update(request_id=first.request_id(body),generation=f['generation'],revision=s['revision'])
        if path==DETAIL:
            endpoints(state,npc,True);expected.update(slot=0,expected=s['catalog']['pets']['0'])
        elif path==PET:
            direction=body.get('direction');require(direction in ('deposit','withdraw'),'Known direction required')
            deposit=direction=='deposit';endpoints(state,npc,not deposit,not deposit)
            row=state['world']['pets']['1:5'] if deposit else s['pet_details']['0'];target(row,1 if deposit else 2,5 if deposit else 0)
            keys=('record_hex','generation','projection_revision') if deposit else ('record_hex','raw_hash')
            expected.update(direction=direction,source_slot=5 if deposit else 0,expected_source={k:row[k] for k in keys})
        else:require(path==CLOSE,'Forbidden intent')
    require(digest(body)==digest(expected),'Exact current pet intent required');return copy(expected)


def audit(state,budget,ready=False):
    # Existing no-movement audit, with pet read/write counts and one extra67 on return.
    surrogate=gold.Budget();surrogate.used=budget.used;surrogate.counts={OPEN:sum(budget.counts.get(k,0) for k in (OPEN,PET,DETAIL))}
    counts=gold.audit(state,surrogate,False)
    if ready:
        require(counts.get('zone:send:100')==counts.get('zone:send:105')==counts.get('zone:receive:102')==counts.get('zone:receive:104')==1
            and counts.get('zone:receive:103') in ((6,7) if budget.counts.get(PET)==2 else (6,)),'One entry and at most one actual returned67 required')
    return counts


def raw_delta(path,offset,epoch):
    require(not any(p.is_symlink() for p in (path,*path.parents)),'Public capture symlink refused')
    require(path.is_file() and path.stat().st_size>=offset,'Public capture missing/truncated')
    with path.open('rb') as f:f.seek(offset);raw=f.read(4*1024*1024+1)
    require(len(raw)<=4*1024*1024 and (not raw or raw.endswith(b'\n')),'Bounded complete public capture required')
    rows=[]
    for line in raw.splitlines():
        row=json.loads(line);require(type(row) is dict and type(row.get('data')) is str,'Malformed public capture')
        if row.get('epoch')==epoch and row['data'][:2] in ('67','91','f8'):
            require(re.fullmatch('[0-9a-f]+',row['data']) and len(row['data'])%2==0,'Malformed public packet')
            rows.append({k:row[k] for k in ('epoch','received_ms','data')})
    return rows


def wire_confirmation(rows,intent,before):
    raw=intent['expected_source']['record_hex'];deposit=intent['direction']=='deposit'
    require(intent['direction'] in ('deposit','withdraw') and tuple(record_bytes(raw)[:2])==((1,5) if deposit else (2,0)),
        'Exact current source address required')
    bodies=[r['data'] for r in rows]
    require(len(bodies)==2,'Exactly two ordered wire domains required')
    prefix='f8070100' if deposit else '67'
    require(bodies[0].startswith(prefix) and bodies[1]==('9105' if deposit else 'f8070000'),
        'Original ordered F8/owner dual evidence required')
    destination=tuple(record_bytes(raw)[:2]) if deposit else (1,5)
    comparison=record_comparison(raw,bodies[0][len(prefix):],destination=destination)
    return dict(packets=copy(rows),comparison=comparison)


def confirmation(state,intent,before,npc,wire):
    op=state.get('storage_pet_operation') or {};deposit=intent['direction']=='deposit'
    expected={k:intent[k] for k in ('epoch','request_id','session_id','generation','revision','direction','source_slot')}
    proof=wire_confirmation(wire,intent,before)
    actual=proof['comparison']['actual_record_hex']
    expected.update(destination_record_hex=actual,kind='storage_pet',npc_key=npc['key'],npc_resource=84,target_slot=0 if deposit else 5,
        expected_source_record_hex=intent['expected_source']['record_hex'],status='confirmed',raw_result=None,source_observed=True,destination_observed=True)
    require(not op.get('prior_session') and expected.keys()<=op.keys() and digest({k:op[k] for k in expected})==digest(expected),'Exact dual-domain receipt required')
    now=public(state,intent['epoch']);stable(before['public'],now,pet=True)
    require(('1:5' not in now['pets'])==deposit,'Target owner endpoint differs')
    if not deposit:
        require(now['pets']['1:5']['record_hex']==actual,'Current owner must retain the actual destination packet')
        pet_continuity(before['target_reference'],now['pets']['1:5'])
    old=before['counts'];counts=selection.counters(state)
    for key,delta in {'zone:send:247':1,'zone:receive:248':1,'zone:receive:145':int(deposit),'zone:receive:103':int(not deposit)}.items():
        require(counts.get(key,0)-old.get(key,0)==delta,'Exact single F7/F8 and owner packet required')
    f=state['storage_session'];s=f['state'];oldf=before['flow']
    require(all(f[k]==oldf[k] for k in ('session_id','generation','npc_key','resource')) and not f['closed'] and not f['uncertain']
        and f['pending'] is None and s['complete'] is False and s['revision']==oldf['state']['revision']+1
        and s['catalog']==oldf['state']['catalog'] and s['item_details']=={} and s['pet_details']=={}
        and s['invalid_reason']==('pet_update' if deposit else 'pet_remove'),'Expected directory invalidation required')
    require([r for r in state.get('storage_pet_operations',[]) if r.get('request_id')==intent['request_id']]==[op],'Canonical receipt history required')
    return copy(op)


class Run(storage.Run):
    def __init__(self,*args,reference):
        super().__init__(*args,reference=reference,protected=None)
        self.budget=Budget();self.roster=None;self.capture=ROOT/'var/transition-packets.ndjson';self.capture_start=0
        self.report.update(tool='T531',real_browser=True,prior_evidence_sha256=PINNED,ui=[],record_comparisons={},
            prior_terminal_state=copy(json.loads(base.read_regular(ROOT/PRIOR))['terminal_state']),limits=[
            'Only pet5 deposit/store0 detail/withdraw5; no movement, gold, retry, compensation, revival, SQL or process control.',
            'Only destination packet96..99 may differ; all raw is retained,92..95 and destination addresses remain strict. Unknown evidence stops economic work.',
            'Hard reload verifies same connection and receipts, not reconnect, SQL save or crash atomicity.',
            'Only existing non-auth transition capture is read; loaded gateway provenance remains independent root attestation.'])

    def preflight(self,state):
        storage.Run.preflight(self,state);require(state['epoch']==137 and type(state['retry']) is int and state['retry']==0,'Fresh offline137/retry0 required')
        self.report['gateway_fresh_offline_state']=copy(state);self.save()

    def state(self):
        s=base.Run.state(self);self.report['last_full_state']=copy(s);self.save();return s

    def capture_rows(self,offset=None):
        rows=raw_delta(self.capture,self.capture_start if offset is None else offset,self.epoch)
        self.report['public_raw_packets']=raw_delta(self.capture,self.capture_start,self.epoch)
        self.report['raw_wire_capture']=True;self.report['public_capture_observed_size']=self.capture.stat().st_size;self.save();return rows

    def inspect(self,state):
        # Save complete evidence before any gate that can reject an unknown result.
        self.report['last_full_state']=copy(state);self.save();entry.owner(state,self.epoch)
        self.report['packet_counts']=audit(state,self.budget,state.get('ready') is True)
        require(state.get('connected') is True and state.get('phase') not in ('failed','reconnecting'),'Connection changed; cleanup only')
        if state.get('ready') and all(state.get('world',{}).get(k) is True for k in base.FIELDS[-3:]):
            value=public(state,self.epoch,self.actor);self.report['last_public']=value
            if self.checkpoint is not None:stable(self.checkpoint,value,pet=self.active is not None)
            require(not (state.get('storage_session') or {}).get('uncertain'),'Warehouse unknown; cleanup only')
            if self.active:
                op=state.get('storage_pet_operation') or {}
                require(op.get('request_id')==self.report['intents'][self.active]['request_id'] and op.get('status') in ('pending','confirmed'),'Unexpected receipt; cleanup only')
            for accepted in self.report['receipts'].values():
                require([op for op in state.get('storage_pet_operations',[]) if op.get('request_id')==accepted['request_id']]==[accepted],'Accepted receipt changed')
            if hasattr(self,'baseline_receipts'):require({k:state.get(k) for k in OTHER_KEYS}==self.baseline_receipts,'Other economic receipt changed')
        self.save();return state

    def snapshot(self,name,state):
        self.report['steps'].append(dict(step=name,state=copy(state),public=public(state,self.epoch,self.actor),
            storage={k:copy(state.get(k)) for k in RECEIPT_KEYS},packet_counts=selection.counters(state)));self.save()

    def guard(self,route):
        req=route.request
        try:
            self.bounded();path=urlsplit(req.url).path;body=req.post_data_json if req.method=='POST' else None
            require(permitted(req.method,req.url,self.static,self.stage,self.owned,body),'Outside pet driver allowlist')
            if req.method=='POST':
                require(not self.report['errors'],'Earlier browser error');unchanged(self.source,self.head);s=self.state()
                if path==LOGIN:self.preflight(s)
                else:self.inspect(s)
                if path==SELECT:require(body==lobby(s,self.epoch,self.roster),'Exact fresh slot2 selection required')
                if path in (OPEN,CLOSE,PET,DETAIL):
                    request(s,path,body,self.npc)
                    if path==PET:
                        require(self.report.get('cancel_zero_post') is True,'Preview cancel required')
                        name=body['direction'];self.report['intents'][name]=copy(body)
                        self.report['preimages'][name]=dict(state=copy(s),public=public(s,self.epoch,self.actor),flow=flow(s,self.npc,details=True),counts=selection.counters(s),capture_offset=self.capture.stat().st_size,target_reference=copy(self.baseline['pets']['1:5']))
                        self.active=name
                if path==LOGOUT:require(body=={},'Normal logout required')
                self.budget.claim(path,body)
                if path==LOGIN:self.owned=True;self.report['ended_offline']=False
                self.report['requests'].append(dict(method='POST',path=path,stage=self.stage,body=copy(body)))
            elif path in helper.READ_API:self.report['requests'].append(dict(method='GET',path=path,stage=self.stage))
            self.save();route.continue_()
        except BaseException as error:
            self.budget.poisoned=True;self.report['errors'].append(dict(source='blocked_request',stage=self.stage,error=safe_error(error)));self.save();route.abort()

    def response(self,reply):
        super().response(reply)
        if urlsplit(reply.url).path in (PET,DETAIL):self.report['responses'].append(dict(path=urlsplit(reply.url).path,status=reply.status,stage=self.stage))

    def post_count(self):return sum(r['method']=='POST' for r in self.report['requests'])

    def preview(self,direction):
        self.stage='preview';slot=5 if direction=='deposit' else 0
        self.page.locator(f'[data-action="pet-{direction}"][data-slot="{slot}"]').click()
        self.page.wait_for_function('d=>storageUI.choice?.kind==="pet"&&storageUI.choice.body.direction===d&&!document.getElementById("storage-confirm").disabled',arg=direction)
        require(self.page.locator('#storage-quantity').is_hidden() and self.page.locator('#storage-gold-amount').is_hidden(),'No pet quantity/amount input allowed')

    def cancel_check(self):
        s=self.inspect(self.state());n=self.post_count();counts=first.business_counts(s);self.preview('deposit')
        entry.Run.shot_panel(self,'#storage-panel','pet5-preview.png');self.page.locator('#storage-cancel').click()
        after=self.inspect(self.state());stable(public(s,self.epoch),public(after,self.epoch))
        require(self.post_count()==n and first.business_counts(after)==counts and s['storage_session']==after['storage_session']
            and self.page.evaluate('()=>!storageUI.choice&&!storageUI.operationFlight&&!storageUI.busy'),'Cancel must send zero POST')
        self.report.update(cancel_zero_post=True,cancel_budget=dict(posts_before=n,posts_after=self.post_count(),counts_before=counts,counts_after=first.business_counts(after)))
        self.snapshot('pet_preview_cancel_zero_POST',after)

    def transact(self,direction):
        self.preview(direction);self.stage=direction;self.click('#storage-confirm',PET)
        rid=self.report['intents'][direction]['request_id']
        s=self.wait(lambda s:(s.get('storage_pet_operation') or {}).get('request_id')==rid and s['storage_pet_operation'].get('status')!='pending')
        before=self.report['preimages'][direction];wire=self.capture_rows(before['capture_offset'])
        self.report['record_comparisons'][direction]=wire_confirmation(wire,self.report['intents'][direction],before);self.save()
        op=confirmation(s,self.report['intents'][direction],before,self.npc,wire)
        self.budget.terminal(direction,op);self.report['receipts'][direction]=op;self.checkpoint=public(s,self.epoch,self.actor);self.active=None
        self.page.wait_for_function('id=>storageUI.operation?.request_id===id&&storageUI.operation.status==="confirmed"&&!storageUI.busy',arg=rid)
        self.check_ui(s);self.snapshot(direction+'_confirmed',s);entry.Run.shot_panel(self,'#storage-panel',direction+'-confirmed.png');return s

    def check_ui(self,state,closed=False):
        view=self.page.evaluate(gold.UI_VIEW);self.report['ui'].append(dict(stage=self.stage,view=view));self.save()
        stable(public(state,self.epoch,self.actor),dict({k:copy(view['world'][k]) for k in base.FIELDS},epoch=self.epoch))
        require(view['epoch']==self.epoch and view['ready'] is True and view['same_world'] is True and not view['busy']
            and view['flow']==state['storage_session'] and view['operation']==state.get('storage_pet_operation')
            and view['content_hidden']==closed and view['confirm_disabled'] is True and view['role_name']=='1707120702' and view['role_level']=='6','Normal pet UI/API differ')
        if state.get('storage_pet_operation'):require('宠物存取已确认' in view['receipt_text'],'Confirmed pet text required')
    def normal(self):
        self.preflight(self.state()); self.report['ended_offline']=True
        require(not any(p.is_symlink() for p in (self.capture,*self.capture.parents)), 'Public capture symlink refused')
        self.capture_start=self.capture.stat().st_size if self.capture.exists() else 0
        self.report['public_capture_start_offset']=self.capture_start;self.save()
        from playwright.sync_api import sync_playwright
        self.playwright=sync_playwright().start()
        self.browser=self.playwright.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True,timeout=15000,args=['--disable-background-networking'])
        self.report['browser']=dict(version=self.browser.version,executable='Google Chrome')
        context=self.browser.new_context(viewport={'width':1440,'height':1100},service_workers='block'); context.route('**/*',self.guard)
        context.route_web_socket('**/*',lambda ws:(self.report['errors'].append(dict(source='blocked_websocket')),ws.close()))
        self.page=context.new_page(); self.page.set_default_timeout(10000)
        self.page.on('pageerror',lambda e:self.report['errors'].append(dict(source='pageerror',error=safe_error(e))))
        self.page.on('response',self.response); self.page.goto(ORIGIN+'/',wait_until='domcontentloaded')
        self.page.wait_for_function('()=>!!window.storageUI&&!!window.worldPreview&&!!window.characterSelectionUI')
        self.stage='login'; self.click('#character-login',LOGIN); s=self.wait(lambda s:s.get('phase') == 'selecting')
        self.identity=lobby(s,self.epoch); self.roster=copy(s['character_selection']['characters']); self.report['protected_full_rows']=copy(self.roster[:2])
        self.report['listed_full_rows']=copy(s['character_selection']['characters'])
        self.page.wait_for_function('id=>characterSelectionUI.valid&&characterSelectionUI.selection?.selection_id===id',arg=self.identity['selection_id'])
        self.stage='select'; self.page.locator('#character-selection input[type="radio"][value="2"]').check()
        with self.page.expect_response(lambda r:r.url == ORIGIN+SELECT) as reply: self.page.locator('#character-selection').get_by_role('button',name='进入游戏',exact=True).click()
        require(reply.value.status == 200,'Selection unknown; never retry')
        s=self.wait(lambda s:s.get('ready') is True and all(s.get('world',{}).get(k) is True for k in base.FIELDS[-3:]))
        self.baseline=public(s,self.epoch);self.actor=self.baseline['player']['entity_id']
        self.report['record_comparisons']['historical_entry']=stable(self.reference,self.baseline,historical=True);self.save()
        self.checkpoint=copy(self.baseline);self.baseline_receipts={k:copy(s.get(k)) for k in OTHER_KEYS}
        require(not s.get('storage_pet_operations') and s.get('storage_pet_operation') is None,'No prior pet intent allowed')
        self.snapshot('fresh_slot2_full_baseline',s)
        self.page.wait_for_function('e=>worldPreview.live.ready&&worldPreview.live.epoch===e&&storageUI.world===gameplay.world',arg=self.epoch)
        self.page.evaluate(OBSERVE);self.npc=npc_target(s,True);self.capture_rows();self.snapshot('actual_near_NPC84_no_move',s)
        self.page.locator('[data-panel-target="storage-panel"]').click();self.page.locator('#storage-list').select_option(self.npc['key'])
        s,f=self.read('open','#storage-open');self.report['warehouse_before']=endpoints(s,self.npc)
        self.page.locator('#storage-tab-pets').click();self.cancel_check();self.transact('deposit')
        s,f=self.read('open','#storage-open');endpoints(s,self.npc,True)
        s,f=self.read('pet_detail','[data-action="pet-detail"][data-slot="0"]');f=endpoints(s,self.npc,True,True)
        detail=f['state']['pet_details']['0'];self.report['actual_storage2_detail']=copy(detail);self.capture_rows();self.save()
        original=self.baseline['pets']['1:5']['record_hex']
        self.report['record_comparisons']['storage2_detail']=record_comparison(original,detail['record_hex'],destination=(2,0));self.save()
        rows=self.report['public_raw_packets'];matches=[r for r in rows if r['data'].startswith('f8070800')]
        require(len(matches)==1 and matches[0]['data']=='f8070800'+detail['record_hex'],'Original actual detail packet required')
        entry.Run.shot_panel(self,'#storage-panel','store0-detail.png');s=self.transact('withdraw')
        self.report['record_comparisons']['final_target']=pet_continuity(self.baseline['pets']['1:5'],s['world']['pets']['1:5']);self.save()
        stable(self.baseline,public(s,self.epoch),pet=True)
        s,f=self.read('open','#storage-open');self.report['warehouse_after']=endpoints(s,self.npc)
        events=self.events()
        for op in self.report['receipts'].values():
            require(len([e for e in events if e.get('epoch')==self.epoch and e.get('operation')==op])==1,'Unique original terminal SSE required')
        self.stage='refresh';n=self.post_count();counts=first.business_counts(s);transport=copy(s['transport'])
        receipts={k:copy(s.get(k)) for k in RECEIPT_KEYS};old_flow=copy(s['storage_session'])
        self.page.reload(wait_until='domcontentloaded')
        self.page.wait_for_function('e=>window.worldPreview?.live.ready&&worldPreview.live.epoch===e&&window.storageUI?.world===window.gameplay?.world',arg=self.epoch)
        self.page.wait_for_timeout(500);s=self.inspect(self.state());self.check_ui(s)
        require(self.post_count()==n and first.business_counts(s)==counts and s['transport']==transport and s['transport']['zone_connections']==1
            and {k:s.get(k) for k in RECEIPT_KEYS}==receipts and s['storage_session']==old_flow,'Hard reload resent or changed receipts')
        self.report.update(refresh_zero_post=True,refresh_same_connection=True,normal_ui_matches=True,
            refresh_budget=dict(posts_before=n,posts_after=self.post_count(),counts_before=counts,counts_after=first.business_counts(s),transport_before=transport,transport_after=copy(s['transport'])))
        self.snapshot('hard_reload_automatic_GET_SSE',s)
        if self.page.locator('#storage-panel').is_hidden():self.page.locator('[data-panel-target="storage-panel"]').click()
        self.close_storage();self.check_ui(self.inspect(self.state()),True);self.snapshot('before_normal_close',self.inspect(self.state()))
        self.stage='logout';self.click('#live-disconnect',LOGOUT);ended=self.state()
        self.report['closes'].append(base.validate_closed(ended,self.epoch,1));self.report['terminal_state']=copy(ended);self.owned=False;self.report['ended_offline']=True
        audit(ended,self.budget,True);self.report.update(status='observed',normal_close_verified=True)

    def execute(self):
        try: self.normal()
        except BaseException as error:
            self.budget.poisoned=True; self.report.update(status='failed',failed_stage=self.stage,error=safe_error(error))
        finally:
            if self.page and not self.report.get('observed_events'):
                try: self.events()
                except BaseException as error: self.report['errors'].append(dict(source='events',error=safe_error(error)))
            try:
                if LOGIN in self.budget.used:self.capture_rows()
            except BaseException as error:self.report['errors'].append(dict(source='raw_capture',error=safe_error(error)))
            self.end=time.monotonic()+35; self.remaining=8
            if self.owned:
                self.stage='cleanup'
                try:
                    self.report['closes'].append(entry.cleanup_owned(self.opener,self.state,self.epoch,self.budget,self.post_record))
                    self.owned=False; self.report['ended_offline']=True
                except BaseException as error: self.report.update(cleanup_error=safe_error(error),root_action_required=True)
            try: self.report['final_packet_counts']=audit(self.state(),self.budget)
            except BaseException as error: self.report.update(status='failed',final_budget_error=safe_error(error))
            for obj,method in ((self.browser,'close'),(self.playwright,'stop')):
                if obj:
                    try: getattr(obj,method)()
                    except BaseException as error: self.report['errors'].append(dict(source='browser_cleanup',error=safe_error(error)))
            try:
                unchanged(self.source,self.head)
                require(all(hashlib.sha256(base.read_regular(ROOT/('web/index.html' if p == '/' else 'web/'+p.lstrip('/')))).hexdigest() == sha
                    for p,sha in self.report['assets'].items()),'Observed HTTP source changed')
                self.report.update(source_hashes_stable=True,assets_stable=True,source_sha256_end=self.source,commit_end=self.head)
            except BaseException as error: self.report.update(status='failed',source_error=safe_error(error))
            if self.report['errors'] or self.owned: self.report['status']='failed'
            self.report.update(post_counts=self.budget.counts,finished_utc=datetime.now(timezone.utc).isoformat())
            if self.report['status']=='observed':
                try: validate_report(self.report)
                except BaseException as error: self.report.update(status='failed',final_validation_error=safe_error(error))
            self.save()
            print(json.dumps({k:self.report.get(k) for k in ('status','ended_offline','root_action_required')}))
        return 0 if self.report['status'] == 'observed' else 1


def validate_report(r):
    require(r['ended_offline'] is True and not r['errors'] and r['source_hashes_stable'] is True and r['assets_stable'] is True
        and r['cancel_zero_post'] is True and r['refresh_zero_post'] is True and r['refresh_same_connection'] is True
        and r['normal_ui_matches'] is True and r['normal_close_verified'] is True and r['persistence_verified'] is False,'Incomplete pet acceptance')
    require([x['path'] for x in r['requests'] if x['method']=='POST']==list(ORDER)+[LOGOUT]
        and r['post_counts']=={LOGIN:1,SELECT:1,OPEN:3,PET:2,DETAIL:1,CLOSE:1,'close':1}
        and r['final_packet_counts'].get('zone:send:247')==6 and len(r['screenshots'])==4,'Exact bounded pet-only budget required')
    require(list(r['receipts'])==['deposit','withdraw'] and r['warehouse_before']['state']['catalog']==r['warehouse_after']['state']['catalog']==catalog(),'Final empty directory required')
    require(STATIC<=r['assets'].keys() and any(x['path']=='/api/events' and x['status']==200 and x['stage']=='refresh' for x in r['responses'])
        and all(any(x['method']=='GET' and x['path']==p and x['stage']=='refresh' for x in r['requests']) for p in ('/api/config','/api/state','/api/events')),'Actual HTTP/GET/SSE proof required')
    require(r['tool']=='T531' and set(r['record_comparisons'])=={'historical_entry','deposit','storage2_detail','withdraw','final_target'},
        'Complete original/actual record comparisons required')
    r['f7_classification']={OPEN:3,DETAIL:1,PET:2}


def fresh_output(value):
    path=ROOT/value;require(not any(p.is_symlink() for p in (path,*path.parents)),'Output symlink refused')
    out=path.resolve();require(out.parent==ROOT/'var' and re.fullmatch('t531-[A-Za-z0-9_-]+',out.name) and not out.exists(),'Fresh dedicated output required')
    return out

def main(argv=None):
    argv=list(sys.argv[1:] if argv is None else argv);flags=[v.split('=',1)[0] for v in argv if v.startswith('--')]
    require(len(flags)==len(set(flags)),'Duplicate option refused');parser=base.parser();parser.description=__doc__
    parser.add_argument('--execute',action='store_true');args=parser.parse_args(argv)
    if args.print_source_digest:
        require(all(v in (None,False) for k,v in vars(args).items() if k!='print_source_digest'),'Digest cannot execute')
        print(digest(hashes()));return 0
    require(args.execute and args.exclusive_root_lease and args.output and args.gateway_owner_cwd==str(ROOT)
        and type(args.gateway_owner_pid) is int and args.gateway_owner_pid>0 and args.expected_offline_epoch==137
        and args.fresh_start and args.expected_close_epoch is None and args.expected_zone_connections==0,
        'Explicit execute/exclusive root/new normal gateway at epoch137 attestations required')
    source,head=hashes(),selection.commit();require(head==args.source_commit and digest(source)==args.source_digest,'Frozen source mismatch')
    tracked=base.tree_sources(source,head);require(set(OWN)<=tracked.keys(),'Committed driver required')
    loaded=base.tree_sources(source,args.loaded_gateway_commit,gateway_only=True)
    out=fresh_output(args.output);reference=prior();out.mkdir()
    run=Run(args,source,head,loaded,out,reference=reference)
    run.report['tool_tracked_tree_sha256']=tracked;return run.execute()


if __name__=='__main__':
    try:raise SystemExit(main())
    except Exception as error:
        print(json.dumps(dict(status='failed',failed_stage='preflight',error=safe_error(error))));raise SystemExit(1)
