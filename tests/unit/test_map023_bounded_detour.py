"""T1675 actual927 planning regression. No browser/network/game or var dependencies.
Local completed endpoint is a planning assumption; no server arrival claim.
"""
import ast
import copy
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import tarfile
import tempfile
import time
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[2]
DRIVER = ROOT / 'tests/browser/test_map113_live.py'

JS_PROBE = r''''use strict';
const fs=require('fs'),assert=require('assert'),path=require('path');
const O=__dirname,base=O;
const N=require(path.join(base,'navigation.js')),WorldNavigation=N;
const input=JSON.parse(fs.readFileSync(path.join(base,'input.json')));
const original=fs.readFileSync(path.join(base,'plan.js.txt'),'utf8');
const candidate=fs.readFileSync(path.join(O,'candidate-plan.txt'),'utf8');
const product=fs.readFileSync(path.join(base,'planMove.js.txt'),'utf8');
function execute(source,state,cell,flag,patch=()=>{}){
 const s=structuredClone(state),m=s.latest[0];
 const nav=new N.Navigation(256,256,Buffer.from(s.world.map_collision.flags_b64,'base64'));
 const sim={player:{serverSlot:0,generation:m.generation,cell:{x:cell[0],y:cell[1]},history:[],action:null,route:[],segment:null},pets:[]};
 const live={ready:s.ready,epoch:s.epoch,pending:new Set(),generation:1,slots:[0],ownerRevision:s.world.pet_roster_revision,ownerPets:s.world.pets,motion:new Map([[0,m]])};
 const planMove=eval('('+product+')'),worldPreview={live,sim,nav,planMove};
 const v={state:s,gate:input.gate,bounds:input.bounds,goal:input.goal};if(flag!==undefined)v.allow_bounded_detour=flag;
 patch({s,sim,live,nav,v});const before=JSON.stringify({s,sim,flags:Array.from(nav.flags)});
 let result;try{result={plan:eval('('+source+')')(v)}}catch(e){result={error:e.message}}
 assert.equal(JSON.stringify({s,sim,flags:Array.from(nav.flags)}),before,'planner mutated actual input');
 return result;
}
const checks=[];function check(name,fn){fn();checks.push(name)}
let found;
check('actual927 explicit bounded detour',()=>{found=execute(candidate,input.state,input.local_cell,true);assert(found.plan,JSON.stringify(found));assert.deepEqual(found.plan.goal,{x:117,y:142});assert.deepEqual(found.plan.body.actors,[{slot:0,generation:0,target:[117,142]}]);const q=found.plan.planning_only;assert.equal(q.second_dispatched,false);assert(q.second.remaining<q.original_remaining);assert.equal(found.plan.paths[0].local.length,2);assert(found.plan.paths[0].reported.length<=49);assert(q.second.local.length<=17&&q.second.reported.length<=49)});
check('default and false preserve actual refusal',()=>{for(const flag of [undefined,false,1,'true'])assert.deepEqual(execute(candidate,input.state,input.local_cell,flag),execute(original,input.state,input.local_cell))});
check('active pet snapshot refuses exceptional path',()=>{const p=execute(candidate,input.state,input.local_cell,true,({s})=>{s.world.pets['0:0']={storage:0,slot:0}});assert(p.error)});
check('uncompleted local endpoint refuses exceptional path',()=>{const p=execute(candidate,input.state,input.local_cell,true,({s})=>s.latest[0].target=[117,142]);assert(p.error)});
check('wrong current generation cannot bypass checked',()=>{const p=execute(candidate,input.state,input.local_cell,true,({sim})=>sim.player.generation++);assert(p.error)});
check('predicted second is replanned using synthetic future75',()=>{const s=structuredClone(input.state),q=found.plan.planning_only;s.latest[0].cell=[...input.local_cell];s.latest[0].target=[found.plan.goal.x,found.plan.goal.y];const next=execute(original,s,s.latest[0].target);assert(next.plan);assert.deepEqual(next.plan.target,q.second.target);assert(!next.plan.planning_only)});
const report=JSON.parse(fs.readFileSync(path.join(O,'report.json')));
const steps=report.steps;
check('all12 actual ordinary starts retain exact old output',()=>{for(let i=0;i<report.moves.length;i++){const move=report.moves[i];const state=i===0?steps.find(x=>x.step==='fresh_assets').state:steps.find(x=>x.step==='move_'+i).state;const old=execute(original,state,move.plan.start);assert(old.plan,'old plan at '+i);for(const flag of [undefined,false,true])assert.deepEqual(execute(candidate,state,move.plan.start,flag),old,'ordinary '+i)}});
fs.writeFileSync(path.join(O,'plan-result.json'),JSON.stringify({synthetic_planning_only:true,checks,actual927:found,default_comparisons:12*3},null,2)+'\n');
console.log(JSON.stringify({passed:checks.length,checks,goal:found.plan.goal,planning_only:found.plan.planning_only},null,2));
'''

FLOW_PROBE = r'''s=DRIVER.read_text();t=ast.parse(s)
cls=next(n for n in t.body if isinstance(n,ast.ClassDef) and n.name=='Flow')
base=ast.parse((O/'original.py').read_text());bc=next(n for n in base.body if isinstance(n,ast.ClassDef) and n.name=='Flow')
unchanged=[n.name for n in bc.body if isinstance(n,ast.FunctionDef) and n.name not in ('__init__','walk')]
for name in unchanged:assert ast.dump(next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name==name))==ast.dump(next(n for n in bc.body if isinstance(n,ast.FunctionDef) and n.name==name))
def require(c,m):
 if not c:raise AssertionError(m)
ns={'time':time,'deepcopy':copy.deepcopy,'require':require,'PLAN':'synthetic PLAN already tested separately','MODES':{'023':{'gates':{'003':(102,(69,78,27,30),'006',(50,62,215,219))},'max_moves':140,'max_seconds':1800,'one_way':True},'014':{'gates':{'003':(102,(69,78,27,30),'006',(50,62,215,219))},'max_moves':140,'max_seconds':1800}}}
exec(compile(ast.Module(body=[cls],type_ignores=[]),'<candidate Flow AST>','exec'),ns)
F=ns['Flow'];p=json.loads((O/'plan-result.json').read_text())['actual927']['plan'];state=json.loads((O/'input.json').read_text())['state']
class DispatchStop(Exception):pass
class Session:
 def __init__(self,plan):self.report={'requests':[]};self.plan=plan;self.args=[];self.sent=[];self.page=self;self.saves=0
 def evaluate(self,code,arg):self.args.append(copy.deepcopy(arg));return {'plan':copy.deepcopy(self.plan)}
 def save(self):self.saves+=1
 def write(self,path,body,callback):self.sent.append((path,copy.deepcopy(body)));raise DispatchStop('uncertain transport: stop, never retry')
def make(mode='023',plan=p):
 x=Session(plan);f=F(x,SimpleNamespace(stat=lambda:SimpleNamespace(st_size=0)),mode);f.idle=lambda:copy.deepcopy(state);return f,x
checks=[]
f,x=make()
try:f.walk(gate=True,limit=1)
except DispatchStop:pass
else:raise AssertionError('first normal write missing')
assert x.sent==[('/api/move',p['body'])] and x.args[0]['allow_bounded_detour'] is True
assert f._detour_maps=={'003'} and x.report['bounded_detour_plans'][0]['plan']==p
checks.append('first side-step exactly one actual normal body; planning second never dispatched')
try:f.walk(gate=True,limit=1)
except AssertionError as e:assert 'One explicit' in str(e)
else:raise AssertionError('second detour allowed')
assert len(x.sent)==1 and x.args[-1]['allow_bounded_detour'] is False
checks.append('uncertain first dispatch consumes once-per-map; second exceptional body rejected')
f,x=make('014')
try:f.walk(gate=True,limit=1)
except AssertionError as e:assert 'One explicit' in str(e)
else:raise AssertionError('other mode allowed')
assert not x.sent and x.args[-1]['allow_bounded_detour'] is False
checks.append('other mode zero writes for exceptional result')
plain=copy.deepcopy(p);plain.pop('planning_only');f,x=make('014',plain)
try:f.walk(gate=True,limit=1)
except DispatchStop:pass
assert x.sent==[('/api/move',plain['body'])] and not f._detour_maps and not x.saves
checks.append('old ordinary dispatch unchanged')
f,x=make();x.evaluate=lambda *_:{'error':'No bounded safe normal party segment'}
try:f.walk(gate=True,limit=1)
except AssertionError as e:assert 'Navigation preview refused' in str(e)
else:raise AssertionError('no candidate passed')
assert not x.sent and not f._detour_maps
checks.append('all candidates fail: zero write')
(O/'flow-result.json').write_text(json.dumps({'synthetic_only':True,'checks':checks,'unchanged_methods_ast':unchanged,'default_budget_unchanged':True},indent=2)+'\n')
print(json.dumps({'passed':len(checks),'checks':checks,'unchanged_methods':unchanged}))
'''

class BoundedDetourTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix='lrmm-bounded-detour-')
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.o = Path(cls.tmp.name)
        evidence = ROOT / 'docs/evidence/t1670-map023-approach'
        pins = json.loads((evidence/'PINS.json').read_text())
        for name in ('report.json.gz', 'execution-sources.tar.gz'):
            assert hashlib.sha256((evidence/name).read_bytes()).hexdigest() == pins[name]
        report = json.loads(gzip.decompress((evidence/'report.json.gz').read_bytes()))
        with tarfile.open(evidence/'execution-sources.tar.gz') as archive:
            sources = {name: archive.extractfile(name).read() for name in (
                'tests/browser/test_map113_live.py', 'web/navigation.js', 'web/world-player.js')}
        for name, data in sources.items():
            matches = [sha for key,sha in report['source_sha256'].items() if key == name or key.endswith('/'+name)]
            assert matches == [hashlib.sha256(data).hexdigest()]
        def plan(source):
            tree = ast.parse(source)
            return next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign)
                and any(isinstance(x,ast.Name) and x.id=='PLAN' for x in n.targets))
        (cls.o/'original.py').write_bytes(sources['tests/browser/test_map113_live.py'])
        (cls.o/'plan.js.txt').write_text(plan(sources['tests/browser/test_map113_live.py']))
        (cls.o/'candidate-plan.txt').write_text(plan(DRIVER.read_text()))
        (cls.o/'navigation.js').write_bytes(sources['web/navigation.js'])
        world = sources['web/world-player.js'].decode()
        start = world.index('function planMove(')
        (cls.o/'planMove.js.txt').write_text(world[start:world.index('function memberContext',start)].strip())
        state = next(x['state'] for x in report['steps'] if x['step']=='root_failed_current')
        assert state['epoch']==927 and state['latest'][0]['target']==[116,142]
        (cls.o/'input.json').write_text(json.dumps(dict(state=state,local_cell=[116,142],gate=102,bounds=[69,78,27,30],goal=None)))
        (cls.o/'report.json').write_text(json.dumps(report))
        (cls.o/'probe.js').write_text(JS_PROBE)
        cls.node = subprocess.run(['node',str(cls.o/'probe.js')],capture_output=True,text=True,timeout=90)

    def test_actual927_and_twelve_old_segments(self):
        self.assertEqual(self.node.returncode,0,self.node.stderr+self.node.stdout)
        result=json.loads((self.o/'plan-result.json').read_text())
        self.assertEqual(len(result['checks']),7)
        self.assertEqual(result['default_comparisons'],36)

    def test_flow_single_write_once_per_map(self):
        self.assertEqual(self.node.returncode,0,self.node.stderr+self.node.stdout)
        def require(c,m):
            if not c:raise AssertionError(m)
        env=dict(O=self.o,DRIVER=DRIVER,ast=ast,copy=copy,json=json,time=time,Path=Path,
                 SimpleNamespace=SimpleNamespace,require=require)
        exec(compile(FLOW_PROBE,'<bounded Flow AST>','exec'),env)
        self.assertEqual(len(env['checks']),5)


if __name__=='__main__':unittest.main()
