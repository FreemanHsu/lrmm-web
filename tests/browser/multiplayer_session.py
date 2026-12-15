"""Opt-in, operator-driven 1707 browser sessions. Importing does not connect.

Use one Room per run and one seat per authorized account. A seat starts its
own local gateway on existing forwards. Only the player can initiate login,
select a character or issue a command. Evidence stays under ignored var/.
"""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time
from urllib.request import ProxyHandler, build_opener

ROOT = Path(__file__).resolve().parents[2]
LOCAL = build_opener(ProxyHandler({}))

MEASURE = """(() => {
 let last=performance.now(), start=last, times=[],entry=null;
 const stamp=()=>performance.timeOrigin+performance.now();
 const report=data=>window.recordSample({stamp:stamp(),...data});
 function sample(t){
  if(t>last)times.push(t-last);
  last=t;
  const live=window.worldPreview?.live;
  const coordinate=live?.ready?[live.epoch,live.entryGeneration].join('-'):null;
  if(coordinate!==entry){
   entry=coordinate;
   report({ready_edge:!!coordinate,map:window.worldPreview?.liveWorld?.map,epoch:live?.epoch,
    entry:live?.entryGeneration,visible:!document.hidden});
  }
  if(t-start>=10000){
   times.sort((a,b)=>a-b);
   const v=window.worldPreview, c=v?.live;
   report({frames:times.length,p50:times[times.length>>1],p95:times[Math.floor(times.length*.95)],
    max:times.at(-1),elapsed:t-start,dom:document.getElementsByTagName('*').length,
    heap:performance.memory?.usedJSHeapSize,queue:c?.pending?.size,updates:v?.sim?.updates?.length,
    map:v?.liveWorld?.map,epoch:c?.epoch,entry:c?.entryGeneration,ready:!!c?.ready,
    visible:!document.hidden,stream:c?.source?.readyState});
   start=t;times=[];
  }
  requestAnimationFrame(sample);
 }
 requestAnimationFrame(sample);
 for(const type of ['pointerdown','keydown','drop','change'])
  document.addEventListener(type,e=>{
   if(!e.isTrusted||e.repeat||e.isComposing)return;
   const begin=performance.now();
   report({input:type,tag:e.target.tagName});
   if(entry&&!document.hidden){
    const bound=entry;
    requestAnimationFrame(()=>requestAnimationFrame(()=>{
     if(entry===bound&&!document.hidden)report({input_frame_ms:performance.now()-begin,kind_input:type});
    }));
   }
  },true);
})()"""


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def offline(state):
    return (state['mode']=='standalone' and state['phase']=='offline'
            and not any(state[k] for k in ('pending','world','connected','ready'))
            and state['transport']['zone_connections']==0)


def offline_tail(log):
    """Require the last offline phase. Only an unused gateway's empty revival view may follow."""
    lines = subprocess.check_output(['tail','-n','7',str(log)]).splitlines()
    require(bool(lines),'Review empty log')
    last = json.loads(lines[-1])
    if last.get('type')=='phase' and last.get('phase')=='offline' and not last.get('pending'):
        return last
    # Standalone.set_phase publishes hero_revival after phase on first shutdown.
    # Require the complete initial service reset, not an arbitrary earlier logout.
    require(len(lines)==7,'Review previous session')
    prior,*reset,end,view = map(json.loads,lines)
    require(prior.get('type')=='phase' and prior.get('phase')=='offline' and not prior.get('pending')
            and type(prior.get('epoch')) is int and prior['epoch']>=0,'Review earlier exit')
    epoch = prior['epoch']+1
    kinds = ['storage_session','shop_session','pet_revive_service','pet_synthesis_service','phase','hero_revival']
    seq = [*reset,end,view]
    for i,(event,kind) in enumerate(zip(seq,kinds,strict=True),1):
        require(event.get('type')==kind and type(event.get('id')) is int and event['id']==i
                and type(event.get('epoch')) is int and event['epoch']==epoch
                and type(event.get('bridge_ms')) in (float,int) and event['bridge_ms']>=0
                and (i==1 or seq[i-2]['bridge_ms']<=event['bridge_ms']),'Review shutdown sequence')
    fields = {'id','epoch','type','bridge_ms'}
    initial = (
        dict(session_id=None,generation=0,npc_key=None,resource=None,state=None,
             pending=None,quote=None,uncertain=True,closed=True),
        dict(catalog=None,pending=None,uncertain=True),
        dict(service=None,pending=None,uncertain=True,quotes=[],bulk_quote=None),
        dict(service=None,pending=None,result=None,uncertain=True,revision=1,candidate=None),
    )
    for event,expected in zip(reset,initial,strict=True):
        require(set(event)==fields|{'state','result'} and event['result'] is None and
                json.dumps(event['state'],sort_keys=True)==json.dumps(expected,sort_keys=True),
                'Review service reset')
    require(set(end)==fields|{'phase','retry'} and end['phase']=='offline'
            and type(end['retry']) is int and end['retry']==0,'Review offline transition')
    state = view.get('state')
    require(set(view)==fields|{'state'} and isinstance(state,dict) and
            set(state)=={'eligible','death_revision','operation'} and state['eligible'] is False
            and type(state['death_revision']) is int and state['death_revision']==0
            and state['operation'] is None,'Review revival state')
    return end


def listener(port):
    result = subprocess.run(['lsof','-nP','-t',f'-iTCP:{port}','-sTCP:LISTEN'],
                            capture_output=True, text=True, check=False)
    require(result.returncode in (0,1) and not result.stderr, 'Could not check port')
    return set(map(int,result.stdout.split()))


class Room:
    def __init__(self, browser, run):
        require(re.fullmatch('[a-z0-9-]+',run), 'Invalid run label')
        self.out = ROOT/'var'/('multi-'+run)
        self.out.mkdir(mode=0o700,exist_ok=False)
        self.browser = browser
        self.seats = {}

    def paired_audit(self, tag, first, second, *, max_skew_ms):
        """Read both local gateways once. The caller must still check identity,
        visibility, generations and readiness before any player action.
        """
        require(re.fullmatch('[a-z0-9-]+',tag), 'Invalid audit tag')
        require(first!=second and first in self.seats and second in self.seats,
                'Two active seats required')
        require(type(max_skew_ms) is int and max_skew_ms>=0, 'Invalid time window')
        seats = [self.seats[first],self.seats[second]]
        require(all(not (self.out/(s.label+'-'+tag+'.json')).exists() for s in seats),
                'Existing audit')
        # No browser objects are accessed by these threads. Both gateways use
        # the host monotonic clock. Parallel reads alone do not imply simultaneity.
        with ThreadPoolExecutor(max_workers=2) as pool:
            reads = {s.label:pool.submit(s.state) for s in seats}
            states = {k:f.result() for k,f in reads.items()}
        times = [s.get('bridge_ms') for s in states.values()]
        require(all(type(t) in (int,float) and math.isfinite(t) and t>=0 for t in times)
                and abs(times[0]-times[1])<=max_skew_ms, 'Unpaired gateway times')
        for seat in seats:
            seat._save_audit(tag,states[seat.label])
        return states

    def start(self, label, port, config, runtime, *, fresh=False, interrupt_exit=False, interrupt_roster=False,
              interrupt_trade_reply=False, delay_store_listing=False, interrupt_synthesis_reply=False,
              interrupt_walk=False, pause_trade_read=False):
        require(label in ('A','B','C','D','E') and label not in self.seats, 'Seat occupied')
        require(18803<=port<=18899 and not listener(port), 'Port unavailable')
        config, runtime = Path(config).resolve(strict=True), Path(runtime).resolve(strict=True)
        require(config.is_file() and not config.stat().st_mode & 0o077, 'Private config required')
        log = runtime/'standalone-events.ndjson'
        if fresh:
            require(all(p.name=='.gateway.lock' for p in runtime.iterdir()), 'Existing runtime')
        else:
            offline_tail(log)
        seat = Seat(self,label,port)
        env = dict(os.environ,LRMM_HTTP_PORT=str(port),LRMM_CONFIG=str(config),LRMM_RUNTIME=str(runtime))
        require(sum((interrupt_exit, interrupt_roster, interrupt_trade_reply, delay_store_listing,
                     interrupt_synthesis_reply, interrupt_walk, pause_trade_read)) <= 1,
                'Select one interruption only')
        script = ('tests/browser/interrupt_exit.py' if interrupt_exit else
                  'tests/browser/interrupt_walk.py' if interrupt_walk else
                  'tests/browser/interrupt_roster.py' if interrupt_roster else
                  'tests/browser/interrupt_trade_reply.py' if interrupt_trade_reply else
                  'tests/browser/pause_trade_read.py' if pause_trade_read else
                  'tests/browser/interrupt_synthesis_reply.py' if interrupt_synthesis_reply else
                  'tests/browser/delay_store_listing.py' if delay_store_listing else 'gateway/standalone.py')
        with (self.out/(label+'.log')).open('xb') as output:
            seat.process = subprocess.Popen([sys.executable,'-B',script],
                cwd=ROOT,env=env,stdout=output,stderr=subprocess.STDOUT,umask=0o077)
        self.seats[label] = seat
        try:
            for _ in range(100):
                require(seat.process.poll() is None,'Gateway failed to start or lease refused')
                if listener(port)=={seat.process.pid}:
                    break
                time.sleep(.1)
            state = seat.state()
            require(offline(state),'Review gateway state')
            hashes = {}
            for path in (ROOT/'web').iterdir():
                if path.suffix in ('.html','.css','.js'):
                    content = path.read_bytes()
                    require(content==seat.fetch(path.name),'Unexpected web source')
                    hashes[path.name] = sha256(content).hexdigest()
            seat.record('start',epoch=state['epoch'],pid=seat.process.pid,web=hashes,
                        entry_script=script,entry_sha=sha256((ROOT/script).read_bytes()).hexdigest(),
                        gateway={p.name:sha256(p.read_bytes()).hexdigest() for p in (ROOT/'gateway').glob('*.py')},
                        browser=self.browser.version)
            seat.open()
        except BaseException:
            # The initial page cannot initiate login. Never stop another PID.
            if seat.context:
                seat.context.close()
            seat.stop_process()
            del self.seats[label]
            raise
        return seat


class Seat:
    def __init__(self,room,label,port):
        self.room,self.label,self.port = room,label,port
        self.origin = f'http://127.0.0.1:{port}/'
        self.context = None
        self.probes = {}
        self.stream_count = 0

    def observe(self, label, phrase):
        """Check test-only canaries without persisting private text or payloads."""
        require(re.fullmatch('[a-z0-9-]+',label) and label not in self.probes and phrase, 'Invalid probe')
        self.probes[label] = [phrase,self.stream_count,0]

    def check(self, label):
        phrase, start, matches = self.probes[label]
        count = self.stream_count-start
        require(count>0, 'No events in observation window')
        state = self.state()
        page_text = self.page.locator('body').inner_text()
        result = dict(events=count,stream_matches=matches,
                      snapshot=phrase in json.dumps(state,ensure_ascii=False),visible=phrase in page_text)
        self.record('probe',tag=label,**result)
        return result

    def on_stream(self,event):
        if event['eventName']!='message':
            return
        self.stream_count += 1
        data = json.loads(event['data'])
        if data.get('type') in ('party_state','player_trade','chat_state','guild_charter','snapshot'):
            self.record('social',event=data['type'],**self.social_summary(data.get('state') or data))
        if self.probes:
            value = json.dumps(data,ensure_ascii=False)
            for probe in self.probes.values():
                if probe[0] in value:
                    probe[2] += 1

    @staticmethod
    def social_summary(data):
        party, trade, chat = (data.get(k) or {} for k in ('party','player_trade','chat'))
        raw = chat.get('contacts')
        contacts = raw if isinstance(raw, dict) else {}
        # An early entry snapshot can precede the complete F6 list. Do not
        # turn a missing list or a party-only event into a loss of friends.
        if 'contacts' not in chat:
            view = 'absent'
        elif raw is None:
            view = 'unavailable'
        elif type(contacts.get('known')) is bool and type(contacts.get('friends')) is list:
            view = 'complete' if contacts['known'] else 'waiting'
        else:
            view = 'invalid'
        known = view == 'complete'
        return dict(epoch=data.get('epoch'),party_size=len(party.get('members',[])),
                    charter=(data.get('charter') or {}).get('status'),
                    party_invite=bool(party.get('invitation')),party_op=(party.get('operation') or {}).get('status'),
                    trade=trade.get('status'),trade_revision=trade.get('revision'),
                    offers=any(offer and (offer.get('items') or offer.get('gold'))
                               for offer in (trade.get('mine'),trade.get('theirs'))),
                    friends_view=view, friends_known=known, friends=len(contacts['friends']) if known else None,
                    blocked=len(contacts.get('blocked',[])),
                    party_messages=sum(m.get('channel')=='party' for m in chat.get('messages',[])))

    def record(self,kind,**values):
        with (self.room.out/'timeline.ndjson').open('a') as out:
            print(json.dumps(dict(at=time.time(),mono=time.monotonic(),seat=self.label,
                                  kind=kind,**values)),file=out)

    def fetch(self,path):
        with LOCAL.open(self.origin+path,timeout=6) as response:
            return response.read()

    def state(self):
        require(self.process.poll() is None and listener(self.port)=={self.process.pid},'Gateway changed')
        return json.loads(self.fetch('api/state'))

    @staticmethod
    def measured_path(origin, method, url):
        if method != 'POST' or not url.startswith(origin + 'api/'):
            return None
        path = url[len(origin):].split('?', 1)[0]
        # This one fixed read route has an underscore. Keep arbitrary
        # identifiers, query values and request bodies out of the timeline.
        if path == 'api/storage/pet_detail' or re.fullmatch(r'api/[a-z0-9/-]+', path):
            return path
        return None

    def open(self):
        self.context = self.room.browser.new_context(viewport={'width':1440,'height':900},service_workers='block')
        self.context.route('**/*',lambda r:r.continue_() if r.request.url.startswith(self.origin) else r.abort())
        self.context.route_web_socket('**/*',lambda ws:ws.close())
        self.page = page = self.context.new_page()
        network = self.context.new_cdp_session(page)
        network.on('Network.eventSourceMessageReceived',self.on_stream)
        network.send('Network.enable')
        page.set_default_timeout(4000)
        page.on('pageerror',lambda e:self.record('pageerror',name=e.name))
        page.expose_function('recordSample',lambda data:self.record('sample',**data))
        page.add_init_script(MEASURE)
        def track(req,kind,**fields):
            path = self.measured_path(self.origin, req.method, req.url)
            if path:
                self.record(kind,path=path,**fields)
        page.on('request',lambda r:track(r,'request'))
        page.on('requestfailed',lambda r:track(r,'requestfailed'))
        page.on('response',lambda r:track(r.request,'response',status=r.status))
        page.on('requestfinished',lambda r:track(r,'timing',stamp=r.timing['startTime'],ms=r.timing['responseEnd']))
        page.goto(self.origin,wait_until='domcontentloaded',timeout=45000)
        page.locator('#character-login').wait_for(state='visible',timeout=20000)

    def audit(self,tag):
        require(re.fullmatch('[a-z0-9-]+',tag),'Invalid audit tag')
        self._save_audit(tag,self.state())

    def _save_audit(self,tag,s):
        w = s.get('world') or {}
        # Never persist config, chat, raw packets or the account roster.
        data = {k:s.get(k) for k in ('epoch','entry_generation','last_event_id','bridge_ms',
            'phase','pending','packet_counts','latest','growth_operation','storage_operation',
            'skill_allocation_operation','equipment_operation','pet_operation','quest_action',
            'creation_operation','inventory_operation','shop_operation')}
        data['social'] = self.social_summary(s)
        data['starter'] = [dict(status=r.get('status'),stages=list((r.get('postcondition') or {}).keys()))
                           for r in (s.get('starter_reward') or {}).get('operations',[])]
        data['world'] = {k:w.get(k) for k in ('map','player','inventory','pets','pets_snapshot_complete','skill_points',
            'skills','quests','combat','drops','pickup_pending','entities','inventory_operation',
            'synthesis_techniques','synthesis_techniques_complete')}
        data['operations'] = {key:val.get('status') for key,val in s.items()
                              if key.endswith('_operation') and isinstance(val,dict)}
        with (self.room.out/(self.label+'-'+tag+'.json')).open('x') as out:
            json.dump(data,out)
        self.record('audit',tag=tag,epoch=s['epoch'],entry=s['entry_generation'],map=w.get('map'),
                    phase=s['phase'],pending=bool(s['pending']),connections=s['transport']['zone_connections'])

    def stop_process(self):
        if self.process.poll() is None:
            self.process.send_signal(signal.SIGINT)
            self.process.wait(timeout=15)

    def release(self):
        state = self.state()
        require(offline(state),'Review pending actions and log out in the page first')
        self.context.close()
        self.stop_process()
        self.record('released',epoch=state['epoch'])
        del self.room.seats[self.label]
