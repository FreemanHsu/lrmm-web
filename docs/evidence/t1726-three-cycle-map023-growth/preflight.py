from pathlib import Path
import ast,json,sys,hashlib,importlib.util
sys.dont_write_bytecode=True
R=Path.cwd()
def module(name,p):
 spec=importlib.util.spec_from_file_location(name,R/p);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
r=module('next_wounded023_root','var/t1726/growth_root.py');r.reference=module('fixed944_pocket177',r.REFERENCE)
r.predecessor_offline(json.loads((R/'var/t1718-growth01/report.json').read_text())['terminal_state'])
old=ast.parse((R/'var/t1718/growth_root.py').read_text());new=ast.parse((R/r.SELF).read_text());fn=lambda t,n:next(v for v in t.body if isinstance(v,ast.FunctionDef)and v.name==n)
unchanged=['safe_events','approach_growth','current_growth_targets','build_session','attest','safe_failure','sources']
for name in unchanged:assert ast.dump(fn(old,name))==ast.dump(fn(new,name)),name
for name in ['growth_hooks','run_growth']:
 a,b=fn(old,name),fn(new,name)
 for n in ast.walk(b):
  if isinstance(n,ast.Call):n.keywords=[k for k in n.keywords if k.arg!='wounded023_growth']
 if name=='run_growth':
  for n in ast.walk(b):
   if isinstance(n,ast.If)and 'checkpoint_owner_not_full_or_pet_at_half_or_mp_not_full'in ast.unparse(n):
    # Exact final health conditional; no other control flow is normalized.
    if isinstance(n.test,ast.BoolOp)and any(isinstance(v,ast.UnaryOp)for v in n.test.values):
     n.test=ast.parse("owner['hp']!=owner['max_hp'] or pet['hp']!=pet['max_hp'] or pet['stats'][11]!=pet['stats'][13]",mode='eval').body
     for c in ast.walk(n):
      if isinstance(c,ast.Constant)and c.value=='checkpoint_owner_not_full_or_pet_at_half_or_mp_not_full':c.value='checkpoint_not_full_health_or_mp'
 assert ast.dump(a)==ast.dump(b),name+' changed beyond explicit flag and root health stop'
extra,source=r.sources();pins=json.loads(r.PINS.read_text());assert set(r.reference.PINS)<=set(pins)and all(p not in source for p in r.reference.OPAQUE_EVIDENCE)
assert r.BUDGET['max_attack']==r.BUDGET['max_summon']==r.BUDGET['max_recall']==3 and r.BUDGET['max_seconds']==600 and r.BUDGET['max_moves']==4
result=dict(status='fixed944_wounded023_three_cycle_root_reviewed',source_count=len(source),source_sha256=hashlib.sha256(json.dumps(source,sort_keys=True).encode()).hexdigest(),unchanged_functions=unchanged,previous_selected=944,previous_offline=945,actual_future=False,game_actions=0,pet_scope='same original current-and-history above-half-health gate; owner fullHP and pet fullMP',wrapper_sha256=hashlib.sha256((R/r.SELF).read_bytes()).hexdigest())
(R/'var/t1726/root-check.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
