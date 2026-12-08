"""T639 root-only finite normal-canvas 017/059/023 NPC art, refresh and recovery.
Import and unit tests are offline. Only the explicit execution CLI opens Chrome.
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
sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_quest2_return_submit_live as t
import test_quest2_leaf_route_live as route
import test_service_npc_live as art
q=t.q
ROOT=q.ROOT
require,digest,sha,read,head,safe_error=q.require,q.digest,q.sha,q.read,q.head,q.safe_error
cross_entry_pets,movement,entry_events=q.cross_entry_pets,q.movement,q.entry_events
collision,transport,transition,offline=route.collision,route.transport,route.transition,t.offline
LOGIN,SELECT,MOVE,RESYNC,LOGOUT=q.LOGIN,q.SELECT,q.MOVE,q.RESYNC,q.LOGOUT
ORIGIN=q.ORIGIN
FIELDS=q.FIELDS
POSTS={LOGIN,SELECT,MOVE,RESYNC,LOGOUT}
GATES=route.GATES
MAX_MOVES=160
REPORT='docs/evidence/t636-swap-recovery-actual01/report.json'
PROOF='docs/evidence/t636-root-verification-01.json'
PINS={REPORT:'8bf2104a214cc7629d306e8c6bde3d4447f420253afc5387e05038f376a3cdc4',
      PROOF:'912b69fa3b84aa8d497b3eeb409da7324d22579ac4226b04b170aaff3eb1c0a1'}
BASE_COMMIT='e000d79a733a5680273b2764dd00017935cae6c5'


def assets(reference,s,*,cross_entry=False):
    w=s['world'];a=deepcopy(reference);b={k:deepcopy(w[k]) for k in FIELDS}
    require(w['map'] in ('017','059','023') and all(w[k] is True for k in FIELDS[-3:])
        and not w['pickup_pending'] and not w['combat']['target'] and len(s['latest'])==1
        and s['latest'][0]['slot']==0 and w['quests']=={'1':2,'2':2},'Complete peaceful current assets required')
    own='3:'+str(w['player']['entity_id'])
    require(not any(own in (e.get('source'),e.get('target')) for e in w['combat'].get('events',[])),
        'Owner combat, even zero damage, stops run')
    require(s['quest_action']==dict(operation=None,candidate=None) and not s['npc_session']['dialog']
        and not s['npc_session']['pending'] and not s['npc_session'].get('uncertain'),'No NPC or quest operation')
    for key in ('skill_operation','shop_operation','pet_operation','inventory_operation'):
        require(w.get(key) is None,'No new asset operation')
    # A historical unconfirmed receipt is not an ACK; fresh normal login may clear it.
    prior=w.get('inventory_previous')
    require(prior is None or prior['operation']['status']=='unconfirmed','Old receipt cannot become confirmed')
    if cross_entry:
        cross_entry_pets(a['pets'],b['pets']);a['pets']=deepcopy(b['pets'])
    for v in (a,b):
        v.pop('map');v['player'].pop('cell');v['player'].pop('entity_id')
    require(digest(a)==digest(b),'Protected complete assets changed')
    return w


def historical():
    require(all(sha(ROOT/p)==v for p,v in PINS.items()),'Frozen T636 report/root proof changed')
    r,p=read(ROOT/REPORT),read(ROOT/PROOF)
    require(r['tool']=='T636' and r['status']=='passed' and r['source_commit']==BASE_COMMIT
        and r['actual_game_server'] is True and r['synthetic_events'] is False
        and all(r[k] is True for k in ('ended_offline','normal_close_verified','source_hashes_stable',
            'protected_assets_verified','recovery_verified','old_receipt_not_upgraded'))
        and p['report_sha256']==PINS[REPORT] and p['source_commit']==BASE_COMMIT
        and p['status']=='verified_actual_swap_source85_recovery' and p['actual83']==p['actual85']==1
        and all(p[k] is True for k in ('normal_close','full_other_assets_verified','recovered_full_inventory')),
        'Verified actual T636 source85 recovery required')
    offline(r['terminal_state'],252,attempt=251,zones=1,retry=1)
    rows=[x['state'] for x in r['steps'] if x['step']=='before_normal_close']
    require(len(rows)==1,'Unique complete T636 final state required');s=rows[0];w=s['world']
    require(s['epoch']==251 and w['map']=='017' and w['player']['cell']==[136,79]
        and w['player']['name']=='1707120702' and w['player']['type']==0
        and w['player']['hp']==56 and w['player']['gold']==1719915
        and w['inventory']['pocket']['3']['item']==5905 and w['inventory']['pocket']['4']['item']==5904
        and len(w['inventory']['pocket'])==12 and len(w['pets'])==6,'Exact latest saved baseline required')
    ref={k:deepcopy(w[k]) for k in FIELDS};assets(ref,s)
    return ref


def hashes():
    result=t.hashes()
    for name in (*PINS,'tests/browser/test_map023_npc_live.py','tests/unit/test_map023_npc_live_driver.py',
                 'docs/tasks/T639-map023-npc-live.md','tests/browser/test_service_npc_live.py'):
        result[name]=sha(ROOT/name)
    return dict(sorted(result.items()))


def preflight(a):
    source=hashes();current=head();reference=historical()
    require(re.fullmatch('[0-9a-f]{40}',a.source_commit or '') and a.source_commit==current
        ==a.loaded_gateway_commit and digest(source)==a.source_digest,'Frozen loaded source differs')
    require(a.before_epoch==252 and type(a.gateway_pid) is int and a.gateway_pid>1
        and a.exclusive_root_lease,'Exclusive fresh252/PID required')
    for name in ('offline_state','root_lease'):
        require(sha(Path(getattr(a,name)).resolve())==getattr(a,name+'_sha256'),'Frozen root input differs')
    offline(read(Path(a.offline_state).resolve()),252)
    lease=read(Path(a.root_lease).resolve())
    expected=dict(owner='root',status='active',character='1707120702',slot=2,
        source_commit=current,loaded_gateway_commit=current,gateway_pid=a.gateway_pid,before_offline_epoch=252,
        offline_state_sha256=a.offline_state_sha256,account_ref='configured test account (not emitted)',
        baseline_report_sha256=PINS[REPORT],baseline_proof_sha256=PINS[PROOF])
    require(all(lease.get(k)==v for k,v in expected.items()) and 'T639' in lease.get('purpose','')
        and isinstance(lease.get('expected_end'),str) and bool(lease['expected_end']),'Exact active root lease required')
    return source,reference


def navigation(s,goal,*,gate=None,pacing=False):
    if gate is not None:return route.navigation(s,goal,gate=gate,pacing=pacing)
    c=collision(s);m=s['latest'][0];elapsed=s['bridge_ms']-m['received_ms']
    require(s['pending'] is None and m.get('position_valid') is True and not m.get('position_requires_resync')
        and 0<=elapsed<=600000 and type(m['budget']) is int and 1<=m['budget']<=32,'Current motion required')
    data=dict(flags=c['flags_b64'],metadata=c['metadata_b64'],motion=m,elapsed_ms=elapsed,pacing=pacing,
        goal=goal,map=c['map'],gate=None,gate_bounds=None,approach=True)
    result=json.loads(subprocess.check_output(['node','-e',t.NAV],input=json.dumps(data),cwd=ROOT,
        text=True,stderr=subprocess.PIPE,timeout=5))
    require(0<=result['remaining_ms']<=12000,'Bounded pacing required')
    if not pacing:require(2<=len(result['path'])<=17 and result['path'][0]==result['planning_cell']
        and result['path'][-1]==result['target'] and result['target'] not in result['reported_path'],'New finite path required')
    return result


def npc(s,resource):
    require(resource in (39,223) and s['world']['map']=='023','Only current023 NPCs')
    rows=[e for e in s['world']['entities'].values() if e.get('kind')==5 and e.get('resource')==resource]
    require(len(rows)<=1,'Ambiguous current NPC identity')
    if not rows:return None
    e=rows[0]
    require(type(e['id']) is int and 0<=e['id']<=63 and e['key']=='5:'+str(e['id'])
        and type(e['entry_generation']) is int and e['entry_generation']>0,'Fresh keyed generation required')
    return deepcopy(e)


def expected_post(path,s,epoch,body,plan=None,choice=None,level=None):
    require(path in POSTS,'Forbidden business POST')
    return t.expected_post(path,s,epoch,body,plan,level=level)


class Budget:
    def __init__(self):self.counts={};self.poisoned=False
    def claim(self,path,body,expected):
        try:
            require(path in POSTS and digest(body)==digest(expected) and not self.counts.get(LOGOUT),'Unarmed or changed POST')
            n=self.counts.get(path,0)
            if path==LOGOUT:require(self.counts.get(LOGIN)==1 and body=={},'Only owned login may close')
            else:
                require(not self.poisoned,'Unknown result; cleanup only')
                if path==LOGIN:require(not self.counts,'One login')
                elif path==SELECT:require(self.counts=={LOGIN:1},'One normal selection')
                else:
                    require(self.counts.get(SELECT)==1 and not self.counts.get(RESYNC),'No movement after recovery')
                    require(n<(MAX_MOVES if path==MOVE else 1),'Finite moves/one resync')
            self.counts[path]=n+1
        except Exception:self.poisoned=True;raise


# Observe the real render loop only: wrappers always call original methods, never
# issue render/world/entity/clock mutations. Record on-canvas original atlas draws.
SPRITE_PROBE=r"""() => {
 const g=gameplay,c=g.ctx,original=g.drawEntity,draw=c.drawImage;
 if(window.t639Probe)return;
 const probe=window.t639Probe={rows:{},active:null};
 g.drawEntity=function(e){const old=probe.active;probe.active=e;
   try{return original.call(this,e)}finally{probe.active=old}};
 c.drawImage=function(...args){const e=probe.active;
   let crop=null,before=null;
   if(e?.kind===5&&[39,223].includes(e.resource)&&args.length===9&&args[0]===g.images[`npc:${e.resource}`]){
    const x=Math.max(0,Math.floor(args[5])),y=Math.max(0,Math.floor(args[6]));
    const w=Math.min(c.canvas.width,Math.ceil(args[5]+args[7]))-x,h=Math.min(c.canvas.height,Math.ceil(args[6]+args[8]))-y;
    if(w>0&&h>0){crop={x,y,w,h};before=c.getImageData(x,y,w,h).data}
   }
   const result=draw.apply(this,args);
   if(e?.kind===5&&[39,223].includes(e.resource)&&args[0]===g.images[`npc:${e.resource}`]){
    const [im,sx,sy,sw,sh,x,y,w,h]=args;
    if(args.length===9&&x+w>0&&y+h>0&&x<c.canvas.width&&y<c.canvas.height){
     const after=c.getImageData(crop.x,crop.y,crop.w,crop.h).data;
     let changed=0;for(let i=0;i<after.length;i+=4)if(after[i]!==before[i]||after[i+1]!==before[i+1]||after[i+2]!==before[i+2]||after[i+3]!==before[i+3])changed++;
     const k=`${worldPreview.live.epoch}:${e.key}:${e.entry_generation}`;
     probe.rows[k]={epoch:worldPreview.live.epoch,map:worldPreview.data.map,entity:structuredClone(e),
      atlas:im.src,complete:im.complete,width:im.naturalWidth,changed_pixels:changed,crop,args:args.slice(1),at:performance.now()};
    }
   }return result;
 };
}"""


class Run(t.Run):
    view=route.Run.view
    def __init__(self,a,source,reference,out):
        q.Run.__init__(self,a,source,reference,out)
        self.budget=Budget();self.gates=0;self.cross_pending=False;self.gate_before=None
        self.auth_cleanup_proof=None;self.current_map='017';self.end=time.monotonic()+870
        self.entry_pending=True;self.report['pet_packet_local_differences']=[]
        self.report.update(tool='T639',historical_bindings=PINS,npc_views=[],
            limits=['900s including close reserve; at most160 normal canvas moves; one RESYNC.',
                'Fresh server entities only; original np005 draws plus screenshots; no synthetic spawn.',
                'No NPC service, battle, pickup, pet or economic operation; all assets conserved.',
                'No SQL/Windows pixel equivalence/whole client completion claim.'])
    def unresolved(self):return False
    def frozen(self):
        require(head()==self.args.source_commit and hashes()==self.source,'Frozen source changed')
        for name in ('offline_state','root_lease'):
            require(sha(Path(getattr(self.args,name)).resolve())==getattr(self.args,name+'_sha256'),'Frozen root input changed')
        require(all(sha(ROOT/'web'/p)==v for p,v in self.report['static_sha256'].items()),'Loaded static changed')
    def audit(self,s):route.audit(s,moves=self.moves,gates=self.gates)
    def inspect(self,s):
        require(not self.report['errors'] and time.monotonic()<self.end,'Error/deadline; cleanup only')
        require(s['mode']=='standalone' and s['epoch']==self.epoch and s['retry']==self.retry
            and s['phase']=='online' and s['ready'] is True and s['connected'] is True and s['pending'] is None
            and s['world']['map']==self.current_map,'Exact owned ready context required')
        assets(self.reference,s);collision(s);self.audit(s);return s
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
                    if path==LOGIN:self.fresh_gateway(current)
                    elif path==SELECT:require(current['epoch']==self.epoch,'Selection ownership changed')
                    else:
                        self.inspect(current)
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
        require(self.entry_pending and s['epoch']==self.epoch,'Only expected new entry may rebind')
        assets(self.reference,s,cross_entry=True);collision(s);self.audit(s)
        m=s['latest'][0];p=s['world']['player']
        require(m['cell']==m['target']==p['cell'] and m.get('position_valid') is True
            and not m.get('position_requires_resync') and 'request_id' not in m,'Fresh66 actual position required')
        if initial:require(s['world']['map']=='017' and p['cell']==self.reference['player']['cell'],'Fresh saved017 position differs')
        self.page.wait_for_function('id=>(window.t609LastSeen||0)>=id',arg=s['last_event_id'],timeout=3000);self.collect()
        self.report.setdefault('entries',[]).append(entry_events(s,self.report['events']))
        self.report['pet_packet_local_differences'].append(dict(epoch=s['epoch'],pets=cross_entry_pets(self.reference['pets'],s['world']['pets'])))
        self.reference={k:deepcopy(s['world'][k]) for k in FIELDS};self.entry_pending=False
        self.inspect(s);self.snapshot('entry_'+str(s['epoch']),s);self.view(s);self.shot('entry-'+str(s['epoch']))
    def canvas_geometry(self,cell):
        self.page.locator('#world').scroll_into_view_if_needed()
        return self.page.evaluate(r"""cell=>{const v=worldPreview,c=document.getElementById('world'),r=c.getBoundingClientRect(),p=v.screen({x:cell[0],y:cell[1]});
          return {screen:p,rect:{x:r.x,y:r.y,width:r.width,height:r.height},canvas:{width:c.width,height:c.height},camera:{...v.camera}}} """,cell)
    def center(self,cell):
        for _ in range(12):
            v=self.canvas_geometry(cell);plan=art.drag_plan(v)
            if plan is None:return v
            count=len(self.report['requests']);self.page.mouse.move(*plan['start']);self.page.mouse.down()
            self.page.mouse.move(*plan['end'],steps=12)
            after=self.canvas_geometry(cell)
            require(all(abs(v['camera'][k]-after['camera'][k]-d)<2 for k,d in zip(('x','y'),plan['canvas_delta'])),
                'Actual camera drag required before release')
            self.page.mouse.up();require(len(self.report['requests'])==count,'Camera drag cannot send POST')
        raise AssertionError('Finite camera framing exhausted')
    def canvas_move(self,target):
        # Normal pointerup calls production command. Avoid NPC/monster/drop hit boxes.
        v=self.center(target)
        safe=self.page.evaluate(r"""cell=>{const w=worldPreview,g=gameplay,p=WorldNavigation.gridToWorld(...cell);
          return !Object.values(w.liveWorld.entities).some(e=>{const q=e.kind===5?WorldNavigation.gridToWorld(...e.cell):g.pos(e.key);
            return q&&((e.kind===5&&Math.abs(q.x-p.x)<30&&p.y>q.y-70&&p.y<q.y+15)||(e.kind===4&&Math.abs(q.x-p.x)<32&&p.y>q.y-80&&p.y<q.y+12))})
            &&!Object.values(w.liveWorld.drops).some(e=>{const q=WorldNavigation.gridToWorld(...e.cell);return Math.abs(q.x-p.x)<24&&Math.abs(q.y-p.y)<30})} """,target)
        require(safe,'Canvas target intercepted by current entity; no blind retry')
        r,c,p=v['rect'],v['canvas'],v['screen']
        with self.page.expect_response(lambda r:r.url==ORIGIN+MOVE,timeout=10000) as response:
            self.page.mouse.click(r['x']+p['x']*r['width']/c['width'],r['y']+p['y']*r['height']/c['height'])
        require(response.value.status==200,'Move response unknown')
        return response.value.json()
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
        result=self.canvas_move(self.plan['target'])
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
        self.owned=False;self.report.update(ended_offline=True,root_action_required=self.unresolved());self.safe_save()
    def nearby(self,s,cell):
        return q.reported_near(s['latest'][0],cell,16,base64.b64decode(collision(s)['flags_b64']),256,256)
    def approach(self):
        # Historical placement is a navigation hint only. No polling for respawn.
        for resource,hint in ((39,[162,81]),(223,[158,77])):
            for _ in range(24):
                s=self.inspect(self.state());e=npc(s,resource);goal=e['cell'] if e else hint
                if self.nearby(s,goal):break
                self.walk(goal)
            else:raise AssertionError('Bounded NPC-neighborhood approach exhausted')
        self.snapshot('current023_neighborhood',self.inspect(self.state()))
    def entity_projection(self,s):
        self.view(s)
        self.page.wait_for_function('id=>(worldPreview.live.lastEventId||0)>=id || (window.t609LastSeen||0)>=id',
            arg=s['last_event_id'],timeout=3000)
        v=self.page.evaluate('''() => ({epoch:worldPreview.live.epoch,
            entities:worldPreview.liveWorld.entities,remote:[...worldPreview.remoteActors.keys()],
            selected:npcUI.selected,worldMatches:gameplay.world===worldPreview.liveWorld})''')
        # NPCs are stationary; live monsters may receive movement after state read.
        require(v['worldMatches'] and v['epoch']==s['epoch']
            and sorted(v['remote'])==sorted(v['entities']), 'Remote renderer must contain only current entity keys')
        for resource in (39,223):
            actual=npc(s,resource)
            current=[e for e in v['entities'].values() if e.get('kind')==5 and e.get('resource')==resource]
            require(current==([actual] if actual else []),'UI current NPC identity differs from server')
        return v
    def show_npcs(self,label,*,select=False):
        self.page.evaluate(SPRITE_PROBE)
        for resource in (39,223):
            s=self.inspect(self.state());e=npc(s,resource)
            row=dict(label=label,resource=resource,epoch=s['epoch'],observed=e is not None,entity=e)
            self.report['npc_views'].append(row)
            if e is None:
                row['result']='not_seen_in_current_server_snapshot';self.save();continue
            self.entity_projection(s);self.center(e['cell']);count=len(self.report['requests'])
            v=self.page.evaluate(art.VIEW,resource)
            require(v['entity']==e and v['key']=='npc:'+str(resource) and v['drawn']
                and v['pack']['source']=='np005' and v['pack']['atlas']=='npc/'+str(resource)+'.png'
                and v['pack']['name']=={39:'守城队长',223:'爱卡'}[resource], 'Original current namespaced np005 required')
            self.page.wait_for_function('''n=>{const p=window.t639Probe?.rows[`${n.epoch}:${n.key}:${n.generation}`];
                return p&&p.complete&&p.width>0&&p.changed_pixels>0&&performance.now()-p.at<1000}''',
                arg=dict(epoch=s['epoch'],key=e['key'],generation=e['entry_generation']),timeout=5000)
            drawn=self.page.evaluate('n=>window.t639Probe.rows[`${n.epoch}:${n.key}:${n.generation}`]',
                dict(epoch=s['epoch'],key=e['key'],generation=e['entry_generation']))
            require(drawn['entity']==e and drawn['epoch']==s['epoch'] and drawn['map']=='023'
                and drawn['atlas']==ORIGIN+'/'+v['pack']['atlas'],'Real drawEntity/drawImage current binding required')
            if select:
                geometry=self.canvas_geometry(e['cell']);r,c,p=geometry['rect'],geometry['canvas'],geometry['screen']
                self.page.mouse.click(r['x']+p['x']*r['width']/c['width'],r['y']+(p['y']-20)*r['height']/c['height'])
                selected=self.page.evaluate('''()=>({key:npcUI.selected,disabled:document.getElementById('npc-open').disabled,
                    label:document.getElementById('npc-list').selectedOptions[0]?.textContent})''')
                require(selected['key']==e['key'] and selected['disabled'] and v['pack']['name'] in selected['label'],
                    'Normal NPC selection must preserve unopened service boundary')
                row['selection']=selected
            pixels=self.page.evaluate(art.PIXELS,resource);raw=base64.b64decode(pixels.pop('rgba'),validate=True)
            require(len(raw)==pixels['w']*pixels['h']*4,'Actual canvas crop required')
            row.update(result='original_sprite_drawn',draw=drawn,pack=v['pack'],image=v['image'],
                atlas_sha256=sha(ROOT/'web'/v['pack']['atlas']),pixels=dict(pixels,rgba_sha256=hashlib.sha256(raw).hexdigest()))
            self.shot(label+'-npc'+str(resource));require(len(self.report['requests'])==count,'Visual/selection must send zero POST')
            require(npc(self.inspect(self.state()),resource)==e,'Selected entity changed during capture');self.save()
        self.entity_projection(self.inspect(self.state()))
    def refresh(self):
        before=self.inspect(self.state());self.collect();count=len(self.report['requests']);self.snapshot('before_refresh',before)
        self.page.reload(wait_until='domcontentloaded')
        self.page.wait_for_function('()=>window.worldPreview?.live.ready&&window.gameplay?.world===worldPreview.liveWorld',timeout=20000)
        self.observe();after=self.inspect(self.state());self.entity_projection(after)
        require(len(self.report['requests'])==count and before['transport']==after['transport']
            and q.relevant_counts(before)==q.relevant_counts(after)
            and collision(before)['entry_generation']==collision(after)['entry_generation']
            and all(npc(before,r)==npc(after,r) for r in (39,223)), 'Hardrefresh zero POST/current NPC retention required')
        self.show_npcs('refresh');self.snapshot('after_refresh',after);self.report['same_session_refresh_zero_POST']=True
    def recover(self):
        before=self.inspect(self.state());self.collect();self.snapshot('before_resync',before)
        previous=dict(epoch=self.attempt,complete=True,roles=['login','manager']+['zone']*before['transport']['zone_connections'])
        self.before=before;self.armed=RESYNC;self.recover_pending=True;count=len(self.report['requests'])
        result=self.page.evaluate('epoch=>worldPreview.live.post("/api/resync",{epoch})',self.epoch)
        require(self.armed is None and result==dict(resyncing=True,epoch=self.epoch),'Unknown owned resync result')
        s,auth=self.wait_auth(start_epoch=self.epoch+1,start_retry=self.retry+1,goal='online',origin_close=previous)
        require(s['world']['map']=='023' and s['world']['player']['cell'] in t.saved_path(before)
            and collision(s)['entry_generation']>collision(before)['entry_generation'],'New66 actual saved023 native segment required')
        require([r['path'] for r in self.report['requests'][count:]]==[RESYNC],'No old POST replay')
        self.epoch=self.attempt=s['epoch'];self.retry=s['retry'];self.moves=self.gates=0
        self.recover_pending=False;self.entry_pending=True;self.entry(s)
        projection=self.entity_projection(s)
        require(projection['selected'] is None,'Old selected NPC must clear on recovery')
        self.report['recovery']=dict(old_attempt=previous['epoch'],old_public=before['epoch'],
            prior_connection_close=previous,new_attempt=self.attempt,public_epoch=self.epoch,authentication=auth,
            fresh66_six67_68_43=True,no_old_POST_replay=True,current_entity_projection=projection)
        self.show_npcs('recovered');self.snapshot('after_owned_recovery',self.inspect(self.state()))
    def normal(self):
        self.page.goto(ORIGIN+'/',wait_until='domcontentloaded')
        self.page.wait_for_function('()=>!!window.worldPreview&&!!window.gameplay&&!!window.characterSelectionUI')
        s=self.state();self.fresh_gateway(s);self.snapshot('fresh_gateway',s);self.observe()
        self.click('#character-login',LOGIN,s)
        s,auth=self.wait_auth(start_epoch=self.epoch,start_retry=self.retry,goal='selecting',timeout=45)
        self.epoch=self.attempt=s['epoch'];self.retry=s['retry'];self.snapshot('actual_roster',s)
        expected_post(SELECT,s,self.epoch,{},level=self.reference['player']['level'])
        self.page.locator('#character-selection input[type="radio"][value="2"]').check()
        self.click('#character-selection button:has-text("进入游戏")',SELECT,s)
        self.entry(self.wait(lambda v:v['ready'],timeout=45),initial=True)
        while self.current_map!='023':self.walk()
        self.approach();self.show_npcs('current',select=True);self.refresh();self.recover()
        before=self.inspect(self.state());self.collect();self.snapshot('before_normal_close',before)
        identity=dict(attempt=self.attempt,public=self.epoch,zones=before['transport']['zone_connections'],retry=self.retry)
        self.report['close_identity']=identity;self.click('#live-disconnect',LOGOUT,before)
        final=self.wait(lambda v:v['phase']=='offline',cleanup=True)
        offline(final,self.epoch+1,attempt=self.attempt,zones=identity['zones'],retry=self.retry)
        self.owned=False;self.report.update(ended_offline=True,normal_close_verified=True,terminal_state=final)
        require(self.budget.counts=={LOGIN:1,SELECT:1,MOVE:len(self.report['walks']),RESYNC:1,LOGOUT:1}
            and 1<=len(self.report['walks'])<=MAX_MOVES and not self.report['errors'] and not self.budget.poisoned,'Exact finite request sequence required')
        self.frozen();self.report.update(status='passed',source_hashes_stable=True,protected_assets_verified=True,
            route_verified=True,recovery_verified=True,selected_sql_save_verified=False,
            npc_art_complete=all(r['observed'] and r['result']=='original_sprite_drawn' for r in self.report['npc_views']))


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for name in ('print-source-digest','preflight-only','execute-map023-npc-live','exclusive-root-lease'):
        p.add_argument('--'+name,action='store_true')
    for name in ('source-commit','source-digest','loaded-gateway-commit','offline-state','offline-state-sha256',
                 'root-lease','root-lease-sha256','output'):p.add_argument('--'+name)
    p.add_argument('--before-epoch',type=int,default=252);p.add_argument('--gateway-pid',type=int);a=p.parse_args(argv)
    if a.print_source_digest:print(digest(hashes()));return 0
    require(all(getattr(a,n.replace('-','_')) is not None for n in ('source-commit','source-digest',
        'loaded-gateway-commit','offline-state','offline-state-sha256','root-lease','root-lease-sha256','gateway-pid')),
        'Complete root attestations required')
    source,reference=preflight(a)
    if a.preflight_only:print(json.dumps(dict(status='offline_preflight_passed',source_digest=digest(source))));return 0
    require(a.execute_map023_npc_live and a.output,'Explicit execution and fresh output required')
    out=(ROOT/a.output).resolve();relative=out.relative_to((ROOT/'var').resolve())
    require(relative.parts and relative.parts[0].startswith('t639-') and not out.exists(),'Fresh var/t639 output required')
    out.mkdir(parents=True,exist_ok=False);run=Run(a,source,reference,out);run.save();result=run.execute()
    print(json.dumps({k:run.report.get(k) for k in ('status','npc_art_complete','ended_offline','root_action_required','error')}));return result


if __name__=='__main__':raise SystemExit(main())
