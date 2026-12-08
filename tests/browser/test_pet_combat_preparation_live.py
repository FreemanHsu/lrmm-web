"""T616 root-only normal UI: optional3704, one8115, pocket0 -> active0.
Import/help/preflight offline. Unknown delivery never authorizes replay.
One production resync follows confirmed actions; no process, SQL or config IO.
"""
import argparse
from copy import deepcopy
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import struct
import subprocess
import time
from urllib.parse import unquote,urlsplit
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('t616_transport',ROOT/'tests/browser/test_natural_leaf_live.py')
b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
from owner_pet_session import _rows
from pet_view import PetView
require,digest,sha,read,safe_error=b.require,b.digest,b.sha,b.read,b.safe_error
ORIGIN=b.ORIGIN
LOGIN,SELECT,RESYNC,LOGOUT=b.LOGIN,b.SELECT,b.RESYNC,b.LOGOUT
HEAL='/api/inventory/use-hp';SCROLL='/api/pets/revive/scroll';SUMMON='/api/pets/summon'
ACTIONS=(HEAL,SCROLL,SUMMON);POSTS={LOGIN,SELECT,RESYNC,LOGOUT,*ACTIONS};FIELDS=b.FIELDS
INPUTS=('prior_report','prior_terminal','prior_proof','root_lease','offline_state')
PRIOR_COMMIT='47fa52de7a7ac5a914789b1a7a34d9c1e5b4338b'
PRIOR_SHA='c6947f773628070eb343dc6009a66fab2964fa5803e58fff7dfe22ff7f0c95d7'
TERMINAL_SHA='3e45283cbc2c29ab3faaee95c8371261cef03224eae7caf804508b8cd8772081'
UUID=r'[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}'

def public(s):return {k:deepcopy(s['world'][k]) for k in FIELDS}
def projected(view,generation):return _rows({'row':dict(generation=generation,projection=view.public())})['row']
def packet(row):
    raw=row.get('record_hex');require(type(raw) is str and re.fullmatch('[0-9a-f]{240}',raw),'Actual full120B required')
    view=PetView.from_packet(b'\x67'+bytes.fromhex(raw))
    require(type(row.get('generation')) is int and row['generation']>0 and row==projected(view,row['generation']),'Full packet fields/aliases differ')
    return view

def historical_schema(row):
    """Only T619 new experience fields, read from unchanged historical120B."""
    expected=projected(PetView.from_packet(b'\x67'+bytes.fromhex(row['record_hex'])),row['generation'])
    additions={k:expected[k] for k in ('experience','base_experience','next_experience') if k in expected and k not in row}
    result=dict(deepcopy(row),**additions);packet(result);return result,additions

def ordinary(row,slot,item,count):
    require(row==dict(slot=slot,item=item,count=count,option=0,option_level=0,duration=0,synergy=0,synergy_level=0)
        and all(type(v) is int for v in row.values()),'Exact ordinary item required')

def prior_reference(r,t,p,report_sha,terminal_sha):
    require(report_sha==PRIOR_SHA and terminal_sha==TERMINAL_SHA and p.get('report_sha256')==report_sha
        and p.get('terminal_sha256')==terminal_sha and r.get('source_commit')==p.get('source_commit')==PRIOR_COMMIT,'Exact reviewed actual03 chain required')
    require(r.get('tool')=='T613' and r.get('status')=='partial' and r.get('actual_game_server') is True
        and r.get('real_browser') is True and r.get('synthetic_events') is False and not r['errors']
        and r['source_digest']==digest(r['source_sha256']) and all(r.get(k) is True for k in
        ('normal_close_verified','ended_offline','source_hashes_stable','protected_assets_verified'))
        and r.get('root_action_required') is False and not r['pickups'] and r.get('collection_confirmed') is False,'Actual normal partial required')
    require(p.get('status')=='verified_partial_owner_combat_health_stop' and p.get('full_other_assets_verified') is True
        and p.get('no_unresolved_economic_result') is True and p.get('normal_close') is True and p.get('offline_epoch')==222,'Current independent root review required')
    states=[v['state'] for v in r['steps'] if v['step']=='before_normal_close'];require(len(states)==1,'Unique final state required')
    s=states[0];b.offline(t,222,attempt=221,zones=1)
    require({k:v for k,v in t.items() if k!='bridge_ms'}=={k:v for k,v in r['terminal_state'].items() if k!='bridge_ms'}
        and s['epoch']==221 and s['retry']==0 and s['world']['map']=='023','Actual terminal mismatch')
    ref=public(s);p=ref['player'];require(p['name']=='1707120702' and p['type']==0 and p['level']==10
        and p['gold']==282476 and p['hp']==10 and p['max_hp']==44 and ref['quests']=={'1':2,'2':1},'Exact latest owner required')
    require(set(ref['pets'])=={'1:'+str(i) for i in range(6)} and len(ref['inventory']['pocket'])==13,'Complete pets/inventory required')
    additions={}
    for key,row in ref['pets'].items():
        ref['pets'][key],additions[key]=historical_schema(row)
        require(row['variant']==1 and row['equipment_slots']==0,'Dormant pets required')
    require(ref['pets']['1:0']['resource']==208 and ref['pets']['1:0']['level']==16,'Exact target required')
    ordinary(ref['inventory']['pocket']['12'],12,3704,1);ordinary(ref['inventory']['pocket']['2'],2,8115,10)
    return ref,additions

def hashes():
    result=b.hashes()
    for n in ('tests/browser/test_pet_combat_preparation_live.py','tests/unit/test_pet_combat_preparation_live_driver.py','docs/tasks/T616-pet-combat-preparation-live.md'):result[n]=sha(ROOT/n)
    return result

def check_start(s):
    # Root starts a fresh gateway at actual offline222; it has no inherited close.
    b.offline(s,222)

def preflight(a):
    source=hashes();current=b.head()
    require(re.fullmatch('[0-9a-f]{40}',a.source_commit or '') and a.source_commit==current==a.loaded_gateway_commit
        and a.source_digest==digest(source),'Frozen current loaded source required')
    subprocess.run(['git','merge-base','--is-ancestor','8ce3899',current],cwd=ROOT,check=True,capture_output=True)
    names=set(subprocess.check_output(['git','ls-tree','-r','--name-only',current],cwd=ROOT,text=True).splitlines())
    for name in sorted(names&source.keys()):
        raw=subprocess.check_output(['git','show',current+':'+name],cwd=ROOT)
        require(hashlib.sha256(raw).hexdigest()==source[name],'Tracked source differs from frozen commit')
    require({'tests/browser/test_pet_combat_preparation_live.py','tests/unit/test_pet_combat_preparation_live_driver.py'}<=names,'Commit driver/tests before execution')
    for n in INPUTS:require(sha(Path(getattr(a,n)).resolve())==getattr(a,n+'_sha256'),'Exact input SHA required: '+n)
    r,t,p=(read(Path(getattr(a,n)).resolve()) for n in INPUTS[:3])
    ref,additions=prior_reference(r,t,p,a.prior_report_sha256,a.prior_terminal_sha256);a.schema_additions=additions
    require(a.before_epoch==222 and type(a.gateway_pid) is int and a.gateway_pid>1 and a.exclusive_root_lease,'Actual root/PID required')
    check_start(read(Path(a.offline_state).resolve()))
    lease=read(Path(a.root_lease).resolve());expected=dict(owner='root',status='active',character='1707120702',slot=2,
        source_commit=current,loaded_gateway_commit=current,gateway_pid=a.gateway_pid,before_offline_epoch=222,
        offline_state_sha256=a.offline_state_sha256,account_ref='configured test account (not emitted)')
    require(all(lease.get(k)==v for k,v in expected.items()) and 'T616' in lease.get('purpose','') and bool(lease.get('expected_end')),'Current exclusive root lease required')
    return source,ref

def owner(s,epoch,retry):
    require(s['mode']=='standalone' and s['epoch']==epoch and s['retry']==retry and s['phase']=='online'
        and s['ready'] is True and s['connected'] is True and s['pending'] is None
        and s['transport']['zone_connections']==1 and not s['transport']['handoffs'],'Exact ready owned single-zone required')
    w=s['world'];p=w['player'];require(w['map']=='023' and p['name']=='1707120702' and p['type']==0 and p.get('status')!=1
        and type(p['hp']) is int and 0<p['hp']<=p['max_hp'] and p['hp']==p['stats'][10] and p['max_hp']==p['stats'][12]
        and all(w[k] is True for k in FIELDS[-3:]) and not w['combat']['target'] and not w['pickup_pending'],'Complete peaceful current owner required')
    require({m['slot'] for m in s['latest']}==({0,1} if '0:0' in w['pets'] else {0}),'Motion membership differs')
    require(all(m.get('position_valid') is True and not m.get('position_requires_resync') and m['cell']==m['target'] for m in s['latest']),'Stationary actual position required')

def cross_pockets(old,new):
    require(set(old)==set(new),'Pocket addresses changed');diffs={}
    for key,a in old.items():
        c=new[key];packet(a);packet(c);require(b.matches_transfer_record(a['record_hex'],c['record_hex']),'Pocket raw changed outside T37396..99')
        aa,cc=deepcopy(a),deepcopy(c)
        for row in (aa,cc):
            for k in ('generation','origin','record_hex','raw_hash'):row.pop(k)
        require(aa==cc,'Pocket functional fields changed')
        if a['record_hex']!=c['record_hex']:diffs[key]=dict(before=a['record_hex'],after=c['record_hex'])
    return diffs

def initial_assets(reference,s):
    owner(s,s['epoch'],s['retry']);a=deepcopy(reference);c=public(s);diffs=cross_pockets(a['pets'],c['pets']);a['pets']=deepcopy(c['pets'])
    for row in (a,c):
        for k in ('cell','entity_id'):row['player'].pop(k)
    if a['player'].get('status')==0 and 'status' not in c['player']:a['player'].pop('status')
    # New66 supplies actual position/HP; old combat position was tainted.
    a['player']['hp']=c['player']['hp'];a['player']['stats'][10]=c['player']['stats'][10]
    require(a==c,'Initial assets differ outside fresh66 position/entity/HP and T373 pet bytes')
    require(s['latest'][0]['cell']==s['world']['player']['cell'] and 'request_id' not in s['latest'][0],'Fresh66 position required')
    return diffs

def rows_between(before,after,events):return [e for e in events if e.get('epoch')==before['epoch'] and before['last_event_id']<e.get('id',0)<=after['last_event_id']]
def role_evidence(before,after,events):
    p=deepcopy(before['player'])
    for e in events:
        if e['type']=='vitals' and e.get('actor_kind')==3:
            require(e['index']==10 and type(e['value']) is int and 0<e['value']<=p['max_hp'],'Only nonfatal absolute owner HP may change')
            p['stats'][10]=p['hp']=e['value']
        elif e['type']=='player_stats' and e.get('actor_kind')==3:
            p['stats'][10]=e['stats'][10];p['hp']=e['hp']
            require(all(e[k]==p[k] for k in ('stats','free_points','budget','hp','max_hp')),'Other owner full stats changed')
        elif e['type']=='entity_state' and e.get('key')=='3:'+str(p['entity_id']):require(e['status']==0,'Owner death');p['status']=0
    require(p==after['player'],'Owner changed without exact current HP evidence');return p

def same_assets(before,after,events=(),*,inventory=None,pets=None):
    a=deepcopy(before);a['player']=role_evidence(before,after,events)
    if inventory is not None:a['inventory']=deepcopy(inventory)
    if pets is not None:a['pets']=deepcopy(pets)
    require(a==after,'Other complete assets changed')

def expected_post(path,s,epoch,body):
    if path in (LOGIN,SELECT,LOGOUT):return b.expected_post(path,s,epoch,body)
    owner(s,epoch,s['retry'])
    if path==RESYNC:return dict(epoch=epoch)
    w=s['world'];rid=body.get('request_id');require(type(rid) is str and re.fullmatch(UUID,rid),'Normal UI UUID required')
    if path==HEAL:
        ordinary(w['inventory']['pocket'].get('12'),12,3704,1);require(w['player']['hp']<w['player']['max_hp'],'Full HP must skip consumption')
        return dict(epoch=epoch,request_id=rid,source_slot=12,expected=deepcopy(w['inventory']['pocket']['12']))
    if path==SCROLL:
        ordinary(w['inventory']['pocket'].get('2'),2,8115,10);row=w['pets']['1:0'];packet(row)
        require(row['variant']==1 and row['resource']==208 and row['level']==16,'Exact dormant pocket0 required')
        return dict(epoch=epoch,request_id=rid,item_slot=2,pocket_slot=0,expected_item=deepcopy(w['inventory']['pocket']['2']),expected_source=deepcopy(row),expected_gold=w['player']['gold'])
    require(path==SUMMON and '0:0' not in w['pets'] and w['pets']['1:0']['variant']==0,'Revived source and empty active0 required')
    return dict(epoch=epoch,request_id=rid,pocket_slot=0,active_slot=0,expected_source=deepcopy(w['pets']['1:0']),expected_target=None)

class Budget:
    def __init__(self):self.counts={};self.ids=set();self.poisoned=False
    def claim(self,path,body,expected):
        try:
            require(path in POSTS and digest(body)==digest(expected) and not self.counts.get(path) and not self.counts.get(LOGOUT),'Unexpected or repeated request')
            if path==LOGOUT:require(self.counts.get(LOGIN)==1,'Only own login can close')
            else:
                require(not self.poisoned,'Unknown outcome: close only')
                if path==LOGIN:require(not self.counts,'Single login')
                elif path==SELECT:require(self.counts.get(LOGIN)==1,'Login first')
                else:require(self.counts.get(SELECT)==1 and not self.counts.get(RESYNC),'One entry sequence only')
                if path==SUMMON:require(self.counts.get(SCROLL)==1,'Revive before summon')
                if path in ACTIONS:
                    require(body['request_id'] not in self.ids,'Repeated request ID');self.ids.add(body['request_id'])
            self.counts[path]=1
        except Exception:self.poisoned=True;raise

def operation(s,path):return s.get('pet_revive_scroll_operation') if path==SCROLL else s['world'].get('inventory_operation' if path==HEAL else 'pet_operation')
def revived_view(row):
    v=PetView.from_packet(b'\x67'+bytes.fromhex(row['origin']['record_hex'])).revived()
    require(row==projected(v,row['generation']),'Exact A4 projection required');return v

def confirmation(before,after,body,path,events):
    owner(after,before['epoch'],before['retry']);rows=rows_between(before,after,events);a=public(before);c=public(after)
    inv=deepcopy(a['inventory']);pets=deepcopy(a['pets']);expected=dict(request_id=body['request_id'],status='confirmed')
    if path==HEAL:
        expected.update(kind='use_hp',source_slot=12,item=body['expected']);del inv['pocket']['12']
        require(any(e['type']=='inventory_delta' and e.get('slot')==12 and e.get('item') is None for e in rows)
            and any(e['type']=='vitals' and e.get('actor_kind')==3 and e.get('index')==10 for e in rows),'Actual85 clear and HP SSE required')
        required={'zone:send:132':1,'zone:receive:133':1}
    elif path==SCROLL:
        expected.update(kind='pet_revive_scroll',epoch=before['epoch'],item_slot=2,pocket_slot=0,source_generation=body['expected_source']['generation'],item_count_before=10,gold_before=a['player']['gold'])
        pets['1:0']=projected(packet(a['pets']['1:0']).revived(),a['pets']['1:0']['generation']);inv['pocket']['2']['count']=9
        require(any(e['type']=='inventory_delta' and e.get('slot')==2 and e.get('item')==inv['pocket']['2'] for e in rows),'Actual85 quantity SSE required')
        required={'zone:send:195':1,'zone:receive:164':1,'zone:receive:133':1}
        require(after.get('pet_revive_scroll_operations')==[expected],'Unique current revive history required')
    else:
        require(path==SUMMON,'Unknown action');old=pets.pop('1:0');row=c['pets'].get('0:0')
        require(row is not None and row['generation']>old['generation'],'New active0 generation required')
        view=revived_view(old).converted(0,0,()).updated_stats(row['stats'],row['synergy'])
        require(row==projected(view,row['generation']),'Exact A4/8F/BC projection required');pets['0:0']=deepcopy(row)
        expected.update(kind='pet_summon',epoch=before['epoch'],pocket_slot=0,active_slot=0,source_generation=old['generation'])
        require(any(e['type']=='owner_pets' and e.get('pets')==pets for e in rows),'Actual owner_pets SSE required')
        required={'zone:send:141':1,'zone:receive:143':1,'zone:receive:144':0}
        require(after['packet_counts'].get('zone:receive:188',0)>before['packet_counts'].get('zone:receive:188',0),'Actual full BC required')
    require(operation(after,path)==expected,'Exact authoritative current confirmed receipt required')
    event={HEAL:'inventory_operation',SCROLL:'pet_revive_scroll_operation',SUMMON:'pet_operation'}[path]
    require(any(e['type']==event and e.get('operation')==expected for e in rows),'Current terminal receipt SSE required')
    for k,v in required.items():require(after['packet_counts'].get(k,0)-before['packet_counts'].get(k,0)==v,'Actual action packet evidence missing')
    same_assets(a,c,rows,inventory=inv,pets=pets)
    return dict(receipt=deepcopy(expected),before=deepcopy(before),after=deepcopy(after),required_packet_deltas=required,
        ordering_source='Frozen production observer; aggregate counters alone do not prove ordering',raw_packet_review_required=True)

def recovery_assets(before,after,events):
    a=public(before);c=public(after);require(set(a['pets'])==set(c['pets']),'Recovery lost/duplicated pet address')
    differences=cross_pockets({k:v for k,v in a['pets'].items() if k!='0:0'},{k:v for k,v in c['pets'].items() if k!='0:0'})
    old=a['pets']['0:0'];new=c['pets']['0:0'];rows=[e for e in events if e.get('epoch')==after['epoch'] and e.get('id',0)<=after['last_event_id']]
    candidates=[e['pets']['0:0'] for e in rows if e['type']=='owner_pets' and e.get('pets',{}).get('0:0',{}).get('provenance')=='packet']
    require(candidates,'Actual new active67 SSE required');seed=candidates[0];packet(seed)
    # Exactly persist the prior actual projection, not its old dormant origin.
    raw=bytearray.fromhex(old['origin']['record_hex']);raw[0:2]=bytes((0,0));raw[30]=old['variant'];raw[61]=old['budget']
    raw[62:90]=struct.pack('<14H',*old['stats']);raw[100]=old['synergy']
    for offset,value in zip((104,110,116),old['equipment_durations']):raw[offset:offset+4]=value.to_bytes(4,'little')
    actual=bytes.fromhex(seed['record_hex'])
    require(raw[:96]==actual[:96] and raw[100:]==actual[100:],'Active new67 differs outside prior exact semantic projection/T37396..99')
    view=packet(seed)
    for e in rows:
        if e['type']!='owner_pets' or '0:0' not in e.get('pets',{}):continue
        target=e['pets']['0:0']
        if target==projected(view,seed['generation']):continue
        if target['provenance']=='stats':view=view.updated_stats(target['stats'],target['synergy'])
        elif target['provenance']=='stat_delta':
            changes=[i for i in range(14) if view.public()['view']['stats'][i]!=target['stats'][i]]
            require(len(changes)==1 and changes[0] in (10,11),'Only actual natural active HP/MP delta allowed')
            view=view.updated_stat(changes[0],target['stats'][changes[0]])
        else:raise AssertionError('Unexpected active recovery projection')
        require(target==projected(view,seed['generation']),'Active recovery evidence changed fixed fields')
    require(new==projected(view,seed['generation']) and new['hp']>0 and new['variant']==0,'Recovered active0 differs from actual evidence')
    differences['0:0']=dict(before=deepcopy(old),fresh67=deepcopy(seed),after=deepcopy(new));a['pets']=deepcopy(c['pets'])
    for v in (a,c):v['player'].pop('entity_id')
    if a['player'].get('status')==0 and 'status' not in c['player']:a['player'].pop('status')
    a['player']['hp']=c['player']['hp'];a['player']['stats'][10]=c['player']['stats'][10]
    require(a==c,'Recovery changed other complete assets/position');return differences

class Run(b.Run):
    # Inert T613 transport/SSE/auth helpers; its combat paths are not invoked.
    def __init__(self,a,source,reference,out):
        self.args,self.source,self.reference,self.out=a,source,deepcopy(reference),out
        self.epoch=self.attempt=a.before_epoch+1;self.retry=0;self.budget=Budget();self.armed=None;self.before=None
        self.page=None;self.owned=False;self.end=time.monotonic()+270;self.recover_pending=False;self.seen_events=set()
        self.canceled=set();self.last_verified=None
        self.report=dict(tool='T616',status='running',actual_game_server=True,real_browser=True,synthetic_events=False,
            source_commit=a.source_commit,source_digest=digest(source),source_sha256=source,
            loaded_gateway_commit_attested=a.loaded_gateway_commit,gateway_pid_attested=a.gateway_pid,
            input_bindings={n:dict(sha256=getattr(a,n+'_sha256')) for n in INPUTS},root_lease_sha256=a.root_lease_sha256,
            historical_schema_additions=getattr(a,'schema_additions',{}),requests=[],responses=[],reads={},static_sha256={},
            steps=[],events=[],errors=[],screenshots=[],actions=[],cancellations=[],source_verified_before=False,source_verified_after=False,
            preparation_confirmed=False,pet_summoned=False,ended_offline=False,normal_close_verified=False,root_action_required=False,
            limits=['One3704 if injured, one8115, one summon; no retry/recall/battle/move/SQL/process operations.',
                'One production resync; one extra manager0-to1 across login/recovery, 300s total including close.',
                'Root independently verifies loaded source/raw packets; active pet remains deployed.'])

    def frozen(self):
        require(b.head()==self.args.source_commit and hashes()==self.source,'Frozen source changed')
        for n in INPUTS:require(sha(Path(getattr(self.args,n)).resolve())==getattr(self.args,n+'_sha256'),'Frozen input changed')
        require(all(sha(ROOT/'web'/p)==v for p,v in self.report['static_sha256'].items()),'Static source changed')

    def response(self,response):
        path=urlsplit(response.url).path
        if path in POSTS:self.report['responses'].append(dict(path=path,status=response.status));self.safe_save()
        if response.status>=400 and path!='/favicon.ico':self.report['errors'].append(dict(source='HTTP',path=path,status=response.status))
        if path in self.report['reads'] and not path.startswith('/api/') and path!='/favicon.ico' and response.status==200:
            name=unquote(path).lstrip('/') or 'index.html'
            try:
                value=hashlib.sha256(response.body()).hexdigest();require(value==self.report['static_sha256'][name],'Actual HTTP bytes differ')
                self.report.setdefault('loaded_static_sha256',{})[name]=value
            except Exception as e:self.report['errors'].append(dict(source='static_response',error=safe_error(e)))

    def guard(self,route):
        req=route.request;u=urlsplit(req.url);path=u.path
        try:
            require(u.scheme+'://'+u.netloc==ORIGIN and not u.query and not u.fragment,'Exact loopback origin only')
            if req.method=='GET':
                if path.startswith('/api/'):require(path in ('/api/config','/api/state','/api/events'),'Forbidden GET')
                elif path!='/favicon.ico':
                    name=unquote(path).lstrip('/') or 'index.html';local=ROOT/'web'/name
                    require(local.resolve().is_relative_to((ROOT/'web').resolve()) and not local.is_symlink(),'Normal static only')
                    value=sha(local);require(self.report['static_sha256'].setdefault(name,value)==value,'Static changed')
                self.report['reads'][path]=self.report['reads'].get(path,0)+1
            else:
                require(req.method=='POST' and path in POSTS and self.armed==path,'Unarmed/forbidden POST')
                current=self.state();require(current['retry']==self.retry and current['epoch']==(222 if path==LOGIN else self.epoch),'Dispatch owner changed')
                if path==LOGIN:check_start(current)
                elif path==LOGOUT:self.close_owner(current)
                else:self.frozen()
                if path in ACTIONS:
                    require(path in self.canceled,'Preview must first cancel with zero POST')
                    self.collect();same_assets(public(self.before),public(current),rows_between(self.before,current,self.report['events']))
                    if path==SUMMON:require(any(x['path']==SCROLL for x in self.report['actions']),'Confirmed revive first')
                if path==RESYNC:require(self.report['pet_summoned'] is True,'Only confirmed preparation can recover')
                body=req.post_data_json;expected=expected_post(path,current,self.epoch,body)
                self.budget.claim(path,body,expected);self.armed=None
                if path==LOGIN:self.owned=True
                self.report['requests'].append(dict(path=path,body=deepcopy(body),attempt=self.attempt,dispatch_may_have_executed=True,
                    dispatch_check_atomic=False,state=deepcopy(current) if path in ACTIONS else None))
                self.safe_save() if path==LOGOUT else self.save()
            route.continue_()
        except Exception as e:
            self.budget.poisoned=True;self.report['errors'].append(dict(source='guard',path=path,error=safe_error(e)));self.safe_save();route.abort()

    def observe(self):
        self.page.evaluate('''() => {window.t613Events=[];window.t613Overflow=false;window.t613LastSeen=0;
          const s=new EventSource('/api/events');window.t613Observer=s;window.t613ObserverOpen=false;
          s.addEventListener('open',()=>{window.t613ObserverOpen=true});s.addEventListener('message',m=>{
          const e=JSON.parse(m.data);window.t613LastSeen=Math.max(t613LastSeen,e.id||0);
          if(!['phase','login_status','protocol','entry','wire_update','vitals','player_stats','entity_state','inventory_delta',
            'inventory_operation','pet_revive_scroll_operation','pet_operation','owner_pets','pet_notice','gold','quests_state','skills_state'].includes(e.type))return;
          if(t613Events.length>=16384){window.t613Overflow=true;return}t613Events.push(structuredClone(e));});}''')
        self.page.wait_for_function('() => window.t613ObserverOpen===true',timeout=10000)

    def sync_events(self,s):
        self.page.wait_for_function('id=>(window.t613LastSeen||0)>=id',arg=s['last_event_id'],timeout=3000);self.collect()

    def audit(self,s):
        allowed={100:1,105:1,132:0,195:0,141:0}
        for r in self.report['requests']:
            if r['attempt']==self.attempt and r['path'] in ACTIONS:allowed[{HEAL:132,SCROLL:195,SUMMON:141}[r['path']]]+=1
        for k,v in s['packet_counts'].items():
            if k.startswith('zone:send:') and k!='zone:send:None' and v:
                opcode=int(k.split(':')[-1]);require(opcode in allowed and v==allowed[opcode],'Unexpected actual Zone action')
        require(not any(s['packet_counts'].get('zone:receive:'+str(i),0) for i in (176,177,142,145,83)),'No gate/recall/removal')

    def inspect(self,s):
        self.sync_events(s);require(not self.report['errors'] and time.monotonic()<self.end,'Error/deadline: cleanup only')
        owner(s,self.epoch,self.retry);self.audit(s)
        for path in ACTIONS:
            op=operation(s,path);require(not op or op.get('prior_session') or op.get('status')=='confirmed','Unresolved action: close only')
        if self.last_verified is not None:same_assets(public(self.last_verified),public(s),rows_between(self.last_verified,s,self.report['events']))
        self.last_verified=deepcopy(s);return s

    def wait(self,predicate,timeout=20,*,cleanup=False):
        end=min(self.end+(27 if cleanup else 0),time.monotonic()+timeout)
        while time.monotonic()<end:
            s=self.state()
            if not cleanup:
                require(not self.report['errors'] and s['epoch']==self.epoch and s['retry']==self.retry,'Context changed while waiting')
                if s.get('world'):
                    for path in ACTIONS:
                        op=operation(s,path);require(not op or op.get('prior_session') or op.get('status') not in ('unconfirmed','conflict','rejected'),'Unknown/rejected action: no retry')
            if predicate(s):return s
            self.page.wait_for_timeout(100)
        raise AssertionError('Bounded wait timeout; no retry')

    def entry(self,s,*,initial=False):
        self.sync_events(s);owner(s,self.epoch,self.retry)
        for op in (102,104,67):require(s['packet_counts'].get('zone:receive:'+str(op))==1,'Fresh66/68/43 required')
        require(s['packet_counts'].get('zone:receive:103')==6,'Six fresh67 pets required')
        if initial:self.report['initial_pet_differences']=initial_assets(self.reference,s)
        self.last_verified=deepcopy(s);self.inspect(s)
        self.page.wait_for_function('e=>worldPreview.live.ready&&worldPreview.live.epoch===e&&gameplay.world===worldPreview.liveWorld',arg=self.epoch)
        self.snapshot('entry_'+str(self.epoch),s);self.shot('entry')

    def selection(self,path):
        if path==HEAL:
            self.panel('bag-panel');self.page.locator('#bag-grid [data-slot="12"]').click();confirm='#inventory-use-hp';cancel='#inventory-cancel'
        else:
            self.panel('pets-panel')
            if path==SCROLL:
                self.page.locator('#pet-revive-scroll-item').select_option('2');self.page.locator('#pet-revive-scroll-source').select_option('0')
                confirm='#pet-revive-scroll-confirm';cancel='#pet-revive-scroll-cancel'
            else:
                self.page.locator('#pet-summon-source').select_option('0');self.page.locator('#pet-summon-target').select_option('0')
                confirm='#pet-summon-confirm';cancel='#pet-summon-cancel'
        require(self.page.locator(confirm).is_enabled() and self.page.locator(cancel).is_enabled(),'Enabled normal preview required');return confirm,cancel

    def verify_ui(self,s,path):
        # Read-only production UI; wait for its own SSE delivery, independently
        # of the passive evidence observer and the authoritative GET snapshot.
        self.page.wait_for_function("""a=>{
          const eq=(x,y)=>x===y||(x&&y&&typeof x==='object'&&typeof y==='object'
            &&Object.keys(x).length===Object.keys(y).length&&Object.keys(x).every(k=>Object.hasOwn(y,k)&&eq(x[k],y[k])));
          const w=gameplay.world,op=a.kind==='heal'?w?.inventory_operation:a.kind==='scroll'?petReviveScrollUI.operation:petUI.world?.pet_operation;
          return worldPreview.live.ready&&worldPreview.live.epoch===a.epoch&&w===worldPreview.liveWorld
            &&op?.request_id===a.request_id&&op.status==='confirmed'&&eq(w.inventory,a.inventory)&&eq(w.pets,a.pets)
            &&eq(w.player,a.player)&&document.getElementById(a.status_id).textContent.includes('确认');
        }""",arg=dict(kind={HEAL:'heal',SCROLL:'scroll',SUMMON:'summon'}[path],epoch=s['epoch'],
            request_id=operation(s,path)['request_id'],inventory=s['world']['inventory'],pets=s['world']['pets'],player=s['world']['player'],
            status_id={HEAL:'inventory-status',SCROLL:'pet-revive-scroll-status',SUMMON:'pet-summon-status'}[path]),timeout=10000)

    def perform(self,path):
        s=self.inspect(self.state());self.snapshot('before_preview_'+path.rsplit('/',1)[-1],s)
        confirm,cancel=self.selection(path);self.shot('preview-'+path.rsplit('/',1)[-1]);n=len(self.report['requests']);counts=deepcopy(s['packet_counts'])
        self.page.locator(cancel).click();after=self.inspect(self.state())
        require(len(self.report['requests'])==n and all(after['packet_counts'].get(k,0)==v for k,v in counts.items() if ':send:' in k and not k.endswith(':None')),'Canceled preview sent a request')
        self.canceled.add(path);self.report['cancellations'].append(dict(path=path,zero_post=True,before=deepcopy(s),after=deepcopy(after)))
        if path==HEAL and after['world']['player']['hp']==after['world']['player']['max_hp']:
            self.report['heal_skipped']='fresh_authoritative_full_hp_after_cancel';return
        confirm,_=self.selection(path);s=self.inspect(self.state());self.snapshot('before_action_'+path.rsplit('/',1)[-1],s)
        self.click(confirm,path,s);after=self.wait(lambda v:operation(v,path) and operation(v,path)['status']=='confirmed')
        self.sync_events(after);self.audit(after);body=next(r['body'] for r in self.report['requests'] if r['path']==path)
        proof=confirmation(s,after,body,path,self.report['events']);self.verify_ui(after,path)
        self.report['actions'].append(dict(path=path,ui_verified=True,**proof))
        self.last_verified=deepcopy(after);self.inspect(after);self.snapshot('after_action_'+path.rsplit('/',1)[-1],after);self.shot('confirmed-'+path.rsplit('/',1)[-1])
        if path==SUMMON:self.report['pet_summoned']=True
        self.save()

    def recover(self):
        before=self.inspect(self.state());self.snapshot('before_resync',before);old_close=dict(epoch=self.attempt,complete=True,roles=['login','manager','zone'])
        self.before=before;self.armed=RESYNC;self.recover_pending=True;n=len(self.report['requests'])
        # The application has no dedicated resync button. This one explicit call
        # uses the production endpoint; economic actions use DOM only.
        result=self.page.evaluate('epoch=>worldPreview.live.post("/api/resync",{epoch})',self.epoch)
        require(self.armed is None and result==dict(resyncing=True,epoch=self.epoch),'Unknown resync; never repeat')
        after,auth=self.wait_auth(start_epoch=self.epoch+1,start_retry=self.retry+1,goal='online',origin_close=old_close)
        self.sync_events(after);require(after['world']['map_collision']['entry_generation']>before['world']['map_collision']['entry_generation'],'Fresh map entry required')
        differences=recovery_assets(before,after,self.report['events'])
        # Production HpItemUse does not participate in InventoryHistory; summon
        # likewise resets. Scroll retains its immutable explicit prior receipt.
        require(after['world']['inventory_operation'] is None and after['world']['inventory_previous']==before['world']['inventory_previous']
            and after['world']['pet_operation'] is None and after['pet_revive_scroll_operation']==dict(before['pet_revive_scroll_operation'],prior_session=True)
            and after['pet_revive_scroll_operations']==[],'Recovery replayed/repaired receipt')
        require([r['path'] for r in self.report['requests'][n:]]==[RESYNC],'Recovery replayed POST')
        self.epoch=self.attempt=after['epoch'];self.retry=after['retry'];self.recover_pending=False
        self.entry(after);self.snapshot('after_owned_recovery',after);self.shot('recovered-active-pet')
        self.report['recovery']=dict(fresh66_68_43=True,no_old_POST_replay=True,authentication=auth,pet_differences=differences,
            current_active_address='0:0',proves_database_atomic_save=False)

    def close_owner(self,s):
        require(s['mode']=='standalone' and s['epoch']==self.epoch and s['retry']==self.retry and not s['transport']['handoffs']
            and s['transport']['zone_connections'] in (0,1) and (s['world'] is None or s['world']['map']=='023'
            and s['world']['player']['name']=='1707120702' and s['world']['player']['type']==0),'Cleanup withheld: ownership changed')

    def cleanup(self):
        if not self.owned:return
        s=self.state();self.report['terminal_state']=deepcopy(s);self.safe_save()
        if self.budget.counts.get(LOGOUT):
            # Never send twice even when the first HTTP response was lost.
            identity=self.report['close_identity']
            final=s if s['phase']=='offline' else self.wait(lambda v:v['phase']=='offline',cleanup=True)
        else:
            proof=self.authentication_cleanup_context(s)
            if proof:self.epoch=self.attempt=proof['attempt'];self.retry=proof['retry']
            self.close_owner(s);self.snapshot('before_owned_cleanup',s)
            try:self.sync_events(s)
            except Exception as e:self.report['cleanup_event_error']=safe_error(e)
            identity=dict(attempt=self.attempt,public=self.epoch,zones=s['transport']['zone_connections'],retry=self.retry)
            self.report['close_identity']=identity;self.click('#live-disconnect',LOGOUT,s)
            final=self.wait(lambda v:v['phase']=='offline',cleanup=True)
        b.offline(final,identity['public']+1,attempt=identity['attempt'],zones=identity['zones'],retry=identity['retry'])
        self.owned=False;self.report.update(ended_offline=True,terminal_state=deepcopy(final),offline_state=deepcopy(final));self.save()

    def close_normal(self):
        before=self.inspect(self.state());self.snapshot('before_normal_close',before)
        self.report['close_identity']=dict(attempt=self.attempt,public=self.epoch,zones=1,retry=self.retry)
        self.click('#live-disconnect',LOGOUT,before);final=self.wait(lambda s:s['phase']=='offline',cleanup=True)
        b.offline(final,self.epoch+1,attempt=self.attempt,zones=1,retry=self.retry)
        self.owned=False;self.report.update(ended_offline=True,normal_close_verified=True,terminal_state=deepcopy(final),offline_state=deepcopy(final))
        self.frozen();require(not self.report['errors'] and not self.budget.poisoned,'Errors prevent acceptance')
        require({'index.html','gameplay-ui.js','pet-revive-scroll-ui.js','pet-ui.js','live-connection.js'}<=self.report.get('loaded_static_sha256',{}).keys(),'Actual UI HTTP hashes missing')
        self.report.update(source_verified_after=True,source_hashes_stable=True,protected_assets_verified=True,
            full_other_assets_verified=True,preparation_confirmed=True,status='passed');self.save()

    def normal(self):
        self.frozen();self.report['source_verified_before']=True
        self.page.goto(ORIGIN+'/',wait_until='domcontentloaded');self.page.wait_for_function('()=>!!window.worldPreview&&!!window.gameplay&&!!window.characterSelectionUI')
        s=self.state();check_start(s)
        require({k:v for k,v in s.items() if k not in ('bridge_ms','last_event_id')}=={k:v for k,v in read(Path(self.args.offline_state)).items() if k not in ('bridge_ms','last_event_id')},'Offline differs from root attestation')
        self.snapshot('fresh_gateway',s);self.observe();self.click('#character-login',LOGIN,s)
        s,auth=self.wait_auth(start_epoch=self.epoch,start_retry=self.retry,goal='selecting',timeout=45)
        self.epoch=self.attempt=s['epoch'];self.retry=s['retry'];expected_post(SELECT,s,self.epoch,{})
        self.snapshot('actual_roster',s);self.page.locator('#character-selection input[type="radio"][value="2"]').check()
        self.click('#character-selection button:has-text("进入游戏")',SELECT,s)
        s=self.wait(lambda v:v['ready'],timeout=45);self.entry(s,initial=True)
        if s['world']['player']['hp']==s['world']['player']['max_hp']:self.report['heal_skipped']='fresh_authoritative_full_hp'
        else:self.perform(HEAL)
        self.perform(SCROLL);self.perform(SUMMON);self.recover();self.close_normal()

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for n in ('print-source-digest','preflight-only','execute-pet-preparation-live','exclusive-root-lease'):p.add_argument('--'+n,action='store_true')
    for n in ('source_commit','source_digest','loaded_gateway_commit','output',*INPUTS):p.add_argument('--'+n.replace('_','-'))
    for n in INPUTS:p.add_argument('--'+n.replace('_','-')+'-sha256')
    p.add_argument('--before-epoch',type=int);p.add_argument('--gateway-pid',type=int);a=p.parse_args(argv)
    if a.print_source_digest:print(digest(hashes()));return 0
    require(all(getattr(a,n,None) is not None for n in ('source_commit','source_digest','loaded_gateway_commit','before_epoch','gateway_pid',*INPUTS,
        *(n+'_sha256' for n in INPUTS))),'Complete root/source/evidence arguments required')
    source,ref=preflight(a)
    if a.preflight_only:print(json.dumps(dict(status='offline_preflight_passed',source_digest=digest(source))));return 0
    require(a.execute_pet_preparation_live and a.output,'Explicit execution and fresh output required')
    out=(ROOT/a.output).resolve();require(out.is_relative_to((ROOT/'var').resolve()) and out.name.startswith('t616-') and not out.exists(),'Fresh var/t616 output required')
    out.mkdir(parents=True);run=Run(a,source,ref,out);run.save();result=run.execute()
    print(json.dumps({k:run.report.get(k) for k in ('status','preparation_confirmed','pet_summoned','ended_offline','root_action_required','error')}));return result

if __name__=='__main__':raise SystemExit(main())
