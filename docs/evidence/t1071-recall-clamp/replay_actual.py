"""Read pinned actual744 originals; classify offline without changing its failed report."""
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import npc300_recall_preparation as f
base=Path('/Users/jun/Repos/lrmm-web/var/t1068-preparation01')
pins={'report.json':'4b73e80bc340911aa827550bdd3fe750955a3ea88c0de2c2998f15a0f76c988d',
      'packets.ndjson':'c4b8316ae58460028d4b38d3eba89c815d6ff465db2c208b5b0fe7adc41355c7'}
blobs={name:(base/name).read_bytes() for name in pins}
for name,data in blobs.items():assert hashlib.sha256(data).hexdigest()==pins[name]
r=json.loads(blobs['report.json']);assert r['status']=='failed'
steps={x['step']:x['state'] for x in r['steps']}
before,after=steps['recall_confirm_before_0'],steps['recall_confirmed_0']
rows=[json.loads(line) for line in blobs['packets.ndjson'].splitlines()]
prefix=[x for x in rows if x['epoch']==744 and x['received_ms']<=before['bridge_ms']]
suffix=[x for x in rows if x['epoch']==744 and before['bridge_ms']<x['received_ms']<=after['bridge_ms']]
requests=[x for x in r['requests'] if x['path']==f.PATH];assert len(requests)==1
proof=f.interval(before,after,f.preparation_lifecycle(before,prefix),suffix,body=requests[0]['body'])
assert len(proof['source_mp_clamps'])==1 and proof['source_mp_clamps'][0]['classification']=='actual_recall_source_max_mp_clamp_not_persistence'
assert not proof['protected_differences'] and len(proof['non_source_pets'])==7
assert proof['receipt']['status']=='confirmed' and proof['persistence_verified'] is False
artifact=dict(scope='offline classification of pinned original744 only; not a live retry or acceptance',
    original_status=r['status'],original_failure=r['failure'],original_source_SHA=pins,
    component_SHA=hashlib.sha256(Path(f.__file__).read_bytes()).hexdigest(),
    result=proof,persistence_verified=False,original_report_unchanged=True)
(Path(__file__).parent/'actual744-offline-classification.json').write_text(json.dumps(artifact,ensure_ascii=False,indent=2)+'\n')
for name,pin in pins.items():assert hashlib.sha256((base/name).read_bytes()).hexdigest()==pin
print(json.dumps(dict(original_status=r['status'],offline_source_clamps=1,pure_recall='confirmed',
    protected_differences=0,non_source_pets=7,persistence_verified=False,original_inputs_unchanged=True)))
