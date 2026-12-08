"""T609 root-only current017/task2 accept/refusal/refresh/owned recovery.
Import, source digest and preflight are offline. Explicit execution alone opens
Chrome. No config/registry/capture/SQL/process inspection or historical imports.
"""
import argparse
import base64
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import time
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'gateway'))
from movement_guard import reported_near
from quest_consumption import _ACCEPT_TEXT, _REFUSAL_TEXT
from storage_pet import matches_transfer_record
from pet_view import PetView

ORIGIN = 'http://127.0.0.1:18800'
LOGIN, SELECT, MOVE, RESYNC, LOGOUT = ('/api/login', '/api/characters/select', '/api/move', '/api/resync', '/api/logout')
OPEN, CHOICE, CLOSE, ACTION = ('/api/npc/open', '/api/npc/select', '/api/npc/close', '/api/quests/action')
POSTS = {LOGIN, SELECT, MOVE, RESYNC, LOGOUT, OPEN, CHOICE, CLOSE, ACTION}
MAX_MOVES = 80
DRAIN_EVENTS = "() => {const rows=window.t609Events||[];window.t609Events=[];return {rows,overflow:!!window.t609Overflow}}"
BEFORE = 'docs/evidence/t605-before-root-owned-close.json'
BASE_OFFLINE = 'docs/evidence/t605-offline-final-state.json'
OFFLINE = 'docs/evidence/t609-entry-offline-final-state.json'
ENTRY_REPORT = 'docs/evidence/t609-quest2-017-live-01/report.json'
PROOF = 'docs/evidence/t605-root-verification.json'
PINS = {
    BEFORE: 'aa37d5c16ba33836eded755dd8a19079092fdd490fc5edd2debf03128b252004',
    BASE_OFFLINE: 'fd6f538afe4a3de4a3d991291440911766b2baa81b2df6201d4f5a7321e48085',
    OFFLINE: '5b70aaa772baaadf08706b79263cc205d869e4bf304321daa302c42d31aabc23',
    ENTRY_REPORT: 'f21672083f5cb45619cd929bbd3b3a9dd82976bf36ffebede4470e257ef7a47c',
    PROOF: '2aa1ef542891903bc0222469d8ee47c04f9699d4d6c5bf0cd8004d0729f439d3',
    'docs/tasks/T373-pet-reentry-timer.md': 'e04017763f7bbb30ecb85a0a87e9f7d5bdc8f06140401de12b018dfefd55448f',
}
FIELDS = ('map','player','inventory','pets','skills','skill_points','quests',
          'pets_snapshot_complete','skills_snapshot_complete','quests_snapshot_complete')
PROFILE = 'registered-map-regions-static-label-v1'
MAP = '017'
QUEST_BEFORE={'1':2}
QUEST_AFTER={'1':2,'2':1}
BEADS={13:356,14:354,15:355}


# Finite copied T605 UI/guards, native navigation, atomic SSE and owned cleanup.
# No historical driver imports or execution; no gate traversal in this driver.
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
        and c['map'] == MAP and c['epoch'] == s['epoch'] and c['profile'] == PROFILE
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
const m=v.motion,start=p(m.cell),old=p(m.target),goal=p(v.goal),bounds=[0,255,0,255];
const allowed=c=>c.x>=bounds[0]&&c.x<=bounds[1]&&c.y>=bounds[2]&&c.y<=bounds[3]
 &&meta.readUInt16LE(2*(c.x*256+c.y))<100;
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
// A* uses the current017 collision, forbidding every gate; both native paths are checked.
const safe=new Navigation(256,256,Buffer.from(v.flags,'base64'));
for(let y=0;y<256;y++)for(let x=0;x<256;x++)if(!allowed({x,y}))safe.flags[x*256+y]|=7;
let route=safe.find(reference,goal);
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

def navigation(s, goal, *, pacing=False):
    c = collision(s); m = s['latest'][0]; elapsed=s['bridge_ms']-m['received_ms']
    require(s['pending'] is None and m.get('position_valid') is True and not m.get('position_requires_resync')
        and 0 <= elapsed <= 600000 and type(m['budget']) is int and 1 <= m['budget'] <= 32, 'Current motion required')
    data=dict(flags=c['flags_b64'],metadata=c['metadata_b64'],motion=m,elapsed_ms=elapsed,pacing=pacing,
        goal=goal,map=c['map'],approach=not pacing)
    result=json.loads(subprocess.check_output(['node','-e',NAV],input=json.dumps(data),cwd=ROOT,text=True,stderr=subprocess.PIPE,timeout=5))
    require(0 <= result['remaining_ms'] <= 12000, 'Bounded pacing required')
    if not pacing:
        require(2 <= len(result['path']) <= 17 and result['path'][0] == result['planning_cell']
            and result['path'][-1] == result['target'] and result['target'] not in result['reported_path'], 'New finite path required')
    return result

def hashes():
    paths=set((ROOT/'gateway').glob('*.py')) | set((ROOT/'web').rglob('*.js'))
    paths |= set((ROOT/'web').glob('*.css')) | set((ROOT/'web').glob('*.json')) | set((ROOT/'web').glob('maps/*/world.json'))
    paths |= {ROOT/p for p in (*PINS,'web/index.html','gateway/cipher-table.json','tools/map-registered-regions.json',
        'tests/browser/test_quest2_017_live.py','tests/unit/test_quest2_017_live_driver.py','docs/tasks/T609-quest2-017-live.md')}
    if (ROOT/'assets-manifest.json').is_file():paths.add(ROOT/'assets-manifest.json')
    return {p.relative_to(ROOT).as_posix():sha(p) for p in sorted(paths)}


def historical():
    require(all(sha(ROOT/p)==v for p,v in PINS.items()),'Pinned T605/T373 evidence changed')
    s,t,p=[read(ROOT/x) for x in (BEFORE,BASE_OFFLINE,PROOF)]
    require(p['status']=='verified_partial_route_and_root_owned_close'
        and p['original_report_status']=='failed' and p['actual_game_server'] is True
        and p['entry_verified'] and p['root_owned_close_verified'] and p['no_unresolved_economic_result']
        and p['quest_actions']==0 and p['quest2_accepted'] is False
        and p['before_close_sha256']==PINS[BEFORE] and p['terminal_sha256']==PINS[BASE_OFFLINE]
        and p['offline_epoch']==199 and p['closed_attempt']==196 and p['closed_zones']==2,
        'Verified T605 partial017 entry and owned close required; original remains failed')
    offline(t,199,attempt=196,zones=2,retry=0)
    require(s['epoch']==198 and s['retry']==0 and s['ready'] is True and s['phase']=='online'
        and s['transport']['zone_connections']==2 and s['transport']['zone_port']==20168
        and len(s['transport']['handoffs'])==1 and s['quest_action']['operation'] is None,
        'Exact root017 preclose state required')
    w={k:deepcopy(s['world'][k]) for k in FIELDS};pocket=w['inventory']['pocket']
    require(w['map']=='017' and w['player']['name']=='1707120702'
        and w['player']['type']==0 and w['player']['cell']==[37,136] and w['player']['level']==10
        and w['player']['hp']==w['player']['max_hp']==44 and w['player']['free_points']==24
        and w['player']['gold']==282476 and w['skill_points']==5 and w['quests']==QUEST_BEFORE
        and set(pocket)=={str(i) for i in range(16)} and not w['inventory']['equipment']
        and set(w['pets'])=={'1:'+str(i) for i in range(6)}
        and s['latest'][0]['cell']==s['latest'][0]['target']==[37,136]
        and 'request_id' not in s['latest'][0], 'Exact017 position and full three-bead baseline required')
    for slot,item in BEADS.items():
        require(pocket[str(slot)]==dict(slot=slot,item=item,count=1,option=0,option_level=0,duration=0,synergy=0,synergy_level=0),
            'Exact ordinary bead record required')
    require(all(w[k] is True for k in FIELDS[-3:]),'Complete historical snapshots required')
    for key,row in w['pets'].items():validate_pet(key,row)
    latest=read(ROOT/ENTRY_REPORT);terminal=read(ROOT/OFFLINE)
    require(latest['status']=='failed' and latest['error']==dict(type='AssertionError',message='Timed out; no intent retry')
        and latest['ended_offline'] and not latest['root_action_required'] and not latest['errors']
        and latest['budget']['counts']=={LOGIN:1,SELECT:1,LOGOUT:1} and not latest['walks'],
        'Latest failed entry must have zero movement/economic operations and safe owned cleanup')
    offline(terminal,201,attempt=200,zones=1,retry=0)
    require({k:v for k,v in terminal.items() if k!='bridge_ms'}==
        {k:v for k,v in latest['terminal_state'].items() if k!='bridge_ms'},'Latest offline closure must match report')
    entries=[x['state'] for x in latest['steps'] if x['step']=='entry_200']
    require(len(entries)==1 and entries[0]['world']['player']['cell']==[37,136],'Actual017 reentry required')
    assets(w,entries[0],[QUEST_BEFORE],False,cross_entry=True)
    w['pets']=deepcopy(entries[0]['world']['pets'])
    return w


def validate_pet(key,row):
    """Reparse each full120B; verify every PetView field and both origin aliases."""
    require(type(row) is dict and type(row.get('generation')) is int and row['generation']>=1,
        'Actual pet generation required')
    raw=row['record_hex']
    require(type(raw) is str and re.fullmatch('[0-9a-f]{240}',raw),'Complete original pet120B required')
    parsed=PetView.from_packet(b'\x67'+bytes.fromhex(raw)).public()
    expected=dict(parsed['view'],generation=row['generation'],origin=parsed['origin'],
        projection_revision=parsed['revision'],provenance=parsed['provenance'],stats_current=parsed['stats_current'],
        record_hex=raw,raw_hash=parsed['origin']['raw_hash'])
    # Historical reports predate T619's explicit u64 fields; verify every
    # field they contain without rewriting their original evidence.
    growth_fields=('experience','base_experience','next_experience')
    if not any(field in row for field in growth_fields):
        for field in growth_fields:expected.pop(field)
    require(key=='1:'+str(row['slot']) and row['storage']==1 and digest(row)==digest(expected),
        'All PetView functional fields and raw hash/origin must match actual120B')


def cross_entry_pets(before,after):
    require(set(before)==set(after)=={'1:'+str(i) for i in range(6)},'All six pocket pets required')
    differences={}
    for key,a in before.items():
        b=after[key];validate_pet(key,a);validate_pet(key,b)
        require(matches_transfer_record(a['record_hex'],b['record_hex']),
            'Cross-entry pet bytes outside T37396..99 changed')
        left=deepcopy(a);right=deepcopy(b)
        # Raw evidence has just been validated and compared, never rewritten in reports.
        for row in (left,right):
            raw=bytes.fromhex(row['record_hex'])
            for field,offset in (('experience',37),('base_experience',45),('next_experience',53)):
                row.setdefault(field,str(int.from_bytes(raw[offset:offset+8],'little')))
            for field in ('generation','origin','record_hex','raw_hash'):row.pop(field)
        require(digest(left)==digest(right),'Cross-entry PetView functional fields changed')
        if a['record_hex']!=b['record_hex']:
            aa=bytes.fromhex(a['record_hex']);bb=bytes.fromhex(b['record_hex'])
            differences[key]=dict(offsets=[i for i in range(120) if aa[i]!=bb[i]],
                before=aa[96:100].hex(),after=bb[96:100].hex(),
                before_raw_hash=a['raw_hash'],after_raw_hash=b['raw_hash'])
    return differences


def inventory_after(reference, removed):
    result=deepcopy(reference['inventory'])
    require(set(removed)<=set(BEADS),'Only the three exact bead slots may change')
    for slot in removed:del result['pocket'][str(slot)]
    return result


def assets(reference,s,quests,consumption=False,*,cross_entry=False):
    w=s['world'];a=deepcopy(reference);b={k:deepcopy(w[k]) for k in FIELDS}
    require(w['map'] == MAP and all(w[k] is True for k in FIELDS[-3:])
        and not w['pickup_pending'] and not w['combat']['target']
        and len(s['latest'])==1 and s['latest'][0]['slot']==0,'Complete peaceful slot2 assets required')
    require(any(w['quests']==q for q in quests),'Unexpected quest state; stop without retry')
    removed={slot for slot in BEADS if str(slot) not in w['inventory']['pocket']}
    require(consumption or not removed,'No consumption before armed acceptance')
    require(consumption!='complete' or removed==set(BEADS),'All three cleared slots must remain absent')
    require(w['inventory']==inventory_after(reference,removed),'Only exact whole bead removals allowed')
    a['inventory']=deepcopy(b['inventory'])
    if cross_entry:
        cross_entry_pets(a['pets'],b['pets'])
        a['pets']=deepcopy(b['pets'])
    for v in (a,b):
        v.pop('map');v.pop('quests');v['player'].pop('cell');v['player'].pop('entity_id')
    require(digest(a)==digest(b),'Protected full assets changed; cleanup only')
    return w


def npc(s,*,near=False):
    require(s['world']['map']=='017','NPC only on017')
    rows=[v for v in s['world']['entities'].values() if v.get('kind')==5 and v.get('resource')==251]
    require(len(rows)==1,'Unique currently visible kind5/resource251 required')
    n=rows[0];require(n['cell']==[125,87],'Original current NPC251 position required')
    require(type(n['id']) is int and 0<=n['id']<=63 and n['key']=='5:'+str(n['id']),'Current NPC identity required')
    if near:
        c=collision(s);m=s['latest'][0]
        require(m.get('position_valid') is True and not m.get('position_requires_resync')
            and reported_near(m,n['cell'],16,base64.b64decode(c['flags_b64']),256,256),'Production reported_near required')
    return n


def menu(s,choice):
    n=npc(s,near=True);flow=s['npc_session'];d=flow['dialog']
    require(not flow['pending'] and not flow['uncertain'] and type(d) is dict
        and d['resource']==251 and d['npc']==n['id'] and type(d['revision']) is int and d['revision']>0
        and d['text_encoding_valid'] is True and sum(o['id']==choice for o in d['options'])==1,
        'Current original menu/revision lacks unique required choice')
    return d


def receipt(s,expected):
    op=s['quest_action']['operation'];require(type(op) is dict,'Actual quest receipt required')
    action=expected['action']
    require(action in ('accept','submit') and op['epoch']==s['epoch'] and not op.get('prior_session')
        and op['write_started'] is True and op['npc_key']==npc(s)['key'] and op['quest']==2
        and all(op[k]==expected[k] for k in ('epoch','request_id','npc_key','revision','action','expected')),
        'Receipt must match single current sent intent')
    observed=op['observed'];require(type(observed) is dict,'Actual observations required')
    d=observed['dialog'];require(type(d) is dict,'Actual original A7 required');text=d['text']
    require(d==dict(npc=op['npc'],text=text,text_encoding_valid=True,options=[],
        items=[dict(id=0,text=text,text_encoding_valid=True)]),'Exact original A7 structure required')
    require(s['world']['quests']==QUEST_AFTER,'Task2 must remain in progress')
    if action=='submit':
        require(op['status']=='rejected' and observed['quest'] is None and observed['consumed']==[]
            and text==_REFUSAL_TEXT and s['world']['inventory']==expected['expected']['inventory']
            and not any(r['item']==357 for r in s['world']['inventory']['pocket'].values()),
            'Exact missing-leaf rejection without42/85 required')
    else:
        planned=[dict(item=item,quantity=1,slot=slot,before=expected['expected']['inventory']['pocket'][str(slot)],after=None)
            for slot,item in BEADS.items()]
        require(op['status']=='confirmed' and observed['quest']=={'quest':2,'state':1} and text==_ACCEPT_TEXT
            and sorted(observed['consumed'],key=lambda r:r['slot'])==planned
            and s['world']['inventory']==inventory_after(expected['expected'],set(BEADS)),
            'Actual42state1 plus A7 and all three exact85 required')
    return deepcopy(op)


def prior_receipt(before,after):
    expected=deepcopy(before);expected['prior_session']=True
    require(after['quest_action']['operation']==expected and after['world']['quests']==QUEST_AFTER,
        'New43 must retain prior receipt without filling old ACK')


def entry_events(s,events):
    rows=[e for e in events if e.get('epoch')==s['epoch']]
    entries=[e for e in rows if e.get('type')=='entry']
    require(len(entries)==1 and entries[0]['map']==s['world']['map']
        and entries[0]['cell']==s['world']['player']['cell']
        and entries[0]['entity_id']==s['world']['player']['entity_id'],'Unique actual new66 entry SSE required')
    require(sum(e.get('type')=='protocol' and e.get('role')=='zone' and e.get('direction')=='receive'
        and e.get('opcode')==102 for e in rows)==1,'Unique actual receive66 protocol required')
    require(any(e.get('type')=='inventory' and e.get('inventory')==s['world']['inventory'] for e in rows),
        'Actual current68 full inventory SSE required')
    require(any(e.get('type')=='quests_state' and e.get('complete') is True and e.get('quests')==s['world']['quests']
        for e in rows),'Actual current43 complete quest SSE required')
    return deepcopy(entries[0])


def action_events(before,after,op,events):
    rows=[e for e in events if e.get('epoch')==after['epoch'] and e.get('id',0)>before['last_event_id']]
    require(any(e.get('type')=='quest_action' and e.get('state',{}).get('operation')==op for e in rows),
        'Actual terminal SSE receipt required')
    deltas=[e for e in rows if e.get('type')=='inventory_delta']
    quests=[e for e in rows if e.get('type')=='quests_state']
    if op['action']=='accept':
        require(len(deltas)==3 and sorted((e['slot'],e['item']) for e in deltas)==[(13,None),(14,None),(15,None)]
            and all(e['before']==before['world']['inventory']['pocket'][str(e['slot'])] for e in deltas)
            and len(quests)==1 and quests[0]['quests']==QUEST_AFTER and quests[0]['complete'] is True,
            'Actual unique three85 and target42 SSE required')
    else:require(not deltas and not quests,'Missing-leaf refusal must send zero42/85')


def audit(s,*,moves,menus,updates,consumed=0):
    require(s['transport']['zone_connections']==1 and s['transport']['zone_port']==20168
        and not s['transport']['handoffs'],'Only original single017 Zone20168 permitted')
    entries=1;c=s['packet_counts']
    allowed={'zone:send:100':1,'zone:send:105':entries,'zone:send:114':moves,'zone:send:166':menus}
    require(type(c.get('zone:send:None',0)) is int and 0<=c.get('zone:send:None',0)<=20,'Bounded original30s empty heartbeat required')
    for k,v in c.items():
        if ':send:' in k and v and k!='zone:send:None':
            permitted={**allowed,'manager:send:0':1,'manager:send:2':1,'manager:send:6':1,
                'login:send:10':1,'login:send:21':1,'login:send:27':1}
            require(k in permitted and v==permitted[k],'Unexpected transport write')
    for k,v in {**allowed,'zone:receive:102':entries,'zone:receive:103':6*entries,'zone:receive:104':entries,
        'zone:receive:67':entries,'zone:receive:66':updates,'zone:receive:117':moves,'zone:receive:167':menus,
        'zone:receive:176':0,'zone:receive:177':0,'zone:receive:133':consumed}.items():require(c.get(k,0)==v,'Exact entry/quest/menu/move counts required')


class Budget:
    def __init__(self):self.counts={};self.poisoned=False;self.ids=set()
    def claim(self,path,body,expected):
        try:
            require(path in POSTS and digest(body)==digest(expected) and not self.counts.get(LOGOUT),'Unexpected or changed POST')
            n=self.counts.get(path,0)
            if path==LOGOUT:require(self.counts.get(LOGIN)==1 and body=={},'Only own login may close')
            else:
                require(not self.poisoned,'Unknown outcome: cleanup only')
                require(path==LOGIN or self.counts.get(LOGIN)==1,'Login required')
                if path==LOGIN:require(not self.counts,'One login only')
                elif path==SELECT:require(n==0 and not self.counts.get(RESYNC),'One initial slot selection')
                else:
                    require(self.counts.get(SELECT)==1 and not self.counts.get(RESYNC),'No business writes after recovery')
                    if path==MOVE:require(n<MAX_MOVES and not self.counts.get(OPEN),'At most80 moves before menus')
                    elif path==OPEN:require(n<2 and (n==0 or self.counts.get(ACTION)==1 and self.counts.get(CLOSE)==1),'Two ordered opens only')
                    elif path==CHOICE:require(n==0 and body['choice']==2 and self.counts.get(OPEN)==1 and not self.counts.get(ACTION),'One original choice2 only')
                    elif path==CLOSE:require(n<2 and self.counts.get(ACTION)==n+1 and self.counts.get(OPEN)==n+1,'Only terminal menu close')
                    elif path==ACTION:require(n<2 and body['action']==('accept' if n==0 else 'submit') and self.counts.get(OPEN)==n+1 and self.counts.get(CHOICE)==1 and self.counts.get(CLOSE,0)==n,'One accept then one submit only')
                    elif path==RESYNC:require(n==0 and self.counts.get(ACTION)==2 and self.counts.get(CLOSE)==2,'One recovery after terminal menus')
                if 'request_id' in body and path!=CLOSE:
                    require(body['request_id'] not in self.ids,'Never reuse request ID');self.ids.add(body['request_id'])
            self.counts[path]=n+1
        except Exception:self.poisoned=True;raise


def expected_post(path,s,epoch,body,plan=None,choice=None):
    if path==LOGIN:return dict(select_character=True)
    if path==LOGOUT:return {}
    require(s['epoch']==epoch,'Exact current epoch required')
    if path==SELECT:
        c=s['character_selection'];rows=[r for r in c['characters'] if r['slot']==2]
        require(s['phase']=='selecting' and c['epoch']==epoch and len(rows)==1 and rows[0]['name']=='1707120702'
            and rows[0]['type']==0 and rows[0]['level']==10,'Current slot2 selection required')
        return dict(epoch=epoch,selection_id=c['selection_id'],slot=2,name='1707120702')
    require(s['phase']=='online' and s['ready'] is True and s['pending'] is None,'Current ready context required')
    if path==RESYNC:return dict(epoch=epoch)
    if path==MOVE:
        require(plan is not None,'Bounded native plan required')
        return dict(epoch=epoch,actors=[dict(slot=0,generation=s['latest'][0]['generation'],target=plan['target'])])
    if path==CLOSE:
        require(not s['npc_session']['pending'] and s['npc_session']['dialog'],'Current terminal menu required')
        return dict(epoch=epoch,request_id=s['npc_session']['dialog']['request_id'])
    require(type(body.get('request_id')) is str and re.fullmatch(r'[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}',body['request_id']),'Normal UI UUID required')
    n=npc(s,near=True);base=dict(epoch=epoch,request_id=body['request_id'],npc_key=n['key'],expected_resource=251)
    if path==OPEN:
        require(s['world']['quests'] in (QUEST_BEFORE,QUEST_AFTER),'Completed251 open is a forbidden hidden write')
        return base
    if path==CHOICE:
        d=menu(s,2);require(choice==2 and s['world']['quests']==QUEST_BEFORE,'Only current preaccept choice2 allowed')
        return dict(base,revision=d['revision'],choice=2)
    require(path==ACTION and choice in (101,32),'Only original task2 choices allowed');d=menu(s,choice)
    action='accept' if choice==101 else 'submit'
    candidate=dict(epoch=epoch,npc_key=n['key'],expected_resource=251,revision=d['revision'],action=action,
        expected=dict(quests=s['world']['quests'],gold=s['world']['player']['gold'],inventory=s['world']['inventory']))
    require(s['world']['quests']==(QUEST_BEFORE if action=='accept' else QUEST_AFTER)
        and s['quest_action']['candidate']==candidate,'Current full candidate required')
    return dict(candidate,request_id=body['request_id'])


def preflight(a):
    source=hashes();current=head();reference=historical()
    require(re.fullmatch('[0-9a-f]{40}',a.source_commit or '') and a.source_commit==current
        and a.loaded_gateway_commit==current and a.source_digest==digest(source),'Frozen loaded source attestation differs')
    require(a.before_epoch==201 and type(a.gateway_pid) is int and a.gateway_pid>1 and a.exclusive_root_lease,'Exact offline201/PID/root lease required')
    require(sha(Path(a.offline_state).resolve())==a.offline_state_sha256==PINS[OFFLINE],'Latest pinned offline proof required')
    offline(read(Path(a.offline_state).resolve()),201,attempt=200,zones=1,retry=0)
    require(sha(Path(a.root_lease).resolve())==a.root_lease_sha256,'Root lease SHA differs')
    lease=read(Path(a.root_lease).resolve())
    expected=dict(owner='root',status='active',character='1707120702',slot=2,source_commit=current,
        loaded_gateway_commit=current,gateway_pid=a.gateway_pid,before_offline_epoch=201,
        offline_state_sha256=a.offline_state_sha256,account_ref='configured test account (not emitted)')
    require(all(lease.get(k)==v for k,v in expected.items()) and 'T609' in lease.get('purpose','')
        and isinstance(lease.get('expected_end'),str) and bool(lease['expected_end']),'Current exclusive root lease required')
    return source,reference


def relevant_counts(s):
    return {k:v for k,v in s['packet_counts'].items() if
        k.startswith('zone:send:') and k!='zone:send:None' or k in
        ('zone:receive:102','zone:receive:103','zone:receive:104','zone:receive:66','zone:receive:67',
         'zone:receive:117','zone:receive:167','zone:receive:176','zone:receive:177','zone:receive:133')}


class Run:
    def __init__(self,a,source,reference,out):
        self.args,self.source,self.reference,self.out=a,source,reference,out
        self.epoch=self.attempt=a.before_epoch+1;self.retry=0;self.moves=0;self.menus=0;self.updates=0;self.seen_events=set()
        self.budget=Budget();self.armed=None;self.before=None;self.plan=None;self.choice=None
        self.page=None;self.owned=False;self.end=time.monotonic()+600;self.recover_pending=False;self.entry_pending=True
        self.allowed_quests=[QUEST_BEFORE];self.consumption=False;self.consumed=0;self.current_map='017'
        self.report=dict(tool='T609',status='running',actual_game_server=True,real_browser=True,synthetic_events=False,
            source_commit=a.source_commit,source_digest=digest(source),source_sha256=source,
            loaded_gateway_commit_attested=a.loaded_gateway_commit,gateway_pid_attested=a.gateway_pid,
            root_lease_sha256=a.root_lease_sha256,offline_state_sha256=a.offline_state_sha256,
            requests=[],responses=[],reads={},static_sha256={},steps=[],walks=[],events=[],errors=[],screenshots=[],
            ended_offline=False,normal_close_verified=False,root_action_required=False,protected_assets_verified=False,
            pet_packet_local_differences=[],protected_assets_comparison="Across entries only T373 pet96..99 and validated generation/context may differ; same-entry full records and all other assets remain exact.",
            limits=['Only task2 single three-bead accept and missing-leaf rejection, current017 movement and bounded recovery; SQL save verified separately.',
                'No battle, pickups, purchases, other quests, SQL, rule changes or save reset.',
                'Simulation only plans/paces; fresh66 and actual75 establish positions.',
                'One own production resync; new43 cannot fill old receipt ACK.',
                'Root attests loaded source/PID/lease and archives raw non-auth capture separately.'])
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
    def shot(self, name):
        path = self.out/(name+'.png'); self.page.screenshot(path=str(path), full_page=True)
        self.report['screenshots'].append(dict(file=path.name, sha256=sha(path))); self.save()
    def unresolved(self):
        sent={r['body']['request_id'] for r in self.report['requests'] if r['path']==ACTION}
        proven={self.report[k]['request_id'] for k in ('accept_receipt','submit_receipt') if k in self.report}
        return bool(sent-proven)
    def execute(self):
        try:
            from playwright.sync_api import sync_playwright
            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
                    headless=True, timeout=15000, args=['--disable-background-networking'])
                try:
                    self.report['browser'] = dict(name='Google Chrome', version=browser.version)
                    context = browser.new_context(viewport=dict(width=1440, height=1100), service_workers='block'); context.route('**/*', self.guard)
                    context.route_web_socket('**/*', lambda ws: (self.report['errors'].append(dict(source='blocked_websocket')), ws.close()))
                    self.page = context.new_page(); self.page.set_default_timeout(10000); self.page.on('response', self.response)
                    self.page.on('pageerror', lambda e: self.report['errors'].append(dict(source='pageerror', error=safe_error(e))))
                    try: self.normal()
                    except BaseException as e:
                        self.budget.poisoned = True; self.report.update(status='failed', error=safe_error(e),unresolved_result=self.unresolved(),root_action_required=self.unresolved()); self.safe_save()
                        try: self.collect()
                        except Exception: pass
                        try: self.shot('failure')
                        except Exception: pass
                    finally:
                        try: self.cleanup()
                        except Exception as e: self.report.update(cleanup_error=safe_error(e), root_action_required=self.owned or bool(self.report.get('unresolved_result')))
                finally: browser.close()
        except BaseException as e: self.report.update(status='failed', error=safe_error(e), root_action_required=self.owned or bool(self.report.get('unresolved_result')))
        finally:
            if not self.report['ended_offline']: self.report.update(status='failed', root_action_required=self.owned or bool(self.report.get('unresolved_result')))
            self.safe_save()
        return 0 if self.report['status'] == 'passed' else 1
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
    def automatic_submit_cleanup_context(self,s):
        """A failed dispatched submit may trigger production recovery, never a retry permit."""
        if self.recover_pending or not self.budget.poisoned or self.budget.counts.get(LOGOUT):return None
        if s.get('epoch')!=self.epoch+1 or s.get('retry')!=self.retry+1:return None
        requests=[r for r in self.report['requests'] if r['path'] in (ACTION,) and r.get('attempt')==self.attempt]
        before=[r['state'] for r in self.report['steps'] if r['step'] in ('before_accept','before_submit')]
        require(requests and before,'Automatic cleanup lacks dispatched submit context')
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
            character=w['player']['name'],map=w['map'],zones=zones,submit_request_id=requests[-1]['body']['request_id'],
            last_close=deepcopy(s['transport']['last_close']),business_retries_allowed=False)
        self.report['automatic_submit_cleanup']=proof;self.report['root_action_required']=True
        return dict(attempt=s['epoch'],public=s['epoch'],zones=zones,retry=s['retry'])

    def settle_automatic_cleanup(self,s):
        if not self.budget.poisoned or self.recover_pending or self.budget.counts.get(LOGOUT):return s
        requests=[r for r in self.report['requests'] if r['path'] in (ACTION,)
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
        require(not s.get('packet_counts',{}).get('zone:receive:177',0),'B1 route unverified; root action required')
        automatic=self.automatic_submit_cleanup_context(s)
        require(s['mode']=='standalone' and type(s['retry']) is int
            and (automatic is not None or s['retry'] in ({self.retry,self.retry+1} if self.recover_pending else {self.retry})
            and s['epoch'] in ({self.epoch,self.epoch+1} if self.recover_pending or self.budget.counts.get(LOGOUT) else {self.epoch}))
            and (s.get('world') is None or s['world']['player']['name']=='1707120702'
                and s['world']['player']['type']==0 and s['world']['map']=='017'), 'Cleanup withheld: ownership changed')
        if s['phase']=='offline':
            # A consumed logout is never repeated, even if transport/close proof is incomplete.
            require(self.budget.counts.get(LOGOUT)==1 and 'close_identity' in self.report, 'Unattributed offline closure')
            identity=self.report['close_identity']
        else:
            try:
                self.page.wait_for_function('id => (window.t609LastSeen||0)>=id',arg=s['last_event_id'],timeout=3000)
                self.collect()
            except Exception as error:self.report['cleanup_event_capture_error']=safe_error(error)
            attempt=automatic['attempt'] if automatic else self.attempt
            if self.recover_pending and s['epoch']==self.epoch+1:
                previous=next(x['state'] for x in reversed(self.report['steps']) if x['step']=='before_resync')
                require(s['transport']['last_close']==dict(epoch=self.attempt,complete=True,
                    roles=['login','manager']+['zone']*previous['transport']['zone_connections']), 'Recovery ownership lacks prior close')
                attempt=s['epoch']
            zones=s['transport']['zone_connections']
            require(type(zones) is int and 0<=zones<=1 and s['epoch']==attempt, 'Actual connection/public epoch mismatch')
            identity=dict(attempt=attempt,public=s['epoch'],zones=zones,retry=s['retry'])
            self.report['close_identity']=identity; self.snapshot('before_owned_cleanup',s)
            if not self.budget.counts.get(LOGOUT):
                self.before=s; self.armed=LOGOUT
                try:self.page.evaluate('() => worldPreview.live.disconnect()')
                except Exception as e:self.report['cleanup_logout_error']=safe_error(e)
            s=self.wait(lambda v:v['phase']=='offline',cleanup=True)
        self.report['terminal_state']=deepcopy(s); self.safe_save()
        offline(s,identity['public']+1,attempt=identity['attempt'],zones=identity['zones'],retry=identity['retry'])
        self.owned=False; self.report.update(ended_offline=True,root_action_required=bool(self.report.get('unresolved_result'))); self.safe_save()

    def inspect(self,s):
        require(not self.report['errors'] and time.monotonic()<self.end,'Browser error/deadline; cleanup only')
        require(s['mode']=='standalone' and s['epoch']==self.epoch and s['retry']==self.retry and s['phase']=='online'
            and s['ready'] is True and s['connected'] is True and s['pending'] is None,'Exact owned ready context required')
        assets(self.reference,s,self.allowed_quests,self.consumption);collision(s);audit(s,moves=self.moves,menus=self.menus,updates=self.updates,consumed=self.consumed)
        require(s['world']['map']==self.current_map,'Unexpected owned map')
        return s

    def wait(self,predicate,timeout=20,*,cleanup=False):
        end=time.monotonic()+timeout
        while time.monotonic()<end:
            s=self.state()
            if not cleanup:
                require(not self.report['errors'] and time.monotonic()<self.end,'Browser error/deadline while waiting')
                require(not any(s.get('packet_counts',{}).get('zone:receive:'+str(op),0) for op in (176,177)),
                    'Unexpected B0/B1; stop current017 task')
                require(s['retry']<=self.retry+int(self.recover_pending),'Unexpected automatic recovery; cleanup only')
                if s['ready'] and s.get('world'):
                    require(s['epoch'] in ({self.epoch,self.epoch+1} if self.recover_pending else {self.epoch}),
                        'Unexpected entry epoch')
                    new_entry=self.entry_pending and (not self.recover_pending or s['epoch']==self.epoch+1)
                    assets(self.reference,s,self.allowed_quests,self.consumption,cross_entry=new_entry)
                op=s.get('quest_action',{}).get('operation')
                require(not op or op['status'] not in ('conflict','unconfirmed'),'Unknown quest outcome; no retry')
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
                    self.frozen();current=self.state()
                    require(current['mode']=='standalone' and current['retry']==self.retry,'Dispatch ownership/retry changed')
                    if path==LOGIN:offline(current,self.args.before_epoch)
                    elif path==SELECT:require(current['epoch']==self.epoch,'Selection ownership changed')
                    else:
                        assets(self.reference,current,self.allowed_quests,self.consumption)
                        if path==MOVE:
                            require(current['latest']==self.before['latest'] and current['world']['map_collision']==self.before['world']['map_collision'],
                                'Movement proof changed after planning')
                expected=expected_post(path,current,self.epoch,req.post_data_json,self.plan,self.choice)
                self.budget.claim(path,req.post_data_json,expected);self.armed=None
                if path==LOGIN:self.owned=True
                if path==ACTION and req.post_data_json['action']=='accept':self.allowed_quests=[QUEST_BEFORE,QUEST_AFTER];self.consumption=True
                self.report['requests'].append(dict(path=path,body=deepcopy(req.post_data_json),attempt=self.attempt,public_epoch=current['epoch'],dispatch_state=deepcopy(current) if path in (ACTION,RESYNC) else None,dispatch_may_have_executed=True,dispatch_check_atomic=False))
                self.safe_save() if path==LOGOUT else self.save()
            route.continue_()
        except Exception as e:
            self.budget.poisoned=True;self.report['errors'].append(dict(source='guard',method=req.method,path=path,error=safe_error(e)))
            self.safe_save();route.abort()

    def observe(self):
        self.page.evaluate('''() => {window.t609Events=[];window.t609Overflow=false;window.t609LastSeen=0;
          const source=worldPreview.live.source;if(!source)throw Error('SSE missing');
          source.addEventListener('message',m=>{const e=JSON.parse(m.data);window.t609LastSeen=Math.max(t609LastSeen,e.id||0);
          const types=['phase','protocol','entry','wire_update','quests_state','entity','entity_removed','entity_state',
          'combat','attack_requested','attack_stopped','player_growth','player_stats','vitals','skills_state','gold',
          'quest_action','npc_session','growth_operation','drop','drop_removed','pickup','pickup_unconfirmed','inventory_delta','inventory_operation','inventory','pet','pet_snapshot'];
          if(!types.includes(e.type))return;
          if(e.type==='protocol'&&(e.role!=='zone'||[100,101].includes(e.opcode)))return;
          if(t609Events.length>=16384){window.t609Overflow=true;return}
          // These production events contain only public non-auth data; no raw packet or credentials endpoint.
          t609Events.push(structuredClone(e));});}''')

    def collect(self):
        if self.page is None:return
        value=self.page.evaluate(DRAIN_EVENTS)
        require(not value['overflow'] and len(self.report['events'])+len(value['rows'])<32768,'Finite SSE evidence overflow')
        for e in value['rows']:
            token=(e.get('epoch'),e.get('id'))
            if token not in self.seen_events:self.report['events'].append(e);self.seen_events.add(token)
        self.save()

    def entry(self,s,*,initial=False):
        require(self.entry_pending and s['epoch']==self.epoch,'Only expected fresh entry may rebind assets')
        assets(self.reference,s,self.allowed_quests,self.consumption,cross_entry=True)
        collision(s);audit(s,moves=0,menus=0,updates=0)
        m=s['latest'][0];p=s['world']['player']
        require(m['cell']==m['target']==p['cell'] and m.get('position_valid') is True
            and not m.get('position_requires_resync') and 'request_id' not in m,'Fresh66 position required')
        if initial:require(s['world']['map']=='017' and p['cell']==[37,136],
            'Fresh66 must confirm root latest017[37,136]; do not walk guessed old position')
        self.page.wait_for_function('id => (window.t609LastSeen||0)>=id',arg=s['last_event_id'],timeout=3000);self.collect()
        self.report.setdefault('entries',[]).append(entry_events(s,self.report['events']))
        differences=cross_entry_pets(self.reference['pets'],s['world']['pets'])
        self.report['pet_packet_local_differences'].append(dict(epoch=s['epoch'],pets=differences,
            basis='T373 and storage_pet.matches_transfer_record; all PetView fields revalidated'))
        # Keep original inventory as the three-bead consumption reference. Bind
        # complete new pet120B only after actual new66/68/43 evidence, never during economics.
        self.reference['pets']=deepcopy(s['world']['pets']);self.entry_pending=False
        self.inspect(s);self.snapshot('entry_'+str(s['epoch']),s);self.view(s);self.shot('entry-'+str(s['epoch']))

    def pace(self,goal):
        s=self.inspect(self.state());p=navigation(s,goal,pacing=True)
        until=time.monotonic()+p['remaining_ms']/1000+.30
        while time.monotonic()<until:
            self.inspect(self.state());self.page.wait_for_timeout(100)
        return self.inspect(self.state())

    def walk(self,goal):
        require(self.budget.counts.get(MOVE,0)<MAX_MOVES,'80move budget exhausted')
        s=self.pace(goal);self.plan=navigation(s,goal)
        self.before=s;self.armed=MOVE;self.collect()
        result=self.page.evaluate('target => worldPreview.live.move([target])',self.plan['target'])
        row=dict(epoch=s['epoch'],map=s['world']['map'],before=deepcopy(s['latest'][0]),plan=deepcopy(self.plan),response=result)
        self.report['walks'].append(row);self.save()
        require(self.armed is None and type(result) is dict and type(result.get('request_id')) is int
            and result.get('epoch')==s['epoch'],'Unknown move dispatch; no retry')
        self.moves+=1
        after=self.wait(lambda v:v['epoch']==s['epoch'] and v['pending'] is None and v['latest']
            and v['latest'][0].get('request_id')==result['request_id'],timeout=10)
        self.page.wait_for_function("v=>(window.t609Events||[]).some(e=>e.type==='wire_update'&&e.epoch===v.epoch&&e.request_id===v.id)",
            arg=dict(epoch=s['epoch'],id=result['request_id']),timeout=3000)
        self.collect();evidence=[e for e in self.report['events'] if e.get('type')=='wire_update' and e.get('epoch')==s['epoch']
            and e.get('slot')==0 and e.get('request_id')==result['request_id'] and e.get('target')==self.plan['target']]
        require(len(evidence)==1 and evidence[0].get('position_valid') is True and not evidence[0].get('position_requires_resync'),'Actual unique75 required')
        row['actual_wire_update']=evidence[0];row['after']=movement(s,after,self.plan['target'],result)
        self.inspect(after);self.pace(goal);self.save()

    def panel(self,name):
        if self.page.locator('#'+name).is_hidden():self.page.locator('[data-panel-target="'+name+'"]').click()

    def read_menu(self,choice):
        s=self.inspect(self.state());self.choice=choice
        if choice==1:
            n=npc(s,near=True);self.panel('npc-panel');self.page.locator('#npc-list').select_option(n['key'])
            selector='#npc-open';path=OPEN
        else:
            menu(s,choice);selector=f'#npc-options button[data-choice="{choice}"]';path=CHOICE
        old=s['npc_session']['dialog'];revision=old['revision'] if old else 0
        self.click(selector,path,s);self.menus+=1
        after=self.wait(lambda v:v['npc_session']['dialog'] is not None and not v['npc_session']['pending']
            and v['npc_session']['dialog']['revision']>revision)
        self.inspect(after);self.collect();self.snapshot('menu_'+str(choice)+'_'+str(self.budget.counts.get(OPEN)),after)
        return after

    def preview(self,choice,*,cancel=False):
        s=self.inspect(self.state());menu(s,choice);self.choice=choice;count=len(self.report['requests'])
        self.panel('npc-panel');self.page.locator(f'#npc-options button[data-choice="{choice}"]').click()
        self.page.wait_for_function('() => !!window.questActionUI?.draft && !document.getElementById("quest-action-preview").hidden')
        require(len(self.report['requests'])==count,'Preview must send zero POST');self.shot('preview-'+str(choice)+('-cancel' if cancel else '-confirm'))
        if cancel:
            self.page.locator('#quest-action-cancel').click();self.page.wait_for_function('() => !questActionUI.draft')
            after=self.inspect(self.state());require(len(self.report['requests'])==count and after['quest_action']==s['quest_action']
                and after['world']['quests']==s['world']['quests'] and relevant_counts(after)==relevant_counts(s),'Cancel must leave exact state and send zero POST')
            self.report['cancel_zero_POST']=True;self.report.setdefault('cancelled_choices',[]).append(choice);self.snapshot('cancelled_preview_'+str(choice),after)

    def act(self,choice):
        require(choice in (101,32),'Only task2 acceptance or missing-leaf submission')
        s=self.inspect(self.state());menu(s,choice);self.choice=choice;action='accept' if choice==101 else 'submit'
        self.snapshot('before_'+action,s);self.click('#quest-action-confirm',ACTION,s);self.menus+=1
        expected=next(x['body'] for x in reversed(self.report['requests']) if x['path']==ACTION)
        after=self.wait(lambda v:(v.get('quest_action',{}).get('operation') or {}).get('request_id')==expected['request_id']
            and v['quest_action']['operation']['status']!='pending')
        op=receipt(after,expected)
        self.updates=1;self.consumed=3;self.consumption='complete';self.allowed_quests=[QUEST_AFTER];self.inspect(after)
        self.page.wait_for_function('id => (window.t609LastSeen||0)>=id',arg=after['last_event_id'],timeout=3000);self.collect()
        action_events(s,after,op,self.report['events'])
        self.report[action+'_receipt']=op
        self.report[action]=dict(before=deepcopy(s),after=deepcopy(after),body=deepcopy(expected),receipt=deepcopy(op))
        self.snapshot(action+'_terminal',after);self.shot(action+'-terminal')
        self.panel('npc-panel');self.click('#npc-close',CLOSE,after)
        self.inspect(self.wait(lambda v:not v['npc_session']['dialog'] and not v['npc_session']['pending']))

    def refresh(self):
        before=self.inspect(self.state());self.collect();count=len(self.report['requests']);self.snapshot('before_refresh',before)
        self.page.reload(wait_until='domcontentloaded');self.page.wait_for_function('() => window.worldPreview?.live.ready',timeout=20000)
        after=self.inspect(self.state());self.observe();self.view(after)
        require(len(self.report['requests'])==count and before['world']['inventory']==after['world']['inventory'] and before['transport']==after['transport']
            and relevant_counts(before)==relevant_counts(after) and before['quest_action']==after['quest_action']
            and before['world']['map_collision']['entry_generation']==after['world']['map_collision']['entry_generation'],
            'Same-session hardrefresh must retain exact receipt/entry and send zero POST')
        self.panel('quest-panel');self.page.wait_for_function('() => document.getElementById("quest-action-status").textContent.includes("繁殖之树") && document.getElementById("quest-action-status").textContent.includes("进行中")')
        self.report['same_session_refresh_zero_POST']=True;self.snapshot('after_refresh',after);self.shot('quest-refreshed')

    def recover(self):
        before=self.inspect(self.state());self.snapshot('before_resync',before);self.collect()
        prior=deepcopy(before['quest_action']['operation']);previous_close=dict(epoch=self.attempt,complete=True,roles=['login','manager','zone'])
        self.before=before;self.armed=RESYNC;self.recover_pending=True;self.entry_pending=True
        result=self.page.evaluate('epoch => worldPreview.live.post("/api/resync",{epoch})',self.epoch)
        require(self.armed is None and result==dict(resyncing=True,epoch=self.epoch),'Unknown own resync outcome')
        s=self.wait(lambda v:v['epoch']==self.epoch+1 and v['ready'],timeout=55)
        require(s['retry']==self.retry+1 and s['transport']['last_close']==previous_close
            and s['world']['map_collision']['entry_generation']>before['world']['map_collision']['entry_generation'],
            'One owned close and fresh entry required')
        prior_receipt(prior,s)
        allowed=navigation(before,npc(before)['cell'],pacing=True)['reported_path']
        require(s['world']['player']['cell'] in allowed,'Fresh saved position must lie on actual reported native segment')
        self.epoch=self.attempt=s['epoch'];self.retry=s['retry'];self.moves=self.menus=self.updates=self.consumed=0;self.recover_pending=False
        self.entry(s)
        s=self.wait(lambda v:any(e.get('kind')==5 and e.get('resource')==251 for e in v['world']['entities'].values()),timeout=10)
        self.inspect(s);npc(s,near=True);self.panel('quest-panel')
        self.page.wait_for_function('() => questActionUI.previousOperation?.prior_session===true && document.getElementById("quest-action-status").textContent.includes("繁殖之树") && document.getElementById("quest-action-status").textContent.includes("进行中")')
        self.report['recovery']=dict(prior_connection_close=previous_close,old_attempt=previous_close['epoch'],new_attempt=self.attempt,public_epoch=self.epoch,
            new_entry_cell=s['world']['player']['cell'],new43_preserves_task=True,prior_receipt_unchanged=True,no_old_POST_replay=True)
        self.snapshot('after_owned_recovery',s);self.shot('quest-recovered')

    def approach_npc(self):
        # Original NPC position is a navigation goal only. Require actual current
        # server entity before any dialog; distant NPCs are not globally visible.
        for _ in range(MAX_MOVES-self.budget.counts.get(MOVE,0)):
            current=self.inspect(self.state())
            rows=[e for e in current['world']['entities'].values() if e.get('kind')==5 and e.get('resource')==251]
            if rows:
                target=npc(current)['cell']
                try:npc(current,near=True)
                except AssertionError:pass
                else:return
            else:target=[125,87]
            self.walk(target)
        raise AssertionError('No current nearby251 within finite move budget')

    def normal(self):
        self.page.goto(ORIGIN+'/',wait_until='domcontentloaded')
        self.page.wait_for_function('() => !!window.worldPreview && !!window.gameplay && !!window.characterSelectionUI && !!window.questActionUI')
        s=self.state();offline(s,self.args.before_epoch);self.snapshot('fresh_gateway',s)
        self.click('#character-login',LOGIN,s);s=self.wait(lambda v:v['phase']=='selecting',timeout=45)
        expected_post(SELECT,s,self.epoch,{});self.snapshot('actual_roster',s)
        self.page.wait_for_function('() => !!worldPreview.live.source');self.observe()
        self.page.locator('#character-selection input[type="radio"][value="2"]').check()
        self.click('#character-selection button:has-text("进入游戏")',SELECT,s)
        s=self.wait(lambda v:v['ready'],timeout=45);self.entry(s,initial=True)
        self.approach_npc()
        self.report['npc']=deepcopy(npc(self.state(),near=True));self.snapshot('near_current251',self.state())
        menu(self.read_menu(1),2);menu(self.read_menu(2),101)
        self.preview(101,cancel=True);self.preview(101);self.act(101)
        current=self.read_menu(1);d=menu(current,32)
        require([o['id'] for o in d['options']]==[32],'Only actual current32 is in this finite route; do not invent33')
        self.preview(32,cancel=True);self.preview(32);self.act(32)
        self.refresh();self.recover()
        before=self.inspect(self.state());self.collect();self.snapshot('before_normal_close',before)
        identity=dict(attempt=self.attempt,public=self.epoch,zones=1,retry=self.retry);self.report['close_identity']=identity
        self.click('#live-disconnect',LOGOUT,before);final=self.wait(lambda v:v['phase']=='offline',cleanup=True)
        offline(final,self.epoch+1,attempt=self.attempt,zones=1,retry=self.retry)
        self.owned=False;self.report.update(ended_offline=True,normal_close_verified=True,terminal_state=final)
        require(self.budget.counts=={LOGIN:1,SELECT:1,MOVE:len(self.report['walks']),OPEN:2,CHOICE:1,ACTION:2,CLOSE:2,RESYNC:1,LOGOUT:1}
            and 1<=len(self.report['walks'])<=MAX_MOVES and not self.report['errors'] and not self.budget.poisoned,
            'Exact bounded successful request sequence required')
        self.frozen();self.report.update(status='passed',source_hashes_stable=True,protected_assets_unchanged=True,
            quest2_accepted=True,missing_leaf_rejected=True,post_accept_reentry_verified=True,protected_assets_verified=True,selected_sql_save_verified=False)



def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for n in ('print-source-digest','preflight-only','execute-quest2-017-live','exclusive-root-lease'):p.add_argument('--'+n,action='store_true')
    for n in ('source-commit','source-digest','loaded-gateway-commit','offline-state','offline-state-sha256','root-lease','root-lease-sha256','output'):p.add_argument('--'+n)
    p.add_argument('--before-epoch',type=int,default=201);p.add_argument('--gateway-pid',type=int);a=p.parse_args(argv)
    if a.print_source_digest:print(digest(hashes()));return 0
    require(all(getattr(a,n.replace('-','_')) is not None for n in ('source-commit','source-digest','loaded-gateway-commit','offline-state','offline-state-sha256','root-lease','root-lease-sha256','gateway-pid')),'Complete root attestations required')
    source,reference=preflight(a)
    if a.preflight_only:print(json.dumps(dict(status='offline_preflight_passed',source_digest=digest(source),before_epoch=201)));return 0
    require(a.execute_quest2_017_live and a.output,'Explicit execution and fresh output required')
    out=(ROOT/a.output).resolve();require(out.is_relative_to((ROOT/'var').resolve()) and out!=(ROOT/'var').resolve() and out.relative_to((ROOT/'var').resolve()).parts[0].startswith('t609-') and not out.exists(),'Fresh var output required')
    out.mkdir(parents=True,exist_ok=False);run=Run(a,source,reference,out);run.save();result=run.execute()
    print(json.dumps({k:run.report.get(k) for k in ('status','ended_offline','root_action_required','error')}));return result


if __name__=='__main__':raise SystemExit(main())
