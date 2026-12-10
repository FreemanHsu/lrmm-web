"""Pure default807 output compatibility; no new provider needed."""
import importlib.util,sys,json,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
def load(name,p):
 s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
old=load('t1398_prior_helper',ROOT/'var/t1398/helper-before.py');new=load('t1398_new_helper',ROOT/'tests/browser/dye807_assets.py');f=load('t1398_fixture',ROOT/'tests/unit/test_dye807_assets.py')
canonical=lambda v:json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def outputs(a):
 f.a=a;out=[]
 for prepared in (False,True):
  for reverse in (False,True):
   if prepared:
    s,rows=f.prepared();g=a.Dye807Assets(s,rows,prepared=True)
    after,rows,req,body=f.dyed(s,rows,[],reverse=reverse);g.dye=a.dye_proof(s,after,body,rows);checked=g.observe(after,rows,req)
   else:g,after,rows,req=f.chain(reverse=reverse);checked=g.observe(after,rows,req)
   recovered,rows=f.new_entry(after,rows);f.send(recovered,req,'/api/resync',dict(epoch=after['epoch']));proof=g.observe(recovered,rows,req)
   out.append(dict(prepared=prepared,reverse=reverse,purchase=g.purchase,dye=g.dye,checked=checked,recovery=proof))
 return out
before,after=outputs(old),outputs(new);assert canonical(before)==canonical(after)
r=dict(default_modes=4,complete_outputs_equal=True,sha256=hashlib.sha256(canonical(before)).hexdigest(),baseline_helper_sha256=hashlib.sha256((ROOT/'var/t1398/helper-before.py').read_bytes()).hexdigest())
(ROOT/'var/t1398/compatibility.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
