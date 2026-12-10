"""T1248 finite offline evidence: no browser, HTTP, SQL, or successful1027 claim."""
import copy,gzip,hashlib,json,struct,sys
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT/'tests/unit'),str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import test_synergy_upgrade_assets as f
import synergy_upgrade_assets as a
from equipment_intent import EquipmentIntent
from test_equipment_intent import delta,record
from test_equipment_enchant_live import wear_raw
checks=[]
# The old default still proves the random downward branch. No new1027 stub.
base,end,rs,rows=f.chain(2)
proof=a.synergy_upgrade_proof(rs[1]['before'],rs[1]['after'],rs[1]['body'],rows)
assert proof['outcome']=='downgraded' and proof['receipt']['status']=='confirmed'
checks.append('existing1018 real model/asset proof code2 remains confirmed downgrade')
# Explicitly synthetic9003 slot2 transaction using the real generic intent.
before=f.fresh();inv=before['world']['inventory'];item=copy.deepcopy(inv['equipment']['2'])
assert item['item']==9003 and item['duration']==0
slot=next(i for i in range(80) if str(i) not in inv['pocket'])
actor=before['world']['player']['entity_id'];p=before['world']['player']
packets=[delta(slot,dict(item,slot=slot)),b'\xbc\x03'+struct.pack('<14H',*p['stats'])+struct.pack('<HB',p['free_points'],p['budget']),struct.pack('<BHHBB',0x8b,actor,p['appearance'],2,0)]
model=EquipmentIntent('unequip','t1248-synthetic-slot2',before['epoch'],actor=actor,equipment_slot=2,inventory=inv,sequence=0)
replay=copy.deepcopy(inv)
for n,b in enumerate(packets,1):
 post=a._put(replay,b,actor);model.observe(b,before['epoch'],n,inventory_before=replay,inventory_after=post);replay=post
assert model.public()['assets_confirmed'] is True and model.public()['stats_observed'] is True
checks.append('real EquipmentIntent accepts full synthetic85/BC/own8B slot2')
try:wear_raw(f._rows_for(before,packets),before['epoch'],'unequip',actor,item,slot,p)
except AssertionError as ex:
 assert str(ex)=='Missing ordered85/BC or wrong own equipment receipt';checks.append('current wear_raw rejects that slot2 sequence at fixed6; expected limitation')
else:raise AssertionError('Expected fixed6 limitation changed; re-review')
# Read original actual and the distinct root audit; never rewrite failed report.
directory=ROOT/'docs/evidence/t1227-synergy-actual01/actual'
raw=gzip.decompress((directory/'report.json.gz').read_bytes());actual=json.loads(raw)
audit=json.loads(gzip.decompress((directory/'root-audit.json.gz').read_bytes()))
assert actual['status']=='failed' and audit['original_status']=='failed' and audit['outcome']=='upgraded'
assert audit['report_sha256']==hashlib.sha256(raw).hexdigest() and audit['source_count']==578
assert len(actual['synergy_upgrade_receipts'])==3
assert [r['kind'] for r in actual['synergy_upgrade_receipts']]==['unequip','synergy_upgrade','equip']
assert actual['synergy_upgrade_receipts'][1]['receipt']['observed']['result']['result']==0
checks.append('archived813 actual remains failed; separate578-source root acceptance binds exact bytes')
result=dict(task='T1248',checks=checks,synthetic_slot2_receipt=model.public(),actual_report_sha256=hashlib.sha256(raw).hexdigest(),actual_failure=actual['failure'],root_status=audit['status'],root_outcome=audit['outcome'],new1027_execution=False)
(OUT/'probe.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
for c in checks:print('PASS',c)
