"""T560 root-only finite Chrome 057/003 walk, refresh, and one owned resync.
Offline import/digest/preflight; no historical economic driver imports.
Only explicit main execution launches Chrome. No SQL/process/config/registry IO.
The basic persistence/static guard/Chrome lifecycle follows reviewed T557.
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
import time
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[2]
ORIGIN = 'http://127.0.0.1:18800'
LOGIN, SELECT, MOVE, RESYNC, LOGOUT = ('/api/login', '/api/characters/select', '/api/move', '/api/resync', '/api/logout')
POSTS = {LOGIN, SELECT, MOVE, RESYNC, LOGOUT}
MAX_MOVES = 40
REPORT = 'docs/evidence/t557-service-npc-live-01/report.json'
OFFLINE = 'docs/evidence/t557-offline-final-state.json'
PROOF = 'docs/evidence/t557-root-verification.json'
PINS = {REPORT: 'f97d68c51ac7be1503fe98b6fedad970e7ff09e1436832cee9c8e8e29b2cf918',
        OFFLINE: '9396ec92cd1a3b384d562d66993b4829da73b8a8495f026afda04a09acfd54e5',
        PROOF: 'c708845fae820cf883cc25ba48d03da4adf4bbe750b8066909379309c53d4d93'}
FIELDS = ('map', 'player', 'inventory', 'pets', 'skills', 'skill_points', 'quests',
          'pets_snapshot_complete', 'skills_snapshot_complete', 'quests_snapshot_complete')
RESUME_REPORT = 'docs/evidence/t560-map003-live-01/report.json'
RESUME_OFFLINE = 'docs/evidence/t560-offline-final-state.json'
RESUME_PROOF = 'docs/evidence/t560-root-failure-01.json'
RESUME_PINS = {RESUME_REPORT: '7b0a02e7e65a3c47971bd839f0bec6945c4fe29963a11528f1d99b927c596a0f',
    RESUME_OFFLINE: '472966df2d9ccace2299300df5a4bc14fdcf777d3dea9bafda817be89efc7d91',
    RESUME_PROOF: 'aca75ff4cc622f156f0e5eb216ae38590729e97550e1929210210af52c73dccb'}
PROFILE = 'registered-map-regions-static-label-v1'
GATES = {'057': (101, (179,181,83,86), '003', (22,26,178,186)),
         '003': (103, (19,21,179,187), '057', (173,177,81,89))}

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

def hashes():
    paths = set((ROOT/'gateway').glob('*.py')) | set((ROOT/'web').rglob('*.js'))
    paths |= set((ROOT/'web').glob('*.css')) | set((ROOT/'web').glob('*.json')) | set((ROOT/'web').glob('maps/*/world.json'))
    if (ROOT/'assets-manifest.json').is_file(): paths.add(ROOT/'assets-manifest.json')
    paths |= {ROOT/p for p in (*PINS, *RESUME_PINS, 'web/index.html', 'gateway/cipher-table.json',
        'tools/map-registered-regions.json', 'tests/browser/test_map003_live.py',
        'tests/unit/test_map003_live_driver.py', 'docs/tasks/T560-map003-live.md')}
    return {p.relative_to(ROOT).as_posix(): sha(p) for p in sorted(paths)}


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


def historical():
    require(all(sha(ROOT/p) == v for p,v in PINS.items()), 'Pinned T557 evidence changed')
    r, p, terminal = [read(ROOT/x) for x in (REPORT, PROOF, OFFLINE)]
    require(r['status'] == 'passed' and r['actual_game_server'] is True and r['synthetic_events'] is False
        and r['normal_close_verified'] is True and r['source_hashes_stable'] is True
        and r['terminal_state'] == terminal and p['report_sha256'] == PINS[REPORT]
        and p['terminal_sha256'] == PINS[OFFLINE] and p['assets_unchanged'] is True, 'Actual verified T557 assets required')
    offline(terminal, 158, attempt=157, zones=1)
    rows = [v['state'] for v in r['steps'] if v['step'] == 'before_normal_close']
    require(len(rows) == 1 and rows[0]['epoch'] == 157, 'Unique current asset baseline required')
    w = {k: deepcopy(rows[0]['world'][k]) for k in FIELDS}
    require(w['map'] == '057' and w['player']['name'] == '1707120702' and w['player']['type'] == 0
        and w['player']['gold'] == 4100 and w['player']['cell'] == [86,90]
        and set(w['inventory']['pocket']) == {str(i) for i in range(13)}
        and w['inventory']['pocket']['12'] == dict(slot=12,item=3704,count=3,option=0,option_level=0,duration=0,synergy=0,synergy_level=0)
        and not w['inventory']['equipment'] and set(w['pets']) == {'1:'+str(i) for i in range(6)}
        and not w['quests'], 'Exact current slot2 assets required')
    return w


def first_failure():
    require(all(sha(ROOT/p)==value for p,value in RESUME_PINS.items()), 'Exact first T560 failure evidence required')
    r,p,terminal=[read(ROOT/x) for x in (RESUME_REPORT,RESUME_PROOF,RESUME_OFFLINE)]
    require(r['status']=='failed' and r['actual_game_server'] is True and r['synthetic_events'] is False
        and r['ended_offline'] is True and r['terminal_state']==terminal and r['error']['type']=='CalledProcessError'
        and p['status']=='failed_not_accepted' and p['report_sha256']==RESUME_PINS[RESUME_REPORT]
        and p['terminal_sha256']==RESUME_PINS[RESUME_OFFLINE] and p['assets_unchanged'] is True
        and p['normal_cleanup'] is True and p['source_hashes_stable'] is True and p['actual_moves']==4,
        'First failure must have protected assets and verified own normal cleanup')
    offline(terminal,160,attempt=159,zones=1)
    states=[x['state'] for x in r['steps'] if x['step']=='before_owned_cleanup']
    require(len(states)==1 and len(r['walks'])==4, 'Exact failed-run state required')
    s=states[0]; assets(historical(),s); audit(s,entries=1,moves=4)
    require(s['epoch']==159 and s['retry']==0 and s['world']['map']=='057'
        and s['latest'][0]['cell']==[122,86] and s['latest'][0]['target']==[134,87], 'Known first failure motion required')
    path=r['walks'][-1]['plan']['path']
    require(path==[[122,86],[123,87],[124,87],[125,87],[126,87],[127,88],[128,88],[129,88],
        [130,87],[131,87],[132,87],[133,87],[134,87]], 'Known actual75 bounded route required')
    counts={key:sum(row['path']==key for row in r['requests']) for key in POSTS}
    require(counts=={LOGIN:1,SELECT:1,MOVE:4,RESYNC:0,LOGOUT:1}, 'No hidden first-run intent permitted')
    return deepcopy(path)


def assets(reference, s):
    w = s['world']; a = deepcopy(reference); b = {k: deepcopy(w[k]) for k in FIELDS}
    require(w['map'] in GATES and all(w[k] is True for k in FIELDS[-3:])
        and not w['pickup_pending'] and not w['combat']['target'], 'Complete peaceful assets required')
    for v in (a,b):
        v.pop('map'); v['player'].pop('cell'); v['player'].pop('entity_id')
    # No time-duration, raw pet record, HP/MP or other asset exceptions.
    require(digest(a) == digest(b), 'Protected full public assets changed; stop and logout')
    require(len(s['latest']) == 1 and s['latest'][0]['slot'] == 0, 'No active pets permitted')
    for key in ('inventory_operation','skill_operation','pet_operation','shop_operation'):
        require(not w.get(key) or w[key].get('status') != 'pending', 'Unexpected operation')
    return w


def collision(s):
    c = s['world']['map_collision']
    require(c['schema'] == 1 and c['status'] == 'active' and c['map'] == s['world']['map']
        and c['map'] in GATES and c['epoch'] == s['epoch'] and c['profile'] == PROFILE
        and c['complete'] is False and c['scope'] == 'static_regions_and_observed_npc_primary'
        and c['width'] == c['height'] == 256, 'Current entry collision required')
    require(len(base64.b64decode(c['flags_b64'],validate=True)) == 65536
        and len(base64.b64decode(c['metadata_b64'],validate=True)) == 131072, 'Complete collision arrays required')
    return c


def box(cell, bounds):
    return (type(cell) is list and len(cell) == 2 and all(type(x) is int for x in cell)
        and bounds[0] <= cell[0] <= bounds[1] and bounds[2] <= cell[1] <= bounds[3])


def audit(s, *, entries, moves):
    counts = s['packet_counts']; zones = s['transport']['zone_connections']
    require(type(zones) is int and 1 <= zones <= 2 and len(s['transport']['handoffs']) == zones-1,
        'Only current bounded actual Zone connections permitted')
    allowed = {'zone:send:100':zones, 'zone:send:105':entries, 'zone:send:114':moves}
    for k,v in counts.items():
        if k.startswith('zone:send:') and v and k != 'zone:send:None':
            require(k in allowed and v == allowed[k], 'Unexpected Zone action/count')
        if k.startswith('manager:send:') and v:
            require(k in ('manager:send:0','manager:send:2','manager:send:6') and v == 1, 'Unexpected Manager action')
    for k,v in {**allowed, 'zone:receive:102':entries, 'zone:receive:103':6*entries,
                'zone:receive:104':entries, 'zone:receive:117':moves}.items():
        require(counts.get(k,0) == v, 'Fresh complete entry/send barrier differs')


def business_counts(s):
    return {k:v for k,v in s['packet_counts'].items() if
        k.startswith('zone:send:') and k != 'zone:send:None' or
        k in ('zone:receive:102','zone:receive:103','zone:receive:104','zone:receive:117','zone:receive:176','zone:receive:177')}


def transition(before, after):
    old, new = before['world']['map'], after['world']['map']; gate, _, dest, bounds = GATES[old]
    require(new == dest and after['epoch'] == before['epoch']+1 and after['retry'] == before['retry']
        and box(after['world']['player']['cell'],bounds), 'Actual gate destination/entry differs')
    delta = lambda k: after['packet_counts'].get(k,0)-before['packet_counts'].get(k,0)
    b0,b1 = delta('zone:receive:176'),delta('zone:receive:177')
    require(b0 in (0,1) and b1 in (0,1) and b0+b1 >= 1
        and delta('zone:receive:102') == 1 and delta('zone:receive:103') == 6
        and delta('zone:receive:104') == 1 and delta('zone:send:105') == 1
        and after['transport']['zone_connections'] == before['transport']['zone_connections']+b1
        and delta('zone:send:100') == b1, 'Actual B0/B1/66/67/68/69 handoff barrier differs')
    rows = [t for t in after['transitions'] if t['epoch'] == after['epoch']]
    require(len(rows) == 1 and rows[0]['from_map'] == old and rows[0]['to_map'] == new
        and rows[0]['previous_epoch'] == before['epoch'] and rows[0]['cell'] == after['world']['player']['cell'],
        'Current completed transition required')
    return dict(from_map=old,to_map=new,gate=gate,b0=b0,b1=b1,entry_cell=after['world']['player']['cell'])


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


class Budget:
    def __init__(self): self.counts = {}; self.poisoned = False; self.selections = set()

    def claim(self, path, body, expected):
        try:
            require(path in POSTS and digest(body) == digest(expected) and not self.counts.get(LOGOUT), 'Unexpected POST intent')
            n = self.counts.get(path,0)
            if path == LOGOUT:
                require(self.counts.get(LOGIN) == 1 and body == {}, 'Only owned connection may close')
            else:
                require(not self.poisoned, 'Unknown result: cleanup only, never retry')
                if path == LOGIN: require(not self.counts, 'Exactly one initial login')
                elif path == SELECT:
                    require(self.counts.get(LOGIN) == 1 and n == 0 and not self.counts.get(RESYNC)
                        and body['epoch'] not in self.selections, 'Only initial UI selection; recovery reuses same owner')
                    self.selections.add(body['epoch'])
                elif path == RESYNC:
                    require(n == 0 and self.counts.get(SELECT) == 1 and self.counts.get(MOVE,0)>0, 'Exactly one explicit owned resync')
                elif path == MOVE:
                    require(n < MAX_MOVES and self.counts.get(SELECT) == 1, 'Bounded current selected moves only')
            self.counts[path] = n+1
        except Exception:
            self.poisoned = True; raise


def expected_post(path, s, epoch, plan=None):
    if path == LOGIN: return dict(select_character=True)
    if path == LOGOUT: return {}
    require(s['epoch'] == epoch, 'Current public epoch required')
    if path == SELECT:
        c = s['character_selection']; rows = [r for r in c['characters'] if r['slot'] == 2]
        require(s['phase'] == 'selecting' and c['epoch'] == epoch and len(rows) == 1
            and rows[0]['name'] == '1707120702' and rows[0]['type'] == 0, 'Current slot2 selection required')
        return dict(epoch=epoch,selection_id=c['selection_id'],slot=2,name='1707120702')
    require(s['phase'] == 'online' and s['ready'] is True and s['pending'] is None, 'Current ready intent required')
    if path == RESYNC: return dict(epoch=epoch)
    require(path == MOVE and plan is not None, 'Fixed planned movement only')
    return dict(epoch=epoch,actors=[dict(slot=0,generation=s['latest'][0]['generation'],target=plan['target'])])


# Production Navigation/Simulation, following reviewed T552 NAV pacing/native validation.
# Simulation is a planning reference only. Every send needs real75; gate waits need fresh entry.
NAV = r'''
const fs=require('fs'),{Navigation,Simulation}=require('./web/navigation.js');
const v=JSON.parse(fs.readFileSync(0,'utf8')),nav=new Navigation(256,256,Buffer.from(v.flags,'base64'));
const meta=Buffer.from(v.metadata,'base64'),p=c=>({x:c[0],y:c[1]}),arr=c=>[c.x,c.y];
const same=(a,b)=>a.x===b.x&&a.y===b.y,dist=(a,b)=>Math.max(Math.abs(a.x-b.x),Math.abs(a.y-b.y));
const m=v.motion,start=p(m.cell),old=p(m.target),goal=p(v.goal),bounds=v.map==='057'?[80,181,65,115]:[19,30,176,190];
const allowed=c=>c.x>=bounds[0]&&c.x<=bounds[1]&&c.y>=bounds[2]&&c.y<=bounds[3]
 &&(meta.readUInt16LE(2*(c.x*256+c.y))<100||v.gate===meta.readUInt16LE(2*(c.x*256+c.y)))
 &&!v.monsters.some(e=>dist(c,p(e))<4);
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
        goal=goal,map=c['map'],gate=gate,monsters=[e['cell'] for e in s['world']['entities'].values() if e.get('kind')==4 and e.get('status')!=1])
    result=json.loads(subprocess.check_output(['node','-e',NAV],input=json.dumps(data),cwd=ROOT,text=True,stderr=subprocess.PIPE,timeout=5))
    require(0 <= result['remaining_ms'] <= 12000, 'Bounded pacing required')
    if not pacing:
        require(2 <= len(result['path']) <= 17 and result['path'][0] == result['planning_cell']
            and result['path'][-1] == result['target'] and result['target'] not in result['reported_path'], 'New finite path required')
    return result


def local_goal(s):
    c=collision(s); require(c['map']=='003', 'Local walk only in actual003')
    m=s['latest'][0]; x,y=m['target']; flags=base64.b64decode(c['flags_b64'])
    attrs=struct.unpack('<65536H',base64.b64decode(c['metadata_b64']))
    # Finite deterministic adjacent candidates, fixed before arming a single move.
    for dx,dy in ((1,0),(0,1),(0,-1),(-1,0),(1,1),(1,-1),(2,0),(0,2),(0,-2)):
        goal=[x+dx,y+dy]
        if not box(goal,(22,28,178,187)) or flags[goal[0]*256+goal[1]]&1 or attrs[goal[0]*256+goal[1]]>=100: continue
        try: navigation(s,goal)
        except subprocess.CalledProcessError: continue
        return goal
    raise AssertionError('No bounded safe adjacent003 target; no action')


def preflight(a):
    source=hashes(); current=head(); reference=historical()
    require(re.fullmatch('[0-9a-f]{40}',a.source_commit or '') and a.source_commit == current
        and a.loaded_gateway_commit == current and a.source_digest == digest(source), 'Frozen loaded source attestation differs')
    resume=getattr(a,'resume_first_failure',False); before=160 if resume else 158
    if resume: first_failure()
    require(a.before_epoch == before and type(a.gateway_pid) is int and a.gateway_pid > 1 and a.exclusive_root_lease,
        'This finite run requires the exact first-entry or first-failure offline epoch')
    expected_offline=RESUME_PINS[RESUME_OFFLINE] if resume else PINS[OFFLINE]
    require(sha(Path(a.offline_state).resolve()) == a.offline_state_sha256 == expected_offline, 'Exact mode-specific offline proof required')
    offline(read(Path(a.offline_state).resolve()),before,attempt=before-1,zones=1)
    require(sha(Path(a.root_lease).resolve()) == a.root_lease_sha256, 'Root lease SHA differs')
    lease=read(Path(a.root_lease).resolve())
    expected=dict(owner='root',status='active',character='1707120702',slot=2,source_commit=current,
        loaded_gateway_commit=current,gateway_pid=a.gateway_pid,before_offline_epoch=before,
        offline_state_sha256=a.offline_state_sha256,account_ref='configured test account (not emitted)')
    require(all(lease.get(k)==v for k,v in expected.items()) and 'T560' in lease.get('purpose','')
        and isinstance(lease.get('expected_end'),str) and bool(lease['expected_end']), 'Current exclusive root lease required')
    return source,reference


class Run:
    def __init__(self,a,source,reference,out):
        self.args,self.source,self.reference,self.out=a,source,reference,out
        self.epoch=self.attempt=a.before_epoch+1; self.retry=0; self.entries=0; self.moves=0
        self.initial_cells=first_failure() if getattr(a,'resume_first_failure',False) else [[86,90]]
        self.budget=Budget(); self.armed=None; self.plan=None; self.before=None
        self.page=None; self.owned=False; self.end=time.monotonic()+600; self.cross_pending=False; self.recover_pending=False
        self.report=dict(tool='T560',status='running',actual_game_server=True,real_browser=True,synthetic_events=False,
            before_epoch=a.before_epoch,resume_first_failure=getattr(a,'resume_first_failure',False),
            initial_allowed_actual66_cells=deepcopy(self.initial_cells),source_commit=a.source_commit,source_digest=digest(source),source_sha256=source,
            loaded_gateway_commit_attested=a.loaded_gateway_commit,gateway_pid_attested=a.gateway_pid,
            root_lease_sha256=a.root_lease_sha256,offline_state_sha256=a.offline_state_sha256,
            requests=[],responses=[],reads={},static_sha256={},steps=[],walks=[],events=[],errors=[],screenshots=[],
            ended_offline=False,normal_close_verified=False,root_action_required=False,
            limits=['057/003 gate and entry corridor only; no combat, pickups, NPC, economy, SQL or arbitrary packets.',
                'Simulation only plans/paces; actual75 and B0/B1/66 entry establish movement/transition.',
                'One owned production resync, no fabricated event or old request replay.',
                'Map collision retains current partial production scope; no full-map or Windows equivalence claim.',
                'Root attests exclusive lease and loaded PID/source; no process/config/registry inspection.'])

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
                        self.budget.poisoned = True; self.report.update(status='failed', error=safe_error(e)); self.safe_save()
                        try: self.shot('failure')
                        except Exception: pass
                    finally:
                        try: self.cleanup()
                        except Exception as e: self.report.update(cleanup_error=safe_error(e), root_action_required=self.owned)
                finally: browser.close()
        except BaseException as e: self.report.update(status='failed', error=safe_error(e), root_action_required=self.owned)
        finally:
            if not self.report['ended_offline']: self.report.update(status='failed', root_action_required=self.owned)
            self.safe_save()
        return 0 if self.report['status'] == 'passed' else 1

    def inspect(self,s):
        require(not self.report['errors'] and time.monotonic()<self.end, 'Browser error/deadline; cleanup only')
        require(s['mode']=='standalone' and s['epoch']==self.epoch and s['retry']==self.retry
            and s['phase']=='online' and s['ready'] is True and s['connected'] is True and s['pending'] is None,
            'Exact owned ready context required')
        assets(self.reference,s); collision(s); audit(s,entries=self.entries,moves=self.moves)
        return s

    def wait(self,predicate,timeout=20,*,cleanup=False):
        end=time.monotonic()+timeout
        while time.monotonic()<end:
            s=self.state()
            if not cleanup:
                require(not self.report['errors'] and time.monotonic()<self.end, 'Browser error/deadline while waiting')
                require(s['retry'] <= self.retry+int(self.recover_pending), 'Unexpected automatic retry; cleanup only')
                if s['ready'] and s.get('world'):
                    assets(self.reference,s)
            if predicate(s): return s
            self.page.wait_for_timeout(100)
        raise AssertionError('Timed out; no intent retry')

    def guard(self,route):
        req=route.request; u=urlsplit(req.url); path=u.path
        try:
            require(u.scheme+'://'+u.netloc==ORIGIN and not u.query and not u.fragment, 'Exact loopback origin only')
            if req.method=='GET':
                if path.startswith('/api/'):
                    require(path in ('/api/config','/api/state','/api/events'), 'Unexpected GET API')
                elif path!='/favicon.ico':
                    relative=unquote(path).lstrip('/') or 'index.html'; local=ROOT/'web'/relative
                    require(local.resolve().is_relative_to((ROOT/'web').resolve()) and not local.is_symlink(), 'Normal static asset only')
                    value=sha(local); old=self.report['static_sha256'].setdefault(relative,value)
                    require(value==old, 'Static bytes changed')
                self.report['reads'][path]=self.report['reads'].get(path,0)+1
            else:
                require(req.method=='POST' and path in POSTS and path==self.armed, 'Unarmed/forbidden POST blocked')
                if path!=LOGOUT: self.frozen()
                expected=expected_post(path,self.before,self.epoch,self.plan)
                self.budget.claim(path,req.post_data_json,expected); self.armed=None
                if path==LOGIN: self.owned=True
                self.report['requests'].append(dict(path=path,body=deepcopy(req.post_data_json),dispatch_may_have_executed=True))
                self.safe_save() if path==LOGOUT else self.save()
            route.continue_()
        except Exception as e:
            self.budget.poisoned=True; self.report['errors'].append(dict(source='guard',method=req.method,path=path,error=safe_error(e)))
            self.safe_save(); route.abort()

    def observe(self):
        self.page.evaluate('''() => {window.t560Events=[];const source=worldPreview.live.source;if(!source)throw Error('SSE missing');
          source.addEventListener('message',m=>{const e=JSON.parse(m.data);
          if(!['phase','protocol','entry','map_leave','wire_update','update'].includes(e.type))return;
          if(t560Events.length>=4096)return;const r={};
          for(const k of ['type','id','epoch','phase','role','direction','opcode','bytes','map','cell','target','slot',
            'request_id','position_valid','position_requires_resync','received_ms','generation','motion_revision','from_map','previous_epoch'])
            if(e[k]!==undefined)r[k]=structuredClone(e[k]);t560Events.push(r);});}''')

    def collect(self):
        rows=self.page.evaluate('() => window.t560Events || []')
        require(len(rows)<4096, 'Evidence overflow')
        self.report['events'].extend(rows); self.page.evaluate('() => {window.t560Events=[]}'); self.save()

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

    def entry(self,s,*,initial=False):
        self.inspect(s); m=s['latest'][0]; p=s['world']['player']
        require(m['cell']==m['target']==p['cell'] and m['position_valid'] is True
            and not m.get('position_requires_resync') and 'request_id' not in m, 'Fresh66 position, no old movement receipt')
        if initial: require(s['world']['map']=='057' and p['cell'] in self.initial_cells, 'Fresh66 saved057 position outside pinned allowed route')
        v=self.view(s)
        require(v['sim']==p['cell'] and all('request_id' not in x for x in v['motion'])
            and not v['received'], 'Fresh UI entry must discard old motion/request state')
        self.collect(); self.snapshot('entry_'+s['world']['map']+'_'+str(s['epoch']),s)
        self.shot('entry-'+s['world']['map']+'-'+str(s['epoch']))

    def pace(self,goal,gate=None):
        s=self.inspect(self.state()); p=navigation(s,goal,gate=gate,pacing=True)
        until=time.monotonic()+p['remaining_ms']/1000+.30
        while time.monotonic()<until:
            self.inspect(self.state()); self.page.wait_for_timeout(100)
        return self.inspect(self.state())

    def walk(self,goal,*,gate=None):
        s=self.pace(goal,gate); self.plan=navigation(s,goal,gate=gate)
        self.before=s; self.armed=MOVE; self.cross_pending=gate is not None
        counts=deepcopy(s['packet_counts']); self.collect()
        result=self.page.evaluate('target => worldPreview.live.move([target])',self.plan['target'])
        row=dict(epoch=s['epoch'],map=s['world']['map'],before=deepcopy(s['latest'][0]),plan=deepcopy(self.plan),response=result)
        self.report['walks'].append(row); self.save()
        require(self.armed is None and type(result) is dict and type(result.get('request_id')) is int
            and result.get('epoch')==s['epoch'], 'Unknown move dispatch; do not repeat')
        self.moves+=1
        after=self.wait(lambda v: (v['epoch']==s['epoch'] and v['pending'] is None and v['latest']
            and v['latest'][0].get('request_id')==result['request_id']) or
            (gate is not None and v['epoch']==s['epoch']+1 and v['ready']),timeout=10)
        self.page.wait_for_function('''v => (window.t560Events||[]).some(e=>e.type==='wire_update'&&e.epoch===v.epoch&&e.request_id===v.id)''',
            arg=dict(epoch=s['epoch'],id=result['request_id']),timeout=3000)
        self.collect()
        evidence=[e for e in self.report['events'] if e.get('type')=='wire_update' and e.get('epoch')==s['epoch']
            and e.get('slot')==0 and e.get('request_id')==result['request_id'] and e.get('target')==self.plan['target']]
        require(len(evidence)==1 and evidence[0].get('position_valid') is True
            and not evidence[0].get('position_requires_resync'), 'Unique real SSE75 for this epoch/request required')
        row['actual_wire_update']=deepcopy(evidence[0])
        if after['epoch']==s['epoch']:
            row['after']=movement(s,after,self.plan['target'],result); self.inspect(after)
            # Pacing may anticipate animation completion, but only B0/B1/new66 may finish a gate walk.
            until=time.monotonic()+navigation(after,goal,gate=gate,pacing=True)['remaining_ms']/1000+.40
            while time.monotonic()<until:
                current=self.state()
                if current['epoch']!=s['epoch']: break
                self.inspect(current); self.page.wait_for_timeout(100)
            after=self.state()
        metadata=struct.unpack('<65536H',base64.b64decode(collision(s)['metadata_b64']))
        reaches_gate=gate is not None and any(metadata[x*256+y]==gate for x,y in self.plan['path'])
        if gate is not None and (after['epoch']!=s['epoch'] or reaches_gate):
            after=self.wait(lambda v:v['epoch']==s['epoch']+1 and v['ready'],timeout=30)
            row['transition']=transition(s,after); self.epoch=after['epoch']; self.entries+=1; self.cross_pending=False
            self.entry(after); self.report.setdefault('transitions',[]).append(row['transition']); self.save()
            return True
        self.cross_pending=False; self.inspect(after); self.view(after); self.save()
        return False

    def to_gate(self,map_id):
        gate,bounds,_,_=GATES[map_id]; goal=[(bounds[0]+bounds[1])//2,(bounds[2]+bounds[3])//2]
        for _ in range(MAX_MOVES):
            require(self.state()['world']['map']==map_id and self.budget.counts.get(MOVE,0)<MAX_MOVES, 'Finite gate movement budget exhausted')
            if self.walk(goal,gate=gate): return
        raise AssertionError('No actual map transition within movement budget')

    def refresh(self):
        before=self.inspect(self.state()); self.collect(); count=len(self.report['requests'])
        self.snapshot('before_refresh',before); self.shot('003-before-refresh')
        self.page.reload(wait_until='domcontentloaded')
        self.page.wait_for_function('() => window.worldPreview?.live.ready',timeout=20000)
        after=self.inspect(self.state()); self.observe(); self.view(after)
        require(len(self.report['requests'])==count and before['transport']==after['transport']
            and business_counts(before)==business_counts(after)
            and before['world']['map_collision']['entry_generation']==after['world']['map_collision']['entry_generation'],
            'Refresh must retain entry and send zero POST')
        self.report['same_session_refresh_zero_POST']=True; self.snapshot('after_refresh',after); self.shot('003-refreshed')

    def recover(self):
        before=self.pace(self.report['local_goal']); self.snapshot('before_resync',before); self.collect()
        prior_close=dict(epoch=self.attempt,complete=True,roles=['login','manager']+['zone']*before['transport']['zone_connections'])
        self.before=before; self.armed=RESYNC; self.recover_pending=True
        result=self.page.evaluate('epoch => worldPreview.live.post("/api/resync",{epoch})',self.epoch)
        require(self.armed is None and result==dict(resyncing=True,epoch=self.epoch), 'Unknown owned resync result')
        s=self.wait(lambda v:v['epoch']==before['epoch']+1 and v['ready'],timeout=55)
        require(s['retry']==before['retry']+1 and s['transport']['last_close']==prior_close
            and s['world']['map']=='003' and s['transport']['zone_connections']==1
            and s['world']['map_collision']['entry_generation']>before['world']['map_collision']['entry_generation'],
            'Exactly one owned attempt closure/reentry required')
        self.epoch=self.attempt=s['epoch']; self.retry=s['retry']; self.entries=1; self.moves=0; self.recover_pending=False
        self.entry(s); self.report['recovery']=dict(prior_connection_close=prior_close,attempt_epoch=self.attempt,
            public_epoch=self.epoch,new_entry_cell=s['world']['player']['cell'],old_move_requests_not_replayed=True)
        self.snapshot('after_owned_recovery',s)

    def normal(self):
        self.page.goto(ORIGIN+'/',wait_until='domcontentloaded')
        self.page.wait_for_function('() => !!window.worldPreview && !!window.gameplay && !!window.characterSelectionUI')
        s=self.state(); offline(s,self.args.before_epoch); self.snapshot('fresh_gateway',s)
        self.click('#character-login',LOGIN,s)
        s=self.wait(lambda v:v['phase']=='selecting',timeout=45); expected_post(SELECT,s,self.epoch); self.snapshot('actual_roster',s)
        self.page.wait_for_function('() => !!worldPreview.live.source'); self.observe()
        self.page.locator('#character-selection input[type="radio"][value="2"]').check()
        self.before=s; self.armed=SELECT
        with self.page.expect_response(lambda r:r.url==ORIGIN+SELECT,timeout=15000) as result:
            self.page.locator('#character-selection').get_by_role('button',name='进入游戏',exact=True).click()
        require(result.value.status==200 and self.armed is None, 'Unknown selection result')
        s=self.wait(lambda v:v['ready'],timeout=45); self.entries=1; self.entry(s,initial=True)
        self.to_gate('057')
        # Small normal move inside entry corridor, away from return gate/visible monsters.
        goal=local_goal(self.inspect(self.state())); self.report['local_goal']=goal
        self.walk(goal); self.pace(goal); self.snapshot('003_local_move',self.state()); self.shot('003-local-move')
        self.refresh(); self.recover(); self.to_gate('003')
        before=self.inspect(self.state()); self.collect(); self.snapshot('before_normal_close',before)
        identity=dict(attempt=self.attempt,public=self.epoch,zones=before['transport']['zone_connections'],retry=self.retry)
        self.report['close_identity']=identity; self.click('#live-disconnect',LOGOUT,before)
        final=self.wait(lambda v:v['phase']=='offline',cleanup=True)
        offline(final,identity['public']+1,attempt=identity['attempt'],zones=identity['zones'],retry=identity['retry'])
        self.owned=False; self.report.update(ended_offline=True,normal_close_verified=True,terminal_state=final)
        require(self.budget.counts.get(LOGIN)==1 and self.budget.counts.get(SELECT)==1
            and self.budget.counts.get(RESYNC)==1 and self.budget.counts.get(LOGOUT)==1
            and 3<=self.budget.counts.get(MOVE,0)<=MAX_MOVES and not self.report['errors'], 'Exact bounded intents/no errors required')
        self.frozen(); self.report.update(status='passed',source_hashes_stable=True,assets_unchanged=True)

    def cleanup(self):
        if not self.owned:return
        s=self.state(); self.report['terminal_state']=deepcopy(s); self.safe_save()
        require(s['mode']=='standalone' and type(s['retry']) is int
            and s['retry'] in ({self.retry,self.retry+1} if self.recover_pending else {self.retry})
            and s['epoch'] in ({self.epoch,self.epoch+1} if self.cross_pending or self.recover_pending or self.budget.counts.get(LOGOUT) else {self.epoch})
            and (s.get('world') is None or s['world']['player']['name']=='1707120702'), 'Cleanup withheld: ownership changed')
        if s['phase']=='offline':
            # A consumed logout is never repeated, even if transport/close proof is incomplete.
            require(self.budget.counts.get(LOGOUT)==1 and 'close_identity' in self.report, 'Unattributed offline closure')
            identity=self.report['close_identity']
        else:
            attempt=self.attempt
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


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for name in ('print-source-digest','preflight-only','execute-map003-live','exclusive-root-lease','resume-first-failure'):
        p.add_argument('--'+name,action='store_true')
    for name in ('source-commit','source-digest','loaded-gateway-commit','offline-state','offline-state-sha256','root-lease','root-lease-sha256','output'):
        p.add_argument('--'+name)
    p.add_argument('--before-epoch',type=int,default=158); p.add_argument('--gateway-pid',type=int); a=p.parse_args(argv)
    if a.print_source_digest: print(digest(hashes())); return 0
    require(all(getattr(a,n.replace('-','_')) is not None for n in ('source-commit','source-digest','loaded-gateway-commit',
        'offline-state','offline-state-sha256','root-lease','root-lease-sha256','gateway-pid')), 'Complete root attestations required')
    source,reference=preflight(a)
    if a.preflight_only:
        print(json.dumps(dict(status='offline_preflight_passed',source_digest=digest(source),before_epoch=a.before_epoch)));return 0
    require(a.execute_map003_live and a.output, 'Explicit execution and fresh output required')
    out=(ROOT/a.output).resolve()
    require(out.is_relative_to((ROOT/'var').resolve()) and out!=(ROOT/'var').resolve() and not out.exists(), 'Fresh var output required')
    out.mkdir(parents=True,exist_ok=False); run=Run(a,source,reference,out); run.save(); result=run.execute()
    print(json.dumps({k:run.report.get(k) for k in ('status','ended_offline','root_action_required','error')}));return result


if __name__=='__main__':raise SystemExit(main())
