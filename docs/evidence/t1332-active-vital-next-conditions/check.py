"""Finite identity/source-shape review; never imports or runs game/Windows/transport code."""
from pathlib import Path
import ast,hashlib,json
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'var/t1332';LAB=Path('/Users/jun/Documents/lrmm/resource-lab')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
r=json.loads((ROOT/'docs/evidence/t1212-active-vital-mechanism/check-result.json').read_text())
assert r['vital_rollback_resolved'] is False and r['not_a_runtime_trace'] is True and r['missing_normal_windows_logout_send_path'] is True
pins=r['input_sha256'];assert all(sha(ROOT/p)==h for p,h in pins.items())
assert len(r['server_windows'])==9 and all(hashlib.sha256(bytes.fromhex(w['hex'])).hexdigest()==w['sha256'] for w in r['server_windows'])
assert r['prelogin_SQL']['same_runtime_load_input_proven'] is False
checks=['all11 T1212 direct input SHA match','9 archived source-window hex/SHA consistent','preloginSQL explicitly not same runtime load input']
# The static parser is inspected; no legacy service imported or started.
s=(LAB/'live/protocol.py').read_text();t=ast.parse(s);decode=next(n for n in t.body if isinstance(n,ast.FunctionDef) and n.name=='decode_update')
constants={n.value for n in ast.walk(decode) if isinstance(n,ast.Constant) and type(n.value)is int}
assert 0x75 in constants and 0x76 in constants and not ({0x67,0xbc,0xbd}&constants)
checks.append('legacy decoder has movement75/76, no67/BC/BD')
b=(LAB/'live/bridge.py').read_text();assert 'if session.mix is not None:' in b and 'infer_movement(raw,self.bridge.expected)' in b and "self.bridge.request([list(body[i:i+2])for i in range(10,18,2)],'original')" in b
checks.append('legacy decode waits for movement calibration and only logs matching72 TX')
p=(LAB/'research/runtime/probe.ps1').read_text();assert 'new byte[0xf0]' in p and 'ReadProcessMemory' in p and '0x160' not in p
checks.append('existing native probe reads movement0xf0 only, not known stats0x160')
observed=json.loads((LAB/'research/runtime-observations.json').read_text());assert observed['date']=='2026-12-06' and 'Live Fusion UI' in observed['method']
checks.append('historical actualFusion observation exists; not current readiness')
assert not list((ROOT/'docs/tasks').glob('T1212*'))
checks.append('noT1212 task file in current task index; archived REVIEW is available')
result=dict(status='finite_sources_checked',checks=checks,source_commit='ac14c6990a064bdd7c369e98ca006f3211939881',input_pins=pins,
 mechanism_windows=[{k:w[k]for k in ('label','va','end','sha256')}for w in r['server_windows']],native_binary_sha256_from_reviewed_evidence=r['native_original_sha256'],
 current_windows_readiness_checked=False,windows_same_run_vitals_trace_found=False,runtime_load_input_proven=False,rollback_resolved=False,
 scope='No new packet replay or binary execution; existing evidence identities and narrowly inspected public tools only')
(OUT/'evidence.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(dict(status=result['status'],checks=len(checks))))
