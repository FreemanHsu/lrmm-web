import ast,hashlib,json,sys
from copy import deepcopy
from pathlib import Path
from collections import Counter
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path('/private/tmp/t1052-actual-review');sys.path.insert(0,str(ROOT/'gateway'))
from entry import map_entry,pet_entry
from gameplay import inventory_entry,inventory_delta
from pet_view import PetView
rp=ROOT/'var/t1052-actual01/report.json';pp=rp.parent/'packets.ndjson';r=json.loads(rp.read_text());rows=[dict(json.loads(t),line=i+1) for i,t in enumerate(pp.read_text().splitlines())]
steps={v['step']:v['state'] for v in r['steps']};fresh=steps['quick_item_fresh'];before=steps['quick_item_before_use'];result=steps['quick_item_result'];reload=steps['quick_item_hard_reload'];pre=steps['quick_item_before_resync'];recovered=steps['quick_item_recovered'];last=steps['root_failed_current'];req=next(x for x in r['requests'] if x['path']=='/api/inventory/use-stat')['body']
def diff(a,b,path=''):
 if type(a)!=type(b):return [{'path':path,'before':a,'after':b}]
 if isinstance(a,dict):return sum((diff(a.get(k),b.get(k),path+'/'+str(k)) for k in sorted(set(a)|set(b))),[])
 if isinstance(a,list):
  if len(a)!=len(b):return [{'path':path,'before':a,'after':b}]
  return sum((diff(x,y,path+'/'+str(i)) for i,(x,y) in enumerate(zip(a,b))),[])
 return [] if a==b else [{'path':path,'before':a,'after':b}]
def extract_fn(file,name,env):
 tree=ast.parse((ROOT/file).read_text());node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==name);exec(compile(ast.Module(body=[node],type_ignores=[]),'read-only-'+name,'exec'),env);return env[name]
env={'deepcopy':deepcopy};extract_fn('tests/browser/live_owned_session.py','stable_assets',env);assets=extract_fn('tests/browser/test_map113_live.py','assets',env)
def packets(s):return [(row,bytes.fromhex(row['data'])) for row in rows if row['epoch']==s['epoch'] and row['received_ms']<=s['bridge_ms']]
entries=[];replays=[]
for label,s in [('fresh',fresh),('recovered',recovered)]:
 ps=packets(s);a=[(row,map_entry(b,row['received_ms'])) for row,b in ps if b[0]==0x66];b=[(row,inventory_entry(b)) for row,b in ps if b[0]==0x68];pets=[(row,PetView.from_packet(raw).public()) for row,raw in ps if raw[0]==0x67]
 assert len(a)==len(b)==1;assert b[0][1]==s['world']['inventory'];assert sorted(raw[1:].hex() for row,raw in ps if raw[0]==0x67)==sorted(p['record_hex'] for p in s['world']['pets'].values())
 p=a[0][1]['player'];assert a[0][1]['map']==s['world']['map'] and all(p[k]==s['world']['player'][k] for k in ('name','type','entity_id','stats','gold','experience','level'))
 entries.append({'label':label,'epoch':s['epoch'],'entry_generation':s['entry_generation'],'66_line':a[0][0]['line'],'68_line':b[0][0]['line'],'67_lines':[x[0]['line'] for x in pets],'map':a[0][1]['map'],'player':{k:p[k] for k in ('name','type','entity_id','stats','gold','experience','level')},'source':b[0][1]['pocket']['18'],'all67_exact':True,'full68_exact':True})
for label,s in [(k,steps[k]) for k in steps if k.startswith('quick_item')]+[('root_failed_current',last)]:
 tracked={};origins={}
 for row,b in packets(s):
  if b[0]==0x66:tracked[3]=map_entry(b,row['received_ms'])['player']['stats'];origins[3]=row['line']
  elif b[0]==0x67:
   p=pet_entry(b)
   if p['storage']==0:tracked[p['slot']]=p['stats'];origins[p['slot']]=row['line']
  elif b[0]==0xbc and b[1] in tracked:
   assert len(b)==31;tracked[b[1]]=[int.from_bytes(b[i:i+2],'little') for i in range(2,30,2)]
  elif b[0]==0xbd and b[1] in tracked:
   assert len(b)==5;tracked[b[1]][b[2]]=int.from_bytes(b[3:],'little')
 for actor,st in tracked.items():assert st==(s['world']['player'] if actor==3 else s['world']['pets']['0:'+str(actor)])['stats'],(label,actor)
 replays.append({'label':label,'epoch':s['epoch'],'all14_owner_active_stats_match':True,'stats':{str(a):v[10:14] for a,v in tracked.items()}})
asset_diffs={label:diff(assets(fresh['world']),assets(s['world'])) for label,s in [('result',result),('reload',reload),('pre_resync',pre),('recovered',recovered),('last',last)]}
raw_diffs=[]
for key,old in fresh['world']['pets'].items():
 new=recovered['world']['pets'][key];x=bytes.fromhex(old['record_hex']);y=bytes.fromhex(new['record_hex']);assert len(x)==len(y)==120 and hashlib.sha256(y).hexdigest()==new['raw_hash'];changed=[i for i,(a,b) in enumerate(zip(x,y)) if a!=b]
 raw_diffs.append({'pet':key,'resource':old['resource'],'offsets':changed,'vitals_raw_before':pet_entry(b'\x67'+x)['stats'][10:14],'vitals_raw_after':pet_entry(b'\x67'+y)['stats'][10:14],'record92_before':x[92:96].hex(),'record92_after':y[92:96].hex(),'record96_before':x[96:100].hex(),'record96_after':y[96:100].hex(),'equipment_items':old['equipment_items'],'duration_before':old['equipment_durations'],'duration_after':new['equipment_durations'],'unclassified_offsets':[i for i in changed if i not in set(range(96,100))| (set(range(82,86)) if old['storage']==0 else set()) | (set(range(104,108))|set(range(110,114))|set(range(116,120)) if key=='0:0' and old['resource']==543 and old['equipment_items']==[3709]*3 else set())]})
updates=[{'line':row['line'],'epoch':row['epoch'],'received_ms':row['received_ms'],'delta':inventory_delta(b)} for row,b in packets(result) if b[0]==0x85 and row['received_ms']>=before['bridge_ms']]
bds=[{'line':row['line'],'epoch':row['epoch'],'received_ms':row['received_ms'],'actor':b[1],'stat':b[2],'value':int.from_bytes(b[3:],'little')} for row in rows for b in [bytes.fromhex(row['data'])] if b[0]==0xbd]
writes=lambda s:{k:v for k,v in s['packet_counts'].items() if k.startswith('zone:send:')}
summary={'report_sha256':hashlib.sha256(rp.read_bytes()).hexdigest(),'packet_sha256':hashlib.sha256(pp.read_bytes()).hexdigest(),'packet_hash_matches_report':hashlib.sha256(pp.read_bytes()).hexdigest()==r['raw_sha256'],'packet_lines':len(rows),'entries':entries,'all_snapshot_stats_replayed':replays,'asset_diffs':asset_diffs,'pet_raw_diffs':raw_diffs,'85':updates,'BD':bds,'writes':{k:writes(s) for k,s in [('fresh',fresh),('before',before),('result',result),('reload',reload),('pre_resync',pre),('recovered',recovered),('last',last),('terminal',r['terminal_state'])]},'elapsed_entry_seconds':(recovered['bridge_ms']-fresh['bridge_ms'])/1000,'terminal':{k:r['terminal_state'][k] for k in ('epoch','retry','phase','connected','ready','world','latest','pending','transport')},'http_windows':r['http_dispatch_windows'],'source_stable_recorded':r['source_hashes_stable'],'current_source_changed':[p for p,h in r['source_sha256'].items() if not (ROOT/p).is_file() or hashlib.sha256((ROOT/p).read_bytes()).hexdigest()!=h]}
(OUT/'analysis.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2));print(json.dumps({k:summary[k] for k in ('report_sha256','packet_sha256','packet_lines','asset_diffs','pet_raw_diffs','85','BD','writes','elapsed_entry_seconds','current_source_changed')},ensure_ascii=False,indent=2))
