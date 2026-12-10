"""Read-only root audit of one completed actual flow; never performs game actions."""
from pathlib import Path
from copy import deepcopy
import gzip,hashlib,importlib.util,json,sys
ROOT=Path('/Users/jun/Repos/lrmm-web');sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import pet_equipment_flow as flow
from pet_summon_session import strict_equal
from live_owned_session import require
spec=importlib.util.spec_from_file_location('t1149_assets',ROOT/'var/t1149_root_assets.py');assets=importlib.util.module_from_spec(spec);spec.loader.exec_module(assets)
KNOWN=ROOT/'docs/evidence/t1137-equipment-actual01/actual/report.json.gz'
require(hashlib.sha256(KNOWN.read_bytes()).hexdigest()=='d934341ae83f48bdf36801402bddd66b0d839681e180a1b40ba2cc21fe7b502f','Known source archive changed')
known=json.loads(gzip.decompress(KNOWN.read_bytes()))['pet_equipment_proof']['receipt']
OUT=ROOT/'var/t1149-actual01';REPORT=OUT/'report.json';RAW=OUT/'packets.ndjson'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def state(name):
 rows=[s['state'] for s in report['steps'] if s['step']=='pet_unequip_'+name];require(len(rows)==1,'Unique actual snapshot required: '+name);return rows[0]
report=json.loads(REPORT.read_text());require(report['status']=='observed_pet_unequip_recovery_requires_root_review','Original full flow did not finish')
require(report['actual_game_server'] is True and report['synthetic_events'] is False and report['normal_close_verified'] is True and report['source_hashes_stable'] is True and not report['errors'] and not report['root_action_required'],'Complete actual result required')
require(all(sha(ROOT/p)==h for p,h in report['source_sha256'].items()),'Executed source changed')
require(sha(RAW)==report['raw_sha256'],'Original raw changed');rows=flow.packet_rows(RAW,0,RAW.stat().st_size)
paths=['/api/login','/api/characters/select',flow.UNEQUIP_PATH,'/api/resync','/api/logout']
require([r['path'] for r in report['requests']]==paths and all(r['http_status']==200 for r in report['requests']),'Exact five normal successful requests required')
require(report['requests'][1]['body']['slot']==0 and report['requests'][1]['body']['name']=='arlen1707','Exact selected slot0 required')
fresh,before,result,recovered,final=[state(n) for n in ('fresh','before_confirm','confirmed','recovered','before_close')]
body=report['requests'][2]['body'];proof=flow.unequip_receipt_proof(before,result,body,rows,report['pet_unequip_events'])
# Full proof includes finite floating receive clocks; strict_equal is the integer-only API validator.
require(json.dumps(proof,sort_keys=True,allow_nan=False,separators=(',',':'))==json.dumps(report['pet_unequip_proof'],sort_keys=True,allow_nan=False,separators=(',',':')),'Rebuilt full serialized proof differs')
flow.entry_proof(rows,fresh);flow.entry_proof(rows,recovered)
previous=fresh;checks=[];receipt=None
for name in ('fresh','cancelled','before_confirm','confirmed','reloaded','before_resync','recovered','before_close'):
 s=state(name)
 if name=='confirmed':receipt=proof['receipt']
 checks.append(dict(stage=name,assets=assets.asset_observation(fresh,previous,s,receipt,known_equip_receipt=known)))
 previous=s
terminal=report['terminal_state'];require(terminal['epoch']==final['epoch']+1 and terminal['retry']==final['retry'] and terminal['phase']=='offline' and terminal['world'] is None and terminal['pending'] is None and terminal['latest']==[] and terminal['ready'] is False and terminal['connected'] is False and terminal['transport']['zone_connections']==0 and terminal['transport']['handoffs']==[] and terminal['transport']['last_close']==dict(epoch=final['epoch'],complete=True,roles=['login','manager']+['zone']*final['transport']['zone_connections']),'Full actual normal close differs')
require(report['pet_unequip_cancel_zero_POST'] is True and report['pet_unequip_hard_reload_zero_POST'] is True,'Actual zero-write UI paths missing')
out=dict(status='root_limited_actual_unequip_verified',report_sha256=sha(REPORT),raw_sha256=sha(RAW),execution_source_files=len(report['source_sha256']),request_paths=paths,epochs=[fresh['epoch'],recovered['epoch'],terminal['epoch']],source_before=dict(item=fresh['world']['pets']['1:5']['equipment_items'][0],duration=fresh['world']['pets']['1:5']['equipment_durations'][0]),source_after=dict(item=final['world']['pets']['1:5']['equipment_items'][0],duration=final['world']['pets']['1:5']['equipment_durations'][0]),actual_return=deepcopy(final['world']['inventory']['pocket'][str(body['expected_bag_slot'])]),gold_before=fresh['world']['player']['gold'],gold_after=final['world']['player']['gold'],proof=proof,checks=checks,normal_close_verified=True,selected_sql_verified=False,benefit_verified=False,windows_verified=False,vital_rollback_resolved=False)
path=OUT/'root-audit.json';require(not path.exists(),'Keep original audit');path.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:out[k] for k in ('status','execution_source_files','epochs','source_before','source_after','gold_before','gold_after','normal_close_verified')},ensure_ascii=False))
