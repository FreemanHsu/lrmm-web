"""T569 root-only finite quest1 accept/refusal/refresh/owned recovery.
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
from quest_action import _ACCEPT_TEXT, _REFUSAL_TEXTS

ORIGIN = 'http://127.0.0.1:18800'
LOGIN, SELECT, MOVE, RESYNC, LOGOUT = ('/api/login', '/api/characters/select', '/api/move', '/api/resync', '/api/logout')
OPEN, CHOICE, CLOSE, ACTION = ('/api/npc/open', '/api/npc/select', '/api/npc/close', '/api/quests/action')
POSTS = {LOGIN, SELECT, MOVE, RESYNC, LOGOUT, OPEN, CHOICE, CLOSE, ACTION}
MAX_MOVES = 12
REPORT = 'docs/evidence/t560-map003-live-02/report.json'
OFFLINE = 'docs/evidence/t560-02-offline-final-state.json'
PROOF = 'docs/evidence/t560-root-verification.json'
PINS = {REPORT:'44153edf58b2abb7d9a59b20623c776aa632fb27ace7dcdeeab8bec3c74cc788',
 OFFLINE:'9fea30bceca5b7c922274daa0415dd0af3dbe383691b75dab69276ec75ab6e0d',
 PROOF:'1c430a2c72dad5143d32d4e55510dc1df6d97c3167fb7f3684adc6f02da5fd08'}
FIELDS = ('map','player','inventory','pets','skills','skill_points','quests',
          'pets_snapshot_complete','skills_snapshot_complete','quests_snapshot_complete')
PROFILE = 'registered-map-regions-static-label-v1'
GATES = {'057': None}


# Finite helpers/NAV reused from reviewed T560, without historical imports.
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

def hashes():
    paths=set((ROOT/'gateway').glob('*.py')) | set((ROOT/'web').rglob('*.js'))
    paths |= set((ROOT/'web').glob('*.css')) | set((ROOT/'web').glob('*.json')) | set((ROOT/'web').glob('maps/*/world.json'))
    paths |= {ROOT/p for p in (*PINS,'web/index.html','gateway/cipher-table.json','tools/map-registered-regions.json',
        'tests/browser/test_quest_action_live.py','tests/unit/test_quest_action_live_driver.py','docs/tasks/T569-quest-live.md')}
    if (ROOT/'assets-manifest.json').is_file():paths.add(ROOT/'assets-manifest.json')
    return {p.relative_to(ROOT).as_posix():sha(p) for p in sorted(paths)}


def historical():
    require(all(sha(ROOT/p)==v for p,v in PINS.items()),'Pinned latest T560 actual evidence changed')
    r,p,t=[read(ROOT/x) for x in (REPORT,PROOF,OFFLINE)]
    require(r['status']=='passed' and r['actual_game_server'] is True and r['synthetic_events'] is False
        and r['source_hashes_stable'] is True and r['normal_close_verified'] is True and r['terminal_state']==t
        and p['report_sha256']==PINS[REPORT] and p['terminal_sha256']==PINS[OFFLINE]
        and p['full_assets_unchanged'] is True,'Verified latest assets required')
    offline(t,165,attempt=163,zones=1,retry=1)
    rows=[x['state'] for x in r['steps'] if x['step']=='before_normal_close']
    require(len(rows)==1 and rows[0]['epoch']==164,'Unique actual baseline required')
    w={k:deepcopy(rows[0]['world'][k]) for k in FIELDS}
    require(w['map']=='057' and w['player']['name']=='1707120702' and w['player']['type']==0
        and w['player']['cell']==[177,87] and w['player']['gold']==4100 and not w['quests']
        and set(w['inventory']['pocket'])=={str(i) for i in range(13)} and not w['inventory']['equipment']
        and set(w['pets'])=={'1:'+str(i) for i in range(6)}
        and not any(x['item'] in (354,355,356) for x in w['inventory']['pocket'].values()),'Current slot2 and no beads required')
    return w


def assets(reference,s,quests):
    w=s['world'];a=deepcopy(reference);b={k:deepcopy(w[k]) for k in FIELDS}
    require(w['map']=='057' and all(w[k] is True for k in FIELDS[-3:])
        and not w['pickup_pending'] and not w['combat']['target']
        and len(s['latest'])==1 and s['latest'][0]['slot']==0,'Complete peaceful slot2 assets required')
    require(any(w['quests']==q for q in quests),'Unexpected quest state; stop without retry')
    for v in (a,b):
        v.pop('quests');v['player'].pop('cell');v['player'].pop('entity_id')
    require(digest(a)==digest(b),'Protected full assets changed; cleanup only')
    return w


def npc(s,*,near=False):
    rows=[v for v in s['world']['entities'].values() if v.get('kind')==5 and v.get('resource')==210]
    require(len(rows)==1,'Unique currently visible kind5/resource210 required')
    n=rows[0];require(type(n['id']) is int and 0<=n['id']<=63 and n['key']=='5:'+str(n['id']),'Current NPC identity required')
    if near:
        c=collision(s);m=s['latest'][0]
        require(m.get('position_valid') is True and not m.get('position_requires_resync')
            and reported_near(m,n['cell'],16,base64.b64decode(c['flags_b64']),256,256),'Production reported_near required')
    return n


def menu(s,choice):
    n=npc(s,near=True);flow=s['npc_session'];d=flow['dialog']
    require(not flow['pending'] and not flow['uncertain'] and type(d) is dict
        and d['resource']==210 and d['npc']==n['id'] and type(d['revision']) is int and d['revision']>0
        and d['text_encoding_valid'] is True and sum(o['id']==choice for o in d['options'])==1,
        'Current original menu/revision lacks unique required choice')
    return d


def receipt(s,action,expected=None):
    op=s['quest_action']['operation'];require(type(op) is dict,'Actual quest receipt required')
    require(op['action']==action and op['epoch']==s['epoch'] and not op.get('prior_session')
        and op['write_started'] is True and op['npc_key']==npc(s)['key'] and op['quest']==1,
        'Current sent quest receipt required')
    if expected is not None:
        require(all(op[k]==expected[k] for k in ('epoch','request_id','npc_key','revision','action','expected')),
            'Receipt must match the single dispatched intent')
    observed=op['observed'];require(type(observed) is dict,'Actual message observations required')
    d=observed['dialog'];text=_ACCEPT_TEXT if action=='accept' else '你有没有物品 声音的起源,声音的传播,声音的消失'
    require(type(d) is dict and d['npc']==op['npc'] and d['text']==text and d['text_encoding_valid'] is True
        and d['options']==[] and len(d['items'])==1 and d['items'][0]==dict(id=0,text=text,text_encoding_valid=True),
        'Exact original current A7 required')
    if action=='accept':require(op['status']=='confirmed' and observed['quest']=={'quest':1,'state':1},'42 plus A7 required')
    else:require(op['status']=='rejected' and observed['quest'] is None and text in _REFUSAL_TEXTS,'Exact no-42 missing-three-beads rejection required')
    require(s['world']['quests']=={'1':1},'Actual task1 state1 required')
    return deepcopy(op)


def prior_receipt(before,after):
    op=after['quest_action']['operation'];expected=deepcopy(before);expected['prior_session']=True
    require(op==expected and after['world']['quests']=={'1':1},'New43 must retain prior receipt without filling old ACK')


def audit(s,*,moves,menus,updates):
    require(s['transport']['zone_connections']==1 and not s['transport']['handoffs'],'Exactly one owned zone, no gates')
    c=s['packet_counts'];allowed={'zone:send:100':1,'zone:send:105':1,'zone:send:114':moves,'zone:send:166':menus}
    for k,v in c.items():
        if k.startswith('zone:send:') and v and k!='zone:send:None':require(k in allowed and v==allowed[k],'Unexpected zone write')
        if k.startswith('manager:send:') and v:require(k in ('manager:send:0','manager:send:2','manager:send:6') and v==1,'Unexpected manager write')
    for k,v in {**allowed,'zone:receive:102':1,'zone:receive:103':6,'zone:receive:104':1,
        'zone:receive:67':1,'zone:receive:66':updates,'zone:receive:117':moves,'zone:receive:167':menus,
        'zone:receive:176':0,'zone:receive:177':0}.items():require(c.get(k,0)==v,'Exact entry/quest/menu/move counts required')


class Budget:
    def __init__(self):self.counts={};self.poisoned=False;self.actions=[];self.choices=[];self.ids=set()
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
                    if path==MOVE:require(n<MAX_MOVES and not self.counts.get(OPEN),'At most12 moves before menus')
                    elif path==OPEN:require(n<2 and (n==0 or self.actions==['accept'] and self.counts.get(CLOSE)==1),'Two ordered opens only')
                    elif path==CHOICE:
                        require(n<4 and body['choice']==[2,3,4,5][n] and self.counts.get(OPEN)==1 and not self.actions,'Only original ordered reads2..5')
                        self.choices.append(body['choice'])
                    elif path==CLOSE:require(n<2 and self.actions==(['accept'] if n==0 else ['accept','submit']),'Close only after terminal action')
                    elif path==ACTION:
                        wanted='accept' if n==0 else 'submit'
                        require(n<2 and body['action']==wanted and self.counts.get(OPEN)==n+1 and self.choices==[2,3,4,5], 'One accept then one submit only')
                        self.actions.append(wanted)
                    elif path==RESYNC:require(n==0 and self.actions==['accept','submit'] and self.counts.get(CLOSE)==2,'One recovery after both completed flows')
                if 'request_id' in body and path not in (CLOSE,):
                    require(body['request_id'] not in self.ids,'Never reuse request ID');self.ids.add(body['request_id'])
            self.counts[path]=n+1
        except Exception:self.poisoned=True;raise


def expected_post(path,s,epoch,body,plan=None,choice=None):
    if path==LOGIN:return dict(select_character=True)
    if path==LOGOUT:return {}
    require(s['epoch']==epoch,'Exact current epoch required')
    if path==SELECT:
        c=s['character_selection'];rows=[r for r in c['characters'] if r['slot']==2]
        require(s['phase']=='selecting' and c['epoch']==epoch and len(rows)==1 and rows[0]['name']=='1707120702' and rows[0]['type']==0,'Current slot2 selection required')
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
    n=npc(s,near=True);base=dict(epoch=epoch,request_id=body['request_id'],npc_key=n['key'],expected_resource=210)
    if path==OPEN:return base
    if path==CHOICE:
        require(choice in (2,3,4,5),'Finite read option required');d=menu(s,choice)
        return dict(**base,revision=d['revision'],choice=choice)
    require(path==ACTION and choice in (6,12),'Finite write option required');d=menu(s,choice)
    candidate=dict(epoch=epoch,npc_key=n['key'],expected_resource=210,revision=d['revision'],
        action='accept' if choice==6 else 'submit',expected=dict(quests=s['world']['quests'],gold=s['world']['player']['gold'],inventory=s['world']['inventory']))
    require(s['world']['quests']==({} if choice==6 else {'1':1})
        and s['quest_action']['candidate']==candidate,'Current full candidate required')
    return dict(candidate,request_id=body['request_id'])


def preflight(a):
    source=hashes();current=head();reference=historical()
    require(re.fullmatch('[0-9a-f]{40}',a.source_commit or '') and a.source_commit==current
        and a.loaded_gateway_commit==current and a.source_digest==digest(source),'Frozen loaded source attestation differs')
    require(a.before_epoch==165 and type(a.gateway_pid) is int and a.gateway_pid>1 and a.exclusive_root_lease,'Exact offline165/PID/root lease required')
    require(sha(Path(a.offline_state).resolve())==a.offline_state_sha256==PINS[OFFLINE],'Latest pinned offline proof required')
    offline(read(Path(a.offline_state).resolve()),165,attempt=163,zones=1,retry=1)
    require(sha(Path(a.root_lease).resolve())==a.root_lease_sha256,'Root lease SHA differs')
    lease=read(Path(a.root_lease).resolve())
    expected=dict(owner='root',status='active',character='1707120702',slot=2,source_commit=current,
        loaded_gateway_commit=current,gateway_pid=a.gateway_pid,before_offline_epoch=165,
        offline_state_sha256=a.offline_state_sha256,account_ref='configured test account (not emitted)')
    require(all(lease.get(k)==v for k,v in expected.items()) and 'T569' in lease.get('purpose','')
        and isinstance(lease.get('expected_end'),str) and bool(lease['expected_end']),'Current exclusive root lease required')
    return source,reference


def relevant_counts(s):
    return {k:v for k,v in s['packet_counts'].items() if
        k.startswith('zone:send:') and k!='zone:send:None' or k in
        ('zone:receive:102','zone:receive:103','zone:receive:104','zone:receive:66','zone:receive:67',
         'zone:receive:117','zone:receive:167','zone:receive:176','zone:receive:177')}


class Run:
    def __init__(self,a,source,reference,out):
        self.args,self.source,self.reference,self.out=a,source,reference,out
        self.epoch=self.attempt=a.before_epoch+1;self.retry=0;self.moves=0;self.menus=0;self.updates=0
        self.budget=Budget();self.armed=None;self.before=None;self.plan=None;self.choice=None
        self.page=None;self.owned=False;self.end=time.monotonic()+600;self.cross_pending=False;self.recover_pending=False
        self.allowed_quests=[{}]
        self.report=dict(tool='T569',status='running',actual_game_server=True,real_browser=True,synthetic_events=False,
            source_commit=a.source_commit,source_digest=digest(source),source_sha256=source,
            loaded_gateway_commit_attested=a.loaded_gateway_commit,gateway_pid_attested=a.gateway_pid,
            root_lease_sha256=a.root_lease_sha256,offline_state_sha256=a.offline_state_sha256,
            requests=[],responses=[],reads={},static_sha256={},steps=[],walks=[],events=[],errors=[],screenshots=[],
            ended_offline=False,normal_close_verified=False,root_action_required=False,
            limits=['Only task1 accept once and missing-three-beads submit once; no full quest loop claim.',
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
                        try: self.collect()
                        except Exception: pass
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
    def inspect(self,s):
        require(not self.report['errors'] and time.monotonic()<self.end,'Browser error/deadline; cleanup only')
        require(s['mode']=='standalone' and s['epoch']==self.epoch and s['retry']==self.retry and s['phase']=='online'
            and s['ready'] is True and s['connected'] is True and s['pending'] is None,'Exact owned ready context required')
        assets(self.reference,s,self.allowed_quests);collision(s);audit(s,moves=self.moves,menus=self.menus,updates=self.updates)
        return s

    def wait(self,predicate,timeout=20,*,cleanup=False):
        end=time.monotonic()+timeout
        while time.monotonic()<end:
            s=self.state()
            if not cleanup:
                require(not self.report['errors'] and time.monotonic()<self.end,'Browser error/deadline while waiting')
                require(s['retry']<=self.retry+int(self.recover_pending),'Unexpected automatic recovery; cleanup only')
                if s['ready'] and s.get('world'):assets(self.reference,s,self.allowed_quests)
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
                if path!=LOGOUT:self.frozen()
                expected=expected_post(path,self.before,self.epoch,req.post_data_json,self.plan,self.choice)
                self.budget.claim(path,req.post_data_json,expected);self.armed=None
                if path==LOGIN:self.owned=True
                if path==ACTION and self.choice==6:self.allowed_quests=[{}, {'1':1}]
                self.report['requests'].append(dict(path=path,body=deepcopy(req.post_data_json),dispatch_may_have_executed=True))
                self.safe_save() if path==LOGOUT else self.save()
            route.continue_()
        except Exception as e:
            self.budget.poisoned=True;self.report['errors'].append(dict(source='guard',method=req.method,path=path,error=safe_error(e)))
            self.safe_save();route.abort()

    def observe(self):
        self.page.evaluate('''() => {window.t569Events=[];const source=worldPreview.live.source;if(!source)throw Error('SSE missing');
          source.addEventListener('message',m=>{const e=JSON.parse(m.data);
          if(!['phase','protocol','entry','wire_update','quests_state','quest_action','npc_session'].includes(e.type))return;
          if(t569Events.length>=8192)return;const r={};
          for(const k of ['type','id','epoch','phase','role','direction','opcode','bytes','map','cell','target','slot',
            'request_id','position_valid','position_requires_resync','received_ms','generation','quests','complete'])
            if(e[k]!==undefined)r[k]=structuredClone(e[k]);
          if(['quest_action','npc_session'].includes(e.type)){r.state=structuredClone(e.state);if(e.result)r.result=structuredClone(e.result)}
          t569Events.push(r);});}''')

    def collect(self):
        rows=self.page.evaluate('() => window.t569Events || []');require(len(rows)<8192,'Evidence overflow')
        self.report['events'].extend(rows);self.page.evaluate('() => {window.t569Events=[]}');self.save()

    def entry(self,s,*,initial=False):
        self.inspect(s);m=s['latest'][0];p=s['world']['player']
        require(m['cell']==m['target']==p['cell'] and m['position_valid'] is True
            and not m.get('position_requires_resync') and 'request_id' not in m,'Fresh66 position required')
        if initial:require(p['cell']==[177,87],'Fresh166 must start at current saved177,87')
        v=self.view(s);require(v['sim']==p['cell'] and all('request_id' not in x for x in v['motion']) and not v['received'],'No old UI movement replay')
        self.collect();self.snapshot('entry_'+str(s['epoch']),s);self.shot('entry-'+str(s['epoch']))

    def pace(self,goal):
        s=self.inspect(self.state());p=navigation(s,goal,pacing=True)
        until=time.monotonic()+p['remaining_ms']/1000+.30
        while time.monotonic()<until:self.inspect(self.state());self.page.wait_for_timeout(100)
        return self.inspect(self.state())

    def walk(self,goal):
        s=self.pace(goal);self.plan=navigation(s,goal);self.before=s;self.armed=MOVE;self.collect()
        result=self.page.evaluate('target => worldPreview.live.move([target])',self.plan['target'])
        row=dict(epoch=s['epoch'],before=deepcopy(s['latest'][0]),plan=deepcopy(self.plan),response=result)
        self.report['walks'].append(row);self.save()
        require(self.armed is None and type(result) is dict and type(result.get('request_id')) is int
            and result.get('epoch')==s['epoch'],'Unknown move dispatch; no retry')
        self.moves+=1
        after=self.wait(lambda v:v['epoch']==s['epoch'] and v['pending'] is None and v['latest']
            and v['latest'][0].get('request_id')==result['request_id'],timeout=10)
        row['after']=movement(s,after,self.plan['target'],result);self.inspect(after)
        self.page.wait_for_function("v=>(window.t569Events||[]).some(e=>e.type==='wire_update'&&e.epoch===v.epoch&&e.request_id===v.id)",arg=dict(epoch=self.epoch,id=result['request_id']),timeout=3000)
        self.collect();evidence=[e for e in self.report['events'] if e.get('type')=='wire_update'
            and e.get('epoch')==self.epoch and e.get('request_id')==result['request_id'] and e.get('slot')==0
            and e.get('target')==self.plan['target']]
        require(len(evidence)==1 and evidence[0].get('position_valid') is True and not evidence[0].get('position_requires_resync'),'Unique actual SSE75 required')
        row['actual_wire_update']=evidence[0];self.pace(goal);self.view(self.state());self.save()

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
            self.report['cancel_zero_POST']=True;self.snapshot('cancelled_accept_preview',after)

    def act(self,choice):
        action='accept' if choice==6 else 'submit';s=self.inspect(self.state());menu(s,choice);self.choice=choice
        self.click('#quest-action-confirm',ACTION,s);self.menus+=1
        after=self.wait(lambda v:v.get('quest_action',{}).get('operation') is not None
            and v['quest_action']['operation']['action']==action and v['quest_action']['operation']['status']!='pending')
        expected=next(x['body'] for x in reversed(self.report['requests']) if x['path']==ACTION)
        op=receipt(after,action,expected);self.allowed_quests=[{'1':1}]
        if action=='accept':self.updates=1
        self.inspect(after)
        self.page.wait_for_function("v=>(window.t569Events||[]).some(e=>e.type==='quest_action'&&e.state?.operation?.request_id===v.id&&e.state.operation.status===v.status)",arg=dict(id=op['request_id'],status=op['status']),timeout=3000)
        self.collect()
        require(any(e.get('type')=='quest_action' and e.get('epoch')==self.epoch
            and e.get('state',{}).get('operation')==op for e in self.report['events']),'Actual terminal SSE receipt required')
        if action=='accept':
            require(any(e.get('type')=='quests_state' and e.get('epoch')==self.epoch and e.get('quests')=={'1':1}
                and e.get('complete') is True for e in self.report['events']),'Actual current task state SSE required')
        self.report[action+'_receipt']=op;self.snapshot(action+'_terminal',after);self.shot(action+'-terminal')
        self.panel('npc-panel');self.click('#npc-close',CLOSE,after)
        closed=self.wait(lambda v:not v['npc_session']['dialog'] and not v['npc_session']['pending'])
        self.inspect(closed)

    def refresh(self):
        before=self.inspect(self.state());self.collect();count=len(self.report['requests']);self.snapshot('before_refresh',before)
        self.page.reload(wait_until='domcontentloaded');self.page.wait_for_function('() => window.worldPreview?.live.ready',timeout=20000)
        after=self.inspect(self.state());self.observe();self.view(after)
        require(len(self.report['requests'])==count and before['transport']==after['transport']
            and relevant_counts(before)==relevant_counts(after) and before['quest_action']==after['quest_action']
            and before['world']['map_collision']['entry_generation']==after['world']['map_collision']['entry_generation'],
            'Same-session hardrefresh must retain exact receipt/entry and send zero POST')
        self.panel('quest-panel');self.page.wait_for_function('() => document.getElementById("quest-action-status").textContent.includes("进行中")')
        self.report['same_session_refresh_zero_POST']=True;self.snapshot('after_refresh',after);self.shot('quest-refreshed')

    def recover(self):
        before=self.inspect(self.state());self.snapshot('before_resync',before);self.collect()
        prior=deepcopy(before['quest_action']['operation']);previous_close=dict(epoch=self.attempt,complete=True,roles=['login','manager','zone'])
        self.before=before;self.armed=RESYNC;self.recover_pending=True
        result=self.page.evaluate('epoch => worldPreview.live.post("/api/resync",{epoch})',self.epoch)
        require(self.armed is None and result==dict(resyncing=True,epoch=self.epoch),'Unknown own resync outcome')
        s=self.wait(lambda v:v['epoch']==self.epoch+1 and v['ready'],timeout=55)
        require(s['retry']==self.retry+1 and s['transport']['last_close']==previous_close
            and s['world']['map_collision']['entry_generation']>before['world']['map_collision']['entry_generation'],
            'One owned close and fresh entry required')
        prior_receipt(prior,s)
        allowed=navigation(before,npc(before)['cell'],pacing=True)['reported_path']
        require(s['world']['player']['cell'] in allowed,'Fresh saved position must lie on actual reported native segment')
        self.epoch=self.attempt=s['epoch'];self.retry=s['retry'];self.moves=self.menus=self.updates=0;self.recover_pending=False
        self.entry(s)
        s=self.wait(lambda v:any(e.get('kind')==5 and e.get('resource')==210 for e in v['world']['entities'].values()),timeout=10)
        self.inspect(s);npc(s,near=True);self.panel('quest-panel')
        self.page.wait_for_function('() => questActionUI.previousOperation?.prior_session===true && document.getElementById("quest-action-status").textContent.includes("进行中")')
        self.report['recovery']=dict(prior_connection_close=previous_close,public_epoch=self.epoch,
            new_entry_cell=s['world']['player']['cell'],new43_preserves_task=True,prior_receipt_unchanged=True,no_old_POST_replay=True)
        self.snapshot('after_owned_recovery',s);self.shot('quest-recovered')

    def normal(self):
        self.page.goto(ORIGIN+'/',wait_until='domcontentloaded')
        self.page.wait_for_function('() => !!window.worldPreview && !!window.gameplay && !!window.characterSelectionUI && !!window.questActionUI')
        s=self.state();offline(s,165);self.snapshot('fresh_gateway',s)
        self.click('#character-login',LOGIN,s);s=self.wait(lambda v:v['phase']=='selecting',timeout=45)
        expected_post(SELECT,s,self.epoch,{});self.snapshot('actual_roster',s)
        self.page.wait_for_function('() => !!worldPreview.live.source');self.observe()
        self.page.locator('#character-selection input[type="radio"][value="2"]').check()
        self.click('#character-selection button:has-text("进入游戏")',SELECT,s)
        s=self.wait(lambda v:v['ready'],timeout=45);self.entry(s,initial=True)
        s=self.wait(lambda v:any(e.get('kind')==5 and e.get('resource')==210 for e in v['world']['entities'].values()),timeout=10)
        self.inspect(s);n=npc(s);goal=[n['cell'][0]+6,n['cell'][1]]
        for _ in range(MAX_MOVES):
            self.walk(goal)
            try:npc(self.inspect(self.state()),near=True)
            except AssertionError:continue
            break
        else:raise AssertionError('No reported_near within finite movement budget')
        self.report['npc']=deepcopy(npc(self.state(),near=True));self.snapshot('near_current210',self.state())
        for choice in (1,2,3,4,5):self.read_menu(choice)
        self.preview(6,cancel=True);self.preview(6);self.act(6)
        self.read_menu(1);self.preview(12);self.act(12)
        self.refresh();self.recover()
        before=self.inspect(self.state());self.collect();self.snapshot('before_normal_close',before)
        identity=dict(attempt=self.attempt,public=self.epoch,zones=1,retry=self.retry);self.report['close_identity']=identity
        self.click('#live-disconnect',LOGOUT,before);final=self.wait(lambda v:v['phase']=='offline',cleanup=True)
        offline(final,self.epoch+1,attempt=self.attempt,zones=1,retry=self.retry)
        self.owned=False;self.report.update(ended_offline=True,normal_close_verified=True,terminal_state=final)
        require(self.budget.counts=={LOGIN:1,SELECT:1,MOVE:len(self.report['walks']),OPEN:2,CHOICE:4,ACTION:2,CLOSE:2,RESYNC:1,LOGOUT:1}
            and 1<=len(self.report['walks'])<=12 and not self.report['errors'] and not self.budget.poisoned,'Exact bounded successful request sequence required')
        self.frozen();self.report.update(status='passed',source_hashes_stable=True,protected_assets_unchanged=True,quest1_in_progress=True,full_quest_loop=False)


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for n in ('print-source-digest','preflight-only','execute-quest-live','exclusive-root-lease'):p.add_argument('--'+n,action='store_true')
    for n in ('source-commit','source-digest','loaded-gateway-commit','offline-state','offline-state-sha256','root-lease','root-lease-sha256','output'):p.add_argument('--'+n)
    p.add_argument('--before-epoch',type=int,default=165);p.add_argument('--gateway-pid',type=int);a=p.parse_args(argv)
    if a.print_source_digest:print(digest(hashes()));return 0
    require(all(getattr(a,n.replace('-','_')) is not None for n in ('source-commit','source-digest','loaded-gateway-commit','offline-state','offline-state-sha256','root-lease','root-lease-sha256','gateway-pid')),'Complete root attestations required')
    source,reference=preflight(a)
    if a.preflight_only:print(json.dumps(dict(status='offline_preflight_passed',source_digest=digest(source),before_epoch=165)));return 0
    require(a.execute_quest_live and a.output,'Explicit execution and fresh output required')
    out=(ROOT/a.output).resolve();require(out.is_relative_to((ROOT/'var').resolve()) and out!=(ROOT/'var').resolve() and not out.exists(),'Fresh var output required')
    out.mkdir(parents=True,exist_ok=False);run=Run(a,source,reference,out);run.save();result=run.execute()
    print(json.dumps({k:run.report.get(k) for k in ('status','ended_offline','root_action_required','error')}));return result


if __name__=='__main__':raise SystemExit(main())
