"""Offline independent root audit of two finite actual equipment sessions."""
from copy import deepcopy
import hashlib,json,struct,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path[:0]=[str(ROOT/'gateway'),str(ROOT/'tests/browser')]
from gameplay import inventory_delta
from equipment import equipment_event
from test_dye_item_live import assets

def sha(data):return hashlib.sha256(data).hexdigest()
def load(name):return json.loads((HERE/name).read_text())
def audit_source(r):
 for path,digest in r['source_sha256'].items():
  old=subprocess.run(['git','show',r['source_commit']+':'+path],cwd=ROOT,capture_output=True)
  data=old.stdout if old.returncode==0 else (ROOT/path).read_bytes()
  assert sha(data)==digest,(r['source_commit'],path)
 return len(r['source_sha256'])
def packets(folder,r):
 b=(HERE/folder/'packets.ndjson').read_bytes();assert sha(b)==r['raw_sha256']
 return [json.loads(x)for x in b.splitlines()if x.strip()]
def states(r):return {x['step']:x['state']for x in r['steps']}
def sends(s):return {k:v for k,v in s['packet_counts'].items()if k.startswith('zone:send:')}
def check_delta(a,b,code):
 x=sends(a);k='zone:send:'+str(code);x[k]=x.get(k,0)+1
 assert b['epoch']==a['epoch'] and sends(b)==x
def economic(rows):
 return [bytes.fromhex(r['data'])for r in rows if bytes.fromhex(r['data'])[0]in (0x85,0xc4,0x8a,0x8b)]

a=load('initial/report.json');b=load('finish/report.json');sa,sb=states(a),states(b)
assert a['status']=='failed' and a['failure']['message']=='Equipment cannot allocate basic stats/free points'
assert b['status']=='observed_finished_worn_requires_root_asset_review'
assert b['resume_source_report_sha256']==sha((HERE/'initial/report.json').read_bytes())
assert b['resume_source_raw_sha256']==a['raw_sha256']
for r in (a,b):assert not r['errors'] and r['ended_offline'] and r['normal_close_verified']
ra,rb=packets('initial',a),packets('finish',b)
source_counts=[audit_source(r)for r in (a,b)]
check_delta(sa['before_random_1'],sa['random_1_result'],195)
check_delta(sa['before_equip'],sa['equip_result'],136)
check_delta(sb['before_unequip'],sb['unequip_result'],137)
for s in (sb['initial_assets'],sb['recovered'],sb['relogged']):
 assert sends(s)=={'zone:send:100':1,'zone:send:105':1}
for pre,post in [('initial_assets','random_1_cancel'),('random_1_confirmed','equip_cancel')]:
 assert sends(sa[pre])==sends(sa[post])
assert sends(sb['initial_assets'])==sends(sb['unequip_cancel'])
ea,eb=economic(ra),economic(rb)
assert [p[0]for p in ea]==[0x85,0xc4,0x85,0x85,0x8a]
assert ea[0]==b'\x85\x0d\x00' and ea[1]==b'\xc4\x01\x00\x0b'
initial=deepcopy(a['initial_assets'])
target=initial['inventory']['pocket']['11'];assert target['item']==5910
target.update(option=1,option_level=1)
assert inventory_delta(ea[2])==(11,target)
assert inventory_delta(ea[3])==(11,None)
on=equipment_event(ea[4]);assert on['actor']==22 and on['item']==dict(target,slot=6)
bc=[bytes.fromhex(r['data'])for r in ra if r['data'].startswith('bc03')]
assert len(bc)==1 and len(bc[0])==33
actual=list(struct.unpack_from('<14H',bc[0],2))
assert actual==[0,17,5,21,5,4,3,1,5,0,59,15,66,15]
assert int.from_bytes(bc[0][30:32],'little')==49
# Original effective5910 grants precision6; option1/lv1 adds wire5 by1.
old=a['initial_assets']['player']['stats']
hp=lambda s:int(15*(13*s[1]+3*s[2]+12*s[3]+5*s[4])/150+15)
assert (hp(old),hp(actual))==(59,66)
del initial['inventory']['pocket']['13'];del initial['inventory']['pocket']['11']
initial['inventory']['equipment']['6']=dict(target,slot=6)
initial['player'].update(stats=actual[:],max_hp=66)
# Exact later owner BD gives61; do not pretend it was part of BC.
assert any(r['data']=='bd030a3d00'for r in ra)
initial['player']['stats'][10]=61;initial['player']['hp']=61
assert assets(sa['failed_current']['world'])==initial
assert b['initial_assets']==initial  # fresh normal relogin preserves worn1/1 and all other assets
assert [p[0]for p in eb]==[0x85,0x8b]
assert inventory_delta(eb[0])==(11,target)
off=equipment_event(eb[1]);assert off['actor']==22 and off['slot']==6 and off['reason']==0 and off['item']is None
expected=deepcopy(a['initial_assets']);del expected['inventory']['pocket']['13']
expected['inventory']['pocket']['11']=target
for label in ('unequip_result','unequip_confirmed','recovered','relogged','final_assets'):
 assert assets(sb[label]['world'])==expected,label
assert len(a['requests'])==5 and len(b['requests'])==8
assert sum(x['path']=='/api/inventory/enchant'for r in (a,b)for x in r['requests'])==1
assert sum(x['path']=='/api/equipment/equip'for r in (a,b)for x in r['requests'])==1
assert sum(x['path']=='/api/equipment/unequip'for r in (a,b)for x in r['requests'])==1
save=load('t891-selected-save-01.json')
assert save['complete'] and save['console_logged_out'] and save['source_hashes_stable']
assert save['report_sha256']==sha((HERE/'finish/report.json').read_bytes())
assert save['rows']==[[1,2,0,771112,1,1,0,11,5910,1,1,1,0,0,0,7716543578150952982,0,0]]
result=dict(status='finite_enchant_wear_unequip_recovery_selected_save_accepted',
 source_counts=source_counts,packet_counts=[len(ra),len(rb)],actual_actions=dict(enchant=1,equip=1,unequip=1),
 original_failed_report_preserved=True,prior_report_link_verified=True,full_assets_match=True,
 final_epoch=b['terminal_state']['epoch'],final_gold=771112,final_item=target,serial=save['rows'][0][15],
 limits=['One successful311/5910 representative; no probability estimate.',
 'Refusal, unresolved cut, other equipment properties, original Windows comparison remain unverified.',
 'Save query checks selected owned fields only; six pocket pet records checked in snapshots.'])
(HERE/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(result,ensure_ascii=False))
