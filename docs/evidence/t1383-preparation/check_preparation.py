"""Preparation checks only. Synthetic production fixture stages, no actual report."""
import ast,hashlib,importlib.util,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'var/t1383'
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'tests/unit'),str(ROOT/'gateway'),str(ROOT/'tools')]
spec=importlib.util.spec_from_file_location('prepared_audit',OUT/'audit807.py');a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
import test_dye807_assets as f
from copy import deepcopy
base,raw=f.historical();saved_actual=json.loads(__import__('gzip').decompress((ROOT/'docs/evidence/t1360-learning01/report.json.gz').read_bytes()))
auth=deepcopy(saved_actual['requests'][:2]);m,raw,req=f.menu(base,raw,auth);t,raw,req=f.transferred(m,raw,req);c,raw,req=f.catalog(t,raw,req);p,raw,req,pbody=f.purchased(c,raw,req);cl,raw,req=f.closed(p,raw,req);d,raw,req,dbody=f.dyed(cl,raw,req);new,raw=f.new_entry(d,raw);f.send(new,req,'/api/resync',dict(epoch=d['epoch']));req.append(dict(path='/api/logout',body={}))
checks=[]
for label,s,n in [('fresh',base,2),('menu',m,3),('transferred',t,4),('catalog',c,5),('purchased',p,6),('closed',cl,7),('dyed',d,8),('recovered',new,9)]:
 before=a.canonical(s);prefix=a.request_prefix(s,req,base,new['epoch']);assert len(prefix)==n,(label,len(prefix),n);assert a.canonical(s)==before
 assert prefix==req[:n];checks.append(label+' exact prefix; no future requests')
try:a.replay({'status':'running'},[])
except AssertionError:checks.append('unfinished report refused before helper import/replay')
else:raise AssertionError('Unfinished report accepted')
# Exactly the two authorized evidence statements, no hidden root behavior change.
old=(OUT/'root-before-boundary-evidence.py').read_text();newroot=(ROOT/'var/t1377_dye807_root.py').read_text()
addition="   self.report.setdefault('dye807_boundary_states',[]).append(dict(stage=stage,before=deepcopy(before),after=deepcopy(after),request_count=len(self.report['requests'])))\n   self.save()\n"
assert newroot.count(addition)==1 and newroot.replace(addition,'',1)==old;checks.append('root difference is exactly two boundary evidence statements')
ast.parse((OUT/'audit807.py').read_text());checks.append('audit syntax valid/import inert')
result={'status':'offline_preparation_checks_only','actual807_executed_here':False,'actual807_audit_executed':False,'synthetic_fixture_scope':'Existing production-model fixture stages only; no constructed passed/actual report','checks':checks,'audit_sha256':hashlib.sha256((OUT/'audit807.py').read_bytes()).hexdigest(),'helper_sha256':hashlib.sha256((ROOT/'tests/browser/dye807_assets.py').read_bytes()).hexdigest(),'root_wrapper_sha256':hashlib.sha256(newroot.encode()).hexdigest()}
(OUT/'preparation-checks.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False))
