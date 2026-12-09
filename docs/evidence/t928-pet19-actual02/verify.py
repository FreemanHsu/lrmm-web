"""Root offline audit: one19, authoritative debit/result, retained roster/recovery."""
import hashlib,json,sys,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import test_pet_target_live as d
from gameplay import attack_event
here=Path(__file__).parent;r=json.loads((here/'report.json').read_text());raw=(here/'packets.ndjson').read_bytes()
assert hashlib.sha256(raw).hexdigest()==r['raw_sha256']
assert r['status']=='observed_confirmed_requires_root_review' and r['actual_outcome']=='confirmed'
assert r['ended_offline'] and r['normal_close_verified'] and not r['errors'] and not r.get('failure') and not r.get('cleanup_error')
assert r['terminal_state']['epoch']==540 and r['terminal_state']['world']is None
assert r['prepared_from']=='docs/evidence/t928-pet19-actual01/report.json'
tracked=cached=0
for path,want in r['source_sha256'].items():
 p=subprocess.run(['git','show',r['source_commit']+':'+path],cwd=ROOT,capture_output=True)
 if p.returncode==0:data=p.stdout;tracked+=1
 else:data=(ROOT/path).read_bytes();cached+=1
 assert hashlib.sha256(data).hexdigest()==want,path
s={v['step']:v['state']for v in r['steps']};before=s['before_cast'];rows=[json.loads(l)for l in raw.splitlines()]
casts=[q for q in r['requests']if q['path']==d.CAST_PATH];assert len(casts)==1 and r['cast_send_delta']=={'zone:send:152':1}
assert r['cancel_zero_POST'] and not any(q['path'].startswith('/api/pets/') for q in r['requests'])
assert all(q['http_status']==200 for q in r['requests'])
body=casts[0]['body'];op=r['cast_receipt'];window=[q for q in rows if q['epoch']==op['epoch'] and q['received_ms']>=op['started_ms']]
proof=d.proofs(window,op['epoch'],body,144,before['world']['player']['entity_id'])
assert d.verify_receipt(op,body,body['request_id'],proof)=='confirmed'
assert proof['adjacent_pet_mp_debits'][0]['after']==94 and proof['alarms99'][0]['parsed']['raw_result']==1
assert not proof['combat_before_result_closure'] and len(proof['post_result_combat'])==1
closure=max(proof['adjacent_pet_mp_debits'][0]['packet']['received_ms'],proof['alarms99'][0]['packet']['received_ms'])
hp=[q for q in window if q['data'].startswith('bd000a')];assert len(hp)==1 and hp[0]['received_ms']>closure
assert int.from_bytes(bytes.fromhex(hp[0]['data'])[3:5],'little')==10196
combat=attack_event(bytes.fromhex(proof['post_result_combat'][0]['data']),before['world']['player']['entity_id'])
assert combat['source']=='4:79' and combat['target']=='0:22' and combat['damage']==625 and combat['extra']==4
class Audit:
 def save(self):pass
x=Audit();x.report=dict(fixed_profile=r['fixed_profile'],active_initial_state=s['fresh_entry'],active_previous_state=s['fresh_entry'],cast_attempted=True)
for label in ('before_cast','cast_result','recovered','relogged'):
 d.check_active_assets(x,s[label],label)
 assert not x.report['active_asset_observations'][label]['protected_differences']
for label in ('recovered','relogged'):
 assert d.writes(s[label])=={'zone:send:100':1,'zone:send:105':1}
 assert {k:p['resource']for k,p in s[label]['world']['pets'].items()}==d.PET19_ROSTER
assert s['relogged']['world']['pets']['0:0']['equipment_durations']==[35815]*3
assert s['relogged']['world']['player']['gold']==4169224835
print(json.dumps(dict(verified=True,tracked_sources=tracked,cached_sources=cached,raw_count=len(rows),one19=True,mp=[144,94],result=1,combat_after_confirmation_ms=proof['post_result_combat'][0]['received_ms']-closure,hp_after_confirmation_ms=hp[0]['received_ms']-closure,protected_assets_equal=True,offline=540)))
