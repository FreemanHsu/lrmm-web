"""One bounded owned enchant/GP/shared-bank SELECT after normal logout (875 or --material311)."""
import argparse,hashlib,json,subprocess,urllib.request
from datetime import datetime,timezone
from pathlib import Path
from check_inventory_save import load_credentials
from owned_console_query import run_fixed_query
ROOT=Path(__file__).resolve().parents[1]
OWNER='i.id_idx=h.id_idx AND i.hero_order=h.hero_order'
TARGET=OWNER+' AND i.socket_type=0 AND i.socket_num=12'
ITEM_FIELDS=('item_idx','count','opt','opt_level','duration','synergy','synergy_level','serial')
QUERY=('SELECT h.id_idx,h.hero_order,h.hero_type,h.gold,'
 '(SELECT COUNT(*) FROM gamedata.u_hero x WHERE x.id_idx=1 AND x.hero_order=2),'
 '(SELECT COUNT(*) FROM gamedata.u_store s WHERE s.id_idx=h.id_idx),'
 'COALESCE((SELECT s.store_gold FROM gamedata.u_store s WHERE s.id_idx=h.id_idx LIMIT 1),-1),'
 '(SELECT COUNT(*) FROM gamedata.u_item i WHERE '+TARGET+'),'+
 ','.join('COALESCE((SELECT i.`'+f+'` FROM gamedata.u_item i WHERE '+TARGET+' LIMIT 1),-1)'for f in ITEM_FIELDS)+','
 '(SELECT COUNT(*) FROM gamedata.u_item i WHERE '+OWNER+' AND i.socket_type=0 AND i.socket_num=13),'
 '(SELECT COUNT(*) FROM gamedata.u_item i WHERE '+OWNER+' AND i.item_idx=875)'
 " FROM gamedata.u_hero h WHERE h.id_idx=1 AND h.hero_order=2 AND h.hero_type=0 AND BINARY h.name=BINARY '1707120702' LIMIT 2;")

# Fixed reviewed slots only; report content is never interpolated into SQL.
RANDOM_SLOTS=tuple(range(12,19))
RANDOM_COLUMNS=['owner_id','hero_order','hero_type','carried_gold','hero_count','store_count','store_gold','name_matches']
_random_select=QUERY[:QUERY.index('(SELECT COUNT(*) FROM gamedata.u_item')]+"(BINARY h.name=BINARY '1707120702'),"
_random_parts=[]
for _slot in RANDOM_SLOTS:
 _where=OWNER+' AND i.socket_type=0 AND i.socket_num='+str(_slot)
 _random_parts.append('(SELECT COUNT(*) FROM gamedata.u_item i WHERE '+_where+')')
 RANDOM_COLUMNS.append('slot'+str(_slot)+'.rows')
 for _field in ITEM_FIELDS:
  _random_parts.append('COALESCE((SELECT i.`'+_field+'` FROM gamedata.u_item i WHERE '+_where+' LIMIT 1),-1)')
  RANDOM_COLUMNS.append('slot'+str(_slot)+'.'+_field)
for _item in (311,201):
 for _aggregate,_label in (('COUNT(*)','rows'),('COALESCE(SUM(i.`count`),0)','total_count')):
  _random_parts.append('(SELECT '+_aggregate+' FROM gamedata.u_item i WHERE '+OWNER+' AND i.item_idx='+str(_item)+')')
  RANDOM_COLUMNS.append('item'+str(_item)+'.'+_label)
RANDOM_QUERY=_random_select+','.join(_random_parts)+QUERY[QUERY.index(' FROM gamedata.u_hero h WHERE'):]
RANDOM_SERIAL_COLUMNS=[RANDOM_COLUMNS.index('slot'+str(slot)+'.serial')for slot in (12,14,15,16,17)]

def require(v,m):
 if not v:raise ValueError(m)
def offline(epoch):
 opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
 with opener.open('http://127.0.0.1:18800/api/state',timeout=5)as f:s=json.load(f)
 require(s['epoch']==epoch and s['phase']=='offline' and s['world']is None and not s['connected'] and s['transport']['zone_connections']==0,'Owned gateway must remain normally offline')
def expectation(r):
 require(r['status']=='observed_confirmed_requires_root_asset_review' and r['actual_game_server'] and not r['synthetic_events'] and r['ended_offline'] and r['normal_close_verified'],'Confirmed normal source required')
 states=[x['state']for x in r['steps']if x['step']=='final_assets'];require(len(states)==1,'Unique final state')
 w=states[0]['world'];op=r['receipts']['enchant_result'];target=op['expected_after']['target']
 require(w['player']['name']=='1707120702' and op['status']=='confirmed' and op['material_slot']==13 and op['material']['item']==875 and op['target_slot']==12 and target==dict(slot=12,item=201,count=1,option=1,option_level=1,duration=0,synergy=0,synergy_level=0),'Fixed completed875/201 result')
 require(w['inventory']['pocket']['12']==target and '13'not in w['inventory']['pocket'] and not any(x['item']==875 for group in w['inventory'].values()if isinstance(group,dict)for x in group.values()if isinstance(x,dict)),'Final source absence/target')
 f=r['final_wealth'];require(f['carried']==w['player']['gold'] and f['carried']+f['stored']==f['total'],'Final wealth consistency')
 return [1,2,0,f['carried'],1,1,f['stored'],1,201,1,1,1,0,0,0,None,0,0]
def random_expectation(r):
 require(r['status']=='observed_random_confirmed_requires_root_asset_review' and r['actual_game_server']is True and r['synthetic_events']is False and r['ended_offline']is True and r['normal_close_verified']is True and r['source_hashes_stable']is True and r['errors']==[],'Completed genuine random source required')
 require(r['observed_random_branches']==[1,2,3] and r['missing_random_branches']==[] and r['stop_reason']=='all_three_branches_observed' and r['fully_accepted']is False,'Bounded observed branches required, not full acceptance')
 def state(label):
  states=[x['state']for x in r['steps']if x['step']==label]
  require(len(states)==1,'Unique '+label+' state');return states[0]
 def item(slot,idx,count=1,option=0):
  return dict(slot=slot,item=idx,count=count,option=option,option_level=option,duration=0,synergy=0,synergy_level=0)
 initial=r['initial_assets'];pocket=dict(initial['inventory']['pocket'])
 require(initial['player']['name']=='1707120702' and initial['player']['type']==0 and pocket['12']==item(12,201,option=1) and r['protected_existing201']==pocket['12'] and all(str(slot)not in pocket for slot in range(13,19)) and initial['inventory']['equipment']=={},'Owned protected initial assets')
 require(not any(x['item']in (311,201) for k,x in pocket.items()if k!='12'),'No other initial related items')
 require(state('initial_assets')['world']['inventory']==initial['inventory'] and state('initial_assets')['world']['player']['gold']==initial['player']['gold'],'Initial state agrees')
 buy=r['receipts']['buy_result_311_batch6']
 require(buy['status']=='confirmed' and buy['item']==311 and buy['slot']==13 and buy['quantity']==6 and buy['unit_price']==buy['total_price']==0 and buy['gold_before']==buy['expected_gold_after']==initial['player']['gold'] and buy['inventory_observed']is True and buy['gold_observed']is True,'Confirmed free material batch')
 pocket['13']=item(13,311,6);gold=initial['player']['gold']
 attempts=r['random_attempts'];require(len(attempts)==5 and [a['branch']for a in attempts]==[1,2,2,2,3],'Reviewed five-attempt layout')
 ids=set()
 for n,a in enumerate(attempts,1):
  slot=13+n;before=item(slot,201);branch=a['branch'];after=item(slot,201,option=1)if branch==1 else before if branch==2 else None
  require(a['attempt']==n and type(a['request_id'])is str and a['request_id']not in ids,'Unique ordered attempt');ids.add(a['request_id'])
  receipt=r['receipts']['random_'+str(n)+'_result'];purchase=r['receipts']['buy_result_201_trial_'+str(n)]
  require(purchase['status']=='confirmed' and purchase['item']==201 and purchase['slot']==slot and purchase['quantity']==1 and purchase['unit_price']==purchase['total_price']==2500 and purchase['gold_before']==gold and purchase['expected_gold_after']==gold-2500 and purchase['inventory_observed']is True and purchase['gold_observed']is True,'Actual independent201 purchase')
  gold-=purchase['total_price']
  require(a['target_before']==before and a['target_after']==after and a['material_before']==pocket['13'] and a['material_after']==item(13,311,6-n),'Actual bounded random delta')
  require(receipt['status']=='confirmed' and receipt['profile_id']=='ordinary-hit-stone-311-v1' and receipt['request_id']==a['request_id'] and receipt['material_slot']==13 and receipt['target_slot']==slot and receipt['material']==a['material_before'] and receipt['target']==before and receipt['expected_after']==dict(material=a['material_after'],target=after) and receipt['observed']['material']is True and receipt['observed']['target']is True and receipt['observed']['result']['result']==branch,'Confirmed three-proof receipt')
  pocket['13']=a['material_after']
  if after is not None:pocket[str(slot)]=after
  observed=state('random_'+str(n)+'_confirmed')['world']
  require(observed['inventory']==dict(pocket=pocket,equipment={}) and observed['player']['gold']==gold,'Actual confirmed full inventory and GP')
 require(r['remaining311']==pocket['13'],'Remaining material agrees')
 for label in ('recovered','relogged','final_assets'):
  w=state(label)['world'];require(w['player']['name']=='1707120702' and w['player']['type']==0 and w['player']['gold']==gold and w['inventory']==dict(pocket=pocket,equipment={}),label+' actual inventory/GP agrees')
  ledger=[x for x in r['carried_gold_ledger']if x['phase']==label]
  require(len(ledger)==1 and ledger[0]['carried']==ledger[0]['expected']==gold and ledger[0]['initial']==initial['player']['gold'] and ledger[0]['purchase_cost']==12500,label+' gold ledger agrees')
 terminal=r['terminal_state'];require(type(terminal['epoch'])is int and terminal['phase']=='offline' and terminal['world']is None and terminal['connected']is False and terminal['transport']['zone_connections']==0 and terminal['transport']['last_close']['complete']is True and terminal['transport']['last_close']['epoch']==state('final_assets')['epoch'] and terminal['epoch']==state('final_assets')['epoch']+1,'Normal final logout')
 bank=r['historical_bank_reference'];require(bank['stored_gold']==4196989900 and bank['freshly_observed']is False and bank['no_bank_requests']is True and not any(x['path'].startswith('/api/storage/')for x in r['requests']),'Historical bank reference only')
 expected=[1,2,0,gold,1,1,bank['stored_gold'],1]
 for slot in RANDOM_SLOTS:
  row=pocket.get(str(slot))
  expected.extend([0]+[-1]*8 if row is None else [1]+[row[k]for k in ('item','count','option','option_level','duration','synergy','synergy_level')]+([0]if row['item']==311 else [None]))
 for idx in (311,201):
  items=[x for x in pocket.values()if x['item']==idx];expected.extend([len(items),sum(x['count']for x in items)])
 require(len(expected)==len(RANDOM_COLUMNS),'Selected expectation dimensions')
 return expected

def matching_rows(rows,expected,serial_columns):
 return (type(rows)is list and len(rows)==1 and type(rows[0])is list and len(rows[0])==len(expected) and all(type(v)is int for v in rows[0]) and all(v is None or rows[0][i]==v for i,v in enumerate(expected)) and all(rows[0][i]>0 for i in serial_columns))

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--material311',action='store_true');p.add_argument('--setup-doc',type=Path,required=True);p.add_argument('--report',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();src=a.report.resolve();out=a.output.resolve();require(src.is_relative_to(ROOT/'var')and out.parent==ROOT/'var' and not out.exists(),'Owned report and fresh var result')
 raw=src.read_bytes();report=json.loads(raw);expected=random_expectation(report)if a.material311 else expectation(report);query=RANDOM_QUERY if a.material311 else QUERY;serial_columns=RANDOM_SERIAL_COLUMNS if a.material311 else [15];epoch=report['terminal_state']['epoch'];offline(epoch)
 paths=(Path(__file__).relative_to(ROOT).as_posix(),'tools/owned_console_query.py','tools/check_inventory_save.py','tools/check_starter_reward_save.py');hashes={f:hashlib.sha256((ROOT/f).read_bytes()).hexdigest()for f in paths}
 r=dict(read_only=True,actual_game_server=False,query=query,report=str(src.relative_to(ROOT)),report_sha256=hashlib.sha256(raw).hexdigest(),source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),source_sha256=hashes,observed_at_utc=datetime.now(timezone.utc).isoformat(),expected=expected,serial_column=None if a.material311 else 15,serial_columns=serial_columns,columns=RANDOM_COLUMNS if a.material311 else None,material311=a.material311,complete=False,console_logged_out=False,limits=['Selected owned slots12..18 attributes, positive201 serials and zero311 serial, related totals, carriedGP and newly read bank gold compared with historical reference only.' if a.material311 else 'Selected owned target/location/attributes/serial, source absence, carriedGP and shared-bank gold only.','Serial is actually observed; not generated by webpage and not inferable from85.','Normal-logout save comparison, not crash durability or full database snapshot.'])
 try:
  q=run_fixed_query(load_credentials(a.setup_doc),query,allowed_queries=(query,));r.update(rows=q.get('tabular_rows',[]),console_logged_out=q['console_logged_out'],diagnostic=q.get('diagnostic'));offline(epoch)
  rows=r['rows'];r['complete']=(r['console_logged_out']is True and matching_rows(rows,expected,serial_columns))
  if a.material311:
   shape=(type(rows)is list and len(rows)==1 and type(rows[0])is list and len(rows[0])==len(expected) and all(type(v)is int for v in rows[0]))
   r['selected_new_read']=dict(carried_gold=rows[0][3]if shape else None,shared_bank_gold=rows[0][6]if shape else None,historical_bank_gold=report['historical_bank_reference']['stored_gold'],shared_bank_equals_historical=(rows[0][6]==report['historical_bank_reference']['stored_gold'])if shape else None)
 except Exception as e:r['error_type']=type(e).__name__
 r['source_hashes_stable']=src.read_bytes()==raw and hashes=={f:hashlib.sha256((ROOT/f).read_bytes()).hexdigest()for f in paths};r['complete'] &= r['source_hashes_stable'];out.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:r.get(k)for k in ('complete','console_logged_out','source_hashes_stable','error_type')}));return 0 if r['complete']else 1
if __name__=='__main__':main()
