"""Offline original-source selected receipt replay; not full actual acceptance."""
from pathlib import Path
import gzip,hashlib,json,sys
from copy import deepcopy
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).parent
SOURCE=OUT/'execution-source'
sys.path[:0]=[str(SOURCE/'tests/browser'),str(SOURCE/'gateway'),str(SOURCE/'tools')]
import synergy_upgrade_assets as a

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run():
 report_path=ROOT/'var/t1255-actual01/report.json';raw_path=report_path.with_name('packets.ndjson')
 archive=ROOT/'docs/evidence/t1255-blessed-synergy-actual01'
 r=json.loads(report_path.read_text());rows=[json.loads(line)for line in raw_path.read_text().splitlines()]
 assert gzip.decompress((archive/'actual/report.json.gz').read_bytes())==report_path.read_bytes()
 assert gzip.decompress((archive/'actual/packets.ndjson.gz').read_bytes())==raw_path.read_bytes()
 assert r['status']=='failed' and r['failure']==dict(type='AssertionError',message='Only known bounded fresh-entry timer decrease')
 assert r['raw_sha256']==sha(raw_path) and r['normal_close_verified'] is True and r['ended_offline'] is True
 assert len(rows)==74
 extracted=json.loads((OUT/'archive-python-sha.json').read_text())
 assert all(r['source_sha256'][name]==digest for name,digest in extracted.items())
 receipts=r['synergy_upgrade_receipts'];assert [x['kind']for x in receipts]==['unequip','synergy_upgrade','equip']
 evidence=[];request_ids=set()
 for record in receipts:
  kind=record['kind'];before,after,body=record['before'],record['after'],record['body']
  assert before['epoch']==after['epoch']==818
  q=[q for q in r['requests']if q['body'].get('request_id')==body['request_id']]
  assert len(q)==1 and q[0]['body']==body and q[0]['http_status']==200
  assert body['request_id'] not in request_ids;request_ids.add(body['request_id'])
  proof=(a.synergy_upgrade_proof(before,after,body,rows,material_item=1027)if kind=='synergy_upgrade'else
         a.synergy_equipment_proof(before,after,body,rows,kind,material_item=1027))
  stored=r['synergy_upgrade_raw_proofs'][kind]
  assert proof['receipt']==record['receipt']==stored['receipt'] and proof['raw']==stored['raw']
  references=[]
  for packet in proof['raw']:
   matching=[i+1 for i,v in enumerate(rows)if v==packet];assert len(matching)==1
   references.append(dict(line=matching[0],**packet))
  evidence.append(dict(kind=kind,request_id=body['request_id'],receipt=proof['receipt'],raw_references=references,
                       original_source_replay=True,sse_floor_independently_verified=False))
 states=[x['state']for x in r['steps']if x['step']=='root_failed_current'];assert len(states)==1
 s=states[0];assert s['epoch']==819 and s['world']['player']['name']=='arlen1707' and s['world']['player']['type']==0
 inv=s['world']['inventory'];expected=dict(final_gold=s['world']['player']['gold'],material=deepcopy(inv['pocket']['13']),target=deepcopy(inv['equipment']['2']))
 op=receipts[1]['receipt'];assert expected['material']==op['expected_after']['material']
 assert expected['target']==dict(op['expected_after']['target'],slot=2)
 assert all(x['before']['world']['player']['gold']==x['after']['world']['player']['gold']==expected['final_gold']for x in receipts)
 assert receipts[2]['after']['world']['inventory']['pocket']['13']==expected['material']
 assert receipts[2]['after']['world']['inventory']['equipment']['2']==expected['target']
 assert expected['material']['count']==86 and op['material']['count']==87
 assert expected['target']['synergy_level']==25 and op['target']['synergy_level']==24
 assert [x for group in inv.values()for x in group.values()if x['item']in (1027,9003)]==[expected['material'],expected['target']]
 proof=dict(status='prepared_pending_actual_audit',original_status=r['status'],failure=r['failure'],source_commit=r['source_commit'],
            report_sha256=sha(report_path),raw_sha256=sha(raw_path),archive_sha256=sha(archive/'execution-sources.tar.gz'),
            snapshot_step='root_failed_current',snapshot_epoch=819,source_python_verified=len(extracted),
            actual_acceptance=False,sql_executed=False,selected_save_verified=False,proofs=evidence)
 (OUT/'expected-from-actual819.json').write_text(json.dumps(expected,indent=2)+'\n')
 (OUT/'actual-references.json').write_text(json.dumps(proof,indent=2)+'\n')
 print(json.dumps(dict(status=proof['status'],expected=expected,receipt_count=len(evidence),raw_lines=len(rows)),indent=2))
 return expected
if __name__=='__main__':run()
