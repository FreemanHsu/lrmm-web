"""Read-only root audit of one ordinary806 live use, recovery and normal relog."""
import argparse,hashlib,json,sys
from pathlib import Path
from copy import deepcopy
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
from test_dye_item_live import assets,proofs,writes,differences

def audit(folder):
 r=json.loads((folder/'report.json').read_text());raw=(folder/'packets.ndjson').read_bytes()
 assert r['status']=='observed_confirmed_requires_asset_review' and r['actual_game_server'] and not r['synthetic_events']
 assert hashlib.sha256(raw).hexdigest()==r['raw_sha256'];rows=[json.loads(line)for line in raw.splitlines()]
 for name,sha in r['source_sha256'].items():assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==sha,name
 states={x['step']:x['state']for x in r['steps']};before=states['before_use'];after=states['final_assets'];op=r['use_receipt'];epoch=before['epoch']
 assert op['kind']=='use_dye' and op['status']=='confirmed' and op['source_slot']==17 and op['item']==before['world']['inventory']['pocket']['17'] and op['item']['item']==806 and op['item']['count']==1
 assert op['state_before']==op['expected_after']=={'color':8569} and op['observed']=={'source':True,'color':8569}
 use=[x for x in r['requests']if x['path']=='/api/inventory/use-dye'];assert len(use)==1 and all(x['http_status']==200 for x in r['requests'])
 assert use[0]['body']==dict(epoch=epoch,request_id=op['request_id'],source_slot=17,expected=op['item'],expected_color=8569)
 expected=writes(before);expected['zone:send:132']=expected.get('zone:send:132',0)+1;assert states['use_result']['epoch']==epoch and writes(states['use_result'])==expected
 for key in ('recovered','relogged','final_assets'):assert states[key]['epoch']>epoch and writes(states[key])=={'zone:send:100':1,'zone:send:105':1}
 proof=proofs(rows,epoch,op['item']);assert proof==r['raw_proofs'] and all(len(v)==1 for v in proof.values())
 assert r['cancel_zero_POST'] and r['source_hashes_stable'] and r['normal_close_verified'] and r['ended_offline'] and not r['errors']
 terminal=r['terminal_state'];assert terminal['phase']=='offline' and not terminal['connected'] and terminal['world']is None and terminal['transport']['zone_connections']==0 and terminal['transport']['last_close']['complete']
 assert differences(assets(before['world']),assets(states['recovered']['world']))==r['recovery_differences']
 assert differences(assets(before['world']),assets(states['relogged']['world']))==r['relogin_differences']
 delta=differences(assets(before['world']),assets(after['world']));consumed=[d for d in delta if d['path']=='/inventory/pocket/17'];assert consumed==[dict(path='/inventory/pocket/17',before=op['item'],after=None)]
 timers=[];mp=[]
 for row in rows:
  b=bytes.fromhex(row['data'])
  if b[:3]==b'\xbd\x03\x0b':mp.append(dict(epoch=row['epoch'],value=int.from_bytes(b[3:5],'little')))
 for d in delta:
  if d in consumed:continue
  if d['path']=='/player/stats':
   a,b=deepcopy(d['before']),deepcopy(d['after']);assert 0<=a[11]<=b[11]<=b[13] and any(x['value']==b[11]for x in mp);a[11]=b[11];assert a==b
  else:
   assert d['path'].startswith(('/inventory/equipment/','/inventory/pocket/')) and d['path'].endswith('/duration') and type(d['before'])is int and 0<=d['after']<=d['before'];timers.append(d)
 # Early relog snapshot can precede BD stat updates: retain its differences,
 # then prove final active-pet stats equal the pre-use full array.
 assert assets(before['world'])['pets']==assets(after['world'])['pets']
 p=after['world']['player'];w=after['world']
 return dict(status='finite_same_color_use_recovery_relogin_accepted',actual_source_commit=r['source_commit'],source_files_verified=len(r['source_sha256']),raw_rows=len(rows),raw_sha256=r['raw_sha256'],receipt=op,raw_proofs=proof,complete_final_asset_differences=delta,timer_differences=timers,mp_updates=mp,relogin_initial_differences=r['relogin_differences'],final_pets_equal=True,other_assets_equal=True,normal_offline_epoch=terminal['epoch'],final=dict(name=p['name'],map=w['map'],cell=p['cell'],color=p['color'],hp=p['hp'],mp=p['stats'][11],gold=p['gold'],pocket_slots=len(w['inventory']['pocket']),equipment_slots=len(w['inventory']['equipment']),pets=len(w['pets'])),limits=['Same-color806 only; no actual changed color807/808 or Windows parity.','No live rejection, duplicate ID or pending-cut claim; offline checks separate.','All timer and initial pet-stat differences retained; final packet-driven stats equal.','Selected SQL is separate; no crash durability or full database claim.'])

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--input',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args();assert not a.output.exists()
 r=audit(a.input);r['verifier_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest();a.output.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:r[k]for k in ('status','source_files_verified','raw_rows','normal_offline_epoch','final')},ensure_ascii=False))
if __name__=='__main__':main()
