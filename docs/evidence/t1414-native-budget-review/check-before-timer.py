"""Synthetic bounded analyzer checks; real observer/parser, no streams/sockets."""
import json,struct
from copy import deepcopy
from pathlib import Path
from analyze import analyze,ROOT
from native_vitals_observer import NativeVitalsObserver
from protocol import frame

def pet(slot,resource):
    r=bytearray(120);r[:4]=struct.pack('<BBH',0,slot,resource);r[4:8]=b'Pet\0';r[35:37]=struct.pack('<H',200)
    stats=[0]*14;stats[10:]=[100,500,100,500];r[62:90]=struct.pack('<14H',*stats)
    return b'\x67'+r
records=[pet(i,r)for i,r in enumerate((543,2035,2034))]
rows=[dict(type='capture_listening',at_ms=0,ports=[22005,21286,20167,20168])]
for cid,start in ((1,1),(2,100)):
    fields=dict(connection_id=cid,port=20167);rows.append(dict(type='connection_opening',at_ms=start,**fields));o=NativeVitalsObserver();now=start
    bodies=[b'\x65']
    for slot,b in enumerate(records):
        stats=[0]*14;stats[10:]=[100,500,100,500]
        bodies.extend([struct.pack('<BB14HB',0xbc,slot,*stats,0),b])
    if cid==1:bodies.append(struct.pack('<BBBH',0xbd,1,11,520))
    for b in bodies:
        now+=1;rows.extend(dict(e,**fields)for e in o.feed('rx',frame(b,17,93),now))
    for d in ('rx','tx'):rows.extend(dict(e,**fields)for e in o.finish(d,now+1))
    dirs={d:dict(eof=True,stop='eof')for d in ('rx','tx')};writers={w:dict(close='ok',wait_closed='ok')for w in ('client','server')}
    rows.append(dict(type='relay_closed',at_ms=now+2,termination='both_eof',normal_transport_close=True,forced_cancel=False,directions=dirs,writers=writers,observation=dict(stopped=False,failure=None,summary=o.summary()),**fields))
rows.append(dict(type='capture_stopped',connections=2,connections_completed=2,journal_failure=None,observation_failures=0,connection_errors=0,connections_cancelled=0,listener_close_failures=0,listener_wait_failures=0))
plan=dict(a=1,b=2,a_exit_at_ms=10,w1_records={str(i):b[1:].hex()for i,b in enumerate(records)})
pocket_plan=deepcopy(plan)
for k,v in pocket_plan['w1_records'].items():
    b=bytearray.fromhex(v);b[0]=1;b[1]=int(k)+5;pocket_plan['w1_records'][k]=b.hex()
assert analyze(rows,pocket_plan)['gate_slots']==[1]  # Confirmed source mapping, no forged67.
r=analyze(rows,plan);assert r['gate_slots']==[1];assert r['comparison'][1]['a_last']['stats'][11]==520
assert r['comparison'][1]['b_first_bc']['stats'][11]==500;assert not r['comparison'][1]['b_first_bc']['identity_known_at_event']
for name,mutate in [('grace_timeout',lambda x:x[-2].update(termination='grace_timeout')),('missing_identity',lambda x:x.__setitem__(slice(None),[e for e in x if not(e.get('type')=='identity'and e.get('connection_id')==2)])),('opaque_payload',lambda x:x[0].update(data='secret')),('unknown_event',lambda x:x[0].update(type='unknown'))]:
    b=deepcopy(rows);mutate(b)
    try:analyze(b,plan)
    except ValueError:pass
    else:raise AssertionError(name)
q=deepcopy(plan);q['a_exit_at_ms']=7;assert analyze(rows,q)['status']=='no_discriminating_natural_sample'
(ROOT/'var/t1414/synthetic-result.json').write_text(json.dumps({'synthetic':True,'checks':7,'gate_slots':r['gate_slots'],'comparison':r['comparison'],'no_actual_native_sample':True},indent=2)+'\n')
print('PASS 7 bounded synthetic checks: real observer/parser, gate and early BC, missing identity/abnormal close/opaque payload/unknown event/no gate')
