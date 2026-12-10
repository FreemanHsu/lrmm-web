"""Patch proposal probe. Compiles only original methods; mocks auth metadata, I/O."""
exec(compile((__import__('pathlib').Path(__file__).parent/'probe.py').read_text(),'original-probe','exec'))
state=method(cls(web,'PetOwned'),'state')
fragment=ast.parse('''
if getattr(self,'in_close',False) and self.auto_cleanup is not None:
    if not self.auto_cleanup['accepted'] and not getattr(self,'waiting_close',False):
        self.waiting_close=True
        try:s=OwnedSession.wait(self,lambda q:self.auto_cleanup['accepted'],timeout=40)
        finally:self.waiting_close=False
    if self.auto_cleanup['accepted']:self.ownership_anchor=None
''').body
state.body[-1:-1]=fragment
close=ast.parse('''def close(self):
    if not self.owned:return
    self.in_close=True
    return super().close()
''').body[0]
class IOStub(Stub):
    def state(self):
        if self.samples:self.sample=self.samples.pop(0)
        return self.sample
    def adopt(self,s,attempt):self.context={'epoch':s['epoch'],'attempt':attempt,'map':'057'};self.adoptions+=1
    def wait(self,predicate,timeout=40):
        self.wait_calls+=1
        for _ in range(4):
            s=self.state()
            if predicate(s):return s
        raise AssertionError('Bounded recovery wait exhausted')
    def write(self,path,body,action,**kw):
        assert path=='/api/logout' and body=={}
        # Simulates Base prewrite binding; no route/page/network executes.
        self.exact(self.sample)
        self.report['requests'].append({'path':path,'body':body})
        self.closing={'public':self.sample['epoch'],'attempt':self.context['attempt'],'retry':self.sample['retry'],'roles':['login','manager','zone']}
        self.samples=[{'epoch':self.closing['public']+1,'retry':self.sample['retry'],'phase':'offline','connected':False,'world':None,'latest':[],'ready':False,'pending':None,'transport':{'zone_connections':0,'handoffs':[],'last_close':{'epoch':self.closing['attempt'],'complete':True,'roles':self.closing['roles']}}}]
class AuthMock:
    @staticmethod
    def auth_progress(s,*a,**kw):
        accepted=s.get('phase')=='online' and s.get('role')=='arlen1707' and s.get('map')=='057'
        return {'accepted':accepted,'epoch':s['epoch']}
classes[0].bases=[ast.Name(id='IOStub',ctx=ast.Load())]
classes[1].body=[state,close]
env.update(IOStub=IOStub,OwnedSession=IOStub,recovery=AuthMock)
exec(compile(ast.fix_missing_locations(ast.Module(body=classes,type_ignores=[])),'proposed-close-ast','exec'),env)
def instance(wrong=False):
    y=env['Pet']();y.__dict__=copy.deepcopy(x.__dict__)
    y.auto_cleanup=None;y.cleanup_only=False;y.wait_calls=0;y.adoptions=0;y.owned=True
    y.report={'requests':[],'errors':[]};y.context={'epoch':862,'map':'057'}
    y.ownership_anchor['before']['entry_generation']=1
    y.samples=[{'epoch':863,'retry':1,'phase':'reconnecting'}, {'epoch':863,'retry':1,'phase':'online','role':'wrong' if wrong else 'arlen1707','map':'057','entry_generation':2}]
    return y
normal=instance();normal.close()
assert normal.report['normal_close_verified'] is True and normal.wait_calls==2 and normal.adoptions==1 and normal.ownership_anchor is None
assert normal.report['requests']==[{'path':'/api/logout','body':{}}]
wrong=instance(True)
try:wrong.close()
except AssertionError as e:assert str(e)=='Bounded recovery wait exhausted'
else:raise AssertionError('Unproved ownership adopted')
assert wrong.adoptions==0 and wrong.report['requests']==[]
# A later dispatch-time state observes recovery after close has already begun.
dispatch=instance();dispatch.in_close=True
s=dispatch.state()
assert s['phase']=='online' and s['epoch']==863 and dispatch.adoptions==1 and dispatch.wait_calls==1 and dispatch.ownership_anchor is None
result={'proposal_only':True,'real_wrappers_imported':False,'normal_close_first_detected_recovery':'one bounded auth wait + normal-close wait, only logout','dispatch_state_first_detected_recovery':'returns adopted current state and clears anchor','unaccepted_auth':'bounded stop; zero adoption and zero POST','auth_proof_boundary':'mocked accepted/rejected result; existing real auth_progress unchanged and not retested','external_calls':0}
(OUT/'patch-checks.json').write_text(json.dumps(result,indent=2)+'\n')
(OUT/'close-state-proposal.txt').write_text(ast.unparse(close)+'\n\n# Insert before final return s of state():\n'+'\n'.join(ast.unparse(n) for n in fragment)+'\n')
print(json.dumps(result,indent=2))
