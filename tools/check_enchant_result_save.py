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

def main():
 p=argparse.ArgumentParser(description=__doc__);mode=p.add_mutually_exclusive_group();mode.add_argument('--material311',action='store_true');mode.add_argument('--material319',action='store_true');mode.add_argument('--wear5910',action='store_true');p.add_argument('--setup-doc',type=Path,required=True);p.add_argument('--report',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();src=a.report.resolve();out=a.output.resolve();require(src.is_relative_to(ROOT/'var')and out.parent==ROOT/'var' and not out.exists(),'Owned report and fresh var result')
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
