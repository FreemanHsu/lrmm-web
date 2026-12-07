"""T546 root-only current057/merchant90 catalog. Import/preflight are offline."""
import argparse
import asyncio
import base64
import contextlib
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import importlib.util
import io
from pathlib import Path
import subprocess
import sys
from types import ModuleType
import uuid

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('t546_prior',ROOT/'tests/browser/test_storage_pet_withdraw_recovery.py')
prior = importlib.util.module_from_spec(spec); spec.loader.exec_module(prior)
base, storage = prior.base, prior.storage
require, sha, read_json, save_json = prior.require, prior.sha, prior.read_json, prior.save_json
source_digest, commit, IDENTITY = prior.source_digest, prior.commit, prior.IDENTITY
from movement_guard import reported_near
from shop import shop_catalog, shop_catalog_request
from protocol import movement

OWN = ('tests/browser/test_shop90_catalog_current.py','tests/unit/test_shop90_catalog_current_driver.py',
       'scripts/check_shop90_catalog_current.sh','docs/tasks/T546-shop90-catalog-current.md')
REPORT = 'docs/evidence/t539-pet-withdraw-recovery-01/report.json'
PROOF = 'docs/evidence/t539-root-verification.json'
OFFLINE = 'docs/evidence/t539-offline-final-state.json'
SQL = 'docs/evidence/t541-pet-withdraw-save-01.json'
SQL_PROOF = 'docs/evidence/t541-root-verification.json'
OFFLINE_SHA = '9c62065602d15be99db84c72f68946f020e2f1315afc446df793a25e2eb4e8b4'
PINS = {REPORT:'ea1a3029ccfb0111e68bbfb8b65675d27629f51384b5c25119e0b2d516042f4b',
 PROOF:'a52a2d16df06aa6082482747f00b9af0542e367f576e113a0112a33005f58340',OFFLINE:OFFLINE_SHA,
 SQL:'34c70a22dbcbc20c4d53da560207a78c13d87e6367e9d180509e42dd40f05e58',
 SQL_PROOF:'55cda2ec18f3c445136aa871b8b6b8874025a6711e98fbc165a9b41ab0483144'}
MAX_MOVES = 16
ALLOWED_CHANGES = ['player.entity_id (new entry)','player.cell (server position)',
 'latest motion, clock, entities, NPC blocks and collision (server observations)']


def hashes():
    pending,seen,paths = [prior],set(),set()
    while pending:
        m=pending.pop()
        if id(m) in seen: continue
        seen.add(id(m)); name=getattr(m,'__file__',None)
        if not name or not Path(name).resolve().is_relative_to(ROOT): continue
        paths.add(Path(name).resolve()); pending.extend(v for v in vars(m).values() if isinstance(v,ModuleType))
    paths={p for p in paths if p.suffix=='.py' and 'tests/unit' not in str(p)}
    paths |= set((ROOT/'gateway').glob('*.py')) | {ROOT/n for n in (*OWN,*PINS,'web/navigation.js','gateway/cipher-table.json')}
    result={p.relative_to(ROOT).as_posix():sha(p) for p in sorted(paths)}
    require(all(result[n]==v for n,v in PINS.items()),'Archived pins changed'); return result


def verify_offline(s,epoch=145,close_epoch=144):
    require(type(epoch) is int and epoch==145 and type(close_epoch) is int and close_epoch==144,'Only archived145/144')
    require(s['mode']=='standalone' and s['phase']=='offline' and s['epoch']==145 and s['connected'] is False
        and s['ready'] is False and s['world'] is None and type(s['retry']) is int and s['retry']==1
        and s['transport']['zone_connections']==0 and s['transport']['last_close']==dict(epoch=144,complete=True,roles=['login','manager','zone']),
        'Complete archived offline145 required')


def baseline():
    require(all(sha(ROOT/n)==v for n,v in PINS.items()),'Archived pins changed')
    r,p,s,v=[read_json(ROOT/n) for n in (REPORT,PROOF,SQL,SQL_PROOF)]
    require(r['status']=='passed' and r['actual_game_server'] is True and r['synthetic_events'] is False
        and r['normal_close_verified'] is True and r['source_hashes_stable'] is True
        and r['commit_start']==r['commit_end']==p['source_commit']
        and p['status']=='verified_single_pet_withdraw_recovery' and p['files_sha256']['report.json']==PINS[REPORT]
        and p['registry_epoch']==145 and p['registry_state']=='ready','Actual verified T539 required')
    verify_offline(read_json(ROOT/OFFLINE)); require(r['terminal_state']==read_json(ROOT/OFFLINE),'Terminal differs')
    require(s['status']=='selected_fields_observed' and s['selected_fields_match'] is True and s['serial_continuity_match'] is True
        and v['report_sha256']==PINS[SQL] and v['normal_console_logout_verified'] is True
        and v['serial_continuity_verified'] is True and v['offline_epoch']==145 and v['stored']==[],'Accepted T541 SQL required')
    rows=[x['state'] for x in r['steps'] if x['step']=='before_normal_close']
    require(len(rows)==1 and rows[0]['epoch']==144 and rows[0]['retry']==1,'Latest full state required')
    state=rows[0]; w={k:deepcopy(state['world'][k]) for k in storage.base.FIELDS}
    require(w['map']=='057' and w['player']['cell']==[75,91] and w['player']['name']==IDENTITY['name']
        and w['player']['gold']==9100 and set(w['pets'])=={'1:'+str(i) for i in range(6)}
        and state['storage_session']['state']['catalog']==prior.pet.catalog(),'Current six pets/empty store required')
    receipt=state['storage_pet_operation']
    require(receipt['status']=='unconfirmed' and receipt['prior_session'] is True and receipt['source_observed'] is False
        and receipt['destination_observed'] is True,'Old receipt must stay unconfirmed')
    return w,deepcopy(r['protected_full_rows'])


def compare_assets(reference,value,*,initial=False):
    a,b=deepcopy(reference),deepcopy(value)
    require(b['map']=='057','Cross-map movement forbidden')
    if initial: require(b['player']['cell']==[75,91],'Initial cell changed')
    for w in (a,b):
        for k in ('entity_id','cell'): w['player'].pop(k,None)
    require(a==b,'Complete protected assets changed')


def verify_assets(b,reference,*,initial=False):
    require(prior.complete(b) and b.epoch==146 and b.retry==0 and b._selected_character==IDENTITY
        and all(b.client.character.get(k)==v for k,v in dict(**IDENTITY,type=0).items()),'Single complete slot2/type0 entry146 required')
    value={k:deepcopy(b.world[k]) for k in storage.base.FIELDS}; compare_assets(reference,value,initial=initial)
    require([p['opcode'] for p in b.entry_packets]==[0x66,*([0x67]*6),0x68],'Actual66/six67/68 required')
    require(not b.world.get('pickup_pending') and b.world['combat']['target'] is None and b.inventory_intent is None
        and set(b.latest)=={0} and b.motion_proof and not b.motion_attack_tainted,'Healthy owner position proof required')
    return value


def current_npc(b):
    rows=[e for e in b.world['entities'].values() if e.get('kind')==5 and e.get('resource')==90]
    require(len(rows)<=1,'Merchant90 ambiguous')
    if not rows: return None
    n=rows[0]
    require(type(n.get('id')) is int and 0<=n['id']<=63 and n.get('key')=='5:'+str(n['id'])
        and type(n.get('cell')) is list and len(n['cell'])==2 and all(type(c) is int for c in n['cell']), 'Invalid actual NPC90')
    return deepcopy(n)


def near(b,npc):
    return (npc is not None and b.pending is None and b.motion_proof and not b.motion_attack_tainted
        and reported_near(b.latest.get(0),npc['cell'],16,b.flags,b.width,b.height))


# Existing browser Navigation.find/findNative; stdin has no auth or config.
NAV = r"""
const fs=require('fs'),{Navigation}=require('./web/navigation.js');
const v=JSON.parse(fs.readFileSync(0,'utf8')),nav=new Navigation(v.width,v.height,Buffer.from(v.flags,'base64'));
const p=c=>({x:c[0],y:c[1]}),allowed=c=>c.x>=70&&c.x<=110&&c.y>=80&&c.y<=114;
let paths=[];
for(let d=3;d<=8;d++)for(let x=v.goal[0]-d;x<=v.goal[0]+d;x++)for(let y=v.goal[1]-d;y<=v.goal[1]+d;y++){
 if(Math.max(Math.abs(x-v.goal[0]),Math.abs(y-v.goal[1]))!==d)continue;
 const goal={x,y};if(!allowed(goal)||!nav.walkable(goal))continue;
 const path=nav.find(p(v.cell),goal);if(path.status==='ok'&&path.path.every(allowed))paths.push(path.path);
}
paths.sort((a,b)=>a.length-b.length);let result=null;
for(const path of paths){for(let i=Math.min(6,path.length-1);i>0;i--){
 const target=path[i];if(target.x===v.target[0]&&target.y===v.target[1])continue;
 const native=nav.findNative(p(v.cell),target);
 if(native.status==='ok'&&native.path.length<=9&&native.path.every(allowed)){result={target:[target.x,target.y],path:native.path.map(c=>[c.x,c.y])};break;}
}if(result)break;}
if(!result)throw Error('No bounded route');process.stdout.write(JSON.stringify(result));
"""


def plan_move(b,npc):
    m=b.latest[0]
    require(m.get('position_valid') is True and not m.get('position_requires_resync') and b.pending is None
        and b.world['map']=='057','Current authoritative motion required')
    data=dict(width=b.width,height=b.height,flags=base64.b64encode(b.flags).decode(),cell=m['cell'],target=m['target'],goal=npc['cell'] if npc else [100,104])
    raw=subprocess.check_output(['node','-e',NAV],input=base.json.dumps(data),cwd=ROOT,text=True,timeout=5,stderr=subprocess.PIPE)
    result=base.json.loads(raw)
    require(2<=len(result['path'])<=9 and result['path'][0]==m['cell'] and result['path'][-1]==result['target']
        and result['target']!=m['target'],'Bounded native route required'); return result


class Probe(base.Probe):
    def __init__(self,*args,**kwargs):
        self.entry_packets,self.observed_packets,self.walks=[],[],[]
        self.write_counts={'105':0,'114':0,'155':0}
        self.active_payload=None; self.open_attempted=False; self.move_attempts=0
        self.asset_reference=None; self.catalog_npc=None; self.request_id=None
        super().__init__(*args,**kwargs)

    def set_phase(self,phase,**data):
        if self.desired and phase in ('reconnecting','transitioning'):
            self.desired=False; self.boundary_failure=dict(reason='No automatic reconnect or map transition',epoch=self.epoch)
        return super().set_phase(phase,**data)

    async def choose_character(self,client,rows):
        require(not self.selections and self.epoch==146,'No automatic or extra login allowed')
        result=await super().choose_character(client,rows); self.install_send_guard(client); return result

    def install_send_guard(self,client):
        original=client.send_guarded
        async def guarded(payload,guard):
            def checked():
                if not guard(): return False
                require(self.client is client and not self.boundary_failure,'Stale/failed owner')
                op=payload[0] if payload else None
                require(op in (0x69,0x72,0x9b),'Forbidden guarded action; zero economic sends')
                key=str(op); require(self.write_counts[key] < {0x69:1,0x72:MAX_MOVES,0x9b:1}[op],'Lifetime send budget exhausted')
                if op==0x69: require(payload==b'\x69' and self.epoch==146,'Only entry14669')
                else:
                    require(self.active_payload==payload,'Only explicit current intent may write')
                    verify_assets(self,self.asset_reference)
                    if op==0x9b:
                        npc=current_npc(self)
                        require(self.open_attempted and npc==self.catalog_npc and near(self,npc)
                            and payload==shop_catalog_request(npc['id']),'Actual near merchant90 required')
                self.write_counts[key]+=1; return True
            return await original(payload,checked)
        client.send_guarded=guarded

    def trace(self,direction,role,opcode,size):
        if direction=='send' and role=='zone': require(opcode in (None,0x64,0x69,0x72,0x9b),'Forbidden Zone send observed')
        return super().trace(direction,role,opcode,size)

    async def on_packet(self,body,received):
        try:
            self.capture_packet(body,received)
            await base.StandaloneBridge.on_packet(self,body,received)
            if self.asset_reference is not None: verify_assets(self,self.asset_reference)
        except BaseException:
            self.desired=False; self.boundary_failure=dict(reason='Packet/protected state boundary failed',epoch=self.epoch); raise

    def capture_packet(self,body,received):
        own_move=body and body[0] in (0x75,0x76)
        if body and (body[0] in (0x66,0x67,0x68,0x9c) or own_move):
            row=dict(epoch=self.epoch,opcode=body[0],received_ms=received,size=len(body),body_hex=body.hex())
            self.observed_packets.append(row)
            if body[0] in (0x66,0x67,0x68): self.entry_packets.append(deepcopy(row))
            self.checkpoint()

    async def api_post(self,path,obj):
        require(path in ('/api/move','/api/shop/open','/api/shop/close'),'Only move/catalog API allowed')
        if hasattr(self,'frozen_check'): self.frozen_check()
        verify_assets(self,self.asset_reference); require(not self.boundary_failure,'Boundary failed')
        if path=='/api/move':
            require(not self.open_attempted and self.move_attempts<MAX_MOVES and set(obj)=={'epoch','targets'}
                and obj['epoch']==146 and len(obj['targets'])==1,'Bounded owner-only movement required')
            t=obj['targets'][0]
            require(type(t) is list and len(t)==2 and all(type(x) is int for x in t)
                and 70<=t[0]<=110 and 80<=t[1]<=114,'Outside approach box')
            self.move_attempts+=1; self.active_payload=movement(obj['targets'])
        elif path=='/api/shop/open':
            require(not self.open_attempted and set(obj)=={'epoch','request_id','npc_key','expected_resource'}
                and obj['epoch']==146 and obj['expected_resource']==90,'Exactly one catalog90 request')
            rid=obj['request_id']; require(type(rid) is str and str(uuid.UUID(rid))==rid
                and rid not in prior.OLD_IDS|{'baad66be-c3e4-4e75-b9e8-7831e691ba6e'},'Fresh UUID required')
            npc=current_npc(self); require(near(self,npc) and obj['npc_key']==npc['key'],'Actual current near NPC required')
            self.open_attempted=True; self.catalog_npc=npc; self.request_id=rid; self.active_payload=shop_catalog_request(npc['id'])
        else:
            require(self.open_attempted and obj==dict(epoch=146,request_id=self.request_id) and self.shop_session.catalog is not None,'Only received local close')
        self.checkpoint()
        try: return await base.StandaloneBridge.api_post(self,path,obj)
        finally: self.active_payload=None


def verify_catalog(b):
    rows=[p for p in b.observed_packets if p['opcode']==0x9c]
    require(len(rows)==1 and b.open_attempted,'Exactly one actual9C required')
    raw=shop_catalog(bytes.fromhex(rows[0]['body_hex'])); catalog=b.shop_session.view()['catalog']
    require(catalog is not None and all(catalog[k]==v for k,v in raw.items()) and raw['npc']==b.catalog_npc['id']
        and catalog['resource']==90 and catalog['request_id']==b.request_id and near(b,current_npc(b)),'Raw9C/current catalog differs')
    return deepcopy(catalog)


def verify_move_feedback(b, request, target, packet_start):
    motion=b.latest[0]
    rows=[p for p in b.observed_packets[packet_start:] if p['opcode']==0x75]
    require(b.pending is None and motion.get('request_id')==request['request_id']
        and request['epoch']==b.epoch==146 and motion['target']==target
        and any(bytes.fromhex(p['body_hex'])[1:5]==bytes([*motion['cell'],*target]) for p in rows),
        'Move needs matching production75 and authoritative current motion')
    return deepcopy(motion)


def verify_budget(b):
    require({k:v for k,v in b.write_counts.items() if v}==b.zone_sends and b.write_counts['105']==1 and b.write_counts['155']==1
        and b.write_counts['114']==b.move_attempts and 0<=b.move_attempts<=MAX_MOVES and len(b.selections)==1,'Exact69/72/9B budget required')


def parser():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('print-source-digest','preflight-only','exclusive-root-lease','allow-one-real-catalog','gateway-stopped'): p.add_argument('--'+n,action='store_true')
    for n in ('source-commit','source-digest','offline-state-sha256'): p.add_argument('--'+n)
    for n in ('offline-state','output'): p.add_argument('--'+n,type=Path)
    for n in ('expected-offline-epoch','expected-close-epoch','stopped-gateway-pid'): p.add_argument('--'+n,type=int)
    p.add_argument('--timeout',type=int,default=45); return p


def preflight(args,sources,head):
    require(args.exclusive_root_lease and args.allow_one_real_catalog and args.gateway_stopped and args.stopped_gateway_pid==99080,'Root lease/catalog opt-in/stopped gateway required')
    require(args.source_commit==head and args.source_digest==source_digest(sources),'Frozen source identity differs')
    for n,d in sources.items(): require(hashlib.sha256(subprocess.check_output(['git','show',head+':'+n],cwd=ROOT)).hexdigest()==d,'Source bytes differ from committed HEAD')
    require(1<=args.timeout<=60 and args.offline_state and args.output,'Bounded timeout/offline/output required')
    require(sha(args.offline_state)==args.offline_state_sha256==OFFLINE_SHA,'Archived offline SHA differs')
    verify_offline(read_json(args.offline_state),args.expected_offline_epoch,args.expected_close_epoch)
    reference,protected=baseline(); path=ROOT/args.output
    require(not any(p.is_symlink() for p in (path,*path.parents)),'Output symlink refused'); output=path.resolve()
    require(output.parent==ROOT/'var' and output.name.startswith('t546-') and not output.exists(),'Fresh var/t546-* required')
    return reference,protected,output


async def main(argv=None):
    argv=list(sys.argv[1:] if argv is None else argv); flags=[v.split('=',1)[0] for v in argv if v.startswith('--')]
    require(len(flags)==len(set(flags)),'Duplicate option refused'); args=parser().parse_args(argv); sources,head=hashes(),commit()
    if args.print_source_digest:
        require(argv==['--print-source-digest'],'Digest cannot execute'); print(base.json.dumps(dict(source_digest=source_digest(sources),commit=head))); return
    reference,protected,output=preflight(args,sources,head)
    if args.preflight_only: return
    output.mkdir(parents=True,exist_ok=False)
    report=dict(tool='T546',status='running',actual_game_server=True,synthetic_events=False,real_browser=False,
        started_utc=datetime.now(timezone.utc).isoformat(),commit_start=head,source_sha256_start=sources,
        source_digest=args.source_digest,prior_evidence_sha256=PINS,allowed_changes=ALLOWED_CHANGES,
        offline_input_origin='archived_t539_terminal145_not_current_HTTP',offline_state_sha256=OFFLINE_SHA,
        exclusive_root_lease_attested=True,gateway_stopped_attested=True,stopped_gateway_pid=99080,
        ended_offline=False,normal_close_verified=False,steps=[],root_action_required=True,
        limits=['Read-only catalog; no purchase qualification, economic result, new SQL or browser claim.',
        '100,104 is a search hint only; actual entity and received motion decide opening.',
        'Pacing is not arrival proof; only received motion endpoints establish range.'])
    b=None; stage='registry145'
    def checkpoint():
        if b: report.update(entry_packets=b.entry_packets,observed_packets=b.observed_packets,walks=b.walks,
            write_counts=b.write_counts,zone_sends=b.zone_sends,selections=b.selections,boundary_failure=b.boundary_failure)
        save_json(output/'report.json',report)
    def record(label): report['steps'].append(dict(step=label,state=deepcopy(b.state()))); checkpoint()
    def frozen(): require(hashes()==sources and commit()==head and sha(args.offline_state)==OFFLINE_SHA,'Frozen inputs changed')
    checkpoint()
    try:
        frozen(); report['persistent_preflight']=prior.persistent_epoch(145)
        b=Probe(output,checkpoint,protected); b.frozen_check=frozen
        require(b.epoch==145 and b.starter_reward_epoch_high_water==145 and b._starter_reward_init_error is None,'Registry initialization differs')
        stage='login146_slot2'; await b.login(select_character=True)
        await prior.wait_for(b,lambda:b.character_selection is not None,args.timeout)
        await b.select_character(dict(epoch=b.epoch,selection_id=b.character_selection['selection_id'],**IDENTITY))
        await prior.wait_for(b,lambda:prior.complete(b),args.timeout)
        b.asset_reference=deepcopy(verify_assets(b,reference,initial=True)); record('complete_entry_six_pets')
        stage='bounded_current_npc_approach'; await asyncio.sleep(.3)
        previous=None; stagnant=0
        for step in range(MAX_MOVES+1):
            verify_assets(b,reference); npc=current_npc(b)
            if near(b,npc): break
            require(step<MAX_MOVES,'Approach budget exhausted')
            before=deepcopy(b.latest[0]); stagnant=stagnant+1 if before['cell']==previous else 0
            require(stagnant<3,'No authoritative movement progress'); previous=deepcopy(before['cell']); plan=plan_move(b,npc)
            b.walks.append(dict(step=step,before=before,npc=npc,search_hint=None if npc else [100,104],plan=plan))
            packet_start=len(b.observed_packets)
            response=await b.api_post('/api/move',dict(epoch=146,targets=[plan['target']]))
            await prior.wait_for(b,lambda:b.pending is None,args.timeout)
            b.walks[-1]['response']=response
            b.walks[-1]['after']=verify_move_feedback(b,response,plan['target'],packet_start); checkpoint()
            await asyncio.sleep(1)  # Pace only; next path starts at the last received cell.
        record('authoritative_near_current_merchant90')
        stage='single_mode0_catalog'; obj=dict(epoch=146,request_id=str(uuid.uuid4()),npc_key=npc['key'],expected_resource=90)
        report['intent']=deepcopy(obj); checkpoint(); await b.api_post('/api/shop/open',obj)
        await prior.wait_for(b,lambda:b.shop_session.catalog is not None,args.timeout)
        report['catalog']=verify_catalog(b); verify_assets(b,reference); verify_budget(b); record('catalog_received')
        await b.api_post('/api/shop/close',dict(epoch=146,request_id=obj['request_id']))
        verify_assets(b,reference); report['status']='passed'
    except BaseException as error:
        report.update(status='failed',failed_stage=stage,error_type=type(error).__name__); raise
    finally:
        if b:
            await prior.cleanup_owned(b,report,record); report['terminal_state']=deepcopy(b.state())
            try:
                verify_budget(b)
                require(b.epoch==147 and b.retry==0 and b.last_connection_close==dict(epoch=146,complete=True,roles=['login','manager','zone']),'Normal close146/offline147 required')
                report['persistent_final']=prior.persistent_epoch(147); report['final_budget_verified']=True
            except BaseException as error: report.update(status='failed',final_budget_verified=False,final_error_type=type(error).__name__)
        try:
            frozen(); report.update(source_hashes_stable=True,source_sha256_end=hashes(),commit_end=commit())
        except BaseException as error: report.update(status='failed',source_hashes_stable=False,source_error_type=type(error).__name__)
        if not report['ended_offline']: report['status']='failed'
        report['root_action_required']=report['status']!='passed'; report['finished_utc']=datetime.now(timezone.utc).isoformat(); checkpoint()
    require(report['status']=='passed','Catalog/final cleanup failed')


if __name__=='__main__':
    try:
        with contextlib.redirect_stderr(io.StringIO()): asyncio.run(main())
    except (Exception,KeyboardInterrupt): sys.exit(1)
