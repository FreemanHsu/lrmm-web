"""Finite candidate guard negatives; all new entries synthetic."""
import importlib.util,json
from copy import deepcopy
from pathlib import Path
P=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('checks',P/'check.py');c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)

def outcome(fn):
    try:fn();return 'accepted'
    except AssertionError:return 'rejected'

g,s,rows=c.guard();req=[dict(path='/api/login',body={}),dict(path='/api/characters/select',body={})];g.observe(s,rows,req)
a=outcome(lambda:g.observe(s,rows,[]))
g,s,rows=c.guard();c.bd(s,rows,7);g.observe(s,rows,req);tail=deepcopy(s);c.bd(tail,rows,8)
new,rows=c.fixture.recovered(tail,rows)
# Remove a previously observed old BD7, while the later absoluteBD8 remains.
bad=[x for x in rows if not(x['epoch']==s['epoch'] and x['data']=='bd030b0700')]
b=outcome(lambda:g.observe(new,bad,req+[dict(path='/api/resync',body=dict(epoch=s['epoch']))]))
g,s,rows=c.guard();new,rows=c.fixture.recovered(s,rows)
d=outcome(lambda:g.observe(new,rows,req+[dict(path='/api/resync',body=dict(epoch=1,extra=True))]))
result=dict(synthetic=True,request_prefix_regression=a,old_observed_bd_deleted_on_recovery=b,wrong_resync_body=d)
(P/'gap-results.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
