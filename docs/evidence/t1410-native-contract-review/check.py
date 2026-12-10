"""Finite static/historical checks only. No imports of game/live modules or private files."""
from pathlib import Path
import ast,gzip,hashlib,json
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'var/t1410'
NAMES=['gateway/native_vitals_observer.py','gateway/native_passive_relay.py','gateway/native_capture.py','gateway/bridge.py','docs/tasks/T1350-native-passive-root-integration.md','docs/tasks/T1346-native-passive-observer-contract.md','docs/evidence/t1332-active-vital-next-conditions/REVIEW.md','docs/evidence/t1349-native-exit-static/REVIEW.md','docs/evidence/t1345-native-capture-review/REVIEW.md','docs/evidence/t1337-prepared01/actual/report.json.gz','tests/browser/test_pet_target_live.py','tests/browser/tree_handoff_flow.py','tests/browser/npc300_recall_preparation.py','var/t1200/long_offline_assets.py','var/t1408/preconditions01.json']
blobs={n:(ROOT/n).read_bytes() for n in NAMES};sha=lambda b:hashlib.sha256(b).hexdigest();checks=[]
def check(name,ok):
 assert ok,name
 checks.append(name)
source=blobs['gateway/native_vitals_observer.py'].decode();relay=blobs['gateway/native_passive_relay.py'].decode();capture=blobs['gateway/native_capture.py'].decode()
check('TX body stays opaque',"if direction == 'rx':" in source and "self._observe(raw" in source and "'opcode'" not in source[source.index("events.append({'type': 'frame'"):source.index("if direction == 'rx':",source.index("events.append({'type': 'frame'"))])
check('early anchor and active only',"state['frames'] != 1 or size != 1" in source and 'actor not in (0, 1, 2)' in source and 'if storage == 1 and slot < 20:' in source)
check('write then observe before drain',relay.index('writer.write(data)')<relay.index('observe(direction, data)',relay.index('writer.write(data)'))<relay.index('await writer.drain()',relay.index('writer.write(data)')))
check('bounded tail and normal EOF distinction',"grace_seconds=3.0, close_seconds=2.0" in relay and "all(d['eof'] and d['stop'] == 'eof'" in relay and 'not forced_cancel' in relay)
check('each Zone observer and opaque others',"NativeVitalsObserver() if port in (20167, 20168) else OpaqueObserver()" in capture)
p=json.loads(blobs['var/t1408/preconditions01.json']);check('documented fresh peer and original large exe',p['guest_ipv4']=='192.168.134.128' and p['prefix']==24 and p['large_exe_sha256']=='666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a' and p['mixmaster_running'] is False and p['game_started'] is False)
r=json.loads(gzip.decompress(blobs['docs/evidence/t1337-prepared01/actual/report.json.gz']));s=next(q['state'] for q in reversed(r['steps']) if q['state'].get('ready') and q['state'].get('epoch')==845)
check('845 historical eight pockets only',len(s['world']['pets'])==8 and all(v['storage']==1 for v in s['world']['pets'].values()))
petkeys=('1:0','1:6','1:7');check('historical exact candidates',tuple(s['world']['pets'][k]['resource'] for k in petkeys)==(543,2035,2034))
check('existing full tree comparator excludes active','No active pets allowed' in blobs['tests/browser/tree_handoff_flow.py'].decode())
check('old recall runner restricted003',"Only fresh Lv200 safe003 preparation supported" in blobs['tests/browser/npc300_recall_preparation.py'].decode())
for n,b in blobs.items():assert (ROOT/n).read_bytes()==b,'Source changed during finite check: '+n
(OUT/'source-sha256.json').write_text(json.dumps({n:{'bytes':len(b),'sha256':sha(b)} for n,b in blobs.items()},ensure_ascii=False,indent=2)+'\n')
(OUT/'evidence.json').write_text(json.dumps(dict(status='finite_source_review_only',checks=checks,live_actions=False,historical_epoch=845,historical_report_uncompressed_sha256=sha(gzip.decompress(blobs['docs/evidence/t1337-prepared01/actual/report.json.gz'])),historical_candidates={k:{f:s['world']['pets'][k][f] for f in ('resource','name','level','stats','equipment_items','equipment_durations','synergy','variant')} for k in petkeys},fresh_required=True),ensure_ascii=False,indent=2)+'\n')
print(json.dumps(dict(status='passed',finite_checks=len(checks),live_actions=False)))
