"""T1443 finite offline audit; never imports root envelope or invokes transport."""
from pathlib import Path
import sys, json, hashlib, tarfile, copy, struct
ROOT=Path(__file__).resolve().parents[2]; OUT=Path(__file__).resolve().parent
ACT=ROOT/'var/t1433-single7-02'; DEP=OUT/'frozen'
sys.dont_write_bytecode=True
sha=lambda b:hashlib.sha256(b).hexdigest()
checks=[]
def check(value,name):
    if not value:raise AssertionError(name)
    checks.append(name)
def read(path):return json.loads(path.read_text())
def dump(name,value): (OUT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
pins={'report.json':'979537e246345e01d6e0f83c4d71f09e05909df6fad58ea4b6e6f27534402b67','packets.ndjson':'92525b5df1f9cc2033fedf8408da3d10c8902637baf8eabc3621c02a6916c26a','execution-sources.tar.gz':'1c87c22a7a9f15dc3134e73d7f66edda6a084fb694ebc6ebfbd20cc0b0e6716a'}
for name,want in pins.items():check(sha((ACT/name).read_bytes())==want,'Original pin '+name)
r=read(ACT/'report.json'); rows=[json.loads(line) for line in (ACT/'packets.ndjson').read_text().splitlines()]
members=read(ACT/'execution-source-members.json')
check(len(members)==611 and members==r['source_sha256'],'Exact 611 source manifest')
with tarfile.open(ACT/'execution-sources.tar.gz','r:gz') as tf:
    files=[m for m in tf.getmembers() if m.isfile()]
    check(len(files)==611 and {m.name for m in files}==set(members),'Exact 611 archive files')
    for m in files:
        data=tf.extractfile(m).read();check(sha(data)==members[m.name],'Archive SHA '+m.name)
        if m.name.startswith('gateway/') or (m.name.endswith('.py') and m.name.startswith('tests/browser/')):
            dest=DEP/m.name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
# Static original protocol lookup is not among this capture's 611 files.
# It is needed only for import; this audit never decrypts or sends a frame.
table=(ROOT/'gateway/cipher-table.json').read_bytes()
check(sha(table)=='6518eedc5346ad3f3bd07fe051a7235e63a5a18888cec212fb1b2fb071927792','Separately pinned public protocol lookup')
(DEP/'gateway/cipher-table.json').write_bytes(table)
sys.path[:0]=[str(DEP/'tests/browser'),str(DEP/'gateway')]
import single7_assets as a
check(Path(a.__file__).resolve()==DEP/'tests/browser/single7_assets.py','Original helper imported from verified archive')
steps={x['step']:x['state'] for x in r['steps']}; fresh=steps['fresh_entry']; cast=steps['single7_cast_result']; failed=steps['root_failed_current']
check(r['status']=='failed' and r['failure']=={'type':'AssertionError','message':'Unknown/forbidden transaction or movement RX'},'Original failed unchanged')
check(len(rows)==34 and len(a.c.logical_rows(rows))==32,'34 original captures; only two source-defined 46 duplicates')
rebuilt={}
for prefix in ('root','single7'):
    for kind,fn in (('allocation',a.allocation_proof),('cast',a.cast_proof)):
        key=prefix+'_'+kind+'_receipt'; p=r[key]
        result=fn(p['before'],p['after'],p['body'],rows)
        check(a.c.raw_equal(p,result),'Original models reproduce '+key)
        rebuilt[key]={'receipt':result['receipt'],'before_ms':p['before']['bridge_ms'],'after_ms':p['after']['bridge_ms'],'raw':result['raw']}
for kind in ('allocation','cast'):
    check(a.c.raw_equal(r['root_'+kind+'_receipt']['receipt'],r['single7_'+kind+'_receipt']['receipt']),'Root/driver same complete '+kind+' receipt')
    check(a.equal(r['root_'+kind+'_receipt']['body'],r['single7_'+kind+'_receipt']['body']),'Root/driver same exact '+kind+' body')
# Recheck every original captured same-entry stage and the root dispatch snapshots.
g=a.SingleSevenAssets(fresh,rows); checked_stages=[]
for item in r['steps']:
    label,s=item['step'],item['state']
    if s['epoch']!=874 or s.get('world') is None or s['bridge_ms']<fresh['bridge_ms'] or s['bridge_ms']>cast['bridge_ms']:continue
    allocated=s['bridge_ms']>=r['single7_allocation_receipt']['after']['bridge_ms']
    casted=s['bridge_ms']>=r['single7_cast_receipt']['after']['bridge_ms']
    g.allocation=r['single7_allocation_receipt'] if allocated else None
    g.cast=r['single7_cast_receipt'] if casted else None
    proof=g.observe(s,rows,requests=r['requests'][:2+int(allocated)+int(casted)])
    checked_stages.append(label)
check(len(checked_stages)==10,'All ten stored fresh-through-cast snapshots')
for kind in ('allocation','cast'):
    p=r['root_'+kind+'_receipt']; a._replay(p['before'],rows)
    a._protect(fresh,p['before'],allocation=kind=='cast')
    check(True,'Root exact dispatch before full assets '+kind)
try:g.observe(failed,rows,requests=r['requests'][:4])
except AssertionError as e:
    check(str(e)==r['failure']['message'],'Original helper failure reproduced at actual final snapshot')
    (OUT/'original-helper-failure.log').write_text(type(e).__name__+': '+str(e)+'\n')
else:raise AssertionError('Original helper unexpectedly accepted BC')
# Independent narrow tail replay. No changed helper, no blanket BC exemption.
role=copy.deepcopy(cast['world']['player'])
fx=a.SelfSkillEffects(874,role['entity_id'],active=((5,7),),complete=True)
tail=[x for x in rows if x['received_ms']>cast['bridge_ms']]
check([x['data'] for x in tail]==['bd030b0600','4503160001010705','bc030000110005000f000500030003000100050000004900060049000f004a0004'],'Exact entire post-cast tail BD/45/BC')
a.c.natural(role,bytes.fromhex(tail[0]['data']))
e=a.skill_effects(bytes.fromhex(tail[1]['data']))
check(a.equal(e,dict(kind=3,entity=22,action=1,effects=[dict(skill=7,effect=5)])),'Exact owner22 skill7 effect5 end45')
fx=a.reduce_skill_effects(fx,e,epoch=874);role['effects']=[]
b=bytes.fromhex(tail[2]['data']);check(len(b)==33 and b[:2]==b'\xbc\x03','Actual full owner BC shape')
stats=list(struct.unpack_from('<14H',b,2));free=int.from_bytes(b[30:32],'little');budget=b[32]
check(stats==role['stats'] and free==role['free_points'] and budget==role['budget'],'BC all 14 stats/free_points/budget unchanged after exact BD')
role.update(stats=stats,free_points=free,budget=budget,hp=stats[10],max_hp=stats[12])
check(a.equal(role,failed['world']['player']) and a.equal(fx.public(),failed['world']['skill_effects']),'Full failed-current player and effects exactly reproduced')
a._protect(cast,failed);check(True,'Full protected assets unchanged cast to failed-current')
check(a.c.raw_equal(cast['latest'],failed['latest']),'All latest motion/position/budget unchanged across tail')
check(a.equal(cast['world']['pets'],failed['world']['pets']) and len(failed['world']['pets'])==6,'Six full raw/decoded pets unchanged through tail')
check(a.c.raw_equal(cast['world']['skill_operation'],failed['world']['skill_operation']) and a.equal(cast['skill_allocation_operation'],failed['skill_allocation_operation']),'Confirmed receipts not lost or downgraded after end')
# Compare every world field, preserving unrelated changes as explicit findings.
world_diff=[k for k in set(cast['world'])|set(failed['world']) if not a.c.raw_equal(cast['world'].get(k),failed['world'].get(k))]
check(set(world_diff)<= {'player','skill_effects'},'No other full-world field changed in tail')
req=r['requests']; paths=[x['path'] for x in req]
check(paths==['/api/login','/api/characters/select','/api/skills/allocate','/api/skill/self-effect','/api/logout'] and all(x['http_status']==200 for x in req),'Five exact successful HTTP requests; no resync/retry/extra business')
check(req[2]['body']==r['root_allocation_receipt']['body'] and req[3]['body']==r['root_cast_receipt']['body'],'Actual dispatched bodies/UUIDs exactly bound')
check(r['single7_allocation_cancel_zero_POST'] is True and r['single7_cast_cancel_zero_POST'] is True,'Both cancellation zero-POST recorded and bounded by five-request ledger')
check(not any('reload' in x['step'] or 'recovered' in x['step'] for x in r['steps']),'No completed hard refresh/recovery snapshot')
check(a.command_writes(failed)=={'zone:send:100':1,'zone:send:105':1,'zone:send:72':1,'zone:send:152':1},'Unique allocation72/cast152 writes only plus entry')
check(failed['bridge_ms']>=rows[-1]['received_ms'],'Entire original raw tail captured before final online snapshot')
for s in [r['terminal_state'],read(ACT/'offline-after.json')]:
    check(s['phase']=='offline' and s['epoch']==875 and s['world'] is None and s['latest']==[] and s['pending'] is None and s['ready'] is False and s['connected'] is False,'Offline875 empty complete terminal')
    check(s['transport']['last_close']=={'epoch':874,'complete':True,'roles':['login','manager','zone']},'Complete owned close874 three roles')
close=read(ACT/'root-close-audit.json');lease=read(ROOT/'var/t1433-lease02.json')
check(close['status']=='root_owned_close_verified_actual_review_pending' and close['source_count']==611,'Root close audit explicitly limited')
check(lease['status']=='released' and lease['offline_epoch']==875 and lease['normal_close_verified'] is True,'Now released after root close')
check(lease['close_audit_sha256']==sha((ACT/'root-close-audit.json').read_bytes()),'Release binds exact close audit')
for d in [close,lease]:check(d['report_sha256']==pins['report.json'] and d['raw_sha256']==pins['packets.ndjson'],'Close/release binds original report/raw')
# Root arm/dispatch records contain the same raw-derived proof, not an extra business permission.
root_candidates={'fresh_entry':fresh,
 'arm_/api/skills/allocate':r['root_allocation_receipt']['before'],
 'dispatch_/api/skills/allocate':r['root_allocation_receipt']['before'],
 'single7_allocation_result':r['root_allocation_receipt']['after'],
 'arm_/api/skill/self-effect':r['root_cast_receipt']['before'],
 'dispatch_/api/skill/self-effect':r['root_cast_receipt']['before'],
 'single7_cast_result':cast}
for item in r['root_asset_checks']:
    state=root_candidates[item['stage']]; original=item['proof']
    check(a.c.raw_equal(a._replay(state,rows),original['entry']),'Root recorded full raw replay '+item['stage'])
    check(original['full_assets'] is True and original['recovered'] is False and original['heartbeat_count']==0,'Root stage scope '+item['stage'])
for key in ['inventory','inventory_operation','inventory_previous','quests','quests_snapshot_complete','synthesis_techniques','synthesis_techniques_complete','pets','pets_snapshot_complete','drops','combat','pickup_pending']:
    check(a.c.raw_equal(fresh['world'][key],failed['world'][key]),'Whole fresh-to-tail protected world field '+key)
check(fresh['world']['player']['gold']==failed['world']['player']['gold']==7978624,'No GP change')
check([steps[k]['last_event_id'] for k in ['fresh_entry','single7_allocation_result','single7_cast_result','root_failed_current']]==[1007,1030,1038,1044],'Actual ascending snapshot SSE contexts')
check(all(steps[k]['epoch']==874 and steps[k]['entry_generation']==45 and steps[k]['retry']==2 for k in checked_stages),'Every successful snapshot same actual entry context')
auth=r['authentication_boundaries'];check(len(auth)==1 and auth[0]['context']=={'epoch':874,'retry':2,'last_close':{'epoch':872,'complete':True,'roles':['login','manager','zone']}},'Single authentication metadata predecessor/context')
check(auth[0]['selection_id']==9 and auth[0]['cleanup_only'] is False and auth[0]['manager_rejections']==auth[0]['authentication_timeouts']==0,'Owned non-cleanup selection without auth retry')
events=auth[0]['events'];check(all(x['epoch']==874 for x in events) and [x['id'] for x in events]==sorted(set(x['id'] for x in events)),'Authentication metadata same epoch and unique ascending SSE')
check([(x['role'],x['direction'],x['opcode'])for x in events if x['type']=='protocol']==[('login','send',10),('login','receive',11),('login','send',21),('login','receive',22),('login','send',27),('login','receive',28),('manager','send',0),('manager','receive',7),('manager','receive',0),('manager','send',2),('manager','receive',2),('manager','receive',9)],'Exact recorded normal authentication metadata path')
check(req[1]['body']=={'epoch':874,'selection_id':9,'slot':2,'name':'1707120702'},'Selected own role slot2 exact')
from datetime import datetime
utc=lambda x:datetime.fromisoformat(x)
check(utc(lease['issued_at_utc'])<=utc(r['observed_start_utc'])<utc(r['observed_end_utc'])<utc(lease['expires_at_utc']) and (utc(lease['expires_at_utc'])-utc(lease['issued_at_utc'])).total_seconds()==180,'Observed actual run inside 180-second lease')
check(lease['owner']=='root' and lease['slot']==2 and lease['character']=='1707120702' and lease['max_allocate']==lease['max_cast']==1 and lease['max_moves']==lease['max_gp']==0 and lease['max_sp']==5,'Finite lease role and exact business bounds')

loaded={}
for mod in list(sys.modules.values()):
    p=getattr(mod,'__file__',None)
    if p and Path(p).is_relative_to(DEP):
        rel=str(Path(p).relative_to(DEP));loaded[rel]=sha(Path(p).read_bytes())
        check(loaded[rel]==members[rel],'Frozen imported dependency '+rel)
result={'status':'independent_local_evidence_verified_with_original_run_failed','original_status':r['status'],'failure':r['failure'],'report_sha256':pins['report.json'],'raw_sha256':pins['packets.ndjson'],'source_archive_sha256':pins['execution-sources.tar.gz'],'source_count':611,'raw_capture_count':34,'logical_count':32,'checked_snapshots':checked_stages,'reproduced_proofs':rebuilt,'post_cast_tail':tail,'bc_stats':stats,'bc_free_points':free,'bc_budget':budget,'tail_world_changed_keys':world_diff,'lease_released':True,'offline_epoch':875,'checks':checks,'loaded_frozen_modules':loaded,'limits':['Original run remains failed; no hard refresh or resync completed.','No SQL/save/persistence or battle benefit verification.','Natural owner BD/end BC does not prove active-pet rollback correction.','SSE snapshot context/complete public receipt checked; raw ordinal is not an absolute gateway RX sequence.','No independent live attest; close/release are frozen root evidence plus original terminal state.']}
dump('audit.json',result)
print(json.dumps({'status':result['status'],'checks':len(checks),'source_count':611,'raw_count':34,'frozen_imports':len(loaded)},indent=2))
