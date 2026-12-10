import sys
sys.dont_write_bytecode=True
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import json
from copy import deepcopy
from datetime import datetime,timedelta
from long_offline_assets import compare_fresh
r=json.loads((ROOT/'var/t1176-prepared02/report.json').read_text());states={q['step']:q['state'] for q in r['steps']};old=states['root_failed_current'];entry=states['refined_recovered']
new=deepcopy(old);new['epoch']=807;new['entry_generation']=1;new['world']['skill_effects']['epoch']=807;new['world']['skill_effects']['known_absent']=[]
start=datetime.fromisoformat(r['observed_end_utc'])+timedelta(hours=2)
from test_self_effect_family_live import EXISTING_TIMERS
for g,rs in new['world']['inventory'].items():
 for v in rs.values():
  if (g,v['item']) in EXISTING_TIMERS:v['duration']-=3600 if g=='pocket' else 2
kw=dict(anchor_68_received_ms=2298856382.160291,historical_intervals=[dict(start=r['observed_start_utc'],end=r['observed_end_utc'],source='actual_prepared02')],current_start=dict(utc=start.isoformat(),monotonic_ms=1000),current_fresh=dict(utc=(start+timedelta(seconds=5)).isoformat(),monotonic_ms=6000))
original=json.dumps([old,entry,new],sort_keys=True);proof=compare_fresh(old,entry,new,**kw);assert original==json.dumps([old,entry,new],sort_keys=True)
cases=[]
for name,edit in [('type2_expiry',lambda s,k:s['world']['inventory']['pocket']['0'].__setitem__('duration',0)),('online_not_offline',lambda s,k:s['world']['inventory']['equipment']['1'].__setitem__('duration',old['world']['inventory']['equipment']['1']['duration']-100)),('UTC_drift',lambda s,k:k['current_fresh'].__setitem__('monotonic_ms',2000)),('budget',lambda s,k:s['world']['player'].__setitem__('budget',7)),('GP',lambda s,k:s['world']['player'].__setitem__('gold',0)),('position',lambda s,k:s['world']['player'].__setitem__('cell',[1,1]))]:
 s,k=deepcopy(new),deepcopy(kw);edit(s,k)
 try:compare_fresh(old,entry,s,**k)
 except AssertionError as e:cases.append(dict(name=name,rejected=True,reason=str(e)))
 else:raise AssertionError(name)
(ROOT/'var/t1200/draft-result.json').write_text(json.dumps(dict(synthetic_only=True,actual_future_fresh_not_observed=True,positive=proof,negative=cases),indent=2)+'\n')
print('Pure draft: one long-offline positive and six targeted rejections passed; originals unchanged')
