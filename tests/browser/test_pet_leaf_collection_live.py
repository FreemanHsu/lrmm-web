"""T618 root-only bounded pet197/natural357 collection. Offline unless explicitly executed.

A private instance of the committed T613 module supplies authentication, navigation,
pickup, recovery and cleanup. Explicit policy hooks below do not mutate the normally
imported T613 module or production code. Actual state/evidence is never rewritten.
"""
import argparse
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import re
import time

ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('_t618_navigation',ROOT/'tests/browser/test_natural_leaf_live.py')
q=importlib.util.module_from_spec(spec);spec.loader.exec_module(q)
require,digest,sha,read=q.require,q.digest,q.sha,q.read
FIELDS=q.FIELDS
LOGIN,SELECT,MOVE,ATTACK,STOP,PICKUP,RESYNC,LOGOUT=q.LOGIN,q.SELECT,q.MOVE,q.ATTACK,q.STOP,q.PICKUP,q.RESYNC,q.LOGOUT
RECALL='/api/pets/recall'
INPUTS=('preparation_report','preparation_terminal','preparation_proof')
FROZEN_INPUTS=(*INPUTS,'offline_state')
FAILED_COLLECTION_REPORT_SHA='0d30bafbd831be97158bdb076b8646be7ed2525442fdcd3fd3682c33393a4ffd'
FAILED_PREPARATION_REPORT_SHA='f3d421a4b04b339d2264d0fb3ef4f9a8978c75504b479df549b5706781233728'
OWN=('tests/browser/test_pet_leaf_collection_live.py','tests/unit/test_pet_leaf_collection_live_driver.py','docs/tasks/T618-pet-leaf-collection-live.md')
original_hashes,original_assets,original_expected,original_cross=q.hashes,q.assets,q.expected_post,q.cross_entry_pets
original_attribution=q.attributed_drops
original_attack_paths=q.attack_paths
from owner_pet_session import _rows
from pet_recall import _record_matches
from pet_view import PetView


def hashes():
    return dict(original_hashes(),**{p:sha(ROOT/p) for p in OWN})


def owner_only(s):
    result=deepcopy(s)
    result['latest']=[m for m in s['latest'] if m['slot']==0]
    require(len(result['latest'])==1,'One actual owner motion required')
    return result


def projection(row):
    view={k:deepcopy(v) for k,v in row.items() if k not in
        ('generation','origin','projection_revision','provenance','stats_current','record_hex','raw_hash')}
    return dict(generation=row['generation'],projection=dict(origin=deepcopy(row['origin']),view=view,
        revision=row['projection_revision'],provenance=row['provenance'],stats_current=row['stats_current']))


def packet_row(row):
    require(type(row.get('generation')) is int and row['generation']>0,'Actual pet generation required')
    raw=row.get('record_hex');require(type(raw) is str and re.fullmatch('[0-9a-f]{240}',raw),'Actual complete120B required')
    parsed=PetView.from_packet(b'\x67'+bytes.fromhex(raw)).public()
    require(row==_rows({'x':dict(generation=row['generation'],projection=parsed)})['x'],'All received PetView fields must match120B')


def prepared_pets(pets):
    require(set(pets)=={'0:0',*('1:'+str(i) for i in range(1,6))},'Exactly active0 and pocket1..5 required')
    for key,row in pets.items():
        if key!='0:0':packet_row(row)
    row=pets['0:0'];origin=row['origin'];raw=origin['record_hex']
    parsed=PetView.from_packet(b'\x67'+bytes.fromhex(raw)).public()
    require(origin==parsed['origin'] and row==_rows({'x':projection(row)})['x'],'Complete active origin/projection aliases required')
    require(row['storage']==row['slot']==row['variant']==0 and row['resource']==208 and row['level']==16
        and row['stats_current'] is True and row['hp']>0 and row['hp']==row['stats'][10]
        and row['max_hp']==row['stats'][12], 'Actual prepared live Lv16/resource208 active0 required')
    require(all(row[k]==parsed['view'][k] for k in ('resource','name','sex','level','record91','equipment_slots','equipment_items')),
        'Stable prepared origin identity/equipment required')


def cross_pets(before,after):
    if set(before)=={'1:'+str(i) for i in range(6)}:return original_cross(before,after)
    require(set(before)==set(after)=={'0:0',*('1:'+str(i) for i in range(1,6))},'Prepared six pet layout changed on entry')
    differences={}
    for key,old in before.items():
        new=after[key];packet_row(new)
        if key!='0:0':
            q.validate_pet(key,old)
            require(q.matches_transfer_record(old['record_hex'],new['record_hex']),'Pocket cross-entry120B changed outside96..99')
        else:
            # Converted active origin can still be pocket0. Preserve every other
            # raw byte except documented state/stats conversion and T373 time.
            a=bytes.fromhex(old['origin']['record_hex']);b=bytes.fromhex(new['record_hex'])
            allowed={0,1,30,*range(35,61),*range(62,90),100,*range(96,100)}
            require(all(a[i]==b[i] for i in range(120) if i not in allowed),'Active entry changed unproved raw identity/equipment/budget bytes')
        a=projection(old)['projection']['view'];b=projection(new)['projection']['view']
        require(a==b,'Every functional pet field must survive initial entry')
        differences[key]=dict(before_origin=deepcopy(old['origin']),after_origin=deepcopy(new['origin']))
    return differences


def apply_pet_event(pets,retired,event,wire):
    """Verify each production owner_pets projection against its actual packet family.
    Opcode/sequence/time are actual production SSE metadata; root independently replays archived bodies.
    No packet bytes, hashes or server rows are manufactured.
    """
    require(type(event.get('opcode')) is int and type(event.get('sequence')) is int
        and event['sequence']>0 and type(event.get('received_ms')) in (int,float),
        'Actual production owner opcode/sequence/time required')
    op=event['opcode'];expected=deepcopy(pets);candidate=event['pets']
    if op==0x53:
        require('0:0' in expected and '0' not in retired,'Single active recall removal required')
        retired['0']=expected.pop('0:0')
    elif op==0x8e:
        require('0' in retired and '1:0' not in expected,'Recall conversion needs actual retired source and first empty0')
        old=retired.pop('0');row=candidate['1:0'];new=deepcopy(old)
        new.update(storage=1,slot=0,equipment_durations=deepcopy(row['equipment_durations']),
            generation=row['generation'],projection_revision=old['projection_revision']+1,provenance='conversion',stats_current=False)
        require(row['generation']>old['generation'],'Recall conversion must advance generation')
        if (new['origin']['storage'],new['origin']['slot'])==(1,0):
            new.update(record_hex=new['origin']['record_hex'],raw_hash=new['origin']['raw_hash'])
        else:new.pop('record_hex',None);new.pop('raw_hash',None)
        expected['1:0']=new
    elif op==0x67:
        require('1:0' in expected and expected['1:0']['provenance']=='conversion','Only expected recalled complete67 may replace a pet')
        row=candidate['1:0'];packet_row(row)
        require(_record_matches(projection(expected['1:0']),projection(row)) and row['generation']>expected['1:0']['generation'],
            'Complete recalled record must match production recall model')
        expected['1:0']=deepcopy(row)
    elif op in (0xbc,0xbd,0x6e,0xb6,0xb8):
        key='0:0';in_retired=key not in expected
        old=retired.get('0') if in_retired else expected[key]
        require(old is not None,'No current active/retired pet for stat update')
        # Removed-pet updates are intentionally outside this driver's observable
        # public projection, so never infer their bytes from disappearance.
        require(not in_retired,'Retired pet stat update requires root review')
        row=candidate[key];new=deepcopy(old)
        if op==0xbc:
            require(len(row['stats'])==14 and all(type(v) is int and 0<=v<=65535 for v in row['stats']),'Full actual pet BC stats required')
            new.update(stats=deepcopy(row['stats']),hp=row['stats'][10],max_hp=row['stats'][12],synergy=row['synergy'],provenance='stats',stats_current=True)
        elif op==0xbd:
            changed=[i for i in range(14) if old['stats'][i]!=row['stats'][i]]
            require(len(changed)<=1,'BD can change only one absolute stat')
            new.update(stats=deepcopy(row['stats']),hp=row['stats'][10],max_hp=row['stats'][12],provenance='stat_delta')
        elif op in (0xb6,0xb8):
            for name in ('experience','base_experience','next_experience'):
                require(type(row.get(name)) is str and re.fullmatch('0|[1-9][0-9]*',row[name])
                    and int(row[name])<=0xffffffffffffffff,'Actual decimal u64 pet experience required')
            if op==0xb6:new.update(experience=row['experience'],provenance='experience')
            else:
                require(type(row['level']) is int and 0<row['level']<=65535 and len(row['stats'])==14
                    and all(type(v) is int and 0<=v<=65535 for v in row['stats']),'Actual B8 level/full stats required')
                new.update(level=row['level'],base_experience=row['base_experience'],next_experience=row['next_experience'],
                    stats=deepcopy(row['stats']),hp=row['stats'][10],max_hp=row['stats'][12],provenance='level',stats_current=True)
        else:
            status=row['status'];new.update(status=status,variant=status,provenance='state')
            if status==1:new['stats'][10]=0;new['hp']=0
        new['projection_revision']+=1;expected[key]=new
    else:
        raise q.Partial('unsupported_pet_lifecycle_opcode_'+str(op))
    require(expected==candidate,'Full pet projection changed outside exact production packet transition')
    return expected


def pet_ledger(reference,s,events,*,floor=0,initial_revision=None):
    pets=deepcopy(reference);retired={};wire=None;revision=initial_revision;sequence=None
    for e in q.current_events(s,events):
        if e['id']<=floor:continue
        if e['type']=='protocol':wire=e
        elif e['type']=='owner_pets':
            require(type(e.get('revision')) is int and (revision is None or e['revision']==revision+1),'Contiguous owner lifecycle revision required')
            require(type(e.get('sequence')) is int and (sequence is None or e['sequence']>sequence),'Monotonic actual owner packet sequence required')
            pets=apply_pet_event(pets,retired,e,wire);revision=e['revision'];sequence=e['sequence']
    if revision is not None:require(revision==s['world']['pet_roster_revision'],'Complete final owner revision required')
    require(pets==s['world']['pets'],'Pet state lacks complete production owner_pets evidence')
    return pets


class SettlementPending(Exception):
    def __init__(self,batch):
        super().__init__('Awaiting bounded same-target settlement evidence')
        self.batch=deepcopy(batch)


def settlement_batch(s,events,*,binding=None,floor=0,initial_gold=None,initial_sp=None):
    """Observe one requested pet target without reordering its server events."""
    rows=[e for e in q.current_events(s,events) if e.get('id',0)>floor]
    rewards=[e for e in rows if e['type']=='player_growth' and e.get('actor_kind')==3
        or e['type']=='owner_pets' and e.get('opcode') in (0xb6,0xb8)
        or e['type']=='gold' and e.get('gold')!=initial_gold
        or e['type']=='skills_state' and e.get('complete') is True and e.get('skill_points')!=initial_sp]
    requests=[e for e in rows if e['type']=='attack_requested']
    if binding is None:
        require(not rewards and not requests,'Battle rewards/requests need the original generation-bound intent')
        return None
    require(binding['epoch']==s['epoch'],'Settlement epoch changed')
    key=binding['entity']['key'];pet='0:'+str(s['world']['player']['entity_id'])
    current=s['world']['entities'].get(key)
    require(len(requests)<=1 and all(e.get('actor')==0 and e.get('target')==key for e in requests),
        'Exactly one current actor0 target request required')
    deaths=[e for e in rows if e['type']=='entity_state' and e.get('status')==1]
    require(len(deaths)<=1 and all(e.get('key')==key for e in deaths),'Other/duplicate death makes settlement ambiguous')
    hits=[e for e in rows if e['type']=='combat' and e.get('target')==key and e.get('damage',0)>0]
    require(all(e.get('source')==pet for e in hits),'Competing positive damage makes settlement ambiguous')
    trigger=bool(deaths or rewards or current and current.get('hp')==0)
    if not requests:
        require(not trigger and not hits,'Settlement arrived before the unique actor0 request')
        return None
    request=requests[0]
    require(all(e['id']>request['id'] for e in (*deaths,*rewards,*hits)),'Settlement must follow the original request')
    if not trigger:
        q.target(s,key,(),binding,alive=False)
        require(not any(e['type']=='entity_removed' and e.get('key')==key for e in rows),'Requested target disappeared before settlement')
        return None
    require(all(type(e.get('bridge_ms')) in (int,float) for e in (request,*deaths,*rewards,*hits)),
        'Actual settlement receive times required')
    death=deaths[0] if deaths else None
    close_hits=[e for e in hits if death and abs(e['bridge_ms']-death['bridge_ms'])<=2000]
    anchors=[e['bridge_ms'] for e in (*deaths,*rewards)]
    if not anchors:
        zero_rows=[e for e in rows if e['type']=='entity' and e.get('entity',{}).get('key')==key and e['entity'].get('hp')==0]
        require(zero_rows,'Missing zero-HP transition before death notice')
        anchors=[zero_rows[0]['bridge_ms']]
    # Death/reward anchors do not move when a later damage body arrives.
    start=min(anchors);deadline=start+2000
    evidence_times=anchors+[e['bridge_ms'] for e in close_hits]
    require(max(evidence_times)-min(evidence_times)<=2000 and request['bridge_ms']<=min(evidence_times),
        'Settlement exceeds its two-second batch')
    complete=bool(death and close_hits)
    closure_id=max([death['id'],min(e['id'] for e in close_hits),*[e['id'] for e in rewards]]) if complete else None
    removed_after=[]
    for event in rows:
        in_batch=closure_id is None or event['id']<=closure_id
        if event['type']=='entity' and event.get('entity',{}).get('key')==key and in_batch:
            require(event['entity'].get('entry_generation')==binding['entry_generation'],'Settlement target reentered inside batch')
        if event['type']=='entity_removed' and event.get('key')==key:
            require(not in_batch,'Settlement target disappeared inside batch')
            removed_after.append(event)
    if removed_after:
        require(complete,'Only a closed settlement can outlive its target')
        if current is not None:
            require(current.get('entry_generation')!=binding['entry_generation'] and any(e['type']=='entity'
                and e.get('entity',{}).get('key')==key and e['entity'].get('entry_generation')==current.get('entry_generation')
                and e['id']>removed_after[0]['id'] for e in rows),'Reused key must have a new actual post-batch entry')
    else:
        observed=q.target(s,key,(),binding,alive=False)
        if death:require(observed['entity']['status']==1 or observed['entity']['hp']==0,'Current target must reflect its actual death')
    if death and hits and not close_hits:
        require(s['bridge_ms']<deadline,'No positive owned hit inside settlement batch')
    result=dict(epoch=s['epoch'],target=key,entry_generation=binding['entry_generation'],
        request=deepcopy(request),death=deepcopy(death),own_hits=deepcopy(hits),finishing_hits=deepcopy(close_hits),
        reward_event_ids=[e['id'] for e in rewards],start_ms=start,deadline_ms=deadline,complete=complete,
        closure_event_id=closure_id,post_batch_removal_ids=[e['id'] for e in removed_after])
    if not complete:require(s['bridge_ms']<deadline,'Incomplete settlement exceeded two-second deadline')
    return result


def assets(reference,s,events=(),*,pocket=None):
    """Apply actual SSE values in received order; bounded batch gates rewards."""
    w=s['world'];a={k:deepcopy(reference[k]) for k in FIELDS};b={k:deepcopy(w[k]) for k in FIELDS}
    require(w['map'] in q.GATES and all(w[k] is True for k in FIELDS[-3:])
        and [m['slot'] for m in s['latest']].count(0)==1 and w['quests']=={'1':2,'2':1},'Complete selected-player snapshots required')
    floor=reference.get('_event_floor',0);rows=[e for e in q.current_events(s,events) if e.get('id',0)>floor]
    a['pets']=pet_ledger(a['pets'],s,events,floor=floor,initial_revision=reference.get('_roster_revision'))
    binding=reference.get('_battle_binding');batch=settlement_batch(s,events,binding=binding,
        floor=reference.get('_battle_floor',floor),initial_gold=reference['player']['gold'],initial_sp=reference['skill_points'])
    reward_ids=set(batch['reward_event_ids']) if batch else set();gold_rewards=0
    for e in rows:
        kind=e['type'];p=a['player']
        if kind in ('player_growth','player_stats') and e.get('actor_kind')==3:
            if kind=='player_growth':require(e['id'] in reward_ids,'Owner growth is outside the bound settlement')
            keys=('experience','level','free_points','base_experience','next_experience','stats','hp','max_hp') if kind=='player_growth' else ('stats','free_points','budget','hp','max_hp')
            for key in keys:
                if key in e:p[key]=deepcopy(e[key])
        elif kind=='vitals' and e.get('actor_kind')==3:
            require(type(e.get('index')) is int and 0<=e['index']<14,'Known own vitals index required')
            p['stats'][e['index']]=e['value']
            if e['index']==10:p['hp']=e['value']
            if e['index']==12:p['max_hp']=e['value']
        elif kind=='entity_state' and e.get('key')=='3:'+str(w['player']['entity_id']):
            p['status']=e['status']
            if e['status']==1:p['hp']=0
        elif kind=='skills_state' and e.get('complete') is True:
            require(e['skills']==a['skills'],'Natural battle cannot alter learned allocations')
            if e['skill_points']!=a['skill_points']:
                require(e['id'] in reward_ids and p['level']>reference['player']['level'],'SP change requires actual same-batch B8 level gain')
            a['skill_points']=e['skill_points']
        elif kind=='gold':
            require(type(e.get('gold')) is int and 0<=e['gold']<=0xffffffff,'Valid authoritative gold required')
            if e['gold']!=p['gold']:
                require(e['id'] in reward_ids and e['gold']>p['gold'] and gold_rewards==0,'One actual reward BE per bound death required')
                gold_rewards+=1;p['gold']=e['gold']
    if pocket is not None:a['inventory']['pocket']=deepcopy(pocket)
    for value in (a,b):
        value.pop('map')
        for key in ('cell','entity_id'):value['player'].pop(key)
    require(a==b,'Full assets differ from actual ordered server field evidence; cleanup only')
    if batch and not batch['complete']:raise SettlementPending(batch)
    return {k:deepcopy(w[k]) for k in FIELDS}


def expected_post(path,s,epoch,body,plan=None,enemy=None,drop=None):
    if path==RECALL:
        require(s['epoch']==epoch and s['phase']=='online' and s['ready'] and s['pending'] is None
            and not s['world']['combat']['target'] and not s['world']['pickup_pending']
            and set(s['world']['pets'])=={'0:0',*('1:'+str(i) for i in range(1,6))},'Ready peaceful exact recall source required')
        return dict(epoch=epoch,request_id=body.get('request_id'),active_slot=0,expected_source=deepcopy(s['world']['pets']['0:0']))
    result=original_expected(path,s,epoch,body,plan,enemy,drop)
    if path==MOVE and '0:0' in s['world']['pets']:
        require(plan is not None and plan.get('actors')==[dict(slot=m['slot'],generation=m['generation'],target=plan['target']) for m in s['latest']],
            'Exact owner/active0 current generations and bounded common target required')
        result['actors']=deepcopy(plan['actors'])
    if path==ATTACK:
        prepared_pets(s['world']['pets']);result.update(actor=0,generation=s['world']['pets']['0:0']['generation'])
    return result


class Budget(q.Budget):
    def claim(self,path,body,expected,*,token=None):
        if path!=RECALL:return super().claim(path,body,expected,token=token)
        try:
            require(not self.poisoned and self.counts.get(SELECT)==1 and not self.counts.get(RECALL)
                and not self.counts.get(RESYNC) and not self.counts.get(LOGOUT) and body==expected,'One recall before recovery only')
            identity=body.get('request_id');require(type(identity) is str and re.fullmatch('[A-Za-z0-9_-]{1,80}',identity)
                and identity not in self.ids,'Unique recall request id required')
            self.ids.add(identity);self.counts[path]=1
        except Exception:self.poisoned=True;raise



def pet_navigation(s,goal):
    """Pacing from actual76 or fresh stationary owner seed; no invented flags."""
    c=q.collision(s);rows=[m for m in s['latest'] if m['slot']==1]
    require(len(rows)==1 and set(m['slot'] for m in s['latest'])=={0,1},'Exact owner/active0 motions required')
    m=rows[0];pet=s['world']['pets']['0:0'];elapsed=s['bridge_ms']-m['received_ms']
    owner=next(v for v in s['latest'] if v['slot']==0)
    zero_seed=(type(m['budget']) is int and m['budget']==0 and pet['budget']==0 and m.get('motion_revision')==0
        and m.get('position_source')=='owner_stationary_report' and m.get('position_valid') is True
        and not m.get('position_requires_resync') and owner.get('position_valid') is True
        and not owner.get('position_requires_resync') and m['cell']==m['target']==owner['cell']==owner['target']
        and m.get('deadline')==s['world']['clock']['server_tick']
        and s['packet_counts'].get('zone:receive:102')==1 and not s['packet_counts'].get('zone:receive:118',0)
        and not s['packet_counts'].get('zone:send:114',0))
    require(m['generation']==pet['generation'] and pet['variant']==0 and type(m.get('motion_revision')) is int
        and (m['motion_revision']>0 or m.get('position_source')=='owner_stationary_report' and m.get('position_valid') is True)
        and s['pending'] is None and 0<=elapsed<=600000 and type(m['budget']) is int and (1<=m['budget']<=32 or zero_seed),
        'Current pet actual76 or stationary fresh-entry seed required')
    data=dict(flags=c['flags_b64'],metadata=c['metadata_b64'],motion=m,elapsed_ms=elapsed,pacing=True,goal=goal,map=c['map'],gate=None)
    result=json.loads(q.subprocess.check_output(['node','-e',q.NAV],input=json.dumps(data),cwd=ROOT,text=True,stderr=q.subprocess.PIPE,timeout=5))
    require(0<=result['remaining_ms']<=12000,'Bounded actual pet pacing required')
    if zero_seed:
        require(result['remaining_ms']==0 and result['planning_cell']==m['cell'] and result['reported_path']==[m['cell']],
            'Zero budget permits only unchanged stationary geometry, never speed prediction')
    result['stationary_zero_bootstrap']=zero_seed
    return result


def pet_paths(s,goal):
    pace=pet_navigation(s,goal);c=q.collision(s);m=next(m for m in s['latest'] if m['slot']==1)
    script="""const {Navigation}=require('./web/navigation.js'),fs=require('fs'),v=JSON.parse(fs.readFileSync(0,'utf8'));
const n=new Navigation(256,256,Buffer.from(v.flags,'base64')),p=a=>({x:a[0],y:a[1]});
process.stdout.write(JSON.stringify(v.starts.map(a=>n.findNative(p(a),p(v.goal)))));"""
    paths=json.loads(q.subprocess.check_output(['node','-e',script],cwd=ROOT,text=True,timeout=5,
        input=json.dumps(dict(flags=c['flags_b64'],starts=[m['cell'],pace['planning_cell']],goal=goal))))
    metadata=q.struct.unpack('<65536H',q.base64.b64decode(c['metadata_b64']))
    require(all(p['status']=='ok' and 1<=len(p['path'])<=25 and all(metadata[v['x']*256+v['y']]<100 for v in p['path']) for p in paths),
        'Pet finite double-native no-gate approach required')
    return dict(reported=paths[0],paced_reference=paths[1],pacing=pace,goal=deepcopy(goal),motion=deepcopy(m))


def combat_paths(s,goal):
    return dict(owner=original_attack_paths(s,goal),pet=pet_paths(s,goal))


def attributed_drops(fight,events):
    before,after=fight['before'],fight['after'];binding=fight['target']
    batch=settlement_batch(after,events,binding=binding,floor=before['last_event_id'],
        initial_gold=before['world']['player']['gold'],initial_sp=before['world']['skill_points'])
    require(fight['kill_verified'] and batch and batch['complete'],'Complete same-target pet settlement required for attribution')
    rows=[e for e in q.current_events(after,events) if e['id']>before['last_event_id']];death=batch['death'];result=[]
    for event in rows:
        if event['type']!='drop':continue
        value=event['drop']
        if value.get('kind')!=0 or value.get('item')!=357:continue
        require(event['id']>death['id'] and 0<=event['bridge_ms']-death['bridge_ms']<=2000
            and max(abs(value['cell'][i]-death['cell'][i]) for i in (0,1))<=2
            and str(value['id']) not in before['world']['drops'],'Leaf is not a new nearby death batch')
        require(len([e for e in rows if e['type']=='drop' and e['drop']['id']==value['id']])==1,'Drop id reused')
        drop={k:deepcopy(value[k]) for k in ('id','kind','item','count','cell','generation')};q.check_drop(drop)
        result.append(dict(epoch=before['epoch'],drop=drop,death=deepcopy(death),own_hits=deepcopy(batch['own_hits']),
            source_entity=deepcopy(binding),source_event_id=event['id'],source='observed_owned_pet_kill_batch_not_wire_owner_tag',
            settlement_batch=deepcopy(batch)))
    require(len(result)<=1,'Multiple357 drops are outside single-drop scope')
    return result


def failed_preparation_baseline(report,terminal,proof,report_sha):
    """One immutable, independently reviewed failure; never relabel it passed."""
    require(report_sha==FAILED_PREPARATION_REPORT_SHA
        and proof.get('status')=='verified_preparation_with_active_budget_reentry'
        and proof.get('original_report_status')==report.get('status')=='failed'
        and report.get('error')==dict(type='AssertionError',message='Active new67 differs outside prior exact semantic projection/T37396..99')
        and all(report.get(k) is False for k in ('source_verified_after','preparation_confirmed','normal_close_verified')),
        'Only the exact root-reviewed T616 comparator failure may bridge')
    require(all(proof.get(k) is True for k in ('reentry_verified','owned_cleanup_close_verified','source_verified_after',
        'no_unresolved_economic_result','normal_close')) and proof.get('offline_epoch')==terminal['epoch']
        and proof.get('baseline_step')==proof.get('recovered_step')=='before_owned_cleanup',
        'Independent root reentry, source and owned cleanup proof required')
    require(report.get('source_digest')==proof.get('source_digest')==digest(report['source_sha256'])
        and type(proof.get('source_files_verified')) is int and proof['source_files_verified']==len(report['source_sha256'])
        and type(proof.get('raw_packets')) is int and proof['raw_packets']>0
        and re.fullmatch('[0-9a-f]{64}',proof.get('raw_sha256','')),
        'Root proof must bind frozen source and independently reviewed packet ledger')
    actions=('/api/inventory/use-hp','/api/pets/revive/scroll','/api/pets/summon')
    require(proof.get('actions_confirmed')==list(actions) and [v['path'] for v in report.get('actions',[])]==list(actions)
        and all(v.get('ui_verified') is True and v.get('receipt',{}).get('status')=='confirmed' for v in report['actions'])
        and report.get('budget')==dict(counts={p:1 for p in (LOGIN,SELECT,*actions,RESYNC,LOGOUT)},poisoned=True)
        and [v['path'] for v in report['requests']]==[LOGIN,SELECT,*actions,RESYNC,LOGOUT],
        'Exactly three confirmed preparation actions and owned recovery/close; no combat, pickup or replay')
    rows=[v['state'] for v in report['steps'] if v['step']=='before_owned_cleanup']
    prior=[v['state'] for v in report['steps'] if v['step']=='before_resync']
    require(len(rows)==len(prior)==1 and not any(v['step']=='before_normal_close' for v in report['steps']),
        'Use the unique real cleanup baseline, never invent a normal-close step')
    state=rows[0];old=prior[0]['world']['pets']['0:0'];new=state['world']['pets']['0:0']
    require(proof.get('baseline_state_sha256')==digest(state)
        and proof.get('active_origins')==dict(before=old['origin']['raw_hash'],after=new['origin']['raw_hash'])
        and proof.get('raw_record_differences')==[61,96,97]
        and proof.get('budget',{}).get('before')==old['budget']==3
        and proof.get('budget',{}).get('after')==new['budget']==0
        and bytes.fromhex(old['origin']['record_hex'])[61]==3 and bytes.fromhex(new['record_hex'])[61]==0,
        'Exact root-reviewed active67 budget transition and complete baseline binding required')
    return state


def prepared_reference_state(s,close):
    w=s['world'];prepared_pets(w['pets'])
    require(s['epoch']==close['public'] and s['retry']==close['retry'] and s['ready'] is True and s['connected'] is True
        and s['phase']=='online' and s['pending'] is None and w['map']=='023' and w['player']['name']=='1707120702'
        and w['player']['type']==0 and w['quests']=={'1':2,'2':1} and not w['inventory']['equipment']
        and not w['combat']['target'] and not w['pickup_pending'] and q.healthy(s)
        and not any(v['item']==357 for v in w['inventory']['pocket'].values()),'Complete healthy prepared023 without leaf required')
    require(s['transport']['zone_connections']==close['zones']==1 and not s['transport']['handoffs'],'Prepared close topology differs')
    reference={k:deepcopy(w[k]) for k in FIELDS};assets(reference,s)
    return reference,q.saved_path(owner_only(s))



def pet_kill_continuation_reference(report,terminal,proof,*,report_sha,terminal_sha,source_commit):
    """Only the root-reviewed unpicked actual01; start a new bounded attempt."""
    require(report_sha==FAILED_COLLECTION_REPORT_SHA and report.get('tool')=='T618' and report.get('status')=='failed'
        and proof.get('status')=='verified_pet_kill_growth_and_unpicked_leaf' and proof.get('original_report_status')=='failed'
        and report.get('actual_game_server') is True and report.get('real_browser') is True and report.get('synthetic_events') is False
        and report.get('error')==dict(type='AssertionError',message='Pet growth requires preceding own pet damage/death')
        and report.get('ended_offline') is True and report.get('normal_close_verified') is False
        and report.get('errors')==[] and report.get('root_action_required') is False,
        'Only exact root-reviewed failed T618 actual01 may supply continuation assets')
    require(proof.get('report_sha256')==report_sha and proof.get('terminal_sha256')==terminal_sha
        and proof.get('source_commit')==report.get('source_commit')==source_commit and re.fullmatch('[0-9a-f]{40}',source_commit or '')
        and proof.get('source_digest')==report.get('source_digest')==digest(report['source_sha256'])
        and proof.get('source_files_verified')==len(report['source_sha256'])
        and all(proof.get(k) is True for k in ('source_verified_after','full_other_assets_verified','no_unresolved_economic_result',
            'normal_close','owned_cleanup_close_verified','pet_attack_verified','pet_movement_verified')),
        'Exact independent source/full-asset/attack/movement/owned-close proof required')
    require(proof.get('leaf_picked_up') is False and proof.get('pet_recalled') is False and proof.get('reentry_verified') is False
        and report.get('pickups')==[] and report.get('pet_recalled') is False and report.get('collection_confirmed') is not True
        and report.get('budget')==dict(counts={path:1 for path in (LOGIN,SELECT,MOVE,ATTACK,LOGOUT)},poisoned=True)
        and [r['path'] for r in report['requests']]==[LOGIN,SELECT,MOVE,ATTACK,LOGOUT]
        and len(report.get('fights',[]))==1 and re.fullmatch('[0-9a-f]{64}',proof.get('raw_sha256',''))
        and type(proof.get('raw_packets')) is int and proof['raw_packets']>0,
        'One prior pet fight with no pickup/recall/reentry/economic replay required')
    require(proof.get('baseline_step')=='before_owned_cleanup','Exact actual cleanup baseline required')
    states=[r['state'] for r in report['steps'] if r['step']==proof['baseline_step']]
    require(len(states)==1 and proof.get('baseline_state_sha256')==digest(states[0]),'Full original continuation state SHA required')
    state=states[0];close=report['close_identity'];fight=report['fights'][0];pet=state['world']['pets']['0:0']
    require({k:v for k,v in terminal.items() if k!='bridge_ms'}=={k:v for k,v in report['terminal_state'].items() if k!='bridge_ms'}
        and proof.get('offline_epoch')==terminal['epoch'],'Exact actual continuation terminal required')
    q.offline(terminal,close['public']+1,attempt=close['attempt'],zones=close['zones'],retry=close['retry'])
    require(proof.get('actual_pet_experience_before')==fight['before']['world']['pets']['0:0']['experience']
        and proof.get('actual_pet_experience_after')==pet['experience']
        and proof.get('kill',{}).get('target')==fight['target']['entity']['key']
        and proof.get('kill',{}).get('source')=='0:'+str(state['world']['player']['entity_id'])
        and report['requests'][3]['body']==dict(epoch=fight['before']['epoch'],target=fight['target']['entity']['key'],
            actor=0,generation=fight['before']['world']['pets']['0:0']['generation']),
        'Original generation-bound pet attack and actual XP source required')
    reference,cells=prepared_reference_state(state,close)
    require(proof.get('possible_owner_cells')==cells,'Root possible owner cells must equal the actual finite reported path')
    return reference,cells


def preparation_reference(report,terminal,proof,*,report_sha,terminal_sha,source_commit):
    if report.get('tool')=='T618':
        return pet_kill_continuation_reference(report,terminal,proof,report_sha=report_sha,terminal_sha=terminal_sha,source_commit=source_commit)
    require(report.get('tool')=='T616' and report.get('status') in ('passed','failed') and report.get('actual_game_server') is True
        and report.get('real_browser') is True and report.get('synthetic_events') is False and report.get('source_commit')==source_commit
        and re.fullmatch('[0-9a-f]{40}',source_commit or '') and all(report.get(k) is True for k in
        ('source_verified_before','pet_summoned','ended_offline'))
        and report.get('errors')==[] and report.get('root_action_required') is False,'Actual root-reviewed T616 preparation required')
    require(all(proof.get(k)==v for k,v in dict(report_sha256=report_sha,terminal_sha256=terminal_sha,source_commit=source_commit,
        full_other_assets_verified=True,preparation_confirmed=True).items())
        and proof.get('full_other_assets_verified') is True and proof.get('preparation_confirmed') is True,'Root proof must bind preparation, source, terminal and all assets')
    require({k:v for k,v in terminal.items() if k!='bridge_ms'}=={k:v for k,v in report['offline_state'].items() if k!='bridge_ms'},'Exact T616 offline evidence required')
    close=report['close_identity'];q.offline(terminal,close['public']+1,attempt=close['attempt'],zones=close['zones'],retry=close['retry'])
    if report['status']=='failed':s=failed_preparation_baseline(report,terminal,proof,report_sha)
    else:
        require(all(report.get(k) is True for k in ('source_verified_after','preparation_confirmed','normal_close_verified')),
            'Successful preparation must retain all original completion flags')
        states=[x['state'] for x in report['steps'] if x['step']=='before_normal_close'];require(len(states)==1,'Unique full T616 final state required')
        s=states[0]
    return prepared_reference_state(s,close)


def preflight(a):
    source=hashes();current=q.head()
    require(re.fullmatch('[0-9a-f]{40}',a.source_commit or '') and a.source_commit==a.loaded_gateway_commit==current
        and a.source_digest==digest(source),'Frozen loaded source differs')
    for name in (*FROZEN_INPUTS,'root_lease'):
        require(sha(Path(getattr(a,name)).resolve())==getattr(a,name+'_sha256'),'Exact input SHA required: '+name)
    r,t,p=(read(Path(getattr(a,k)).resolve()) for k in INPUTS)
    reference,cells=preparation_reference(r,t,p,report_sha=a.preparation_report_sha256,
        terminal_sha=a.preparation_terminal_sha256,source_commit=a.preparation_source_commit)
    require(type(a.before_epoch) is int and a.before_epoch==t['epoch'] and type(a.gateway_pid) is int and a.gateway_pid>1
        and a.exclusive_root_lease,'Exact actual offline epoch/PID/root lease required')
    fresh=read(Path(a.offline_state).resolve());q.offline(fresh,a.before_epoch)
    a.saved_cells=cells
    a.preparation_baseline=dict(original_tool=r['tool'],original_report_status=r['status'],step=p.get('baseline_step') if r['status']=='failed' else 'before_normal_close',
        root_proof_status=p.get('status'),historical_terminal_epoch=t['epoch'],historical_terminal_retry=t['retry'])
    lease=read(Path(a.root_lease).resolve())
    expected=dict(owner='root',status='active',character='1707120702',slot=2,source_commit=current,loaded_gateway_commit=current,
        gateway_pid=a.gateway_pid,before_offline_epoch=a.before_epoch,offline_state_sha256=a.offline_state_sha256,
        account_ref='configured test account (not emitted)')
    require(all(lease.get(k)==v for k,v in expected.items()) and 'T618' in lease.get('purpose','') and bool(lease.get('expected_end')),'Current exclusive T618 root lease required')
    return source,reference


# Explicit hooks in the isolated helper module. No shared module monkeypatching.
q.hashes=hashes;q.input_names=lambda a:FROZEN_INPUTS;q.assets=assets;q.cross_entry_pets=cross_pets
q.expected_post=expected_post;q.Budget=Budget;q.attributed_drops=attributed_drops;q.POSTS=q.POSTS|{RECALL}
q.attack_paths=combat_paths


class Run(q.Run):
    def __init__(self,a,source,reference,out):
        a.route_source_commit=a.preparation_source_commit
        super().__init__(a,source,reference,out)
        self.report.update(tool='T618',preparation_source_commit=a.preparation_source_commit,pet_recalled=False,
            preparation_baseline=deepcopy(getattr(a,'preparation_baseline',None)))
        self.report.pop('route_source_commit');self.report.pop('partial_source_commit')
        self.report['limits'].append('Only actor0 with actual active generation; joint movement checks real75/76 separately; one confirmed recall before recovery.')

    def fresh_gateway(self,s):
        q.offline(s,self.args.before_epoch)
        attested=read(Path(self.args.offline_state).resolve())
        q.offline(attested,self.args.before_epoch)
        volatile=('bridge_ms','last_event_id')
        require({k:v for k,v in s.items() if k not in volatile}=={k:v for k,v in attested.items() if k not in volatile},
            'Fresh gateway differs from independent root offline attestation')

    def guard(self,route):
        if route.request.method=='POST' and q.urlsplit(route.request.url).path==LOGIN:
            try:self.fresh_gateway(self.state())
            except Exception as e:
                self.budget.poisoned=True
                self.report['errors'].append(dict(source='guard',method='POST',path=LOGIN,error=q.safe_error(e)))
                self.safe_save();route.abort();return
        super().guard(route)

    def observe(self):
        # Same bounded passive observer, with complete owner lifecycle events.
        self.page.evaluate('''() => {window.t613Events=[];window.t613Overflow=false;window.t613LastSeen=0;
          const source=new EventSource('/api/events');window.t613Observer=source;window.t613ObserverOpen=false;
          source.addEventListener('open',()=>{window.t613ObserverOpen=true});
          source.addEventListener('message',m=>{const e=JSON.parse(m.data);window.t613LastSeen=Math.max(t613LastSeen,e.id||0);
          if(t613Events.length>=16384){window.t613Overflow=true;return}
          if(['phase','login_status','protocol','entry','wire_update','quests_state','entity','entity_removed','entity_state',
          'combat','attack_requested','attack_stopped','player_growth','player_stats','vitals','skills_state','gold',
          'drop','drop_removed','pickup','pickup_unconfirmed','inventory_delta','inventory_operation','inventory',
          'pet','pet_snapshot','owner_pets','pet_operation','growth_notice_unsupported'].includes(e.type))
          t613Events.push(structuredClone(e));});}''')
        self.page.wait_for_function('() => window.t613ObserverOpen===true',timeout=10000)

    def entry(self,s,*,initial=False):
        differences=cross_pets(self.reference['pets'],s['world']['pets']) if initial else {}
        if initial:
            # Reuse the established new66 rule: omitted owner XP fields are
            # unexposed, not invented from the previous entry or called saved.
            self.reference,unexposed=q.recovered_assets(dict(world=self.reference),s,self.pocket)
            self.report['initial_unexposed_growth_fields']=unexposed
            self.report['initial_owner_experience_save_verified']=False
        self.reference['pets']=deepcopy(s['world']['pets']);self.reference['_event_floor']=s['last_event_id']
        self.reference['_roster_revision']=s['world']['pet_roster_revision']
        if initial:self.report['initial_pet_entry_differences']=differences
        # Entry events have already supplied the complete new67 baseline.
        self.inspect(s);m=s['latest'][0];p=s['world']['player']
        require(m['cell']==m['target']==p['cell'] and m.get('position_valid') is True and not m.get('position_requires_resync')
            and 'request_id' not in m,'Actual fresh66 position required')
        if initial:
            require(p['cell'] in self.args.saved_cells,'Fresh66 outside last actual reported native path')
            for op in (102,104,67):require(s['packet_counts'].get('zone:receive:'+str(op))==1,'Fresh66/68/43 required')
        self.view(s);self.snapshot('entry_'+str(s['epoch']),s);self.shot('entry-'+str(s['epoch']))

    def inspect(self,s):
        wait_deadline=None
        while True:
            try:result=super().inspect(s)
            except SettlementPending as pending:
                remaining=(pending.batch['deadline_ms']-s['bridge_ms'])/1000
                if wait_deadline is None:wait_deadline=min(self.end,time.monotonic()+min(2,remaining))
                require(remaining>0 and time.monotonic()<wait_deadline,'Incomplete settlement exceeded read-only wait')
                self.report.setdefault('settlement_waits',[]).append(dict(state_event_id=s['last_event_id'],batch=pending.batch))
                self.save();self.page.wait_for_timeout(min(100,max(1,remaining*1000)));s=self.state();continue
            rows=q.current_events(result,self.report['events'])
            require(not any(e['type']=='attack_requested' and e.get('actor')!=0 for e in rows),'Only actual actor0 attack requests allowed')
            return result

    def audit(self,s):
        copy=deepcopy(s);sent=copy['packet_counts'].pop('zone:send:140',0)
        expected=sum(r['path']==RECALL and r.get('attempt')==self.attempt for r in self.report['requests'])
        require(sent==expected,'At most actual unique8C recall allowed')
        super().audit(copy)

    def pace(self,goal,gate=None):
        s=self.inspect(self.state())
        if '0:0' not in s['world']['pets']:return super().pace(goal,gate)
        require(gate is None,'No gate permitted')
        wait_ms=max(q.navigation(s,goal,pacing=True)['remaining_ms'],pet_navigation(s,goal)['remaining_ms'])
        until=time.monotonic()+wait_ms/1000+.30
        while time.monotonic()<until:
            current=self.inspect(self.state())
            if not q.healthy(current):raise q.Partial('owner_health_stop')
            self.page.wait_for_timeout(100)
        return self.inspect(self.state())

    def walk(self,goal,*,gate=None):
        if '0:0' not in self.state()['world']['pets']:return super().walk(goal,gate=gate)
        require(gate is None,'No gate permitted')
        if self.budget.counts.get(MOVE,0)+self.budget.counts.get(STOP,0)>=36:raise q.Partial('movement_budget_reserved_for_stop')
        s=self.pace(goal)
        try:
            self.plan=q.navigation(s,goal);self.plan['pet_paths']=pet_paths(s,self.plan['target'])
        except (AssertionError,q.subprocess.SubprocessError) as e:
            self.report.setdefault('pet_navigation_obstacles',[]).append(dict(state=deepcopy(s),error=q.safe_error(e)));self.save()
            raise q.Partial('no_current_safe_bounded_joint_route') from e
        self.plan['actors']=[dict(slot=m['slot'],generation=m['generation'],target=deepcopy(self.plan['target'])) for m in s['latest']]
        require([m['slot'] for m in s['latest']]==[0,1],'Sorted exact owner/pet0 movement required')
        self.before=s;self.armed=MOVE;self.collect()
        result=self.page.evaluate('targets => worldPreview.live.move(targets)',[a['target'] for a in self.plan['actors']])
        row=dict(epoch=s['epoch'],map=s['world']['map'],before=deepcopy(s['latest']),plan=deepcopy(self.plan),response=result)
        self.report['walks'].append(row);self.save()
        require(self.armed is None and type(result) is dict and type(result.get('request_id')) is int and result.get('epoch')==s['epoch'],
            'Unknown joint move dispatch; never retry')
        after=self.wait(lambda v:v['epoch']==s['epoch'] and v['pending'] is None and v['latest'][0].get('request_id')==result['request_id'],timeout=10)
        self.page.wait_for_function('id => (window.t613LastSeen||0)>=id',arg=after['last_event_id'],timeout=3000);self.collect()
        q.movement(s,after,self.plan['target'],result)
        observed=[]
        for old in s['latest']:
            if old['target']==self.plan['target']:continue
            matches=[e for e in self.report['events'] if e.get('type')=='wire_update' and e.get('epoch')==s['epoch']
                and e.get('slot')==old['slot'] and e.get('request_id')==result['request_id']]
            require(len(matches)==1,'Unique actual75/76 per changed participant required')
            e=matches[0];new=next(m for m in after['latest'] if m['slot']==old['slot'])
            require(e['generation']==old['generation']==new['generation'] and e['target']==new['target']==self.plan['target']
                and e['received_ms']>old['received_ms'] and e['motion_revision']>old.get('motion_revision',0)
                and new['request_id']==result['request_id'],'Actual current changed participant motion required')
            if old['slot']==1:
                require(after['packet_counts'].get('zone:receive:118',0)==s['packet_counts'].get('zone:receive:118',0)+1,'Actual unique76 required')
            observed.append(deepcopy(e))
        row.update(after=deepcopy(after['latest']),actual_wire_updates=observed);self.inspect(after);self.save();self.pace(goal)
        return False

    def fight(self,enemy):
        s=self.inspect(self.state());prepared_pets(s['world']['pets'])
        self.enemy=q.target(s,enemy['entity']['key'],self.report['events'],enemy)
        proof=q.attack_paths(s,self.enemy['entity']['cell'])
        self.panel('battle-panel');self.page.locator('#owner-attack').uncheck();self.page.locator('#pets-attack').check()
        self.page.locator('#monster-list').select_option(self.enemy['entity']['key'])
        require(not self.page.locator('#owner-attack').is_checked() and self.page.locator('#pets-attack').is_checked(),'Pet-only normal UI required')
        self.snapshot('before_attack_0',s)
        row=dict(target=deepcopy(self.enemy),before=deepcopy(s),approach=proof,kill_verified=False)
        self.reference['_battle_binding']=deepcopy(self.enemy);self.reference['_battle_floor']=s['last_event_id']
        self.report['fights'].append(row);started=time.monotonic();self.attack_deadline=min(self.end-30,started+20)
        row.update(started_monotonic=started,deadline_monotonic=self.attack_deadline)
        self.click('#battle-attack',ATTACK,s)
        after=s;reason='no_bounded_kill';last_hp=self.enemy['entity']['hp'];pet='0:'+str(s['world']['player']['entity_id'])
        while time.monotonic()<self.attack_deadline:
            after=self.inspect(self.state());rows=[e for e in q.current_events(after,self.report['events']) if e['id']>s['last_event_id']]
            if any(e['type']=='growth_notice_unsupported' for e in rows):reason='unsupported_pet_growth_requires_root_review';break
            active=after['world']['pets'].get('0:0')
            try:now=q.target(after,self.enemy['entity']['key'],rows,self.enemy,alive=False)
            except AssertionError:reason='target_identity_or_generation_changed';break
            if now['entity']['hp']>last_hp:reason='target_hp_increased_unknown';break
            last_hp=now['entity']['hp']
            if now['entity']['hp']==0 or now['entity'].get('status')==1:
                hits=[e for e in rows if e['type']=='combat' and e.get('source')==pet and e.get('target')==self.enemy['entity']['key']]
                batch=settlement_batch(after,rows,binding=self.enemy,floor=s['last_event_id'],
                    initial_gold=s['world']['player']['gold'],initial_sp=s['world']['skill_points'])
                row['own_hits']=hits;row['settlement_batch']=batch;row['kill_verified']=bool(batch and batch['complete'])
                reason='observed_kill' if row['kill_verified'] else 'death_without_pet_damage';break
            # A completed target is settled before deciding whether further combat is safe.
            if not q.healthy(after) or not active or active['hp']<=active['max_hp']/2 or active.get('variant')==1:reason='owner_or_pet_health_stop';break
            self.page.wait_for_timeout(100)
        row.update(after=deepcopy(after),reason=reason);self.stop();self.enemy=None;self.shot('pet-combat')
        if reason!='observed_kill':raise q.Partial(reason)

    def recall(self):
        s=self.inspect(self.state());self.panel('pets-panel')
        self.page.locator('#pet-recall-source').select_option('0')
        require('当前首空口袋槽 0' in self.page.locator('#pet-recall-preview').text_content(),'Actual first empty pocket0 preview required')
        self.snapshot('before_pet_recall',s);self.economic_pending=True
        self.click('#pet-recall-confirm',RECALL,s)
        body=next(r['body'] for r in reversed(self.report['requests']) if r['path']==RECALL)
        after=self.wait(lambda v:(v.get('world',{}).get('pet_operation') or {}).get('request_id')==body['request_id']
            and v['world']['pet_operation']['status']!='pending',timeout=12)
        self.page.wait_for_function('id => (window.t613LastSeen||0)>=id',arg=after['last_event_id'],timeout=3000);self.collect()
        expected=dict(kind='pet_recall',request_id=body['request_id'],active_slot=0,pocket_slot=0,
            source_generation=body['expected_source']['generation'],epoch=s['epoch'],status='confirmed')
        require(after['world']['pet_operation']==expected,'Exact current recall confirmation required')
        for opcode in (140,83,142,103):
            key=('zone:send:' if opcode==140 else 'zone:receive:')+str(opcode)
            require(after['packet_counts'].get(key,0)==s['packet_counts'].get(key,0)+1,'Actual unique8C/53/8E/67 required')
        rows=[e for e in q.current_events(after,self.report['events']) if e['id']>s['last_event_id']]
        require(any(e['type']=='pet_operation' and e.get('operation')==expected for e in rows),'Actual SSE recall receipt required')
        self.inspect(after);require(set(after['world']['pets'])=={'1:'+str(i) for i in range(6)},'Recall must leave all six pockets and no active')
        self.economic_pending=False;self.report.update(pet_recalled=True,recall=dict(before=deepcopy(s),after=deepcopy(after),body=body,receipt=expected))
        self.snapshot('pet_recall_confirmed',after);self.shot('pet-recalled')

    def normal(self):
        self.page.goto(q.ORIGIN+'/',wait_until='domcontentloaded')
        self.page.wait_for_function('() => !!window.worldPreview && !!window.gameplay && !!window.characterSelectionUI')
        s=self.state();self.fresh_gateway(s);self.snapshot('fresh_gateway',s);self.observe()
        self.click('#character-login',LOGIN,s)
        s,_=self.wait_auth(start_epoch=self.epoch,start_retry=self.retry,goal='selecting',timeout=45)
        self.epoch=self.attempt=s['epoch'];self.retry=s['retry'];expected_post(SELECT,s,self.epoch,{})
        self.snapshot('actual_roster',s);self.page.wait_for_function('() => !!worldPreview.live.source')
        self.page.locator('#character-selection input[type="radio"][value="2"]').check()
        self.click('#character-selection button:has-text("进入游戏")',SELECT,s)
        self.entry(self.wait(lambda v:v['ready'],timeout=45),initial=True);reason=None
        try:
            self.fight(self.approach_enemy())
            until=min(self.end,time.monotonic()+0.75)
            while time.monotonic()<until:self.inspect(self.state());self.page.wait_for_timeout(100)
            self.report['fights'][0]['after']=deepcopy(self.inspect(self.state()))
            if any(e['type']=='growth_notice_unsupported' and e.get('epoch')==self.epoch for e in self.report['events']):
                raise q.Partial('unsupported_pet_growth_requires_root_review')
            try:self.report['attributed_drops']=attributed_drops(self.report['fights'][0],self.report['events'])
            except AssertionError as e:
                self.report['drop_attribution_rejected']=q.safe_error(e);raise q.Partial('ambiguous_natural_drop_source')
        except q.Partial as e:reason=str(e)
        self.report.update(stop_reason_before_recovery=reason,stop_reason=reason);self.save()
        s=self.inspect(self.state())
        if s['world']['combat']['target']:self.stop()
        try:self.recall()
        except Exception as e:
            self.report.update(status='partial',stop_reason='recall_not_confirmed',recall_error=q.safe_error(e),collection_confirmed=False)
            self.snapshot('partial_before_owned_close',self.state());self.cleanup();self.save();return
        s=self.inspect(self.state())
        if q.healthy(s):
            drops=self.available_drops(s)
            self.recover(via_drop=drops[0] if drops and s['latest'][0].get('position_requires_resync') else None)
            if reason is None:
                try:
                    drops=self.available_drops(self.inspect(self.state()))
                    if drops:self.pickup(drops[0])
                    else:reason='no_attributed_natural357_available'
                except q.Partial as e:reason=str(e)
        else:reason=reason or 'owner_health_stop';self.report['recovery_skipped']='Owner health threshold'
        self.report['pet_lifecycle_ledger']=[deepcopy(e) for e in self.report['events'] if e['type']=='owner_pets']
        self.close_normal();complete=bool(self.report['pickups'] and self.report.get('recovery') and self.report['pet_recalled'] and reason is None)
        self.report.update(status='passed' if complete else 'partial',collection_confirmed=bool(self.report['pickups']),
            stop_reason=reason or ('bounded_pet_natural_leaf_collected' if complete else 'no_natural_leaf_collected'),
            quest_completed=False,post_pickup_save_verified=False,probability_denominator_claimed=False,protocol_drop_owner_proven=False)
        self.save()


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for n in ('print-source-digest','preflight-only','execute-pet-leaf-live','exclusive-root-lease'):p.add_argument('--'+n,action='store_true')
    names=('source-commit','source-digest','loaded-gateway-commit','preparation-source-commit','root-lease','root-lease-sha256','offline-state','offline-state-sha256')
    for n in (*names,'output'):p.add_argument('--'+n)
    for n in INPUTS:p.add_argument('--'+n.replace('_','-'));p.add_argument('--'+n.replace('_','-')+'-sha256')
    p.add_argument('--before-epoch',type=int);p.add_argument('--gateway-pid',type=int);a=p.parse_args(argv)
    if a.print_source_digest:print(digest(hashes()));return 0
    require(all(getattr(a,n.replace('-','_')) is not None for n in (*names,*INPUTS,'before-epoch','gateway-pid')),'Complete actual root/T616 inputs required')
    source,reference=preflight(a)
    if a.preflight_only:print(json.dumps(dict(status='offline_preflight_passed',source_digest=digest(source),before_epoch=a.before_epoch)));return 0
    require(a.execute_pet_leaf_live and a.output,'Explicit root execution and fresh output required')
    out=(ROOT/a.output).resolve();require(out.is_relative_to((ROOT/'var').resolve()) and out!=(ROOT/'var').resolve() and not out.exists(),'Fresh var output required')
    out.mkdir(parents=True,exist_ok=False);run=Run(a,source,reference,out);run.save();result=run.execute()
    print(json.dumps({k:run.report.get(k) for k in ('status','collection_confirmed','pet_recalled','stop_reason','ended_offline','root_action_required')}));return result


if __name__=='__main__':raise SystemExit(main())
