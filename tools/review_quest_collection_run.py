"""Offline root review of the immutable T578 first bounded run; no network."""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'gateway'))
from entry import map_entry

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def review(source):
 r=json.loads((source/'report.json').read_text())
 assert r['status']=='failed' and r['ended_offline'] and not r['root_action_required']
 assert r['error']==dict(type='CalledProcessError',message='Unsafe reported path')
 assert r['budget']['counts']=={'/api/login':1,'/api/characters/select':1,'/api/move':18,'/api/logout':1}
 assert not r['fights'] and not r['pickups']
 tracked=set(subprocess.check_output(['git','ls-files'],cwd=ROOT,text=True).splitlines());checked=0
 for p,d in r['source_sha256'].items():
  if p in tracked:
   assert hashlib.sha256(subprocess.check_output(['git','show',r['source_commit']+':'+p],cwd=ROOT)).hexdigest()==d,p;checked+=1
 for p,d in r['static_sha256'].items():assert sha(ROOT/'web'/p)==d,p
 for s in r['screenshots']:assert sha(source/s['file'])==s['sha256']
 assert len(r['walks'])==18 and all(w.get('actual_wire_update') for w in r['walks'])
 rows=[json.loads(x) for x in (source/'transition-packets-epochs169-170.ndjson').read_text().splitlines()]
 assert all(x['epoch'] in (169,170) for x in rows)
 entries=[map_entry(bytes.fromhex(x['data']),x['received_ms']) for x in rows if x['data'].startswith('66')]
 assert [(e['map'],e['player']['cell']) for e in entries]==[('057',[169,89]),('003',[23,179])]
 final=r['terminal_state'];assert final['epoch']==171 and final['retry']==0 and final['phase']=='offline' and final['world'] is None
 assert final['transport']['last_close']==dict(epoch=169,complete=True,roles=['login','manager','zone'])
 # Load the frozen acceptance logic in memory, without executing its main entry.
 frozen=subprocess.check_output(['git','show',r['source_commit']+':tests/browser/test_quest_collection_live.py'],cwd=ROOT,text=True)
 ns={'__file__':str(ROOT/'tests/browser/test_quest_collection_live.py'),'__name__':'frozen_t578_review'};exec(compile(frozen,'frozen_t578','exec'),ns)
 last=r['steps'][-1]['state'];reference=ns['historical']();ns['assets'](reference,last,r['events'],pocket=reference['inventory']['pocket'])
 assert last['latest'][0]['cell']==[142,182] and last['latest'][0]['target']==[140,180]
 e=last['world']['entities']['4:66'];assert all(e[k]==v for k,v in dict(resource=5,cell=[141,183],target=[147,184],hp=17,max_hp=17,entry_generation=62).items())
 return dict(status='failed_run_verified_safe_close_no_combat_no_pickup',source_commit=r['source_commit'],actual_game_server=True,actual_browser=True,report_sha256=sha(source/'report.json'),source_files_checked=len(r['source_sha256']),tracked_equal_git=checked,loaded_static_files=len(r['static_sha256']),raw_non_auth_packets=len(rows),raw_sha256=sha(source/'transition-packets-epochs169-170.ndjson'),actual_entries=[dict(map=e['map'],cell=e['player']['cell']) for e in entries],unique_actual_move_replies=18,full_original_assets_unchanged=True,terminal=dict(epoch=171,retry=0,closed_attempt=169,zone_connections=1),last_reported_segment=dict(map='003',cell=[142,182],target=[140,180]),failure=dict(reason='Driver dynamic monster three-cell clearance invalidated an already-reported valid native path',native_path=[[142,182],[141,181],[140,180]],nearby_monster={k:e[k] for k in ('key','resource','cell','target','hp','max_hp','entry_generation')}),limits=['No combat, random drop, pickup, recovery or new SQL acceptance.','Last actual75 gives a segment, not saved final cell; next new66 must verify actual saved position.'])

if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 result=review(a.source.resolve());a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(result['status'])
