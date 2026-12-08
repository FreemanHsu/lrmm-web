"""T612 finite root-only 017 -> 059 -> 023 traversal and owned recovery.
Offline import/help/digest/preflight. Execution requires frozen root attestations.
Reuses T609 full PetView, actual75, event capture and normal browser helpers.
"""
import argparse
import base64
from copy import deepcopy
import json
from pathlib import Path
import re
import subprocess
import sys
import time
from urllib.parse import unquote, urlsplit
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_quest2_017_live as q
ROOT=q.ROOT
require,digest,sha,read,head,safe_error=q.require,q.digest,q.sha,q.read,q.head,q.safe_error
cross_entry_pets,validate_pet,movement,entry_events=q.cross_entry_pets,q.validate_pet,q.movement,q.entry_events
ORIGIN=q.ORIGIN
LOGIN,SELECT,MOVE,RESYNC,LOGOUT=q.LOGIN,q.SELECT,q.MOVE,q.RESYNC,q.LOGOUT
POSTS={LOGIN,SELECT,MOVE,RESYNC,LOGOUT}
MAX_MOVES=160
FIELDS=q.FIELDS
PROFILE=q.PROFILE
GATES={'017':(101,[193,204,24,27],'059'),'059':(101,[25,26,62,71],'023')}
REPORT='docs/evidence/t609-quest2-017-live-02/report.json'
OFFLINE='docs/evidence/t609-offline-final-state.json'
PROOF='docs/evidence/t609-root-verification.json'
SAVE='docs/evidence/t610-root-verification.json'
PINS={
 REPORT:'dbe25bdd1279cb08421c86b48cf088f1475e4e8347b41030525ee59518fcef12',
 OFFLINE:'e0f9994d846f7820958158ff540ae8901fd2554016d36882b16f9e7229aef238',
 PROOF:'c238e8c4177e6278437bea15329b84b1a127a23b16cc037f2eee1f6dc36f1503',
 SAVE:'da7ef47765c1c857dee96e9b7b96a5210afd94f3898b8c513e3f697ffd1adf15',
 'docs/tasks/T373-pet-reentry-timer.md':q.PINS['docs/tasks/T373-pet-reentry-timer.md'],
 'docs/evidence/t604-route-assets-source.json':'e9d37ad4f454147d62092adb20602b719be2df16f848caada13514f0519d528e'}

FAILED_REPORT='docs/evidence/t612-quest2-leaf-route-live-01/report.json'
CANCEL_OFFLINE='docs/evidence/t612-offline-final-state-01.json'
CANCEL_PROOF='docs/evidence/t612-root-cancel-01.json'
CANCEL_PINS={
 FAILED_REPORT:'58904699e9fdb160efa2c177ef946356e61a32f2e3d05bb1af79ae2a3ee041f4',
 CANCEL_OFFLINE:'bf0767ce0bbf70c5cec88ed994dfe803d118b7dbafd14604cca11fa13a3cd6f0',
 CANCEL_PROOF:'f232ff57db6feecff7ed686983632e5a3e46f3bb3cc98658d10f8fbd3e95b81a'}


def cancelled_login_evidence():
    """Only the pinned failed205 and root-cancelled206 authorize offline207.
    This is historical evidence, never permission to follow an automatic retry.
    """
    require(all(sha(ROOT/p)==v for p,v in CANCEL_PINS.items()),'Pinned failed login/root cancellation evidence changed')
    r,t,c=[read(ROOT/p) for p in (FAILED_REPORT,CANCEL_OFFLINE,CANCEL_PROOF)]
    require(r['tool']=='T612' and r['status']=='failed' and r['actual_game_server'] is True
        and r['synthetic_events'] is False and not r['ended_offline'] and r['root_action_required'] is True
        and r['error']==dict(type='AssertionError',message='Unexpected automatic recovery')
        and r['budget']==dict(counts={LOGIN:1},poisoned=True) and not r['walks'] and not r.get('entries')
        and r['requests']==[dict(path=LOGIN,body=dict(select_character=True),attempt=205,public_epoch=204,
            dispatch_may_have_executed=True,dispatch_check_atomic=False)],
        'Original failed report must prove login only, no selected character or gameplay')
    failed=r['terminal_state']
    require(failed['epoch']==205 and failed['retry']==1 and failed['world'] is None
        and failed['transport']['last_close']==dict(epoch=205,complete=True,roles=['login','manager'])
        and failed['transport']['zone_connections']==0 and not failed['transport']['handoffs']
        and not failed['transitions'], 'Failed attempt must have no Zone or map entry')
    require(c['path']=='/api/characters/cancel' and c['body']==dict(epoch=206,selection_id=3)
        and c['result']==dict(offline=True,epoch=207), 'Exact root-owned selection cancellation required')
    offline(t,207,attempt=206,zones=0,retry=1)
    for v in (failed,t):
        require(not any(k.startswith('zone:') and n for k,n in v['packet_counts'].items())
            and not v['packet_counts'].get('manager:send:6',0), 'No Zone or character selection permitted in cancellation proof')
    return CANCEL_PINS[CANCEL_OFFLINE]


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
const m=v.motion,start=p(m.cell),old=p(m.target),goal=p(v.goal),bounds=[0,255,0,255],gateBox=v.map==='017'?[193,204,24,27]:v.map==='059'?[25,26,62,71]:null;
const allowed=c=>c.x>=bounds[0]&&c.x<=bounds[1]&&c.y>=bounds[2]&&c.y<=bounds[3]
 &&(meta.readUInt16LE(2*(c.x*256+c.y))<100||v.gate===101&&gateBox&&c.x>=gateBox[0]&&c.x<=gateBox[1]&&c.y>=gateBox[2]&&c.y<=gateBox[3]&&meta.readUInt16LE(2*(c.x*256+c.y))===101);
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
        goal=goal,map=c['map'],gate=gate,approach=False)
    result=json.loads(subprocess.check_output(['node','-e',NAV],input=json.dumps(data),cwd=ROOT,text=True,stderr=subprocess.PIPE,timeout=5))
    require(0 <= result['remaining_ms'] <= 12000, 'Bounded pacing required')
    if not pacing:
        require(2 <= len(result['path']) <= 17 and result['path'][0] == result['planning_cell']
            and result['path'][-1] == result['target'] and result['target'] not in result['reported_path'], 'New finite path required')
    return result

def assets(reference,s,*,cross_entry=False):
    w=s['world'];a=deepcopy(reference);b={k:deepcopy(w[k]) for k in FIELDS}
    require(w['map'] in ('017','059','023') and all(w[k] is True for k in FIELDS[-3:])
        and not w['pickup_pending'] and not w['combat']['target'] and len(s['latest'])==1
        and s['latest'][0]['slot']==0 and w['quests']=={'1':2,'2':1},'Complete peaceful task2 assets required')
    if cross_entry:
        cross_entry_pets(a['pets'],b['pets']);a['pets']=deepcopy(b['pets'])
    for v in (a,b):
        v.pop('map');v['player'].pop('cell');v['player'].pop('entity_id')
    require(digest(a)==digest(b),'Protected complete inventory/pets/hero/skills/tasks changed')
    return w


def historical():
    require(all(sha(ROOT/p)==v for p,v in PINS.items()),'Pinned actual T609/T610/T373/T604 evidence changed')
    r,p,t,save=[read(ROOT/x) for x in (REPORT,PROOF,OFFLINE,SAVE)]
    require(r['status']=='passed' and r['actual_game_server'] and not r['synthetic_events']
        and r['ended_offline'] and r['normal_close_verified'] and r['protected_assets_verified']
        and not r['root_action_required'] and not r['errors'] and p['report_sha256']==PINS[REPORT]
        and p['terminal_sha256']==PINS[OFFLINE] and p['quest2_acceptance_confirmed']
        and p['complete_final_public_snapshot_verified'] and p['no_unresolved_economic_result']
        and save['status']=='verified_selected_task2_acceptance_save' and save['live_report_sha256']==PINS[REPORT]
        and save['inventory_gold_sql_match'] and save['task2_in_progress_saved'], 'Verified task2 acceptance and selected save required')
    offline(t,204,attempt=203,zones=1,retry=1)
    rows=[x['state'] for x in r['steps'] if x['step']=='before_normal_close'];require(len(rows)==1,'Unique final baseline required')
    s=rows[0];w={k:deepcopy(s['world'][k]) for k in FIELDS}
    require(s['epoch']==203 and w['map']=='017' and w['player']['cell']==[113,87]
        and w['player']['name']=='1707120702' and w['player']['type']==0 and w['player']['level']==10
        and w['player']['gold']==282476 and w['player']['hp']==w['player']['max_hp']==44
        and set(w['inventory']['pocket'])=={str(i) for i in range(13)} and not w['inventory']['equipment']
        and w['quests']=={'1':2,'2':1},'Exact accepted13-slot017 baseline required')
    for key,row in w['pets'].items():validate_pet(key,row)
    assets(w,s);return w


def hashes():
    source=q.hashes()
    for p in (*PINS,'tests/browser/test_quest2_accept_live.py','tests/browser/test_quest2_leaf_route_live.py',
        'tests/unit/test_quest2_leaf_route_live_driver.py','docs/tasks/T612-quest2-leaf-route-live.md'):
        source[p]=sha(ROOT/p)
    for p in CANCEL_PINS:
        if (ROOT/p).is_file():source[p]=sha(ROOT/p)
    return dict(sorted(source.items()))


def preflight(a):
    source=hashes();current=head();reference=historical()
    require(re.fullmatch('[0-9a-f]{40}',a.source_commit or '') and a.source_commit==current
        and a.loaded_gateway_commit==current and a.source_digest==digest(source),'Frozen loaded source attestation differs')
    require(type(a.before_epoch) is int and a.before_epoch in (204,207) and type(a.gateway_pid) is int
        and a.gateway_pid>1 and a.exclusive_root_lease,'Pinned offline204 or cancelled207/PID/root lease required')
    offline_sha=PINS[OFFLINE] if a.before_epoch==204 else cancelled_login_evidence()
    require(sha(Path(a.offline_state).resolve())==a.offline_state_sha256==offline_sha,'Latest pinned offline proof required')
    require(sha(Path(a.root_lease).resolve())==a.root_lease_sha256,'Root lease SHA differs')
    lease=read(Path(a.root_lease).resolve())
    expected=dict(owner='root',status='active',character='1707120702',slot=2,source_commit=current,
        loaded_gateway_commit=current,gateway_pid=a.gateway_pid,before_offline_epoch=a.before_epoch,
        offline_state_sha256=a.offline_state_sha256,account_ref='configured test account (not emitted)')
    require(all(lease.get(k)==v for k,v in expected.items()) and 'T612' in lease.get('purpose','')
        and isinstance(lease.get('expected_end'),str) and bool(lease['expected_end']),'Current exclusive root lease required')
    return source,reference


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


def audit(s,*,moves,gates):
    t=transport(s);entries=gates+1;zones=t['zone_connections'];c=s['packet_counts']
    expected={'login:send:10':1,'login:send:21':1,'login:send:27':1,'manager:send:0':1,
        'manager:send:2':1,'manager:send:6':1,'zone:send:100':zones,'zone:send:105':entries,'zone:send:114':moves}
    require(type(c.get('zone:send:None',0)) is int and 0<=c.get('zone:send:None',0)<=30,'Separate original heartbeat budget exceeded')
    for k,v in c.items():
        if ':send:' in k and v and k!='zone:send:None':require(k in expected and v==expected[k],'Unexpected transport write')
    expected.update({'zone:receive:101':zones,'zone:receive:102':entries,'zone:receive:103':6*entries,
        'zone:receive:104':entries,'zone:receive:67':entries,'zone:receive:117':moves,
        'zone:receive:176':gates,'zone:receive:177':zones-1,'zone:receive:66':0,'zone:receive:133':0,'zone:receive:167':0})
    for k,v in expected.items():require(c.get(k,0)==v,'Exact movement/entry/auth/no-economic counts required')


class Budget:
    def __init__(self):self.counts={};self.poisoned=False
    def claim(self,path,body,expected):
        try:
            require(path in POSTS and digest(body)==digest(expected) and not self.counts.get(LOGOUT),'Unexpected or changed POST')
            n=self.counts.get(path,0)
            if path==LOGOUT:require(self.counts.get(LOGIN)==1 and body=={},'Only owned login may close')
            else:
                require(not self.poisoned,'Unknown outcome: cleanup only')
                if path==LOGIN:require(not self.counts,'One login only')
                elif path==SELECT:require(self.counts.get(LOGIN)==1 and n==0 and not self.counts.get(RESYNC),'One slot selection only')
                else:
                    require(self.counts.get(SELECT)==1 and not self.counts.get(RESYNC),'No business replay after recovery')
                    require(path==MOVE and n<MAX_MOVES or path==RESYNC and n==0,'Finite moves and one recovery')
            self.counts[path]=n+1
        except Exception:self.poisoned=True;raise


def expected_post(path,s,epoch,body,plan=None):
    require(path in POSTS,'No NPC/economic/combat/pet/pickup operation')
    return q.expected_post(path,s,epoch,body,plan)


class Run(q.Run):
    def __init__(self,a,source,reference,out):
        super().__init__(a,source,reference,out)
        self.budget=Budget();self.gates=0;self.cross_pending=False;self.gate_before=None;self.entry_pending=True
        self.current_map='017';self.end=time.monotonic()+900
        self.report.update(tool='T612',limits=['Only017->059->023 actual gates, bounded movement and one owned resync.',
            'No NPC opens, economic operations, pets, combat, pickups, SQL or rule changes.',
            'Simulation plans only; actual75 and fresh66 establish authority.197 may be absent.',
            'Root attests source/PID/lease; no live execution by offline author.'])
    def unresolved(self):return False
    def frozen(self):
        require(head()==self.args.source_commit and hashes()==self.source,'Frozen source changed')
        require(sha(Path(self.args.root_lease).resolve())==self.args.root_lease_sha256
            and sha(Path(self.args.offline_state).resolve())==self.args.offline_state_sha256,'Lease/offline changed')
        require(all(sha(ROOT/'web'/p)==v for p,v in self.report['static_sha256'].items()),'Loaded static changed')
    def inspect(self,s):
        require(not self.report['errors'] and time.monotonic()<self.end,'Browser error/deadline; cleanup only')
        require(s['mode']=='standalone' and s['epoch']==self.epoch and s['retry']==self.retry
            and s['phase']=='online' and s['ready'] is True and s['connected'] is True and s['pending'] is None
            and s['world']['map']==self.current_map,'Exact owned ready context required')
        assets(self.reference,s);collision(s);audit(s,moves=self.moves,gates=self.gates);return s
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
                    assets(self.reference,s,cross_entry=new)
                    wanted=GATES[self.current_map][2] if self.cross_pending and s['epoch']!=self.epoch else self.current_map
                    require(s['world']['map']==wanted,'Unexpected map; root required')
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
                        self.inspect(current)
                        if path==MOVE:require(current['latest']==self.before['latest'] and current['world']['map_collision']==self.before['world']['map_collision'],'Movement proof changed')
                expected=expected_post(path,current,self.epoch,req.post_data_json,self.plan)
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
        assets(self.reference,s,cross_entry=True);collision(s);audit(s,moves=self.moves,gates=self.gates)
        m=s['latest'][0];p=s['world']['player']
        require(m['cell']==m['target']==p['cell'] and m.get('position_valid') is True
            and not m.get('position_requires_resync') and 'request_id' not in m,'Fresh66 position required')
        if initial:require(s['world']['map']=='017' and p['cell']==[113,87],'Fresh66 must confirm saved017[113,87]')
        self.page.wait_for_function('id => (window.t609LastSeen||0)>=id',arg=s['last_event_id'],timeout=3000);self.collect()
        self.report.setdefault('entries',[]).append(entry_events(s,self.report['events']))
        self.report['pet_packet_local_differences'].append(dict(epoch=s['epoch'],pets=cross_entry_pets(self.reference['pets'],s['world']['pets'])))
        self.reference['pets']=deepcopy(s['world']['pets']);self.entry_pending=False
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
    def walk(self):
        require(self.budget.counts.get(MOVE,0)<MAX_MOVES,'160move budget exhausted')
        gate,bounds,target=GATES[self.current_map];goal=[bounds[0],bounds[2]]
        s=self.pace(goal,gate);self.plan=navigation(s,goal,gate=gate)
        self.before=s;self.gate_before=s;self.armed=MOVE;self.cross_pending=True;self.collect()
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
        if after['epoch']!=s['epoch'] or reaches:
            after=self.wait(lambda v:v['epoch']==s['epoch']+1 and v['ready'],timeout=35)
            row['transition']=transition(s,after);self.epoch=after['epoch'];self.gates+=1;self.cross_pending=False;self.current_map=target;self.entry_pending=True
            self.report.setdefault('attempt_mapping',[]).append(dict(attempt=self.attempt,public_epoch=self.epoch,zones=after['transport']['zone_connections']))
            self.entry(after)
        else:self.cross_pending=False;self.inspect(after)
        self.save()
    def recover(self):
        before=self.inspect(self.state());self.snapshot('before_resync',before);self.collect()
        count=len(self.report['requests']);old_attempt=self.attempt
        previous=dict(epoch=old_attempt,complete=True,roles=['login','manager']+['zone']*before['transport']['zone_connections'])
        self.before=before;self.armed=RESYNC;self.recover_pending=True
        result=self.page.evaluate('epoch => worldPreview.live.post("/api/resync",{epoch})',self.epoch)
        require(self.armed is None and result==dict(resyncing=True,epoch=self.epoch),'Unknown own resync outcome')
        s=self.wait(lambda v:v['epoch']==self.epoch+1 and v['ready'],timeout=55)
        require(s['retry']==self.retry+1 and s['transport']['last_close']==previous
            and s['transport']['zone_connections']==1 and not s['transport']['handoffs']
            and s['world']['map']=='023' and s['world']['player']['cell']==before['world']['player']['cell']
            and collision(s)['entry_generation']>collision(before)['entry_generation'],'Owned recovery close/full saved entry required')
        require(self.report['requests'][count:]==[r for r in self.report['requests'][count:] if r['path']==RESYNC]
            and len(self.report['requests'])==count+1,'No old move replay during recovery')
        self.epoch=self.attempt=s['epoch'];self.retry=s['retry'];self.moves=self.gates=0;self.recover_pending=False;self.entry_pending=True
        self.entry(s)
        view=self.report['views'][-1]
        require(view['epoch']==s['epoch'] and view['map']=='023' and view['pending']==0,
            'Recovered browser must isolate old map generation and pending requests')
        self.report['recovery']=dict(old_attempt=old_attempt,old_public=before['epoch'],prior_connection_close=previous,
            new_attempt=self.attempt,public_epoch=self.epoch,new43_preserves_task=True,no_old_POST_replay=True,
            old_map_requests_isolated=True)
        self.snapshot('after_owned_recovery',s)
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
            if self.recover_pending and s['epoch']==self.epoch+1:
                previous=next(x['state'] for x in reversed(self.report['steps']) if x['step']=='before_resync')
                require(s['transport']['last_close']==dict(epoch=self.attempt,complete=True,
                    roles=['login','manager']+['zone']*previous['transport']['zone_connections']),'Recovery cleanup lacks original attempt close')
                attempt=public=s['epoch'];retry=self.retry+1;gates=0
            require(s['mode']=='standalone' and s['epoch']==public and s['retry']==retry,'Cleanup withheld: ownership changed')
            if s.get('world'):
                require(s['world']['player']['name']=='1707120702' and s['world']['player']['type']==0
                    and s['world']['map']==('023' if self.recover_pending else GATES[self.current_map][2]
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
        self.owned=False;self.report.update(ended_offline=True,root_action_required=False);self.safe_save()
    def normal(self):
        self.page.goto(ORIGIN+'/',wait_until='domcontentloaded')
        self.page.wait_for_function('() => !!window.worldPreview && !!window.gameplay && !!window.characterSelectionUI')
        s=self.state();offline(s,self.args.before_epoch);self.snapshot('fresh_gateway',s)
        self.click('#character-login',LOGIN,s);s=self.wait(lambda v:v['phase']=='selecting',timeout=45)
        expected_post(SELECT,s,self.epoch,{});self.snapshot('actual_roster',s)
        self.page.wait_for_function('() => !!worldPreview.live.source');self.observe()
        self.page.locator('#character-selection input[type="radio"][value="2"]').check()
        self.click('#character-selection button:has-text("进入游戏")',SELECT,s)
        self.entry(self.wait(lambda v:v['ready'],timeout=45),initial=True)
        while self.current_map!='023':self.walk()
        s=self.inspect(self.state());self.view(s)
        rows=[deepcopy(e) for e in s['world']['entities'].values() if e.get('resource')==197]
        self.report['current197']=dict(observed=bool(rows),entities=rows,epoch=s['epoch'],basis='Current server entities only; no spawn-box inference or waiting')
        self.snapshot('current023_entities',s);self.shot('current023');self.recover()
        before=self.inspect(self.state());self.collect();self.snapshot('before_normal_close',before)
        identity=dict(attempt=self.attempt,public=self.epoch,zones=before['transport']['zone_connections'],retry=self.retry)
        self.report['close_identity']=identity;self.click('#live-disconnect',LOGOUT,before)
        final=self.wait(lambda v:v['phase']=='offline',cleanup=True)
        offline(final,self.epoch+1,attempt=self.attempt,zones=identity['zones'],retry=self.retry)
        self.owned=False;self.report.update(ended_offline=True,normal_close_verified=True,terminal_state=final)
        require(self.budget.counts=={LOGIN:1,SELECT:1,MOVE:len(self.report['walks']),RESYNC:1,LOGOUT:1}
            and 1<=len(self.report['walks'])<=MAX_MOVES and not self.report['errors'] and not self.budget.poisoned,'Exact successful finite request sequence required')
        self.frozen();self.report.update(status='passed',source_hashes_stable=True,protected_assets_verified=True,
            route_verified=True,recovery_verified=True,selected_sql_save_verified=False)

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

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for n in ('print-source-digest','preflight-only','execute-quest2-leaf-route-live','exclusive-root-lease'):p.add_argument('--'+n,action='store_true')
    for n in ('source-commit','source-digest','loaded-gateway-commit','offline-state','offline-state-sha256','root-lease','root-lease-sha256','output'):p.add_argument('--'+n)
    p.add_argument('--before-epoch',type=int,default=204);p.add_argument('--gateway-pid',type=int);a=p.parse_args(argv)
    if a.print_source_digest:print(digest(hashes()));return 0
    require(all(getattr(a,n.replace('-','_')) is not None for n in ('source-commit','source-digest','loaded-gateway-commit','offline-state','offline-state-sha256','root-lease','root-lease-sha256','gateway-pid')),'Complete root attestations required')
    source,reference=preflight(a)
    if a.preflight_only:print(json.dumps(dict(status='offline_preflight_passed',source_digest=digest(source),before_epoch=a.before_epoch)));return 0
    require(a.execute_quest2_leaf_route_live and a.output,'Explicit execution and fresh output required')
    out=(ROOT/a.output).resolve();require(out.is_relative_to((ROOT/'var').resolve()) and out!=(ROOT/'var').resolve() and out.relative_to((ROOT/'var').resolve()).parts[0].startswith('t612-') and not out.exists(),'Fresh var output required')
    out.mkdir(parents=True,exist_ok=False);run=Run(a,source,reference,out);run.save();result=run.execute()
    print(json.dumps({k:run.report.get(k) for k in ('status','ended_offline','root_action_required','error')}));return result

if __name__=='__main__':raise SystemExit(main())
