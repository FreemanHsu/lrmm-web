"""No-socket reproduction of current asyncio.Server client-aware wait_closed."""
import asyncio, hashlib, inspect, json, sys, types
from pathlib import Path
from unittest.mock import patch
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=ROOT/'var/t1353'
sys.path.insert(0,str(ROOT/'gateway'))
FILES=['gateway/native_capture.py','gateway/bridge.py','gateway/native_passive_relay.py','gateway/native_vitals_observer.py','docs/tasks/T1350-native-passive-root-integration.md']
sources={name:(ROOT/name).read_bytes() for name in FILES}
sha=lambda b:hashlib.sha256(b).hexdigest()
m=types.ModuleType('capture_review_frozen');exec(compile(sources[FILES[0]],FILES[0],'exec'),m.__dict__)
class Journal:
 def __init__(self):self.events=[];self.listening=asyncio.Event();self.finished=False
 def emit(self,e):
  self.events.append(e)
  if e['type']=='capture_listening':self.listening.set()
 def finish(self,e):self.finished=True;self.events.append(e)
class Reader:
 def __init__(self):self.entered=asyncio.Event();self.cancelled=False
 async def read(self,n):
  self.entered.set()
  try:await asyncio.Event().wait()
  except asyncio.CancelledError:self.cancelled=True;raise
class Writer:
 def __init__(self,closed):self.done=closed;self.closed=False
 def get_extra_info(self,key):return (m.VM_PEER,9999)
 def close(self):self.closed=True
 async def wait_closed(self):self.done.set()
 def write(self,data):pass
 async def drain(self):pass
 def can_write_eof(self):return False
class Server:
 def __init__(self,clients_closed):self.clients_closed=clients_closed;self.waiting=asyncio.Event();self.closed=False
 def close(self):self.closed=True
 async def wait_closed(self):
  self.waiting.set();await self.clients_closed.wait()
async def case():
 closed=asyncio.Event();cr=Reader();sr=Reader();cw=Writer(closed);sw=Writer(asyncio.Event());journal=Journal()
 cap=m.PassiveCapture(journal,{22005:34005})
 server=Server(closed)
 async def start(cb,host,port):
  assert host==m.VM_HOST and port==22005
  cb(cr,cw);return server
 async def connect(host,port):
  assert (host,port)==('127.0.0.1',34005)
  return sr,sw
 with patch.object(m.asyncio,'start_server',start),patch.object(m.asyncio,'open_connection',connect),patch('builtins.print'):
  task=asyncio.create_task(cap.serve())
  await journal.listening.wait();await cr.entered.wait();await sr.entered.wait()
  task.cancel()
  # Either correct cleanup closes client before wait_closed, or the old order
  # reaches server.wait_closed with the active readers untouched.
  await server.waiting.wait()
  blocked=not closed.is_set() and not cr.cancelled and not sr.cancelled
  if blocked:closed.set() # test-only release so even the faulty probe terminates
  try:await task
  except asyncio.CancelledError:pass
  assert cw.closed and sw.closed and journal.finished
  assert not [t for t in asyncio.all_tasks() if t is not asyncio.current_task()]
 return {'client_aware_server_wait_exposes_deadlock':blocked,'client_reads_not_cancelled_when_wait_started':blocked,'test_only_release_used':blocked,'both_writers_finally_closed':True,'final_journal_written':journal.finished,'no_tasks_left':True}
result={'synthetic_streams_only':True,'python':sys.version.split()[0],
 'stdlib_wait_closed':inspect.getsource(asyncio.base_events.Server.wait_closed),
 'case':asyncio.run(case()),'source_sha256':{p:sha(b) for p,b in sources.items()}}
label=sys.argv[1] if len(sys.argv)>1 else '01'
(OUT/f'final-probe-{label}.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result['case']))
