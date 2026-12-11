from pathlib import Path
import importlib.util,sys,json,hashlib
sys.dont_write_bytecode=True
root=Path('/Users/jun/Repos/lrmm-web')
def load(name,path):
 spec=importlib.util.spec_from_file_location(name,root/path);v=importlib.util.module_from_spec(spec);sys.modules[name]=v;spec.loader.exec_module(v);return v
r=load('t1758_root','var/t1758/growth_root.py');ref=load('t1758_ref',r.REFERENCE)
g=load('t1758_assets',r.GROWTH);m=load('t1758_motion',r.MOTION);segment=load('t1758_segment',r.SEGMENT)
extra=set(ref.PINS)|set(ref.EXTRA)|set(r.entry_after.EXTRA)|set(m.EXTRA)|set(r.route.EXTRA)|{
 r.REFERENCE,r.GROWTH,r.MOTION,r.SEGMENT,'var/t1422_learning.py',r.ENVELOPE,r.META,r.old.loading.ENVELOPE,
 'var/t1082_observe_slot2.py',r.m.AUTH,r.m.FILTER,'var/t1201_cross_entry.py','var/t1756-deployment02.json'}
if hasattr(r,'NAV_EVENTS'):extra.add(r.NAV_EVENTS)
for name,path in {'auth':r.m.AUTH,'filter':r.m.FILTER,'metadata':r.META,'loading_envelope':r.old.loading.ENVELOPE}.items():load('t1758_'+name,path)
for v in list(sys.modules.values()):
 p=getattr(v,'__file__',None)
 if p:
  p=Path(p).resolve()
  if p.is_relative_to(root)and not p.is_relative_to(root/'.venv')and p.suffix=='.py':extra.add(str(p.relative_to(root)))
extra.update({'var/t1756-stop-before.json','var/t1756-stop-after.json','var/t1756-startup01.json'})
extra={str(Path(p).resolve().relative_to(root))if Path(p).is_absolute()else p for p in extra}
extra.discard(r.SELF);extra.discard('var/t1758/inspect_closure.py')
result={p:hashlib.sha256((root/p).read_bytes()).hexdigest()for p in sorted(extra)}
(root/'var/t1758-pins.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'pins':len(result),'runtime_scripts':sum(p.endswith('.py')for p in result),'no_game_execution':True}))
