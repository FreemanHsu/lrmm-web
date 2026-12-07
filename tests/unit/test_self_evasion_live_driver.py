"""T451 offline contracts. Synthetic fixtures cannot establish real gameplay."""
import _paths
import contextlib
import importlib.util
import io
import json
import socket
import subprocess
import tempfile
import sys
import types
import unittest
from unittest.mock import patch

spec=importlib.util.spec_from_file_location('t451_driver',_paths.ROOT/'tools/check_self_evasion_live.py')
d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)
REFERENCE,PROTECTED=d.prior()
EP=100


def online():
    old=json.loads((_paths.ROOT/d.ROSTER).read_text())['after_public']
    w=d.copy(old);w.pop('epoch');w['player'].update(entity_id=33,cell=[92,112],effects=[])
    w['skills']=d.copy(REFERENCE['skills']);w['skill_points']=1;w.update(combat={'target':None},pickup_pending={})
    w['skill_effects']=dict(epoch=EP,kind=3,entity=33,complete=True,effects=[],known_absent=[])
    counts={f'zone:{direction}:{op}':1 for direction,op in (('send',100),('send',105),('receive',102),('receive',104),('receive',74),('receive',70),('receive',67))}
    counts.update({f'manager:{direction}:{op}':1 for direction in ('send','receive') for op in (0,2,6)});counts['manager:receive:7']=1
    return dict(mode='standalone',epoch=EP,retry=0,connected=True,ready=True,phase='online',map='057',world=w,
        transport={'zone_connections':1},character_selection=None,packet_counts=counts,pending=None,last_event_id=10)


def body():return dict(epoch=EP,request_id='only-once',expected=dict(skill=1,level=1,mp=15))


def budget(cast=False):
    b=d.Budget();b.claim(d.LOGIN);b.claim(d.SELECT)
    if cast:b.claim(d.CAST)
    return b


def confirmed():
    s=online();counts=d.copy(s['packet_counts']);intent=body()
    op=dict(kind='self_evasion',request_id=intent['request_id'],skill=1,level=1,target='self',status='confirmed',
        expected=dict(mp=15,cost=7,effect=1),mp_observed=True,success_observed=True,effect_observed=True,
        raw_result=1,epoch=EP,started_ms=100.25)
    s['world']['skill_operation']=op;s['world']['player']['stats'][11]=8
    for k,n in {'zone:send:152':1,'zone:receive:153':1,'zone:receive:69':2,'zone:receive:189':1}.items():s['packet_counts'][k]=n
    effects=lambda active:dict(epoch=EP,kind=3,entity=33,complete=True,effects=[dict(skill=1,effect=1)] if active else [],known_absent=[] if active else [1])
    events=[dict(id=11,type='vitals',actor_kind=3,index=11,value=8),
        dict(id=12,type='skill_result',caster_kind=3,target_kind=3,target_id=33,skill=1,raw_result=1),
        dict(id=13,type='skill_effects',state=effects(True),delta=dict(kind=3,entity=33,action=0,effects=[dict(skill=1,effect=1)])),
        dict(id=14,type='skill_operation',operation=d.copy(op)),
        dict(id=15,type='self_evasion_visual',request_id='only-once',skill=1,level=1,zero_value=True),
        dict(id=16,type='skill_effects',state=effects(False),delta=dict(kind=3,entity=33,action=1,effects=[dict(skill=0,effect=1)]))]
    for e in events:e.update(epoch=EP,bridge_ms=1000+e['id']*500)
    return s,counts,intent,op,events


def run_fixture(s=None):
    s=online() if s is None else s;r=object.__new__(d.Run)
    r.epoch=EP;r.stage='cast';r.owned=True;r.actor=33;r.source={};r.head='head';r.static=set();r.reference=REFERENCE;r.protected=PROTECTED;r.budget=budget()
    r.baseline=d.public(online(),EP);r.report=dict(errors=[],requests=[],assets={},closes=[],cancel_zero_post=True,status='running')
    r.state=lambda:s;r.save=lambda:None;r.bounded=lambda:None
    return r


def guard(r,path,payload,stage='cast'):
    r.stage=stage
    q=types.SimpleNamespace(request=types.SimpleNamespace(method='POST',url=d.ORIGIN+path,post_data_json=payload),sent=0,blocked=0)
    q.continue_=lambda:setattr(q,'sent',q.sent+1);q.abort=lambda:setattr(q,'blocked',q.blocked+1)
    with patch.object(d,'unchanged'):r.guard(q)
    return q


class EvasionDriverTests(unittest.TestCase):
    def test_actual_pinned_final_shape(self):
        self.assertEqual(REFERENCE['player']['gold'],9000);self.assertEqual(REFERENCE['skill_points'],1)
        self.assertEqual(REFERENCE['skills'],[dict(skill=1,level=1,allocated_sp=4)]);self.assertEqual(len(PROTECTED),2)
        d.baseline(d.public(online(),EP),REFERENCE)

    def test_exact_budget_close_and_never_retry(self):
        b=budget(True)
        for p in (d.CAST,d.LOGIN,d.SELECT,'/api/move','/api/skill/self-heal','/api/skills/allocate','/api/fault','/api/config'):
            with self.assertRaises(d.helper.HarnessFailure):b.claim(p)
        b.claim(d.LOGOUT)
        for p in (d.CAST,d.LOGOUT,d.entry.CANCEL):
            with self.assertRaises(d.helper.HarnessFailure):b.claim(p)
        with self.assertRaises(d.helper.HarnessFailure):d.Budget().claim(d.CAST)

    def test_cancel_can_close_owned_lobby_without_business(self):
        b=d.Budget();b.claim(d.LOGIN);b.claim(d.entry.CANCEL)
        self.assertEqual(b.counts,{d.LOGIN:1,'close':1})

    def test_strict_routes(self):
        self.assertTrue(d.permitted('POST',d.ORIGIN+d.LOGIN,set(),'login',False,dict(select_character=True)))
        for url in (d.ORIGIN+d.CAST+'?',d.ORIGIN+d.CAST+'#','http://localhost:18800'+d.CAST,'https://127.0.0.1:18800'+d.CAST,d.ORIGIN+'/api/move'):
            self.assertFalse(d.permitted('POST',url,set(),'cast',True,body()))
        self.assertFalse(d.permitted('POST',d.ORIGIN+d.LOGIN,set(),'login',False,{}))
        self.assertFalse(d.permitted('GET',d.ORIGIN+'/api/fault',{'/api/fault'},'cast',True))
        self.assertFalse(d.permitted('POST',d.ORIGIN+d.CAST,set(),'refresh',True,body()))

    def test_packet_budget_checks_actual_98_and_unrelated_send(self):
        s=online();d.audit(s,budget(),True)
        for key,n in (('zone:send:152',1),('zone:send:117',1),('zone:send:72',1),('manager:send:3',1),('manager:send:2',2)):
            v=d.copy(s);v['packet_counts'][key]=n
            with self.assertRaises(d.helper.HarnessFailure):d.audit(v,budget())
        s['packet_counts']['zone:send:152']=1;d.audit(s,budget(True))
        s['packet_counts']['zone:receive:153']=2
        with self.assertRaises(d.helper.HarnessFailure):d.audit(s,budget(True))
        s['packet_counts']['zone:receive:153']=1
        s['packet_counts']['zone:send:152']=2
        with self.assertRaises(d.helper.HarnessFailure):d.audit(s,budget(True))

    def test_mp_baseline_and_effect_transition_only(self):
        s=online();before=d.public(s,EP);s['world']['player']['stats'][11]=7
        d.baseline(d.public(s,EP),REFERENCE)
        s['world']['player']['stats'][11]=6
        with self.assertRaises(d.helper.HarnessFailure):d.baseline(d.public(s,EP),REFERENCE)
        s['world']['player']['effects']=[dict(kind=1,slot=1)];d.stable(before,d.public(s,EP))
        s['world']['player']['effects']=[dict(kind=2,slot=1)]
        with self.assertRaises(d.helper.HarnessFailure):d.public(s,EP)

    def test_unrelated_assets_and_random_pets_preserved(self):
        before=d.public(online(),EP)
        for mutate in (lambda x:x['player']['stats'].__setitem__(1,99),lambda x:x['pets']['1:0'].__setitem__('resource',999),
            lambda x:x['inventory']['pocket']['0'].__setitem__('duration',1),lambda x:x['player'].__setitem__('cell',[91,112]),
            lambda x:x['pets']['1:0'].__setitem__('generation',999)):
            changed=d.copy(before);mutate(changed)
            with self.assertRaises(d.helper.HarnessFailure):d.stable(before,changed)

    def test_owner_and_complete_entry_fail_closed(self):
        for field,value in (('epoch',EP+1),('retry',1),('phase','reconnecting'),('ready',False)):
            s=online();s[field]=value
            with self.assertRaises(d.helper.HarnessFailure):d.public(s,EP)
        s=online();s['world']['skills_snapshot_complete']=False
        with self.assertRaises(d.helper.HarnessFailure):d.public(s,EP)

    def test_three_receipt_evidence_and_exact_counters(self):
        s,counts,intent,op,events=confirmed();self.assertEqual(d.confirmation(s,intent,counts),op)
        for field,value in (('status','unconfirmed'),('mp_observed',False),('success_observed',False),('effect_observed',False),('raw_result',14),('epoch',EP-1),('request_id','old'),('prior_session',True),('started_ms',True)):
            v=d.copy(s);v['world']['skill_operation'][field]=value
            with self.assertRaises(d.helper.HarnessFailure):d.confirmation(v,intent,counts)
        for key in ('zone:send:152','zone:receive:153','zone:receive:69','zone:receive:189'):
            v=d.copy(s);v['packet_counts'][key]=0
            with self.assertRaises(d.helper.HarnessFailure):d.confirmation(v,intent,counts)

    def test_original_sse_start_end_and_diagnostic(self):
        s,c,b,op,events=confirmed();ev=d.evidence(events,b,33,10)
        self.assertEqual(ev['observed_elapsed_ms'],1500);self.assertEqual(ev['receipt'],op)
        for i in range(len(events)):
            rows=d.copy(events);rows.pop(i)
            with self.assertRaises(d.helper.HarnessFailure):d.evidence(rows,b,33,10)
        for mutate in (lambda x:x[0].__setitem__('value',15),lambda x:x[1].__setitem__('target_id',34),
            lambda x:x[2]['delta'].__setitem__('action',1),lambda x:x[4].__setitem__('zero_value',False),
            lambda x:x[-1].__setitem__('bridge_ms',0),lambda x:x[-1].__setitem__('epoch',EP-1)):
            rows=d.copy(events);mutate(rows)
            with self.assertRaises(d.helper.HarnessFailure):d.evidence(rows,b,33,10)

    def test_stale_or_duplicate_sse_cannot_supply_evidence(self):
        s,c,b,op,events=confirmed()
        with self.assertRaises(d.helper.HarnessFailure):d.evidence(events,b,33,11)
        with self.assertRaises(d.helper.HarnessFailure):d.evidence(events+[events[-1]],b,33,10)
        with self.assertRaises(d.helper.HarnessFailure):d.evidence(events[::-1],b,33,10)

    def test_mp_full_stats_sse_is_supported(self):
        s,c,b,op,events=confirmed();events[0].update(type='player_stats',stats=d.copy(s['world']['player']['stats']))
        d.evidence(events,b,33,10)

    def test_guard_exact_cast_and_double_click(self):
        r=run_fixture();self.assertEqual(guard(r,d.CAST,body()).sent,1);self.assertEqual(r.report['event_barrier'],10)
        self.assertEqual(guard(r,d.CAST,body()).blocked,1);self.assertEqual(r.budget.counts[d.CAST],1)

    def test_guard_rejects_changed_preview_or_cancel_missing(self):
        for mutate in (lambda b:b['expected'].__setitem__('mp',14),lambda b:b.__setitem__('epoch',EP-1),
            lambda b:b['expected'].__setitem__('skill',2),lambda b:b.__setitem__('target','self')):
            r=run_fixture();b=body();mutate(b);self.assertEqual(guard(r,d.CAST,b).blocked,1);self.assertNotIn(d.CAST,r.budget.used)
        r=run_fixture();r.report['cancel_zero_post']=False
        self.assertEqual(guard(r,d.CAST,body()).blocked,1)

    def test_guard_stops_business_after_error_source_drift_or_refresh(self):
        r=run_fixture();r.report['errors']=[{'source':'earlier'}]
        self.assertEqual(guard(r,d.CAST,body()).blocked,1)
        r=run_fixture();self.assertEqual(guard(r,d.CAST,body(),'refresh').blocked,1)
        r=run_fixture()
        with patch.object(d,'unchanged',side_effect=d.helper.HarnessFailure('changed')):
            q=types.SimpleNamespace(request=types.SimpleNamespace(method='POST',url=d.ORIGIN+d.CAST,post_data_json=body()),continue_=lambda:self.fail('sent'),abort=lambda:None)
            r.guard(q)
        self.assertNotIn(d.CAST,r.budget.used)

    def test_full_roster_protection_and_unique_slot2(self):
        s=online();s.update(world=None,ready=False,phase='selecting');s['transport']['zone_connections']=0
        row=dict(slot=2,name='1707120702',type=0,level=6,stats=[8569,0,0],status=0,status_time=1,pets=[])
        s['character_selection']=dict(epoch=EP,selection_id=4,status='waiting',characters=d.copy(PROTECTED)+[row],creation_operation=None,creation_previous=None)
        self.assertEqual(d.first.growth.lobby(s,EP,PROTECTED)['slot'],2)
        s['character_selection']['characters'][0]['status_time']+=1
        with self.assertRaises(d.helper.HarnessFailure):d.first.growth.lobby(s,EP,PROTECTED)

    def test_failure_cleanup_and_final_budget_are_independent(self):
        r=run_fixture();r.browser=r.playwright=r.page=None;r.budget=budget(True);r.opener=object()
        r.normal=lambda:(_ for _ in ()).throw(RuntimeError('unknown'));r.post_record=lambda *a:None
        def cleanup(*args):
            self.assertEqual(r.stage,'cleanup');self.assertEqual(r.remaining,8);r.budget.claim(d.LOGOUT)
            return {'complete':True}
        final=online();final['packet_counts']['zone:send:152']=2;r.state=lambda:final
        with patch.object(d.entry,'cleanup_owned',side_effect=cleanup),patch.object(d,'unchanged'),contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(r.execute(),1)
        self.assertFalse(r.owned);self.assertTrue(r.report['ended_offline']);self.assertIn('final_budget_error',r.report)
        self.assertEqual(r.budget.counts[d.CAST],1)

    def test_cleanup_failure_preserves_original_error_and_demands_root(self):
        r=run_fixture();r.browser=r.playwright=r.page=None;r.opener=object();r.post_record=lambda *a:None
        r.normal=lambda:(_ for _ in ()).throw(RuntimeError('unknown'))
        with patch.object(d.entry,'cleanup_owned',side_effect=RuntimeError('owner changed')),patch.object(d,'unchanged'),contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(r.execute(),1)
        self.assertTrue(r.report['root_action_required']);self.assertEqual(r.report['failed_stage'],'cast');self.assertTrue(r.owned)

    def test_cli_is_explicit_and_offline(self):
        with patch.object(socket.socket,'connect',side_effect=AssertionError('No network')),patch.object(d.Run,'execute',side_effect=AssertionError('No execution')):
            with self.assertRaises(d.helper.HarnessFailure):d.main([])
            with self.assertRaises(d.helper.HarnessFailure):d.main(['--execute','--execute'])
            with self.assertRaises(d.helper.HarnessFailure):d.main(['--print-source-digest','--execute'])
            with contextlib.redirect_stdout(io.StringIO()),self.assertRaises(SystemExit) as result:d.main(['--help'])
            self.assertEqual(result.exception.code,0)

    def test_original_event_listener_executes_once_without_network(self):
        program=r"""
const vm=require('vm'),assert=require('assert');let listener,timers=[];
const p={current:{started:42,tick:4},seen:new Set(['only-once']),pose:()=>({action:3,direction:0,step:2}),soundStates:new Map([[1,{playing:true}]])};
const c={structuredClone,performance:{now:()=>142},setTimeout:(f,ms)=>{assert.equal(ms,100);timers.push(f)},
 worldPreview:{live:{source:{addEventListener:(kind,fn)=>{assert.equal(kind,'message');listener=fn}}}}};
c.window=c;c.selfEvasionPresentation=p;vm.createContext(c);vm.runInContext('('+process.argv[1]+')()',c);
const send=e=>listener({data:JSON.stringify(e)});
send({id:1,type:'secret',raw:'NEVER_COPY'});assert.equal(c.t451Events.length,0);
send({id:2,type:'skill_operation',epoch:100,bridge_ms:2,raw:'NEVER_COPY',operation:{kind:'self_evasion',request_id:'only-once',status:'confirmed'}});
send({id:3,type:'skill_operation',operation:{kind:'self_evasion',request_id:'only-once',status:'confirmed'}});
assert.equal(timers.length,1);timers[0]();assert.equal(c.t451PresentationObservation.current.started,42);
assert.equal(c.t451PresentationObservation.audio_playing,true);assert(!JSON.stringify(c.t451Events).includes('NEVER_COPY'));
for(let i=0;i<600;i++)send({id:i+4,type:'vitals'});assert.equal(c.t451Events.length,512);assert(c.t451Overflow);
"""
        subprocess.run(['node','-e',program,d.OBSERVE],check=True,capture_output=True,text=True)

    def test_offline_import_help_and_digest_block_socket_connect(self):
        program="""import socket,runpy,sys
socket.socket.connect=lambda *a,**k:(_ for _ in ()).throw(AssertionError('No network'))
sys.argv=['check_self_evasion_live.py','--print-source-digest']
runpy.run_path('tools/check_self_evasion_live.py',run_name='__main__')
"""
        result=subprocess.run([sys.executable,'-B','-c',program],cwd=_paths.ROOT,capture_output=True,text=True,check=True)
        self.assertRegex(result.stdout.strip(),r'^[0-9a-f]{64}$')

    def test_event_observer_is_passive_and_bounded(self):
        self.assertIn("source.addEventListener('message'",d.OBSERVE);self.assertNotIn('new EventSource',d.OBSERVE)
        self.assertNotIn('dispatchEvent',d.OBSERVE);self.assertNotIn('raw_packet',d.OBSERVE)
        self.assertIn('setTimeout',d.OBSERVE);self.assertIn('},100)',d.OBSERVE)
        self.assertIn('t451Events.length>=512',d.OBSERVE)


if __name__=='__main__':unittest.main()
