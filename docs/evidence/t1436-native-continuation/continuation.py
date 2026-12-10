"""T1436 pure candidate. No transport/clock/credential/lease mutation.
Root authenticates/attests each actual stage and owns the account exclusively.
Historical bridge is fixed866; recall requires new genuine A/B and a natural gate.
"""
from pathlib import Path
from copy import deepcopy
from datetime import datetime,timezone,timedelta
import ast,gzip,hashlib,importlib.util,json,math,sys,tarfile
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
PIN_SHA='9198c94f2ce650b079aaf2f032ba1c9644d4dff47e2d8df05cada0a87b74eff8'
sys.dont_write_bytecode=True

def require(value,message):
    if not value:raise AssertionError(message)
def digest(data):return hashlib.sha256(data).hexdigest()
def equal(a,b):return json.dumps(a,sort_keys=True,allow_nan=False)==json.dumps(b,sort_keys=True,allow_nan=False)
def integer(v,low=0,high=2**53-1):return type(v)is int and low<=v<=high
def finite(v):return type(v)in(int,float)and math.isfinite(v)and v>=0
def hashtext(v):return type(v)is str and len(v)==64 and all(c in '0123456789abcdef'for c in v)
def utc(value):
    require(type(value)is str,'Explicit UTC string')
    t=datetime.fromisoformat(value);require(t.utcoffset()==timedelta(0),'Explicit UTC only');return t

def pair(start,end,limit):
    for v in (start,end):require(type(v)is dict and set(v)=={'utc','monotonic_ms'}and finite(v['monotonic_ms']),'Actual UTC/monotonic pair')
    wall=(utc(end['utc'])-utc(start['utc'])).total_seconds();mono=(end['monotonic_ms']-start['monotonic_ms'])/1000
    require(0<=wall<=limit and 0<=mono<=limit and abs(wall-mono)<=1,'Finite actual clock window')
    return wall

def json_bytes(data,limit):
    require(type(data)is bytes and 0<len(data)<=limit,'Bounded original bytes')
    return json.loads(data)
def raw_bytes(data,limit=8*1024*1024):
    require(type(data)is bytes and 0<len(data)<=limit and data.endswith(b'\n'),'Bounded complete raw bytes')
    rows=[json.loads(v)for v in data.splitlines()];require(all(type(r)is dict for r in rows),'Raw objects');return rows

_pin_bytes=(HERE/'pins.json').read_bytes();require(digest(_pin_bytes)==PIN_SHA,'Pinned source manifest changed')
PINS=json.loads(_pin_bytes)
def pinned(path):
    p=ROOT/path;require(p.is_file()and not p.is_symlink(),'Regular pinned source')
    data=p.read_bytes();require(digest(data)==PINS[path],'Frozen source changed: '+path);return data

def load(name,path):
    pinned(path)
    spec=importlib.util.spec_from_file_location(name,ROOT/path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
# Pure established modules only, no root wrappers/main/attest.
pinned('var/t1413/asset_guard.py')
partial=load('t1436_pinned_partial','var/t1417/partial_assets_budget_bridge.py')
g=partial.base
pinned('var/t1414/duration-source.py');pinned('var/t1414/duration-source.json')
analyzer=load('t1436_pinned_analyzer','var/t1414/analyze-budget.py')

# Reuse the entire reviewed comparator with exactly one time-branch change in
# an isolated function namespace. The old module/function remain untouched.
# Caller below is fixed to three activities and fixed historical866 only.
def _historical_comparator():
    text=pinned('var/t1417/partial_assets_budget_bridge.py').decode();tree=ast.parse(text)
    fn=deepcopy(next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='compare_entries'))
    matches=[(i,n)for i,n in enumerate(fn.body)if isinstance(n,ast.If)and ast.unparse(n.test)=='expected_active_slots == (0,)']
    require(len(matches)==1,'One frozen historical time gate')
    i,n=matches[0]
    require(len(n.body)==1 and ast.unparse(n.body[0])=='_partial_time(after, intervals, budget, current_start, current_fresh)'and len(n.orelse)==1 and 'T1411 total900 second budget' in ast.unparse(n.orelse[0]),'Exact old branch shape')
    fn.body[i:i+1]=deepcopy(n.body)
    env=dict(partial.__dict__);node=ast.fix_missing_locations(ast.Module(body=[fn],type_ignores=[]))
    exec(compile(node,'<T1436 fixed866 historical-only time adaptation>','exec'),env)
    return env['compare_entries']
_history_compare=_historical_comparator()

D='docs/evidence/t1418-remaining-two-actual01/'
def _one(report,name):
    q=[s['state']for s in report['steps']if s['step']==name];require(len(q)==1,'One complete snapshot '+name);return q[0]

def _tail(last,rows,*,end_ms):
    """Return separately derived pets/owner; never fabricate a later state."""
    require(finite(end_ms)and end_ms>=g.clock(last),'Tail clock upper bound')
    # Prefix validates original row shape/order. Validate all rows also via real
    # lifecycle frame parsing; tail bounds are explicit, not a fake snapshot.
    life=g.preparation_lifecycle(last,rows)
    tail=[r for r in rows if r['epoch']==last['epoch']and r['received_ms']>last['bridge_ms']]
    require(all(finite(r['received_ms'])and r['received_ms']<=end_ms for r in tail),'Tail beyond actual normal close')
    require(all(tail[i]['received_ms']<=tail[i+1]['received_ms']for i in range(len(tail)-1)),'Tail order')
    owner=deepcopy(last['world']['player']);events=[]
    for row in tail:
        b=bytes.fromhex(row['data'])
        require(len(b)==5 and b[0]==0xbd and b[1]<=3 and b[2]in(10,11),'Only exact natural HP/MP tail; other actual packets require separate review')
        if b[1]==3:
            owner=g.owner_packets(owner,[row],events);continue
        before=g._rows(life.snapshot()['records'])['0:'+str(b[1])]
        life.apply(b,last['epoch'],life.snapshot()['last_sequence']+1)
        after=g._rows(life.snapshot()['records'])['0:'+str(b[1])]
        require(before['stats'][b[2]]<=after['stats'][b[2]]<=after['stats'][b[2]+2],'Tail natural bounded increase only')
        g._immutable(before,after)
        events.append(dict(raw=deepcopy(row),before=deepcopy(before['stats']),after=deepcopy(after['stats'])))
    # Owner is strict across the native window; do not create a baseline from
    # unrepresented owner tail. A real change requires its own later root audit.
    require(equal(owner,last['world']['player']),'Owner tail changed without complete snapshot; stop')
    return dict(raw=deepcopy(tail),pets=g._rows(life.snapshot()['records']),events=events,complete_public_snapshot_after_tail=False)

def historical_reference():
    rb=gzip.decompress(pinned(D+'report.json.gz'));r=json_bytes(rb,128*1024*1024)
    raw=pinned(D+'packets.ndjson');rows=raw_bytes(raw);a=json.loads(pinned(D+'root-audit.json'));l=json.loads(pinned(D+'t1411-resume_pets02-lease.json'))
    source=json.loads(pinned(D+'source-sha256.json'))
    require(r['status']=='observed_requires_root_review'and not r['errors']and r['normal_close_verified']is True and r['source_hashes_stable']is True and r['ended_offline']is True,'Original866 complete run')
    require(a['status']=='root_remaining_two_summons_verified'and a['report_sha256']==l['report_sha256']==digest(rb)and a['raw_sha256']==l['raw_sha256']==r['raw_sha256']==digest(raw),'Original866 audit binding')
    require(l['status']=='released'and l['audit_sha256']==PINS[D+'root-audit.json']and a['source_count']==582 and source==r['source_sha256'],'Original866 release/source map')
    # Bounded full original archive binding. No extraction/import of its wrapper.
    payload=pinned(D+'execution-sources.tar.gz')
    import io
    with tarfile.open(fileobj=io.BytesIO(payload),mode='r:gz')as tf:
        members=tf.getmembers();require(len(members)==len(source)==582 and len({v.name for v in members})==582 and {v.name for v in members}==set(source),'Exact582 original sources')
        require(sum(v.size for v in members)<=128*1024*1024,'Bounded archive expansion')
        for v in members:
            require(v.isfile()and not Path(v.name).is_absolute()and '..'not in Path(v.name).parts,'Regular archive source')
            require(digest(tf.extractfile(v).read())==source[v.name],'Actual source member hash')
    req=r['requests'];require([q['path']for q in req]==['/api/login','/api/characters/select','/api/pets/summon','/api/pets/summon','/api/logout']and [req[i]['body']['active_slot']for i in(2,3)]==[1,2],'Only completed remaining summons')
    first,last=_one(r,'fresh_complete'),_one(r,'before_normal_close')
    g.entry_proof(first,rows)
    for slot in(1,2):
        body=req[slot+1]['body'];proof=g.validate_step(_one(r,'pet'+str(slot)+'_before'),_one(r,'pet'+str(slot)+'_candidate'),rows,body=body,baseline=first)
        require(equal(proof,a['operation_assets'][slot-1]),'Original actual operation proof')
    require(last['epoch']==866 and {k for k,v in last['world']['pets'].items()if v['storage']==0}=={'0:0','0:1','0:2'},'Original complete three-active set')
    # Archived clock end mapped using recorded same-host start; no invented
    # public snapshot at the derived time.
    end_ms=r['clock_start']['monotonic_ms']+(utc(r['observed_end_utc'])-utc(r['clock_start']['utc'])).total_seconds()*1000
    tail=_tail(last,rows,end_ms=end_ms)
    require(equal(tail['raw'],a['close_raw_tail'])and equal(tail['pets'],a['raw_tail_derived_pets'])and a['complete_public_snapshot_after_tail']is False,'Actual two-BD derived tail binding')
    require([q['data']for q in tail['raw']]==['bd000a5a33','bd000b0f01'],'Exactly the reviewed two original deltas')
    native=raw_bytes(pinned('docs/evidence/t1411-native-not-started01/native.ndjson'))
    require([q['type']for q in native]==['capture_listening','capture_stopped']and native[-1]['connections']==native[-1]['connections_completed']==0,'Old capture has no A/B')
    require(json.loads(pinned('docs/evidence/t1411-native-not-started01/lease.json'))['status']=='released','Old capture released')
    require(r['terminal_state']['epoch']==867 and r['terminal_state']['transport']['last_close']==dict(epoch=866,complete=True,roles=['login','manager','zone']),'Historical normalclose866')
    return dict(report=r,rows=rows,last=last,tail=tail,report_sha256=digest(rb),raw_sha256=digest(raw),interval=dict(start=r['observed_start_utc'],end=r['observed_end_utc'],source='pinned866_complete_online_interval'))

def historical_fresh(fresh,rows,*,current_start,current_fresh):
    """Fixed historical866 -> actual fresh, no action/ownership permission.
    Root must independently prove there were no intervening slot0 sessions.
    """
    pair(current_start,current_fresh,180);ref=historical_reference()
    intervals=[ref['interval'],dict(start=current_start['utc'],end=current_fresh['utc'],source='new_zero_business_reanchor')]
    proof=_history_compare(ref['last'],fresh,ref['rows'],rows,intervals=intervals,expected_active_slots=(0,1,2),current_start=current_start,current_fresh=current_fresh)
    # Old proof deliberately compares the actual last complete state. Tail
    # observations are authoritative separate rows, not a forged public state.
    changes=[]
    for i in range(3):
        k='0:'+str(i);old=ref['tail']['pets'][k];new=fresh['world']['pets'][k]
        require(all(old['stats'][j]==new['stats'][j]for j in range(14)if j not in(10,11))and old['synergy']==new['synergy'],'Only cross-entry active HPMP remains unresolved')
        changes.append(dict(key=k,after_actual_tail=deepcopy(old['stats']),fresh=deepcopy(new['stats']),persistence_verified=False))
    require([v['active_slot']for v in proof['budget_bridges']]==[1,2],'Only old866 pocket-origin1/2 budget3 -> new active67 zero')
    return dict(status='historical_three_active_fresh_verified',reference_report_sha256=ref['report_sha256'],reference_raw_sha256=ref['raw_sha256'],old_complete_snapshot_clock=ref['last']['bridge_ms'],old_tail=ref['tail'],comparison=proof,tail_to_fresh_vitals=changes,replay_summon_permitted=False,vital_rollback_resolved=False,root_must_prove_no_intervening_slot0_session=True)

def seal_w1(report_bytes,raw):
    """New zero-business actual W1 closure; root separately authenticates and
    freezes sources/leases. Input bytes remain unmodified, no file writes.
    """
    r=json_bytes(report_bytes,128*1024*1024);rows=raw_bytes(raw)
    require(r['status']=='observed_reanchor_requires_root_review'and r['normal_close_verified']is True and r['ended_offline']is True and r['source_hashes_stable']is True and not r['errors']and 'failure'not in r,'New zero-business W1 closed cleanly')
    require(r['raw_sha256']==digest(raw),'New W1 raw binding')
    fresh,last=_one(r,'fresh_complete'),_one(r,'before_normal_close')
    req=r['requests'];require([q['path']for q in req]==['/api/login','/api/characters/select','/api/logout']and all(type(q['http_status'])is int and q['http_status']==200 for q in req),'Only one auth/select/normal logout; zero game business')
    require(req[0]['body']=={'select_character':True}and req[2]['body']=={},'Normal select-login/logout shape')
    body=req[1]['body'];require(set(body)=={'epoch','selection_id','slot','name'}and integer(body['epoch'],1)and integer(body['selection_id'],1)and type(body['slot'])is int and body['slot']==0 and body['name']=='arlen1707','Fixed actual role choice; root owns authentication')
    start,end=r['clock_start'],r['clock_end'];pair(start,end,180)
    require(r['observed_start_utc']==start['utc']and r['observed_end_utc']==end['utc'],'Exact new experiment time anchors')
    mapping=historical_fresh(fresh,rows,current_start=start,current_fresh=r['fresh_clock'])
    require(start['monotonic_ms']<=g.clock(fresh)<=g.clock(last)<=end['monotonic_ms'],'Complete snapshots inside actual session')
    idle=g.validate_step(fresh,last,rows,baseline=fresh)
    require(all(q['epoch']==fresh['epoch']and finite(q['received_ms'])and start['monotonic_ms']<=q['received_ms']<=end['monotonic_ms']for q in rows),'All W1 RX in this actual entry/time')
    tail=_tail(last,rows,end_ms=end['monotonic_ms'])
    t=r['terminal_state'];require(t['phase']=='offline'and t['connected']is False and t['ready']is False and t['world']is None and t['pending']is None and t['latest']==[]and type(t['epoch'])is int and t['epoch']==fresh['epoch']+1 and t['retry']==fresh['retry'],'Actual W1 complete offline')
    require(t['transport']['zone_connections']==0 and t['transport']['handoffs']==[]and t['transport']['last_close']==dict(epoch=fresh['epoch'],complete=True,roles=['login','manager','zone']),'Actual W1 exact origin close')
    return dict(status='zero_business_w1_closed',report_sha256=digest(report_bytes),raw_sha256=digest(raw),historical_mapping=mapping,readonly_proof=idle,last_complete=deepcopy(last),tail=tail,clock_start=deepcopy(start),clock_end=deepcopy(end),online_interval=dict(start=start['utc'],end=end['utc'],source='new_w1_zero_business_web'),native_w1_pets={str(i):deepcopy(tail['pets']['0:'+str(i)])for i in range(3)},summons=0,recall_permitted=False)

def _utc_at(anchor,mono):
    require(finite(mono),'Finite original timestamp')
    return (utc(anchor['utc'])+timedelta(milliseconds=mono-anchor['monotonic_ms'])).isoformat()

def recall_boundary(w1_report_bytes,w1_raw,journal_bytes,plan,closure,*,now):
    """Real A/B only. Does not execute, claim auth, or grant lease ownership.
    Missing/no-gate/one-A/zero journals raise; root normally closes and records
    incomplete rather than fabricating B or authorizing this recall path.
    """
    w1=seal_w1(w1_report_bytes,w1_raw);rows=raw_bytes(journal_bytes,16*1024*1024)
    require(type(closure)is dict and set(closure)=={'owner','character','slot','game_process_absent','capture_stopped','normal_exit_control','sessions','finished_clock','root_auth_evidence_sha256','ui_evidence_sha256'},'Exact root native closure shape')
    require(closure['owner']=='root'and closure['character']=='arlen1707'and type(closure['slot'])is int and closure['slot']==0 and closure['game_process_absent']is True and closure['capture_stopped']is True and type(closure['normal_exit_control'])is int and closure['normal_exit_control']==342,'Root normal342/absent/capture contract')
    require(hashtext(closure['root_auth_evidence_sha256'])and hashtext(closure['ui_evidence_sha256']),'Root independently reviewed authentication/UI evidence hashes required')
    finish=closure['finished_clock'];pair(w1['clock_start'],finish,900);pair(w1['clock_start'],now,900)
    require(finish['monotonic_ms']<=now['monotonic_ms']and utc(finish['utc'])<=utc(now['utc']),'Boundary cannot be in future')
    require(type(plan)is dict and equal(plan.get('w1_pets'),w1['native_w1_pets'])and equal(plan.get('timer_clocks'),dict(start=w1['clock_start'],end=finish)),'Actual new W1 views/clocks, not historical866')
    sessions=closure['sessions'];require(type(sessions)is list and len(sessions)==2 and [v.get('label')for v in sessions]==['A','B'],'Two genuine A/B required; no zero sample boundary')
    require(rows[0].get('type')=='capture_listening'and sum(r.get('type')=='capture_listening'for r in rows)==1 and rows[0].get('ports')==[22005,21286,20167,20168],'One original fixed listener start')
    require(all(finite(r['at_ms'])and w1['clock_end']['monotonic_ms']<=r['at_ms']<=finish['monotonic_ms']for r in rows if 'at_ms'in r),'Native events after real W1 close and before actual finish')
    opens=[r for r in rows if r.get('type')=='connection_opening'];closes=[r for r in rows if r.get('type')=='relay_closed']
    require(all(type(v.get('port'))is int and v['port']in(22005,21286,20167,20168)for v in opens),'Fixed original capture ports only')
    require(rows[-1].get('type')=='capture_stopped'and type(rows[-1].get('connections'))is int and rows[-1]['connections']==len(opens),'Actual complete capture connection total')
    require(opens and all(integer(q.get('connection_id'))and finite(q.get('at_ms'))for q in opens+closes),'Actual connection timing/ids')
    intervals=[w1['online_interval']];seen=set();prior_end=w1['clock_end']['monotonic_ms']
    for label,session in zip(('A','B'),sessions):
        require(set(session)=={'label','zone_connection_id','connection_ids','exit_clicked_ms'},'Actual session group shape')
        ids=session['connection_ids'];cid=session['zone_connection_id'];exit_ms=session['exit_clicked_ms']
        require(type(ids)is list and ids and all(integer(i)for i in ids)and len(set(ids))==len(ids)and not seen.intersection(ids)and integer(cid)and cid in ids and finite(exit_ms),'Unique actual A/B connection groups')
        op=[v for v in opens if v['connection_id']in ids];cl=[v for v in closes if v['connection_id']in ids]
        require(len(op)==len(cl)==len(ids)and {v['connection_id']for v in op}=={v['connection_id']for v in cl}==set(ids),'Every actual session connection fully closed')
        zones=[v for v in op if v['port']in(20167,20168)];require(len(zones)==1 and zones[0]['connection_id']==cid,'One actual zone in each session')
        begin=min(v['at_ms']for v in op);end=max(v['at_ms']for v in cl)
        require(prior_end<=begin<=zones[0]['at_ms']<=exit_ms<=end<=finish['monotonic_ms'],'Actual W1/A/B ordering')
        require(0<=exit_ms-zones[0]['at_ms']<=(120000 if label=='A'else 30000)and 0<=end-exit_ms<=30000,'A120/B30 and normalclose30 only')
        require(plan.get(label.lower())==cid,'Actual plan zone binding')
        if label=='A':require(plan.get('a_exit_at_ms')==exit_ms,'Actual A exit marker')
        intervals.append(dict(start=_utc_at(w1['clock_start'],begin),end=_utc_at(w1['clock_start'],end),source='actual_native_'+label))
        seen.update(ids);prior_end=end
    require(seen=={v['connection_id']for v in opens} and len(opens)==len(seen),'No extra/unattributed native connection')
    require(equal(plan.get('online_intervals'),intervals),'Only actual W1/A/B online intervals; no offline padding')
    result=analyzer.analyze(rows,plan)
    require(result['status']=='bounded_observation_ready_for_root_review'and result['gate_slots'],'No actual A natural MP gate; incomplete experiment, no recall')
    require(all(integer(i,1,2)for i in result['gate_slots']),'Only actual2035/2034 natural gate')
    # T1438 explicitly requires natural MP BD, not merely a high initial67.
    # Preserve the original analyzer result; add a stricter local action gate.
    natural=[]
    for slot in (1,2):
        pet=result['entries']['A']['pets'][slot];previous=None;low=None;low_row=None
        for ev in pet['events']:
            rawrow=next(q for q in rows if q.get('type')=='vitals'and q.get('connection_id')==plan['a']and q.get('sequence')==ev['sequence'])
            b=bytes.fromhex(rawrow['data'])
            if b[0]==0xbc and (low is None or ev['stats'][13]<low):low=ev['stats'][13];low_row=deepcopy(rawrow)
            if b[0]==0xbd and b[2]==11 and previous is not None and ev['identity_known_at_event']is True and ev['at_ms']<=plan['a_exit_at_ms'] and low is not None and previous[11]<ev['stats'][11]<=ev['stats'][13] and ev['stats'][11]>low:
                natural.append(dict(slot=slot,resource=pet['identity']['view']['resource'],low_max_mp=low,low_max_BC=deepcopy(low_row),before=deepcopy(previous),after=deepcopy(ev['stats']),natural_MP_BD=deepcopy(rawrow)))
            previous=ev['stats']
    require(natural,'No actual natural MP BD above same-A low max; incomplete experiment, no recall')
    return dict(status='closed_real_AB_requires_web_assets',w1_report_sha256=w1['report_sha256'],w1_raw_sha256=w1['raw_sha256'],journal_sha256=digest(journal_bytes),plan_sha256=digest(json.dumps(plan,sort_keys=True,allow_nan=False).encode()),closure_sha256=digest(json.dumps(closure,sort_keys=True,allow_nan=False).encode()),clock_start=w1['clock_start'],clock_finish=deepcopy(finish),expires_at_utc=(utc(w1['clock_start']['utc'])+timedelta(seconds=900)).isoformat(),online_intervals=intervals,native_analysis=result,natural_MP_gates=natural,recall_requires_fresh_full_asset_proof=True,allowed_active_slots=[0,1,2],max_summons=0,max_recalls=3,max_resync=0,authentication_verified=False,root_still_owns_auth_ui_and_single_executor=True,vital_rollback_resolved=False)
