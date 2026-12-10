from pathlib import Path
import gzip,json,sys,hashlib
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'var/t1379'
sys.path[:0]=[str(OUT/'dependency'),str(ROOT/'tests/browser'),str(ROOT/'gateway'),str(ROOT/'tools')]
import test_dye_item_live as flow
from live_owned_session import npc
import test_dye807_assets as f
# Fixtures retain their real archived849 input, now explicitly rooted in main.
f.BASE=ROOT/'docs/evidence/t1360-learning01'
r=json.loads(gzip.decompress((ROOT/'docs/evidence/t1068-route02/report.json.gz').read_bytes()))
s=next(x['state'] for x in r['steps'] if x['step']=='npc300_before_read_283_1')
n=npc(s,283,near=True)
obj=object.__new__(flow._Dye807Flow);obj.check=lambda state:state
try:obj.stationary(s)
except AssertionError as e:failure={'type':type(e).__name__,'message':str(e)}
else:raise AssertionError('Original C=T rejection not reproduced')
# Existing real-model fixture chain; no new ACK builder, no root transport imported.
f.Dye807AssetsTests('test_real_models_complete_chain_both_dye_orders_and_recovery').debug()
f.Dye807AssetsTests('test_root_auth_prefix_and_retired_tail_are_frozen').debug()
result={'historical_epoch':s['epoch'],'cell':s['latest'][0]['cell'],'target':s['latest'][0]['target'],'pending':s['pending'],'position_valid':s['latest'][0]['position_valid'],'actual_npc_key':n['key'],'existing_reported_near_accepted':True,'original_flow_gate_failure':failure,'gate_probe_scope':'check() bypassed only to isolate the new C=T condition; not a full slot0 asset acceptance','frozen_real_helper_chain_and_auth_tests':2,'synthetic_807_fixtures_not_actual807':True}
(OUT/'probe-before.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False))
