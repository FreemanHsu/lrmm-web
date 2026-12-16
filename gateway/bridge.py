"""Local HTTP/SSE preview + private-VM TCP proxy. No login secrets are logged.
Original client authenticates; only validated 0x72 movement can be injected.
"""
import asyncio,json,time,secrets,mimetypes,contextlib,struct
from pathlib import Path
from urllib.parse import urlsplit,unquote
from protocol import Framer,crypt,frame,infer_movement,movement,decode_update
from settings import ROOT,WEB,RUNTIME,HTTP_PORT
PORTS={22005:34005,21286:33286,20167:33167,20168:33168}
now=lambda:time.monotonic_ns()/1e6

class AttackTargetRejected(ValueError):
 """The dispatcher rejected this member before entering the socket writer."""
 def __init__(self,message,obj):
  super().__init__(message)
  self.reply=dict(error=message,reason='attack_target_changed',sent=False,
                  epoch=obj['epoch'],target=obj['target'],actor=obj.get('actor',3),
                  generation=obj.get('generation'),**obj['expected_target'])

class Bridge:
 def __init__(self):
  RUNTIME.mkdir(parents=True,exist_ok=True)
  self.token=secrets.token_urlsafe(24);self.active=None;self.expected=None;self.events=[];self.listeners=set();self.serial=0
  self.latest={};self.pending=None;self.metrics=[];self.delay_ms=0;self.tasks=set();self.map='057'
  self.log=RUNTIME/'live-events.ndjson'
 def emit(self,kind,**data):
  self.serial+=1;e={'id':self.serial,'type':kind,'bridge_ms':now(),**data};self.events.append(e);self.events=self.events[-2000:]
  # Private social state stays in the bounded live stream, never permanent diagnostics.
  if kind not in ('chat_state','party_state','player_trade','guild_charter','guild_state'):
   logged=e
   if kind=='snapshot' and isinstance(e.get('state'),dict):
    logged={**e,'state':{k:v for k,v in e['state'].items() if k not in ('chat','party','player_trade','charter','guild_members','guild_view')}}
   with self.log.open('a')as f:f.write(json.dumps(logged,separators=(',',':'))+'\n')
  for q in list(self.listeners):
   if q.full():
    # End a lagging stream so EventSource reconnects and fetches a fresh snapshot.
    # Merely dropping the subscription leaves a live, permanently stale page.
    self.listeners.discard(q)
    while not q.empty():q.get_nowait()
    q.put_nowait(None)
   else:q.put_nowait(e)
  return e
 def state(self):return {'ready':self.active is not None and self.active.mix is not None and len(self.latest)==4,'connected':self.active is not None,'latest':list(self.latest.values()),'bridge_ms':now(),'map':self.map,'delay_ms':self.delay_ms,'pending':self.pending,'metrics':self.metrics[-40:],'last_event_id':self.serial}
 def task(self,coro):
  t=asyncio.create_task(coro);self.tasks.add(t);t.add_done_callback(self.tasks.discard);return t
 async def update(self,u):
  received=now();p=self.pending
  u['budget']=u['budget'] or (self.latest.get(0) or {}).get('budget',5)
  u.update(received_ms=received,delay_ms=self.delay_ms)
  if p and u['target']==p['targets'][u['slot']]:
   u['request_id']=p['id'];u['rtt_ms']=received-p['sent_ms']
   if u['slot']==0:
    self.metrics.append({'request_id':p['id'],'rtt_ms':u['rtt_ms'],'target':u['target'],'server_tick':u['deadline'],'received_ms':received,'source':p['source']});self.metrics=self.metrics[-200:]
   p['received'].append(u['slot'])
   if set(p['received'])==set(range(len(p['targets']))):self.pending=None
  self.latest[u['slot']]=u
  self.emit('wire_update',**u)
  async def deliver():
   # Only the browser subscription is delayed; original client remains unmodified.
   await asyncio.sleep(u['delay_ms']/1000)
   self.emit('update',**u,delivered_ms=now())
  self.task(deliver())
 async def send_move(self,targets,source='preview'):
  if not self.state()['ready']:raise ValueError('Authenticate and train with one original-client move first')
  if self.pending and now()-self.pending['sent_ms']<3000:raise ValueError('Previous movement response is pending')
  payload=movement(targets)
  if len(targets)!=4:raise ValueError('This captured session requires three active pets')
  # Test bridge only targets the loaded map's unmodified collision data.
  import base64
  d=json.loads((WEB/'world.json').read_text());flags=base64.b64decode(d['flags_b64'])
  if any(flags[x*d['height']+y]&1 for x,y in targets):raise ValueError('Blocked target')
  await self.active.send_payload(payload)
  self.request(targets,source)
  return {'request_id':self.pending['id']}
 def request(self,targets,source):
  e=self.emit('request',targets=targets,source=source)
  self.pending={'id':e['id'],'targets':targets,'source':source,'sent_ms':e['bridge_ms'],'received':[]}
 async def api_post(self,path,obj):
  if path=='/api/arm':self.expected=movement(obj['targets']);return {'armed':True}
  if path=='/api/move':return await self.send_move(obj['targets'])
  if path=='/api/delay':
   delay=obj['ms']
   if type(delay)is not int or not 0<=delay<=2000:raise ValueError('Delay must be 0..2000 ms')
   self.delay_ms=delay;self.emit('delay',ms=delay);return {'delay_ms':delay}
  raise ValueError('Unknown operation')
 async def proxy(self,reader,writer,port):
  if writer.get_extra_info('peername')[0]!='192.168.134.128':writer.close();return
  upstream=None;tasks=[];session=None
  try:
   ur,upstream=await asyncio.open_connection('127.0.0.1',PORTS[port]);session=Session(self,upstream,port)
   if port in (20167,20168):
    self.active=session;self.latest={};self.pending=None;self.emit('connection',port=port,status='connected')
   async def pump(r,w,outgoing):
    parser=Framer()
    while data:=await r.read(65536):
     if port not in (20167,20168):w.write(data);await w.drain();continue
     for raw in parser.feed(data):
      if outgoing:await session.native(raw)
      else:
       w.write(raw);await w.drain()
       if session.mix is not None:
        body=crypt(raw[3:],raw[2],session.mix);u=decode_update(body)
        if u:await self.update(u)
   tasks=[asyncio.create_task(pump(reader,upstream,True)),asyncio.create_task(pump(ur,writer,False))]
   await asyncio.wait(tasks,return_when=asyncio.FIRST_COMPLETED)
   for t in tasks:
    if t.done() and t.exception():raise t.exception()
  except (OSError,ValueError,asyncio.IncompleteReadError)as e:self.emit('connection_error',error=type(e).__name__)
  finally:
   for t in tasks:t.cancel()
   await asyncio.gather(*tasks,return_exceptions=True)
   if session is self.active:self.active=None;self.latest={};self.pending=None;self.emit('connection',port=port,status='closed')
   writer.close()
   if upstream:upstream.close()
 async def http(self,reader,writer):
  q=None;disconnect_task=None
  try:
   head=await asyncio.wait_for(reader.readuntil(b'\r\n\r\n'),5)
   lines=head.decode('latin1').split('\r\n');method,path,_=lines[0].split();headers={k.lower():v.strip()for k,v in (l.split(':',1) for l in lines[1:]if ':'in l)}
   if headers.get('host') not in [f'127.0.0.1:{HTTP_PORT}',f'localhost:{HTTP_PORT}']:raise ValueError('Invalid Host')
   path=urlsplit(path).path
   async def reply(code,data,kind='application/json'):
    if not isinstance(data,bytes):data=json.dumps(data).encode()
    writer.write(f'HTTP/1.1 {code}\r\nContent-Type: {kind}\r\nContent-Length: {len(data)}\r\nCache-Control: no-store\r\nX-Content-Type-Options: nosniff\r\nConnection: close\r\n\r\n'.encode()+data);await writer.drain()
   if method=='GET' and path=='/api/config':await reply('200 OK',{'token':self.token,**self.state()})
   elif method=='GET' and path=='/api/state':await reply('200 OK',self.state())
   elif method=='GET' and path=='/api/events':
    q=asyncio.Queue(maxsize=512);self.listeners.add(q)
    async def watch_disconnect():
     # Waiting only for a heartbeat write can retain an abandoned stream for
     # several TCP write cycles. GET has no body: EOF ends this subscription.
     try:await reader.read(1)
     except OSError:pass
     self.listeners.discard(q)
     while not q.empty():q.get_nowait()
     q.put_nowait(None)
    disconnect_task=self.task(watch_disconnect())
    writer.write(b'HTTP/1.1 200 OK\r\nContent-Type: text/event-stream\r\nCache-Control: no-store\r\nConnection: keep-alive\r\n\r\n');await writer.drain()
    while True:
     try:
      e=await asyncio.wait_for(q.get(),10)
      if e is None:break
      writer.write(('id: '+str(e['id'])+'\ndata: '+json.dumps(e)+'\n\n').encode())
     except asyncio.TimeoutError:writer.write(b': keepalive\n\n')
     await asyncio.wait_for(writer.drain(),10)
   elif method=='POST' and path.startswith('/api/'):
    if headers.get('x-bridge-token')!=self.token:await reply('403 Forbidden',{'error':'Invalid local token'});return
    origin=headers.get('origin')
    if origin and origin not in [f'http://127.0.0.1:{HTTP_PORT}',f'http://localhost:{HTTP_PORT}']:await reply('403 Forbidden',{'error':'Invalid Origin'});return
    n=int(headers.get('content-length','0'))
    if path in ('/api/pets/revive/all','/api/quests/action','/api/quests/npc300-guidance'):
     # Full revive sources and quest log, inventory and roster preimages can exceed 4 KiB.
     if n>65536:await reply('413 Payload Too Large',{'error':'Request body exceeds 65536 bytes'});return
     if n<=0:raise ValueError('Invalid request size')
    elif not 0<n<4096:raise ValueError('Invalid request size')
    obj=json.loads(await reader.readexactly(n))
    try:
     result=await self.api_post(path,obj)
     await reply('200 OK',result)
    except AttackTargetRejected as e:await reply('409 Conflict',e.reply)
    except (ValueError,KeyError,TypeError)as e:await reply('409 Conflict',{'error':str(e)})
   elif method=='GET' and not path.startswith('/api/'):
    file=(WEB/unquote(path.lstrip('/') or 'index.html')).resolve();allowed=WEB.resolve()
    if not file.is_relative_to(allowed) or not file.is_file():await reply('404 Not Found',{'error':'Not found'})
    else:await reply('200 OK',file.read_bytes(),mimetypes.guess_type(file.name)[0]or'application/octet-stream')
   else:await reply('404 Not Found',{'error':'Not found'})
  except (ValueError,OSError,asyncio.IncompleteReadError,asyncio.LimitOverrunError,asyncio.TimeoutError):pass
  finally:
   if disconnect_task:
    disconnect_task.cancel();await asyncio.gather(disconnect_task,return_exceptions=True)
   if q:self.listeners.discard(q)
   writer.close()
class Session:
 def __init__(self,bridge,writer,port):self.bridge=bridge;self.writer=writer;self.port=port;self.mix=None;self.envelope=None;self.chain=None;self.injected=False;self.lock=asyncio.Lock()
 async def native(self,raw):
  async with self.lock:
   body=None
   if self.mix is None and self.bridge.expected:
    inferred=infer_movement(raw,self.bridge.expected)
    if inferred:self.mix,body=inferred;self.bridge.emit('codec_ready',payload_bytes=len(body),port=self.port)
   elif self.mix is not None:body=crypt(raw[3:],raw[2],self.mix)
   if body is not None and len(body)>=10:
    self.envelope=body[:9]
    if self.injected:
     b=bytearray(body);b[1],b[2]=self.chain[3],self.chain[0];body=bytes(b);raw=frame(body,raw[2],self.mix)
    self.chain=body[:4]
    if body[9]==0x72 and len(body)==18:
     self.bridge.request([list(body[i:i+2])for i in range(10,18,2)],'original')
   self.writer.write(raw);await self.writer.drain()
 async def send_payload(self,payload):
  async with self.lock:
   b=bytearray(self.envelope);b[0]=secrets.randbelow(256);b[3]=secrets.randbelow(256);b[1],b[2]=self.chain[3],self.chain[0]
   self.chain=bytes(b[:4]);self.injected=True
   self.writer.write(frame(bytes(b)+payload,secrets.randbelow(255)+1,self.mix));await self.writer.drain()
async def main():
 bridge=Bridge();servers=[]
 for port in PORTS:servers.append(await asyncio.start_server(lambda r,w,p=port:bridge.proxy(r,w,p),'192.168.134.1',port))
 servers.append(await asyncio.start_server(bridge.http,'127.0.0.1',HTTP_PORT,limit=8192))
 print(f'Private native relay ready; preview http://127.0.0.1:{HTTP_PORT}',flush=True)
 try:await asyncio.Event().wait()
 finally:
  for s in servers:s.close();await s.wait_closed()
  for t in list(bridge.tasks):t.cancel()
if __name__=='__main__':
 import argparse
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--observe-vitals',metavar='NEW_JOURNAL',help='Passive private-VM capture only; no HTTP or injection')
 args=parser.parse_args()
 if args.observe_vitals is not None and not args.observe_vitals.strip():parser.error('Passive capture requires a new journal path')
 try:
  if args.observe_vitals is not None:
   from native_capture import run_capture
   asyncio.run(run_capture(args.observe_vitals,PORTS))
  else:asyncio.run(main())
 except KeyboardInterrupt:pass
