"""T613 root-only one natural leaf battle/collection run on actual023.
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
from storage_pet import matches_transfer_record
from pet_view import PetView

ORIGIN='http://127.0.0.1:18800'
LOGIN,SELECT,MOVE,ATTACK,STOP,PICKUP,RESYNC,LOGOUT=('/api/'+p for p in
    ('login','characters/select','move','attack','stop','pickup','resync','logout'))
POSTS={LOGIN,SELECT,MOVE,ATTACK,STOP,PICKUP,RESYNC,LOGOUT}
DRAIN_EVENTS = '() => {const rows=window.t613Events||[];window.t613Events=[];return {rows,overflow:!!window.t613Overflow}}'
MAX_MOVES=40
FIELDS=('map','player','inventory','pets','skills','skill_points','quests',
    'pets_snapshot_complete','skills_snapshot_complete','quests_snapshot_complete')
PROFILE='registered-map-regions-static-label-v1'
GATES={'023':None}
BEADS=(357,)
BEAD_RESOURCES={357:197}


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
    paths |= {ROOT/p for p in ('web/index.html','gateway/cipher-table.json','tools/map-registered-regions.json',
        'tests/browser/test_natural_leaf_live.py','tests/unit/test_natural_leaf_live_driver.py','docs/tasks/T613-natural-leaf-live.md')}
    if (ROOT/'assets-manifest.json').is_file():paths.add(ROOT/'assets-manifest.json')
    return {p.relative_to(ROOT).as_posix():sha(p) for p in sorted(paths)}


def relevant_counts(s):
    return {k:v for k,v in s['packet_counts'].items() if k.startswith('zone:')}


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
            for field in ('generation','origin','record_hex','raw_hash'):row.pop(field)
        require(digest(left)==digest(right),'Cross-entry PetView functional fields changed')
        if a['record_hex']!=b['record_hex']:
            aa=bytes.fromhex(a['record_hex']);bb=bytes.fromhex(b['record_hex'])
            differences[key]=dict(offsets=[i for i in range(120) if aa[i]!=bb[i]],
                before=aa[96:100].hex(),after=bb[96:100].hex(),
                before_raw_hash=a['raw_hash'],after_raw_hash=b['raw_hash'])
    return differences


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
    check_drop(result);require(result['item'] in BEADS,'Only ordinary natural357 allowed')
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
        and s['latest'][0]['slot']==0 and w['quests']=={'1':2,'2':1},'Complete selected-player snapshots required')
    attacks=set();damaged=set();deaths=set();verified_deaths=set()
    for e in current_events(s,events):
        kind=e['type'];p=a['player']
        if kind=='attack_requested' and e.get('actor')==3:attacks.add(e.get('target'))
        if kind=='combat' and e.get('source')=='3:'+str(w['player']['entity_id']) and e.get('damage',0)>0 and e.get('target') in attacks:damaged.add(e['target'])
        if kind=='entity_state' and e.get('status')==1 and e.get('key') in damaged:
            deaths.add(e['key']);verified_deaths.add(e['key'])
        if kind in ('player_growth','player_stats') and e.get('actor_kind')==3:
            if kind=='player_growth':require(verified_deaths,'Natural B6/B8 requires preceding own damage/death chain')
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
            if e['skill_points']!=a['skill_points']:
                require(verified_deaths and p['level']>reference['player']['level'],
                    'Natural SP change requires actual preceding own kill and B8 level gain')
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
                        if path in (MOVE,STOP):require(self.counts.get(MOVE,0)+self.counts.get(STOP,0)<MAX_MOVES,'40 moves including stop limit')
                        if path==ATTACK:
                            require(n==0 and not self.counts.get(RESYNC) and token is not None,'One target before recovery only')
                            self.targets.add(token)
                        if path==PICKUP:
                            require(n==0 and self.counts.get(RESYNC)==1 and token is not None,'One attributed leaf after recovery only')
                            self.drops.add(token)
                        if path==RESYNC:require(n==0,'At most one recovery')
                if 'request_id' in body:
                    require(re.fullmatch(r'[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}',body['request_id'])
                        and body['request_id'] not in self.ids,'Unique UI UUID required');self.ids.add(body['request_id'])
            self.counts[path]=n+1
        except Exception:self.poisoned=True;raise


def expected_post(path,s,epoch,body,plan=None,enemy=None,drop=None):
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
    require(healthy(s),'Half-health threshold: stop and exit only')
    if path==MOVE:
        require(plan is not None,'Bounded native plan required')
        return dict(epoch=epoch,actors=[dict(slot=0,generation=s['latest'][0]['generation'],target=plan['target'])])
    if path==ATTACK:
        require(enemy is not None and enemy['epoch']==epoch,'Original attack binding required')
        target(s,enemy['entity']['key'],(),enemy)  # Revalidate original generation; never replace intent.
        return dict(epoch=epoch,target=enemy['entity']['key'],expected_target=dict(resource=enemy['entity']['resource'],entry_generation=enemy['entry_generation']),actor=3)
    require(path==PICKUP and drop==drop_expected(s,drop['id']) and not s['world']['combat']['target']
        and not s['world']['pickup_pending'],'Exact current peaceful357 required')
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


def recovered_assets(before,after,pocket):
    old={k:deepcopy(before['world'][k]) for k in FIELDS}
    unexposed={k:old['player'].pop(k) for k in ('experience','base_experience','next_experience')
        if k in old['player'] and k not in after['world']['player']}
    if old['player'].get('status')==0 and 'status' not in after['world']['player'] and after['world']['player']['hp']>0:
        unexposed['status']=old['player'].pop('status')
    cross_entry_pets(old['pets'],after['world']['pets'])
    old['pets']=deepcopy(after['world']['pets'])
    assets(old,after,pocket=pocket)
    return old,unexposed


def classify(pickups,recovery,reason):
    return 'passed' if pickups and recovery and reason is None else 'partial'


class Partial(Exception):pass


class Run:
    def __init__(self,a,source,reference,out):
        self.args,self.source,self.reference,self.out=a,source,reference,out
        self.epoch=self.attempt=a.before_epoch+1;self.retry=0
        self.budget=Budget();self.armed=None;self.before=None;self.plan=None;self.enemy=None;self.drop=None
        self.page=None;self.owned=False;self.end=time.monotonic()+570  # Reserve30s within600s for owned close.
        self.cross_pending=False;self.recover_pending=False;self.economic_pending=False;self.attack_deadline=None
        self.pocket=deepcopy(reference['inventory']['pocket']);self.seen_events=set()
        self.report=dict(input_bindings={name:dict(sha256=getattr(a,name+'_sha256')) for name in input_names(a)},
            route_source_commit=a.route_source_commit,partial_source_commit=getattr(a,'partial_source_commit',None),tool='T613',status='running',actual_game_server=True,real_browser=True,synthetic_events=False,
            source_commit=a.source_commit,source_digest=digest(source),source_sha256=source,
            loaded_gateway_commit_attested=a.loaded_gateway_commit,gateway_pid_attested=a.gateway_pid,
            root_lease_sha256=a.root_lease_sha256,offline_state_sha256=a.offline_state_sha256,
            requests=[],responses=[],reads={},static_sha256={},steps=[],walks=[],events=[],errors=[],screenshots=[],
            fights=[],pickups=[],ended_offline=False,normal_close_verified=False,root_action_required=False,
            full_quest_loop=False,raw_packet_review_required=True,
            limits=['At most 40 movement packets including stop, one attack, 20 seconds, 600 seconds total.',
                'Before attack: at most 3 actual candidates and 24 navigation segments; lost identity is navigation-only.',
                'Only current resource197 and attributed natural357; partial is not collection success.',
                'One resync only; recovered selection is new; no replay or fresh68 repair of old receipt.',
                'At most one extra manager0-to-manager1 authentication attempt across initial login and owned resync; exact closes required.',
                'Root alone archives non-auth raw packets and independently checks B6/B8/46/BE and saved state.'])
    def save(self):
        self.report['budget'] = dict(counts=self.budget.counts, poisoned=self.budget.poisoned)
        (self.out/'report.json').write_text(json.dumps(self.report, ensure_ascii=False, indent=2)+'\n')

    def safe_save(self):
        try: self.save()
        except Exception as e: self.report['persistence_error'] = safe_error(e)

    def frozen(self):
        require(head() == self.args.source_commit and hashes() == self.source, 'Frozen source changed')
        for name in input_names(self.args):
            require(sha(Path(getattr(self.args,name)).resolve())==getattr(self.args,name+'_sha256'),'Frozen T612 input changed')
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
        requests=[r for r in self.report['requests'] if r['path'] in (PICKUP,) and r.get('attempt')==self.attempt]
        before=[r['state'] for r in self.report['steps'] if r['step'].startswith('before_pickup_')]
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
        requests=[r for r in self.report['requests'] if r['path'] in (PICKUP,)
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
        automatic=self.authentication_cleanup_context(s) or self.automatic_pickup_cleanup_context(s)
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
                self.page.wait_for_function('id => (window.t613LastSeen||0)>=id',arg=s['last_event_id'],timeout=3000)
                self.collect()
            except Exception as error:self.report['cleanup_event_capture_error']=safe_error(error)
            attempt=automatic['attempt'] if automatic else self.attempt
            if automatic is None and self.recover_pending and s['epoch']==self.epoch+1:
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
        self.page.wait_for_function('id => (window.t613LastSeen||0)>=id',arg=s['last_event_id'],timeout=3000)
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
            'zone:send:114':0,'zone:send:122':0,'zone:send:129':0}
        for r in self.report['requests']:
            if r.get('attempt')!=self.attempt:continue
            k={MOVE:'zone:send:114',STOP:'zone:send:114',ATTACK:'zone:send:122',PICKUP:'zone:send:129'}.get(r['path'])
            if k:allowed[k]+=1
        for k,v in s['packet_counts'].items():
            if k.startswith('zone:send:') and k!='zone:send:None' and v:
                require(k in allowed and v==allowed[k],'Unexpected actual Zone action/count')
        require(not s['packet_counts'].get('zone:receive:176',0) and not s['packet_counts'].get('zone:receive:177',0),'No B0/B1 permitted in T613')
        require(s['transport']['zone_connections']==1 and not s['transport']['handoffs'],'Only the current023 single-zone topology allowed')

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

    def wait_auth(self,*,start_epoch,start_retry,goal,origin_close=None,timeout=55):
        end=min(self.end,time.monotonic()+timeout);closes={};snapshots=[]
        boundary=dict(start_epoch=start_epoch,start_retry=start_retry,goal=goal,origin_close=deepcopy(origin_close),
            snapshots=snapshots,actual_closes=closes,accepted=False)
        self.report.setdefault('authentication_boundaries',[]).append(boundary);self.save()
        while time.monotonic()<end:
            s=self.state()
            self.page.wait_for_function('id => (window.t613LastSeen||0)>=id',arg=s['last_event_id'],timeout=3000)
            self.collect()
            snap={k:deepcopy(s[k]) for k in ('epoch','retry','phase','ready','connected','last_event_id','transport','packet_counts')}
            if not snapshots or snap!=snapshots[-1]:snapshots.append(snap)
            require(not self.report['errors'],'Browser error during bounded authentication')
            proof=auth_progress(s,self.report['events'],closes,start_epoch=start_epoch,start_retry=start_retry,
                origin_close=origin_close,extra_available=not self.report.get('extra_manager_retry_used',False),goal=goal)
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
                    self.frozen()
                    current=self.state()  # Last public observation before dispatch, deliberately not atomic with server processing.
                    require(current['mode']=='standalone' and current['retry']==self.retry,'Dispatch ownership/retry changed')
                    if path==LOGIN:offline(current,self.args.before_epoch)
                    if path==MOVE:
                        require(current['latest']==self.before['latest'] and current['world']['map_collision']==self.before['world']['map_collision'],
                            'Movement proof changed after planning')
                    if path==ATTACK:
                        binding=target(current,self.enemy['entity']['key'],(),self.enemy)
                        attack_paths(current,binding['entity']['cell'])
                        require(self.attack_deadline is not None and time.monotonic()<self.attack_deadline,'Attack budget already expired')
                expected=expected_post(path,current,self.epoch,req.post_data_json,self.plan,self.enemy,self.drop)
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
        self.page.evaluate('''() => {window.t613Events=[];window.t613Overflow=false;window.t613LastSeen=0;
          const source=new EventSource('/api/events');window.t613Observer=source;window.t613ObserverOpen=false;
          source.addEventListener('open',()=>{window.t613ObserverOpen=true});
          source.addEventListener('message',m=>{const e=JSON.parse(m.data);window.t613LastSeen=Math.max(t613LastSeen,e.id||0);
          const types=['phase','login_status','protocol','entry','wire_update','quests_state','entity','entity_removed','entity_state',
          'combat','attack_requested','attack_stopped','player_growth','player_stats','vitals','skills_state','gold',
          'drop','drop_removed','pickup','pickup_unconfirmed','inventory_delta','inventory_operation','inventory','pet','pet_snapshot'];
          if(!types.includes(e.type))return;
          if(t613Events.length>=16384){window.t613Overflow=true;return}
          // These production events contain only public non-auth data; no raw packet or credentials endpoint.
          t613Events.push(structuredClone(e));});}''')
        self.page.wait_for_function('() => window.t613ObserverOpen===true',timeout=10000)

    def collect(self):
        if self.page is None:return
        value=self.page.evaluate(DRAIN_EVENTS)
        require(not value['overflow'] and len(self.report['events'])+len(value['rows'])<32768,'Finite SSE evidence overflow')
        for e in value['rows']:
            token=(e.get('epoch'),e.get('id'))
            if token not in self.seen_events:self.report['events'].append(e);self.seen_events.add(token)
        self.save()

    def entry(self,s,*,initial=False):
        if initial:
            differences=cross_entry_pets(self.reference['pets'],s['world']['pets'])
            self.report['initial_pet_entry_differences']=differences
            self.reference['pets']=deepcopy(s['world']['pets'])
        self.inspect(s);m=s['latest'][0];p=s['world']['player']
        require(m['cell']==m['target']==p['cell'] and m.get('position_valid') is True
            and not m.get('position_requires_resync') and 'request_id' not in m,'Fresh66 position required')
        if initial:
            for opcode in (102,104,67):require(s['packet_counts'].get('zone:receive:'+str(opcode))==1,'Fresh initial66/68/43 required')
            require(p['cell'] in self.args.saved_cells,'Fresh66 must lie on verified T612 final reported native path')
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
        require(gate is None,'T613 never allows gates')
        if self.budget.counts.get(MOVE,0)+self.budget.counts.get(STOP,0)>=36:raise Partial('movement_budget_reserved_for_stop')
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
        self.page.wait_for_function("v=>(window.t613Events||[]).some(e=>e.type==='wire_update'&&e.epoch===v.epoch&&e.request_id===v.id)",
            arg=dict(epoch=s['epoch'],id=result['request_id']),timeout=3000)
        self.collect();evidence=[e for e in self.report['events'] if e.get('type')=='wire_update' and e.get('epoch')==s['epoch']
            and e.get('slot')==0 and e.get('request_id')==result['request_id'] and e.get('target')==self.plan['target']]
        require(len(evidence)==1 and evidence[0].get('position_valid') is True and not evidence[0].get('position_requires_resync'),'Actual unique75 required')
        row['actual_wire_update']=evidence[0]
        if after['epoch']==s['epoch']:
            row['after']=movement(s,after,self.plan['target'],result);self.inspect(after)
            after=self.pace(goal,gate)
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
                result.append(item)
            except AssertionError:continue
        return sorted(result,key=lambda v:sum(abs(v['entity']['cell'][i]-s['latest'][0]['target'][i]) for i in (0,1)))

    def approach_enemy(self,binding=None):
        """Before the sole attack only: bounded current candidates and navigation.
        A lost entity supplies a last observed navigation cell, never an attack
        identity. Every return value has just passed current-generation checks.
        """
        require(not self.budget.counts.get(ATTACK) and not self.report['fights'],
            'Precombat search cannot replace a dispatched attack target')
        search=dict(candidate_limit=3,segment_limit=24,candidates=[],lost=[],navigation=[],segments=0)
        self.report['precombat_search']=search;seen=set();last_goal=None;goals=None;goal_index=0
        if binding is not None:
            binding=deepcopy(binding);seen.add((binding['epoch'],binding['entity']['key'],binding['entry_generation']))
            search['candidates'].append(deepcopy(binding));last_goal=deepcopy(binding['entity']['cell'])
        while True:
            s=self.inspect(self.state())
            if not healthy(s):raise Partial('half_health_or_death')
            current=None
            if binding is not None:
                try:current=target(s,binding['entity']['key'],(),binding)
                except AssertionError:
                    search['lost'].append(dict(binding=deepcopy(binding),last_actual_cell=deepcopy(last_goal),
                        observed_epoch=s['epoch'],last_event_id=s['last_event_id'],navigation_only=True))
                    binding=None;self.save()
            if binding is None:
                candidates=[v for v in self.candidates(s) if (v['epoch'],v['entity']['key'],v['entry_generation']) not in seen]
                if candidates:
                    if len(seen)>=3:raise Partial('three_precombat_candidates_exhausted')
                    current=binding=candidates[0]
                    seen.add((binding['epoch'],binding['entity']['key'],binding['entry_generation']))
                    search['candidates'].append(deepcopy(binding));self.save()
                elif len(seen)>=3:raise Partial('three_precombat_candidates_exhausted')
            if current is not None:
                last_goal=deepcopy(current['entity']['cell'])
                if max(abs(last_goal[i]-s['latest'][0]['target'][i]) for i in (0,1))<=12:
                    try:attack_paths(s,last_goal)
                    except (AssertionError,subprocess.SubprocessError) as error:
                        self.report.setdefault('approach_obstacles',[]).append(dict(epoch=s['epoch'],
                            target=deepcopy(current),motion=deepcopy(s['latest'][0]),error=safe_error(error)))
                        self.save()
                    else:
                        search['selected_current_target']=deepcopy(current);self.save();return current
            goal=deepcopy(last_goal);basis='current197_cell' if current is not None else 'last_observed197_cell_navigation_only'
            if goal is not None and current is None and max(abs(goal[i]-s['latest'][0]['target'][i]) for i in (0,1))<=1:
                goal=last_goal=None
            if goal is None:
                if goals is None:
                    goals=layer4_goals(s);self.report['search_goals_from_actual_layer4']=deepcopy(goals)
                while goal_index<len(goals) and max(abs(goals[goal_index][i]-s['latest'][0]['target'][i]) for i in (0,1))<=1:
                    goal_index+=1
                if goal_index>=len(goals):raise Partial('no_current197_in_finite_search')
                goal=goals[goal_index];basis='actual_layer4_navigation_only'
            if search['segments']>=24:raise Partial('precombat_search_exceeded_twentyfour_segments')
            search['navigation'].append(dict(goal=deepcopy(goal),basis=basis,epoch=s['epoch'],
                last_event_id=s['last_event_id'],segment=search['segments']+1));self.save()
            self.walk(goal);search['segments']+=1;self.save()

    def fight(self,enemy):
        s=self.inspect(self.state())
        if not healthy(s):raise Partial('half_health_or_death')
        self.enemy=target(s,enemy['entity']['key'],self.report['events'],enemy)
        # Current native attack approach is bounded and cannot cross another gate.
        proof=attack_paths(s,self.enemy['entity']['cell'])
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
                row['own_hits']=hits;row['kill_verified']=any(e.get('damage',0)>0 for e in hits) and any(
                    e['type']=='entity_state' and e.get('key')==self.enemy['entity']['key'] and e.get('status')==1
                    and e['id']>s['last_event_id'] for e in current_events(after,self.report['events']))
                reason='observed_kill' if row['kill_verified'] else 'death_without_own_damage';break
            self.page.wait_for_timeout(100)
        row.update(after=deepcopy(after),reason=reason);self.stop();self.enemy=None;self.shot('combat-'+str(len(self.report['fights'])))
        if reason!='observed_kill':raise Partial(reason)

    def recover(self,*,via_drop=None):
        before=self.inspect(self.state());self.snapshot('before_resync',before);self.collect()
        prior=deepcopy(before['world'].get('inventory_operation'))
        require(prior is None and not self.budget.counts.get(PICKUP),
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
        s,auth=self.wait_auth(start_epoch=self.epoch+1,start_retry=self.retry+1,goal='online',origin_close=previous_close)
        require(s['retry']==self.retry+1+int(auth['extra_used'])
            and s['world']['map']==before['world']['map'] and s['world']['map_collision']['entry_generation']>before['world']['map_collision']['entry_generation'],
            'One owned close and fresh current-map entry required')
        # No uncertain receipt is allowed into this normal recovery; new68 proves state only.
        prior_receipt(None,s)
        old_growth=before.get('growth_operation')
        if old_growth and not old_growth.get('prior_session'):
            require(old_growth['status']=='confirmed' and s.get('growth_operation')==dict(old_growth,prior_session=True)
                and s.get('growth_operations')==[], 'Recovery must retain exact prior growth without new current receipt')
        pet_differences=cross_entry_pets(before['world']['pets'],s['world']['pets'])
        old,unexposed=recovered_assets(before,s,self.pocket)
        for opcode in (102,104,67):require(s['packet_counts'].get('zone:receive:'+str(opcode))==1,'Fresh66/68/43 required')
        require([r['path'] for r in self.report['requests'][requests:]]==[RESYNC], 'Recovery must send no old move/attack/pickup')
        self.reference=old;self.epoch=self.attempt=s['epoch'];self.retry=s['retry'];self.recover_pending=False
        self.entry(s)
        require(self.page.evaluate('() => gameplay.selectedDrop===null'),'Recovery must clear old drop selection')
        self.report['recovery']=dict(prior_connection_close=previous_close,public_epoch=self.epoch,authentication=auth,
            fresh66_68_43=True,quest2_in_progress=True,no_old_POST_replay=True,
            before_pickups=len(self.report['pickups']),trigger='normal_pickup_UI_zero81' if via_drop else 'explicit_production_resync',
            proves_post_pickup_save=False,pet_entry_differences=pet_differences,unexposed_growth_fields=unexposed,experience_save_verified=False)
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
        self.page.wait_for_function('id => (window.t613LastSeen||0)>=id',arg=after['last_event_id'],timeout=3000)
        self.collect();op=receipt(s,after,body,self.report['events']);self.economic_pending=False
        self.pocket=deepcopy(after['world']['inventory']['pocket']);self.inspect(after)
        self.report['pickups'].append(dict(before=deepcopy(s),after=deepcopy(after),body=body,receipt=op))
        self.snapshot('pickup_confirmed_'+str(len(self.report['pickups'])),after);self.shot('pickup-'+str(len(self.report['pickups'])))
        self.drop=None

    def available_drops(self,s):
        rows=[]
        for value in self.report.get('attributed_drops',[]):
            try:current=drop_expected(s,value['drop']['id'])
            except (AssertionError,ValueError):continue
            original=value['drop'];fields=('id','kind','item','count','cell')
            later=[e for e in self.report['events'] if e.get('epoch')==value['epoch'] and e.get('id',0)>value['source_event_id']]
            require(not any(e['type']=='drop_removed' and e.get('drop_id',e.get('id'))==original['id']
                or e['type']=='pickup' and e.get('drop_id')==original['id']
                or e['type']=='drop' and e['drop']['id']==original['id'] for e in later),'Attributed leaf disappeared or was reused')
            if all(current[k]==original[k] for k in fields) and (s['epoch'],current['id'],current['generation']) not in self.budget.drops:
                if s['epoch']==value['epoch']:require(current==original,'Attributed drop was reused')
                else:
                    replay=[e for e in current_events(s,self.report['events']) if e['type']=='drop' and e['drop']['id']==original['id']]
                    require(len(replay)==1 and all(replay[0]['drop'].get(k)==v for k,v in current.items()),
                        'Recovery needs one actual current70 with the selected new generation')
                    require(not any(e['type'] in ('drop_removed','pickup') and e.get('drop_id')==original['id']
                        for e in current_events(s,self.report['events'])),'Recovered leaf disappeared or was reused')
                rows.append(current)
        return rows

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

    def normal(self):
        self.page.goto(ORIGIN+'/',wait_until='domcontentloaded')
        self.page.wait_for_function('() => !!window.worldPreview && !!window.gameplay && !!window.characterSelectionUI')
        s=self.state();offline(s,self.args.before_epoch);self.snapshot('fresh_gateway',s)
        self.observe()  # Passive production SSE must exist before any login/selection.
        self.click('#character-login',LOGIN,s)
        s,auth=self.wait_auth(start_epoch=self.epoch,start_retry=self.retry,goal='selecting',timeout=45)
        self.epoch=self.attempt=s['epoch'];self.retry=s['retry']
        expected_post(SELECT,s,self.epoch,{});self.snapshot('actual_roster',s)
        self.page.wait_for_function('() => !!worldPreview.live.source')
        self.page.locator('#character-selection input[type="radio"][value="2"]').check()
        self.click('#character-selection button:has-text("进入游戏")',SELECT,s)
        s=self.wait(lambda v:v['ready'],timeout=45);self.entry(s,initial=True)
        reason=None
        try:
            chosen=self.approach_enemy()
            self.fight(chosen)
            # Bounded receive-only tail captures natural70/B6/BE following death;
            # this does not request another fight or wait for random success.
            until=min(self.end,time.monotonic()+0.75)
            while time.monotonic()<until:
                self.inspect(self.state());self.page.wait_for_timeout(100)
            s=self.inspect(self.state());self.report['fights'][0]['after']=deepcopy(s)
            try:self.report['attributed_drops']=attributed_drops(self.report['fights'][0],self.report['events'])
            except AssertionError as e:
                self.report['drop_attribution_rejected']=safe_error(e);raise Partial('ambiguous_natural_drop_source')
            self.save()
        except Partial as e:reason=str(e)
        self.report['stop_reason_before_recovery']=reason;self.report['stop_reason']=reason;self.save()
        s=self.inspect(self.state())
        if s['world']['combat']['target']:self.stop();s=self.inspect(self.state())
        if healthy(s):
            drops=self.available_drops(s)
            self.recover(via_drop=drops[0] if drops and s['latest'][0].get('position_requires_resync') else None)
            if reason is None:
                try:
                    s=self.inspect(self.state());drops=self.available_drops(s)
                    if drops:self.pickup(drops[0])
                    else:reason='no_attributed_natural357_available'
                except Partial as e:reason=str(e)
        else:reason=reason or 'half_health_or_death';self.report['recovery_skipped']='Health stop: no further business operations'
        self.close_normal()
        complete=classify(self.report['pickups'],self.report.get('recovery'),reason)=='passed'
        self.report.update(status='passed' if complete else 'partial',collection_confirmed=bool(self.report['pickups']),
            stop_reason=reason or ('bounded_natural_leaf_collected' if complete else 'no_natural_leaf_collected'),
            quest_completed=False,post_pickup_save_verified=False,
            probability_denominator_claimed=False,protocol_drop_owner_proven=False)
        self.save()


def saved_path(state):
    """Only actual final T612 reported segment; no guessed entry/spawn point."""
    c=collision(state);m=state['latest'][0]
    require(m.get('position_valid') is True and not m.get('position_requires_resync')
        and len(state['latest'])==1 and m['slot']==0,'Actual valid final T612 motion required')
    script="""const {Navigation}=require('./web/navigation.js'),fs=require('fs'),v=JSON.parse(fs.readFileSync(0,'utf8'));
const n=new Navigation(256,256,Buffer.from(v.flags,'base64'));
process.stdout.write(JSON.stringify(n.findNative({x:v.start[0],y:v.start[1]},{x:v.goal[0],y:v.goal[1]})));"""
    result=json.loads(subprocess.check_output(['node','-e',script],cwd=ROOT,text=True,timeout=5,
        input=json.dumps(dict(flags=c['flags_b64'],start=m['cell'],goal=m['target']))))
    metadata=struct.unpack('<65536H',base64.b64decode(c['metadata_b64']))
    require(result['status']=='ok' and 1<=len(result['path'])<=49
        and all(metadata[v['x']*256+v['y']]<100 for v in result['path']),'Final reported segment must be finite without gates')
    return [[v['x'],v['y']] for v in result['path']]


def route_reference(report,terminal,proof,*,report_sha,terminal_sha,source_commit):
    require(report.get('tool')=='T612' and report.get('status')=='passed'
        and report.get('actual_game_server') is True and report.get('real_browser') is True
        and report.get('synthetic_events') is False and report.get('source_commit')==source_commit
        and re.fullmatch('[0-9a-f]{40}',source_commit or '')
        and report.get('source_digest')==digest(report['source_sha256'])
        and all(report.get(k) is True for k in ('source_hashes_stable','protected_assets_verified','route_verified',
            'recovery_verified','ended_offline','normal_close_verified'))
        and report.get('root_action_required') is False and report.get('errors')==[], 'Actual accepted T612 success required')
    require(proof.get('report_sha256')==report_sha and proof.get('terminal_sha256')==terminal_sha
        and proof.get('source_commit')==source_commit
        and all(proof.get(k) is True for k in ('full_other_assets_verified','route_verified','recovery_verified')),
        'Independent root T612 review must bind exact report/terminal/source')
    require({k:v for k,v in report['terminal_state'].items() if k!='bridge_ms'}==
        {k:v for k,v in terminal.items() if k!='bridge_ms'},'T612 terminal must match actual report')
    identity=report['close_identity']
    offline(terminal,identity['public']+1,attempt=identity['attempt'],zones=identity['zones'],retry=identity['retry'])
    rows=[v['state'] for v in report['steps'] if v['step']=='before_normal_close']
    require(len(rows)==1,'Unique final actual T612 complete state required');state=rows[0];w=state['world']
    require(state['epoch']==identity['public'] and state['retry']==identity['retry'] and state['phase']=='online'
        and state['ready'] is True and state['connected'] is True and state['pending'] is None
        and w['map']=='023' and w['quests']=={'1':2,'2':1} and w['player']['name']=='1707120702'
        and w['player']['type']==0 and all(w[k] is True for k in FIELDS[-3:])
        and not w['inventory']['equipment'] and not w['combat']['target'] and not w['pickup_pending']
        and all(v['item']!=357 for v in w['inventory']['pocket'].values()),'Actual complete peaceful023 before first leaf required')
    for key,row in w['pets'].items():validate_pet(key,row)
    require(set(w['pets'])=={'1:'+str(i) for i in range(6)},'Six actual pocket pets and no active pet required')
    return {k:deepcopy(w[k]) for k in FIELDS},saved_path(state)


PARTIAL_INPUTS=('partial_report','partial_terminal','partial_proof')


CONTINUATION_INPUTS=('continuation_report','continuation_before_close','continuation_terminal',
    'continuation_root_close','continuation_proof','continuation_lifecycle')


def input_names(a):
    extra=CONTINUATION_INPUTS if getattr(a,'continuation_report',None) else ()
    latest=PARTIAL_INPUTS if getattr(a,'partial_report',None) else ()
    return ('route_report','route_terminal','route_proof',*extra,*latest)


def continuation_reference(a,route_reference_world):
    """Actual01 precombat failure is a separate, root-closed latest baseline.
    It never becomes a successful T612/T613 collection report.
    """
    values={name:read(Path(getattr(a,name)).resolve()) for name in CONTINUATION_INPUTS}
    r=values['continuation_report'];before=values['continuation_before_close'];terminal=values['continuation_terminal']
    close=values['continuation_root_close'];proof=values['continuation_proof'];life=values['continuation_lifecycle']
    require(proof.get('status')=='verified_partial_precombat_and_owned_close'
        and proof.get('full_other_assets_verified') is True and proof.get('collection_verified') is False
        and proof.get('attacks')==proof.get('pickups')==0 and proof.get('actual_movement_updates')==1,
        'Root reviewed precombat partial required; never fabricate passed')
    for key,name in (('report_sha256','continuation_report'),('terminal_sha256','continuation_terminal'),
        ('before_close_sha256','continuation_before_close'),('root_close_sha256','continuation_root_close')):
        require(proof.get(key)==getattr(a,name+'_sha256'),'Root partial proof SHA binding differs')
    require(re.fullmatch('[0-9a-f]{40}',a.continuation_source_commit or '')
        and r.get('source_commit')==proof.get('source_commit')==a.continuation_source_commit
        and r.get('source_digest')==digest(r['source_sha256']) and r.get('tool')=='T613'
        and r.get('status')=='failed' and r.get('actual_game_server') is True and r.get('real_browser') is True
        and r.get('synthetic_events') is False and not r['errors'] and not r['fights'] and not r['pickups']
        and len(r['walks'])==1 and [x['path'] for x in r['requests']]==[LOGIN,SELECT,MOVE,RESYNC],
        'Only actual source-bound failed precombat run may continue')
    require(r['route_source_commit']==a.route_source_commit
        and all(r['input_bindings'][k]['sha256']==getattr(a,k+'_sha256') for k in ('route_report','route_terminal','route_proof')),
        'Partial must inherit the same real T612 route proof')
    entries=[x['state'] for x in r['steps'] if x['step'].startswith('entry_')]
    pres=[x['state'] for x in r['steps'] if x['step']=='before_resync']
    require(len(entries)==len(pres)==1,'Unique original precombat entry and resync baseline required')
    initial,pre=entries[0],pres[0];old=deepcopy(route_reference_world)
    cross_entry_pets(old['pets'],initial['world']['pets']);old['pets']=deepcopy(initial['world']['pets']);assets(old,initial)
    assets({k:deepcopy(initial['world'][k]) for k in FIELDS},pre)
    require(before['epoch']==pre['epoch']+2 and before['retry']==pre['retry']+2 and before['phase']=='online'
        and before['ready'] is True and before['connected'] is True and before['pending'] is None
        and before['world']['map']=='023' and before['transport']['zone_connections']==1
        and not before['transport']['handoffs'] and before['transport']['last_close']==dict(
            epoch=pre['epoch']+1,complete=True,roles=['login','manager']), 'Actual root recovered precombat state required')
    require(before['world']['player']['cell'] in saved_path(pre),'Root fresh66 must lie on actual last reported segment')
    old,_=recovered_assets(pre,before,pre['world']['inventory']['pocket'])
    for state in (pre,before):
        require(not any(state['packet_counts'].get(k,0) for k in ('zone:send:122','zone:send:129','zone:receive:123','zone:receive:133')),
            'Continuation cannot skip any combat or pickup result')
    manager=[(e['epoch'],e['result']) for e in life if e['type']=='login_status' and e.get('stage')=='manager_auth']
    require(manager==[(pre['epoch'],1),(pre['epoch']+1,0),(before['epoch'],1)],'Actual failed/accepted manager lifecycle required')
    require(close.get('path')==LOGOUT and close.get('body')=={} and close.get('result')=={'offline':True}
        and close.get('before_epoch')==before['epoch'] and close.get('after_epoch')==terminal['epoch']
        and close.get('full_assets_compared') is True and close.get('own_map')=='023'
        and close.get('own_cell')==before['world']['player']['cell']
        and close.get('only_actions')==['login','select','move','resync']
        and close.get('attempt214_manager_rejected') is True and close.get('attempt215_manager_accepted') is True,
        'Exact actual01 root close and no-business attestation required')
    offline(terminal,before['epoch']+1,attempt=before['epoch'],zones=1,retry=before['retry'])
    require(proof.get('offline_epoch')==terminal['epoch'] and proof.get('current_cell')==before['world']['player']['cell'],
        'Root partial latest location/epoch differs')
    return {k:deepcopy(before['world'][k]) for k in FIELDS},saved_path(before),terminal


def normal_partial_reference(a,route_world):
    """Latest root-verified normal precombat partial, separate from route proof."""
    r,t,p=(read(Path(getattr(a,k)).resolve()) for k in PARTIAL_INPUTS)
    require(p.get('status')=='verified_partial_approach_recovery'
        and p.get('report_sha256')==a.partial_report_sha256 and p.get('terminal_sha256')==a.partial_terminal_sha256
        and re.fullmatch('[0-9a-f]{40}',a.partial_source_commit or '')
        and p.get('source_commit')==r.get('source_commit')==a.partial_source_commit
        and p.get('full_other_assets_verified') is True and p.get('recovery_verified') is True
        and p.get('bounded_manager_retry_verified') is True and p.get('attacks')==p.get('pickups')==0
        and p.get('collection_confirmed') is False,'Independent source-bound normal partial review required')
    require(r.get('tool')=='T613' and r.get('status')=='partial' and r.get('actual_game_server') is True
        and r.get('real_browser') is True and r.get('synthetic_events') is False
        and r.get('source_digest')==digest(r['source_sha256']) and not r['errors'] and not r['fights'] and not r['pickups']
        and all(r.get(k) is True for k in ('normal_close_verified','ended_offline','protected_assets_verified','source_hashes_stable'))
        and r.get('root_action_required') is False and r.get('collection_confirmed') is False
        and r['budget']['poisoned'] is False,'Only normally closed zero-combat partial may be latest baseline')
    require(r['route_source_commit']==a.route_source_commit
        and all(r['input_bindings'][k]['sha256']==getattr(a,k+'_sha256') for k in ('route_report','route_terminal','route_proof')),
        'Latest partial must inherit the exact real T612 route chain')
    counts=r['budget']['counts'];paths=[v['path'] for v in r['requests']]
    require(paths==[LOGIN,SELECT]+[MOVE]*len(r['walks'])+[RESYNC,LOGOUT]
        and counts=={k:paths.count(k) for k in set(paths)} and 0<=len(r['walks'])<=40
        and p.get('actual_movement_updates')==len(r['walks']),'Normal partial may contain only its actual bounded precombat moves')
    rows=lambda name:[v['state'] for v in r['steps'] if v['step']==name]
    pre=rows('before_resync');after=rows('after_owned_recovery');last=rows('before_normal_close')
    require(len(pre)==len(after)==len(last)==1,'Unique complete pre/recovery/final partial snapshots required')
    pre,after,last=pre[0],after[0],last[0];initial=[v['state'] for v in r['steps'] if v['step']=='entry_'+str(pre['epoch'])]
    require(len(initial)==1,'Unique actual initial entry required');initial=initial[0]
    old=deepcopy(route_world);cross_entry_pets(old['pets'],initial['world']['pets']);old['pets']=deepcopy(initial['world']['pets'])
    assets(old,initial)
    assets({k:deepcopy(initial['world'][k]) for k in FIELDS},pre)
    old,_=recovered_assets(pre,after,pre['world']['inventory']['pocket']);assets(old,last)
    require(r['recovery']['fresh66_68_43'] is True and r['recovery']['no_old_POST_replay'] is True
        and r['recovery']['before_pickups']==0 and after['epoch']==last['epoch'] and after['retry']==last['retry']
        and last['phase']=='online' and last['ready'] is True and last['connected'] is True and last['pending'] is None
        and not last['world']['combat']['target'] and not last['world']['pickup_pending']
        and last['transport']['zone_connections']==1 and not last['transport']['handoffs'],
        'Complete peaceful owned recovery must precede normal close')
    for state in (initial,pre,after,last):
        require(not any(state['packet_counts'].get(k,0) for k in ('zone:send:122','zone:send:129','zone:receive:123','zone:receive:133')),
            'Latest partial cannot hide combat or economic results')
    require({k:v for k,v in r['terminal_state'].items() if k!='bridge_ms'}=={k:v for k,v in t.items() if k!='bridge_ms'},
        'Latest partial terminal must match its actual report')
    identity=r['close_identity']
    require(identity==dict(attempt=last['epoch'],public=last['epoch'],zones=1,retry=last['retry']),
        'Latest normal close must belong to that actual final entry')
    offline(t,last['epoch']+1,attempt=last['epoch'],zones=1,retry=last['retry'])
    require(p.get('offline_epoch')==t['epoch'] and p.get('current_cell')==last['world']['player']['cell'],
        'Root-reviewed latest partial position/epoch differs')
    return {k:deepcopy(last['world'][k]) for k in FIELDS},saved_path(last),t


def preflight(a):
    source=hashes();current=head()
    require(re.fullmatch('[0-9a-f]{40}',a.source_commit or '') and a.source_commit==current
        and a.loaded_gateway_commit==current and a.source_digest==digest(source),'Frozen loaded source attestation differs')
    present=[bool(getattr(a,n,None)) or bool(getattr(a,n+'_sha256',None)) for n in CONTINUATION_INPUTS]
    require((not any(present) and not getattr(a,'continuation_source_commit',None))
        or all(present) and bool(getattr(a,'continuation_source_commit',None)),
        'All separate partial continuation inputs and source are required')
    partial=[bool(getattr(a,n,None)) and bool(getattr(a,n+'_sha256',None)) for n in PARTIAL_INPUTS]
    any_partial=any(getattr(a,n,None) or getattr(a,n+'_sha256',None) for n in PARTIAL_INPUTS) or bool(getattr(a,'partial_source_commit',None))
    require(not any_partial or all(partial) and bool(getattr(a,'partial_source_commit',None)),
        'All latest normal partial inputs/source are required')
    require(not (any(present) and any_partial),'Choose one latest partial baseline, not two')
    for name in (*input_names(a),'root_lease'):
        require(sha(Path(getattr(a,name)).resolve())==getattr(a,name+'_sha256'),'Exact input SHA required: '+name)
    r,t,p=(read(Path(getattr(a,k)).resolve()) for k in ('route_report','route_terminal','route_proof'))
    reference,cells=route_reference(r,t,p,report_sha=a.route_report_sha256,terminal_sha=a.route_terminal_sha256,
        source_commit=a.route_source_commit)
    a.offline_state=a.route_terminal;a.offline_state_sha256=a.route_terminal_sha256
    if any(present):
        reference,cells,t=continuation_reference(a,reference)
        a.offline_state=a.continuation_terminal;a.offline_state_sha256=a.continuation_terminal_sha256
    if any_partial:
        reference,cells,t=normal_partial_reference(a,reference)
        a.offline_state=a.partial_terminal;a.offline_state_sha256=a.partial_terminal_sha256
    require(type(a.before_epoch) is int and a.before_epoch==t['epoch'] and type(a.gateway_pid) is int
        and a.gateway_pid>1 and a.exclusive_root_lease,'Actual latest offline epoch/PID/root lease required')
    lease=read(Path(a.root_lease).resolve())
    expected=dict(owner='root',status='active',character='1707120702',slot=2,source_commit=current,
        loaded_gateway_commit=current,gateway_pid=a.gateway_pid,before_offline_epoch=a.before_epoch,
        offline_state_sha256=a.offline_state_sha256,account_ref='configured test account (not emitted)')
    require(all(lease.get(k)==v for k,v in expected.items()) and 'T613' in lease.get('purpose','')
        and isinstance(lease.get('expected_end'),str) and bool(lease['expected_end']),'Current exclusive root lease required')
    a.saved_cells=cells
    return source,reference


def layer4_goals(s):
    """Actual023 original layer4 cells, never a current-entity spawn-box filter."""
    c=collision(s);metadata=struct.unpack('<65536H',base64.b64decode(c['metadata_b64']))
    flags=base64.b64decode(c['flags_b64']);at=s['latest'][0]['target']
    cells=[[x,y] for x in range(256) for y in range(256) if metadata[x*256+y]==4 and not flags[x*256+y]&7]
    cells.sort(key=lambda p:(max(abs(p[i]-at[i]) for i in (0,1)),p))
    goals=[]
    for cell in cells:
        if all(max(abs(cell[i]-other[i]) for i in (0,1))>=8 for other in goals):goals.append(cell)
        if len(goals)==3:break
    return goals


def attributed_drops(fight,events):
    """Conservative observed association:70 has no owner/monster id on wire.
    Reject ambiguous competing damage/deaths, preexisting/reused ids, or distant
    batches. Retain full evidence; do not pretend association is a wire owner tag.
    """
    before,after=fight['before'],fight['after'];binding=fight['target'];key=binding['entity']['key']
    rows=[e for e in current_events(after,events) if e['id']>before['last_event_id']]
    owner='3:'+str(before['world']['player']['entity_id'])
    hits=[e for e in rows if e['type']=='combat' and e.get('target')==key and e.get('damage',0)>0]
    deaths=[e for e in rows if e['type']=='entity_state' and e.get('status')==1 and e.get('key')==key]
    require(fight['kill_verified'] and hits and all(e.get('source')==owner for e in hits)
        and len(deaths)==1 and min(e['id'] for e in hits)<deaths[0]['id'], 'Own positive damage and unique death required')
    death=deaths[0]
    require(not any(e['type']=='entity_state' and e.get('status')==1 and e.get('key')!=key for e in rows),
        'Other observed death makes drop source ambiguous')
    result=[]
    for e in rows:
        if e['type']!='drop':continue
        value=e['drop']
        if value.get('kind')!=0 or value.get('item')!=357:continue
        require(e['id']>death['id'] and 0<=e['bridge_ms']-death['bridge_ms']<=2000
            and max(abs(value['cell'][i]-death['cell'][i]) for i in (0,1))<=2
            and str(value['id']) not in before['world']['drops'], 'Leaf is not an unambiguous new nearby death batch')
        require(len([x for x in rows if x['type']=='drop' and x['drop']['id']==value['id']])==1,
            'Drop id reused in battle evidence')
        drop={k:deepcopy(value[k]) for k in ('id','kind','item','count','cell','generation')};check_drop(drop)
        result.append(dict(epoch=before['epoch'],drop=drop,death=deepcopy(death),own_hits=deepcopy(hits),
            source_entity=deepcopy(binding),source_event_id=e['id'],source='observed_own_kill_batch_not_wire_owner_tag'))
    require(len(result)<=1,'Multiple357 drops are outside the single-drop scope')
    return result


def attack_paths(s,goal):
    c=collision(s);m=s['latest'][0]
    pace=navigation(s,goal,pacing=True)
    script="""const {Navigation}=require('./web/navigation.js'),fs=require('fs'),v=JSON.parse(fs.readFileSync(0,'utf8'));
const n=new Navigation(256,256,Buffer.from(v.flags,'base64')),p=a=>({x:a[0],y:a[1]});
process.stdout.write(JSON.stringify(v.starts.map(a=>n.findNative(p(a),p(v.goal)))));"""
    paths=json.loads(subprocess.check_output(['node','-e',script],cwd=ROOT,text=True,timeout=5,
        input=json.dumps(dict(flags=c['flags_b64'],starts=[m['cell'],pace['planning_cell']],goal=goal))))
    metadata=struct.unpack('<65536H',base64.b64decode(c['metadata_b64']))
    require(all(p['status']=='ok' and 1<=len(p['path'])<=25
        and all(metadata[v['x']*256+v['y']]<100 for v in p['path']) for p in paths),
        'Current finite double-native no-gate attack approach required')
    return dict(reported=paths[0],paced_reference=paths[1],pacing=pace,goal=deepcopy(goal))


def auth_progress(s,events,closes,*,start_epoch,start_retry,origin_close=None,extra_available=True,goal='online'):
    """One narrow manager0 -> next manager1 exception, never a general retry gate.
    Polling remains read-only until a complete accepted boundary proof exists.
    """
    first=start_epoch;epoch=s['epoch'];retry=s['retry']
    require(s['mode']=='standalone' and type(epoch) is int and type(retry) is int
        and not s['transport']['handoffs'],'Authentication ownership/topology changed')
    expected_closes={first:dict(epoch=first,complete=True,roles=['login','manager'])}
    if origin_close is not None:expected_closes[origin_close['epoch']]=origin_close
    close=s['transport']['last_close']
    if close and close.get('epoch') in expected_closes:
        require(close==expected_closes[close['epoch']],'Authentication predecessor close incomplete or different')
        closes[str(close['epoch'])]=deepcopy(close)
    if origin_close is not None and epoch==first-1:
        require(retry in (start_retry-1,start_retry) and s['phase']=='reconnecting'
            and s['transport']['zone_connections']<=1,'Only requested old connection teardown allowed')
        return dict(accepted=False)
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
    else:require(s['ready'] is True and s['world']['map']=='023' and s['world']['player']['name']=='1707120702'
        and s['world']['player']['type']==0,'Owned recovery must return exact current character/map')
    return dict(accepted=True,epoch=epoch,retry=retry,extra_used=bool(extra),actual_closes=deepcopy(closes),
        manager_results=[dict(epoch=e['epoch'],id=e['id'],result=e['result']) for e in events
            if e.get('epoch') in (first,epoch) and e['type']=='login_status' and e.get('stage')=='manager_auth'],
        predecessor_close=deepcopy(predecessor),goal=goal)


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for n in ('print-source-digest','preflight-only','execute-natural-leaf-live','exclusive-root-lease'):p.add_argument('--'+n,action='store_true')
    names=('source-commit','source-digest','loaded-gateway-commit','route-source-commit',
        'route-report','route-report-sha256','route-terminal','route-terminal-sha256','route-proof','route-proof-sha256',
        'root-lease','root-lease-sha256')
    for n in (*names,'output','continuation-source-commit','partial-source-commit'):p.add_argument('--'+n)
    for n in (*CONTINUATION_INPUTS,*PARTIAL_INPUTS):
        p.add_argument('--'+n.replace('_','-'));p.add_argument('--'+n.replace('_','-')+'-sha256')
    p.add_argument('--before-epoch',type=int);p.add_argument('--gateway-pid',type=int);a=p.parse_args(argv)
    if a.print_source_digest:print(digest(hashes()));return 0
    require(all(getattr(a,n.replace('-','_')) is not None for n in (*names,'before-epoch','gateway-pid')),
        'Complete actual root/T612 attestations required')
    source,reference=preflight(a)
    if a.preflight_only:print(json.dumps(dict(status='offline_preflight_passed',source_digest=digest(source),before_epoch=a.before_epoch)));return 0
    require(a.execute_natural_leaf_live and a.output,'Explicit root execution and fresh output required')
    out=(ROOT/a.output).resolve();require(out.is_relative_to((ROOT/'var').resolve()) and out!=(ROOT/'var').resolve() and not out.exists(),'Fresh var output required')
    out.mkdir(parents=True,exist_ok=False);run=Run(a,source,reference,out);run.save();result=run.execute()
    print(json.dumps({k:run.report.get(k) for k in ('status','collection_confirmed','stop_reason','ended_offline','root_action_required','error')}));return result


if __name__=='__main__':raise SystemExit(main())
