from pathlib import Path
import json,hashlib
R=Path.cwd();D=R/'docs/evidence/t1764-nearby-no-target';mapping=json.loads((D/'SOURCE-MAPPING.json').read_text())
original=dict(report='var/t1764-growth01/report.json',raw='var/t1764-growth01/packets.ndjson',archive='var/t1764-growth01/execution-sources.tar.gz',audit='var/t1764/root-audit.json',replay='var/t1764/root-replay/replayed.json',lease='var/t1764-lease01.json')
files={k:str((D/next(n for n,v in mapping.items()if v['source']==path)).relative_to(R))for k,path in original.items()}
config=dict(files=files,pins={p:hashlib.sha256((R/p).read_bytes()).hexdigest()for p in files.values()},online_epoch=970,offline_epoch=971,audit_status='root_actual970_bounded_approach_no_target_normal_recall_verified')
(R/'var/t1766/reference.json').write_text(json.dumps(config,indent=2)+'\n')
s=(R/'var/t1764/reentry_assets.py').read_text().replace('t1764','t1766').replace('actual968','actual970').replace("flow='recall_only'","flow='bounded_growth'");(R/'var/t1766/reentry_assets.py').write_text(s)
s=(R/'var/t1764/growth_root.py').read_text().replace('t1764','t1766').replace('T1764','T1766').replace('968','970').replace('969','971')
s=s.replace(next(l for l in s.splitlines()if l.startswith('ROOT_REVIEWED=')),'ROOT_REVIEWED=False # Pending actual970 bounded reference and same-budget approach refresh review.')
old=" if not ready(s):approach_visible_monster(x,s,resources=(197,),walker=walker,max_path_points=33)"
assert old in s
s=s.replace(old,""" for attempt in range(4):
  current=x.state()
  if ready(current) or x.batch_budget.moves>=4:break
  before_moves=x.batch_budget.moves
  approach_visible_monster(x,current,resources=(197,),walker=walker,max_path_points=33)
  # A moving target may leave the initial hint while the owner walks. Reuse
  # the same walker and remaining budget against a new current observation.
  if x.batch_budget.moves==before_moves:break""")
(R/'var/t1766/growth_root.py').write_text(s)
s=(R/'var/t1764/inspect_closure.py').read_text().replace('t1764','t1766');(R/'var/t1766/inspect_closure.py').write_text(s)
