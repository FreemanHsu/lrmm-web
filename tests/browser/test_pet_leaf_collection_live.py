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


# T1019 is an opt-in policy over the existing T618/T613 driver. The default
# functions/classes above intentionally retain their original AST.
SUMMON='/api/pets/summon'
GROWTH_INPUTS=('growth_baseline_report','growth_baseline_proof','offline_state')
GROWTH_EXTRA=('synthesis_techniques','synthesis_techniques_complete')


def growth_hashes():
    return dict(hashes(),**{p:sha(ROOT/p) for p in
        ('tests/unit/test_slot2_growth_live_driver.py','docs/tasks/T1019-slot2-growth-mode.md',*GROWTH_HISTORY_PINS)})



GROWTH_HISTORY_PINS={
    'docs/evidence/t618-pet-leaf-actual01/report.json':'0d30bafbd831be97158bdb076b8646be7ed2525442fdcd3fd3682c33393a4ffd',
    'docs/evidence/t618-pet-leaf-actual01/transition-packets.ndjson':'507157a2ef09fd8deb2b706e359f8728130fcea6d511f9307dac9664dd37d952',
    'docs/evidence/t618-root-verification-01.json':'5c365ae86dc79f427a9a6ac96492fdec77302a649f544b4087f49afaaa770dd9'}
_original_growth_offline=q.offline


def growth_offline(s,epoch,*,attempt=None,zones=0,retry=0):
    # Mode-local hook; normal T613/T618 offline behavior remains untouched.
    if attempt is not None or s['transport']['last_close'] is None:
        return _original_growth_offline(s,epoch,attempt=attempt,zones=zones,retry=retry)
    require(type(s['retry']) is int and s['retry']>=0,'Exact nonnegative retained retry required')
    _original_growth_offline(s,epoch,attempt=epoch-1,zones=1,retry=s['retry'])


def growth_history_waypoint():
    from entry import entity_entry
    for path,value in GROWTH_HISTORY_PINS.items():require(sha(ROOT/path)==value,'Pinned historical navigation source changed')
    report=read(ROOT/'docs/evidence/t618-pet-leaf-actual01/report.json')
    proof=read(ROOT/'docs/evidence/t618-root-verification-01.json')
    source='8c865dd3296d0e931e6bf00ab449e423f9101473'
    require(report['source_commit']==proof['source_commit']==source and
        proof['status']=='verified_pet_kill_growth_and_unpicked_leaf' and proof['pet_attack_verified'] is True
        and proof['report_sha256']==GROWTH_HISTORY_PINS['docs/evidence/t618-pet-leaf-actual01/report.json']
        and proof['raw_sha256']==GROWTH_HISTORY_PINS['docs/evidence/t618-pet-leaf-actual01/transition-packets.ndjson'],
        'Independent historical pet197 root review required')
    binding=report['fights'][0]['target'];entity=binding['entity']
    raw=[json.loads(line) for line in (ROOT/'docs/evidence/t618-pet-leaf-actual01/transition-packets.ndjson').read_text().splitlines()]
    rows=[r for r in raw if r['epoch']==binding['epoch'] and r['received_ms']==entity['received_ms']]
    require(binding['epoch']==226 and len(rows)==1,'Unique original historical entry required')
    decoded=entity_entry(bytes.fromhex(rows[0]['data']))
    require(all(decoded[k]==entity[k] for k in ('key','resource','level','cell','target','hp','max_hp'))
        and decoded['resource']==197 and decoded['cell']==[189,126],'Original197 navigation cell differs')
    # Deliberately omit the historical entity ID/generation from runtime hints.
    return dict(map='023',cell=deepcopy(decoded['cell']),navigation_only=True,source_epoch=226,
        source_commit=source,source_sha256=deepcopy(GROWTH_HISTORY_PINS),source='original197_entry_cell')


def growth_search_goals(s):
    goals=q.layer4_goals(s)
    if goals:return goals,dict(source='current_collision_layer4',navigation_only=True,goals=deepcopy(goals))
    hint=growth_history_waypoint()
    require(s['world']['map']==hint['map'],'Historical hint cannot change map')
    return [deepcopy(hint['cell'])],hint


def growth_recall_sequence(before,after,events,raw):
    # BC/BD are accepted only after both complete reducers prove every field.
    growth_raw_proof(after,events,raw)
    growth_assets(growth_reference(before),after,events)
    rows=[e for e in q.current_events(after,events) if e['id']>before['last_event_id'] and e['type']=='owner_pets']
    opcodes=[e['opcode'] for e in rows]
    require(all(op in (0xbc,0xbd,0x53,0x8e,0x67) for op in opcodes)
        and [op for op in opcodes if op not in (0xbc,0xbd)]==[0x53,0x8e,0x67],
        'Unique ordered53/8E/new67 with fully proved BC/BD only required')
    return dict(opcodes=opcodes,control_chain=[0x53,0x8e,0x67],full_raw_and_asset_replay=True)

def growth_reference(s):
    value={k:deepcopy(s['world'][k]) for k in (*FIELDS,*GROWTH_EXTRA)}
    value['_section44']=deepcopy(s['world']['initial_sections'].get('0x44'))
    value['_event_floor']=s['last_event_id'];value['_roster_revision']=s['world']['pet_roster_revision']
    return value


def growth_scope(s,*,pocket=False,resume=False):
    w=s['world'];p=w['player']
    require(s['mode']=='standalone' and s['ready'] and s['phase']=='online' and s['connected']
        and s['pending'] is None and w['map']=='023' and p['name']=='1707120702' and p['type']==0
        and all(w[k] is True for k in (*FIELDS[-3:],'synthesis_techniques_complete')),
        'Fresh complete slot2/map023 context required')
    require(len(w['pets'])==6 and not w['pickup_pending'] and w['inventory_operation'] is None,
        'Six pets and no pending economic action required')
    if pocket:
        require(set(w['pets'])=={'1:'+str(i) for i in range(6)},'Fresh six pocket pets, no active required')
        for row in w['pets'].values():packet_row(row)
        pet=w['pets']['1:1']
        require(pet['resource']==208 and pet['variant']==0 and type(pet['level']) is int and 16<=pet['level']<=25
            and pet['hp']==pet['max_hp']>0,'Fresh full-health pocket1/resource208/Lv16..25 required')
        require(w['pets']['1:5']['resource']==278 and w['pets']['1:5']['level']==35
            and w['pets']['1:5']['variant']==1,'Preserved pocket5/278/Lv35/state1 required')
        require(not w['combat']['target'] and p['hp']==p['max_hp']>0,'Peaceful full-health owner required')
    if resume:
        require(set(w['pets'])=={'0:0','1:0','1:2','1:3','1:4','1:5'} and not w['combat']['target'],
            'Recall-only requires peaceful current active0 and fixed five-pocket layout')
        pet=w['pets']['0:0']
        require(pet['resource']==208 and pet['variant']==0 and type(pet['level']) is int and 16<=pet['level']<=25,
            'Recall-only requires current ordinary208 in active0')
        require(w['pets']['1:5']['resource']==278 and w['pets']['1:5']['level']==35 and w['pets']['1:5']['variant']==1,
            'Protected278 pocket5 differs')
        for subject in (p,pet):
            require(len(subject['stats'])==14 and all(type(v) is int for v in subject['stats'])
                and subject['hp']==subject['stats'][10] and subject['max_hp']==subject['stats'][12]
                and 0<=subject['stats'][10]<=subject['stats'][12] and 0<=subject['stats'][11]<=subject['stats'][13],
                'Current original HP/MP must remain within unchanged maxima')
        require(p['hp']>0 and p.get('status')!=1,'Living current owner required for recall-only')
    for key in ('experience','base_experience','next_experience'):
        require(type(p.get(key)) is str and re.fullmatch('0|[1-9][0-9]*',p[key])
            and int(p[key])<=0xffffffffffffffff,'Fresh exact owner u64 growth fields required')


def growth_baseline(report,proof,a):
    if getattr(a,'resume_recall_only',False):return growth_recall_baseline(report,proof,a)
    require(re.fullmatch('[0-9a-f]{40}',a.growth_baseline_source_commit or '') is not None
        and report['source_commit']==a.growth_baseline_source_commit,'Complete baseline source SHA required')
    rows=[r['state'] for r in report['steps'] if r['step']==a.growth_baseline_step]
    require(len(rows)==1,'Unique explicit full baseline step required');s=rows[0]
    expected=dict(status='verified_slot2_growth_baseline',report_sha256=a.growth_baseline_report_sha256,
        source_commit=a.growth_baseline_source_commit,baseline_step=a.growth_baseline_step,
        baseline_state_sha256=digest(s),full_other_assets_verified=True)
    require(all(proof.get(k)==v for k,v in expected.items()) and report['actual_game_server'] is True
        and report['synthetic_events'] is False and report['ended_offline'] is True
        and report['normal_close_verified'] is True and not report['errors'],'Independent root baseline review required')
    growth_scope(s,pocket=True)
    return growth_reference(s)


def growth_preflight(a):
    source=growth_hashes();current=q.head()
    require(re.fullmatch('[0-9a-f]{40}',a.source_commit or '') is not None
        and a.source_commit==a.loaded_gateway_commit==current and a.source_digest==digest(source),'Frozen loaded source differs')
    for name in (*GROWTH_INPUTS,'root_lease'):
        require(sha(Path(getattr(a,name)).resolve())==getattr(a,name+'_sha256'),'Exact input SHA required: '+name)
    ref=growth_baseline(read(Path(a.growth_baseline_report)),read(Path(a.growth_baseline_proof)),a)
    fresh=read(Path(a.offline_state));growth_offline(fresh,a.before_epoch)
    a.initial_retry=fresh['retry'];a.initial_owned_close=deepcopy(fresh['transport']['last_close'])
    lease=read(Path(a.root_lease));expected=dict(owner='root',status='active',character='1707120702',slot=2,
        source_commit=current,loaded_gateway_commit=current,gateway_pid=a.gateway_pid,
        before_offline_epoch=a.before_epoch,offline_state_sha256=a.offline_state_sha256,
        account_ref='configured test account (not emitted)')
    require(a.exclusive_root_lease and type(a.gateway_pid) is int and a.gateway_pid>1
        and all(lease.get(k)==v for k,v in expected.items()) and 'T1019' in lease.get('purpose','')
        and bool(lease.get('expected_end')),'Current exclusive T1019 root lease required')
    if a.initial_owned_close is not None:
        require(lease.get('before_owned_close')==a.initial_owned_close,'Root lease must bind exact previous owned close')
    raw=Path(a.growth_raw_capture).resolve()
    require(raw.is_file() and not raw.is_symlink(),'Existing normal root RX capture required')
    return source,ref


def growth_pet_ledger(reference,s,events,*,floor=0,initial_revision=None):
    # The only new conversion is pocket1 -> active0 -> actual first empty1.
    # Combat updates still use T618's full-field projection reducer.
    pets=deepcopy(reference);retired={};revision=initial_revision;sequence=None
    for e in q.current_events(s,events):
        if e['id']<=floor or e['type']!='owner_pets':continue
        require(type(e.get('sequence')) is int and (sequence is None or e['sequence']>sequence)
            and e['revision']==revision+1,'Contiguous actual pet lifecycle required')
        op=e['opcode'];candidate=e['pets']
        if op in (0x8f,0x8e):
            if op==0x8f:
                require('1:1' in pets and '0:0' not in pets and not retired,'Single fresh pocket1 summon required')
                old=pets.pop('1:1');key='0:0';storage,slot=0,0
            else:
                require('0' in retired and '0:0' not in pets,'Recall must follow53')
                old=retired.pop('0');slot=next(i for i in range(20) if '1:'+str(i) not in pets)
                require(slot==1,'This fixed six-pet layout must recall to current first empty1')
                key='1:'+str(slot);storage=1
            row=candidate[key];new=deepcopy(old)
            new.update(storage=storage,slot=slot,equipment_durations=deepcopy(row['equipment_durations']),
                generation=row['generation'],projection_revision=old['projection_revision']+1,provenance='conversion',stats_current=False)
            require(row['generation']>old['generation'],'Conversion must advance generation')
            if (new['origin']['storage'],new['origin']['slot'])==(storage,slot):
                new.update(record_hex=new['origin']['record_hex'],raw_hash=new['origin']['raw_hash'])
            else:new.pop('record_hex',None);new.pop('raw_hash',None)
            pets[key]=new;require(pets==candidate,'Conversion altered unrelated pet fields')
        elif op==0x67:
            require('1:1' in pets and pets['1:1']['provenance']=='conversion','Only recalled fresh67 allowed')
            row=candidate['1:1'];packet_row(row)
            require(_record_matches(projection(pets['1:1']),projection(row))
                and row['generation']>pets['1:1']['generation'],'Fresh recall67 differs from proved current projection')
            pets['1:1']=deepcopy(row);require(pets==candidate,'Other pets changed during recall67')
        else:pets=apply_pet_event(pets,retired,e,None)
        revision=e['revision'];sequence=e['sequence']
    require(revision==s['world']['pet_roster_revision'] and pets==s['world']['pets'],
        'Current roster lacks complete ordered pet evidence')
    return pets


def growth_expected_post(path,s,epoch,body,plan=None,enemy=None,drop=None):
    if path in (SUMMON,RECALL):
        require(s['epoch']==epoch and s['ready'] and s['phase']=='online' and s['pending'] is None
            and not s['world']['combat']['target'] and not s['world']['pickup_pending'],'Peaceful current pet intent required')
        if path==SUMMON:
            growth_scope(s,pocket=True)
            return dict(epoch=epoch,request_id=body.get('request_id'),pocket_slot=1,active_slot=0,
                expected_source=deepcopy(s['world']['pets']['1:1']),expected_target=None)
        require('0:0' in s['world']['pets'],'Current active0 required')
        return dict(epoch=epoch,request_id=body.get('request_id'),active_slot=0,expected_source=deepcopy(s['world']['pets']['0:0']))
    require(path!=PICKUP,'Growth mode never picks up')
    result=original_expected(path,s,epoch,body,plan,enemy,drop)
    if path==MOVE:result['actors']=deepcopy(plan['actors'])
    if path==ATTACK:
        pet=s['world']['pets']['0:0']
        require(pet['resource']==208 and pet['variant']==0 and pet['hp']>pet['max_hp']/2,'Current healthy active208 required')
        result.update(actor=0,generation=pet['generation'])
    return result


class GrowthBudget(q.Budget):
    def __init__(self,max_kills=1):
        super().__init__();require(type(max_kills) is int and 1<=max_kills<=3,'One to three kills only')
        self.max_kills=max_kills;self.settled=0

    def claim(self,path,body,expected,*,token=None):
        try:
            require(path!=PICKUP,'No pickup in growth mode')
            if path in (SUMMON,RECALL,ATTACK):
                require(not self.poisoned and body==expected and self.counts.get(SELECT)==1
                    and not self.counts.get(RESYNC) and not self.counts.get(LOGOUT),'Current one-shot pre-recovery intent required')
                n=self.counts.get(path,0)
                if path==ATTACK:
                    require(self.counts.get(SUMMON)==1 and not self.counts.get(RECALL) and n<self.max_kills
                        and n==self.settled and token is not None and token not in self.targets,'Only new target after settled previous attack')
                    self.targets.add(token)
                else:
                    require(n==0 and (path==SUMMON and not self.counts.get(ATTACK) or path==RECALL and self.counts.get(SUMMON)==1),
                        'Single summon and single recall only')
                    rid=body.get('request_id');require(type(rid) is str and re.fullmatch('[A-Za-z0-9_-]{1,80}',rid)
                        and rid not in self.ids,'Unique pet intent ID required');self.ids.add(rid)
                self.counts[path]=n+1;return
            if path==MOVE:require(self.counts.get(MOVE,0)<24,'Total24 navigation segments')
            if path==RESYNC:require(self.counts.get(RECALL)==1,'Save observation only after one recall')
            super().claim(path,body,expected,token=token)
        except Exception:self.poisoned=True;raise


def growth_raw_proof(s,events,rows):
    """Match received bytes to SSE in order, independently replay every pet event.

    The caller supplies root's existing sanitized RX capture. No capture setup,
    auth/private TX, body manufacture, or packet sending occurs here.
    """
    from pet_lifecycle import PetLifecycle
    from player_growth import player_growth_notice
    from pet_growth import parse_pet_growth
    from skills import skill_points
    from gameplay import attack_event
    from entry import map_entry
    wire=[r for r in rows if r.get('epoch')==s['epoch'] and r.get('direction','receive')=='receive'
        and r.get('role','zone')=='zone' and r['received_ms']<=s['bridge_ms']]
    current=q.current_events(s,events);life=PetLifecycle(s['epoch']);last=-1;ledger=[]
    for e in current:
        if e['type'] not in ('owner_pets','player_growth','player_stats','gold','combat'):continue
        if e['type']=='gold' and not any(bytes.fromhex(r['data'])[0]==0xbe and r['received_ms']==e.get('received_ms') for r in wire):continue
        matches=[(i,r) for i,r in enumerate(wire) if r['received_ms']==e.get('received_ms')]
        require(len(matches)==1,'Unique captured RX body required for actual SSE timestamp');i,r=matches[0];b=bytes.fromhex(r['data'])
        require(i>last,'Received mutation order differs from SSE');last=i
        if e['type']=='owner_pets':
            require(b[0]==e['opcode'],'Pet raw opcode differs')
            if b[0]==0x6e:
                identity=int.from_bytes(b[1:3],'little')
                require(identity&8191==s['world']['player']['entity_id'] and identity>>13==0,'Only current owned active0 state')
                life.observe_state(0,b[3],s['epoch'],e['sequence'])
            else:life.apply(b,s['epoch'],e['sequence'])
            require(life.snapshot()['revision']==e['revision'] and _rows(life.snapshot()['records'])==e['pets'],
                'Original pet body replay differs from full SSE projection')
        elif e['type']=='player_growth':
            value=player_growth_notice(b);require(value is not None and all(e.get(k)==v for k,v in value.items()),'Original owner growth differs')
        elif e['type']=='player_stats':
            require(b[:2]==b'\xbc\x03' and len(b)==33,'Original full owner BC required')
            value=dict(stats=list(q.struct.unpack_from('<14H',b,2)),free_points=int.from_bytes(b[30:32],'little'),budget=b[32])
            require(all(e.get(k)==v for k,v in value.items()),'Owner BC differs')
        elif e['type']=='combat':
            value=attack_event(b,s['world']['player']['entity_id'])
            require(all(e.get(k)==v for k,v in value.items()),'Original ordinary combat differs')
        else:require(b[0]==0xbe and len(b)==5 and int.from_bytes(b[1:],'little')==e['gold'],'Original BE differs')
        item=dict(event_id=e['id'],received_ms=r['received_ms'],opcode=b[0],data=b.hex())
        if b[0]==0xb8 and b[1]<3:item['reserved_hex']=parse_pet_growth(b)['reserved_hex']
        ledger.append(item)
    require(_rows(life.snapshot()['records'])==s['world']['pets'],'Raw lifecycle final roster differs')
    entries=[r for r in wire if bytes.fromhex(r['data'])[0]==0x66]
    require(len(entries)==1,'One original fresh66 per epoch required')
    raw_player=map_entry(bytes.fromhex(entries[0]['data']),entries[0]['received_ms'])['player']
    # Independently fold all owner fields from fresh66 and original bodies.
    owner=deepcopy(raw_player);owner.update(hp=owner['stats'][10],max_hp=owner['stats'][12])
    for r in wire:
        b=bytes.fromhex(r['data']);op=b[0]
        if op in (0xb6,0xb8) and b[1]==3:owner.update(player_growth_notice(b))
        elif op==0xbc and b[1]==3:
            require(len(b)==33,'Complete original owner BC required')
            owner.update(stats=list(q.struct.unpack_from('<14H',b,2)),free_points=int.from_bytes(b[30:32],'little'),budget=b[32])
            owner.update(hp=owner['stats'][10],max_hp=owner['stats'][12])
        elif op==0xbd and b[1]==3:
            require(len(b)==5 and b[2]<14,'Complete original owner BD required')
            owner['stats'][b[2]]=int.from_bytes(b[3:5],'little')
            if b[2]==10:owner['hp']=owner['stats'][10]
            if b[2]==12:owner['max_hp']=owner['stats'][12]
        elif op==0xbe:
            require(len(b)==5,'Complete original BE required');owner['gold']=int.from_bytes(b[1:],'little')
        elif op==0x6e and int.from_bytes(b[1:3],'little')==(3<<13|owner['entity_id']):
            require(len(b)==11,'Complete owner6E required');owner['status']=b[3]
            if b[3]==1:owner['hp']=0
    require(all(s['world']['player'].get(k)==v for k,v in owner.items() if k!='cell'),
        'Fresh66 plus original B6/B8/BC/BD/BE/6E differs from owner projection')
    # Every 46/SP value is matched in wire order, including initial entry.
    actual=[skill_points(bytes.fromhex(r['data'])) for r in wire if bytes.fromhex(r['data'])[0]==0x46]
    observed=[e['skill_points'] for e in current if e['type']=='skills_state' and e.get('skill_points') is not None]
    compact=lambda values:[v for i,v in enumerate(values) if i==0 or values[i-1]!=v]
    require(actual and compact(actual)==compact(observed) and actual[-1]==s['world']['skill_points'],'Original46/SP chain missing or differs')
    states=[]
    for r in wire:
        b=bytes.fromhex(r['data'])
        if b[0]!=0x6e:continue
        require(len(b)==11,'Complete original6E required')
        identity=int.from_bytes(b[1:3],'little')
        states.append(dict(key=str(identity>>13)+':'+str(identity&8191),status=b[3],cell=list(b[4:6])))
    require(states==[{k:e[k] for k in ('key','status','cell')} for e in current if e['type']=='entity_state'],
        'Original6E state/death order differs from SSE')
    return dict(ledger=ledger,original66_player=raw_player,original46_values=actual,original6E_states=states,
        pet_b8_reserved_are_not_free_points=True)


def growth_health(reference,s,events):
    owner_hp=reference['player']['hp'];pet_stop=False
    for e in q.current_events(s,events):
        if e['id']<=reference.get('_event_floor',0):continue
        if e['type']=='combat' and e.get('target')=='3:'+str(s['world']['player']['entity_id']) and e.get('damage',0)>0:
            return 'owner_first_damage_stop'
        if e['type'] in ('vitals','player_stats','player_growth') and e.get('actor_kind')==3:
            hp=e.get('value') if e['type']=='vitals' and e.get('index')==10 else e.get('hp')
            if hp is not None:
                if hp<owner_hp:return 'owner_first_damage_stop'
                owner_hp=hp
        if e['type']=='owner_pets':
            pet=e['pets'].get('0:0')
            if pet and (pet['hp']<=pet['max_hp']/2 or pet.get('variant')==1):pet_stop=True
    if not q.healthy(s):return 'owner_half_health_or_death_stop'
    pet=s['world']['pets'].get('0:0')
    if pet_stop or pet and (pet['hp']<=pet['max_hp']/2 or pet.get('variant')==1):return 'pet_half_health_or_death_stop'
    return None


def growth_assets(reference,s,events=(),*,pocket=None):
    """Apply actual SSE values in received order; bounded batch gates rewards."""
    w=s['world'];a={k:deepcopy(reference[k]) for k in FIELDS};b={k:deepcopy(w[k]) for k in FIELDS}
    require(w['map'] in q.GATES and all(w[k] is True for k in FIELDS[-3:])
        and [m['slot'] for m in s['latest']].count(0)==1,'Complete selected-player snapshots required')
    require(all(w[k]==reference[k] for k in GROWTH_EXTRA) and w['initial_sections'].get('0x44')==reference['_section44'], 'Techniques or original44 changed')
    floor=reference.get('_event_floor',0);rows=[e for e in q.current_events(s,events) if e.get('id',0)>floor]
    a['pets']=growth_pet_ledger(a['pets'],s,events,floor=floor,initial_revision=reference.get('_roster_revision'))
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
    if pocket is not None:require(pocket==a['inventory']['pocket'], 'No inventory override in growth mode')
    for value in (a,b):
        value.pop('map')
        for key in ('cell','entity_id'):value['player'].pop(key)
    require(a==b,'Full assets differ from actual ordered server field evidence; cleanup only')
    if batch and not batch['complete']:raise SettlementPending(batch)
    return {k:deepcopy(w[k]) for k in FIELDS}



def growth_combat_paths(s,goal,binding=None):
    if binding is None:
        candidates=[e for e in s['world']['entities'].values() if e.get('kind')==4 and e.get('resource')==197 and e.get('cell')==goal]
        require(len(candidates)==1,'Unique current197 at dispatch goal required')
        binding=q.target(s,candidates[0]['key'],())
    e=q.target(s,binding['entity']['key'],(),binding)['entity']
    end=e.get('target',e['cell'])
    require(type(end) is list and len(end)==2,'Actual moving target C/T required')
    return dict(cell=combat_paths(s,e['cell']),target=combat_paths(s,end),entity=deepcopy(e))

def growth_differences(before,after,path=''):
    if type(before) is dict and type(after) is dict:
        return [v for k in sorted(set(before)|set(after)) for v in growth_differences(before.get(k),after.get(k),path+'/'+k)]
    if before!=after:return [dict(path=path,before=deepcopy(before),after=deepcopy(after))]
    return []


def growth_recall_baseline(report,proof,a):
    require(re.fullmatch('[0-9a-f]{40}',a.growth_baseline_source_commit or '') is not None
        and report['source_commit']==a.growth_baseline_source_commit,'Complete recall baseline source required')
    rows=[r['state'] for r in report['steps'] if r['step']==a.growth_baseline_step]
    require(len(rows)==1,'Unique full active recall baseline required');s=rows[0]
    expected=dict(status='verified_slot2_recall_baseline',report_sha256=a.growth_baseline_report_sha256,
        source_commit=a.growth_baseline_source_commit,baseline_step=a.growth_baseline_step,
        baseline_state_sha256=digest(s),terminal_state_sha256=digest(report['terminal_state']),
        full_other_assets_verified=True,raw_replay_verified=True,normal_close_verified=True,
        allow_current_vitals_for_recall_only=True,
        allowed_vital_fields={'owner':['hp','stats[10]','stats[11]'],'active0_208':['hp','stats[10]','stats[11]']})
    require(all(proof.get(k)==v for k,v in expected.items()) and report['actual_game_server'] is True
        and report['synthetic_events'] is False and report['ended_offline'] is True and not report['errors'],
        'Independent root signed recall-only baseline and exact vital allowance required')
    terminal=report['terminal_state']
    _original_growth_offline(terminal,s['epoch']+1,attempt=s['epoch'],zones=1,retry=s['retry'])
    growth_scope(s,resume=True)
    value=growth_reference(s);value['_saved_cells']=q.saved_path(owner_only(s))
    return value


def growth_resume_entry(reference,s):
    """Permit only root-authorized current HP/MP observations, never a repair.

    All other functional fields and unproved original bytes remain exact.
    The source for a later recall is the independently decoded fresh67.
    """
    growth_scope(s,resume=True);expected=deepcopy(reference);differences=[]
    old_pets=reference['pets'];new_pets=s['world']['pets']
    require(set(old_pets)==set(new_pets)=={'0:0','1:0','1:2','1:3','1:4','1:5'},'Same fixed active0/five-pocket layout required')
    for key,old in old_pets.items():
        new=new_pets[key];packet_row(new)
        if key!='0:0':
            q.validate_pet(key,old);q.validate_pet(key,new)
            require(q.matches_transfer_record(old['record_hex'],new['record_hex']),'Other pocket raw bytes changed')
            a=deepcopy(old);b=deepcopy(new)
            for row in (a,b):
                for field in ('generation','origin','record_hex','raw_hash'):row.pop(field)
            require(a==b,'Other pocket functional fields changed')
        else:
            a=projection(old)['projection']['view'];b=projection(new)['projection']['view']
            raw_old=bytes.fromhex(old['origin']['record_hex']);raw_new=bytes.fromhex(new['record_hex'])
            allowed={0,1,30,*range(35,61),*range(62,90),100,*range(96,100)}
            require(all(raw_old[i]==raw_new[i] for i in range(120) if i not in allowed),
                'Active fresh67 changed unproved identity/equipment/budget bytes')
            for field in ('hp','stats'):
                if a[field]!=b[field]:differences.append(dict(subject='active0_208',field=field,before=deepcopy(a[field]),after=deepcopy(b[field])))
            a['hp']=b['hp'];a['stats'][10:12]=b['stats'][10:12]
            require(a==b,'Active growth/max stats/identity/equipment changed outside current HP/MP')
    expected['pets']=deepcopy(new_pets)
    old=expected['player'];new=s['world']['player']
    for field in ('hp','stats'):
        if old[field]!=new[field]:differences.append(dict(subject='owner',field=field,before=deepcopy(old[field]),after=deepcopy(new[field])))
    old['hp']=new['hp'];old['stats'][10:12]=new['stats'][10:12]
    expected['_event_floor']=s['last_event_id'];expected['_roster_revision']=s['world']['pet_roster_revision']
    growth_assets(expected,s)
    require(s['world']['player']['cell'] in reference['_saved_cells'],'Fresh owner outside last proved native saved path')
    return differences


class RecallOnlyBudget(GrowthBudget):
    def claim(self,path,body,expected,*,token=None):
        try:
            require(path in (LOGIN,SELECT,RECALL,RESYNC,LOGOUT),'Recall-only forbids every combat/navigation/consumption intent')
            if path==RECALL:
                require(not self.poisoned and body==expected and self.counts.get(SELECT)==1
                    and not any(self.counts.get(p) for p in (RECALL,RESYNC,LOGOUT)), 'One recall from fresh active source only')
                rid=body.get('request_id');require(type(rid) is str and re.fullmatch('[A-Za-z0-9_-]{1,80}',rid)
                    and rid not in self.ids,'Unique recall ID required')
                self.ids.add(rid);self.counts[RECALL]=1;return
            super().claim(path,body,expected,token=token)
        except Exception:self.poisoned=True;raise


class GrowthRun(Run):
    def __init__(self,a,source,reference,out):
        # Call the existing session engine directly: no historical preparation.
        a.route_source_commit=a.growth_baseline_source_commit
        q.Run.__init__(self,a,source,reference,out)
        self.retry=getattr(a,'initial_retry',0)
        self.resume_only=getattr(a,'resume_recall_only',False)
        self.budget=RecallOnlyBudget() if self.resume_only else GrowthBudget(a.max_kills);self.raw=Path(a.growth_raw_capture).resolve()
        self.raw_offset=self.raw.stat().st_size;self.health_reason=None
        self.report.update(tool='T1019',mode='slot2-growth-only',max_kills=a.max_kills,
            baseline_source_commit=a.growth_baseline_source_commit,baseline_step=a.growth_baseline_step,
            pet_summoned=False,pet_recalled=False,growth_save_verified=False,raw_capture_start_offset=self.raw_offset,
            limits=['One pocket1/208 summon, 1..3 current197 attacks, 24 total joint navigation segments.',
                '20 seconds per single attack plus at most2 seconds read-only settlement;600 seconds including close.',
                'Digit2 selects only active0; no pickup, potion, revival, skill, allocation or gate.',
                'First owner damage, any half-health/death, unknown settlement or asset difference stops new combat.',
                'One normal recall53/8E/new67 and at most one owned resync; persistence differences are not repaired.'])
        self.report.pop('route_source_commit');self.report.pop('partial_source_commit')
        if self.resume_only:
            self.health_reason=growth_health(reference,dict(world=reference,epoch=0,last_event_id=0),())
            self.report.update(mode='resume-recall-only',max_kills=0,recall_only_completed=False,
                limits=['Current root-reviewed active208 only; zero attack/move/stop/summon/pickup/skill/consumption.',
                    'Optional0..120 seconds read-only natural HP/MP observation; no inferred healing.',
                    'One recall and one owned resync then normal logout; current vital differences remain explicit, never repaired.'])

    def raw_rows(self):
        require(self.raw.is_file() and self.raw.stat().st_size>=self.raw_offset,'Original RX capture truncated')
        with self.raw.open('rb') as f:
            f.seek(self.raw_offset);data=f.read()
        # A writer may currently be appending one final line; never invent it.
        return [json.loads(line) for line in data[:data.rfind(b'\n')+1].splitlines() if line]

    def sync_growth_events(self,s,stage):
        """One bounded read-only barrier with observable diagnostics; no RAF assumption."""
        until=min(self.end,time.monotonic()+3)
        observation=dict(stage=stage,epoch=s['epoch'],required_event_id=s['last_event_id'],complete=False)
        self.report['observer_sync']=observation;self.safe_save()
        while True:
            state=self.page.evaluate('''() => ({observed_event_id:window.t613LastSeen||0,
                ready_state:window.t613Observer?.readyState??null,overflow:!!window.t613Overflow})''')
            observation.update(state)
            require(state['overflow'] is False,'SSE evidence overflow; no continuation')
            if state['observed_event_id']>=s['last_event_id']:
                self.collect();observation.update(complete=True,stage=stage+'_complete');return
            if time.monotonic()>=until:
                observation['stage']=stage+'_timeout';self.safe_save();raise q.Partial('sse_evidence_barrier_timeout')
            self.page.wait_for_timeout(100)

    def inspect(self,s):
        wait_deadline=None
        while True:
            self.sync_growth_events(s,'growth_inspect')
            self.report['inspection_stage']='raw_and_full_assets'
            try:
                require(not self.report['errors'] and time.monotonic()<self.end,'Browser error/deadline; cleanup only')
                require(s['mode']=='standalone' and s['epoch']==self.epoch and s['retry']==self.retry and s['phase']=='online'
                    and s['ready'] is True and s['connected'] is True and s['pending'] is None,'Exact owned ready context required')
                self.report['raw_current_proof']=growth_raw_proof(s,self.report['events'],self.raw_rows())
                growth_assets(self.reference,s,self.report['events'],pocket=self.pocket)
            except SettlementPending as pending:
                remaining=(pending.batch['deadline_ms']-s['bridge_ms'])/1000
                if wait_deadline is None:wait_deadline=min(self.end,time.monotonic()+min(2,remaining))
                require(remaining>0 and time.monotonic()<wait_deadline,'Incomplete settlement exceeded read-only wait')
                self.report.setdefault('settlement_waits',[]).append(dict(state_event_id=s['last_event_id'],batch=pending.batch))
                self.save();self.page.wait_for_timeout(min(100,max(1,remaining*1000)));s=self.state();continue
            except AssertionError:
                self.report.setdefault('first_asset_failure',dict(state=deepcopy(s),reference=deepcopy(self.reference),
                    expected_pocket=deepcopy(self.pocket),captured_event_count=len(self.report['events']),
                    captured_last_event_id=max((e.get('id',0) for e in self.report['events']),default=0)))
                self.safe_save();raise
            q.collision(s);op=s['world'].get('inventory_operation')
            require(not op or op.get('prior_session') or op['status'] not in ('unconfirmed','conflict') and not op.get('recovery_required'),
                'Unknown economic outcome: close only, never retry')
            self.audit(s)
            require(not any(e['type']=='attack_requested' and e.get('actor')!=0 for e in q.current_events(s,self.report['events'])),
                'Only actual actor0 attack requests allowed')
            health=growth_health(self.reference,s,self.report['events'])
            self.health_reason=health if health and health.startswith('owner_') else self.health_reason or health
            self.report['inspection_stage']='complete';return s

    def wait_natural_full(self):
        seconds=self.args.wait_natural_full_seconds;started=time.monotonic();until=min(self.end-30,started+seconds)
        before=self.inspect(self.state());self.snapshot('before_natural_wait',before);counts=deepcopy(self.budget.counts)
        reason='timeout';s=before
        while True:
            s=self.inspect(self.state());pet=s['world']['pets']['0:0'];owner=s['world']['player']
            if pet.get('variant')==1 or owner.get('status')==1 or owner['hp']<=0:reason='actual_death_stop';break
            if not self.resume_only and (owner['hp']<owner['max_hp'] or
                self.health_reason and self.health_reason.startswith('owner_')):reason='actual_owner_damage_stop';break
            if pet['hp']==pet['max_hp'] and pet['stats'][11]==pet['stats'][13]:reason='actual_full_hp_mp';break
            if time.monotonic()>=until:break
            self.page.wait_for_timeout(100)
        require(self.budget.counts==counts,'Natural waiting must send zero POST')
        self.report['natural_wait']=dict(seconds_limit=seconds,elapsed_seconds=time.monotonic()-started,reason=reason,
            before=deepcopy(before),after=deepcopy(s),zero_POST=True,healing_inferred=False)
        self.snapshot('after_natural_wait',s)

    def close_normal(self):
        super().close_normal()
        self.report['normal_close_verified']=True;self.save()

    def resume_recall(self):
        # Existing active pet only; no stop/move/attack/summon/consumption.
        self.wait_natural_full()
        try:self.recall();self.recover();self.close_normal()
        except q.Partial as e:
            self.report['stop_reason']=str(e);self.cleanup()
        changed=bool(self.report.get('initial_current_vital_differences'))
        if changed:self.report['growth_save_verified']=False
        complete=bool(self.report['pet_recalled'] and self.report.get('recovery',{}).get('verified') and self.report['ended_offline'])
        self.report.update(status='passed' if complete and not changed else 'partial',recall_only_completed=complete,
            stop_reason=self.report.get('stop_reason') or ('recall_closed_with_current_vital_differences' if changed else 'recall_only_closed'),
            owner_health_stop=self.health_reason,kills_verified=0,collection_confirmed=False,quest_completed=False)
        self.save()

    def audit(self,s):
        value=deepcopy(s)
        for path,opcode in ((SUMMON,0x8d),(RECALL,0x8c)):
            actual=value['packet_counts'].pop('zone:send:'+str(opcode),0)
            require(actual==sum(r['path']==path and r.get('attempt')==self.attempt for r in self.report['requests']),
                'Actual pet command count differs from unique intent')
        q.Run.audit(self,value)

    def entry(self,s,*,initial=False):
        growth_scope(s,pocket=initial and not self.resume_only,resume=initial and self.resume_only)
        self.sync_growth_events(s,'growth_entry')
        self.report['raw_current_proof']=growth_raw_proof(s,self.report['events'],self.raw_rows())
        if initial and self.resume_only:
            try:self.report['initial_current_vital_differences']=growth_resume_entry(self.reference,s)
            except AssertionError:
                self.report['initial_resume_comparison_failure']=dict(expected=deepcopy(self.reference),actual=deepcopy(s));self.save();raise
        elif initial:
            original_cross(self.reference['pets'],s['world']['pets'])
            expected=deepcopy(self.reference);expected['pets']=deepcopy(s['world']['pets'])
            expected['_event_floor']=s['last_event_id'];expected['_roster_revision']=s['world']['pet_roster_revision']
            growth_assets(expected,s)
            require(s['world']['player']['cell']==self.reference['player']['cell'],'Fresh saved position differs')
        self.reference=growth_reference(s)
        for opcode in (102,104,67):require(s['packet_counts'].get('zone:receive:'+str(opcode))==1,'Fresh66/68/43 required')
        self.inspect(s);self.view(s);self.snapshot('entry_'+str(s['epoch']),s)

    def summon(self):
        s=self.inspect(self.state());growth_scope(s,pocket=True);self.panel('pets-panel')
        self.page.locator('#pet-summon-source').select_option('1');self.page.locator('#pet-summon-target').select_option('0')
        self.snapshot('before_pet_summon',s);self.economic_pending=True
        self.click('#pet-summon-confirm',SUMMON,s)
        body=next(r['body'] for r in reversed(self.report['requests']) if r['path']==SUMMON)
        after=self.wait(lambda v:(v.get('world',{}).get('pet_operation') or {}).get('request_id')==body['request_id']
            and v['world']['pet_operation']['status']!='pending',timeout=12)
        self.snapshot('pet_summon_result',after)
        expected=dict(kind='pet_summon',request_id=body['request_id'],epoch=s['epoch'],pocket_slot=1,
            active_slot=0,source_generation=body['expected_source']['generation'],status='confirmed')
        require(after['world']['pet_operation']==expected,'Single summon not confirmed; never retry')
        for direction,op in (('send',0x8d),('receive',0x8f)):
            key='zone:'+direction+':'+str(op);require(after['packet_counts'].get(key,0)==s['packet_counts'].get(key,0)+1,'Unique original8D/8F required')
        self.inspect(after)
        events=[e for e in q.current_events(after,self.report['events']) if e['id']>s['last_event_id'] and e['type']=='owner_pets']
        require([e['opcode'] for e in events][:2]==[0x8f,0xbc] and after['world']['pets']['0:0']['stats_current'],
            'Actual8F then fullBC required')
        self.economic_pending=False;self.report.update(pet_summoned=True,summon=dict(before=s,after=after,body=body,receipt=expected))
        self.reference=growth_reference(after);self.save()

    def candidates(self,s):
        result=[]
        for key in s['world']['entities']:
            try:binding=q.target(s,key,())
            except AssertionError:continue
            token=(s['epoch'],key,binding['entry_generation'])
            if token not in self.budget.targets:result.append(binding)
        return sorted(result,key=lambda b:sum(abs(b['entity']['cell'][i]-s['latest'][0]['target'][i]) for i in (0,1)))

    def approach_enemy(self,binding=None):
        # Reuse actual layer4 navigation hints, never historical spawn boxes
        # or an attack identity; dispatch still requires a fresh current197.
        seen=set();empty_until=min(self.end,time.monotonic()+3);goals=None;goal_index=0
        while len(seen)<3:
            s=self.inspect(self.state())
            if self.health_reason:raise q.Partial(self.health_reason)
            choices=[b for b in self.candidates(s) if (b['entity']['key'],b['entry_generation']) not in seen]
            if not choices:
                if not seen and time.monotonic()<empty_until:
                    self.page.wait_for_timeout(100);continue
                if goals is None:
                    goals,hint=growth_search_goals(s);self.report.setdefault('search_navigation_hints',[]).append(hint);self.save()
                while goal_index<len(goals) and max(abs(goals[goal_index][i]-s['latest'][0]['target'][i]) for i in (0,1))<=1:
                    goal_index+=1
                if goal_index>=len(goals):raise q.Partial('no_current197_in_finite_search')
                if self.budget.counts.get(MOVE,0)>=24:raise q.Partial('total_twentyfour_navigation_segments')
                self.walk(goals[goal_index]);continue
            binding=choices[0];seen.add((binding['entity']['key'],binding['entry_generation']))
            while True:
                s=self.inspect(self.state())
                if self.health_reason:raise q.Partial(self.health_reason)
                try:binding=q.target(s,binding['entity']['key'],(),binding)
                except AssertionError:break
                try:growth_combat_paths(s,binding['entity']['cell'],binding)
                except (AssertionError,q.subprocess.SubprocessError):pass
                else:return binding
                if self.budget.counts.get(MOVE,0)>=24:raise q.Partial('total_twentyfour_navigation_segments')
                self.walk(binding['entity']['cell'])
        raise q.Partial('three_current_candidates_exhausted')

    def pace(self,goal,gate=None):
        require(gate is None,'No gate in fixed growth mode')
        s=self.inspect(self.state())
        wait_ms=max(q.navigation(s,goal,pacing=True)['remaining_ms'],pet_navigation(s,goal)['remaining_ms'])
        until=min(self.end,time.monotonic()+wait_ms/1000+.30)
        while time.monotonic()<until:
            self.inspect(self.state())
            if self.health_reason:raise q.Partial(self.health_reason)
            self.page.wait_for_timeout(100)
        return self.inspect(self.state())

    def fight(self,enemy):
        s=self.inspect(self.state())
        if self.health_reason:raise q.Partial(self.health_reason)
        self.enemy=q.target(s,enemy['entity']['key'],(),enemy);proof=growth_combat_paths(s,self.enemy['entity']['cell'],self.enemy)
        self.panel('battle-panel');self.page.locator('#monster-list').select_option(self.enemy['entity']['key'])
        self.page.locator('#battle-attack').focus();self.page.keyboard.press('2')
        selection=self.page.evaluate('() => memberSelectionUI.snapshot()')
        require(selection['mode']=='single' and selection['epoch']==s['epoch'] and selection['actors']==[
            dict(slot=1,generation=s['world']['pets']['0:0']['generation'])],'Digit2 must select only current active0')
        row=dict(target=deepcopy(self.enemy),before=deepcopy(s),approach=proof,selection=selection,kill_verified=False)
        self.reference['_battle_binding']=deepcopy(self.enemy);self.reference['_battle_floor']=s['last_event_id']
        self.report['fights'].append(row);self.snapshot('before_attack_'+str(len(self.report['fights'])),s)
        started=time.monotonic();self.attack_deadline=min(self.end-30,started+20);row['deadline_monotonic']=self.attack_deadline
        self.click('#battle-attack',ATTACK,s);reason='no_bounded_kill';after=s
        while time.monotonic()<self.attack_deadline:
            after=self.inspect(self.state())
            batch=settlement_batch(after,self.report['events'],binding=self.enemy,floor=s['last_event_id'],
                initial_gold=s['world']['player']['gold'],initial_sp=s['world']['skill_points'])
            if batch and batch['complete']:
                updates=[e for e in q.current_events(after,self.report['events']) if e['id']>s['last_event_id']]
                owner_b6=any(e['type']=='player_growth' and 'experience' in e for e in updates)
                pet_b6=any(e['type']=='owner_pets' and e['opcode']==0xb6 for e in updates)
                if owner_b6 and pet_b6:
                    row.update(kill_verified=True,settlement_batch=batch);reason='observed_kill';break
                if after['bridge_ms']>=batch['deadline_ms']:
                    reason='kill_without_complete_owner_and_pet_B6';break
            if self.health_reason:reason=self.health_reason;break
            self.page.wait_for_timeout(100)
        # The existing inspect() waits only the fixed first-reward/death +2s
        # settlement tail. A quiet20s timeout sends only normal stop, never attack.
        self.stop();after=self.inspect(self.state());row.update(after=deepcopy(after),reason=reason)
        self.enemy=None
        if not row['kill_verified']:raise q.Partial(reason)
        p=after['world']['player']
        require(int(p['base_experience'])<=int(p['experience'])<int(p['next_experience']),
            'Stable owner XP must fit the latest real B8 range')
        pet=after['world']['pets']['0:0']
        require(int(p['experience'])>int(s['world']['player']['experience']) and
            int(pet['experience'])>int(s['world']['pets']['0:0']['experience']) and
            int(pet['base_experience'])<=int(pet['experience'])<int(pet['next_experience']),
            'Stable complete owner and active pet positive XP required')
        self.budget.settled+=1;self.reference=growth_reference(after);self.save()

    def recall(self):
        s=self.inspect(self.state());self.panel('pets-panel');self.page.locator('#pet-recall-source').select_option('0')
        slot=next(i for i in range(20) if '1:'+str(i) not in s['world']['pets'])
        require(slot==1 and ('当前首空口袋槽 '+str(slot)) in self.page.locator('#pet-recall-preview').text_content(),
            'Actual server first empty pocket1 preview required')
        self.snapshot('before_pet_recall',s);self.economic_pending=True;self.click('#pet-recall-confirm',RECALL,s)
        body=next(r['body'] for r in reversed(self.report['requests']) if r['path']==RECALL)
        after=self.wait(lambda v:(v.get('world',{}).get('pet_operation') or {}).get('request_id')==body['request_id']
            and v['world']['pet_operation']['status']!='pending',timeout=12)
        self.snapshot('pet_recall_result',after)
        expected=dict(kind='pet_recall',request_id=body['request_id'],active_slot=0,pocket_slot=slot,
            source_generation=body['expected_source']['generation'],epoch=s['epoch'],status='confirmed')
        require(after['world']['pet_operation']==expected,'Single recall unconfirmed; never retry')
        self.inspect(after)
        rows=[e for e in q.current_events(after,self.report['events']) if e['id']>s['last_event_id'] and e['type']=='owner_pets']
        self.report['recall_sequence']=growth_recall_sequence(s,after,self.report['events'],self.raw_rows())
        for direction,op in (('send',0x8c),('receive',0x53),('receive',0x8e),('receive',0x67)):
            key='zone:'+direction+':'+str(op);require(after['packet_counts'].get(key,0)==s['packet_counts'].get(key,0)+1,'Unique recall wire count required')
        self.economic_pending=False;self.report.update(pet_recalled=True,recall=dict(before=s,after=after,body=body,receipt=expected))
        self.reference=growth_reference(after);self.save()

    def recover(self,*,via_drop=None):
        require(via_drop is None,'No pickup recovery in growth mode')
        before=self.inspect(self.state());self.snapshot('before_resync',before)
        prior=dict(epoch=self.attempt,complete=True,roles=['login','manager','zone'])
        self.before=before;self.armed=RESYNC;self.recover_pending=True
        result=self.page.evaluate('epoch => worldPreview.live.post("/api/resync",{epoch})',self.epoch)
        require(self.armed is None and result==dict(resyncing=True,epoch=self.epoch),'Unknown owned resync; no retry')
        s,auth=self.wait_auth(start_epoch=self.epoch+1,start_retry=self.retry+1,goal='online',origin_close=prior)
        self.epoch=self.attempt=s['epoch'];self.retry=s['retry'];self.recover_pending=False
        self.snapshot('after_owned_recovery',s)
        self.report['recovery']=dict(authentication=auth,prior_connection_close=prior,verified=False,
            differences=growth_differences(growth_reference(before),growth_reference(s)),repair_claimed=False)
        self.report['raw_current_proof']=growth_raw_proof(s,self.report['events'],self.raw_rows())
        try:
            original_cross(before['world']['pets'],s['world']['pets'])
            expected=growth_reference(before);expected['pets']=deepcopy(s['world']['pets'])
            expected['_event_floor']=s['last_event_id'];expected['_roster_revision']=s['world']['pet_roster_revision']
            growth_assets(expected,s)
            require(s['world']['map']==before['world']['map'],'Saved map differs')
            require(s['world']['player']['cell'] in q.saved_path(before),'Saved position outside actual last native path')
        except Exception as e:
            self.report['recovery']['error']=q.safe_error(e);self.save();raise q.Partial('saved_assets_differ_requires_root_review') from e
        self.report['recovery']['verified']=True
        self.report['growth_save_verified']=not bool(self.report.get('initial_current_vital_differences'))
        self.entry(s);self.save()

    def normal(self):
        self.page.goto(q.ORIGIN+'/',wait_until='domcontentloaded')
        self.page.wait_for_function('() => !!window.worldPreview && !!window.gameplay && !!window.characterSelectionUI')
        s=self.state();self.fresh_gateway(s);self.snapshot('fresh_gateway',s);self.observe()
        self.click('#character-login',LOGIN,s)
        s,_=self.wait_auth(start_epoch=self.epoch,start_retry=self.retry,goal='selecting',
            origin_close=deepcopy(getattr(self.args,'initial_owned_close',None)),timeout=45)
        self.epoch=self.attempt=s['epoch'];self.retry=s['retry'];growth_expected_post(SELECT,s,self.epoch,{})
        self.snapshot('actual_roster',s);self.page.locator('#character-selection input[type="radio"][value="2"]').check()
        self.click('#character-selection button:has-text("进入游戏")',SELECT,s)
        self.entry(self.wait(lambda v:v['ready'],timeout=45),initial=True);reason=None
        if self.resume_only:self.resume_recall();return
        if self.reference['player']['level']>=20:
            self.report.update(status='partial',stop_reason='owner_already_at_least20');self.close_normal();self.save();return
        self.summon()
        try:
            for _ in range(self.args.max_kills):
                if self.health_reason:raise q.Partial(self.health_reason)
                self.fight(self.approach_enemy())
                if self.reference['player']['level']>=20:break
        except q.Partial as e:reason=str(e)
        self.report['stop_reason']=reason
        try:
            s=self.inspect(self.state())
            if s['world']['combat']['target']:self.stop()
            s=self.inspect(self.state());owner=s['world']['player']
            if (self.args.wait_natural_full_seconds and self.budget.settled and
                self.health_reason in (None,'pet_half_health_or_death_stop') and
                owner['hp']==owner['max_hp'] and owner.get('status')!=1):
                self.wait_natural_full()
            self.recall();self.recover();self.close_normal()
        except q.Partial as e:
            reason=str(e);self.report['stop_reason']=reason;self.cleanup()
        self.report.update(status='passed' if self.budget.settled and self.report['growth_save_verified'] and not reason else 'partial',
            stop_reason=reason or 'bounded_growth_observed',owner_health_stop=self.health_reason,
            kills_verified=self.budget.settled,collection_confirmed=False,quest_completed=False)
        self.save()


def growth_main(argv=None):
    p=argparse.ArgumentParser(description='T1019 fixed slot2 growth over existing T618; root execution only.',allow_abbrev=False)
    for n in ('growth-only','resume-recall-only','print-source-digest','preflight-only','execute-pet-leaf-live','exclusive-root-lease'):p.add_argument('--'+n,action='store_true')
    names=('source-commit','source-digest','loaded-gateway-commit','growth-baseline-source-commit','growth-baseline-step',
        'growth-raw-capture','root-lease','root-lease-sha256')
    for n in (*names,'output'):p.add_argument('--'+n)
    for n in GROWTH_INPUTS:p.add_argument('--'+n.replace('_','-'));p.add_argument('--'+n.replace('_','-')+'-sha256')
    p.add_argument('--before-epoch',type=int);p.add_argument('--gateway-pid',type=int)
    p.add_argument('--max-kills',type=int,choices=(1,2,3),default=1)
    p.add_argument('--wait-natural-full-seconds',type=int,default=0);a=p.parse_args(argv)
    require(0<=a.wait_natural_full_seconds<=120,'Natural waiting must be within0..120 seconds')
    if a.print_source_digest:print(digest(growth_hashes()));return 0
    require(a.growth_only and all(getattr(a,n.replace('-','_')) is not None for n in (*names,*GROWTH_INPUTS,
        *(n+'-sha256' for n in GROWTH_INPUTS),'before-epoch','gateway-pid')),'Complete explicit T1019 root inputs required')
    source,reference=growth_preflight(a)
    if a.preflight_only:print(json.dumps(dict(status='offline_preflight_passed',mode='slot2-growth-only',source_digest=digest(source))));return 0
    require(a.execute_pet_leaf_live and a.output,'Explicit root execution and fresh output required')
    out=(ROOT/a.output).resolve();require(out.is_relative_to((ROOT/'var').resolve()) and out!=(ROOT/'var').resolve() and not out.exists(),'Fresh var output required')
    # These hooks affect only the already-private T613 module and only this
    # explicit mode. The default module functions and main() are unchanged.
    q.hashes=growth_hashes;q.input_names=lambda a:GROWTH_INPUTS;q.assets=growth_assets;q.offline=growth_offline
    q.expected_post=growth_expected_post;q.POSTS=(q.POSTS|{SUMMON,RECALL})-{PICKUP}
    q.attack_paths=growth_combat_paths
    out.mkdir(parents=True,exist_ok=False);run=GrowthRun(a,source,reference,out);run.save();result=run.execute()
    print(json.dumps({k:run.report.get(k) for k in ('status','kills_verified','growth_save_verified','stop_reason','ended_offline')}));return result


if __name__=='__main__':
    raise SystemExit(growth_main() if '--growth-only' in q.sys.argv[1:] else main())
