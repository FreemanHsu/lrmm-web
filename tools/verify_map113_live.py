"""Root read-only acceptance of T799 actual03; no network or game mutations."""
import argparse, hashlib, json, math, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
from test_map113_live import assets
from test_fireball_live import differences
from protocol import decode_update
from entry import map_entry

def require(v,m):
 if not v:raise ValueError(m)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();folder=a.input.resolve();out=a.output.resolve();require(folder.parent==ROOT/'var' and out.parent==ROOT/'var' and not out.exists(),'Dedicated private paths')
 r=json.loads((folder/'report.json').read_text());raw=[json.loads(x)for x in (folder/'packets.ndjson').read_text().splitlines()]
 require(r['status']=='observed_map113_roundtrip_requires_asset_review' and r['actual_game_server'] and not r['synthetic_events'] and r['source_hashes_stable'] and not r['errors'],'Successful actual source report')
 require(all(sha(ROOT/f)==v for f,v in r['source_sha256'].items()),'Loaded source changed')
 require(sha(folder/'packets.ndjson')==r['raw_sha256'],'Raw archive changed')
 require(all(q['http_status']==200 for q in r['requests']),'HTTP rejected')
 counts={p:sum(q['path']==p for q in r['requests'])for p in {q['path']for q in r['requests']}}
 require(counts=={'/api/login':1,'/api/characters/select':1,'/api/move':16,'/api/resync':1,'/api/logout':1},'Exact finite intents')
 steps={x['step']:x['state']for x in r['steps']};start=steps['fresh_assets'];final=steps['final_assets'];rec=steps['recovered_assets']
 require([(steps[k]['epoch'],steps[k]['world']['map'])for k in ('fresh_assets','entered_113','recovered_assets','final_assets')]==[(410,'111'),(411,'113'),(412,'113'),(413,'111')],'Entry sequence differs')
 require(r['refresh_zero_POST'] and r['recovery_no_replay'] and rec['world']['player']['cell']==[127,220],'Refresh/recovery missing')
 require(final['world']['player']['cell']==[173,26],'Return coordinate')
 require(r['ended_offline'] and r['normal_close_verified'] and r['terminal_state']['epoch']==414 and r['terminal_state']['phase']=='offline' and not r['terminal_state']['connected'] and r['terminal_state']['transport']['zone_connections']==0 and r['terminal_state']['transport']['last_close']['complete'],'Complete normal close')
 moves=r['moves'];require(len(moves)==14 and len(r['transitions'])==2,'16 normal movements including two gates')
 for m in moves:
  proof=m['proof'];require(all(row in raw for row in proof),'Movement proof not in raw')
  actor=next(v for v in m['plan']['body']['actors']if v['slot']==0)
  require(any(row['epoch']==m['reply']['epoch'] and (u:=decode_update(bytes.fromhex(row['data'])))and u['slot']==0 and u['target']==actor['target']for row in proof),'Actual75 target differs')
 for t in r['transitions']:
  require(all(row in raw for row in t['proof']),'Transition proof not in raw')
  require(any(row['epoch']==t['after_epoch'] and row['data'].startswith('66') and map_entry(bytes.fromhex(row['data']),row['received_ms'])['map']==t['transition']['to_map']for row in t['proof']),'Actual66 destination missing')
 checks=[]
 for label,before,after in [('roundtrip',start,final),('recovery',steps['before_refresh'],rec)]:
  x,y=assets(before['world']),assets(after['world']);delta=differences(x,y);seconds=math.ceil((after['bridge_ms']-before['bridge_ms'])/1000)+3
  for d in delta:
   path=d['path'];old,new=d['before'],d['after']
   if path.startswith('/inventory/')and path.endswith('/duration'):require(type(old)is int and type(new)is int and 0<=old-new<=seconds,'Unexpected item time difference')
   elif path.startswith('/pets/')and path.endswith('/stats'):
    require(len(old)==len(new)==14 and all(old[i]==new[i]for i in range(14)if i not in (10,11))and all(old[i]<=new[i]<=new[i+2]for i in (10,11)),'Unexpected pet stat difference')
   else:raise ValueError('Unexplained full asset difference: '+path)
  checks.append(dict(scope=label,differences=delta,maximum_elapsed_seconds=seconds,all_other_fields_equal=True))
 screenshots={name:sha(folder/name)for name in r['screenshots']}
 result=dict(status='verified_actual_map113_roundtrip_refresh_recovery_and_assets',source_commit=r['source_commit'],source_files_verified=len(r['source_sha256']),report_sha256=sha(folder/'report.json'),raw_sha256=r['raw_sha256'],raw_rows=len(raw),request_counts=counts,moves=16,transitions=2,final_epoch=414,final_map='111',final_cell=[173,26],gold=final['world']['player']['gold'],assets=checks,screenshots=screenshots,limits=['Current finite route, original map assets and normal movement only.','No113 combat/NPC300/114 or116 branch/Windows comparison claim.','No separateSQL/crash persistence proof; ordinary normal logout is observed.','First two driver failures preserved separately.'])
 out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:result[k]for k in ('status','source_files_verified','raw_rows','final_epoch')}))
if __name__=='__main__':main()
