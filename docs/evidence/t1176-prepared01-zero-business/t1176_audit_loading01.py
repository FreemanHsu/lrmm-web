"""Read-only actual zero-business loading audit; no transaction replay."""
from pathlib import Path
import hashlib,importlib.util,json,sys
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import test_equipment_enchant_live as f
from refined_attack_assets import asset_observation
from tree_handoff_flow import asset_observation as protected_assets
P=ROOT/'var/t1176-prepared01'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def put(p,v):
 assert not p.exists();p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
r=read(P/'report.json');rows=[json.loads(x) for x in (P/'packets.ndjson').read_text().splitlines()]
assert r['status']=='failed' and r['failure']==dict(type='AssertionError',message='Unknown or unbounded item timer')
assert r['actual_game_server'] is True and r['synthetic_events'] is False and not r['errors']
assert r['source_hashes_stable'] and r['normal_close_verified'] and r['ended_offline'] and not r['root_action_required']
assert [q['path'] for q in r['requests']]==['/api/login','/api/characters/select','/api/logout']
assert all(q['http_status']==200 for q in r['requests']) and not r['refined_attack_receipts']
assert sha(P/'packets.ndjson')==r['raw_sha256']
for n,h in r['source_sha256'].items():assert sha(ROOT/n)==h,n
states={q['step']:q['state'] for q in r['steps']};assert len(states)==len(r['steps'])
fresh,last=states['refined_fresh'],states['root_failed_current'];entry=f.refined_entry_proof(rows,fresh)
assert f.writes(last)=={'zone:send:100':1,'zone:send:105':1}
a=read(ROOT/'var/t1176-acquire01/report.json');ar=read(ROOT/'var/t1176-acquire01/root-audit.json')
assert ar['status']=='root_acquisition_verified' and ar['report_sha256']==sha(ROOT/'var/t1176-acquire01/report.json') and ar['raw_sha256']==a['raw_sha256']
ss={q['step']:q['state'] for q in a['steps']};cross=asset_observation(ss['refined_fresh'],ss['refined_before_close'],fresh,a['refined_attack_receipts'])
within=protected_assets(fresh,fresh,last)
try:protected_assets(ss['refined_before_close'],ss['refined_before_close'],fresh)
except AssertionError as ex:assert str(ex)=='Unknown or unbounded item timer'
else:raise AssertionError('Expected original cached timer anchoring failure')
assert not [v for v in rows if v['received_ms']>last['bridge_ms']]
spec=importlib.util.spec_from_file_location('loading_envelope',ROOT/'var/t1176_root_runner01.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
s=m.attest(read(m.DEPLOY));terminal=r['terminal_state']
assert all(m.json_equal(s[k],terminal[k]) for k in ('mode','phase','epoch','retry','world','pending','transport','ready','connected','latest'))
assert s['epoch']==802 and s['transport']['last_close']==dict(epoch=801,complete=True,roles=['login','manager','zone'])
result=dict(status='root_zero_business_loading_verified',report_sha256=sha(P/'report.json'),raw_sha256=r['raw_sha256'],source_count=len(r['source_sha256']),raw_rows=len(rows),entry=entry,
 acquisition_reference=dict(report_path='var/t1176-acquire01/report.json',report_sha256=sha(ROOT/'var/t1176-acquire01/report.json'),audit_sha256=sha(ROOT/'var/t1176-acquire01/root-audit.json')),
 acquisition_to_loading=cross,loading_assets=within,normal_close_verified=True,no_business=True,no_enchant=True,
 cause='Root used cached acquisition final snapshot clock instead of authoritative acquisition entry timer origin; guard correctly stopped before any business',selected_sql_verified=False)
put(P/'root-loading-audit.json',result);put(ROOT/'var/t1176-prepared01-offline-after.json',s)
lease=read(ROOT/'var/t1176-prepared01-lease-active.json');lease.update(status='released',normal_close_verified=True,offline_epoch=s['epoch'],report_sha256=result['report_sha256'],raw_sha256=r['raw_sha256'],ended_utc=r['observed_end_utc'])
put(ROOT/'var/t1176-prepared01-lease.json',lease)
print(json.dumps({k:result[k] for k in ('status','source_count','raw_rows','normal_close_verified','no_business','no_enchant')}))
