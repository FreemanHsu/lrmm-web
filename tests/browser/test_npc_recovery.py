"""Opt-in REAL SERVER: cut own socket on a real A7 before accepting it.

Only reviewed resource281 choice1. No option selection or economic action.
Requires master lease, HTTP session offline, and character already beside281.
"""
import asyncio,copy,hashlib,json,subprocess,sys,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'gateway'))
from standalone import StandaloneBridge
OUT=ROOT/'var/npc-recovery';OUT.mkdir(parents=True,exist_ok=True)
def stable(inv):return {k:{s:{f:v for f,v in i.items() if f!='duration'} for s,i in rows.items()} for k,rows in inv.items()}
class Probe(StandaloneBridge):
 def __init__(self):super().__init__();self.log=OUT/'events.ndjson';self.armed=False;self.cut=None;self.a6_sends=0
 def trace(self,direction,role,opcode,size):
  if (direction,role,opcode)==('send','zone',0xa6):self.a6_sends+=1
  super().trace(direction,role,opcode,size)
 async def on_packet(self,body,received):
  if self.armed and body[:1]==b'\xa7':
   self.armed=False;self.cut={'packet':body.hex(),'epoch':self.epoch,'pending':copy.deepcopy(self.dialog_session.pending)}
   self.client.zone.writer.transport.abort()
   raise ConnectionResetError('Controlled disconnect on real NPC reply before application acceptance')
  await super().on_packet(body,received)
async def wait(predicate):
 async def loop():
  while not predicate():await asyncio.sleep(.05)
 await asyncio.wait_for(loop(),40)
async def main():
 state=json.load(urllib.request.urlopen('http://127.0.0.1:18800/api/state',timeout=5));assert state['phase']=='offline' and not state['connected']
 b=Probe();report={'actual_server':True,'real_browser':False,'status':'running','steps':[],
  'commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
  'source_sha256':{n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in ['gateway/standalone.py','gateway/dialogs.py','gateway/npc.py',str(Path(__file__).relative_to(ROOT))]}}
 def record(label):
  w=b.world;report['steps'].append({'step':label,'epoch':b.epoch,'phase':b.phase,'map':w['map'] if w else None,'cell':w['player']['cell'] if w else None,'inventory':copy.deepcopy(w['inventory']) if w else None,'npc_session':b.dialog_session.view()})
 try:
  await b.login();await wait(lambda:b.ready and any(e['kind']==5 and e['resource']==281 for e in b.world['entities'].values()))
  record('before');initial=stable(b.world['inventory']);npc=next(e for e in b.world['entities'].values() if e['kind']==5 and e['resource']==281)
  assert b.world['map']=='111' and max(abs(b.latest[0]['target'][i]-npc['cell'][i]) for i in (0,1))<=16
  epoch=b.epoch;b.armed=True;obj=dict(epoch=epoch,request_id='npc-read-boundary',npc_key=npc['key'],expected_resource=281)
  await b.api_post('/api/npc/open',obj)
  await wait(lambda:b.cut is not None and b.ready and b.epoch>epoch)
  assert b.cut['pending']['status']=='pending';assert b.dialog_session.dialog is None and b.dialog_session.pending is None
  assert b.a6_sends==1 and stable(b.world['inventory'])==initial
  record('recovered_without_replay');report['cut']=b.cut
  try:await b.api_post('/api/npc/open',obj)
  except ValueError:report['old_epoch_rejected']=True
  else:raise AssertionError('Old NPC intent accepted')
  await b.logout();await b.login();await wait(lambda:b.ready)
  assert stable(b.world['inventory'])==initial and b.a6_sends==1
  record('relogged');report.update(status='passed',a6_sends=b.a6_sends,inventory_unchanged=True,
    limits=['real A7 observed before application acceptance; not every network boundary','resource281 read-only opening only'])
 except Exception as e:
  report.update(status='failed',error=type(e).__name__+': '+str(e),cut=b.cut);record('failure_observed_state');raise
 finally:
  await b.logout();record('normal_logout');report['ended_offline']=b.phase=='offline'
  for task in list(b.tasks):task.cancel()
  await asyncio.gather(*list(b.tasks),return_exceptions=True)
  (OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:report.get(k) for k in ['status','a6_sends','inventory_unchanged','ended_offline']}))
if __name__=='__main__':asyncio.run(main())
