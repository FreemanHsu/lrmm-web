"""Finite synchronous rejection error check; no sockets or real credentials."""
from pathlib import Path
import asyncio,hashlib,json,sys,types
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=ROOT/'var/t1353'
sys.path.insert(0,str(ROOT/'gateway'))
p=ROOT/'gateway/native_capture.py';b=p.read_bytes();m=types.ModuleType('capture_rejection_review');exec(compile(b,str(p),'exec'),m.__dict__)
class Journal:
 def __init__(self):self.events=[]
 def emit(self,e):self.events.append(e)
class Writer:
 def __init__(self):self.waited=False
 def get_extra_info(self,k):return ('not-allowed',1)
 def close(self):raise OSError('SYNTHETIC_ONLY_PRIVATE_ERROR')
 async def wait_closed(self):self.waited=True
async def run():
 journal=Journal();writer=Writer();capture=m.PassiveCapture(journal,{})
 r={'source_sha256':hashlib.sha256(b).hexdigest(),'case':'reject non-allowed peer; writer.close raises synthetic error','exception_escaped':False}
 try:capture.accepted(None,writer,22005)
 except Exception as e:r.update(exception_escaped=True,exception_type=type(e).__name__,synthetic_message_escaped=str(e)=='SYNTHETIC_ONLY_PRIVATE_ERROR')
 await asyncio.gather(*list(capture.rejected_tasks),return_exceptions=True)
 r['wait_closed_attempted']=writer.waited
 r['journal_secret_absent']='SYNTHETIC_ONLY_PRIVATE_ERROR' not in json.dumps(journal.events)
 return r
label=sys.argv[1] if len(sys.argv)>1 else '02'
r=asyncio.run(run());(OUT/f'final-reject-{label}.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
