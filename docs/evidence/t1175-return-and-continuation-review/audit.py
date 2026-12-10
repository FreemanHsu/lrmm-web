"""T1175 local completed-artifact audit only; no main/network/auth payload reads."""
import sys,json,hashlib,subprocess,collections
from copy import deepcopy
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path(__file__).parent
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
from test_equipment_enchant_live import refined_entry_proof
from test_return_scroll_live import proofs,check_counts
from test_owner_weaken_live import return_receipt
from refined_attack_assets import asset_observation
from tree_handoff_flow import asset_observation as protected_assets
from gameplay import inventory_delta
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
rp=ROOT/'var/t1170-acquire01/report.json';rawp=rp.parent/'packets.ndjson';r=json.loads(rp.read_text());report_sha=sha(rp)
rows=[json.loads(line) for line in rawp.read_text().splitlines()]
assert len(rows)==44 and sha(rawp)==r['raw_sha256']
checks=[]
def check(name,ok):assert ok,name;checks.append(name)
check('original failed and exact bounded tool failure remains',r['status']=='failed' and r['failure']=={'type':'AssertionError','message':'Partial transaction snapshot cannot normalize'})
check('all567 execution sources match recorded hashes now',len(r['source_sha256'])==567 and all(sha(ROOT/n)==h for n,h in r['source_sha256'].items()))
check('exact four200POST and no other business',[(q['path'],q['http_status']) for q in r['requests']]==[(p,200) for p in ('/api/login','/api/characters/select','/api/inventory/use-return-scroll','/api/logout')])
check('root slot0 select identity',r['requests'][1]['body']['slot']==0 and r['requests'][1]['body']['name']=='arlen1707')
initial=r['steps'][2]['state'];transaction=r['refined_attack_receipts'][0];before=transaction['before'];after=transaction['after'];failed=r['steps'][8]['state'];body=r['requests'][2]['body']
check('one confirmed return record bound to snapshots and actual body',len(r['refined_attack_receipts'])==1 and transaction['kind']=='return_scroll' and before==r['steps'][5]['state'] and after==r['steps'][6]['state'] and after==r['steps'][7]['state'] and transaction['receipt']==after['return_scroll_operation'] and body['expected']==before['world']['inventory']['pocket']['1'])
entries={}
for name,s in [('fresh796',initial),('returned797',after),('failed_current797',failed)]:entries[name]=refined_entry_proof(rows,s)
check('fresh796 actual entry matches saved full raw proof',entries['fresh796']==r['refined_fresh_raw'])
proof=proofs(rows,before['epoch'],after['epoch'],body['expected']);return_receipt(before,after,body['expected'],body['request_id'],proof);wire_counts=check_counts(before,after)
check('unique actual B0 source85 new66 inventory68 no conflict',all(len(proof[k])==1 for k in ('transitionB0','source85','entry66','inventory68')) and not proof['source85_conflicts'])
indices=[proof[k][0]['index'] for k in ('transitionB0','source85','entry66','inventory68')]
check('original actual B0 then new-epoch85 then66 then68 order',indices==sorted(indices) and proof['transitionB0'][0]['epoch']==796 and all(proof[k][0]['epoch']==797 for k in ('source85','entry66','inventory68')))
source=inventory_delta(bytes.fromhex(proof['source85'][0]['data']))
check('full actual source8593slot1 count94to93',source==(1,dict(body['expected'],count=93)) and body['expected']['count']==94)
for key in ('source85','transitionB0','entry66','inventory68'):
 check('reported '+key+' agrees with independent original', [{k:v for k,v in x.items() if k!='index'} for x in proof[key]]==[{k:v for k,v in x.items() if k!='index'} for x in r['refined_return_proof'][key]])
asset_after=asset_observation(initial,before,after,[transaction]);asset_failed=asset_observation(initial,after,failed,[transaction]);tail=protected_assets(after,after,failed)
check('known endpoints and failedcurrent full assets accepted',asset_after['receipts']==asset_failed['receipts']==['return_scroll'])
# Preserve the exact time rejection with an explicitly derived clock witness;
# root.previous complete snapshot was not saved, so do not relabel this copy as actual.
last=r['root_assets'][-1];elapsed=last['evidence']['observations'][-1]['elapsed_seconds'];dispatch_clock=initial['bridge_ms']+elapsed*1000
witness=deepcopy(before);witness['bridge_ms']=dispatch_clock
check('recorded dispatch observation lies strictly inside operation interval',before['bridge_ms']<dispatch_clock<after['bridge_ms'])
try:asset_observation(initial,witness,after,[transaction])
except AssertionError as e:check('reproduced root timestamp classification failure',str(e)=='Partial transaction snapshot cannot normalize')
else:raise AssertionError('Expected original guard failure missing')
check('full eight pets raw unchanged across this return',set(before['world']['pets'])==set(after['world']['pets'])=={f'1:{i}' for i in range(8)} and all(before['world']['pets'][k]['record_hex']==after['world']['pets'][k]['record_hex'] for k in before['world']['pets']))
for key in ('gold','experience','level','free_points','stats'):
 check('owner '+key+' unchanged',before['world']['player'][key]==after['world']['player'][key]==failed['world']['player'][key])
check('source876andnon-target170remain; no201/5910',after['world']['inventory']['pocket']['15']==before['world']['inventory']['pocket']['15'] and after['world']['inventory']['pocket']['15']['item']==876 and after['world']['inventory']['pocket']['15']['count']==10 and not any(p['item'] in (201,5910) for p in after['world']['inventory']['pocket'].values()))
end=r['terminal_state'];check('normal798close retains attempt796',r['normal_close_verified'] is True and r['ended_offline'] is True and not r['root_action_required'] and not r['errors'] and end['epoch']==798 and end['retry']==0 and end['phase']=='offline' and not end['connected'] and not end['ready'] and end['world'] is None and end['pending'] is None and end['latest']==[] and end['transport']['zone_connections']==0 and end['transport']['handoffs']==[] and end['transport']['last_close']==dict(epoch=796,complete=True,roles=['login','manager','zone']))
check('return797 samezoneB0 only',r['root_return_transition']['b1']==0 and after['transport']['zone_connections']==1 and not after['transport']['handoffs'] and after['transport']['zone_port']==before['transport']['zone_port'])
# Scope the tail: all remaining captured RX after full44 are entity6A, no economic packets.
i=next(i for i,row in enumerate(rows) if row['epoch']==797 and row['data'].startswith('44'))
check('captured tail only twelve6A entity packets',len(rows[i+1:])==12 and all(x['data'].startswith('6a') for x in rows[i+1:]))
counts={str(epoch):dict(collections.Counter(row['data'][:2] for row in rows if row['epoch']==epoch)) for epoch in (796,797)}
# Authentication evidence contains only approved metadata, never ticket/payload bytes.
auth=r['authentication_boundaries'];check('one initial authenticated manager success and selection',len(auth)==1 and auth[0]['selection_id']==r['requests'][1]['body']['selection_id'] and auth[0]['context']['epoch']==796 and auth[0]['manager_rejections']==auth[0]['authentication_timeouts']==0 and [(e['shape'],e['result']) for e in auth[0]['events'] if e['type']=='login_status']==[('valid',1)])
runtimep=ROOT/'var/t1170-acquire01-runtime.json';leasep=ROOT/'var/t1170-acquire01-lease-active.json';deployp=ROOT/'var/t1169-deployment01.json';runtime=json.loads(runtimep.read_text());lease=json.loads(leasep.read_text());deployment=json.loads(deployp.read_text())
check('runtime lease execution and deployment binding',sha(runtimep)==r['root_runtime_sha256']==lease['runtime_sha256'] and sha(leasep)==r['root_lease_sha256'] and runtime['execution_source_commit']==lease['source_commit']==r['source_commit'] and runtime['driver_source_sha256']==r['source_sha256'] and runtime['deployment_sha256']==sha(deployp) and runtime['source_commit']==deployment['source_commit']=='0e735bebb7d0582b368fb73e17f9586eed5b03f7')
check('loaded backend source files equal pinned commit objects',all(hashlib.sha256(subprocess.check_output(['git','show',deployment['source_commit']+':'+n],cwd=ROOT)).hexdigest()==h for n,h in deployment['source_sha256'].items()))
# State receipts, not fabricated transaction association, determine no unresolved economic intent.
unresolved=[]
def walk(v,path=''):
 if isinstance(v,dict):
  if v.get('prior_session') is True:return
  if v.get('status') in ('pending','unconfirmed','conflict'):unresolved.append(path)
  for k,x in v.items():walk(x,path+'/'+k)
 elif isinstance(v,list):
  for j,x in enumerate(v):walk(x,path+'/'+str(j))
walk(failed)
check('lastonline has no unresolved current receipt',not unresolved and failed['pending'] is None)
check('original report untouched',sha(rp)==report_sha)
result=dict(status='verified_return_only_original_flow_failed',original_report_status=r['status'],original_failure=r['failure'],report_sha256=report_sha,raw_sha256=sha(rawp),checks=checks,original_counts=counts,original_return_proof=proof,send_counter_delta=wire_counts,full_entry_proofs=entries,asset_after=asset_after,asset_failed_current=asset_failed,tail_asset_check=tail,time_guard=dict(before=before['bridge_ms'],recorded_root_dispatch=dispatch_clock,after=after['bridge_ms'],witness_is_derived_not_saved_snapshot=True),continuation=dict(epoch=797,map=failed['world']['map'],cell=failed['world']['player']['cell'],gold=failed['world']['player']['gold'],return_scroll=failed['world']['inventory']['pocket']['1'],source876=failed['world']['inventory']['pocket']['15'],ordinary201_present=False,ordinary5910_present=False,pets=len(failed['world']['pets']),owner_stats=failed['world']['player']['stats'],pending=None),source_binding=dict(execution_commit=r['source_commit'],source_count=567,loaded_commit=deployment['source_commit'],loaded_source_count=len(deployment['source_sha256']),runtime_sha256=sha(runtimep),lease_snapshot_sha256=sha(leasep),lease_snapshot_status=lease['status']),limitations=['Only return completed, no shop purchase or876 consumption.','TX84 not present as outbound raw; one documentedHTTP+send132counter, RX85 is notTX.','Full raw parsing for both entries; auth/close based on recorded trusted state and approved auth metadata, no live service revisit.','No global vital debt closure, selectedSQL, Windows, damage or persistence claim.'])
(OUT/'audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:result[k] for k in ('status','report_sha256','raw_sha256','time_guard','continuation','source_binding')},ensure_ascii=False,indent=2));print('checks',len(checks))
