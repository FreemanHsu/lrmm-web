"""Pure existing OwnedSession guard; fake routes and source-hash function only."""
from copy import deepcopy
import importlib.util,json,sys
from pathlib import Path
ROOT=Path('/Users/jun/Repos/lrmm-web')
sys.dont_write_bytecode=True;sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import live_owned_session as live
live.source_hashes=lambda extra:{}
class Request:
 method='POST';url=live.ORIGIN+'/api/shop/buy'
 def __init__(self,body):self.post_data_json=body
class Route:
 def __init__(self,body,fail=False):self.request=Request(body);self.fail=fail;self.sent=False;self.aborted=False
 def continue_(self):
  self.sent=True
  if self.fail:raise OSError('synthetic unknown transport')
 def abort(self):self.aborted=True

def session(prior):
 s=live.OwnedSession.__new__(live.OwnedSession);s.report={'requests':deepcopy(prior),'errors':[]}
 s.extra_sources=();s.source={};s.save=lambda:None;s.owned=True
 s.armed=('/api/shop/buy',{'epoch':10},True)
 return s
rid='01886dc6-bdc2-40ea-8c02-af5be4af183f';body={'epoch':10,'request_id':rid}
x=session([dict(path='/api/shop/open',body=body)]);r=Route(body);x.guard(r)
assert r.aborted and not r.sent and len(x.report['requests'])==1
x=session([]);r=Route(body,fail=True);x.guard(r)
assert r.sent and len(x.report['requests'])==1 and x.armed is None and x.report['errors']
r2=Route(body);x.guard(r2);assert r2.aborted and not r2.sent and len(x.report['requests'])==1
print(json.dumps(dict(checks=['shared fresh UUID namespace rejects reuse','reserve before possibly sent transport failure','unarmed retry rejects without second record'],passed=3,
 scope='existing real OwnedSession.guard, pure fake routes; no server/network/browser'),indent=2))
