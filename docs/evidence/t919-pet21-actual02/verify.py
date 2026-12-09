"""Root read-only audit: original failed report retained; no network or game action."""
import hashlib,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import test_pet_target_live as d
here=Path(__file__).parent
r=json.loads((here/'report.json').read_text());raw=(here/'packets.ndjson').read_bytes()
assert hashlib.sha256(raw).hexdigest()==r['raw_sha256']
assert r['status']=='failed' and r['ended_offline'] and r['normal_close_verified']
assert r['terminal_state']['world'] is None and not r['errors'] and not r.get('cleanup_error')
tracked=cached=0
for path,want in r['source_sha256'].items():
 p=subprocess.run(['git','show',r['source_commit']+':'+path],cwd=ROOT,capture_output=True)
 if p.returncode==0: data=p.stdout;tracked+=1
 else: data=(ROOT/path).read_bytes();cached+=1
 assert hashlib.sha256(data).hexdigest()==want,path
casts=[q for q in r['requests']if q['path']==d.CAST_PATH]
assert len(casts)==1 and r['cast_send_delta']=={'zone:send:152':1} and r['cancel_zero_POST']
before=next(z['state']for z in r['steps']if z['step']=='before_cast');op=r['cast_receipt'];body=casts[0]['body']
rows=[json.loads(v)for v in raw.splitlines()]
window=[v for v in rows if v['epoch']==op['epoch'] and v['received_ms']>=op['started_ms']]
p=d.proofs(window,op['epoch'],body,before['world']['pets']['0:2']['stats'][11],before['world']['player']['entity_id'])
assert d.verify_receipt(op,body,body['request_id'],p)=='confirmed'
assert not p['combat_before_result_closure'] and len(p['post_result_combat'])==1
closure=max(p['alarms99'][0]['packet']['received_ms'],p['adjacent_pet_mp_debits'][0]['packet']['received_ms'])
class Audit:
 def save(self):pass
x=Audit();x.report={'active_initial_state':before,'active_previous_state':before,'fixed_profile':r['fixed_profile'],'cast_attempted':True}
for label in ('cast_result','unconfirmed_recovered'):
 s=next(z['state']for z in r['steps']if z['step']==label);d.check_active_assets(x,s,label)
result=dict(original_report_status=r['status'],resolved_receipt='confirmed',raw_sha256=r['raw_sha256'],source_commit=r['source_commit'],tracked_source_count=tracked,current_cache_count=cached,one_cast=True,post_confirmation_combat_delay_ms=p['post_result_combat'][0]['received_ms']-closure,proof=p,asset_observations=x.report['active_asset_observations'],limitations=['No inferred target damage from redacted99 tail or unchanged HP.','Original failure was polling-window attribution assumption; preserved unchanged.','Recovery vitals differ and do not establish persistent-save correctness.','Separate zero-cast relog evidence required.'])
(here/'root-review.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:v for k,v in result.items()if k not in ('proof','asset_observations')},ensure_ascii=False))
