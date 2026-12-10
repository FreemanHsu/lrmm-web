"""One bounded owned enchant save SELECT after normal logout (875/311/319/5910)."""
import argparse,hashlib,json,math,re,struct,subprocess,urllib.request
from copy import deepcopy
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

# T830: independent fixed query; neither report values nor CLI enter SQL.
OPTION_SLOTS=(12,13,14,18)
OPTION_COLUMNS=RANDOM_COLUMNS[:8].copy()
_option_parts=[]
for _slot in OPTION_SLOTS:
 _where=OWNER+' AND i.socket_type=0 AND i.socket_num='+str(_slot)
 _option_parts.append('(SELECT COUNT(*) FROM gamedata.u_item i WHERE '+_where+')')
 OPTION_COLUMNS.append('slot'+str(_slot)+'.rows')
 for _field in ITEM_FIELDS:
  _option_parts.append('COALESCE((SELECT i.`'+_field+'` FROM gamedata.u_item i WHERE '+_where+' LIMIT 1),-1)')
  OPTION_COLUMNS.append('slot'+str(_slot)+'.'+_field)
for _item in (201,311,319):
 for _aggregate,_label in (('COUNT(*)','rows'),('COALESCE(SUM(i.`count`),0)','total_count')):
  _option_parts.append('(SELECT '+_aggregate+' FROM gamedata.u_item i WHERE '+OWNER+' AND i.item_idx='+str(_item)+')')
  OPTION_COLUMNS.append('item'+str(_item)+'.'+_label)
OPTION_QUERY=_random_select+','.join(_option_parts)+QUERY[QUERY.index(' FROM gamedata.u_hero h WHERE'):]
OPTION_ALLOWED_QUERIES=(OPTION_QUERY,)
PUBLIC_ITEM_FIELDS=('slot','item','count','option','option_level','duration','synergy','synergy_level')

# T892: fixed selected items across actual sockets; no bank/auth/other owner read.
WEAR_COLUMNS=['owner_id','hero_order','hero_type','carried_gold','hero_count','item5910.rows']+['item5910.'+f for f in ('socket_type','socket_num')+ITEM_FIELDS]+['item311.rows','item311.total_count']
_wear_target=OWNER+' AND i.item_idx=5910'
WEAR_QUERY=('SELECT h.id_idx,h.hero_order,h.hero_type,h.gold,'
 '(SELECT COUNT(*) FROM gamedata.u_hero x WHERE x.id_idx=1 AND x.hero_order=2),'
 '(SELECT COUNT(*) FROM gamedata.u_item i WHERE '+_wear_target+'),'+
 ','.join('COALESCE((SELECT i.`'+f+'` FROM gamedata.u_item i WHERE '+_wear_target+' LIMIT 1),-1)'for f in ('socket_type','socket_num')+ITEM_FIELDS)+','
 '(SELECT COUNT(*) FROM gamedata.u_item i WHERE '+OWNER+' AND i.item_idx=311),'
 '(SELECT COALESCE(SUM(i.`count`),0) FROM gamedata.u_item i WHERE '+OWNER+' AND i.item_idx=311)'
 " FROM gamedata.u_hero h WHERE h.id_idx=1 AND h.hero_order=2 AND h.hero_type=0 AND BINARY h.name=BINARY '1707120702' LIMIT 2;")
WEAR_ALLOWED_QUERIES=(WEAR_QUERY,)

def wear_expectation(r):
 """Frozen T890 report contract; economic raw audit remains a separate root check."""
 require(r['mode']in ('wear5910','finish_worn5910') and r['actual_game_server']is True and r['synthetic_events']is False and r['source_hashes_stable']is True and r['errors']==[] and r['ended_offline']is True and r['normal_close_verified']is True,'Completed genuine wear5910 source required')
 finish_worn=r['mode']=='finish_worn5910'
 require(type(r['enchant_skipped'])is bool and type(r['wear_completed'])is bool,'Strict wear branch flags')
 branch=r['enchant_branch'];skipped=r['enchant_skipped']
 require((skipped and branch is None)or(not skipped and type(branch)is int and branch in (1,2)),'Bounded one-attempt branch')
 require(r['wear_completed']is (skipped or branch==1),'Wear completion must agree with branch')
 if finish_worn:
  require(skipped and branch is None and r['wear_completed']is True,'Finish-worn only completes one unequip')
 labels=[x['step']for x in r['steps']];require(len(labels)==len(set(labels)),'Unique snapshot labels')
 states={x['step']:x['state']for x in r['steps']}
 def selected(w,worn=False):
  inv=w['inventory']
  if worn:
   require(type(inv)is dict and set(inv)=={'pocket','equipment'} and type(inv['equipment'])is dict and set(inv['equipment'])=={'6'},'Finish-worn initial equipment6 only')
   _option_inventory(dict(pocket=inv['pocket'],equipment={}))
   _option_inventory(dict(pocket=inv['equipment'],equipment={}))
   require(inv['equipment']['6']==_option_item(6,5910,level=1) and not any(x['item']==5910 for x in inv['pocket'].values()),'Unique complete1/1 initially worn5910')
  else:_option_inventory(inv)
  p=w['player'];require(p['name']=='1707120702' and type(p['type'])is int and p['type']==0 and type(p['gold'])is int and 0<=p['gold']<=4200000000,'Owned fresh identity and GP')
  pocket=inv['pocket'];targets=[inv['equipment']['6']]if worn else [x for x in pocket.values()if x['item']==5910]
  require(len(targets)==1,'Unique full5910 in expected container required')
  materials=sorted((x for x in pocket.values()if x['item']==311),key=lambda x:x['slot'])
  require(all(x==_option_item(x['slot'],311,x['count'])for x in materials),'Ordinary complete311 records required')
  return targets[0],materials,p['gold']
 initial=r['initial_assets'];target,materials,gold=selected(initial,finish_worn)
 require(target==_option_item(target['slot'],5910,level=1 if skipped else 0),'Exact fresh5910 branch preimage')
 require(skipped or len(materials)==1,'One existing311 row required for bounded attempt')
 final=states['final_assets']['world'];after,remaining,final_gold=selected(final)
 require(final_gold==gold and after==dict(target,slot=after['slot'],option=1 if skipped or branch==1 else 0,option_level=1 if skipped or branch==1 else 0),'Full5910 final record and GP agree')
 if branch==2:require(after==target,'Failed enchant leaves target unchanged without wear')
 expected_materials=deepcopy(materials)
 if not skipped:
  expected_materials[0]['count']-=1
  if expected_materials[0]['count']==0:expected_materials=[]
 require(_option_equal(remaining,expected_materials),'Exactly one311 consumed, or unchanged when skipped')
 for label in ('initial_assets','recovered','relogged','final_assets'):
  s=states[label];require(type(s['epoch'])is int and s['epoch']>=0 and s['phase']=='online' and s['ready']is True,'Complete online '+label)
  require(_option_equal(selected(s['world'],finish_worn and label=='initial_assets'),selected(initial,finish_worn)if label=='initial_assets'else selected(final)),label+' selected inventory/GP agrees')
 require(states['initial_assets']['epoch']<states['recovered']['epoch']<states['relogged']['epoch']==states['final_assets']['epoch'],'Actual recovery and relogin epochs')
 receipts=r['receipts'];require(type(receipts)is dict,'Receipt map required')
 if finish_worn:require(set(receipts)=={'unequip_result'},'Finish-worn report has only the current unequip receipt')
 for key in ('random_1_result','equip_result','unequip_result'):
  if key in receipts:
   op=receipts[key];require(op['status']=='confirmed' and not op.get('prior_session'),'Only confirmed current receipts')
   if key=='random_1_result':require(not skipped and type(op['observed']['result']['result'])is int and op['observed']['result']['result']==branch,'Receipt branch differs')
   else:require(r['wear_completed'],'Failure must not claim wear receipts')
 terminal=r['terminal_state'];closed=states['final_assets']['epoch']
 require(type(terminal['epoch'])is int and terminal['epoch']==closed+1 and terminal['phase']=='offline' and terminal['ready']is False and terminal['world']is None and terminal['connected']is False and terminal['latest']==[] and type(terminal['transport']['zone_connections'])is int and terminal['transport']['zone_connections']==0 and terminal['transport']['last_close']['complete']is True and type(terminal['transport']['last_close']['epoch'])is int and terminal['transport']['last_close']['epoch']==closed,'Normal complete final logout')
 return [1,2,0,gold,1,1,0,after['slot']]+[after[k]for k in PUBLIC_ITEM_FIELDS[1:]]+[None,len(remaining),sum(x['count']for x in remaining)]

def wear_matching_rows(rows,expected):
 # Starter5910 serial is actually read, never inferred positive from201.
 return matching_rows(rows,expected,[]) and rows[0][WEAR_COLUMNS.index('item5910.serial')]>=0

def wear_archive(report,directory):
 raw=(directory/'packets.ndjson').read_bytes();digest=hashlib.sha256(raw).hexdigest()
 require(type(report['raw_sha256'])is str and re.fullmatch(r'[0-9a-f]{64}',report['raw_sha256']) and digest==report['raw_sha256'],'Raw archive hash differs')
 require(raw.strip(),'Nonempty actual packet archive required')
 return digest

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

def _option_item(slot,idx,count=1,level=0):
 return dict(slot=slot,item=idx,count=count,option=1 if level else 0,option_level=level,duration=0,synergy=0,synergy_level=0)

def _option_inventory(inv):
 require(type(inv)is dict and set(inv)=={'pocket','equipment'} and inv['equipment']=={} and type(inv['pocket'])is dict,'Complete unequipped inventory required')
 for key,row in inv['pocket'].items():
  require(type(key)is str and re.fullmatch(r'0|[1-9][0-9]?',key) and int(key)<80 and type(row)is dict and set(row)==set(PUBLIC_ITEM_FIELDS) and all(type(v)is int for v in row.values()) and row['slot']==int(key),'Strict complete inventory record')
  require(0<row['item']<=65535 and 0<row['count']<=65535 and 0<=row['duration']<=4294967295 and all(0<=row[k]<=255 for k in ('option','option_level','synergy','synergy_level')),'Inventory value range')

def _option_equal(a,b):
 return json.dumps(a,sort_keys=True,allow_nan=False)==json.dumps(b,sort_keys=True,allow_nan=False)

def _option_raw(proof,key,epoch,expected,before,after):
 rows=proof.get(key)
 require(type(before)in (int,float) and type(after)in (int,float) and math.isfinite(before) and math.isfinite(after) and before<after,'Actual proof time interval')
 require(type(rows)is list and rows and all(type(row)is dict and type(row.get('epoch'))is int and row['epoch']==epoch and type(row.get('received_ms'))in (int,float) and before<row['received_ms']<=after and type(row.get('data'))is str and bytes.fromhex(row['data'])==expected for row in rows),'Missing or mismatched actual '+key)

def _option_delta(slot,row):
 return bytes((0x85,slot,0)) if row is None else bytes((0x85,slot,1))+struct.pack('<HHBBIBB',*(row[k]for k in PUBLIC_ITEM_FIELDS[1:]))

def option_expectation(r):
 """T828 existing report schema only; no network or report-derived SQL."""
 require(r['status']=='observed_option_upgrade_confirmed_requires_root_asset_review' and r['actual_game_server']is True and r['synthetic_events']is False and r['ended_offline']is True and r['normal_close_verified']is True and r['source_hashes_stable']is True and r['errors']==[] and r['fully_accepted']is False,'Completed genuine319 source required')
 require(type(r['random_attempt_limit'])is int and r['random_attempt_limit']==4,'Fixed four-attempt bound')
 labels=[x['step']for x in r['steps']];require(len(labels)==len(set(labels)),'Unique snapshot labels')
 states={x['step']:x['state']for x in r['steps']}
 initial=r['initial_assets'];pocket=deepcopy(initial['inventory']['pocket']);gold=initial['player']['gold']
 _option_inventory(initial['inventory'])
 require(initial['player']['name']=='1707120702' and type(initial['player']['type'])is int and initial['player']['type']==0 and type(gold)is int and 0<=gold<=4200000000,'Owned fresh identity and GP')
 require(pocket.get('12')==_option_item(12,201,level=1) and pocket.get('14')==_option_item(14,201,level=1) and pocket.get('13')==_option_item(13,311) and r['protected_existing201']==pocket['12'] and r['upgrade_target']==pocket['14'],'Exact fresh protected/target/311 slots')
 require(not any(x['item']==319 for x in pocket.values()) and next(i for i in range(80)if str(i)not in pocket)==18,'Reviewed first free material slot18 required')
 def state(label,expected,epoch=None):
  s=states[label];w=s['world'];_option_inventory(w['inventory'])
  require(type(s['epoch'])is int and s['ready']is True and s['phase']=='online' and (epoch is None or s['epoch']==epoch),'Current complete '+label)
  require(w['player']['name']=='1707120702' and type(w['player']['type'])is int and w['player']['type']==0 and type(w['player']['gold'])is int and w['player']['gold']==gold and w['inventory']==dict(pocket=expected,equipment={}),label+' full inventory/GP differs')
  return s
 initial_state=state('initial_assets',pocket);epoch=initial_state['epoch']
 state('fresh_entry',pocket,epoch);state('before_buy_319_batch4',pocket,epoch)
 requests=r['requests'];limits={'/api/login':2,'/api/characters/select':2,'/api/logout':2,'/api/move':24,'/api/shop/open':2,'/api/shop/close':2,'/api/shop/buy':1,'/api/inventory/enchant':4,'/api/resync':1}
 require(type(requests)is list and all(q['path']in limits and q['http_status']==200 for q in requests),'Unreviewed or rejected request')
 counts={path:sum(q['path']==path for q in requests)for path in limits}
 require(all(counts[path]<=limit for path,limit in limits.items()) and all(counts[path]==count for path,count in (('/api/login',2),('/api/characters/select',2),('/api/logout',2),('/api/shop/open',2),('/api/shop/close',2),('/api/shop/buy',1),('/api/resync',1))) and r['action_budget']==counts,'Bounded completed request chain')
 for q in requests:
  if q['path']=='/api/characters/select':require(q['body']['slot']==2 and q['body']['name']=='1707120702','Selected owner differs')
 buy=r['receipts']['buy_result_319_batch4'];buy_request=next(q for q in requests if q['path']=='/api/shop/buy')['body']
 require(all(type(buy[k])is int for k in ('item','slot','quantity','unit_price','total_price','gold_before','expected_gold_after','epoch','npc_resource')),'Strict purchase numeric fields')
 rid=buy['request_id'];require(type(rid)is str and re.fullmatch(r'[A-Za-z0-9_-]{1,80}',rid),'Purchase request ID')
 require(buy['kind']=='shop_purchase' and buy['status']=='confirmed' and not buy.get('prior_session') and buy['profile_id']=='ordinary-319-v1' and buy['item']==319 and buy['slot']==18 and buy['quantity']==4 and buy['unit_price']==buy['total_price']==0 and buy['gold_before']==buy['expected_gold_after']==gold and buy['inventory_observed']is True and buy['gold_observed']is True and buy['gold_received']is True and buy['epoch']==epoch and buy['npc_resource']==77,'Confirmed attributed free319 purchase')
 quote=buy_request['expected']
 require(all(type(quote[k])is int for k in ('resource','kind','quantity','base_price','total','tax_ratio')) and type(buy_request['epoch'])is int and type(buy_request['expected_resource'])is int,'Strict quote/epoch fields')
 require(buy_request['request_id']==rid and buy_request['epoch']==epoch and buy_request['expected_resource']==77 and quote['resource']==319 and quote['kind']==2 and quote['quantity']==4 and quote['base_price']==quote['total']==0 and quote['tax_ratio']==100 and quote['profile_id']=='ordinary-319-v1','Exact purchase intent')
 pocket['18']=_option_item(18,319,4)
 proof=r['raw_proofs']['buy_319_batch4']
 require(set(proof)=={'goldBE','slot85_18'},'Exact purchase raw proof keys')
 times=(states['before_buy_319_batch4']['bridge_ms'],states['buy_confirmed_319_batch4']['bridge_ms'])
 _option_raw(proof,'goldBE',epoch,b'\xbe'+gold.to_bytes(4,'little'),*times);_option_raw(proof,'slot85_18',epoch,_option_delta(18,pocket['18']),*times)
 state('buy_confirmed_319_batch4',pocket,epoch)
 attempts=r['random_attempts'];require(type(attempts)is list and 1<=len(attempts)<=4 and counts['/api/inventory/enchant']==len(attempts),'Actual bounded attempt chain')
 enchant_requests=[q['body']for q in requests if q['path']=='/api/inventory/enchant'];ids={rid};branches=[]
 for n,a in enumerate(attempts,1):
  code=a['branch'];label='upgrade_'+str(n)
  require(type(code)is int and code in (1,2,3,4) and type(a['attempt'])is int and a['attempt']==n and (n==1 or branches[-1]==2),'Only confirmed retained target may continue')
  branches.append(code);state('upgrade_trial_'+str(n)+'_full_before',pocket,epoch);state('before_'+label,pocket,epoch)
  material=deepcopy(pocket['18']);target=deepcopy(pocket['14'])
  remaining=dict(material,count=material['count']-1)if material['count']>1 else None
  after={1:dict(target,option_level=2),2:target,3:None,4:dict(target,option=0,option_level=0)}[code]
  require(_option_equal([a['target_before'],a['target_after'],a['material_before'],a['material_after']],[target,after,material,remaining]) and a['raw_proof_label']==label,'Actual upgrade delta chain')
  rid=a['request_id'];require(type(rid)is str and re.fullmatch(r'[A-Za-z0-9_-]{1,80}',rid) and rid not in ids,'Unique upgrade ID');ids.add(rid)
  body=dict(epoch=epoch,request_id=rid,material_slot=18,expected_material=material,target_slot=14,expected_target=target)
  require(_option_equal(enchant_requests[n-1],body),'Exact actual upgrade request')
  op=r['receipts'][label+'_result']
  require(type(op['material_slot'])is int and type(op['target_slot'])is int and ('epoch'not in op or type(op['epoch'])is int),'Strict receipt slots/epoch')
  require(op['kind']=='enchant_item' and op['status']=='confirmed' and not op.get('prior_session') and op['profile_id']=='ordinary-option-upgrade-319-v1' and op['request_id']==rid and op['material_slot']==18 and op['target_slot']==14 and op['material']==material and op['target']==target and op['expected_after']==dict(material=remaining,target=after) and op['observed']==dict(material=True,target=True,result=dict(result=code,target_slot=14 if code==1 else None)) and ('epoch'not in op or op['epoch']==epoch),'Confirmed upgrade three-proof receipt')
  require(op['observed']['material']is True and op['observed']['target']is True and type(op['observed']['result']['result'])is int,'Strict proof types')
  require(_option_equal([op['material'],op['target'],op['expected_after']],[material,target,dict(material=remaining,target=after)]),'Strict receipt item types')
  proof=r['raw_proofs'][label];require(set(proof)=={'slot85_18','slot85_14','enchantC4'},'Exact upgrade proof keys')
  times=(states['before_'+label]['bridge_ms'],states[label+'_confirmed']['bridge_ms'])
  _option_raw(proof,'slot85_18',epoch,_option_delta(18,remaining),*times);_option_raw(proof,'slot85_14',epoch,_option_delta(14,after),*times)
  _option_raw(proof,'enchantC4',epoch,bytes((0xc4,1,0,14))if code==1 else bytes((0xc4,code,0)),*times)
  for slot,row in ((18,remaining),(14,after)):
   if row is None:pocket.pop(str(slot))
   else:pocket[str(slot)]=row
  state(label+'_confirmed',pocket,epoch)
 observed=sorted(set(branches));last=branches[-1]
 require(last!=2 or len(attempts)==4,'Retained branch must reach fixed limit')
 require(r['observed_random_branches']==observed and r['missing_random_branches']==sorted(set((1,2,3,4))-set(observed)) and r['remaining319']==pocket.get('18') and r['stop_reason']=={1:'target_upgraded_to_level2',2:'four_attempt_limit',3:'target_destroyed',4:'target_property_cleared'}[last],'Observed branches/stop/material chain')
 recovered=state('recovered',pocket);relogged=state('relogged',pocket);final=state('final_assets',pocket,relogged['epoch'])
 require(epoch<recovered['epoch']<relogged['epoch'],'Actual recovery and relogin epochs')
 for label in ('recovered','relogged','final_assets'):
  ledger=[x for x in r['carried_gold_ledger']if x['phase']==label]
  require(len(ledger)==1 and ledger[0]==dict(phase=label,epoch=states[label]['epoch'],initial=gold,carried=gold,purchase_cost=0,expected=gold),label+' GP ledger')
 def terminal(s,closed):
  require(type(s['epoch'])is int and s['epoch']==closed+1 and s['phase']=='offline' and s['ready']is False and s['world']is None and s['connected']is False and s['latest']==[] and s['transport']['zone_connections']==0 and s['transport']['last_close']['complete']is True and s['transport']['last_close']['epoch']==closed,'Normal complete logout')
 require(len(r['completed_logouts'])==1,'One intermediate logout');terminal(r['completed_logouts'][0],recovered['epoch']);terminal(r['terminal_state'],final['epoch'])
 bank=r['historical_bank_reference'];require(type(bank['stored_gold'])is int and bank['stored_gold']==4196989900 and bank['freshly_observed']is False and bank['no_bank_requests']is True,'Bank is historical reference only')
 expected=[1,2,0,gold,1,1,None,1] # The new bank reading has no invented current preimage.
 for slot in OPTION_SLOTS:
  row=pocket.get(str(slot))
  expected.extend([0]+[-1]*8 if row is None else [1]+[row[k]for k in PUBLIC_ITEM_FIELDS[1:]]+([0]if row['item']in (311,319)else [None]))
 for idx in (201,311,319):
  rows=[row for row in pocket.values()if row['item']==idx];expected.extend([len(rows),sum(row['count']for row in rows)])
 require(len(expected)==len(OPTION_COLUMNS),'Selected319 expectation dimensions')
 return expected

def option_serial_columns(expected):
 return [OPTION_COLUMNS.index('slot'+str(slot)+'.serial')for slot in (12,14) if expected[OPTION_COLUMNS.index('slot'+str(slot)+'.rows')]==1]

def option_matching_rows(rows,expected):
 return matching_rows(rows,expected,option_serial_columns(expected)) and 0<=rows[0][6]<=4200000000

def option_archive(report,directory):
 """Bind reported proof rows to the immutable sibling archive before credentials."""
 raw=(directory/'packets.ndjson').read_bytes()
 require(hashlib.sha256(raw).hexdigest()==report['raw_sha256'],'Raw archive hash differs')
 rows=[json.loads(line)for line in raw.splitlines()if line.strip()]
 for label in ['buy_319_batch4']+['upgrade_'+str(n)for n in range(1,len(report['random_attempts'])+1)]:
  for proof in report['raw_proofs'][label].values():
   require(all(row in rows for row in proof),'Reported proof missing from actual archive')
 return hashlib.sha256(raw).hexdigest()

def matching_rows(rows,expected,serial_columns):
 return (type(rows)is list and len(rows)==1 and type(rows[0])is list and len(rows[0])==len(expected) and all(type(v)is int for v in rows[0]) and all(v is None or rows[0][i]==v for i,v in enumerate(expected)) and all(rows[0][i]>0 for i in serial_columns))

# T1173: fixed slot0 query, independent of all report/CLI values.
REFINED_QUERY="SELECT h.id_idx,h.hero_order,h.hero_type,h.gold,(SELECT COUNT(*) FROM gamedata.u_hero x WHERE x.id_idx=1 AND x.hero_order=0),(SELECT COUNT(*) FROM gamedata.u_item i WHERE i.id_idx=h.id_idx AND i.hero_order=h.hero_order AND i.item_idx=8593),(SELECT COALESCE(SUM(i.`count`),0) FROM gamedata.u_item i WHERE i.id_idx=h.id_idx AND i.hero_order=h.hero_order AND i.item_idx=8593),COALESCE((SELECT i.`socket_type` FROM gamedata.u_item i WHERE i.id_idx=h.id_idx AND i.hero_order=h.hero_order AND i.item_idx=8593 LIMIT 1),-1),COALESCE((SELECT i.`socket_num` FROM gamedata.u_item i WHERE i.id_idx=h.id_idx AND i.hero_order=h.hero_order AND i.item_idx=8593 LIMIT 1),-1),COALESCE((SELECT i.`item_idx` FROM gamedata.u_item i WHERE i.id_idx=h.id_idx AND i.hero_order=h.hero_order AND i.item_idx=8593 LIMIT 1),-1),COALESCE((SELECT i.`count` FROM gamedata.u_item i WHERE i.id_idx=h.id_idx AND i.hero_order=h.hero_order AND i.item_idx=8593 LIMIT 1),-1),COALESCE((SELECT i.`opt` FROM gamedata.u_item i WHERE i.id_idx=h.id_idx AND i.hero_order=h.hero_order AND i.item_idx=8593 LIMIT 1),-1),COALESCE((SELECT i.`opt_level` FROM gamedata.u_item i WHERE i.id_idx=h.id_idx AND i.hero_order=h.hero_order AND i.item_idx=8593 LIMIT 1),-1),COALESCE((SELECT i.`duration` FROM gamedata.u_item i WHERE i.id_idx=h.id_idx AND i.hero_order=h.hero_order AND i.item_idx=8593 LIMIT 1),-1),COALESCE((SELECT i.`synergy` FROM gamedata.u_item i WHERE i.id_idx=h.id_idx AND i.hero_order=h.hero_order AND i.item_idx=8593 LIMIT 1),-1),COALESCE((SELECT i.`synergy_level` FROM gamedata.u_item i WHERE i.id_idx=h.id_idx AND i.hero_order=h.hero_order AND i.item_idx=8593 LIMIT 1),-1),COALESCE((SELECT i.`serial` FROM gamedata.u_item i WHERE i.id_idx=h.id_idx AND i.hero_order=h.hero_order AND i.item_idx=8593 LIMIT 1),-1),(SELECT COUNT(*) FROM gamedata.u_item i WHERE i.id_idx=h.id_idx AND i.hero_order=h.hero_order AND i.item_idx=876),(SELECT COALESCE(SUM(i.`count`),0) FROM gamedata.u_item i WHERE i.id_idx=h.id_idx AND i.hero_order=h.hero_order AND i.item_idx=876),COALESCE((SELECT i.`socket_type` FROM gamedata.u_item i WHERE i.id_idx=h.id_idx AND i.hero_order=h.hero_order AND i.item_idx=876 LIMIT 1),-1),COALESCE((SELECT i.`socket_num` FROM gamedata.u_item i WHERE i.id_idx=h.id_idx AND i.hero_order=h.hero_order AND i.item_idx=876 LIMIT 1),-1),COALESCE((SELECT i.`item_idx` FROM gamedata.u_item i WHERE i.id_idx=h.id_idx AND i.hero_order=h.hero_order AND i.item_idx=876 LIMIT 1),-1),COALESCE((SELECT i.`count` FROM gamedata.u_item i WHERE i.id_idx=h.id_idx AND i.hero_order=h.hero_order AND i.item_idx=876 LIMIT 1),-1),COALESCE((SELECT i.`opt` FROM gamedata.u_item i WHERE i.id_idx=h.id_idx AND i.hero_order=h.hero_order AND i.item_idx=876 LIMIT 1),-1),COALESCE((SELECT i.`opt_level` FROM gamedata.u_item i WHERE i.id_idx=h.id_idx AND i.hero_order=h.hero_order AND i.item_idx=876 LIMIT 1),-1),COALESCE((SELECT i.`duration` FROM gamedata.u_item i WHERE i.id_idx=h.id_idx AND i.hero_order=h.hero_order AND i.item_idx=876 LIMIT 1),-1),COALESCE((SELECT i.`synergy` FROM gamedata.u_item i WHERE i.id_idx=h.id_idx AND i.hero_order=h.hero_order AND i.item_idx=876 LIMIT 1),-1),COALESCE((SELECT i.`synergy_level` FROM gamedata.u_item i WHERE i.id_idx=h.id_idx AND i.hero_order=h.hero_order AND i.item_idx=876 LIMIT 1),-1),COALESCE((SELECT i.`serial` FROM gamedata.u_item i WHERE i.id_idx=h.id_idx AND i.hero_order=h.hero_order AND i.item_idx=876 LIMIT 1),-1),(SELECT COUNT(*) FROM gamedata.u_item i WHERE i.id_idx=h.id_idx AND i.hero_order=h.hero_order AND i.item_idx=201),(SELECT COALESCE(SUM(i.`count`),0) FROM gamedata.u_item i WHERE i.id_idx=h.id_idx AND i.hero_order=h.hero_order AND i.item_idx=201),COALESCE((SELECT i.`socket_type` FROM gamedata.u_item i WHERE i.id_idx=h.id_idx AND i.hero_order=h.hero_order AND i.item_idx=201 LIMIT 1),-1),COALESCE((SELECT i.`socket_num` FROM gamedata.u_item i WHERE i.id_idx=h.id_idx AND i.hero_order=h.hero_order AND i.item_idx=201 LIMIT 1),-1),COALESCE((SELECT i.`item_idx` FROM gamedata.u_item i WHERE i.id_idx=h.id_idx AND i.hero_order=h.hero_order AND i.item_idx=201 LIMIT 1),-1),COALESCE((SELECT i.`count` FROM gamedata.u_item i WHERE i.id_idx=h.id_idx AND i.hero_order=h.hero_order AND i.item_idx=201 LIMIT 1),-1),COALESCE((SELECT i.`opt` FROM gamedata.u_item i WHERE i.id_idx=h.id_idx AND i.hero_order=h.hero_order AND i.item_idx=201 LIMIT 1),-1),COALESCE((SELECT i.`opt_level` FROM gamedata.u_item i WHERE i.id_idx=h.id_idx AND i.hero_order=h.hero_order AND i.item_idx=201 LIMIT 1),-1),COALESCE((SELECT i.`duration` FROM gamedata.u_item i WHERE i.id_idx=h.id_idx AND i.hero_order=h.hero_order AND i.item_idx=201 LIMIT 1),-1),COALESCE((SELECT i.`synergy` FROM gamedata.u_item i WHERE i.id_idx=h.id_idx AND i.hero_order=h.hero_order AND i.item_idx=201 LIMIT 1),-1),COALESCE((SELECT i.`synergy_level` FROM gamedata.u_item i WHERE i.id_idx=h.id_idx AND i.hero_order=h.hero_order AND i.item_idx=201 LIMIT 1),-1),COALESCE((SELECT i.`serial` FROM gamedata.u_item i WHERE i.id_idx=h.id_idx AND i.hero_order=h.hero_order AND i.item_idx=201 LIMIT 1),-1) FROM gamedata.u_hero h WHERE h.id_idx=1 AND h.hero_order=0 AND h.hero_type=0 AND BINARY h.name=BINARY 'arlen1707' LIMIT 2;"
REFINED_ALLOWED_QUERIES=(REFINED_QUERY,)
REFINED_COLUMNS=['owner_id', 'hero_order', 'hero_type', 'carried_gold', 'hero_count', 'item8593.rows', 'item8593.total_count', 'item8593.socket_type', 'item8593.socket_num', 'item8593.item_idx', 'item8593.count', 'item8593.opt', 'item8593.opt_level', 'item8593.duration', 'item8593.synergy', 'item8593.synergy_level', 'item8593.serial', 'item876.rows', 'item876.total_count', 'item876.socket_type', 'item876.socket_num', 'item876.item_idx', 'item876.count', 'item876.opt', 'item876.opt_level', 'item876.duration', 'item876.synergy', 'item876.synergy_level', 'item876.serial', 'item201.rows', 'item201.total_count', 'item201.socket_type', 'item201.socket_num', 'item201.item_idx', 'item201.count', 'item201.opt', 'item201.opt_level', 'item201.duration', 'item201.synergy', 'item201.synergy_level', 'item201.serial']

def _refined_helpers():
 import sys
 sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
 import test_equipment_enchant_live as flow
 import refined_attack_assets as assets
 from shop_purchase import OrdinaryPurchase
 from shop_purchase_profile import ordinary_purchase_profile
 from gameplay import inventory_delta
 from tree_handoff_flow import asset_observation as protected
 return flow,assets,OrdinaryPurchase,ordinary_purchase_profile,inventory_delta,protected

def _refined_int(value,low=0,high=2**53-1):
 require(type(value)is int and low<=value<=high,'Strict bounded integer required');return value

def _refined_file(path,files):
 path=Path(path).resolve();require(path.is_relative_to(ROOT.resolve()) and path.is_file(),'Owned existing source required')
 data=path.read_bytes();require(len(data)<=32*1024*1024,'Bounded evidence file required')
 digest=hashlib.sha256(data).hexdigest();key=str(path.relative_to(ROOT))
 require(key not in files or files[key]==digest,'Evidence changed during validation');files[key]=digest
 return data

def _refined_path(value):
 require(type(value)is str and not Path(value).is_absolute(),'Owned relative report path required')
 path=(ROOT/value).resolve();require(path.is_relative_to((ROOT/'var').resolve()) and path.name=='report.json','Owned var report reference required')
 return path

def _refined_bundle(path,status,files):
 raw=_refined_file(path,files);r=json.loads(raw)
 packets=_refined_file(path.with_name('packets.ndjson'),files)
 audit=json.loads(_refined_file(path.with_name('root-audit.json'),files))
 require(audit['status']==status and audit['report_sha256']==hashlib.sha256(raw).hexdigest()
         and audit['raw_sha256']==r['raw_sha256']==hashlib.sha256(packets).hexdigest(),'Required root audit/report/raw binding differs')
 rows=[json.loads(line)for line in packets.splitlines()if line.strip()]
 require(rows,'Nonempty raw archive required')
 sources=r['source_sha256'];require(type(sources)is dict and sources,'Frozen execution sources required')
 for name,digest in sources.items():
  require(type(name)is str and not Path(name).is_absolute() and '..' not in Path(name).parts
          and Path(name).parts[0] in ('gateway','web','tests','tools','docs','var')
          and type(digest)is str and re.fullmatch('[0-9a-f]{64}',digest),'Bounded execution source identity required')
  require(hashlib.sha256(_refined_file(ROOT/name,files)).hexdigest()==digest,'Execution source drift')
 return r,rows,audit

REFINED_TAIL_CLASS='current_owner29_slot14_authoritative_end_after_completed_recovery'
REFINED_TAIL_FAILURE={'type':'AssertionError','message':'Protected asset list changed'}

def _refined_steps(r,mode,audit=None):
 tail=mode=='prepared' and r['status']=='failed'
 if tail:
  require(type(audit)is dict and audit.get('original_status')=='failed'
          and _option_equal(audit.get('original_failure'),REFINED_TAIL_FAILURE)
          and audit.get('final_step')=='root_failed_current'
          and audit.get('post_recovery_effect_end',{}).get('classification')==REFINED_TAIL_CLASS
          and _option_equal(r.get('failure'),REFINED_TAIL_FAILURE) and r.get('root_action_required')is False
          and 'refined_attack_observed'not in r and 'normal_logout_owned_by_root'not in r
          and not any(x['step']=='refined_before_close'for x in r['steps']), 'Only audited post-recovery effect-end failure is eligible')
  require(len([x for x in r['root_assets']if x['stage']=='recovered'])==1,'One completed root recovery boundary required')
 require(r['mode']==mode and r['refined_attack_mode']==('acquisition'if mode=='acquire'else mode)
         and (tail or r['status']=='observed_refined_'+mode+'_requires_root_review' and r['refined_attack_observed']is True)
         and all(r[k]is True for k in ('actual_game_server','source_hashes_stable','ended_offline','normal_close_verified'))
         and r['synthetic_events']is False and r['errors']==[],'Completed genuine finite report required')
 final_label='root_failed_current'if tail else'refined_before_close'
 labels=('refined_fresh',final_label)+(('refined_before_enchant','refined_enchant_confirmed','refined_reloaded','refined_before_resync','refined_recovered')if mode=='prepared'else('refined_purchase_confirmed',))
 # Original snap+boundary emits this one label twice, with exactly the same
 # complete state. Preserve both originals; never deduplicate arbitrary rows.
 for label in {x['step']for x in r['steps']}:
  found=[x['state']for x in r['steps']if x['step']==label]
  require(len(found)==1 or label=='refined_before_resync' and len(found)==2 and _option_equal(found[0],found[1]),'Unexpected duplicate snapshot label')
 states={}
 for label in labels:
  found=[x['state']for x in r['steps']if x['step']==label];require(found,'Required '+label+' missing');states[label]=found[0]
 final=states[final_label];s=r['terminal_state'];t=s['transport'];close=t['last_close']
 require(_refined_int(s['epoch'])==_refined_int(final['epoch'])+1 and s['phase']=='offline'
         and s['ready']is False and s['connected']is False and s['world']is None and s['latest']==[]
         and _refined_int(t['zone_connections'])==0 and close['complete']is True
         and _refined_int(close['epoch'])==final['epoch'] and close['roles']==['login','manager','zone'],
         'Exact normal owned closure required')
 return states

def _refined_requests(r,prepared):
 limits={'/api/login':1,'/api/characters/select':1,'/api/logout':1}
 limits.update({'/api/inventory/enchant':1,'/api/resync':1}if prepared else
               {'/api/move':12,'/api/shop/open':2,'/api/shop/close':2,'/api/shop/buy':1})
 rows=r['requests'];require(type(rows)is list,'Actual requests required')
 for row in rows:
  require(row['path']in limits and type(row['http_status'])is int and row['http_status']==200,'Unexpected or failed request')
 for path,limit in limits.items():
  count=sum(x['path']==path for x in rows)
  require(count<=limit and (path=='/api/move' or count==limit),'Exact finite request count required')
 select=next(x['body']for x in rows if x['path']=='/api/characters/select')
 require(type(select['slot'])is int and select['slot']==0 and select['name']=='arlen1707','Owned slot0 selection required')
 require(rows[0]['path']=='/api/login' and rows[1]['path']=='/api/characters/select' and rows[-1]['path']=='/api/logout','Ordered authentication/close required')
 if prepared:require([q['path']for q in rows]==list(limits)[:2]+['/api/inventory/enchant','/api/resync','/api/logout'],'One enchant then recovery then close required')
 return next(x['body']for x in rows if x['path']==('/api/inventory/enchant'if prepared else'/api/shop/buy'))

def _refined_selected(s):
 inv=s['world']['inventory'];gold=_refined_int(s['world']['player']['gold'],high=0xffffffff)
 selected={}
 for item in (8593,876,201):
  found=[(group,row)for group,rows in inv.items()for row in rows.values()if row['item']==item]
  require(len(found)<=1 and (not found or found[0][0]=='pocket'),'Unique selected pocket row required')
  selected[item]=deepcopy(found[0][1])if found else None
  if found and item in (8593,876):
   row=found[0][1]
   require(type(row['count'])is int and 1<=row['count']<=999
           and all(type(row[k])is int and row[k]==0 for k in ('option','option_level','duration','synergy','synergy_level')),
           'Ordinary selected stack required')
 require(selected[201]is not None,'Unique target201 required')
 return gold,selected

def _refined_tail(r,states,rows,audit,assets,protected):
 """Exact45/BC tail only; replay actual projections before copying effects."""
 from skill_effects import skill_effects,reset_skill_effect_state,apply_skill_effect_snapshot,reduce_skill_effects
 before=states['refined_recovered'];after=states['root_failed_current']
 for key in ('epoch','entry_generation','retry','transport','map'):
  require(assets.equal(before[key],after[key]),'Effect-end tail context changed')
 require(before['bridge_ms']<after['bridge_ms'],'Ordered effect-end tail snapshots required')
 suffix=[]
 for row in rows:
  stamp=row['received_ms']
  require(type(stamp)in(int,float) and math.isfinite(stamp),'Finite original receive clock required')
  if stamp>before['bridge_ms']:suffix.append(row)
 require(len(suffix)==2 and all(type(x['epoch'])is int and x['epoch']==before['epoch']
         and x['received_ms']<=after['bridge_ms']for x in suffix)
         and suffix[0]['received_ms']<suffix[1]['received_ms'],'Unique ordered45/BC tail and no later packets required')
 event=skill_effects(bytes.fromhex(suffix[0]['data']));p=before['world']['player'];owner=p['entity_id']
 require(assets.equal(p['effects'],[{'kind':29,'slot':14}]) and assets.equal(event,
         dict(kind=3,entity=owner,action=1,effects=[dict(skill=29,effect=14)])),'Only current owner29/14 end is eligible')
 model=apply_skill_effect_snapshot(reset_skill_effect_state(before['epoch'],owner),bytes((1,29,14)),epoch=before['epoch'],entity=owner)
 require(assets.equal(model.public(),before['world']['skill_effects']),'Complete original recovered effect state required')
 model=reduce_skill_effects(model,event,epoch=before['epoch'])
 packet=bytes.fromhex(suffix[1]['data']);require(len(packet)==33 and packet[:2]==b'\xbc\x03','Exact owner BC required')
 stats=list(struct.unpack_from('<14H',packet,2));free=int.from_bytes(packet[30:32],'little');budget=packet[32]
 require(assets.equal(stats,p['stats']) and assets.equal(free,p['free_points'])
         and assets.equal(p['budget'],7) and budget==5,'Only unchanged stats/free-points and actual budget7-to5 allowed')
 world=deepcopy(before['world']);latest=deepcopy(before['latest'])
 world['skill_effects']=model.public();world['player'].update(effects=[],stats=stats,free_points=free,budget=budget,hp=stats[10],max_hp=stats[12])
 require(len(latest)==1 and assets.equal(latest[0]['slot'],0) and assets.equal(latest[0]['budget'],7),'One exact owner motion preimage required')
 latest[0]['budget']=budget
 require(assets.equal(world,after['world']) and assets.equal(latest,after['latest']),'Entire actual world/latest must replay exactly from45/BC')
 counts=deepcopy(before['packet_counts'])
 for opcode in (0x45,0xbc):
  key='zone:receive:'+str(opcode);counts[key]=_refined_int(counts.get(key,0))+1
 require(assets.equal(counts,after['packet_counts']),'Tail must contain only one45 and oneBC counter increment')
 normalized=deepcopy(after);normalized['world']['player']['effects']=deepcopy(p['effects'])
 expected=dict(classification=REFINED_TAIL_CLASS,raw=suffix,event=event,model=model.public(),
  budget_before=7,budget_after=5,entire_world_and_latest_replayed=True,
  asset_observation=protected(before,before,normalized),
  full_asset_observation=assets.asset_observation(states['refined_fresh'],before,normalized,r['refined_attack_receipts']))
 require(assets.equal(audit['post_recovery_effect_end'],expected),'Root effect-end receipt differs from independent exact replay')
 return expected

def _refined_loading_reference(r,files):
 ref=r['acquisition_fresh_mapping'].get('loading_reference')
 if ref is None:return
 path=_refined_path(ref['report_path'])
 raw=_refined_file(path,files);audit_raw=_refined_file(path.with_name('root-loading-audit.json'),files)
 packets=_refined_file(path.with_name('packets.ndjson'),files);audit=json.loads(audit_raw);source=json.loads(raw)
 require(hashlib.sha256(raw).hexdigest()==ref['report_sha256']==audit['report_sha256']
         and hashlib.sha256(audit_raw).hexdigest()==ref['audit_sha256']
         and hashlib.sha256(packets).hexdigest()==ref['raw_sha256']==audit['raw_sha256']==source['raw_sha256']
         and audit['status']=='root_zero_business_loading_verified' and audit['no_business']is True
         and ref['anchor_step']=='refined_fresh','Original zero-business loading reference drift')

def refined_expectation(src):
 """All local source/raw/model/asset checks precede any credential loading."""
 flow,assets,Purchase,profile,delta,protected=_refined_helpers();files={}
 r,rows,audit=_refined_bundle(src,'root_prepared_enchant_verified',files);states=_refined_steps(r,'prepared',audit)
 tail=r['status']=='failed';final_label='root_failed_current'if tail else'refined_before_close'
 _refined_loading_reference(r,files)
 ref=r['acquisition_fresh_mapping']['reference'];acqpath=_refined_path(ref['report_path'])
 require(acqpath!=src,'Independent acquisition report required')
 acq,arows,_=_refined_bundle(acqpath,'root_acquisition_verified',files);astates=_refined_steps(acq,'acquire')
 require(files[str(acqpath.relative_to(ROOT))]==ref['report_sha256']
         and files[str(acqpath.with_name('root-audit.json').relative_to(ROOT))]==ref['audit_sha256'],'Acquisition reference hash differs')
 for report,ss,raw,prepared in ((acq,astates,arows,False),(r,states,rows,True)):
  initial=ss['refined_fresh'];final=ss[final_label if prepared else'refined_before_close'];body=_refined_requests(report,prepared)
  receipts=report['refined_attack_receipts'];kind='enchant'if prepared else'purchase'
  require(type(receipts)is list and len(receipts)==1 and receipts[0]['kind']==kind,'Exactly one completed business required')
  rec=receipts[0];before,after,op=rec['before'],rec['after'],rec['receipt']
  require(assets.equal(after,ss['refined_'+kind+'_confirmed']) and op['request_id']==body['request_id'],'Actual record/snapshot/request binding differs')
  flow.refined_current(initial,maps=('057',));flow.refined_current(final,maps=('057',))
  require(before['epoch']==after['epoch']==initial['epoch'] and before['entry_generation']==after['entry_generation']==initial['entry_generation'],'No recovery ACK')
  if prepared:
   _refined_int(body['epoch'],1)
   require(assets.equal(before,ss['refined_before_enchant']),'Exact enchant before snapshot required')
   proof=flow.refined_enchant_proof(before,after,body,raw)
   packets=[bytes.fromhex(x['data'])for x in proof['raw']]
   require([p[0]for p in packets]==[0x85,0xc4,0x85]
           and packets[0][1]==body['material_slot'] and packets[2][1]==body['target_slot'],'Original material85/C4/target85 order required')
   require(assets.equal(proof,report['refined_enchant_proof']),'Recorded proof differs from original replay')
   recovered=ss['refined_recovered'];reloaded=ss['refined_reloaded'];pre=ss['refined_before_resync']
   require(after['bridge_ms']<=reloaded['bridge_ms']<=pre['bridge_ms']<recovered['bridge_ms']<=final['bridge_ms']
           and reloaded['epoch']==pre['epoch']==after['epoch']
           and assets.equal(reloaded['world']['inventory_operation'],op)
           and flow.writes(after)==flow.writes(reloaded)==flow.writes(pre)
           and recovered['epoch']>after['epoch'] and recovered['entry_generation']>after['entry_generation']
           and final['epoch']==recovered['epoch'] and recovered['world']['inventory_operation']is None
           and flow.writes(recovered)==flow.writes(final)=={'zone:send:100':1,'zone:send:105':1},'Completed refresh/recovery sequence required')
   resync=next(q['body']for q in report['requests']if q['path']=='/api/resync')
   require(assets.equal(resync,{'epoch':pre['epoch']}),'Exact completed resync body required')
  else:
   catalog=before['shop_session']['catalog'];quote,row=flow.reviewed_quote(catalog,201)
   wanted=dict(epoch=before['epoch'],npc_key='5:'+str(catalog['npc']),expected_resource=33,
               revision=catalog['revision'],slot=row['slot'],expected=quote,request_id=op['request_id'])
   require(assets.equal(body,wanted),'Exact current purchase request required')
   flow.one_command(before,after,157)
   events=[x for x in flow.refined_interval(raw,before,after)if bytes.fromhex(x['data'])[0]in(0x85,0xbe)]
   require(len(events)==2 and [bytes.fromhex(x['data'])[0]for x in events]==[0x85,0xbe],'Unique ordered purchase85/BE required')
   model=Purchase(op['request_id'],before['world']['inventory']['pocket'],before['world']['player']['gold'],0,
                  profile=profile(201),quantity=1,unit_price=quote['base_price'])
   pocket=deepcopy(before['world']['inventory']['pocket']);slot,item=delta(bytes.fromhex(events[0]['data']))
   require(item is not None,'Actual ordinary purchase record required');pocket[str(slot)]=item
   model.observe_inventory(pocket,slot,1);packet=bytes.fromhex(events[1]['data'])
   require(len(packet)==5,'Exact BE required');gold=int.from_bytes(packet[1:],'little');model.observe_gold(gold,2)
   require(model.public()['status']=='confirmed' and all(assets.equal(op.get(k),v)for k,v in model.public().items())
           and assets.equal(pocket,after['world']['inventory']['pocket']) and gold==after['world']['player']['gold'],'Actual purchase model/after mismatch')
  # Check every saved complete snapshot, including actual root arm/dispatch.
  endpoint=ss['refined_recovered']if prepared and tail else final
  snapshots=[x['state']for x in report['steps']if x.get('state',{}).get('phase')=='online'
             and x['state'].get('ready')is True and initial['bridge_ms']<=x['state']['bridge_ms']<=endpoint['bridge_ms']]
  snapshots += [x['state']for x in report.get('root_write_preimages',[])
                if initial['bridge_ms']<=x['state']['bridge_ms']<=endpoint['bridge_ms']]
  for s in sorted(snapshots,key=lambda s:s['bridge_ms']):
   # The complete receipt after-image remains the comparison endpoint for
   # prewrite snapshots; nothing uses a partial snapshot to finish a receipt.
   assets.asset_observation(initial,s,endpoint,receipts)
  assets.asset_observation(initial,after,endpoint,receipts)
  if prepared and tail:_refined_tail(report,ss,raw,audit,assets,protected)
 afinal=astates['refined_before_close'];fresh=states['refined_fresh']
 require(assets.equal(_refined_selected(afinal),_refined_selected(fresh)), 'Acquisition final/prepared fresh selected mapping differs')
 require(acq['terminal_state']['epoch']<fresh['epoch']
         and r['acquisition_fresh_mapping']['before_epoch']==afinal['epoch']
         and r['acquisition_fresh_mapping']['fresh_epoch']==fresh['epoch'],'Fresh acquisition mapping epochs differ')
 gold,selected=_refined_selected(states[final_label]);expected=[1,0,0,gold,1]
 for item in (8593,876,201):
  row=selected[item]
  expected.extend([0,0]+[-1]*10 if row is None else [1,row['count'],0,row['slot']]+[row[k]for k in PUBLIC_ITEM_FIELDS[1:]]+[None if item==201 else 0])
 require(len(expected)==41,'Fixed selected dimensions')
 return expected,r,files

def refined_matching_rows(rows,expected):
 return matching_rows(rows,expected,[REFINED_COLUMNS.index('item201.serial')])

def refined_offline(epoch,closed):
 opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
 with opener.open('http://127.0.0.1:18800/api/state',timeout=5)as response:s=json.load(response)
 require(type(s['epoch'])is int and s['epoch']==epoch and s['phase']=='offline' and s['world']is None
         and s['ready']is False and s['connected']is False and s['latest']==[] and s['pending']is None
         and type(s['transport']['zone_connections'])is int and s['transport']['zone_connections']==0
         and _option_equal(s['transport']['last_close'],closed),'Owned complete offline boundary changed')

def _refined_source_hashes():
 import sys
 paths={Path(__file__).resolve(),ROOT/'tools/owned_console_query.py',ROOT/'tools/check_inventory_save.py',
        ROOT/'tools/check_starter_reward_save.py',ROOT/'tests/unit/test_refined_attack_save.py',
        ROOT/'docs/tasks/T1173-refined-attack-save-contract.md',ROOT/'docs/tasks/T1173-refined-attack-save.md',
        ROOT/'docs/tasks/T1181-refined-attack-observed-tail-contract.md',ROOT/'docs/tasks/T1181-refined-attack-tail-save.md'}
 for module in list(sys.modules.values()):
  name=getattr(module,'__file__',None)
  if name and Path(name).resolve().is_relative_to(ROOT.resolve()) and Path(name).suffix=='.py':paths.add(Path(name).resolve())
 return {str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()for p in sorted(paths)}

def refined_main(args,src,out):
 expected,report,files=refined_expectation(src)
 hashes=_refined_source_hashes();epoch=report['terminal_state']['epoch'];closed=report['terminal_state']['transport']['last_close']
 refined_offline(epoch,closed)
 result=dict(read_only=True,actual_game_server=False,material876=True,query=REFINED_QUERY,columns=REFINED_COLUMNS,
  report=str(src.relative_to(ROOT)),report_sha256=files[str(src.relative_to(ROOT))],evidence_sha256=files,
  source_sha256=hashes,source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
  observed_at_utc=datetime.now(timezone.utc).isoformat(),expected=expected,complete=False,console_logged_out=False,
  limits=['Only owner1/slot0/type0/arlen1707 selected8593/876/201 sockets/full records/GP; no bank/auth/other owner read.',
          'Stack serial0 and positive201 serial are original generation rules, not equality to an unobserved SQL preimage or global uniqueness.',
          'Prior failed return prefix is independently reviewed history, not revalidated here; no crash/Windows/full-save/vital claim.'])
 if report['status']=='failed':
  audit=json.loads(_refined_file(src.with_name('root-audit.json'),files))
  result.update(source_report_status='failed',original_failure=deepcopy(report['failure']),final_step='root_failed_current',
                accepted_tail=deepcopy(audit['post_recovery_effect_end']))
 try:
  try:
   reply=run_fixed_query(load_credentials(args.setup_doc),REFINED_QUERY,allowed_queries=REFINED_ALLOWED_QUERIES)
   result.update(rows=reply.get('tabular_rows',[]),console_logged_out=reply.get('console_logged_out'))
  finally:refined_offline(epoch,closed)
  result['complete']=result['console_logged_out']is True and refined_matching_rows(result['rows'],expected)
 except Exception as error:result['error_type']=type(error).__name__
 try:
  result['source_hashes_stable']=hashes==_refined_source_hashes()
  result['evidence_stable']=all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h for p,h in files.items())
 except Exception as error:result.update(source_hashes_stable=False,evidence_stable=False,error_type=type(error).__name__)
 result['complete'] &= result['source_hashes_stable'] and result['evidence_stable']
 if refined_matching_rows(result.get('rows'),expected):
  result['selected_new_read']=dict(zip(REFINED_COLUMNS,result['rows'][0]));result['serial_rule_matches']=True
 out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
 print(json.dumps({k:result.get(k)for k in ('complete','console_logged_out','source_hashes_stable','evidence_stable','error_type')}))
 return 0 if result['complete']else 1

def main():
 p=argparse.ArgumentParser(description=__doc__);mode=p.add_mutually_exclusive_group();mode.add_argument('--material311',action='store_true');mode.add_argument('--material319',action='store_true');mode.add_argument('--wear5910',action='store_true');mode.add_argument('--material876',action='store_true');p.add_argument('--setup-doc',type=Path,required=True);p.add_argument('--report',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();src=a.report.resolve();out=a.output.resolve();require(src.is_relative_to(ROOT/'var')and out.parent==ROOT/'var' and not out.exists(),'Owned report and fresh var result')
 if a.material876:return refined_main(a,src,out)
 archive_sha=None
 if a.wear5910:
  raw=src.read_bytes();report=json.loads(raw);expected=wear_expectation(report);archive_sha=wear_archive(report,src.parent)
  query=WEAR_QUERY;serial_columns=[];epoch=report['terminal_state']['epoch'];offline(epoch)
 elif a.material319:
  raw=src.read_bytes();report=json.loads(raw);expected=option_expectation(report);archive_sha=option_archive(report,src.parent)
  query=OPTION_QUERY;serial_columns=option_serial_columns(expected);epoch=report['terminal_state']['epoch'];offline(epoch)
 else:
  raw=src.read_bytes();report=json.loads(raw);expected=random_expectation(report)if a.material311 else expectation(report);query=RANDOM_QUERY if a.material311 else QUERY;serial_columns=RANDOM_SERIAL_COLUMNS if a.material311 else [15];epoch=report['terminal_state']['epoch'];offline(epoch)
 paths=(Path(__file__).relative_to(ROOT).as_posix(),'tools/owned_console_query.py','tools/check_inventory_save.py','tools/check_starter_reward_save.py');hashes={f:hashlib.sha256((ROOT/f).read_bytes()).hexdigest()for f in paths}
 r=dict(read_only=True,actual_game_server=False,query=query,report=str(src.relative_to(ROOT)),report_sha256=hashlib.sha256(raw).hexdigest(),source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),source_sha256=hashes,observed_at_utc=datetime.now(timezone.utc).isoformat(),expected=expected,serial_column=None if a.material311 else 15,serial_columns=serial_columns,columns=RANDOM_COLUMNS if a.material311 else None,material311=a.material311,complete=False,console_logged_out=False,limits=['Selected owned slots12..18 attributes, positive201 serials and zero311 serial, related totals, carriedGP and newly read bank gold compared with historical reference only.' if a.material311 else 'Selected owned target/location/attributes/serial, source absence, carriedGP and shared-bank gold only.','Serial is actually observed; not generated by webpage and not inferable from85.','Normal-logout save comparison, not crash durability or full database snapshot.'])
 if a.material319:
  r.update(material319=True,serial_column=None,columns=OPTION_COLUMNS,raw_archive_sha256=archive_sha)
  r['limits'][0]='Selected owned slots12/13/14/18 and201/311/319 totals only; surviving201 positive serial, stack311/319 zero serial, empty slots all -1. Bank is newly observed with no current preimage; historical equality is informational, not inferred persistence.'
 if a.wear5910:
  r.update(wear5910=True,report_mode=report['mode'],serial_column=None,columns=WEAR_COLUMNS,raw_archive_sha256=archive_sha)
  r['limits'][0]='Selected owner1/order2/type0/name1707120702 only: unique5910 actual socket and full stored record, nonnegative serial,311 row/count totals and carriedGP. No bank/auth/other owner read. Economic raw-packet audit remains independent root work.'
  if report['mode']=='finish_worn5910':r['limits'].append('This report covers only finishing an already worn5910 by unequipping; original enchant/equip and resume-source linkage require separate root audit.')
 try:
  try:
   q=run_fixed_query(load_credentials(a.setup_doc),query,allowed_queries=WEAR_ALLOWED_QUERIES if a.wear5910 else OPTION_ALLOWED_QUERIES if a.material319 else (query,));r.update(rows=q.get('tabular_rows',[]),console_logged_out=q['console_logged_out'],diagnostic=q.get('diagnostic'))
  finally:offline(epoch)
  rows=r['rows'];r['complete']=(r['console_logged_out']is True and (wear_matching_rows(rows,expected)if a.wear5910 else option_matching_rows(rows,expected)if a.material319 else matching_rows(rows,expected,serial_columns)))
  if a.material311 or a.material319:
   shape=(type(rows)is list and len(rows)==1 and type(rows[0])is list and len(rows[0])==len(expected) and all(type(v)is int for v in rows[0]))
   r['selected_new_read']=dict(carried_gold=rows[0][3]if shape else None,shared_bank_gold=rows[0][6]if shape else None,historical_bank_gold=report['historical_bank_reference']['stored_gold'],shared_bank_equals_historical=(rows[0][6]==report['historical_bank_reference']['stored_gold'])if shape else None)
 except Exception as e:r['error_type']=type(e).__name__
 if a.material319 or a.wear5910:
  try:r['raw_archive_stable']=hashlib.sha256((src.parent/'packets.ndjson').read_bytes()).hexdigest()==archive_sha
  except Exception as e:r['raw_archive_stable']=False;r['error_type']=type(e).__name__
  r['complete'] &= r['raw_archive_stable']
 try:r['source_hashes_stable']=src.read_bytes()==raw and hashes=={f:hashlib.sha256((ROOT/f).read_bytes()).hexdigest()for f in paths}
 except Exception as e:r['source_hashes_stable']=False;r['error_type']=type(e).__name__
 r['complete'] &= r['source_hashes_stable'];out.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:r.get(k)for k in ('complete','console_logged_out','source_hashes_stable','error_type')}));return 0 if r['complete']else 1
if __name__=='__main__':main()
