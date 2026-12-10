"""Synthetic bounded analyzer checks; real observer/parser, no streams/sockets."""
import json,struct
from copy import deepcopy
from pathlib import Path
from analyze import analyze,ROOT
from native_vitals_observer import NativeVitalsObserver
from protocol import frame
from pet_view import PetView
import hashlib

def pet(slot,resource):
    r=bytearray(120);r[:4]=struct.pack('<BBH',0,slot,resource);r[4:8]=b'Pet\0';r[35:37]=struct.pack('<H',200)
    stats=[0]*14;stats[10:]=[100,500,100,500];r[62:90]=struct.pack('<14H',*stats)
    if resource==543:
        r[101]=3
        for offset in (102,108,114):r[offset:offset+6]=struct.pack('<HI',3709,90)
    return b'\x67'+r
records=[pet(i,r)for i,r in enumerate((543,2035,2034))]
rows=[dict(type='capture_listening',at_ms=0,ports=[22005,21286,20167,20168])]
for cid,start in ((1,1),(2,100)):
    fields=dict(connection_id=cid,port=20167);rows.append(dict(type='connection_opening',at_ms=start,**fields));o=NativeVitalsObserver();now=start
    bodies=[b'\x65']
    for slot,b in enumerate(records):
        stats=[0]*14;stats[10:]=[100,500,100,500]
        if cid==2 and slot==0:
            b=bytearray(b)
            for offset in (105,111,117):b[offset:offset+4]=struct.pack('<I',85)
            b=bytes(b)
        bodies.extend([struct.pack('<BB14HB',0xbc,slot,*stats,0),b])
    if cid==1:bodies.append(struct.pack('<BBBH',0xbd,1,11,520))
    for b in bodies:
        now+=1;rows.extend(dict(e,**fields)for e in o.feed('rx',frame(b,17,93),now))
    for d in ('rx','tx'):rows.extend(dict(e,**fields)for e in o.finish(d,now+1))
    dirs={d:dict(eof=True,stop='eof')for d in ('rx','tx')};writers={w:dict(close='ok',wait_closed='ok')for w in ('client','server')}
    rows.append(dict(type='relay_closed',at_ms=now+2,termination='both_eof',normal_transport_close=True,forced_cancel=False,directions=dirs,writers=writers,observation=dict(stopped=False,failure=None,summary=o.summary()),**fields))
rows.append(dict(type='capture_stopped',connections=2,connections_completed=2,journal_failure=None,observation_failures=0,connection_errors=0,connections_cancelled=0,listener_close_failures=0,listener_wait_failures=0))
# W1 origin genuinely remains pocket67/120s, current converted view100s.
w1={}
for i,b in enumerate(records):
    origin=bytearray(b);origin[1]=1;origin[2]=i+5
    if i==0:
        for offset in (105,111,117):origin[offset:offset+4]=struct.pack('<I',120)
    pv=PetView.from_packet(bytes(origin)).converted(0,i,[100]*3 if i==0 else []).public()
    w1[str(i)]=dict(pv['view'],origin=pv['origin'])
for e in rows:
    if 'at_ms'in e:e['at_ms']*=1000
plan=dict(a=1,b=2,a_exit_at_ms=10000,w1_pets=w1,
    timer_clocks=dict(start=dict(utc='2026-12-10T00:00:00Z',monotonic_ms=0),end=dict(utc='2026-12-10T00:02:00Z',monotonic_ms=120000)),
    online_intervals=[dict(start='2026-12-10T00:00:00Z',end='2026-12-10T00:00:20Z',source='synthetic W1/A'),dict(start='2026-12-10T00:01:40Z',end='2026-12-10T00:02:00Z',source='synthetic B')])
r=analyze(rows,plan);assert r['gate_slots']==[1];assert r['comparison'][1]['a_last']['stats'][11]==520
assert r['comparison'][1]['b_first_bc']['stats'][11]==500;assert not r['comparison'][1]['b_first_bc']['identity_known_at_event']
for name,mutate in [('grace_timeout',lambda x:x[-2].update(termination='grace_timeout')),('missing_identity',lambda x:x.__setitem__(slice(None),[e for e in x if not(e.get('type')=='identity'and e.get('connection_id')==2)])),('opaque_payload',lambda x:x[0].update(data='secret')),('unknown_event',lambda x:x[0].update(type='unknown'))]:
    b=deepcopy(rows);mutate(b)
    try:analyze(b,plan)
    except ValueError:pass
    else:raise AssertionError(name)
q=deepcopy(plan);q['a_exit_at_ms']=7000;assert analyze(rows,q)['status']=='no_discriminating_natural_sample'
for name,change in [('wrong_current_slot',lambda q:q['w1_pets']['0'].update(slot=1)),('origin_not_view_baseline',lambda q:q['w1_pets']['0'].update(equipment_durations=[80]*3)),('unknown_equipment',lambda q:q['w1_pets']['0'].update(equipment_items=[3708]*3)),('unbounded_clock',lambda q:q['timer_clocks']['end'].update(monotonic_ms=901000))]:
    bad=deepcopy(plan);change(bad)
    try:analyze(rows,bad)
    except (ValueError,AssertionError):pass
    else:raise AssertionError(name)
assert r['timer_evidence'][0]['before']==[100]*3 and r['timer_evidence'][0]['after']==[90]*3
assert r['timer_evidence'][3]['after']==[85]*3
(ROOT/'var/t1414/synthetic-result.json').write_text(json.dumps({'synthetic':True,'checks':10,'gate_slots':r['gate_slots'],'comparison':r['comparison'],'no_actual_native_sample':True},indent=2)+'\n')
print('PASS 10 bounded synthetic checks: real observer/parser; actual W1 converted durations100 vs origin120; A90 B85; gate and closure; unknown/clock/identity/timer failures stop')
