"""One frozen real-helper synthetic call-sequence check; no live wrapper import."""
from pathlib import Path
from copy import deepcopy
import importlib.util,json,sys
sys.dont_write_bytecode=True
R=Path(__file__).resolve().parents[2];O=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('t1485_fixture',R/'var/t1482/check.py');f=importlib.util.module_from_spec(s);s.loader.exec_module(f)
a,b,old,q,proof=f.scenario();end=b['bridge_ms']+1000;n,new=f.newentry(b,end,epoch=901,wall_decrement=1)
requests=q+[dict(path='/api/resync',body={'epoch':900},http_status=200)]
mapping=a.recover(n,new,old_rows=old,old_end=f.pair(end),current_start=f.pair(end),current_fresh=f.pair(n['bridge_ms']+1),requests=requests)
# Actual wrapper calls inherited asset_gate with both epochs after recover.
observation=a.observe(n,old+new,requests=requests)
assert mapping['full_assets_verified'] is True and observation['full_assets_verified'] is True
assert a.recovered is True and a.guard.previous==n
result=dict(synthetic=True,future_epochs=[900,901],fresh_bridge=True,recover_new_rows=True,following_observe_combined_rows=True,effect_verified=False,persistence_verified=False)
(O/'asset-interface-probe.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
