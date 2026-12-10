"""T1351 small fake-stream cross check; no sockets/real credentials/game IO."""
import asyncio, hashlib, json, struct, sys
from pathlib import Path
sys.dont_write_bytecode = True
ROOT=Path('/Users/jun/Repos/lrmm-web'); OUT=ROOT/'var/t1351'
sys.path.insert(0,str(ROOT/'gateway'))
from native_passive_relay import relay_streams
from native_vitals_observer import NativeVitalsObserver
from protocol import frame
FILES=['gateway/native_passive_relay.py','gateway/native_vitals_observer.py','gateway/protocol.py']
sha=lambda p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest()
before={p:sha(p) for p in FILES}
SECRET=b'SYNTHETIC-ONLY-AUTH-NOT-A-REAL-TICKET'
challenge=frame(b'\x65',17,93)
firstbc=frame(struct.pack('<BB14HB',0xbc,1,*range(14),0),17,93)
tx=frame(SECRET,17,93)
class Reader:
 def __init__(self,*chunks):
  self.q=asyncio.Queue();self.started=asyncio.Event()
  for chunk in chunks:self.q.put_nowait(chunk)
 async def read(self,n):
  self.started.set();return await self.q.get()
class Writer:
 def __init__(self,on_write=None,drain_hook=None):
  self.data=[];self.on_write=on_write;self.drain_hook=drain_hook;self.closed=False;self.waited=False
 def write(self,data):
  self.data.append(data)
  if self.on_write:self.on_write(data)
 async def drain(self):
  if self.drain_hook:await self.drain_hook()
 def can_write_eof(self):return True
 def write_eof(self):pass
 def close(self):self.closed=True
 async def wait_closed(self):self.waited=True
async def run_race():
 cr=Reader();sr=Reader(challenge,firstbc,b'');tx_drained=asyncio.Event();events=[];o=NativeVitalsObserver()
 def delivered(data):
  if data==challenge:
   cr.q.put_nowait(tx);cr.q.put_nowait(b'')
 async def rx_drain():await tx_drained.wait()
 async def tx_drain():tx_drained.set()
 cw=Writer(delivered,rx_drain);sw=Writer(drain_hook=tx_drain)
 result=await relay_streams(cr,cw,sr,sw,observer=o,emit=events.append,clock=lambda:asyncio.get_running_loop().time()*1000,grace_seconds=.05,close_seconds=.05)
 assert cw.data==[challenge,firstbc] and sw.data==[tx]
 assert result['normal_transport_close'] is True
 assert result['observation']['summary']['reason']=='tx_before_anchor'
 assert result['observation']['summary']['body_records']==0
 assert [e['type'] for e in events].count('incomplete')==1
 return {'case':'RX65 written before native response; RX drain resumes after TX drain','forwarded_exactly':True,'normal_transport_close':True,'actual_summary':result['observation']['summary'],'expected_capture':'early anchor plus one firstBC; missing','blocking_for_capture':True}
async def run_emit_failure():
 cr=Reader();sr=Reader(challenge,firstbc,b'');o=NativeVitalsObserver()
 def delivered(data):
  if data==challenge:cr.q.put_nowait(tx);cr.q.put_nowait(b'')
 def fail(event):raise RuntimeError(SECRET.decode())
 cw=Writer(delivered);sw=Writer()
 r=await relay_streams(cr,cw,sr,sw,observer=o,emit=fail,clock=lambda:0,grace_seconds=.05,close_seconds=.05)
 assert cw.data==[challenge,firstbc] and sw.data==[tx]
 assert r['normal_transport_close'] is True and r['observation']['failure']=='emit_error'
 assert all(w.closed and w.waited for w in (cw,sw))
 assert SECRET.decode() not in json.dumps(r) and tx.hex() not in json.dumps(r)
 return {'case':'emit raises synthetic secret-bearing error','forwarded_exactly':True,'normal_transport_close':True,'recording_failure':r['observation']['failure'],'both_closed':True,'secret_absent':True}
async def run_cancel():
 cr=Reader();sr=Reader();cw=Writer();sw=Writer();events=[]
 t=asyncio.create_task(relay_streams(cr,cw,sr,sw,observer=NativeVitalsObserver(),emit=events.append,clock=lambda:0,grace_seconds=.05,close_seconds=.05))
 await cr.started.wait();await sr.started.wait();t.cancel()
 try:await t
 except asyncio.CancelledError:pass
 else:raise AssertionError('cancellation swallowed')
 closed=next(e for e in events if e['type']=='relay_closed')
 assert not closed['normal_transport_close'] and closed['forced_cancel']
 assert all(w.closed and w.waited for w in (cw,sw))
 return {'case':'external cancellation with cooperative readers','cancel_propagated':True,'forced_cancel':True,'normal_transport_close':False,'both_closed':True}
async def main():
 cases=[await run_race(),await run_emit_failure(),await run_cancel()]
 assert not [t for t in asyncio.all_tasks() if t is not asyncio.current_task()]
 return cases
cases=asyncio.run(main());after={p:sha(p) for p in FILES};assert before==after
result={'scope':'read-only finite fake streams, real two modules','cases':cases,'source_before':before,'source_after':after,'original_failure_preserved':True,'no_tasks_left':True}
(OUT/'probe-01.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'cases':len(cases),'blocking_capture_race':True,'secret_absent':True,'no_tasks_left':True}))
