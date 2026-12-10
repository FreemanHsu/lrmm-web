"""Offline actual before/after with explicitly reconstructed late prewrite views."""
from copy import deepcopy
from pathlib import Path
import hashlib,json,sys
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
from refined_attack_assets import asset_observation
from return_scroll import ReturnScrollUse
source=Path('/Users/jun/Repos/lrmm-web/var/t1170-acquire01/report.json')
data=source.read_bytes(); report=json.loads(data)
initial=next(x['state'] for x in report['steps'] if x['step']=='refined_fresh')
record=report['refined_attack_receipts'][0]; before,after=record['before'],record['after'];receipt=record['receipt']
model=ReturnScrollUse(receipt['request_id'],before['epoch'],receipt['source_slot'],receipt['item'],'arlen1707',before['world']['map'],before['world']['player']['cell'])
model.observe_source(after['world']['inventory']['pocket']['1']);model.transition()
model.ready(after['epoch'],after['world']['map'],after['world']['player']['cell'],after['world']['inventory']['pocket']['1'])
assert model.public()==receipt
checks=[]
for item in report['root_assets']:
 if not item['stage'].startswith(('arm_','dispatch_')):continue
 late=deepcopy(before)
 late['bridge_ms']=initial['bridge_ms']+item['evidence']['observations'][-1]['elapsed_seconds']*1000
 assert before['bridge_ms']<late['bridge_ms']<after['bridge_ms']
 evidence=asset_observation(initial,late,after,[record])
 checks.append(dict(stage=item['stage'],reconstructed_prewrite_ms=late['bridge_ms'],evidence=evidence))
assert source.read_bytes()==data
out=dict(status='offline_actual_pair_with_synthetic_prewrite_passed',report_sha256=hashlib.sha256(data).hexdigest(),original_status=report['status'],original_failure=report['failure'],real_model_matches_actual_receipt=True,prewrite_snapshots_reconstructed=True,raw_rx_independently_audited=False,checks=checks)
(ROOT/'var/t1174/actual-pair-probe.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({k:v for k,v in out.items() if k!='checks'}))
