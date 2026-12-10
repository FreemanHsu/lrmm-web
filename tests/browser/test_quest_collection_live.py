"""T578 root-only bounded normal quest-bead capability/collection run.
Help/digest/preflight are offline; only explicit execution opens Chrome.
No historical-driver imports, credentials, registry, shared capture or SQL IO.
"""
import argparse
import base64
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
import time
from urllib.parse import unquote, urlsplit

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'gateway'))
from movement_guard import reported_near
from ordinary_pickup import check_drop

ORIGIN='http://127.0.0.1:18800'
LOGIN,SELECT,MOVE,ATTACK,STOP,PICKUP,RESYNC,LOGOUT=('/api/'+p for p in
    ('login','characters/select','move','attack','stop','pickup','resync','logout'))
HEAL='/api/inventory/use-hp'
GROWTH='/api/player/allocate'
GROWTH_PLAN=('power',)*10+('accuracy',)*10
POSTS={LOGIN,SELECT,MOVE,ATTACK,STOP,PICKUP,RESYNC,LOGOUT,HEAL,GROWTH}
DRAIN_EVENTS = '() => {const rows=window.t578Events||[];window.t578Events=[];return {rows,overflow:!!window.t578Overflow}}'
MAX_MOVES=80
RESUME_REPORT,RESUME_PROOF,RESUME_OFFLINE=('docs/evidence/t589-quest-collection-live-01/report.json', 'docs/evidence/t589-root-verification.json', 'docs/evidence/t589-offline-final-state.json')
RESUME_PINS={'docs/evidence/t589-quest-collection-live-01/report.json': '5e283e08d7f7e9a0c371422fba7806edf590c2fe648f176319580406794a920b', 'docs/evidence/t589-root-verification.json': 'acd03778861441eb1882b9c64bd4cb635ccf7cfaaf83ff95060dcea580d31c57', 'docs/evidence/t589-offline-final-state.json': 'f4c0551768607b548a67a37097caf41c62d9a5c7045c0d62dd1ec63628e62560'}
REPORT='docs/evidence/t569-quest-live-01/report.json'
OFFLINE='docs/evidence/t569-offline-final-state.json'
PROOF='docs/evidence/t569-root-verification.json'
SQL_PROOF='docs/evidence/t572-root-verification.json'
SQL_REPORT='docs/evidence/t572-quest-save-01.json'
PINS={REPORT:'ae39298cbd79be71d5f21d7e06d6c67de997233dce12b4bd116250214ee55d53',
 OFFLINE:'01c354aa7660e527a455be12a0b43ecc114192ba9639d73be0db72d3620c213a',
 PROOF:'558ad11347dfb7e925c009be3bd42aa335c21325fef72ac0ad2a7c0b30eafd73',
 SQL_PROOF:'e993f2156d9def014c6004f0e21d6c48d58e107fd952d9152e8682c3aee5c9bb',
 SQL_REPORT:'fb6aa1adb1a025948d2bc358011a476d2ae0dcb436cb87770b480da2c1d54fd3'}
FIELDS=('map','player','inventory','pets','skills','skill_points','quests',
    'pets_snapshot_complete','skills_snapshot_complete','quests_snapshot_complete')
PROFILE='registered-map-regions-static-label-v1'
GATES={'057':(101,(179,181,83,86),'003',(22,26,178,186)),'003':None}
BEADS=(354,355,356)
BEAD_RESOURCES={354:149,355:201,356:252}


def require(ok, message):
    if not ok: raise AssertionError(message)

def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()

def sha(path):
    require(path.is_file() and not path.is_symlink(), 'Regular non-symlink file required')
    return hashlib.sha256(path.read_bytes()).hexdigest()

def read(path):
    sha(path)
    return json.loads(path.read_text())

def head():
    return subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()

def safe_error(e):
    result=dict(type=type(e).__name__)
    if type(e) is AssertionError: result['message']=str(e)[:220]
    if isinstance(e,subprocess.CalledProcessError) and isinstance(e.stderr,str):
        # Emit only this driver's fixed diagnostic, never raw command/input/stderr.
        for reason in ('Unsafe reported path','Unbounded pacing estimate','No safe bounded gate/entry route','No new bounded native segment'):
            if '\nError: '+reason+'\n' in e.stderr: result['message']=reason; break
    return result

def offline(s, epoch, *, attempt=None, zones=0, retry=0):
    require(type(epoch) is int and type(retry) is int and s['mode'] == 'standalone'
        and type(s['epoch']) is int and s['epoch'] == epoch and s['phase'] == 'offline'
        and type(s['retry']) is int and s['retry'] == retry and s['ready'] is False and s['connected'] is False
        and s['world'] is None and s['pending'] is None and s['character_selection'] is None
        and s['transport']['zone_connections'] == 0 and not s['transport']['handoffs'], 'Exact offline state required')
    if attempt is None:
        require(s['transport']['last_close'] is None, 'Fresh gateway must not inherit previous connection close')
    else:
        require(type(attempt) is int and 0 < attempt < epoch and type(zones) is int and 0 <= zones <= 2
            and s['transport']['last_close'] == dict(epoch=attempt, complete=True, roles=['login','manager']+['zone']*zones),
            'Close must match actual connection attempt and ordered Zone connections')

def collision(s):
    c = s['world']['map_collision']
    require(c['schema'] == 1 and c['status'] == 'active' and c['map'] == s['world']['map']
        and c['map'] in GATES and c['epoch'] == s['epoch'] and c['profile'] == PROFILE
        and c['complete'] is False and c['scope'] == 'static_regions_and_observed_npc_primary'
        and c['width'] == c['height'] == 256, 'Current entry collision required')
    require(len(base64.b64decode(c['flags_b64'],validate=True)) == 65536
        and len(base64.b64decode(c['metadata_b64'],validate=True)) == 131072, 'Complete collision arrays required')
    return c

def movement(before, after, target, result):
    require(type(result) is dict and type(result.get('request_id')) is int and result.get('epoch') == before['epoch'], 'Unknown move response')
    m = after['latest'][0]
    require(after['epoch'] == before['epoch'] and after['pending'] is None
        and m.get('request_id') == result['request_id'] and m['target'] == target
        and m['received_ms'] > before['latest'][0]['received_ms'] and m['position_valid'] is True
        and not m.get('position_requires_resync') and m['generation'] == before['latest'][0]['generation']
        and after['packet_counts'].get('zone:receive:117',0) == before['packet_counts'].get('zone:receive:117',0)+1,
        'Actual matching new75 required; simulation cannot confirm movement')
    return deepcopy(m)

NAV = r'''
const fs=require('fs'),{Navigation,Simulation}=require('./web/navigation.js');
const v=JSON.parse(fs.readFileSync(0,'utf8')),nav=new Navigation(256,256,Buffer.from(v.flags,'base64'));
const meta=Buffer.from(v.metadata,'base64'),p=c=>({x:c[0],y:c[1]}),arr=c=>[c.x,c.y];
const same=(a,b)=>a.x===b.x&&a.y===b.y,dist=(a,b)=>Math.max(Math.abs(a.x-b.x),Math.abs(a.y-b.y));
const m=v.motion,start=p(m.cell),old=p(m.target),goal=p(v.goal),bounds=v.map==='057'?[155,181,75,100]:[19,198,20,205];
const allowed=c=>c.x>=bounds[0]&&c.x<=bounds[1]&&c.y>=bounds[2]&&c.y<=bounds[3]
 &&(meta.readUInt16LE(2*(c.x*256+c.y))<100||v.gate===meta.readUInt16LE(2*(c.x*256+c.y)));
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
// A* plans inside the finite corridor; native paths remain independently checked below.
const safe=new Navigation(256,256,Buffer.from(v.flags,'base64'));
for(let y=0;y<256;y++)for(let x=0;x<256;x++)if(!allowed({x,y}))safe.flags[x*256+y]|=7;
const route=safe.find(reference,goal);if(route.status!=='ok')throw Error('No safe bounded gate/entry route');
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
    require(s['pending'] is None and m.get('position_valid') is True and not m.get('position_requires_resync')
        and 0 <= elapsed <= 600000 and type(m['budget']) is int and 1 <= m['budget'] <= 32, 'Current motion required')
    data=dict(flags=c['flags_b64'],metadata=c['metadata_b64'],motion=m,elapsed_ms=elapsed,pacing=pacing,
        goal=goal,map=c['map'],gate=gate)
    result=json.loads(subprocess.check_output(['node','-e',NAV],input=json.dumps(data),cwd=ROOT,text=True,stderr=subprocess.PIPE,timeout=5))
    require(0 <= result['remaining_ms'] <= 12000, 'Bounded pacing required')
    if not pacing:
        require(2 <= len(result['path']) <= 17 and result['path'][0] == result['planning_cell']
            and result['path'][-1] == result['target'] and result['target'] not in result['reported_path'], 'New finite path required')
    return result

def hashes():
    paths=set((ROOT/'gateway').glob('*.py')) | set((ROOT/'web').rglob('*.js'))
    paths |= set((ROOT/'web').glob('*.css')) | set((ROOT/'web').glob('*.json')) | set((ROOT/'web').glob('maps/*/world.json'))
    paths |= {ROOT/p for p in (*PINS,*RESUME_PINS,'web/index.html','gateway/cipher-table.json','tools/map-registered-regions.json',
        'tests/browser/test_quest_collection_live.py','tests/unit/test_quest_collection_live_driver.py','docs/tasks/T578-quest-collection-live.md')}
    if (ROOT/'assets-manifest.json').is_file():paths.add(ROOT/'assets-manifest.json')
    return {p.relative_to(ROOT).as_posix():sha(p) for p in sorted(paths)}

def preflight(a):
    source=hashes();current=head();resume=getattr(a,'resume_after_t589',False);reference=resume_reference() if resume else historical()
    expected_epoch=188 if resume else 168;proof_path=RESUME_OFFLINE if resume else OFFLINE;proof_pins=RESUME_PINS if resume else PINS
    require(re.fullmatch('[0-9a-f]{40}',a.source_commit or '') and a.source_commit==current
        and a.loaded_gateway_commit==current and a.source_digest==digest(source),'Frozen loaded source attestation differs')
    require(a.before_epoch==expected_epoch and type(a.gateway_pid) is int and a.gateway_pid>1 and a.exclusive_root_lease,'Exact pinned offline epoch/PID/root lease required')
    require(sha(Path(a.offline_state).resolve())==a.offline_state_sha256==proof_pins[proof_path],'Latest pinned offline proof required')
    offline(read(Path(a.offline_state).resolve()),expected_epoch,attempt=187 if resume else 167,zones=1,retry=1)
    require(sha(Path(a.root_lease).resolve())==a.root_lease_sha256,'Root lease SHA differs')
    lease=read(Path(a.root_lease).resolve())
    expected=dict(owner='root',status='active',character='1707120702',slot=2,source_commit=current,
        loaded_gateway_commit=current,gateway_pid=a.gateway_pid,before_offline_epoch=expected_epoch,
        offline_state_sha256=a.offline_state_sha256,account_ref='configured test account (not emitted)')
    require(all(lease.get(k)==v for k,v in expected.items()) and 'T578' in lease.get('purpose','')
        and isinstance(lease.get('expected_end'),str) and bool(lease['expected_end']),'Current exclusive root lease required')
    return source,reference

def relevant_counts(s):
    return {k:v for k,v in s['packet_counts'].items() if
        k.startswith('zone:send:') and k!='zone:send:None' or k in
        ('zone:receive:102','zone:receive:103','zone:receive:104','zone:receive:66','zone:receive:67',
         'zone:receive:117','zone:receive:167','zone:receive:176','zone:receive:177')}


def historical():
    require(all(sha(ROOT/p)==v for p,v in PINS.items()),'Pinned T569/T572 evidence changed')
    r,p,t,q=[read(ROOT/x) for x in (REPORT,PROOF,OFFLINE,SQL_PROOF)]
    require(r['status']=='passed' and r['actual_game_server'] is True and r['synthetic_events'] is False
        and r['source_hashes_stable'] and r['normal_close_verified'] and r['terminal_state']==t
        and p['report_sha256']==PINS[REPORT] and p['terminal_sha256']==PINS[OFFLINE]
        and p['full_other_assets_unchanged'] is True and q['report_sha256']==PINS[SQL_REPORT]
        and q['public_log']['quest_state']==1 and q['public_log']['end_count']==0
        and q['hidden_switches']['1000']['success_count']==1
        and not q['hidden_switches']['7']['present'] and not q['hidden_switches']['8']['present'],
        'Verified latest assets and selected task save required')
    offline(t,168,attempt=167,zones=1,retry=1)
    rows=[x['state'] for x in r['steps'] if x['step']=='before_normal_close']
    require(len(rows)==1 and rows[0]['epoch']==167,'Unique latest complete baseline required')
    w={k:deepcopy(rows[0]['world'][k]) for k in FIELDS}
    require(w['map']=='057' and w['player']['name']=='1707120702' and w['player']['type']==0
        and w['player']['cell']==[169,89] and w['player']['level']==6 and w['player']['hp']==22
        and w['player']['stats'][11]==15 and w['player']['gold']==4100 and w['quests']=={'1':1}
        and set(w['inventory']['pocket'])=={str(i) for i in range(13)} and not w['inventory']['equipment']
        and set(w['pets'])=={'1:'+str(i) for i in range(6)},'Actual selected baseline differs')
    return w


def resume_reference():
    require(all(sha(ROOT/p)==v for p,v in RESUME_PINS.items()),'Pinned T589 actual evidence changed')
    r,p,t=[read(ROOT/x) for x in (RESUME_REPORT,RESUME_PROOF,RESUME_OFFLINE)]
    require(r['status']=='passed' and r['collection_confirmed'] and r['ended_offline'] and r['normal_close_verified']
        and r['source_hashes_stable'] and not r['root_action_required'] and not r['errors'] and r['terminal_state']==t
        and p['report_sha256']==RESUME_PINS[RESUME_REPORT] and p['terminal_sha256']==RESUME_PINS[RESUME_OFFLINE]
        and p['full_other_assets_verified'] is True and len(r['pickups'])==1,
        'Exact verified latest natural354 collection required')
    offline(t,188,attempt=187,zones=1,retry=1)
    first=next(x['state'] for x in r['steps'] if x['step']=='after_owned_recovery')
    rows=[x['state'] for x in r['steps'] if x['step']=='before_normal_close'];require(len(rows)==1,'Unique actual final assets required')
    s=rows[0];pick=r['pickups'][0];receipt(pick['before'],pick['after'],pick['body'],r['events'])
    initial={k:deepcopy(first['world'][k]) for k in FIELDS};pocket=pick['after']['world']['inventory']['pocket']
    assets(initial,s,r['events'],pocket=pocket)
    require(s['world']['player']['hp']==s['world']['player']['max_hp']==44
        and s['world']['player']['level']==10 and s['world']['player']['free_points']==24
        and s['world']['player']['gold']==236080 and s['world']['skill_points']==5
        and s['world']['map']=='003' and s['latest'][0]['cell']==[172,49] and s['latest'][0]['target']==[173,49]
        and pocket['13']['item']==356 and pocket['13']['count']==1 and pocket['14']['item']==354
        and pocket['14']['count']==1 and pocket['12']['count']==1,
        'Exact final collected asset baseline required')
    return {k:deepcopy(s['world'][k]) for k in FIELDS}


def missing_beads(s):
    owned={v['item'] for v in s['world']['inventory']['pocket'].values() if v['count']>0}
    return set(BEADS)-owned


def healthy(s):
    p=s['world']['player']
    return type(p.get('hp')) is int and type(p.get('max_hp')) is int and p['max_hp']>0 and p['hp']>p['max_hp']/2 and p.get('status')!=1


def current_events(s,events):
    return [e for e in events if e.get('epoch')==s['epoch'] and e.get('id',0)<=s['last_event_id']]



def target(s,key,events,previous=None,alive=True):
    e=s['world']['entities'].get(key);token=e.get('entry_generation') if type(e) is dict else None
    require(type(e) is dict and e.get('kind')==4 and e.get('key')==key and key=='4:'+str(e.get('id'))
        and e.get('resource') in BEAD_RESOURCES.values() and type(e.get('level')) is int and e['level']>0
        and type(e.get('hp')) is int and type(e.get('max_hp')) is int and 0<=e['hp']<=e['max_hp']
        and e['max_hp']>0 and type(token) is int and token>0,'Current quest-resource full-entry generation/HP required')
    if alive:require(e['hp']>0 and e.get('status')!=1,'Target is dead')
    result=dict(entity=deepcopy(e),epoch=s['epoch'],entry_generation=token)
    if previous:
        require(result['epoch']==previous['epoch'] and token==previous['entry_generation']
            and all(e.get(k)==previous['entity'].get(k) for k in ('key','kind','id','resource','level','max_hp')),
            'Target identity/generation changed')
    return result


def drop_expected(s,drop_id):
    d=s['world']['drops'].get(str(drop_id));require(type(d) is dict and d.get('kind')==0,'Current ordinary item drop required')
    result={k:deepcopy(d[k]) for k in ('id','kind','item','count','cell','generation')}
    check_drop(result);require(result['item'] in BEADS,'Only current natural task beads allowed')
    return result


def inventory_delta(before,after,drop,slot,observed):
    require(type(slot) is int and 0<=slot<80,'Actual server-selected slot required')
    key=str(slot);row=after.get(key);old=before.get(key)
    require(row==observed and type(row) is dict and row['item']==drop['item']
        and row['count']==(old['count'] if old else 0)+drop['count']
        and {k:v for k,v in before.items() if k!=key}=={k:v for k,v in after.items() if k!=key}
        and (old is None or {k:v for k,v in row.items() if k!='count'}=={k:v for k,v in old.items() if k!='count'}),
        'Full single-slot conserved inventory delta required')


def receipt(before,after,body,events):
    op=after['world']['inventory_operation'];drop=body['expected'];rows=current_events(after,events)
    rows=[e for e in rows if e.get('id',0)>before['last_event_id']]
    require(op and op.get('kind')=='pickup_item' and op.get('epoch',body['epoch'])==body['epoch']
        and op.get('request_id')==body['request_id'] and op.get('drop')==drop and op.get('status')=='confirmed'
        and op.get('own_pickup_observed') is True and not op.get('prior_session') and op.get('recovery_required') is False,
        'Current confirmed dual receipt without recovery flag required')
    inventory_delta(before['world']['inventory']['pocket'],after['world']['inventory']['pocket'],drop,op['slot'],op['item_observed'])
    require(any(e['type']=='inventory_delta' and e.get('slot')==op['slot'] and e.get('item')==op['item_observed'] for e in rows)
        and any(e['type']=='pickup' and e.get('actor')=='3:'+str(before['world']['player']['entity_id'])
            and e.get('drop_id')==drop['id'] for e in rows)
        and any(e['type']=='inventory_operation' and e.get('operation')==op for e in rows),
        'Actual current SSE85/own87/terminal receipt required')
    require(after['packet_counts'].get('zone:send:129',0)==before['packet_counts'].get('zone:send:129',0)+1
        and after['packet_counts'].get('zone:receive:133',0)==before['packet_counts'].get('zone:receive:133',0)+1
        and after['packet_counts'].get('zone:receive:135',0)>before['packet_counts'].get('zone:receive:135',0),
        'Actual unique81/85 and received87 required')
    return deepcopy(op)


def growth_receipt(before,after,body,events):
    op=after.get('growth_operation');p=after['world']['player']
    observed=op.get('observed') if type(op) is dict else None
    require(type(observed) is dict and set(observed)=={'stats','free_points','budget'}
        and type(observed['stats']) is list and len(observed['stats'])==14
        and observed['free_points']==p['free_points'], 'Full actual BC observation required')
    expected=dict(kind='allocate_stat',**deepcopy(body),status='confirmed',observed=observed)
    require(op==expected and after['epoch']==before['epoch']==body['epoch']
        and p['level']==body['expected']['level'] and p['free_points']==body['expected']['free_points']-1,
        'Actual single-point growth receipt required')
    rows=[e for e in current_events(after,events) if e['id']>before['last_event_id']]
    require(any(e['type']=='player_stats' and e.get('actor_kind')==3
        and all(e.get(k)==v for k,v in observed.items()) for e in rows)
        and any(e['type']=='growth_operation' and e.get('operation')==op for e in rows)
        and after['packet_counts'].get('zone:send:187',0)==before['packet_counts'].get('zone:send:187',0)+1
        and after['packet_counts'].get('zone:receive:188',0)==before['packet_counts'].get('zone:receive:188',0)+1,
        'One actual BB/BC and matching growth SSE required')
    return deepcopy(op)


def prior_receipt(before,after,original_epoch=None):
    history=after['world'].get('inventory_previous')
    if before is None:
        require(history is None,'No old synthetic pickup receipt may appear');return
    require(history and history['prior_session'] is True and history['original_epoch']==original_epoch
        and history['operation']==before,'Fresh68 cannot modify or confirm old receipt')


def assets(reference,s,events=(),*,pocket=None):
    """Reconstruct each mutable own field from current server SSE; never omit role fields."""
    w=s['world'];a=deepcopy(reference);b={k:deepcopy(w[k]) for k in FIELDS}
    require(w['map'] in GATES and all(w[k] is True for k in FIELDS[-3:]) and len(s['latest'])==1
        and s['latest'][0]['slot']==0 and w['quests']=={'1':1},'Complete selected-player snapshots required')
    attacks=set();damaged=set();deaths=set()
    for e in current_events(s,events):
        kind=e['type'];p=a['player']
        if kind=='attack_requested' and e.get('actor')==3:attacks.add(e.get('target'))
        if kind=='combat' and e.get('source')=='3:'+str(w['player']['entity_id']) and e.get('damage',0)>0 and e.get('target') in attacks:damaged.add(e['target'])
        if kind=='entity_state' and e.get('status')==1 and e.get('key') in damaged:deaths.add(e['key'])
        if kind in ('player_growth','player_stats') and e.get('actor_kind')==3:
            keys=('experience','level','free_points','base_experience','next_experience','stats','hp','max_hp') if kind=='player_growth' else ('stats','free_points','budget','hp','max_hp')
            for k in keys:
                if k in e:p[k]=deepcopy(e[k])
        elif kind=='vitals' and e.get('actor_kind')==3:
            require(type(e.get('index')) is int and 0<=e['index']<14,'Known own vitals index required')
            p['stats'][e['index']]=e['value']
            if e['index']==10:p['hp']=e['value']
            if e['index']==12:p['max_hp']=e['value']
        elif kind=='entity_state' and e.get('key')=='3:'+str(w['player']['entity_id']):
            p['status']=e['status']
            if e['status']==1:p['hp']=0
        elif kind=='skills_state' and e.get('complete') is True:
            require(e['skills']==a['skills'],'Natural battle cannot alter learned skill allocations')
            a['skill_points']=e['skill_points']
        elif kind=='gold':
            require(type(e.get('gold')) is int and 0<=e['gold']<=0xffffffff,'Valid authoritative gold required')
            if e['gold']!=p['gold']:
                require(e['gold']>p['gold'] and deaths,'Changed gold needs preceding own requested attack, positive damage and death')
                deaths.pop()  # One observed absolute reward per observed kill; amount is never predicted.
                p['gold']=e['gold']
    if pocket is not None:a['inventory']['pocket']=deepcopy(pocket)
    for v in (a,b):
        v.pop('map')
        for k in ('cell','entity_id'):v['player'].pop(k)
    require(a==b,'Full assets differ from actual server field evidence; cleanup only')
    return deepcopy({k:w[k] for k in FIELDS})


class Budget:
    def __init__(self):self.counts={};self.poisoned=False;self.ids=set();self.targets=set();self.drops=set()
    def claim(self,path,body,expected,*,token=None):
        try:
            require(path in POSTS and body==expected and not self.counts.get(LOGOUT),'Unexpected/repeated POST')
            n=self.counts.get(path,0)
            if path==LOGOUT:require(self.counts.get(LOGIN)==1 and body=={},'Only own login may close')
            else:
                require(not self.poisoned,'Unknown outcome: close only')
                if path==LOGIN:require(not self.counts,'One login only')
                else:
                    require(self.counts.get(LOGIN)==1,'Login required')
                    if path==SELECT:require(n==0 and not self.counts.get(RESYNC),'Single initial selection')
                    else:
                        require(self.counts.get(SELECT)==1,'Initial selection required')
                        if path in (MOVE,STOP):require(self.counts.get(MOVE,0)+self.counts.get(STOP,0)<MAX_MOVES,'80 move including stop limit')
                        if path==ATTACK:
                            require(n<3 and not self.counts.get(RESYNC) and token is not None and token not in self.targets,'Three distinct targets before recovery only')
                            self.targets.add(token)
                        if path==PICKUP:
                            require(n<3 and self.counts.get(RESYNC)==1 and token is not None and token not in self.drops,'Three current drops after recovery only')
                            self.drops.add(token)
                        if path==RESYNC:require(n==0,'Exactly at most one recovery')
                        if path==GROWTH:
                            require(n<len(GROWTH_PLAN) and body.get('attribute')==GROWTH_PLAN[n] and not any(self.counts.get(x) for x in (HEAL,ATTACK,RESYNC,PICKUP)), 'Only ordered twenty preparation points before healing/combat')
                        if path==HEAL:require(n==0 and not self.counts.get(ATTACK) and not self.counts.get(RESYNC) and not self.counts.get(PICKUP),'One preparation potion before combat only')
                if 'request_id' in body:
                    require(re.fullmatch(r'[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}',body['request_id'])
                        and body['request_id'] not in self.ids,'Unique UI UUID required');self.ids.add(body['request_id'])
            self.counts[path]=n+1
        except Exception:self.poisoned=True;raise


def expected_post(path,s,epoch,body,plan=None,enemy=None,drop=None,attribute=None):
    if path==LOGIN:return dict(select_character=True)
    if path==LOGOUT:return {}
    require(s['epoch']==epoch,'Exact current owned epoch required')
    if path==SELECT:
        c=s['character_selection'];rows=[r for r in c['characters'] if r['slot']==2]
        require(s['phase']=='selecting' and c['epoch']==epoch and len(rows)==1 and rows[0]['name']=='1707120702'
            and rows[0]['type']==0,'Current slot2 required')
        return dict(epoch=epoch,selection_id=c['selection_id'],slot=2,name='1707120702')
    require(s['phase']=='online' and s['ready'] is True and s['pending'] is None,'Owned ready state required')
    if path in (STOP,RESYNC):return dict(epoch=epoch)
    if path==GROWTH:
        p=s['world']['player'];op=s.get('growth_operation')
        require(attribute in ('power','accuracy') and p['free_points']>0 and 0<p['hp']<=p['max_hp']
            and p.get('status')!=1 and not s['world']['combat']['target'] and not s['world']['pickup_pending']
            and (not op or op.get('prior_session') or op['status']=='confirmed'),'Alive peaceful current growth context required')
        return dict(epoch=epoch,request_id=body.get('request_id'),attribute=attribute,
            expected={k:deepcopy(p[k]) for k in ('level','free_points','stats')})
    if path==HEAL:
        item=s['world']['inventory']['pocket'].get('12');p=s['world']['player']
        require(type(item) is dict and item==dict(slot=12,item=3704,count=item.get('count'),option=0,option_level=0,duration=0,synergy=0,synergy_level=0)
            and type(item['count']) is int and 2<=item['count']<=3 and 0<p['hp']<p['max_hp'] and not s['world']['combat']['target'] and not s['world']['pickup_pending'],
            'Exact wounded role and current ordinary potions required')
        return dict(epoch=epoch,request_id=body.get('request_id'),source_slot=12,expected=deepcopy(item))
    require(healthy(s),'Half-health threshold: stop and exit only')
    if path==MOVE:
        require(plan is not None,'Bounded native plan required')
        return dict(epoch=epoch,actors=[dict(slot=0,generation=s['latest'][0]['generation'],target=plan['target'])])
    if path==ATTACK:
        require(enemy is not None and enemy['epoch']==epoch,'Original attack binding required')
        target(s,enemy['entity']['key'],(),enemy)  # Revalidate original generation; never replace intent.
        return dict(epoch=epoch,target=enemy['entity']['key'],expected_target=dict(resource=enemy['entity']['resource'],entry_generation=enemy['entry_generation']),actor=3)
    require(path==PICKUP and drop==drop_expected(s,drop['id']) and not s['world']['combat']['target']
        and not s['world']['pickup_pending'],'Exact current peaceful bead required')
    m=s['latest'][0];c=collision(s)
    require(m.get('position_valid') is True and not m.get('position_requires_resync')
        and reported_near(m,drop['cell'],1,base64.b64decode(c['flags_b64']),256,256),'Actual nearby position required')
    return dict(epoch=epoch,request_id=body.get('request_id'),expected=drop)


def dispatch_observation(s,path,enemy=None,drop=None):
    w=s['world'];p=w['player'];c=w['map_collision']
    value=dict(epoch=s['epoch'],retry=s['retry'],phase=s['phase'],map=w['map'],
        player={k:deepcopy(p.get(k)) for k in ('name','type','entity_id','hp','max_hp','status')},
        latest=deepcopy(s['latest']),collision={k:deepcopy(c[k]) for k in ('epoch','entry_generation','map','map_sha256')},
        collision_projection_sha256=digest(c))
    if path==ATTACK:
        value['target']=deepcopy(w['entities'][enemy['entity']['key']])
        value['original_target_binding']=dict(epoch=enemy['epoch'],key=enemy['entity']['key'],
            entry_generation=enemy['entry_generation'],resource=enemy['entity']['resource'])
    if path==PICKUP:value['drop']=drop_expected(s,drop['id'])
    return value


def box(cell,bounds):return bounds[0]<=cell[0]<=bounds[1] and bounds[2]<=cell[1]<=bounds[3]


def transition(before,after):
    require(before['world']['map']=='057' and after['world']['map']=='003' and after['epoch']==before['epoch']+1
        and after['retry']==before['retry'] and box(after['world']['player']['cell'],GATES['057'][3]),'Only current057->003 gate allowed')
    delta=lambda k:after['packet_counts'].get(k,0)-before['packet_counts'].get(k,0)
    require(delta('zone:receive:176')==1 and delta('zone:receive:177')==0
        and delta('zone:receive:102')==1 and delta('zone:receive:104')==1 and delta('zone:receive:67')==1
        and after['transport']['zone_connections']==before['transport']['zone_connections'], 'Actual B0/new66/68/43 required')
    rows=[r for r in after['transitions'] if r['epoch']==after['epoch']]
    require(len(rows)==1 and rows[0]['from_map']=='057' and rows[0]['to_map']=='003','Completed current transition required')
    return dict(from_map='057',to_map='003',b0=1,b1=0,entry_cell=after['world']['player']['cell'])


def recovered_assets(before,after,pocket):
    old={k:deepcopy(before['world'][k]) for k in FIELDS}
    unexposed={k:old['player'].pop(k) for k in ('experience','base_experience','next_experience')
        if k in old['player'] and k not in after['world']['player']}
    if old['player'].get('status')==0 and 'status' not in after['world']['player'] and after['world']['player']['hp']>0:
        unexposed['status']=old['player'].pop('status')
    assets(old,after,pocket=pocket)
    return old,unexposed


def classify(pickups,recovery,reason):
    return 'passed' if pickups and recovery and reason is None else 'partial'


class Partial(Exception):pass


class Run:
    def __init__(self,a,source,reference,out):
        self.args,self.source,self.reference,self.out=a,source,reference,out
        self.epoch=self.attempt=a.before_epoch+1;self.retry=0
        self.budget=Budget();self.armed=None;self.before=None;self.plan=None;self.enemy=None;self.drop=None;self.attribute=None
        self.page=None;self.owned=False;self.end=time.monotonic()+870  # Reserve30s within900s for owned close.
        self.cross_pending=False;self.recover_pending=False;self.economic_pending=False;self.attack_deadline=None
        self.pocket=deepcopy(reference['inventory']['pocket']);self.seen_events=set()
        self.report=dict(tool='T578',status='running',actual_game_server=True,real_browser=True,synthetic_events=False,
            source_commit=a.source_commit,source_digest=digest(source),source_sha256=source,
            loaded_gateway_commit_attested=a.loaded_gateway_commit,gateway_pid_attested=a.gateway_pid,
            root_lease_sha256=a.root_lease_sha256,offline_state_sha256=a.offline_state_sha256,
            requests=[],responses=[],reads={},static_sha256={},steps=[],walks=[],events=[],errors=[],screenshots=[],
            fights=[],pickups=[],ended_offline=False,normal_close_verified=False,root_action_required=False,
            full_quest_loop=False,raw_packet_review_required=True,
            limits=['At most 80 movement packets including stop, 3 attacks, 20 seconds per target, 900 seconds total.',
                'Only current missing-bead resources149/201/252 and natural354/355/356; partial is not collection success.',
                'One resync only; recovered selection is new; no replay or fresh68 repair of old receipt.',
                'Root alone archives non-auth raw packets and independently checks B6/B8/46/BE and saved state.'])
    def save(self):
        self.report['budget'] = dict(counts=self.budget.counts, poisoned=self.budget.poisoned)
        (self.out/'report.json').write_text(json.dumps(self.report, ensure_ascii=False, indent=2)+'\n')

    def safe_save(self):
        try: self.save()
        except Exception as e: self.report['persistence_error'] = safe_error(e)

    def frozen(self):
        require(head() == self.args.source_commit and hashes() == self.source, 'Frozen source changed')
        require(sha(Path(self.args.root_lease).resolve()) == self.args.root_lease_sha256
            and sha(Path(self.args.offline_state).resolve()) == self.args.offline_state_sha256, 'Lease/offline evidence changed')
        require(all(sha(ROOT/'web'/p) == value for p, value in self.report['static_sha256'].items()), 'Loaded static asset changed')

    def state(self): return self.page.evaluate("() => worldPreview.live.get('/api/state')")

    def snapshot(self, name, s):
        self.report['steps'].append(dict(step=name, state=deepcopy(s))); self.save()

    def response(self, response):
        path = urlsplit(response.url).path
        if path in POSTS:
            self.report['responses'].append(dict(path=path, status=response.status)); self.safe_save()
        if response.status >= 400 and path != '/favicon.ico':
            self.budget.poisoned = True; self.report['errors'].append(dict(source='HTTP', path=path, status=response.status))

    def click(self, selector, path, s=None):
        self.before = s if s is not None else self.state(); self.armed = path
        with self.page.expect_response(lambda r: r.url == ORIGIN+path, timeout=15000) as result:
            self.page.locator(selector).click()
        require(result.value.status == 200 and self.armed is None, 'POST response unknown; no retry')

    def view(self,s):
        self.page.wait_for_function('''v=>{const w=window.worldPreview;
          return w?.live.ready&&w.live.epoch===v.epoch&&w.data.map===v.map&&window.gameplay?.world===w.liveWorld;}''',
            arg=dict(epoch=s['epoch'],map=s['world']['map']),timeout=15000)
        for _ in range(100):
            s=self.inspect(self.state())
            c=collision(s)
            v=self.page.evaluate('''c=>{const w=worldPreview,bytes=Uint8Array.from(atob(c.flags_b64),x=>x.charCodeAt(0));
              return {flags:bytes.length===w.nav.flags.length&&bytes.every((x,i)=>x===w.nav.flags[i]),
                projection:w.liveWorld.map_collision,source:w.data.region_metadata.source_sha256['map/'+c.map+'.xmp'],
                epoch:w.live.epoch,map:w.data.map,name:w.liveWorld.player.name,pending:w.live.pending.size,
                motion:Array.from(w.live.motion.values()),received:w.live.received,
                sim:[w.sim.player.cell.x,w.sim.player.cell.y],status:document.getElementById('status').textContent};}''',c)
            if v['flags'] and v['projection']==c and v['source']==c['map_sha256'] and v['pending']==0 and v['name']=='1707120702': break
            self.page.wait_for_timeout(100)
        else: raise AssertionError('Browser did not receive actual current collision and owner')
        self.report.setdefault('views',[]).append({k:x for k,x in v.items() if k!='projection'}); self.save()
        return v

    def automatic_pickup_cleanup_context(self,s):
        """A failed dispatched pickup may trigger production recovery, never a retry permit."""
        if self.recover_pending or not self.budget.poisoned or self.budget.counts.get(LOGOUT):return None
        if s.get('epoch')!=self.epoch+1 or s.get('retry')!=self.retry+1:return None
        requests=[r for r in self.report['requests'] if r['path'] in (PICKUP,HEAL,GROWTH) and r.get('attempt')==self.attempt]
        before=[r['state'] for r in self.report['steps'] if r['step'].startswith('before_pickup_') or r['step']=='before_preparation_hp' or r['step'].startswith('before_growth_')]
        require(requests and before,'Automatic cleanup lacks dispatched pickup context')
        old=before[-1];w=s.get('world');zones=old['transport']['zone_connections']
        require(old['epoch']==self.epoch and old['retry']==self.retry and zones==1
            and old['world']['player']['name']=='1707120702' and old['world']['player']['type']==0
            and requests[-1]['body']['epoch']==self.epoch and requests[-1]['dispatch_may_have_executed'] is True
            and s['phase']=='online' and s['ready'] is True and s['connected'] is True and w is not None
            and w['player']['name']==old['world']['player']['name'] and w['player']['type']==old['world']['player']['type']
            and w['map']==old['world']['map'] and s['transport']['zone_connections']==zones
            and not s['transport']['handoffs'] and not old['transport']['handoffs']
            and s['transport']['last_close']==dict(epoch=self.attempt,complete=True,roles=['login','manager','zone']),
            'Automatic recovery cleanup lacks exact prior close/character/zone inheritance')
        proof=dict(old_attempt=self.attempt,old_public=self.epoch,old_retry=self.retry,
            new_attempt=s['epoch'],new_public=s['epoch'],new_retry=s['retry'],
            character=w['player']['name'],map=w['map'],zones=zones,pickup_request_id=requests[-1]['body']['request_id'],
            last_close=deepcopy(s['transport']['last_close']),business_retries_allowed=False)
        self.report['automatic_pickup_cleanup']=proof
        return dict(attempt=s['epoch'],public=s['epoch'],zones=zones,retry=s['retry'])

    def settle_automatic_cleanup(self,s):
        if not self.budget.poisoned or self.recover_pending or self.budget.counts.get(LOGOUT):return s
        requests=[r for r in self.report['requests'] if r['path'] in (GROWTH,HEAL,PICKUP)
            and r.get('attempt')==self.attempt and r.get('dispatch_may_have_executed') is True]
        if not requests or s.get('retry')!=self.retry+1 or s.get('phase') not in ('reconnecting','connecting','authenticating','entering'):return s
        # Read-only grace for production recovery already triggered by this owned intent.
        # The existing full close/character/zone proof below still authorizes the sole logout.
        deadline=min(self.end+27,time.monotonic()+8)
        while time.monotonic()<deadline:
            require(s['epoch'] in (self.epoch,self.epoch+1) and s['retry']==self.retry+1
                and (not s.get('world') or s['world']['player']['name']=='1707120702'), 'Automatic cleanup ownership changed')
            if s['phase']=='online' and s['ready']:return s
            self.page.wait_for_timeout(100);s=self.state()
        return s

    def cleanup(self):
        if not self.owned:return
        s=self.settle_automatic_cleanup(self.state()); self.report['terminal_state']=deepcopy(s); self.safe_save()
        automatic=self.automatic_pickup_cleanup_context(s)
        require(s['mode']=='standalone' and type(s['retry']) is int
            and (automatic is not None or s['retry'] in ({self.retry,self.retry+1} if self.recover_pending else {self.retry})
            and s['epoch'] in ({self.epoch,self.epoch+1} if self.cross_pending or self.recover_pending or self.budget.counts.get(LOGOUT) else {self.epoch}))
            and (s.get('world') is None or s['world']['player']['name']=='1707120702'), 'Cleanup withheld: ownership changed')
        if s['phase']=='offline':
            # A consumed logout is never repeated, even if transport/close proof is incomplete.
            require(self.budget.counts.get(LOGOUT)==1 and 'close_identity' in self.report, 'Unattributed offline closure')
            identity=self.report['close_identity']
        else:
            try:
                self.page.wait_for_function('id => (window.t578LastSeen||0)>=id',arg=s['last_event_id'],timeout=3000)
                self.collect()
            except Exception as error:self.report['cleanup_event_capture_error']=safe_error(error)
            attempt=automatic['attempt'] if automatic else self.attempt
            if self.recover_pending and s['epoch']==self.epoch+1:
                previous=next(x['state'] for x in reversed(self.report['steps']) if x['step']=='before_resync')
                require(s['transport']['last_close']==dict(epoch=self.attempt,complete=True,
                    roles=['login','manager']+['zone']*previous['transport']['zone_connections']), 'Recovery ownership lacks prior close')
                attempt=s['epoch']
            zones=s['transport']['zone_connections']
            require(type(zones) is int and 0<=zones<=2 and s['epoch'] in (attempt,attempt+1), 'Actual connection/public epoch mismatch')
            identity=dict(attempt=attempt,public=s['epoch'],zones=zones,retry=s['retry'])
            self.report['close_identity']=identity; self.snapshot('before_owned_cleanup',s)
            if not self.budget.counts.get(LOGOUT):
                self.before=s; self.armed=LOGOUT
                try:self.page.evaluate('() => worldPreview.live.disconnect()')
                except Exception as e:self.report['cleanup_logout_error']=safe_error(e)
            s=self.wait(lambda v:v['phase']=='offline',cleanup=True)
        self.report['terminal_state']=deepcopy(s); self.safe_save()
        offline(s,identity['public']+1,attempt=identity['attempt'],zones=identity['zones'],retry=identity['retry'])
        self.owned=False; self.report.update(ended_offline=True,root_action_required=False); self.safe_save()

    def panel(self,name):
        if self.page.locator('#'+name).is_hidden():self.page.locator('[data-panel-target="'+name+'"]').click()

    def shot(self,name):
        path=self.out/(f'{len(self.report["screenshots"]):02d}-'+name+'.png')
        require(not path.exists(),'Never overwrite evidence screenshot')
        self.page.screenshot(path=str(path),full_page=True)
        self.report['screenshots'].append(dict(file=path.name,sha256=sha(path)));self.save()

    def execute(self):
        try:
            from playwright.sync_api import sync_playwright
            with sync_playwright() as pw:
                browser=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
                    headless=True,timeout=15000,args=['--disable-background-networking'])
                try:
                    self.report['browser']=dict(name='Google Chrome',version=browser.version)
                    context=browser.new_context(viewport=dict(width=1440,height=1100),service_workers='block')
                    context.route('**/*',self.guard)
                    context.route_web_socket('**/*',lambda ws:(self.report['errors'].append(dict(source='blocked_websocket')),ws.close()))
                    self.page=context.new_page();self.page.set_default_timeout(10000);self.page.on('response',self.response)
                    self.page.on('pageerror',lambda e:self.report['errors'].append(dict(source='pageerror',error=safe_error(e))))
                    try:self.normal()
                    except BaseException as e:
                        self.budget.poisoned=True;self.report.update(status='failed',error=safe_error(e));self.safe_save()
                        try:self.collect();self.shot('failure')
                        except Exception:pass
                    finally:
                        try:self.cleanup()
                        except Exception as e:self.report.update(cleanup_error=safe_error(e),root_action_required=self.owned)
                finally:browser.close()
        except BaseException as e:self.report.update(status='failed',error=safe_error(e),root_action_required=self.owned)
        finally:
            if not self.report['ended_offline']:self.report.update(status='failed',root_action_required=self.owned)
            self.safe_save()
        return 0 if self.report['status'] in ('passed','partial') else 1

    def inspect(self,s):
        self.page.wait_for_function('id => (window.t578LastSeen||0)>=id',arg=s['last_event_id'],timeout=3000)
        self.collect()
        require(not self.report['errors'] and time.monotonic()<self.end,'Browser error/deadline; cleanup only')
        require(s['mode']=='standalone' and s['epoch']==self.epoch and s['retry']==self.retry and s['phase']=='online'
            and s['ready'] is True and s['connected'] is True and s['pending'] is None,'Exact owned ready context required')
        try:assets(self.reference,s,self.report['events'],pocket=self.pocket)
        except AssertionError:
            self.report.setdefault('first_asset_failure',dict(state=deepcopy(s),reference=deepcopy(self.reference),
                expected_pocket=deepcopy(self.pocket),captured_event_count=len(self.report['events']),
                captured_last_event_id=max((e.get('id',0) for e in self.report['events']),default=0)))
            self.safe_save();raise
        collision(s)
        op=s['world'].get('inventory_operation')
        require(not op or op.get('prior_session') or op['status'] not in ('unconfirmed','conflict') and not op.get('recovery_required'),
            'Unknown economic outcome: close only, never retry')
        self.audit(s);return s

    def audit(self,s):
        # Counts reset on a new connection, not on B0 public epoch changes.
        allowed={'zone:send:100':s['transport']['zone_connections'],'zone:send:105':s['packet_counts'].get('zone:receive:102',0),
            'zone:send:114':0,'zone:send:122':0,'zone:send:129':0,'zone:send:132':0,'zone:send:187':0}
        for r in self.report['requests']:
            if r.get('attempt')!=self.attempt:continue
            k={MOVE:'zone:send:114',STOP:'zone:send:114',ATTACK:'zone:send:122',PICKUP:'zone:send:129',HEAL:'zone:send:132',GROWTH:'zone:send:187'}.get(r['path'])
            if k:allowed[k]+=1
        for k,v in s['packet_counts'].items():
            if k.startswith('zone:send:') and k!='zone:send:None' and v:
                require(k in allowed and v==allowed[k],'Unexpected actual Zone action/count')
        require(s['transport']['zone_connections']==1 and not s['transport']['handoffs'],'Only validated B0 topology allowed')

    def wait(self,predicate,timeout=20,*,cleanup=False):
        end=time.monotonic()+timeout
        while time.monotonic()<end:
            s=self.state()
            if not cleanup:
                require(not self.report['errors'] and time.monotonic()<self.end,'Browser error/deadline while waiting')
                require(s['retry']<=self.retry+int(self.recover_pending),'Unrequested recovery; close only')
                if s.get('world'):
                    op=s['world'].get('inventory_operation')
                    require(not op or op.get('prior_session') or op['status'] not in ('conflict','unconfirmed') and not op.get('recovery_required'),
                        'Unknown economic receipt; close only')
            if predicate(s):return s
            self.page.wait_for_timeout(100)
        raise AssertionError('Timed out; no intent retry')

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
                    self.frozen()
                    current=self.state()  # Last public observation before dispatch, deliberately not atomic with server processing.
                    require(current['mode']=='standalone' and current['retry']==self.retry,'Dispatch ownership/retry changed')
                    if path==LOGIN:offline(current,self.args.before_epoch)
                    if path==MOVE:
                        require(current['latest']==self.before['latest'] and current['world']['map_collision']==self.before['world']['map_collision'],
                            'Movement proof changed after planning')
                    if path==ATTACK:
                        require(self.attack_deadline is not None and time.monotonic()<self.attack_deadline,'Attack budget already expired')
                expected=expected_post(path,current,self.epoch,req.post_data_json,self.plan,self.enemy,self.drop,self.attribute)
                token=(self.enemy['epoch'],self.enemy['entity']['key'],self.enemy['entry_generation']) if path==ATTACK else (self.epoch,self.drop['id'],self.drop['generation']) if path==PICKUP else None
                self.budget.claim(path,req.post_data_json,expected,token=token);self.armed=None
                if path==LOGIN:self.owned=True
                self.report['requests'].append(dict(path=path,body=deepcopy(req.post_data_json),attempt=self.attempt,
                    dispatch_may_have_executed=True,dispatch_observation=dispatch_observation(current,path,self.enemy,self.drop) if path in (MOVE,ATTACK,PICKUP) else None,
                    dispatch_check_atomic=False))
                self.safe_save() if path==LOGOUT else self.save()
            route.continue_()
        except Exception as e:
            self.budget.poisoned=True;self.report['errors'].append(dict(source='guard',method=req.method,path=path,error=safe_error(e)))
            self.safe_save();route.abort()

    def observe(self):
        self.page.evaluate('''() => {window.t578Events=[];window.t578Overflow=false;window.t578LastSeen=0;
          const source=worldPreview.live.source;if(!source)throw Error('SSE missing');
          source.addEventListener('message',m=>{const e=JSON.parse(m.data);window.t578LastSeen=Math.max(t578LastSeen,e.id||0);
          const types=['phase','protocol','entry','wire_update','quests_state','entity','entity_removed','entity_state',
          'combat','attack_requested','attack_stopped','player_growth','player_stats','vitals','skills_state','gold',
          'growth_operation','drop','drop_removed','pickup','pickup_unconfirmed','inventory_delta','inventory_operation','inventory','pet','pet_snapshot'];
          if(!types.includes(e.type))return;
          if(e.type==='protocol'&&(e.role!=='zone'||[100,101].includes(e.opcode)))return;
          if(t578Events.length>=16384){window.t578Overflow=true;return}
          // These production events contain only public non-auth data; no raw packet or credentials endpoint.
          t578Events.push(structuredClone(e));});}''')

    def collect(self):
        if self.page is None:return
        value=self.page.evaluate(DRAIN_EVENTS)
        require(not value['overflow'] and len(self.report['events'])+len(value['rows'])<32768,'Finite SSE evidence overflow')
        for e in value['rows']:
            token=(e.get('epoch'),e.get('id'))
            if token not in self.seen_events:self.report['events'].append(e);self.seen_events.add(token)
        self.save()

    def entry(self,s,*,initial=False):
        self.inspect(s);m=s['latest'][0];p=s['world']['player']
        require(m['cell']==m['target']==p['cell'] and m.get('position_valid') is True
            and not m.get('position_requires_resync') and 'request_id' not in m,'Fresh66 position required')
        if initial:
            if getattr(self.args,'resume_after_t589',False):
                require(s['world']['map']=='003' and p['cell'] in ([172,49],[173,49]),
                    'New66 must confirm saved cell on last actual battle approach')
            else:require(p['cell']==[169,89] and s['world']['map']=='057','Latest saved057169,89 required')
        self.view(s);self.snapshot('entry_'+str(s['epoch']),s);self.shot('entry-'+str(s['epoch']))

    def pace(self,goal,gate=None):
        s=self.state()
        if gate is not None and s['epoch']!=self.epoch:return s
        s=self.inspect(s);p=navigation(s,goal,gate=gate,pacing=True)
        until=time.monotonic()+p['remaining_ms']/1000+.30
        while time.monotonic()<until:
            current=self.state()
            if gate is not None and current['epoch']!=self.epoch:return current
            self.inspect(current)
            if not healthy(current):raise Partial('half_health_or_death')
            self.page.wait_for_timeout(100)
        return self.inspect(self.state())

    def walk(self,goal,*,gate=None):
        if self.budget.counts.get(MOVE,0)+self.budget.counts.get(STOP,0)>=76:raise Partial('movement_budget_reserved_for_stop')
        s=self.pace(goal,gate)
        try:self.plan=navigation(s,goal,gate=gate)
        except subprocess.CalledProcessError as e:
            if safe_error(e).get('message') in ('No safe bounded gate/entry route','No new bounded native segment'):
                raise Partial('no_current_safe_bounded_route') from e
            raise
        self.before=s;self.armed=MOVE;self.cross_pending=gate is not None;self.collect()
        result=self.page.evaluate('target => worldPreview.live.move([target])',self.plan['target'])
        row=dict(epoch=s['epoch'],map=s['world']['map'],before=deepcopy(s['latest'][0]),plan=deepcopy(self.plan),response=result)
        self.report['walks'].append(row);self.save()
        require(self.armed is None and type(result) is dict and type(result.get('request_id')) is int
            and result.get('epoch')==s['epoch'],'Unknown move dispatch; no retry')
        after=self.wait(lambda v:(v['epoch']==s['epoch'] and v['pending'] is None and v['latest']
            and v['latest'][0].get('request_id')==result['request_id']) or
            (gate is not None and v['epoch']==s['epoch']+1 and v['ready']),timeout=10)
        self.page.wait_for_function("v=>(window.t578Events||[]).some(e=>e.type==='wire_update'&&e.epoch===v.epoch&&e.request_id===v.id)",
            arg=dict(epoch=s['epoch'],id=result['request_id']),timeout=3000)
        self.collect();evidence=[e for e in self.report['events'] if e.get('type')=='wire_update' and e.get('epoch')==s['epoch']
            and e.get('slot')==0 and e.get('request_id')==result['request_id'] and e.get('target')==self.plan['target']]
        require(len(evidence)==1 and evidence[0].get('position_valid') is True and not evidence[0].get('position_requires_resync'),'Actual unique75 required')
        row['actual_wire_update']=evidence[0]
        if after['epoch']==s['epoch']:
            row['after']=movement(s,after,self.plan['target'],result);self.inspect(after)
            after=self.pace(goal,gate)
        metadata=struct.unpack('<65536H',base64.b64decode(collision(s)['metadata_b64']))
        reaches=gate is not None and any(metadata[x*256+y]==gate for x,y in self.plan['path'])
        if gate is not None and (after['epoch']!=s['epoch'] or reaches):
            after=self.wait(lambda v:v['epoch']==s['epoch']+1 and v['ready'],timeout=30)
            row['transition']=transition(s,after);self.epoch=after['epoch'];self.cross_pending=False
            self.entry(after);self.save();return True
        self.cross_pending=False;self.inspect(after);self.save();return False

    def stop(self):
        s=self.inspect(self.state());self.click('#battle-stop',STOP,s)
        after=self.wait(lambda v:v['pending'] is None and not v['world']['combat']['target'])
        self.collect();self.inspect(after);self.snapshot('stopped_'+str(self.budget.counts[STOP]),after)

    def candidates(self,s):
        result=[]
        for key in s['world']['entities']:
            try:
                item=target(s,key,self.report['events'])
                if item['entity']['resource'] not in {BEAD_RESOURCES[b] for b in missing_beads(s)}:continue
                if any(f['target']['epoch']==s['epoch'] and f['target']['entity']['key']==key
                    and f['target']['entry_generation']==item['entry_generation'] for f in self.report['fights']):continue
                if max(abs(item['entity']['cell'][i]-s['latest'][0]['target'][i]) for i in (0,1))>12:continue
                result.append(item)
            except AssertionError:continue
        return sorted(result,key=lambda v:sum(abs(v['entity']['cell'][i]-s['latest'][0]['target'][i]) for i in (0,1)))

    def fight(self,enemy):
        s=self.inspect(self.state())
        if not healthy(s):raise Partial('half_health_or_death')
        self.enemy=target(s,enemy['entity']['key'],self.report['events'],enemy)
        # Current native attack approach is bounded and cannot cross another gate.
        c=collision(s);m=s['latest'][0]
        proof=json.loads(subprocess.check_output(['node','-e',
            "const fs=require('fs'),{Navigation}=require('./web/navigation.js'),v=JSON.parse(fs.readFileSync(0,'utf8'));const n=new Navigation(256,256,Buffer.from(v.flags,'base64')),r=n.findNative({x:v.start[0],y:v.start[1]},{x:v.goal[0],y:v.goal[1]});process.stdout.write(JSON.stringify(r));"],
            input=json.dumps(dict(flags=c['flags_b64'],start=m['cell'],goal=self.enemy['entity']['cell'])),cwd=ROOT,text=True,timeout=5))
        meta=struct.unpack('<65536H',base64.b64decode(c['metadata_b64']))
        require(proof['status']=='ok' and len(proof['path'])<=25 and all(meta[p['x']*256+p['y']]<100 for p in proof['path']),
            'Current finite no-gate native attack approach required')
        self.panel('battle-panel');self.page.locator('#pets-attack').uncheck()
        self.page.locator('#monster-list').select_option(self.enemy['entity']['key'])
        require(not self.page.locator('#pets-attack').is_checked(),'No battle pets allowed')
        self.snapshot('before_attack_'+str(len(self.report['fights'])),s)
        row=dict(target=deepcopy(self.enemy),before=deepcopy(s),approach=proof,reason=None,kill_verified=False)
        self.report['fights'].append(row)
        started=time.monotonic();self.attack_deadline=min(self.end-30,started+20)
        row.update(started_monotonic=started,deadline_monotonic=self.attack_deadline)
        self.click('#battle-attack',ATTACK,s)  # HTTP wait consumes this same20s budget; unknown response closes only.
        deadline=self.attack_deadline;reason='no_bounded_kill';after=s;last_hp=self.enemy['entity']['hp']
        while time.monotonic()<deadline:
            after=self.inspect(self.state())
            if not healthy(after):reason='half_health_or_death';break
            try:now=target(after,self.enemy['entity']['key'],self.report['events'],self.enemy,alive=False)
            except AssertionError:reason='target_identity_or_generation_changed';break
            if now['entity']['hp']>last_hp:reason='target_hp_increased_unknown';break
            last_hp=now['entity']['hp']
            if now['entity']['hp']==0 or now['entity'].get('status')==1:
                hits=[e for e in current_events(after,self.report['events']) if e['id']>s['last_event_id'] and e['type']=='combat'
                    and e.get('source')=='3:'+str(s['world']['player']['entity_id']) and e.get('target')==self.enemy['entity']['key']]
                row['own_hits']=hits;row['kill_verified']=any(e.get('damage',0)>0 for e in hits)
                reason='observed_kill' if row['kill_verified'] else 'death_without_own_damage';break
            self.page.wait_for_timeout(100)
        row.update(after=deepcopy(after),reason=reason);self.stop();self.enemy=None;self.shot('combat-'+str(len(self.report['fights'])))
        if reason!='observed_kill':raise Partial(reason)

    def recover(self,*,via_drop=None):
        before=self.inspect(self.state());self.snapshot('before_resync',before);self.collect()
        prior=deepcopy(before['world'].get('inventory_operation'))
        require((prior is None or prior==self.report.get('preparation_hp',{}).get('receipt')) and not self.budget.counts.get(PICKUP),
            'This sole recovery is before pickups; no old receipt may be omitted or repaired')
        previous_close=dict(epoch=self.attempt,complete=True,roles=['login','manager']+['zone']*before['transport']['zone_connections'])
        self.before=before;self.armed=RESYNC;self.recover_pending=True;requests=len(self.report['requests'])
        if via_drop is not None:
            require(before['latest'][0].get('position_requires_resync') is True,'UI recovery needs actual battle position taint')
            self.panel('battle-panel');self.page.locator('#drop-list').select_option(str(via_drop['id']))
            with self.page.expect_response(lambda r:r.url==ORIGIN+RESYNC,timeout=15000) as result:self.page.locator('#drop-pickup').click()
            require(result.value.status==200 and self.armed is None,'Unknown UI resync result')
        else:
            result=self.page.evaluate('epoch => worldPreview.live.post("/api/resync",{epoch})',self.epoch)
            require(self.armed is None and result==dict(resyncing=True,epoch=self.epoch),'Unknown own resync result')
        s=self.wait(lambda v:v['epoch']==self.epoch+1 and v['ready'],timeout=55)
        require(s['retry']==self.retry+1 and s['transport']['last_close']==previous_close
            and s['world']['map']==before['world']['map'] and s['world']['map_collision']['entry_generation']>before['world']['map_collision']['entry_generation'],
            'One owned close and fresh current-map entry required')
        # No uncertain receipt is allowed into this normal recovery; new68 proves state only.
        prior_receipt(None,s)
        old_growth=before.get('growth_operation')
        if old_growth and not old_growth.get('prior_session'):
            require(old_growth['status']=='confirmed' and s.get('growth_operation')==dict(old_growth,prior_session=True)
                and s.get('growth_operations')==[], 'Recovery must retain exact prior growth without new current receipt')
        old,unexposed=recovered_assets(before,s,self.pocket)
        for opcode in (102,104,67):require(s['packet_counts'].get('zone:receive:'+str(opcode))==1,'Fresh66/68/43 required')
        require([r['path'] for r in self.report['requests'][requests:]]==[RESYNC], 'Recovery must send no old move/attack/pickup')
        self.reference=old;self.epoch=self.attempt=s['epoch'];self.retry=s['retry'];self.recover_pending=False
        self.entry(s)
        require(self.page.evaluate('() => gameplay.selectedDrop===null'),'Recovery must clear old drop selection')
        self.report['recovery']=dict(prior_connection_close=previous_close,public_epoch=self.epoch,
            fresh66_68_43=True,quest1_in_progress=True,no_old_POST_replay=True,
            before_pickups=len(self.report['pickups']),trigger='normal_pickup_UI_zero81' if via_drop else 'explicit_production_resync',
            proves_post_pickup_save=False,unexposed_growth_fields=unexposed,experience_save_verified=False)
        self.snapshot('after_owned_recovery',s);self.shot('recovered');return s

    def approach_drop(self,drop):
        for _ in range(10):
            s=self.inspect(self.state());require(drop_expected(s,drop['id'])==drop,'Current selected drop changed')
            m=s['latest'][0];c=collision(s)
            if m.get('position_valid') and not m.get('position_requires_resync') and reported_near(m,drop['cell'],1,base64.b64decode(c['flags_b64']),256,256):
                self.pace(drop['cell']);return self.inspect(self.state())
            # Finish a planned approach and request a different safe neighbor to obtain a new75 origin.
            goal=drop['cell']
            if goal==m['target']:
                choices=[[goal[0]+dx,goal[1]+dy] for dx,dy in ((1,0),(-1,0),(0,1),(0,-1))]
                feasible=[]
                for p in choices:
                    try:navigation(s,p);feasible.append(p)
                    except (AssertionError,subprocess.SubprocessError):pass
                if not feasible:raise Partial('no_safe_new_pickup_position')
                goal=feasible[0]
            self.walk(goal)
        raise Partial('pickup_position_not_proven_within_budget')

    def pickup(self,drop):
        s=self.approach_drop(drop);self.drop=drop_expected(s,drop['id'])
        # Binding and movement completed before normal list/button interaction;
        # unarmed auto-approach posts are blocked, never hidden from budgets.
        self.panel('battle-panel');self.page.locator('#drop-list').select_option(str(drop['id']))
        self.snapshot('before_pickup_'+str(len(self.report['pickups'])),s);self.economic_pending=True
        self.click('#drop-pickup',PICKUP,s)
        body=next(r['body'] for r in reversed(self.report['requests']) if r['path']==PICKUP)
        after=self.wait(lambda v:v.get('world',{}).get('inventory_operation',{}).get('request_id')==body['request_id']
            and v['world']['inventory_operation']['status']!='pending',timeout=12)
        self.page.wait_for_function('id => (window.t578LastSeen||0)>=id',arg=after['last_event_id'],timeout=3000)
        self.collect();op=receipt(s,after,body,self.report['events']);self.economic_pending=False
        self.pocket=deepcopy(after['world']['inventory']['pocket']);self.inspect(after)
        self.report['pickups'].append(dict(before=deepcopy(s),after=deepcopy(after),body=body,receipt=op))
        self.snapshot('pickup_confirmed_'+str(len(self.report['pickups'])),after);self.shot('pickup-'+str(len(self.report['pickups'])))
        self.drop=None

    def available_drops(self,s):
        rows=[]
        for key in s['world']['drops']:
            try:d=drop_expected(s,key)
            except (AssertionError,ValueError):continue
            if d['item'] in missing_beads(s) and (s['epoch'],d['id'],d['generation']) not in self.budget.drops:rows.append(d)
        return sorted(rows,key=lambda d:sum(abs(d['cell'][i]-s['latest'][0]['target'][i]) for i in (0,1)))

    def close_normal(self):
        before=self.inspect(self.state());self.collect();self.snapshot('before_normal_close',before)
        identity=dict(attempt=self.attempt,public=self.epoch,zones=before['transport']['zone_connections'],retry=self.retry)
        self.report['close_identity']=identity;self.click('#live-disconnect',LOGOUT,before)
        final=self.wait(lambda v:v['phase']=='offline',cleanup=True)
        offline(final,self.epoch+1,attempt=self.attempt,zones=identity['zones'],retry=self.retry)
        self.owned=False;self.report.update(ended_offline=True,normal_close_verified=True,terminal_state=final)
        self.frozen();require(not self.report['errors'] and not self.budget.poisoned,'Errors prevent normal acceptance')
        self.report['growth_ledger']=[e for e in self.report['events'] if e['type'] in ('player_growth','player_stats','vitals','skills_state','gold')]
        self.report.update(source_hashes_stable=True,protected_assets_verified=True)

    def prepare_growth(self):
        self.report['preparation_growth']=[];self.panel('role-panel')
        for attribute in GROWTH_PLAN:
            before=self.inspect(self.state());self.attribute=attribute
            self.snapshot('before_growth_'+str(len(self.report['preparation_growth'])),before)
            self.page.locator('#growth-'+attribute).click()
            self.click('#growth-confirm',GROWTH,before)
            body=next(r['body'] for r in reversed(self.report['requests']) if r['path']==GROWTH)
            after=self.wait(lambda s:(s.get('growth_operation') or {}).get('request_id')==body['request_id']
                and s['growth_operation']['status']!='pending',timeout=12)
            self.inspect(after)
            op=growth_receipt(before,after,body,self.report['events'])
            self.report['preparation_growth'].append(dict(body=body,receipt=op,actual_player=deepcopy(after['world']['player'])))
            self.save()
        self.attribute=None;self.snapshot('after_preparation_growth',after);self.shot('prepared-growth')

    def prepare_hp(self):
        before=self.inspect(self.state())
        if before['world']['player']['hp']==before['world']['player']['max_hp']:return
        self.snapshot('before_preparation_hp',before);self.panel('bag-panel')
        self.page.locator('#bag-grid [data-slot="12"]').click()
        self.economic_pending=True;self.click('#inventory-use-hp',HEAL,before)
        body=next(r['body'] for r in reversed(self.report['requests']) if r['path']==HEAL)
        after=self.wait(lambda s:(s.get('world',{}).get('inventory_operation') or {}).get('request_id')==body['request_id']
            and s['world']['inventory_operation']['status']!='pending',timeout=12)
        self.page.wait_for_function('id => (window.t578LastSeen||0)>=id',arg=after['last_event_id'],timeout=3000);self.collect()
        rows=[e for e in current_events(after,self.report['events']) if e['id']>before['last_event_id']]
        op=after['world']['inventory_operation'];pocket=deepcopy(before['world']['inventory']['pocket']);pocket['12']['count']-=1
        require(op==dict(kind='use_hp',request_id=body['request_id'],source_slot=12,item=body['expected'],status='confirmed')
            and after['world']['inventory']['pocket']==pocket,'One actual potion decrement and confirmed receipt required')
        hp=after['world']['player']['hp']
        require(before['world']['player']['hp']<hp<=after['world']['player']['max_hp']
            and any(e['type']=='inventory_delta' and e.get('slot')==12 and e.get('item')==pocket['12'] for e in rows)
            and any(e['type']=='vitals' and e.get('actor_kind')==3 and e.get('index')==10 and e.get('value')==hp for e in rows)
            and any(e['type']=='inventory_operation' and e.get('operation')==op for e in rows)
            and after['packet_counts'].get('zone:send:132',0)==before['packet_counts'].get('zone:send:132',0)+1,
            'Actual84/85/HP/current receipt evidence required')
        self.pocket=pocket;self.economic_pending=False;self.inspect(after)
        self.report['preparation_hp']=dict(before=deepcopy(before),after=deepcopy(after),body=body,receipt=op)
        self.snapshot('after_preparation_hp',after);self.shot('prepared-hp')

    def normal(self):
        self.page.goto(ORIGIN+'/',wait_until='domcontentloaded')
        self.page.wait_for_function('() => !!window.worldPreview && !!window.gameplay && !!window.characterSelectionUI')
        s=self.state();offline(s,self.args.before_epoch);self.snapshot('fresh_gateway',s)
        self.click('#character-login',LOGIN,s);s=self.wait(lambda v:v['phase']=='selecting',timeout=45)
        expected_post(SELECT,s,self.epoch,{});self.snapshot('actual_roster',s)
        self.page.wait_for_function('() => !!worldPreview.live.source');self.observe()
        self.page.locator('#character-selection input[type="radio"][value="2"]').check()
        self.click('#character-selection button:has-text("进入游戏")',SELECT,s)
        s=self.wait(lambda v:v['ready'],timeout=45);self.entry(s,initial=True)
        # T586 already prepared twenty points and one potion; never repeat those intents.
        self.prepare_hp()
        reason=None
        try:
            if not getattr(self.args,'resume_after_t589',False):
                for _ in range(12):
                    if self.walk([180,84],gate=101):break
                else:raise Partial('no_gate_within_finite_budget')
            if self.available_drops(self.inspect(self.state())):raise Partial('existing_natural_bead_ready')
            goals=([165,39],[183,38]) if missing_beads(s)&{354,355} else ([153,128],[142,178],[157,108])
            for goal in goals:
                for _ in range(24):
                    s=self.inspect(self.state())
                    if not healthy(s):raise Partial('half_health_or_death')
                    candidates=self.candidates(s)
                    if candidates:break
                    if max(abs(s['latest'][0]['target'][i]-goal[i]) for i in (0,1))<=1:break
                    self.walk(goal)
                if self.candidates(self.inspect(self.state())):break
            else:raise Partial('no_current_missing_bead_resource_in_finite_search')
            for _ in range(3):
                s=self.inspect(self.state());candidates=self.candidates(s)
                if not candidates:break
                self.fight(candidates[0])
                if self.available_drops(self.inspect(self.state())):break
            if not self.report['fights']:raise Partial('no_current_target')
        except Partial as e:reason=None if str(e)=='existing_natural_bead_ready' else str(e)
        s=self.inspect(self.state())
        if s['world']['combat']['target']:self.stop();s=self.inspect(self.state())
        if healthy(s):
            drops=self.available_drops(s)
            self.recover(via_drop=drops[0] if drops and s['latest'][0].get('position_requires_resync') else None)
            try:
                for _ in range(3):
                    s=self.inspect(self.state());drops=self.available_drops(s)
                    if not drops:break
                    self.pickup(drops[0])
            except Partial as e:reason=str(e)
        else:reason=reason or 'half_health_or_death';self.report['recovery_skipped']='Health stop: no further business operations'
        self.close_normal()
        complete=classify(self.report['pickups'],self.report.get('recovery'),reason)=='passed'
        self.report.update(status='passed' if complete else 'partial',collection_confirmed=bool(self.report['pickups']),
            stop_reason=reason or ('bounded_natural_collection_confirmed' if complete else 'no_natural_task_bead_collected'),
            quest_completed=False,post_pickup_save_verified=False)
        self.save()


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for n in ('print-source-digest','preflight-only','execute-collection-live','exclusive-root-lease','resume-after-t589'):p.add_argument('--'+n,action='store_true')
    for n in ('source-commit','source-digest','loaded-gateway-commit','offline-state','offline-state-sha256','root-lease','root-lease-sha256','output'):p.add_argument('--'+n)
    p.add_argument('--before-epoch',type=int,default=168);p.add_argument('--gateway-pid',type=int);a=p.parse_args(argv)
    if a.print_source_digest:print(digest(hashes()));return 0
    require(all(getattr(a,n.replace('-','_')) is not None for n in ('source-commit','source-digest','loaded-gateway-commit','offline-state','offline-state-sha256','root-lease','root-lease-sha256','gateway-pid')),'Complete root attestations required')
    source,reference=preflight(a)
    if a.preflight_only:print(json.dumps(dict(status='offline_preflight_passed',source_digest=digest(source),before_epoch=a.before_epoch)));return 0
    require(a.execute_collection_live and a.output,'Explicit root execution and fresh output required')
    out=(ROOT/a.output).resolve();require(out.is_relative_to((ROOT/'var').resolve()) and out!=(ROOT/'var').resolve() and not out.exists(),'Fresh var output required')
    out.mkdir(parents=True,exist_ok=False);run=Run(a,source,reference,out);run.save();result=run.execute()
    print(json.dumps({k:run.report.get(k) for k in ('status','collection_confirmed','stop_reason','ended_offline','root_action_required','error')}));return result


if __name__=='__main__':raise SystemExit(main())
