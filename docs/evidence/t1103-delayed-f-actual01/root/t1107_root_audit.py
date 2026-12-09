from pathlib import Path
from copy import deepcopy
import hashlib,json,sys
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import quickbar_member_item_flow as f
import test_pet_target_live as p
from shop import shop_catalog
from test_pet_heal_live import writes
R=ROOT/'var/t1103-actual01/report.json';raw=R.parent/'packets.ndjson'
r=json.loads(R.read_text());rows=[json.loads(line) for line in raw.read_text().splitlines()];s={q['step']:q['state'] for q in r['steps']}
assert r['status']=='observed_delayed_F_item_recovery_requires_root_review' and not r['errors'] and not r.get('failure') and not r.get('cleanup_error')
assert [q['path'] for q in r['requests']]==['/api/login','/api/characters/select','/api/shop/open','/api/shop/buy','/api/shop/close',f.PATH,'/api/resync','/api/logout']
assert all(q['http_status']==200 for q in r['requests'])
assert hashlib.sha256(raw.read_bytes()).hexdigest()==r['raw_sha256']
for path,h in r['source_sha256'].items():assert hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==h
fresh,buy,result,rec=s['quick_item_fresh'],s['quick_item_purchase_result'],s['quick_item_result'],s['quick_item_recovered']
assert [fresh['epoch'],rec['epoch'],r['terminal_state']['epoch']]==[774,775,776]
for label,state in s.items():
 if state.get('phase')=='online' and state.get('world'):
  p.preparation_lifecycle(state,rows)
assert f.entry_proof(rows,fresh,mode=f.DELAYED_MODE)==r['fresh_raw']
assert f.entry_proof(rows,rec,mode=f.DELAYED_MODE)==r['recovery_raw']
before_buy=s['quick_item_before_buy'];body=r['requests'][3]['body'];item=r['target_item']
assert f.purchase_proof(before_buy,buy,body,rows,item)==r['purchase_proof']
c=s['quick_item_catalog']['shop_session']['catalog']
packets=[bytes.fromhex(q['data']) for q in rows if q['epoch']==774]
assert [shop_catalog(q) for q in packets if q[0]==0x9c]==[{k:c[k] for k in ('npc','mode','tax_ratio','items')}]
assert len([q for q in packets if q[0]==0x85])==2 and len([q for q in packets if q[0]==0xbe])==1
assert r['quantity_bought']==1 and r['total_price']==50 and item==dict(slot=13,item=4376,count=1,option=0,option_level=0,duration=0,synergy=0,synergy_level=0)
assert f.receipt_proof(s['quick_item_before_use'],result,r['requests'][5]['body'],rows,mode=f.DELAYED_MODE)==r['quick_item_proof']
assert result['world']['player']['stats'][11:14:2]==[15,15]
assert writes(result)=={'zone:send:100':1,'zone:send:105':1,'zone:send:155':1,'zone:send:157':1,'zone:send:132':1}
comparisons=[];prev=fresh
for label in ('quick_item_before_buy','quick_item_purchase_result','quick_item_before_use','quick_item_result','quick_item_hard_reload','quick_item_before_resync','quick_item_recovered','quick_item_before_close'):
 state=s[label];bought=label!='quick_item_before_buy';consumed=label in ('quick_item_result','quick_item_hard_reload','quick_item_before_resync','quick_item_recovered','quick_item_before_close')
 e=f.asset_observation(fresh,prev,state,item,consumed=consumed,bought=int(bought),spent=50 if bought else 0,mode=f.DELAYED_MODE,max_seconds=600)
 assert not e['protected_differences'];e['stage']=label;comparisons.append(e);prev=state
vitals=f.owner_vital_window(rows,fresh,s['quick_item_before_close']);assert not vitals['decreases']
assert r['hard_reload_zero_POST'] and r['pointer_cancel_zero_POST'] and r['purchase_cancel_zero_POST']
assert s['quick_item_hard_reload']['world']['inventory_operation']==result['world']['inventory_operation']
assert all(e['epoch']==774 and e['state']['epoch']==774 and e['state']['remaining_ms']=={'4376':232} for e in r['delay_events']) and len(r['delay_events'])==2
assert r['normal_close_verified'] and r['ended_offline'] and r['terminal_state']['transport']['last_close']==dict(epoch=775,complete=True,roles=['login','manager','zone'])
release=json.loads((ROOT/'var/t1103-lease01.json').read_text());assert release['status']=='released' and release['report_sha256']==hashlib.sha256(R.read_bytes()).hexdigest()
result=dict(status='root_delayed_F_finite_verified',report_sha256=hashlib.sha256(R.read_bytes()).hexdigest(),raw_sha256=r['raw_sha256'],source_files=537,
 original_packets=len(rows),online_snapshots=sum(q['state']['phase']=='online' for q in r['steps']),source_commit=r['source_commit'],
 purchase=dict(item=4376,quantity=1,slot=13,total_gp=50,before_gp=8004676,after_gp=8004626),
 use=dict(quantity=1,source85='850d00',ownerBD='bd030b0f00',mp_before=15,mp_after=15,restored_amount_not_claimed=True),
 delay=dict(real_events=2,observed_remaining_ms=232,configured_delay_ms=231,exact_elapsed_duration_not_claimed=True),
 full_assets=comparisons,owner_wire_vitals=vitals,normal_close=r['terminal_state']['transport']['last_close'],offline_epoch=776,
 sql_claim=False,global_active_vital_debt_resolved=False,other55_or_pet_F_claim=False,
 visual='Root viewed original quick-item-confirmed.png: F1 bound4376 unavailable after final item consumed; bag slot13 empty, GP8004626, normal confirmed MP message')
out=ROOT/'var/t1107-root-audit01.json';assert not out.exists();out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:v for k,v in result.items() if k not in ('full_assets','owner_wire_vitals')},ensure_ascii=False))
