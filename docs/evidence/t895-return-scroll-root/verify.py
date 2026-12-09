"""Offline root audit: one real8593, normal entry/recovery and selected save."""
from copy import deepcopy
import hashlib,json,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sys.path[:0]=[str(ROOT/'gateway'),str(ROOT/'tests/browser')]
from gameplay import inventory_delta,inventory_entry
from entry import map_entry
from test_dye_item_live import assets

def sha(b):return hashlib.sha256(b).hexdigest()
def load(n):return json.loads((HERE/n).read_text())
def source(r):
 for p,h in r['source_sha256'].items():
  old=subprocess.run(['git','show',r['source_commit']+':'+p],cwd=ROOT,capture_output=True)
  assert sha(old.stdout if old.returncode==0 else (ROOT/p).read_bytes())==h,p
 return len(r['source_sha256'])
def states(r):return {x['step']:x['state']for x in r['steps']}
def sends(s):return {k:v for k,v in s['packet_counts'].items()if k.startswith('zone:send:')}
def packets(n,r):
 data=(HERE/n/'packets.ndjson').read_bytes();assert sha(data)==r['raw_sha256']
 return [json.loads(x)for x in data.splitlines()if x.strip()]
a=load('actual01/report.json');r=load('actual02/report.json');s=states(r)
assert a['status']=='failed' and a['failure']['message']=='Timed item outside scope'
assert all(q['path'] in ('/api/login','/api/characters/select','/api/logout')for q in a['requests'])
assert r['status']=='observed_confirmed_requires_root_asset_review'
for x in (a,r):assert x['ended_offline'] and x['normal_close_verified'] and not x['errors']
counts=[source(x)for x in (a,r)]
ra=packets('actual01',a);rows=packets('actual02',r)
before=s['before_use'];result=s['use_result'];op=r['use_receipt']
assert before['epoch']==492 and result['epoch']==493 and op['status']=='confirmed'
assert op['from']=={'map':'057','cell':[101,90]} and op['to']=={'epoch':493,'map':'057','cell':[89,110]}
item=before['world']['inventory']['pocket']['1'];after=dict(item,count=98)
assert item==dict(slot=1,item=8593,count=99,option=0,option_level=0,duration=0,synergy=0,synergy_level=0)
assert op['observed']==dict(source85=True,transition=True,entry_inventory=True)
assert op['consumption_evidence']=='source85_and_entry_inventory'
# One command; normal handoff retains the cumulative send counters.
expected=sends(before)
for code in (132,105):expected['zone:send:'+str(code)]=expected.get('zone:send:'+str(code),0)+1
assert sends(result)==expected
assert sum(q['path']=='/api/inventory/use-return-scroll'for q in r['requests'])==1
assert r['cancel_zero_POST'] is True
# Independently re-decode the actual B0 -> old-zone85 -> new66 -> full68 order.
selected=[(n,x,bytes.fromhex(x['data']))for n,x in enumerate(rows)if x['epoch'] in (492,493)]
b0=[(n,x)for n,x,b in selected if b==b'\xb0'];assert len(b0)==1
cons=[(n,x)for n,x,b in selected if b[:1]==b'\x85' and inventory_delta(b)==(1,after)];assert len(cons)==1
entries=[(n,map_entry(b,x['received_ms']))for n,x,b in selected if b[:1]==b'\x66' and x['epoch']==493];assert len(entries)==1
inventories=[(n,inventory_entry(b))for n,x,b in selected if b[:1]==b'\x68' and x['epoch']==493];assert len(inventories)==1
assert b0[0][0]<cons[0][0]<entries[0][0]<inventories[0][0]
assert entries[0][1]['player']['cell']==[89,110] and entries[0][1]['map']=='057'
assert inventories[0][1]==result['world']['inventory']
# Full decoded economic assets, skills, tasks,44 and all six pocket records.
full=assets(before['world']);full['inventory']['pocket']['1']=after
for label in ('use_result','recovered','relogged','final_assets'):
 assert assets(s[label]['world'])==full,label
 assert s[label]['world']['player']['cell']==[89,110]
 for key,p in before['world']['pets'].items():
  q=s[label]['world']['pets'][key]
  assert p['record_hex']==q['record_hex'] and p['raw_hash']==q['raw_hash'],(label,key)
for label in ('recovered','relogged','final_assets'):
 assert sends(s[label])=={'zone:send:100':1,'zone:send:105':1}
 assert s[label]['return_scroll_operation']['prior_session'] is True
assert len(r['requests'])==8 and r['terminal_state']['epoch']==498
save=load('selected-save-01.json')
assert save['complete'] and save['console_logged_out'] and save['source_hashes_stable'] and save['report_stable']
assert save['report_sha256']==sha((HERE/'actual02/report.json').read_bytes())
assert save['rows']==[[1,2,0,771112,1,1,8593,98,0,0,0,0,0,1,98]]
output=dict(status='finite_return_normal_entry_recovery_selected_save_accepted',source_counts=counts,
 raw_counts=[len(ra),len(rows)],actual_use_count=1,original_failure_preserved=True,
 source_count=[99,98],normal_entry=dict(map='057',cell=[89,110],epoch=493),
 recovery_epoch=495,relogin_epoch=497,offline_epoch=498,full_non_target_assets_match=True,
 gold=771112,limits=['One same-map saved return; no actual cross-zone return or forbidden-map/refused/uncertain cut claim.',
 'Selected SQL covers owned ordinary8593 and GP only; all six pet original records compared in snapshots.',
 'Original Windows operation/animation and other scroll families remain unverified.'])
(HERE/'result.json').write_text(json.dumps(output,ensure_ascii=False,indent=2)+'\n');print(json.dumps(output,ensure_ascii=False))
