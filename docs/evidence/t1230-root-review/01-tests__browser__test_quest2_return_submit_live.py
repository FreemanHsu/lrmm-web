"""T615 root-only actual023 -> 059 -> 017 leaf submission and owned recovery.
Offline import/help/digest/preflight. No historical PINS or cache preimage.
Only explicit root execution opens a browser; never replay unknown submission.
"""
import argparse
import base64
from copy import deepcopy
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
import time
from urllib.parse import unquote, urlsplit
sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_quest2_017_live as q
import test_quest2_leaf_route_live as route_helpers
from quest_consumption import _SUBMIT_TEXT
ROOT=q.ROOT
require,digest,sha,read,head,safe_error=q.require,q.digest,q.sha,q.read,q.head,q.safe_error
cross_entry_pets,validate_pet,movement,entry_events=q.cross_entry_pets,q.validate_pet,q.movement,q.entry_events
ORIGIN=q.ORIGIN
LOGIN,SELECT,MOVE,RESYNC,LOGOUT=q.LOGIN,q.SELECT,q.MOVE,q.RESYNC,q.LOGOUT
OPEN,CLOSE,ACTION=q.OPEN,q.CLOSE,q.ACTION
POSTS={LOGIN,SELECT,MOVE,RESYNC,LOGOUT,OPEN,CLOSE,ACTION}
MAX_MOVES=160
FIELDS=q.FIELDS
PROFILE=q.PROFILE
GATES={'023':(101,[228,233,63,70],'059'),'059':(102,[71,78,232,233],'017')}
QUEST_BEFORE={'1':2,'2':1}
QUEST_AFTER={'1':2,'2':2}
INPUTS=('leaf_report','leaf_terminal','leaf_proof')
FROZEN_INPUTS=(*INPUTS,'offline_state')
RESUME_INPUTS=('resume_report','resume_terminal','resume_proof')
def input_names(a):return (*FROZEN_INPUTS,*RESUME_INPUTS) if getattr(a,'resume_report',None) else FROZEN_INPUTS
DRAIN_EVENTS=q.DRAIN_EVENTS

def offline(s, epoch, *, attempt=None, zones=0, retry=0):
    require(type(epoch) is int and type(retry) is int and s['mode'] == 'standalone'
        and type(s['epoch']) is int and s['epoch'] == epoch and s['phase'] == 'offline'
        and type(s['retry']) is int and s['retry'] == retry and s['ready'] is False and s['connected'] is False
        and s['world'] is None and s['pending'] is None and s['character_selection'] is None
        and s['transport']['zone_connections'] == 0 and not s['transport']['handoffs'], 'Exact offline state required')
    if attempt is None:
        require(s['transport']['last_close'] is None, 'Fresh gateway must not inherit previous connection close')
    else:
        require(type(attempt) is int and 0 < attempt < epoch and type(zones) is int and 0 <= zones <= 3
            and s['transport']['last_close'] == dict(epoch=attempt, complete=True, roles=['login','manager']+['zone']*zones),
            'Close must match actual connection attempt and ordered Zone connections')

def collision(s):
    c = s['world']['map_collision']
    require(c['schema'] == 1 and c['status'] == 'active' and c['map'] == s['world']['map']
        and c['map'] in ('017','059','023') and c['epoch'] == s['epoch'] and c['profile'] == PROFILE
        and c['complete'] is False and c['scope'] == 'static_regions_and_observed_npc_primary'
        and c['width'] == c['height'] == 256, 'Current entry collision required')
    require(len(base64.b64decode(c['flags_b64'],validate=True)) == 65536
        and len(base64.b64decode(c['metadata_b64'],validate=True)) == 131072, 'Complete collision arrays required')
    return c

NAV = r'''
const fs=require('fs'),{Navigation,Simulation}=require('./web/navigation.js');
const v=JSON.parse(fs.readFileSync(0,'utf8')),nav=new Navigation(256,256,Buffer.from(v.flags,'base64'));
const meta=Buffer.from(v.metadata,'base64'),p=c=>({x:c[0],y:c[1]}),arr=c=>[c.x,c.y];
const same=(a,b)=>a.x===b.x&&a.y===b.y,dist=(a,b)=>Math.max(Math.abs(a.x-b.x),Math.abs(a.y-b.y));
const m=v.motion,start=p(m.cell),old=p(m.target),goal=p(v.goal),bounds=[0,255,0,255],gateBox=v.gate_bounds;
const allowed=c=>c.x>=bounds[0]&&c.x<=bounds[1]&&c.y>=bounds[2]&&c.y<=bounds[3]
 &&(meta.readUInt16LE(2*(c.x*256+c.y))<100||v.gate!==null&&gateBox&&c.x>=gateBox[0]&&c.x<=gateBox[1]&&c.y>=gateBox[2]&&c.y<=gateBox[3]&&meta.readUInt16LE(2*(c.x*256+c.y))===v.gate);
const prior=nav.findNative(start,old);
if(prior.status!=='ok'||!prior.path.every(allowed))throw Error('Unsafe reported path');
const sim=new Simulation(nav,start,start,{budget:m.budget,petCount:0});
sim.serverClock=()=>((m.deadline||0)+sim.time)>>>0;
sim.applyUpdate({slot:0,cell:start,target:old,budget:m.budget,deadline:m.deadline||0,at:0});
sim.tick(Math.min(12000,v.elapsed_ms));const reference=sim.player.segment||sim.player.cell,at=sim.time;
while(sim.player.route.length&&sim.time-at<12000)sim.tick(25);
if(sim.player.route.length)throw Error('Unbounded pacing estimate');
const info={planning_cell:arr(reference),remaining_ms:sim.time-at,reported_path:prior.path.map(arr),position_source:'simulation_reference_only'};
if(v.pacing){process.stdout.write(JSON.stringify(info));process.exit(0)}
// A* plans over the full original map with only the selected gate enabled; native paths remain independently checked below.
const safe=new Navigation(256,256,Buffer.from(v.flags,'base64'));
for(let y=0;y<256;y++)for(let x=0;x<256;x++)if(!allowed({x,y}))safe.flags[x*256+y]|=7;
let route=safe.find(reference,goal);
if(v.gate){
 const candidates=[];for(let x=gateBox[0];x<=gateBox[1];x++)for(let y=gateBox[2];y<=gateBox[3];y++){
  if(meta.readUInt16LE(2*(x*256+y))!==v.gate)continue;
  const r=safe.find(reference,{x,y});if(r.status==='ok'&&r.path.length>1)candidates.push(r);
 }
 candidates.sort((a,b)=>a.path.length-b.path.length);route=candidates[0]||{status:'failed'};
}
if(v.approach){
 const candidates=[];for(let x=goal.x-12;x<=goal.x+12;x++)for(let y=goal.y-12;y<=goal.y+12;y++){
  const c={x,y};if(dist(c,goal)<7||dist(c,goal)>12||!allowed(c))continue;
  const r=safe.find(reference,c);if(r.status==='ok'&&r.path.length>1)candidates.push(r);
 }
 candidates.sort((a,b)=>a.path.length-b.path.length);route=candidates[0]||{status:'failed'};
}
if(route.status!=='ok')throw Error('No safe bounded gate/entry route');
const candidate=(target,source)=>{
 if(!allowed(target)||prior.path.some(c=>same(c,target)))return null;
 const native=nav.findNative(reference,target),reported=nav.findNative(start,target);
 if(native.status!=='ok'||native.path.length>17||!native.path.every(allowed)
  ||reported.status!=='ok'||reported.path.length>49||!reported.path.every(allowed))return null;
 return {...info,target:arr(target),path:native.path.map(arr),request_path_from_reported:reported.path.map(arr),candidate_source:source};
};
let result=null;
for(let i=Math.min(12,route.path.length-1);i>0;i--){
 result=candidate(route.path[i],'goal_prefix');if(result)break;
}
if(!result){
 // A stale75 start can approach an obstacle from another side than the paced
 // reference. Retain BOTH native proofs; only broaden the finite candidate set.
 const adjacent=[];
 for(let dx=-1;dx<=1;dx++)for(let dy=-1;dy<=1;dy++)if(dx||dy){
  const target={x:reference.x+dx,y:reference.y+dy};
  if(dist(target,goal)<=dist(reference,goal))adjacent.push(target);
 }
 adjacent.sort((a,b)=>dist(a,goal)-dist(b,goal)
  ||(Math.abs(a.x-goal.x)+Math.abs(a.y-goal.y))-(Math.abs(b.x-goal.x)+Math.abs(b.y-goal.y))||a.x-b.x||a.y-b.y);
 for(const target of adjacent){result=candidate(target,'adjacent_fallback');if(result)break;}
}
if(!result)throw Error('No new bounded native segment');process.stdout.write(JSON.stringify(result));
'''

def navigation(s, goal, *, gate=None, pacing=False):
    c = collision(s); m = s['latest'][0]; elapsed=s['bridge_ms']-m['received_ms']
    require(gate is None or c['map'] in GATES and gate==GATES[c['map']][0],'Only declared current gate allowed')
    require(s['pending'] is None and m.get('position_valid') is True and not m.get('position_requires_resync')
        and 0 <= elapsed <= 600000 and type(m['budget']) is int and 1 <= m['budget'] <= 32, 'Current motion required')
    data=dict(flags=c['flags_b64'],metadata=c['metadata_b64'],motion=m,elapsed_ms=elapsed,pacing=pacing,
        goal=goal,map=c['map'],gate=gate,approach=gate is None and c['map']=='017' and goal==[125,87],gate_bounds=GATES[c['map']][1] if gate else None)
    result=json.loads(subprocess.check_output(['node','-e',NAV],input=json.dumps(data),cwd=ROOT,text=True,stderr=subprocess.PIPE,timeout=5))
    require(0 <= result['remaining_ms'] <= 12000, 'Bounded pacing required')
    if not pacing:
        require(2 <= len(result['path']) <= 17 and result['path'][0] == result['planning_cell']
            and result['path'][-1] == result['target'] and result['target'] not in result['reported_path'], 'New finite path required')
    return result

def transport(s):
    t=s['transport'];h=t['handoffs'];require(type(t['zone_connections']) is int
        and 1<=t['zone_connections']<=3 and len(h)==t['zone_connections']-1
        and t['zone_port'] in (20167,20168),'Bounded configured Zone chain required')
    for i,row in enumerate(h):
        require(set(row)=={'from_port','to_port','received_ms','authenticated_ms'}
            and {row['from_port'],row['to_port']}=={20167,20168}
            and type(row['received_ms']) in (int,float) and type(row['authenticated_ms']) in (int,float)
            and 0<row['received_ms']<=row['authenticated_ms']
            and (i==0 or row['from_port']==h[i-1]['to_port'] and row['received_ms']>=h[i-1]['authenticated_ms']),
            'Authenticated ordered configured handoff required')
    require(not h or h[-1]['to_port']==t['zone_port'],'Current port must match handoff')
    return t

def transition(before,after):
    source=before['world']['map'];target=GATES[source][2];a=transport(before);b=transport(after)
    delta=lambda k:after['packet_counts'].get(k,0)-before['packet_counts'].get(k,0)
    b1=delta('zone:receive:177')
    require(after['world']['map']==target and after['epoch']==before['epoch']+1 and after['retry']==before['retry']
        and delta('zone:receive:176')==1 and b1 in (0,1)
        and all(delta(k)==1 for k in ('zone:receive:102','zone:receive:104','zone:receive:67','zone:send:105'))
        and delta('zone:receive:103')==6 and delta('zone:send:100')==b1 and delta('zone:receive:101')==b1
        and b['zone_connections']==a['zone_connections']+b1 and b['last_close']==a['last_close']
        and b['handoffs'][:len(a['handoffs'])]==a['handoffs'] and len(b['handoffs'])==len(a['handoffs'])+b1,
        'Each gate requires B0/new66/68/43 and exactly corresponding B1/auth count')
    if b1:require(b['handoffs'][-1]['from_port']==a['zone_port'] and b['zone_port']!=a['zone_port'],'B1 must authenticate other configured port')
    else:require(b['zone_port']==a['zone_port'],'B0 cannot silently change port')
    require(collision(after)['entry_generation']>collision(before)['entry_generation'],'Fresh entry generation required')
    rows=[r for r in after['transitions'] if r['epoch']==after['epoch']]
    require(len(rows)==1 and rows[0]['from_map']==source and rows[0]['to_map']==target
        and rows[0].get('new_zone_connection',False)==bool(b1),'Matching actual transition required')
    require(after['world']['player']['name']==before['world']['player']['name']=='1707120702'
        and after['world']['player']['type']==before['world']['player']['type']==0,'Same selected character required')
    return dict(from_map=source,to_map=target,b0=1,b1=b1,handoff=deepcopy(b['handoffs'][-1]) if b1 else None,
        entry_cell=deepcopy(after['world']['player']['cell']))

def auth_progress(s,events,closes,*,start_epoch,start_retry,origin_close=None,extra_available=True,goal='online',expected_map='017',expected_character='1707120702'):
    """One narrow manager0 -> next manager1 exception, never a general retry gate.
    Polling remains read-only until a complete accepted boundary proof exists.
    """
    first=start_epoch;epoch=s['epoch'];retry=s['retry']
    require(s['mode']=='standalone' and type(epoch) is int and type(retry) is int,'Authentication ownership changed')
    expected_closes={first:dict(epoch=first,complete=True,roles=['login','manager'])}
    if origin_close is not None:expected_closes[origin_close['epoch']]=origin_close
    close=s['transport']['last_close']
    if close and close.get('epoch') in expected_closes:
        require(close==expected_closes[close['epoch']],'Authentication predecessor close incomplete or different')
        closes[str(close['epoch'])]=deepcopy(close)
    if origin_close is not None and epoch==first-1:
        require(retry in (start_retry-1,start_retry) and s['phase']=='reconnecting'
            and s['transport']['zone_connections']<=origin_close['roles'].count('zone'),'Only requested old connection teardown allowed')
        return dict(accepted=False)
    require(not s['transport']['handoffs'],'New authentication cannot inherit handoffs')
    require(epoch in (first,first+1),'Authentication exceeded one extra epoch')
    rows=[e for e in events if e.get('epoch')==first]
    rejected=[e for e in rows if e['type']=='login_status' and e.get('stage')=='manager_auth']
    extra=epoch==first+1 or retry==start_retry+1
    if extra:
        require(extra_available and len(rejected)==1 and rejected[0].get('shape')=='valid' and rejected[0].get('result')==0,
            'Extra authentication requires one actual valid manager result0')
        reconnect=[e for e in rows if e['type']=='phase' and e.get('phase')=='reconnecting']
        require(len(reconnect)==1 and reconnect[0].get('reason')=='LoginRejected'
            and reconnect[0].get('retry')==start_retry+1 and reconnect[0]['id']>rejected[0]['id'],
            'Extra authentication must follow the same rejected manager attempt')
        require(not any(e['type']=='protocol' and (e.get('role')=='zone'
            or e.get('role')=='manager' and e.get('direction')=='send' and e.get('opcode')!=0)
            or e['type']=='phase' and e.get('phase') in ('selecting','entering','online') for e in rows),
            'Rejected authentication must have no roster selection or Zone activity')
        if epoch==first:
            require(retry==start_retry+1 and s['phase']=='reconnecting' and s['world'] is None
                and s['transport']['zone_connections']==0,'Rejected attempt must remain pre-Zone')
            return dict(accepted=False)
        require(retry==start_retry+1 and closes.get(str(first))==expected_closes[first],
            'Extra attempt requires actual complete rejected login/manager close')
    else:require(epoch==first and retry==start_retry,'Unexpected authentication retry')
    if s['phase']!=goal:
        require(s['phase'] in ('login','characters','entering') and (goal=='online' or s['phase']!='entering'),
            'Unexpected authentication phase')
        return dict(accepted=False)
    current=[e for e in events if e.get('epoch')==epoch and e['type']=='login_status' and e.get('stage')=='manager_auth']
    require(len(current)==1 and current[0].get('shape')=='valid' and current[0].get('result')==1
        and s['transport']['manager_login_result']==1,'Only actual valid manager result1 may finish authentication')
    if origin_close is not None:
        require(closes.get(str(origin_close['epoch']))==origin_close,'Missing actual original owned connection close')
    predecessor=expected_closes[first] if extra else origin_close
    require(s['transport']['last_close']==predecessor and s['connected'] is True
        and s['transport']['zone_connections']==(1 if goal=='online' else 0),
        'Accepted authentication must preserve exact predecessor and Zone count')
    if goal=='selecting':require(not s['ready'] and s['world'] is None,'Initial authentication must stop at normal selection')
    else:require(s['ready'] is True and s['world']['map']==expected_map and s['world']['player']['name']==expected_character
        and s['world']['player']['type']==0,'Owned recovery must return exact current character/map')
    return dict(accepted=True,epoch=epoch,retry=retry,extra_used=bool(extra),actual_closes=deepcopy(closes),
        manager_results=[dict(epoch=e['epoch'],id=e['id'],result=e['result']) for e in events
            if e.get('epoch') in (first,epoch) and e['type']=='login_status' and e.get('stage')=='manager_auth'],
        predecessor_close=deepcopy(predecessor),goal=goal)

def hashes():
    paths=set((ROOT/'gateway').glob('*.py')) | set((ROOT/'web').rglob('*.js'))
    paths |= set((ROOT/'web').glob('*.css')) | set((ROOT/'web').glob('*.json')) | set((ROOT/'web').glob('maps/*/world.json'))
    paths |= {ROOT/p for p in ('web/index.html','gateway/cipher-table.json','tools/map-registered-regions.json',
        'tests/browser/test_quest2_return_submit_live.py','tests/unit/test_quest2_return_submit_live_driver.py',
        'docs/tasks/T615-quest2-return-submit-live.md','tests/browser/test_quest2_017_live.py',
        'tests/browser/test_quest2_leaf_route_live.py','tests/browser/test_natural_leaf_live.py',
        'docs/evidence/t604-route-assets-source.json','docs/tasks/T373-pet-reentry-timer.md')}
    if (ROOT/'assets-manifest.json').is_file():paths.add(ROOT/'assets-manifest.json')
    return {p.relative_to(ROOT).as_posix():sha(p) for p in sorted(paths)}


def saved_path(s):
    c=collision(s);m=s['latest'][0]
    require(len(s['latest'])==1 and m['slot']==0 and m.get('position_valid') is True
        and not m.get('position_requires_resync'),'Actual final peaceful reported position required')
    script="const fs=require('fs'),{Navigation}=require('./web/navigation.js'),v=JSON.parse(fs.readFileSync(0,'utf8'));process.stdout.write(JSON.stringify(new Navigation(256,256,Buffer.from(v.flags,'base64')).findNative({x:v.a[0],y:v.a[1]},{x:v.b[0],y:v.b[1]})));"
    result=json.loads(subprocess.check_output(['node','-e',script],cwd=ROOT,text=True,timeout=5,
        input=json.dumps(dict(flags=c['flags_b64'],a=m['cell'],b=m['target']))))
    meta=struct.unpack('<65536H',base64.b64decode(c['metadata_b64']))
    require(result['status']=='ok' and 1<=len(result['path'])<=49
        and all(meta[p['x']*256+p['y']]<100 for p in result['path']),'Finite actual saved segment without gates required')
    return [[p['x'],p['y']] for p in result['path']]


def leaf_plan(reference):
    bag=reference['inventory']['pocket'];slots=sorted(int(k) for k,v in bag.items() if v['item']==357)
    require(slots,'Root-verified actual357 is required, never synthesize a leaf')
    slot=slots[0];before=deepcopy(bag[str(slot)])
    require(before['slot']==slot and type(before['count']) is int and before['count']>0,'Occupied numeric first leaf slot required')
    after=dict(before,count=before['count']-1) if before['count']>1 else None
    return dict(item=357,quantity=1,slot=slot,before=before,after=after)


def inventory_after(reference):
    result=deepcopy(reference['inventory']);p=leaf_plan(reference)
    if p['after'] is None:del result['pocket'][str(p['slot'])]
    else:result['pocket'][str(p['slot'])]=deepcopy(p['after'])
    return result


def assets(reference,s,*,stage=False,cross_entry=False):
    w=s['world'];a=deepcopy(reference);b={k:deepcopy(w[k]) for k in FIELDS}
    require(w['map'] in ('023','059','017') and all(w[k] is True for k in FIELDS[-3:])
        and not w['pickup_pending'] and not w['combat']['target'] and len(s['latest'])==1
        and s['latest'][0]['slot']==0 and w['player']['hp']>0,'Complete peaceful current assets required')
    expected_bags=[reference['inventory']] if stage is False else [inventory_after(reference)] if stage=='complete' else [reference['inventory'],inventory_after(reference)]
    expected_quests=[QUEST_BEFORE] if stage is False else [QUEST_AFTER] if stage=='complete' else [QUEST_BEFORE,QUEST_AFTER]
    require(w['inventory'] in expected_bags and w['quests'] in expected_quests,'Only one exact first-slot357 decrement/quest2 update allowed')
    own='3:'+str(w['player']['entity_id'])
    require(not any(own in (e.get('source'),e.get('target')) for e in w['combat'].get('events',[])),
        'Active combat involving owner; stop and retain evidence')
    a['inventory']=deepcopy(b['inventory']);a['quests']=deepcopy(b['quests']);unexposed={}
    if cross_entry:
        cross_entry_pets(a['pets'],b['pets']);a['pets']=deepcopy(b['pets'])
        for k in ('experience','base_experience','next_experience'):
            if k in a['player'] and k not in b['player']:unexposed[k]=a['player'].pop(k)
        if a['player'].get('status')==0 and 'status' not in b['player']:unexposed['status']=a['player'].pop('status')
    for v in (a,b):
        v.pop('map');v['player'].pop('cell');v['player'].pop('entity_id')
    require(digest(a)==digest(b),'Protected full inventory/gold/hero/skills/pets changed')
    return unexposed


def leaf_reference(report,terminal,proof,*,report_sha,terminal_sha,source_commit):
    require(report.get('tool') in ('T613','T618','T625','T627') and report.get('status')=='passed'
        and report.get('actual_game_server') is True and report.get('real_browser') is True
        and report.get('synthetic_events') is False and report.get('source_commit')==source_commit
        and re.fullmatch('[0-9a-f]{40}',source_commit or '')
        and report.get('source_digest')==digest(report['source_sha256'])
        and all(report.get(k) is True for k in ('source_hashes_stable','protected_assets_verified',
            'collection_confirmed','ended_offline','normal_close_verified'))
        and report.get('root_action_required') is False and report.get('errors')==[],
        'Actual root-accepted collection success required')
    require(proof.get('report_sha256')==report_sha and proof.get('terminal_sha256')==terminal_sha
        and proof.get('source_commit')==source_commit
        and proof.get('full_other_assets_verified') is True and proof.get('collection_confirmed') is True,
        'Root proof must bind exact report/terminal/source and full assets/collection')
    require({k:v for k,v in report['terminal_state'].items() if k!='bridge_ms'}==
        {k:v for k,v in terminal.items() if k!='bridge_ms'},'Actual terminal must match collection report')
    identity=report['close_identity'];offline(terminal,identity['public']+1,attempt=identity['attempt'],zones=identity['zones'],retry=identity['retry'])
    rows=[v['state'] for v in report['steps'] if v['step']=='before_normal_close']
    require(len(rows)==1,'Unique full actual collection final state required');s=rows[0];w=s['world']
    require(s['epoch']==identity['public'] and s['retry']==identity['retry'] and s['phase']=='online'
        and s['ready'] is True and s['connected'] is True and s['pending'] is None
        and w['map']=='023' and w['player']['name']=='1707120702' and w['player']['type']==0
        and not w['inventory']['equipment'] and set(w['pets'])=={'1:'+str(i) for i in range(6)},
        'Actual complete selected023 final state required')
    require(transport(s)['zone_connections']==identity['zones'],'Actual final Zone count differs from close identity')
    ref={k:deepcopy(w[k]) for k in FIELDS};leaf_plan(ref);assets(ref,s)
    for key,row in w['pets'].items():validate_pet(key,row)
    pickups=report.get('pickups',[])
    require(len(pickups)==1 and pickups[0]['receipt']['status']=='confirmed',
        'One actually confirmed natural pickup required')
    return ref,saved_path(s)


def route_resume(reference, a):
    r,t,p=(read(Path(getattr(a,k)).resolve()) for k in RESUME_INPUTS)
    require(r.get('tool')=='T615' and r.get('status')=='failed'
        and r.get('error')==dict(type='CalledProcessError',message='No safe bounded gate/entry route')
        and r.get('errors')==[] and r.get('unresolved_result') is False and r.get('root_action_required') is False
        and r.get('ended_offline') is True and r.get('actual_game_server') is True
        and r.get('real_browser') is True and r.get('synthetic_events') is False,'Only unchanged no-submission route failure may resume')
    require(p.get('status')=='verified_return_route_without_submission'
        and p.get('report_sha256')==a.resume_report_sha256 and p.get('terminal_sha256')==a.resume_terminal_sha256
        and p.get('source_commit')==r.get('source_commit')==a.resume_source_commit
        and re.fullmatch('[0-9a-f]{40}',a.resume_source_commit or '')
        and p.get('source_digest')==r.get('source_digest')==digest(r['source_sha256'])
        and p.get('source_files_verified')==len(r['source_sha256'])
        and p.get('original_leaf_report_sha256')==r['input_bindings']['leaf_report']['sha256']==a.leaf_report_sha256
        and all(p.get(k) is True for k in ('full_other_assets_verified','no_unresolved_economic_result','normal_close','leaf_preserved')),
        'Independent complete route/assets/normal-close proof and original leaf binding required')
    rows=[x['state'] for x in r['steps'] if x['step']==p.get('baseline_step')=='before_owned_cleanup']
    require(len(rows)==1 and digest(rows[0])==p.get('baseline_state_sha256'),'Unique complete route endpoint required')
    s=rows[0];identity=r['close_identity']
    require({k:v for k,v in t.items() if k!='bridge_ms'}=={k:v for k,v in r['terminal_state'].items() if k!='bridge_ms'},'Exact route terminal')
    offline(t,identity['public']+1,attempt=identity['attempt'],zones=identity['zones'],retry=identity['retry'])
    require(s['epoch']==identity['public'] and s['retry']==identity['retry'] and s['phase']=='online'
        and s['connected'] is True and s['ready'] is True and s['pending'] is None and s['world']['map']==p.get('start_map')=='017'
        and t['epoch']==p.get('offline_epoch') and s['transport']['zone_connections']==identity['zones'],'Owned017 endpoint required')
    paths=[x['path'] for x in r['requests']];require(paths==[LOGIN,SELECT]+[MOVE]*len(r['walks'])+[LOGOUT]
        and 1<=len(r['walks'])<=MAX_MOVES and not any(x['path'] in (OPEN,ACTION,RESYNC) for x in r['requests']),
        'Resume cannot repeat any prior NPC, economic or recovery operation')
    assets(reference,s,stage=False,cross_entry=True)
    ref={k:deepcopy(s['world'][k]) for k in FIELDS};leaf_plan(ref)
    cells=saved_path(s);require(cells==p.get('possible_owner_cells'),'Actual native endpoint cells required')
    return ref,cells,t


def preflight(a):
    source=hashes();current=head()
    require(re.fullmatch('[0-9a-f]{40}',a.source_commit or '') and a.source_commit==current
        and a.loaded_gateway_commit==current and a.source_digest==digest(source),'Frozen loaded source differs')
    for name in (*input_names(a),'root_lease'):
        require(sha(Path(getattr(a,name)).resolve())==getattr(a,name+'_sha256'),'Exact input SHA required: '+name)
    r,t,p=(read(Path(getattr(a,k)).resolve()) for k in INPUTS)
    reference,cells=leaf_reference(r,t,p,report_sha=a.leaf_report_sha256,terminal_sha=a.leaf_terminal_sha256,source_commit=a.leaf_source_commit)
    a.start_map='023'
    if getattr(a,'resume_report',None):reference,cells,t=route_resume(reference,a);a.start_map='017'
    require(type(a.before_epoch) is int and a.before_epoch==t['epoch'] and type(a.gateway_pid) is int
        and a.gateway_pid>1 and a.exclusive_root_lease,'Latest actual offline/PID/root lease required')
    offline(read(Path(a.offline_state).resolve()),a.before_epoch)
    a.saved_cells=cells
    lease=read(Path(a.root_lease).resolve())
    expected=dict(owner='root',status='active',character='1707120702',slot=2,source_commit=current,
        loaded_gateway_commit=current,gateway_pid=a.gateway_pid,before_offline_epoch=a.before_epoch,
        offline_state_sha256=a.offline_state_sha256,account_ref='configured test account (not emitted)')
    require(all(lease.get(k)==v for k,v in expected.items()) and 'T615' in lease.get('purpose','')
        and isinstance(lease.get('expected_end'),str) and bool(lease['expected_end']),'Current exclusive root lease required')
    return source,reference


def npc(s,*,near=False):
    n=q.npc(s,near=near)
    generation=n.get('entry_generation'); observed=s['world'].get('entity_generation')
    require(type(generation) is int and type(observed) is int and 0<generation<=observed,
        'Current observed NPC incarnation required; map entry generation is a different counter')
    return n


def menu(s,choice):
    require(choice==32,'Only actual submit32 menu allowed');npc(s,near=True)
    return q.menu(s,choice)


def receipt(s,expected):
    op=s['quest_action']['operation'];require(type(op) is dict,'Actual submit receipt required')
    require(op['epoch']==s['epoch'] and not op.get('prior_session') and op['status']=='confirmed'
        and op['write_started'] is True and op['npc_key']==npc(s)['key'] and op['quest']==2
        and all(op[k]==expected[k] for k in ('epoch','request_id','npc_key','revision','action','expected'))
        and op['action']=='submit','Only current unique confirmed submission is accepted')
    observed=op['observed'];text=_SUBMIT_TEXT
    require(observed['dialog']==dict(npc=op['npc'],text=text,text_encoding_valid=True,options=[],
        items=[dict(id=0,text=text,text_encoding_valid=True)]) and observed['quest']==dict(quest=2,state=2)
        and observed['consumed']==[leaf_plan(expected['expected'])]
        and s['world']['quests']==QUEST_AFTER and s['world']['inventory']==inventory_after(expected['expected'])
        and s['world']['player']['gold']==expected['expected']['gold'],'Actual42state2/originalA7/exact85 and unchanged GP required')
    return deepcopy(op)


def action_events(before,after,op,events):
    rows=[e for e in events if e.get('epoch')==after['epoch'] and before['last_event_id']<e.get('id',0)<=after['last_event_id']]
    require(any(e.get('type')=='quest_action' and e.get('state',{}).get('operation')==op for e in rows),'Actual terminal SSE receipt required')
    p=leaf_plan(op['expected']);deltas=[e for e in rows if e.get('type')=='inventory_delta'];quests=[e for e in rows if e.get('type')=='quests_state']
    require(len(deltas)==1 and deltas[0]['slot']==p['slot'] and deltas[0]['before']==p['before'] and deltas[0]['item']==p['after']
        and len(quests)==1 and quests[0]['quests']==QUEST_AFTER and quests[0]['complete'] is True,'Actual single85 and42 SSE required')
    # Production emits typed42/85 events above, but diagnostic metadata only for A7.
    for opcode in (66,133,167):
        key='zone:receive:'+str(opcode)
        require(after['packet_counts'].get(key,0)==before['packet_counts'].get(key,0)+1,'Actual unique42/85/A7 counters required')
    require(sum(e.get('type')=='protocol' and e.get('direction')=='receive' and e.get('role')=='zone'
        and e.get('opcode')==167 for e in rows)==1,'Actual uniqueA7 packet metadata required')


def prior_receipt(before,after):
    require(after['quest_action']['operation']==dict(deepcopy(before),prior_session=True)
        and after['world']['quests']==QUEST_AFTER,'Fresh43 cannot fill old ACK or change receipt')


class Budget:
    def __init__(self):self.counts={};self.poisoned=False;self.ids=set()
    def claim(self,path,body,expected):
        try:
            require(path in POSTS and digest(body)==digest(expected) and not self.counts.get(LOGOUT),'Unarmed or changed POST')
            n=self.counts.get(path,0)
            if path==LOGOUT:require(self.counts.get(LOGIN)==1 and body=={},'Only owned login may close')
            else:
                require(not self.poisoned,'Unknown outcome; cleanup only')
                if path==LOGIN:require(not self.counts,'One login')
                elif path==SELECT:require(self.counts.get(LOGIN)==1 and n==0 and not self.counts.get(RESYNC),'One normal selection')
                else:
                    require(self.counts.get(SELECT)==1 and not self.counts.get(RESYNC),'No business after recovery')
                    if path==MOVE:require(n<MAX_MOVES and not self.counts.get(OPEN),'Bounded moves before menu only')
                    elif path==OPEN:require(n==0 and not self.counts.get(ACTION),'Never reopen251 after submit')
                    elif path==ACTION:require(n==0 and self.counts.get(OPEN)==1 and body['action']=='submit','Unique submit only')
                    elif path==CLOSE:require(n==0 and self.counts.get(ACTION)==1,'Only terminal close')
                    elif path==RESYNC:require(n==0 and self.counts.get(CLOSE)==1,'One recovery after closed terminal menu')
                if 'request_id' in body and path!=CLOSE:
                    require(body['request_id'] not in self.ids,'Never reuse request ID');self.ids.add(body['request_id'])
            self.counts[path]=n+1
        except Exception:self.poisoned=True;raise


def expected_post(path,s,epoch,body,plan=None,choice=None,level=None):
    require(path in POSTS,'Forbidden POST')
    if path==LOGIN:return dict(select_character=True)
    if path==LOGOUT:return {}
    require(s['epoch']==epoch,'Current epoch required')
    if path==SELECT:
        c=s['character_selection'];rows=[r for r in c['characters'] if r['slot']==2]
        require(s['phase']=='selecting' and c['epoch']==epoch and len(rows)==1 and rows[0]['name']=='1707120702'
            and rows[0]['type']==0 and rows[0]['level']==level,'Root actual final level must match selected slot2')
        return dict(epoch=epoch,selection_id=c['selection_id'],slot=2,name='1707120702')
    require(s['phase']=='online' and s['ready'] is True and s['pending'] is None,'Current ready context required')
    if path==RESYNC:return dict(epoch=epoch)
    if path==MOVE:
        require(plan is not None,'Current bounded native plan required')
        return dict(epoch=epoch,actors=[dict(slot=0,generation=s['latest'][0]['generation'],target=plan['target'])])
    if path==CLOSE:
        require(not s['npc_session']['pending'] and s['npc_session']['dialog'],'Current terminal menu required')
        return dict(epoch=epoch,request_id=s['npc_session']['dialog']['request_id'])
    require(type(body.get('request_id')) is str and re.fullmatch(r'[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}',body['request_id']),'Normal UI UUID required')
    n=npc(s,near=True);require(s['world']['quests']==QUEST_BEFORE,'Completed251 open is forbidden hidden write')
    if path==OPEN:return dict(epoch=epoch,request_id=body['request_id'],npc_key=n['key'],expected_resource=251)
    require(path==ACTION and choice==32,'Only submit32');d=menu(s,32)
    candidate=dict(epoch=epoch,npc_key=n['key'],expected_resource=251,revision=d['revision'],action='submit',
        expected=dict(quests=s['world']['quests'],gold=s['world']['player']['gold'],inventory=s['world']['inventory']))
    leaf_plan(candidate['expected']);require(s['quest_action']['candidate']==candidate,'Current complete submit candidate required')
    return dict(candidate,request_id=body['request_id'])

def audit(s,*,moves,gates,menus=0,updates=0,consumed=0):
    t=transport(s);entries=gates+1;zones=t['zone_connections'];c=s['packet_counts']
    expected={'login:send:10':1,'login:send:21':1,'login:send:27':1,'manager:send:0':1,
        'manager:send:2':1,'manager:send:6':1,'zone:send:100':zones,'zone:send:105':entries,'zone:send:114':moves,'zone:send:166':menus}
    require(type(c.get('zone:send:None',0)) is int and 0<=c.get('zone:send:None',0)<=30,'Separate original heartbeat budget exceeded')
    for k,v in c.items():
        if ':send:' in k and v and k!='zone:send:None':require(k in expected and v==expected[k],'Unexpected transport write')
    expected.update({'zone:receive:101':zones,'zone:receive:102':entries,'zone:receive:103':6*entries,
        'zone:receive:104':entries,'zone:receive:67':entries,'zone:receive:117':moves,
        'zone:receive:176':gates,'zone:receive:177':zones-1,'zone:receive:66':updates,'zone:receive:133':consumed,'zone:receive:167':menus})
    for k,v in expected.items():require(c.get(k,0)==v,'Exact movement/entry/auth/no-economic counts required')

class Run(q.Run):
    def __init__(self,a,source,reference,out):
        super().__init__(a,source,reference,out)
        self.budget=Budget();self.gates=0;self.cross_pending=False;self.gate_before=None;self.entry_pending=True
        self.current_map=getattr(a,'start_map','023');self.end=time.monotonic()+870;self.auth_cleanup_proof=None
        self.report.update(tool='T615',leaf_source_commit=a.leaf_source_commit,
            input_bindings={k:dict(sha256=getattr(a,k+'_sha256')) for k in input_names(a)},
            limits=['Actual root-verified357 only; 160 moves/900 seconds including reserved close.',
                '023attr101->059attr102->017; current NPC251 menu1/32 and one submit.',
                '42state2 + originalA7 + exact85 required; no GP reward is invented.',
                'Cancel/refresh zero POST; one recovery; never open251 after completion.',
                'No battle/pickup/pets/SQL; unknown assets or hostile combat stops the run.'])
    def frozen(self):
        require(head()==self.args.source_commit and hashes()==self.source,'Frozen source changed')
        for name in (*input_names(self.args),'root_lease'):
            require(sha(Path(getattr(self.args,name)).resolve())==getattr(self.args,name+'_sha256'),'Frozen root input changed')
        require(all(sha(ROOT/'web'/p)==v for p,v in self.report['static_sha256'].items()),'Loaded static changed')
    def fresh_gateway(self,s):
        offline(s,self.args.before_epoch)
        attested=read(Path(self.args.offline_state).resolve())
        offline(attested,self.args.before_epoch)
        volatile=('bridge_ms','last_event_id')
        require({k:v for k,v in s.items() if k not in volatile}=={k:v for k,v in attested.items() if k not in volatile},
            'Fresh gateway differs from independent root offline attestation')
    def audit(self,s):audit(s,moves=self.moves,gates=self.gates,menus=self.menus,updates=self.updates,consumed=self.consumed)
    def inspect(self,s):
        require(not self.report['errors'] and time.monotonic()<self.end,'Browser error/deadline; cleanup only')
        require(s['mode']=='standalone' and s['epoch']==self.epoch and s['retry']==self.retry
            and s['phase']=='online' and s['ready'] is True and s['connected'] is True and s['pending'] is None
            and s['world']['map']==self.current_map,'Exact owned ready context required')
        try:assets(self.reference,s,stage=self.consumption)
        except AssertionError:
            self.report.setdefault('first_asset_failure',dict(state=deepcopy(s),reference=deepcopy(self.reference)))
            self.safe_save();raise
        collision(s);self.audit(s);return s
    def wait(self,predicate,timeout=20,*,cleanup=False):
        end=time.monotonic()+timeout
        while time.monotonic()<end:
            s=self.state()
            if not cleanup:
                require(not self.report['errors'] and time.monotonic()<self.end,'Browser error/deadline while waiting')
                require(s['retry'] in ({self.retry,self.retry+1} if self.recover_pending else {self.retry}), 'Unexpected automatic recovery')
                require(s['epoch'] in ({self.epoch,self.epoch+1} if self.recover_pending or self.cross_pending else {self.epoch}), 'Unexpected entry epoch')
                if s['ready'] and s.get('world'):
                    new=self.entry_pending or s['epoch']!=self.epoch
                    assets(self.reference,s,stage=self.consumption,cross_entry=new)
                    wanted=GATES[self.current_map][2] if self.cross_pending and s['epoch']!=self.epoch else self.current_map
                    require(s['world']['map']==wanted,'Unexpected map; root required')
            if predicate(s):return s
            self.page.wait_for_timeout(100)
        raise AssertionError('Timed out; no intent retry')
    def observe(self):
        self.page.evaluate('''() => {window.t609Events=[];window.t609Overflow=false;window.t609LastSeen=0;
          const source=new EventSource('/api/events');window.t609Observer=source;window.t609ObserverOpen=false;
          source.addEventListener('open',()=>{window.t609ObserverOpen=true});
          source.addEventListener('message',m=>{const e=JSON.parse(m.data);window.t609LastSeen=Math.max(t609LastSeen,e.id||0);
          const types=['phase','login_status','protocol','entry','wire_update','quests_state','entity','entity_removed','entity_state',
          'quest_action','npc_session','combat','attack_requested','attack_stopped','player_growth','player_stats','vitals','skills_state','gold',
          'drop','drop_removed','pickup','pickup_unconfirmed','inventory_delta','inventory_operation','inventory','pet','pet_snapshot'];
          if(!types.includes(e.type))return;
          if(t609Events.length>=16384){window.t609Overflow=true;return}
          // These production events contain only public non-auth data; no raw packet or credentials endpoint.
          t609Events.push(structuredClone(e));});}''')
        self.page.wait_for_function('() => window.t609ObserverOpen===true',timeout=10000)
    def collect(self):
        if self.page is None:return
        value=self.page.evaluate(DRAIN_EVENTS)
        require(not value['overflow'] and len(self.report['events'])+len(value['rows'])<32768,'Finite SSE evidence overflow')
        for e in value['rows']:
            token=(e.get('epoch'),e.get('id'))
            if token not in self.seen_events:self.report['events'].append(e);self.seen_events.add(token)
        self.save()
    def wait_auth(self,*,start_epoch,start_retry,goal,origin_close=None,timeout=55):
        end=min(self.end,time.monotonic()+timeout);closes={};snapshots=[]
        boundary=dict(start_epoch=start_epoch,start_retry=start_retry,goal=goal,origin_close=deepcopy(origin_close),
            snapshots=snapshots,actual_closes=closes,accepted=False)
        self.report.setdefault('authentication_boundaries',[]).append(boundary);self.save()
        while time.monotonic()<end:
            s=self.state()
            self.page.wait_for_function('id => (window.t609LastSeen||0)>=id',arg=s['last_event_id'],timeout=3000)
            self.collect()
            snap={k:deepcopy(s[k]) for k in ('epoch','retry','phase','ready','connected','last_event_id','transport','packet_counts')}
            if not snapshots or snap!=snapshots[-1]:snapshots.append(snap)
            require(not self.report['errors'],'Browser error during bounded authentication')
            proof=auth_progress(s,self.report['events'],closes,start_epoch=start_epoch,start_retry=start_retry,
                origin_close=origin_close,extra_available=not self.report.get('extra_manager_retry_used',False),goal=goal,expected_map=self.current_map)
            self.save()
            if proof['accepted']:
                boundary.update(proof);self.report['extra_manager_retry_used']=proof['extra_used'] or self.report.get('extra_manager_retry_used',False)
                self.auth_cleanup_proof=deepcopy(proof);self.save();return s,proof
            self.page.wait_for_timeout(100)
        raise AssertionError('Bounded authentication timed out; no new login request')
    def authentication_cleanup_context(self,s):
        proof=getattr(self,'auth_cleanup_proof',None)
        if not proof or not proof.get('accepted') or s['epoch']!=proof['epoch'] or s['retry']!=proof['retry']:return None
        require(s['transport']['last_close']==proof['predecessor_close'] and not s['transport']['handoffs']
            and s['transport']['zone_connections'] in (0,1)
            and (not s.get('world') or s['world']['player']['name']=='1707120702'),'Accepted authentication cleanup ownership changed')
        return dict(attempt=s['epoch'],public=s['epoch'],retry=s['retry'],zones=s['transport']['zone_connections'])
    def guard(self,route):
        req=route.request;u=urlsplit(req.url);path=u.path
        try:
            require(u.scheme+'://'+u.netloc==ORIGIN and not u.query and not u.fragment,'Exact loopback origin only')
            if req.method=='GET':
                if path.startswith('/api/'):require(path in ('/api/config','/api/state','/api/events'),'Unexpected GET API')
                elif path!='/favicon.ico':
                    relative=unquote(path).lstrip('/') or 'index.html';local=ROOT/'web'/relative
                    require(local.resolve().is_relative_to((ROOT/'web').resolve()) and not local.is_symlink(),'Normal static asset only')
                    value=sha(local);require(self.report['static_sha256'].setdefault(relative,value)==value,'Static bytes changed')
                self.report['reads'][path]=self.report['reads'].get(path,0)+1
            else:
                require(req.method=='POST' and path in POSTS and path==self.armed,'Unarmed/forbidden POST blocked')
                current=self.before
                if path!=LOGOUT:
                    self.frozen();current=self.state()
                    require(current['mode']=='standalone' and current['retry']==self.retry,'Dispatch ownership/retry changed')
                    if path==LOGIN:self.fresh_gateway(current)
                    elif path==SELECT:require(current['epoch']==self.epoch,'Selection ownership changed')
                    else:
                        self.inspect(current)
                        if path==ACTION:assets(self.reference,current,stage=False)  # No consumption is permitted before dispatch.
                        if path in (OPEN,ACTION):require(npc(current,near=True)==npc(self.before,near=True),'NPC current identity/generation changed')
                        if path==MOVE:require(current['latest']==self.before['latest'] and current['world']['map_collision']==self.before['world']['map_collision'],'Movement proof changed')
                expected=expected_post(path,current,self.epoch,req.post_data_json,self.plan,self.choice,level=self.reference['player']['level'])
                self.budget.claim(path,req.post_data_json,expected);self.armed=None
                if path==LOGIN:self.owned=True
                self.report['requests'].append(dict(path=path,body=deepcopy(req.post_data_json),attempt=self.attempt,
                    public_epoch=current['epoch'],dispatch_may_have_executed=True,dispatch_check_atomic=False))
                self.safe_save() if path==LOGOUT else self.save()
            route.continue_()
        except Exception as e:
            self.budget.poisoned=True;self.report['errors'].append(dict(source='guard',method=req.method,path=path,error=safe_error(e)))
            self.safe_save();route.abort()
    def entry(self,s,*,initial=False):
        require(self.entry_pending and s['epoch']==self.epoch,'Only expected fresh entry may rebind')
        unexposed=assets(self.reference,s,stage=self.consumption,cross_entry=True);collision(s);self.audit(s)
        m=s['latest'][0];p=s['world']['player']
        require(m['cell']==m['target']==p['cell'] and m.get('position_valid') is True
            and not m.get('position_requires_resync') and 'request_id' not in m,'Fresh66 position required')
        if initial:require(s['world']['map']==getattr(self.args,'start_map','023') and p['cell'] in self.args.saved_cells,'Fresh66 must confirm actual saved native segment')
        self.page.wait_for_function('id => (window.t609LastSeen||0)>=id',arg=s['last_event_id'],timeout=3000);self.collect()
        self.report.setdefault('entries',[]).append(entry_events(s,self.report['events']))
        self.report['pet_packet_local_differences'].append(dict(epoch=s['epoch'],pets=cross_entry_pets(self.reference['pets'],s['world']['pets'])))
        self.reference['pets']=deepcopy(s['world']['pets'])
        for k in unexposed:self.reference['player'].pop(k)
        self.report.setdefault('unexposed_growth_fields',[]).append(dict(epoch=s['epoch'],fields=unexposed,experience_save_verified=False))
        self.entry_pending=False
        self.inspect(s);self.snapshot('entry_'+str(s['epoch']),s);self.view(s);self.shot('entry-'+str(s['epoch']))
    def pace(self,goal,gate=None):
        s=self.state()
        if gate is not None and s['epoch']!=self.epoch:return s
        s=self.inspect(s);p=navigation(s,goal,gate=gate,pacing=True)
        until=time.monotonic()+p['remaining_ms']/1000+.30
        while time.monotonic()<until:
            s=self.state()
            if gate is not None and s['epoch']!=self.epoch:return s
            self.inspect(s);self.page.wait_for_timeout(100)
        s=self.state()
        if gate is not None and s['epoch']!=self.epoch:return s
        return self.inspect(s)
    def walk(self,goal=None):
        require(self.budget.counts.get(MOVE,0)<MAX_MOVES,'160move budget exhausted')
        cross=goal is None
        if cross:
            gate,bounds,target=GATES[self.current_map];goal=[bounds[0],bounds[2]]
        else:gate=None;target=self.current_map
        s=self.pace(goal,gate);self.plan=navigation(s,goal,gate=gate)
        self.before=s;self.gate_before=s;self.armed=MOVE;self.cross_pending=cross;self.collect()
        result=self.page.evaluate('target => worldPreview.live.move([target])',self.plan['target'])
        row=dict(epoch=s['epoch'],map=s['world']['map'],before=deepcopy(s['latest'][0]),plan=deepcopy(self.plan),response=result)
        self.report['walks'].append(row);self.save()
        require(self.armed is None and type(result) is dict and type(result.get('request_id')) is int and result.get('epoch')==s['epoch'],'Unknown move dispatch; no retry')
        self.moves+=1
        after=self.wait(lambda v:v['epoch']==s['epoch'] and v['pending'] is None and v['latest']
            and v['latest'][0].get('request_id')==result['request_id'] or v['epoch']==s['epoch']+1 and v['ready'],timeout=10)
        self.page.wait_for_function("v=>(window.t609Events||[]).some(e=>e.type==='wire_update'&&e.epoch===v.epoch&&e.request_id===v.id)",arg=dict(epoch=s['epoch'],id=result['request_id']),timeout=3000)
        self.collect();evidence=[e for e in self.report['events'] if e.get('type')=='wire_update' and e.get('epoch')==s['epoch']
            and e.get('slot')==0 and e.get('request_id')==result['request_id'] and e.get('target')==self.plan['target']]
        require(len(evidence)==1 and evidence[0].get('position_valid') is True
            and not evidence[0].get('position_requires_resync')
            and evidence[0].get('generation')==s['latest'][0]['generation']
            and evidence[0].get('received_ms',0)>s['latest'][0]['received_ms'],
            'Actual unique fresh same-generation75 required')
        row['actual_wire_update']=evidence[0]
        if after['epoch']==s['epoch']:
            row['after']=movement(s,after,self.plan['target'],result);self.inspect(after);after=self.pace(goal,gate)
        meta=base64.b64decode(collision(s)['metadata_b64'])
        reaches=any(int.from_bytes(meta[2*(x*256+y):2*(x*256+y)+2],'little')==gate for x,y in self.plan['path'])
        if cross and (after['epoch']!=s['epoch'] or reaches):
            after=self.wait(lambda v:v['epoch']==s['epoch']+1 and v['ready'],timeout=35)
            row['transition']=transition(s,after);self.epoch=after['epoch'];self.gates+=1;self.cross_pending=False;self.current_map=target;self.entry_pending=True
            self.report.setdefault('attempt_mapping',[]).append(dict(attempt=self.attempt,public_epoch=self.epoch,zones=after['transport']['zone_connections']))
            self.entry(after)
        else:self.cross_pending=False;self.inspect(after)
        self.save()
    panel=q.Run.panel
    read_menu=q.Run.read_menu
    preview=q.Run.preview
    def approach_npc(self):
        for _ in range(MAX_MOVES-self.budget.counts.get(MOVE,0)):
            s=self.inspect(self.state())
            rows=[e for e in s['world']['entities'].values() if e.get('kind')==5 and e.get('resource')==251]
            if rows:
                goal=npc(s)['cell']
                try:npc(s,near=True)
                except AssertionError:pass
                else:return
            else:goal=[125,87]  # Original placement is only a navigation goal.
            self.walk(goal)
        raise AssertionError('No current nearby251 within160 total moves')
    view=route_helpers.Run.view
    def act(self):
        s=self.inspect(self.state());menu(s,32);self.choice=32;self.snapshot('before_submit',s)
        self.consumption='pending';self.click('#quest-action-confirm',ACTION,s);self.menus+=1
        expected=next(x['body'] for x in reversed(self.report['requests']) if x['path']==ACTION)
        after=self.wait(lambda v:(v.get('quest_action',{}).get('operation') or {}).get('request_id')==expected['request_id']
            and v['quest_action']['operation']['status']!='pending')
        op=receipt(after,expected)  # Rejected/unconfirmed stops, never retries.
        self.updates=self.consumed=1;self.consumption='complete';self.inspect(after)
        self.page.wait_for_function('id => (window.t609LastSeen||0)>=id',arg=after['last_event_id'],timeout=3000);self.collect()
        action_events(s,after,op,self.report['events'])
        self.report['submit_receipt']=op;self.report['submit']=dict(before=deepcopy(s),after=deepcopy(after),body=deepcopy(expected),receipt=deepcopy(op))
        self.snapshot('submit_terminal',after);self.shot('submit-terminal')
        self.panel('npc-panel');self.click('#npc-close',CLOSE,after)
        self.inspect(self.wait(lambda v:not v['npc_session']['dialog'] and not v['npc_session']['pending']))
    def refresh(self):
        before=self.inspect(self.state());self.collect();count=len(self.report['requests']);self.snapshot('before_refresh',before)
        self.page.reload(wait_until='domcontentloaded');self.page.wait_for_function('() => window.worldPreview?.live.ready',timeout=20000)
        self.observe();after=self.inspect(self.state());self.view(after)
        require(len(self.report['requests'])==count and before['world']['inventory']==after['world']['inventory']
            and before['transport']==after['transport'] and q.relevant_counts(before)==q.relevant_counts(after)
            and before['quest_action']==after['quest_action']
            and collision(before)['entry_generation']==collision(after)['entry_generation'],'Hardrefresh must send zero POST and preserve exact state/receipt')
        self.panel('quest-panel');self.page.wait_for_function('() => document.getElementById("quest-action-status").textContent.includes("繁殖之树") && document.getElementById("quest-action-status").textContent.includes("已完成")')
        self.report['same_session_refresh_zero_POST']=True;self.snapshot('after_refresh',after);self.shot('quest-refreshed')
    def recover(self):
        before=self.inspect(self.state());self.snapshot('before_resync',before);self.collect()
        prior=deepcopy(before['quest_action']['operation']);require(prior==self.report['submit_receipt'],'Only complete proven receipt enters normal recovery')
        previous=dict(epoch=self.attempt,complete=True,roles=['login','manager']+['zone']*before['transport']['zone_connections'])
        self.before=before;self.armed=RESYNC;self.recover_pending=True;count=len(self.report['requests'])
        result=self.page.evaluate('epoch => worldPreview.live.post("/api/resync",{epoch})',self.epoch)
        require(self.armed is None and result==dict(resyncing=True,epoch=self.epoch),'Unknown own resync outcome')
        s,auth=self.wait_auth(start_epoch=self.epoch+1,start_retry=self.retry+1,goal='online',origin_close=previous)
        require(s['world']['map']=='017' and s['world']['player']['cell'] in saved_path(before)
            and collision(s)['entry_generation']>collision(before)['entry_generation'],'Actual saved017 fresh entry required')
        prior_receipt(prior,s)
        require([r['path'] for r in self.report['requests'][count:]]==[RESYNC],'No old POST replay during recovery')
        self.epoch=self.attempt=s['epoch'];self.retry=s['retry'];self.moves=self.gates=self.menus=self.updates=self.consumed=0
        self.recover_pending=False;self.entry_pending=True;self.entry(s)
        self.panel('quest-panel');self.page.wait_for_function('() => questActionUI.previousOperation?.prior_session===true && document.getElementById("quest-action-status").textContent.includes("已完成")')
        self.report['recovery']=dict(prior_connection_close=previous,old_attempt=previous['epoch'],new_attempt=self.attempt,
            public_epoch=self.epoch,authentication=auth,fresh66_68_43=True,new43_preserves_task=True,
            prior_receipt_unchanged=True,no_old_POST_replay=True)
        self.snapshot('after_owned_recovery',s);self.shot('quest-recovered')
    def cleanup(self):
        if not self.owned:return
        s=self.state();self.report['terminal_state']=deepcopy(s);self.safe_save()
        if s['phase']=='offline':
            require(self.budget.counts.get(LOGOUT)==1 and 'close_identity' in self.report,'Unattributed offline closure')
            identity=self.report['close_identity']
        else:
            attempt=self.attempt;public=self.epoch;retry=self.retry;gates=self.gates
            if self.cross_pending and s['epoch']==self.epoch+1:
                transition(self.gate_before,s);public=s['epoch'];gates+=1
            if self.recover_pending:
                auth=self.authentication_cleanup_context(s)
                require(auth is not None,'Unknown recovery ownership; root required')
                attempt=auth['attempt'];public=auth['public'];retry=auth['retry'];gates=0
            require(s['mode']=='standalone' and s['epoch']==public and s['retry']==retry,'Cleanup withheld: ownership changed')
            if s.get('world'):
                require(s['world']['player']['name']=='1707120702' and s['world']['player']['type']==0
                    and s['world']['map']==('017' if self.recover_pending else GATES[self.current_map][2]
                        if self.cross_pending and public!=self.epoch else self.current_map),'Cleanup withheld: foreign character/map')
            t=s['transport'];zones=t['zone_connections']
            if zones:transport(s)
            else:require(s['phase'] in ('selecting','connecting','authenticating') and not t['handoffs'],'Unknown preentry transport')
            require(zones<=gates+1 and s['packet_counts'].get('zone:receive:176',0)==gates
                and s['packet_counts'].get('zone:receive:177',0)==len(t['handoffs'])
                and s['packet_counts'].get('zone:send:100',0)==zones
                and s['packet_counts'].get('zone:receive:101',0)==zones,'Cleanup withheld: unknown authentication')
            identity=dict(attempt=attempt,public=public,zones=zones,retry=retry)
            self.report['close_identity']=identity;self.snapshot('before_owned_cleanup',s)
            if not self.budget.counts.get(LOGOUT):
                self.before=s;self.armed=LOGOUT;self.page.evaluate('() => worldPreview.live.disconnect()')
            s=self.wait(lambda v:v['phase']=='offline',cleanup=True)
        self.report['terminal_state']=deepcopy(s);self.safe_save()
        offline(s,identity['public']+1,attempt=identity['attempt'],zones=identity['zones'],retry=identity['retry'])
        self.owned=False;self.report.update(ended_offline=True,root_action_required=self.unresolved());self.safe_save()
    def normal(self):
        self.page.goto(ORIGIN+'/',wait_until='domcontentloaded')
        self.page.wait_for_function('() => !!window.worldPreview && !!window.gameplay && !!window.characterSelectionUI && !!window.questActionUI')
        s=self.state();self.fresh_gateway(s);self.snapshot('fresh_gateway',s);self.observe()
        self.click('#character-login',LOGIN,s)
        s,auth=self.wait_auth(start_epoch=self.epoch,start_retry=self.retry,goal='selecting',timeout=45)
        self.epoch=self.attempt=s['epoch'];self.retry=s['retry'];self.snapshot('actual_roster',s)
        expected_post(SELECT,s,self.epoch,{},level=self.reference['player']['level'])
        self.page.locator('#character-selection input[type="radio"][value="2"]').check()
        self.click('#character-selection button:has-text("进入游戏")',SELECT,s)
        self.entry(self.wait(lambda v:v['ready'],timeout=45),initial=True)
        while self.current_map!='017':self.walk()
        self.approach_npc();self.report['npc']=deepcopy(npc(self.state(),near=True));self.snapshot('near_current251',self.state())
        menu(self.read_menu(1),32);self.preview(32,cancel=True);self.preview(32);self.act()
        self.refresh();self.recover()
        before=self.inspect(self.state());self.collect();self.snapshot('before_normal_close',before)
        identity=dict(attempt=self.attempt,public=self.epoch,zones=before['transport']['zone_connections'],retry=self.retry)
        self.report['close_identity']=identity;self.click('#live-disconnect',LOGOUT,before)
        final=self.wait(lambda v:v['phase']=='offline',cleanup=True)
        offline(final,self.epoch+1,attempt=self.attempt,zones=identity['zones'],retry=self.retry)
        self.owned=False;self.report.update(ended_offline=True,normal_close_verified=True,terminal_state=final)
        require(self.budget.counts=={LOGIN:1,SELECT:1,MOVE:len(self.report['walks']),OPEN:1,ACTION:1,CLOSE:1,RESYNC:1,LOGOUT:1}
            and 1<=len(self.report['walks'])<=MAX_MOVES and not self.report['errors'] and not self.budget.poisoned,
            'Exact finite successful request sequence required')
        self.frozen();self.report.update(status='passed',source_hashes_stable=True,protected_assets_verified=True,
            route_verified=True,recovery_verified=True,quest2_submission_confirmed=True,selected_sql_save_verified=False)


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for n in ('print-source-digest','preflight-only','execute-quest2-return-submit-live','exclusive-root-lease'):p.add_argument('--'+n,action='store_true')
    names=('source-commit','source-digest','loaded-gateway-commit','leaf-source-commit',
        'leaf-report','leaf-report-sha256','leaf-terminal','leaf-terminal-sha256','leaf-proof','leaf-proof-sha256',
        'root-lease','root-lease-sha256','offline-state','offline-state-sha256')
    for n in (*names,'output'):p.add_argument('--'+n)
    for n in (*RESUME_INPUTS,*(v+'_sha256' for v in RESUME_INPUTS),'resume_source_commit'):p.add_argument('--'+n.replace('_','-'))
    p.add_argument('--before-epoch',type=int);p.add_argument('--gateway-pid',type=int);a=p.parse_args(argv)
    if a.print_source_digest:print(digest(hashes()));return 0
    require(all(getattr(a,n.replace('-','_')) is not None for n in (*names,'before-epoch','gateway-pid')),'Complete actual root/T613 attestations required')
    resume_values=[getattr(a,k) for k in (*RESUME_INPUTS,*(v+'_sha256' for v in RESUME_INPUTS),'resume_source_commit')]
    require(not any(resume_values) or all(resume_values),'All explicit resume bindings required together')
    source,reference=preflight(a)
    if a.preflight_only:print(json.dumps(dict(status='offline_preflight_passed',source_digest=digest(source),before_epoch=a.before_epoch)));return 0
    require(a.execute_quest2_return_submit_live and a.output,'Explicit root execution and fresh output required')
    out=(ROOT/a.output).resolve();require(out.is_relative_to((ROOT/'var').resolve()) and out!=(ROOT/'var').resolve()
        and out.relative_to((ROOT/'var').resolve()).parts[0].startswith('t615-') and not out.exists(),'Fresh var/t615-* output required')
    out.mkdir(parents=True,exist_ok=False);run=Run(a,source,reference,out);run.save();result=run.execute()
    print(json.dumps({k:run.report.get(k) for k in ('status','quest2_submission_confirmed','ended_offline','root_action_required','error')}));return result


if __name__=='__main__':raise SystemExit(main())
