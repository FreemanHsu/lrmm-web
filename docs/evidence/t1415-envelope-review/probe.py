"""Offline AST-only T1415 review: no wrapper import or external entry calls."""
import ast,copy,hashlib,json
from pathlib import Path
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=ROOT/'var/t1415'
paths=['var/t1411_web.py','var/t1060_root_runner.py','var/t1201_cross_entry.py','var/t1082_observe_slot2.py','tests/browser/live_owned_session.py','tests/browser/test_pet_target_live.py','tests/browser/test_map113_live.py','web/pet-ui.js']
sources={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in paths}
web=ast.parse((ROOT/paths[0]).read_text());base=ast.parse((ROOT/paths[1]).read_text())
def cls(tree,name):return next(n for n in ast.walk(tree) if isinstance(n,ast.ClassDef) and n.name==name)
def method(c,name):return copy.deepcopy(next(n for n in c.body if isinstance(n,ast.FunctionDef) and n.name==name))
def require(v,message):
    if not v:raise AssertionError(message)
class Stub:
    def state(self):return self.sample
    def save(self):pass
    def exact(self,s,*a):require(s['epoch']==self.context['epoch'] and s['phase']=='online','Owned context changed')
    def write(self,*a,**k):raise AssertionError('Unexpected POST in offline probe')
    def wait(self,*a,**k):self.wait_calls+=1;raise AssertionError('Reached bounded wait')
class Recovery:
    @staticmethod
    def auth_progress(*args,**kwargs):return {'accepted':False}
class Metadata:
    @staticmethod
    def metadata(*args,**kwargs):return []
# Only the existing close method and draft state/close methods are compiled.
classes=[ast.ClassDef(name='Base',bases=[ast.Name(id='Stub',ctx=ast.Load())],keywords=[],body=[method(cls(base,'RootOwned'),'close')],decorator_list=[]),ast.ClassDef(name='Pet',bases=[ast.Name(id='Base',ctx=ast.Load())],keywords=[],body=[method(cls(web,'PetOwned'),'state'),method(cls(web,'PetOwned'),'close')],decorator_list=[])]
env={'Stub':Stub,'require':require,'deepcopy':copy.deepcopy,'OwnedSession':Stub,'m':Metadata,'recovery':Recovery}
Metadata.CHARACTER='arlen1707'
exec(compile(ast.fix_missing_locations(ast.Module(body=classes,type_ignores=[])),'review-only-close-ast','exec'),env)
x=env['Pet']();x.owned=True;x.armed=None;x.wait_calls=0;x.auto_cleanup=None;x.cleanup_only=False
x.context={'epoch':862,'map':'057'};x.recovery=None;x.last_npc_before=None;x.last_npc=None;x.last_move_before=None
x.report={'requests':[],'errors':[]};x.journal='never-opened'
x.ownership_anchor={'before':{'epoch':862,'retry':0,'last_event_id':1},'offset':0,'origin_close':{'epoch':862,'complete':True,'roles':['login','manager','zone']}}
x.sample={'epoch':863,'retry':1,'phase':'reconnecting'}
try:x.close()
except AssertionError as error:result={'assertion':str(error),'wait_calls':x.wait_calls,'cleanup_only':x.cleanup_only,'automatic_recovery_detected':x.auto_cleanup is not None,'game_POSTs':0}
assert result['wait_calls']==0 and result['automatic_recovery_detected'] and result['cleanup_only']
assert result['assertion']=='Cleanup requires current dispatched NPC283 transition'
report=json.loads((ROOT/'var/t1337-prepared01/report.json').read_text())
audit=json.loads((ROOT/'var/t1337-prepared01/root-audit.json').read_text())
lease=json.loads((ROOT/'var/t1337-prepared01-lease.json').read_text())
lookup=lambda label:next(q['state'] for q in report['steps'] if q['step']==label)
last=lookup('refined_before_close');entry=lookup('refined_recovered')
assert report['normal_close_verified'] is True and report['source_hashes_stable'] is True and report['errors']==[]
assert audit['report_sha256']==lease['report_sha256']==hashlib.sha256((ROOT/'var/t1337-prepared01/report.json').read_bytes()).hexdigest()
assert audit['raw_sha256']==report['raw_sha256']==hashlib.sha256((ROOT/'var/t1337-prepared01/packets.ndjson').read_bytes()).hexdigest()
assert lease['status']=='released' and last['epoch']==entry['epoch']==845
assert [last['world']['pets']['1:'+str(i)]['resource'] for i in (0,6,7)]==[543,2035,2034]
assert 'refined_recovery_raw' in report
out={'review_type':'offline_AST_only_no_wrapper_import','source_sha256':sources,'cleanup_first_detection_probe':result,'prior845_binding_checks':'passed','prior845_full_fresh_comparison':'not run; future fresh is unavailable','assets_interface':'pending T1413; not claimed integrated','recall_draft_refusal':'intentional unexecuted boundary'}
(OUT/'checks.json').write_text(json.dumps(out,indent=2)+'\n')
(OUT/'draft-reviewed.py').write_bytes((ROOT/'var/t1411_web.py').read_bytes())
print(json.dumps(out,indent=2))
