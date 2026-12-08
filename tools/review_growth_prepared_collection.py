"""Offline T586 evidence review: immutable frozen code, raw BC/85/growth/drops and complete state."""
import hashlib,json,struct,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'gateway'))
from entry import map_entry
from gameplay import inventory_entry,inventory_delta,ground_entry,attack_event
from player_growth import player_growth_notice

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def review(source):
 r=json.loads((source/'report.json').read_text());assert r['status']=='failed' and r['error']=={'type':'KeyError'}
 assert r['ended_offline'] and not r['root_action_required'] and not r['errors'] and not r['pickups']
 tracked=set(subprocess.check_output(['git','ls-files'],cwd=ROOT,text=True).splitlines());checked=0
 for p,h in r['source_sha256'].items():
  assert sha(ROOT/p)==h,p
  if p in tracked:
   assert hashlib.sha256(subprocess.check_output(['git','show',r['source_commit']+':'+p],cwd=ROOT)).hexdigest()==h,p;checked+=1
 for p,h in r['static_sha256'].items():assert sha(ROOT/'web'/p)==h,p
 for row in r['screenshots']:assert sha(source/row['file'])==row['sha256']
 code=subprocess.check_output(['git','show',r['source_commit']+':tests/browser/test_quest_collection_live.py'],cwd=ROOT,text=True)
 ns={'__file__':str(ROOT/'tests/browser/test_quest_collection_live.py'),'__name__':'frozen_review'};exec(compile(code,'frozen_review','exec'),ns)
 last=next(x['state'] for x in r['steps'] if x['step']=='before_owned_cleanup');entry=next(x['state'] for x in r['steps'] if x['step']=='entry_181')
 reference=ns['resume_reference']();pocket=r['preparation_hp']['after']['world']['inventory']['pocket'];ns['assets'](reference,last,r['events'],pocket=pocket)
 raw=source/'transition-packets-epoch181.ndjson';rows=[json.loads(x) for x in raw.read_text().splitlines()]
 assert all(x['epoch']==181 for x in rows);bodies=[bytes.fromhex(x['data']) for x in rows]
 entries=[map_entry(bytes.fromhex(x['data']),x['received_ms']) for x in rows if x['data'].startswith('66')]
 assert len(entries)==1 and entries[0]['map']=='003' and entries[0]['player']['cell']==[142,137]
 inventories=[inventory_entry(b) for b in bodies if b[0]==0x68];assert inventories==[entry['world']['inventory']]
 bc=[b for b in bodies if b[0]==0xbc];assert len(bc)==20
 for index,(b,record) in enumerate(zip(bc,r['preparation_growth'])):
  assert len(b)==33 and b[1]==3;v=struct.unpack('<15HB',b[2:]);observed=dict(stats=list(v[:14]),free_points=v[14],budget=v[15])
  assert record['receipt']['observed']==observed and record['receipt']['status']=='confirmed'
  assert record['body']['attribute']==('power' if index<10 else 'accuracy')
  assert record['body']['expected']['free_points']==34-index and observed['free_points']==33-index
 assert len({x['body']['request_id'] for x in r['preparation_growth']})==20
 changes=[inventory_delta(b) for b in bodies if b[0]==0x85];assert changes==[(12,pocket['12'])] and pocket['12']['count']==1
 growth=[player_growth_notice(b) for b in bodies if b[0] in (0xb6,0xb8)];assert len(growth)==2 and growth[0]['level']==9 and growth[1]['experience']=='2500'
 drops=[ground_entry(b) for b in bodies if b[0]==0x70];assert [(d['kind'],d.get('item',d.get('resource'))) for d in drops]==[(0,4375),(0,5904),(0,356),(1,252)]
 own=[attack_event(b,entry['world']['player']['entity_id']) for b in bodies if b[0]==0x7b]
 assert [e['damage'] for e in own]==[0,0,11,8] and r['fights'][0]['kill_verified']
 assert [int.from_bytes(b[1:],'little') for b in bodies if b[0]==0xbe]==[114290]
 assert last['world']['player']['gold']==114290 and last['world']['player']['hp']==41 and last['world']['player']['free_points']==19
 ns['offline'](r['terminal_state'],182,attempt=181,zones=1,retry=0)
 try:ns['drop_expected'](last,7)
 except KeyError as e:assert e.args==('item',)
 else:raise AssertionError('Original failure was not reproduced')
 return dict(status='failed_driver_core_filter_with_verified_growth_heal_kill_and_random_bead',source_commit=r['source_commit'],actual_game_server=True,actual_browser=True,report_sha256=sha(source/'report.json'),source_files_checked=len(r['source_sha256']),tracked_equal_git=checked,loaded_static_files=len(r['static_sha256']),raw_non_auth_packets=len(rows),raw_sha256=sha(raw),full_other_assets_unchanged=True,actual_growth_points=20,allocation_free_points=[34,14],normal_potion=dict(slot=12,item=3704,before=2,after=1,request_id=r['preparation_hp']['body']['request_id']),battle=dict(own_damage=[0,0,11,8],level=[8,9],gold=[56295,114290],experience='2500',random_drops=drops),terminal=dict(epoch=182,retry=0,closed_attempt=181),final_player=last['world']['player'],last_reported_segment={k:last['latest'][0][k] for k in ('cell','target')},limits=['No pickup, recovery or new SQL in this run.','Original report remains failed; core is a separate record without ordinary item/count fields.','Saved final cell must be confirmed by next new66.'])
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 result=review(a.source.resolve());a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(result['status'])
