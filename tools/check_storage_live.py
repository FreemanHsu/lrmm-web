"""T471 root-only normal Chrome warehouse roundtrip; import/help/digest are offline.

One login/slot2, bounded ordinary map clicks, optional FIRST 1000 GP purchase,
one ordinary 5904 deposit and its withdrawal. Unknown never authorizes retry.
No gateway startup, process control, SQL, credential files or raw auth capture.
"""
from datetime import datetime, timezone
import base64
import hashlib
import json
from pathlib import Path
import re
import sys
import time
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
import check_self_evasion_live as evasion
sys.path.pop(0)
first = evasion.first
base, entry, selection, helper, reward = first.base, first.entry, first.selection, first.helper, first.reward
require, copy, digest, safe_error, ORIGIN = first.require, first.copy, first.digest, first.safe_error, first.ORIGIN
LOGIN, SELECT, LOGOUT = first.LOGIN, first.SELECT, first.LOGOUT
MOVE = reward.MOVE
OPEN, QUOTE, DETAIL, CLOSE, PURCHASE, ITEM = ('/api/storage/'+s for s in ('open','quote','detail','close','purchase','item'))
POSTS = (LOGIN, SELECT, MOVE, OPEN, QUOTE, DETAIL, CLOSE, PURCHASE, ITEM, LOGOUT)
OWN = ('tools/check_storage_live.py','tests/unit/test_storage_live_driver.py','docs/tasks/T471-storage-live.md')
STATIC = {'/','/storage-ui.js','/play-shell.js','/navigation.js','/world-player.js','/live-connection.js'}
MAX_MOVES, MAX_DETAILS = 16, 60
# The proven path/hit-test helper is map130-specific; only its map gate changes.
PLAN = reward.PLAN.replace("v.liveWorld.map!=='130'", "v.liveWorld.map!=='057'")
CLICK_PLAN = reward.CLICK_PLAN.replace(reward.PLAN, PLAN)


def hashes():
    result = evasion.hashes()
    for name in OWN:
        result[name] = hashlib.sha256(base.read_regular(ROOT/name)).hexdigest()
    return result


def unchanged(source, head):
    require(hashes() == source and selection.commit() == head, 'Frozen sources changed')


def public(state, epoch, actor=None):
    require(entry.owner(state, epoch) == 1 and state.get('connected') is True
        and state.get('ready') is True and state.get('phase') == 'online'
        and state.get('character_selection') is None, 'Complete owned normal entry required')
    w = state['world']; p = w['player']; base.stats(p)
    require(p.get('name') == '1707120702' and type(p.get('type')) is int and p['type'] == 0
        and p.get('level') == 6 and p.get('free_points') == 24
        and (actor is None or p.get('entity_id') == actor)
        and w.get('map') == state.get('map') == '057'
        and all(w.get(k) is True for k in base.FIELDS[-3:]), 'Dedicated complete slot2/map057 required')
    require(reward.walk.healthy(dict(player=p)) and not w.get('pickup_pending')
        and w.get('combat', {}).get('target') is None, 'Healthy noncombat role required')
    reward._inventory(w['inventory']); reward._pets(w['pets']); reward._quests(w['quests'])
    require(not w['inventory']['equipment'] and len(w['pets']) == 6
        and all(p['storage'] == 1 for p in w['pets'].values()), 'No equipped or deployed assets allowed')
    return dict({k:copy(w[k]) for k in base.FIELDS}, epoch=epoch)


def ordinary(record, slot):
    return type(record) is dict and record == dict(slot=slot,item=5904,count=1,
        option=0,option_level=0,duration=0,synergy=0,synergy_level=0)


def stable(before, after, *, gold=False, item=False):
    """Exact durable non-target assets, allowing natural own MP and movement."""
    a, b = evasion.selected(before), evasion.selected(after)
    for v in (a,b):
        v['player']['stats'][11] = 0
        v['player'].pop('effects', None)
        if gold: v['player'].pop('gold')
        if item:
            rows = v['inventory']['pocket']
            target = [r for r in rows.values() if r['item'] == 5904]
            require(len(target) <= 1 and all(ordinary(r,r['slot']) for r in target), 'Unexpected target item transition')
            v['inventory']['pocket'] = {k:r for k,r in rows.items() if r['item'] != 5904}
    require(digest(a) == digest(b), 'Non-target assets or identity changed')


def npc_target(state, near=False):
    rows = [e for e in state['world']['entities'].values() if e.get('kind') == 5 and e.get('resource') == 84]
    require(len(rows) == 1, 'Unique actual kind5 NPC84 required')
    n = rows[0]
    require(type(n.get('id')) is int and 0 <= n['id'] < 64 and n.get('key') == f"5:{n['id']}"
        and n.get('cell') == [72,82] and n.get('status') != 1, 'Actual configured NPC84 differs')
    require(state.get('storage_capabilities', {}).get('84') == dict(open=True,map='057',item_ids=[5904]), 'Storage policy differs')
    if near:
        rows = [m for m in state['latest'] if m.get('slot') == 0]
        require(len(rows) == 1, 'One current own motion required')
        m = rows[0]; c = state['world'].get('map_collision') or {}
        require(c.get('status') == 'active' and c.get('epoch') == state['epoch'] and c.get('map') == '057'
            and c.get('width') == c.get('height') == 256, 'Current map collision required')
        flags = base64.b64decode(c.get('flags_b64',''), validate=True)
        require(len(flags) == 65536 and state.get('pending') is None and m.get('position_valid') is True
            and not m.get('position_requires_resync')
            and first.reported_near(m,n['cell'],16,flags,256,256), 'Server-confirmed whole-path near16 proof required')
    return {k:copy(n[k]) for k in ('key','id','kind','resource','cell')}


def flow(state, npc, *, details=False):
    f = state.get('storage_session') or {}; s = f.get('state') or {}; c = s.get('catalog') or {}
    require(f.get('npc_key') == npc['key'] and f.get('resource') == 84 and f.get('closed') is False
        and f.get('uncertain') is False and f.get('pending') is None and s.get('complete') is True
        and s.get('epoch') == state['epoch'] and s.get('generation') == f.get('generation')
        and s.get('npc_key') == npc['key'] and s.get('resource') == 84
        and type(s.get('revision')) is int and type(f.get('session_id')) is str,
        'Current complete warehouse directory required')
    require(type(c.get('items')) is dict and len(c['items']) <= MAX_DETAILS
        and c.get('unowned') in (0,1) and type(c.get('item_capacity')) is int
        and 0 <= c['item_capacity'] <= 60, 'Bounded actual catalog required')
    if details:
        require(set(s.get('item_details',{})) == set(c['items'])
            and all({k:r[k] for k in ('slot','item','count')} == c['items'][slot]
                for slot,r in s['item_details'].items()), 'All stored full records required')
    return copy(f)


class Budget:
    def __init__(self):
        self.used=set(); self.counts={}; self.ids=set(); self.details=set(); self.confirmed=set(); self.poisoned=False

    def claim(self,path,body=None):
        body = body or {}; key = 'close' if path in (LOGOUT,entry.CANCEL) else path
        require(path in POSTS or path == entry.CANCEL, 'Forbidden POST')
        require('close' not in self.used, 'Close already attempted')
        if key != 'close':
            require(not self.poisoned, 'Unknown or rejected result; cleanup only')
            if path == LOGIN: require(not self.used, 'Login never retries')
            elif path == SELECT: require(self.used == {LOGIN}, 'Selection never retries')
            else: require(SELECT in self.used, 'Selection required')
            caps = {LOGIN:1,SELECT:1,MOVE:MAX_MOVES,OPEN:3,QUOTE:1,DETAIL:MAX_DETAILS,CLOSE:2,PURCHASE:1,ITEM:2}
            require(self.counts.get(key,0) < caps[key], 'Attempt budget spent; never retry')
            if path == MOVE: require(OPEN not in self.used, 'No movement after warehouse entry')
            if path in (QUOTE,DETAIL,CLOSE,PURCHASE,ITEM): require(OPEN in self.used, 'Directory required')
            if path == PURCHASE: require(QUOTE in self.used and ITEM not in self.used, 'Only first quoted purchase allowed')
            if path == ITEM:
                direction=body.get('direction')
                require(direction in ('deposit','withdraw') and direction not in self.used, 'Transfer never retries')
                require(direction == 'deposit' or 'deposit' in self.confirmed, 'Withdrawal requires confirmed own deposit')
                require(PURCHASE not in self.used or 'purchase' in self.confirmed, 'Unconfirmed purchase cannot authorize transfer')
                self.used.add(direction)
            if path == DETAIL:
                slot=body.get('slot'); require(type(slot) is int and 0 <= slot < 60 and slot not in self.details, 'Detail read once per slot')
                self.details.add(slot)
            if path in (OPEN,QUOTE,DETAIL,PURCHASE,ITEM):
                rid=first.request_id(body); require(rid not in self.ids,'Request ID reused'); self.ids.add(rid)
        self.used.add(key); self.counts[key]=self.counts.get(key,0)+1

    def terminal(self,kind,status):
        if status != 'confirmed': self.poisoned=True
        require(status == 'confirmed', 'Rejected or unknown result; no further business')
        self.confirmed.add(kind)


def audit(state,budget,ready=False):
    counts=selection.counters(state)
    caps={100:int(SELECT in budget.used),105:int(SELECT in budget.used),114:budget.counts.get(MOVE,0),
          247:sum(budget.counts.get(p,0) for p in (OPEN,QUOTE,DETAIL,PURCHASE,ITEM))}
    for key,n in counts.items():
        if key.startswith('zone:send:') and n:
            op=key.rsplit(':',1)[1]
            require(op == 'None' or op.isdecimal() and int(op) in caps and n <= caps[int(op)], 'Forbidden or excess Zone send')
        if key.startswith('manager:send:') and n:
            require(key in {'manager:send:0','manager:send:2','manager:send:6'} and n == 1
                and LOGIN in budget.used and (key != 'manager:send:6' or SELECT in budget.used), 'Forbidden Manager send')
    if ready:
        require(all(counts.get(f'zone:{d}:{op}',0) >= 1 for d,op in
            (('send',100),('send',105),('receive',102),('receive',104),('receive',74),('receive',70),('receive',67))), 'Actual complete entry packets required')
    return counts


def permitted(method,url,static,stage,owned,body=None):
    u=urlsplit(url)
    if u.scheme != 'http' or u.netloc != '127.0.0.1:18800' or '?' in url or '#' in url: return False
    if method == 'GET': return u.path in helper.READ_API or u.path in static and not u.path.startswith('/api')
    if method != 'POST' or type(body) is not dict: return False
    if u.path == LOGIN: return not owned and stage == 'login' and body == {'select_character':True}
    stages={SELECT:'select',MOVE:'move',OPEN:'open',QUOTE:'quote',DETAIL:'detail',CLOSE:'close',PURCHASE:'purchase',ITEM:body.get('direction'),LOGOUT:'logout'}
    return owned and u.path in stages and stage == stages[u.path] and (u.path != ITEM or stage in ('deposit','withdraw'))


def request(state,path,body,npc,returned_slot=None):
    require(npc_target(state,True) == npc, 'Bound current NPC changed')
    if path in (OPEN,QUOTE):
        expected=dict(epoch=state['epoch'],request_id=first.request_id(body),npc_key=npc['key'],expected_resource=84)
    else:
        f=flow(state,npc,details=path in (PURCHASE,ITEM)); s=f['state']; c=s['catalog']
        expected=dict(epoch=state['epoch'],session_id=f['session_id'])
        if path != CLOSE:
            expected.update(request_id=first.request_id(body),generation=f['generation'],revision=s['revision'])
        if path == DETAIL:
            slot=body.get('slot'); require(type(slot) is int and str(slot) in c['items'],'Current stored slot required')
            expected.update(slot=slot,expected={k:c['items'][str(slot)][k] for k in ('item','count')})
        elif path == PURCHASE:
            q=f.get('quote') or {}
            require(q.get('current_state') == 0 and q.get('price') == 1000 and c['unowned'] == 1
                and c['item_capacity'] == c['pet_capacity'] == 0 and c['items'] == {} and c['pets'] == {}
                and c['stored_gold'] == 0 and state['world']['player']['gold'] == 9000, 'Only first 1000 GP opening allowed')
            expected.update(expected_quote=q,expected_gold=9000)
        elif path == ITEM:
            direction=body.get('direction'); require(direction in ('deposit','withdraw'),'Known direction required')
            slot=3 if direction == 'deposit' else returned_slot
            require(type(slot) is int and c['unowned'] == 0 and c['item_capacity'] > 0,'Owned directory and actual source slot required')
            pocket=state['world']['inventory']['pocket']; stored=s['item_details']
            src,dest=(pocket,stored) if direction == 'deposit' else (stored,pocket)
            row=src.get(str(slot)); limit=c['item_capacity'] if direction == 'deposit' else 80
            require(ordinary(row,slot) and not any(r['item'] == 5904 for r in dest.values())
                and any(str(i) not in dest for i in range(limit)), 'Only untouched ordinary5904 to empty same-ID-free destination allowed')
            expected.update(direction=direction,source_slot=slot,quantity=1,expected_source=row)
    require(digest(body) == digest(expected), 'Exact current warehouse intent required')
    return copy(expected)


def confirmation(state,intent,before,counts,npc):
    purchase='expected_quote' in intent
    op=state.get('storage_purchase_operation' if purchase else 'storage_operation') or {}
    require(op.get('status') == 'confirmed' and not op.get('prior_session')
        and all(op.get(k) == intent[k] for k in ('request_id','epoch','session_id','generation')), 'Matching current confirmed receipt required')
    now=public(state,intent['epoch']); stable(before['public'],now,gold=purchase,item=not purchase)
    c=selection.counters(state)
    require(c.get('zone:send:247',0)-counts.get('zone:send:247',0) == 1
        and c.get('zone:receive:248',0)>counts.get('zone:receive:248',0), 'Unique F7 and actual F8 required')
    if purchase:
        require(op.get('kind') == 'storage_purchase' and op.get('reply_observed') is True and op.get('gold_observed') is True
            and op.get('gold_received') is True and op.get('raw_result') == 1 and op.get('capacity_refresh_required') is True
            and op.get('quote') == {'current_state':0,'price':1000} and op.get('gold_before') == 9000
            and op.get('catalog_before') == {k:before['flow']['state']['catalog'][k] for k in ('unowned','pet_capacity','item_capacity')}
            and op.get('expected_gold_after') == now['player']['gold'] == 8000
            and c.get('zone:receive:190',0)>counts.get('zone:receive:190',0), 'Actual F803 and exact BE debit required')
    else:
        require(op.get('kind') == 'storage_item' and op.get('source_observed') is True and op.get('destination_observed') is True
            and all(op.get(k) == intent[k] for k in ('direction','source_slot','quantity','expected_source'))
            and op.get('item') == 5904 and type(op.get('target_slot')) is int
            and c.get('zone:receive:133',0)>counts.get('zone:receive:133',0), 'Exact dual 85/F8 transfer required')
        f=flow(state,npc,details=True); old=before['flow']['state']; new=f['state']
        expected_pocket=copy(before['public']['inventory']['pocket']); expected_store=copy(old['item_details'])
        src,dest=(expected_pocket,expected_store) if intent['direction'] == 'deposit' else (expected_store,expected_pocket)
        target=op['target_slot']; limit=new['catalog']['item_capacity'] if intent['direction'] == 'deposit' else 80
        require(0 <= target < limit and str(target) not in dest,'Actual new target slot required')
        record=src.pop(str(intent['source_slot'])); record['slot']=target; dest[str(target)]=record
        require(now['inventory']['pocket'] == expected_pocket and new['item_details'] == expected_store,'Exact all-record transfer endpoints required')
        expected_catalog=copy(old['catalog']); expected_catalog['items']={k:{f:r[f] for f in ('slot','item','count')} for k,r in expected_store.items()}
        require(new['catalog'] == expected_catalog,'Unrelated warehouse asset changed')
    return copy(op)


OBSERVE="""()=>{window.t471Events=[];window.t471Overflow=false;const source=worldPreview.live.source;
 if(!source)throw Error('Original SSE missing');source.addEventListener('message',m=>{const e=JSON.parse(m.data);
 if(!['storage_session','storage_operation','storage_purchase_operation'].includes(e.type))return;
 if(t471Events.length>=512){t471Overflow=true;return}const r={};
 for(const k of ['id','bridge_ms','type','epoch','state','result','operation'])if(e[k]!==undefined)r[k]=structuredClone(e[k]);t471Events.push(r);});}"""


class Run(base.Run):
    preflight=reward.Run.preflight

    def __init__(self,*args,reference,protected):
        super().__init__(*args); self.reference=reference; self.protected=protected; self.budget=Budget()
        self.actor=None; self.npc=None; self.plan=None; self.returned_slot=None; self.active=None; self.checkpoint=None
        self.remaining=5000; self.end=time.monotonic()+420
        self.report.update(tool='T471',movement=[],intents={},preimages={},receipts={},
            exclusive_root_lease=self.args.exclusive_root_lease,expected_offline_epoch=self.args.expected_offline_epoch,
            limits=['One normal slot2 login, <=16 normal canvas steps, <=60 unique detail reads, <=3 opens, one quote.',
                'Only first unowned1000 GP purchase <=1; ordinary5904 bag3 deposit<=1 and same actual stored slot withdrawal<=1.',
                'Original public SSE/counters and complete records; no synthetic outcomes, raw auth, SQL or process control.',
                'Page refresh is not disconnect/reentry or persistence verification. Root owns separate saved-state/SQL verification.'])

    def inspect(self,state):
        entry.owner(state,self.epoch)
        self.report['packet_counts']=audit(state,self.budget,ready=state.get('ready') is True)
        self.report['last_storage']={k:copy(state.get(k)) for k in ('storage_session','storage_operation','storage_purchase_operation')}
        self.report['last_motion']=copy(state.get('latest')); self.save()
        require(state.get('connected') is True and state.get('phase') not in ('failed','reconnecting'),'Connection changed; cleanup only')
        if state.get('ready') and all(state.get('world',{}).get(k) is True for k in base.FIELDS[-3:]):
            value=public(state,self.epoch,self.actor); self.report['last_public']=value; self.save()
            if self.checkpoint is not None:
                stable(self.checkpoint,value,gold=self.active == 'purchase',item=self.active in ('deposit','withdraw'))
                require(value['player']['gold'] in ((9000,8000) if self.active == 'purchase' else (self.checkpoint['player']['gold'],)), 'Unexpected GP transition')
            f=state.get('storage_session') or {}
            require(not f.get('uncertain'),'Warehouse read unknown; cleanup only')
            if self.active:
                op=state.get('storage_purchase_operation' if self.active == 'purchase' else 'storage_operation') or {}
                if op.get('request_id') == self.report['intents'][self.active]['request_id'] and op.get('status') in ('rejected','unconfirmed','conflict'):
                    self.budget.terminal(self.active,op['status'])
        return state

    def snapshot(self,name,state):
        self.report['steps'].append(dict(step=name,public=public(state,self.epoch,self.actor),
            storage={k:copy(state.get(k)) for k in ('storage_session','storage_operation','storage_operations','storage_purchase_operation','storage_purchase_operations')},
            latest=copy(state.get('latest')),packet_counts=selection.counters(state)))
        self.save()

    def guard(self,route):
        req=route.request
        try:
            self.bounded(); path=urlsplit(req.url).path; body=req.post_data_json if req.method == 'POST' else None
            require(permitted(req.method,req.url,self.static,self.stage,self.owned,body),'Outside storage driver allowlist')
            if req.method == 'POST':
                require(not self.report['errors'],'Earlier browser error'); unchanged(self.source,self.head); s=self.state()
                if path == LOGIN: self.preflight(s)
                else: self.inspect(s)
                if path == SELECT: require(digest(body) == digest(first.growth.lobby(s,self.epoch,self.protected)),'Fresh protected slot2 selection required')
                if path == MOVE:
                    require(self.plan and body == dict(epoch=self.epoch,actors=self.plan['actors']) and s.get('pending') is None,'Exact normal canvas movement required')
                    current=self.page.evaluate(PLAN,dict(self.plan['next'],inFlight=True))
                    require(current and all(current.get(k) == self.plan[k] for k in ('epoch','map','actor','origin','next','actors'))
                        and 1<len(current['native'])<=7,'Current navigation/collision changed')
                if path in (OPEN,QUOTE,DETAIL,CLOSE,PURCHASE,ITEM):
                    request(s,path,body,self.npc,self.returned_slot)
                    if path in (PURCHASE,ITEM):
                        kind='purchase' if path == PURCHASE else body['direction']
                        require(self.report.get(kind+'_cancel_zero_post') is True,'Preview cancellation evidence required')
                        self.report['intents'][kind]=copy(body)
                        self.report['preimages'][kind]=dict(public=public(s,self.epoch,self.actor),flow=flow(s,self.npc,details=True),counts=selection.counters(s))
                        self.active=kind
                if path == LOGOUT: require(body == {},'Normal logout body required')
                self.budget.claim(path,body)
                if path == LOGIN: self.owned=True; self.report['ended_offline']=False
                self.report['requests'].append(dict(method='POST',path=path,stage=self.stage,body=copy(body))); self.save()
            route.continue_()
        except BaseException as error:
            self.budget.poisoned=True; self.report['errors'].append(dict(source='blocked_request',stage=self.stage,error=safe_error(error))); self.save(); route.abort()

    def response(self,reply):
        super().response(reply)
        if urlsplit(reply.url).path in (MOVE,OPEN,QUOTE,DETAIL,CLOSE,PURCHASE,ITEM):
            self.report['responses'].append(dict(path=urlsplit(reply.url).path,status=reply.status,stage=self.stage))

    def walk(self):
        self.stage='move'
        for _ in range(160):
            self.bounded(); s=self.inspect(self.state())
            visible=[e for e in s['world']['entities'].values() if e.get('kind') == 5 and e.get('resource') == 84]
            if visible:
                n=npc_target(s); require(self.npc is None or n == self.npc,'Bound NPC changed'); self.npc=n
                try: npc_target(s,True); return
                except helper.HarnessFailure: pass
            else: require(self.npc is None,'Bound NPC disappeared')
            require(self.budget.counts.get(MOVE,0)<MAX_MOVES,'Movement budget exhausted')
            self.page.locator('#world').scroll_into_view_if_needed()
            goal=self.page.evaluate(reward.APPROACH,[72,82]); self.plan=self.page.evaluate(CLICK_PLAN,goal)
            if not self.plan: self.page.wait_for_timeout(100); continue
            require(not self.plan.get('arrived'),'No proven near16 arrival')
            counts=selection.counters(s); self.report['movement'].append(dict(plan=copy(self.plan),npc=copy(self.npc)))
            with self.page.expect_response(lambda r:r.url == ORIGIN+MOVE) as reply: self.page.mouse.click(**self.plan['click'])
            require(reply.value.status == 200,'Movement unknown; no retry')
            target=self.plan['actors'][0]['target']
            s=self.wait(lambda s:s.get('pending') is None and any(m.get('slot') == 0 and m.get('target') == target
                and m.get('position_valid') is True and not m.get('position_requires_resync') for m in s['latest'])
                and selection.counters(s).get('zone:receive:117',0)>counts.get('zone:receive:117',0))
            self.report['movement'][-1].update(authoritative_latest=copy(s['latest']),public=public(s,self.epoch,self.actor),counts=selection.counters(s)); self.save()
            self.page.wait_for_function('()=>!worldPreview.sim.player.route.length&&!worldPreview.sim.player.action&&!worldPreview.live.pending.size')
        require(False,'Bounded arrival wait exhausted')

    def read(self,kind,selector):
        self.stage=kind; before=selection.counters(self.state()); path='/api/storage/'+kind
        self.click(selector,path)
        s=self.wait(lambda s:not (s.get('storage_session') or {}).get('pending'))
        f=flow(s,self.npc)
        counts=selection.counters(s)
        require(counts.get('zone:send:247',0)-before.get('zone:send:247',0) == 1
            and counts.get('zone:receive:248',0)>before.get('zone:receive:248',0),'Actual read F7/F8 required')
        self.page.wait_for_function('()=>!storageUI.flight&&!storageUI.flow.pending&&!storageUI.uncertain')
        self.snapshot(kind,s); return s,f

    def preview(self,kind):
        self.stage='preview'
        if kind == 'purchase': self.page.locator('#storage-buy').click()
        elif kind == 'deposit': self.page.locator('#storage-deposit').get_by_role('button',name=re.compile('背包槽 3')).click()
        else:
            line=self.page.locator('#storage-items > div').filter(has=self.page.get_by_role('button',name=re.compile('^槽 '+str(self.returned_slot)+' ·')))
            line.get_by_role('button',name='取回',exact=True).click()
        self.page.wait_for_function('k=>storageUI.choice?.kind===k&&!document.getElementById("storage-confirm").disabled',arg=kind)

    def transact(self,kind):
        self.preview(kind); entry.Run.shot_panel(self,'#storage-panel',kind+'-preview.png')
        n=len(self.report['requests']); counts=first.business_counts(self.state())
        self.page.locator('#storage-cancel').click()
        cancelled=self.inspect(self.state()); after_counts=first.business_counts(cancelled)
        require(len(self.report['requests']) == n and after_counts == counts
            and self.page.evaluate('()=>!storageUI.choice&&!storageUI.operationFlight&&!storageUI.busy'),'Cancel must send zero POST/game request')
        self.report[kind+'_cancel_zero_post']=True
        self.report.setdefault('cancellations',{})[kind]=dict(posts_before=n,posts_after=len(self.report['requests']),counts_before=counts,counts_after=after_counts)
        self.snapshot(kind+'_preview_cancelled',cancelled); self.preview(kind)
        self.stage=kind; self.click('#storage-confirm',PURCHASE if kind == 'purchase' else ITEM)
        s=self.wait(lambda s:(s.get('storage_purchase_operation' if kind == 'purchase' else 'storage_operation') or {}).get('status') in ('confirmed','rejected','unconfirmed','conflict'))
        before=self.report['preimages'][kind]; intent=self.report['intents'][kind]
        op=confirmation(s,intent,before,before['counts'],self.npc); self.budget.terminal(kind,op['status'])
        self.report['receipts'][kind]=op; self.checkpoint=public(s,self.epoch,self.actor); self.active=None
        if kind == 'deposit': self.returned_slot=op['target_slot']
        self.page.wait_for_function('id=>storageUI.operation?.request_id===id&&storageUI.operation.status==="confirmed"&&!storageUI.busy',arg=intent['request_id'])
        self.snapshot(kind+'_confirmed',s); entry.Run.shot_panel(self,'#storage-panel',kind+'-confirmed.png')
        return s

    def events(self):
        require(not self.page.evaluate('()=>window.t471Overflow===true'),'Original SSE overflow')
        rows=self.page.evaluate('()=>structuredClone(window.t471Events||[])')
        self.report['observed_events']=rows; self.save(); return rows

    def close_storage(self):
        self.stage='close'; counts=first.business_counts(self.state()); self.click('#storage-close',CLOSE)
        s=self.wait(lambda s:(s.get('storage_session') or {}).get('closed') is True)
        require(first.business_counts(s) == counts,'Local warehouse close sent game packet')
        self.snapshot('storage_closed',s)

    def normal(self):
        self.preflight(self.state()); self.report['ended_offline']=True
        from playwright.sync_api import sync_playwright
        self.playwright=sync_playwright().start()
        self.browser=self.playwright.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True,timeout=15000,args=['--disable-background-networking'])
        context=self.browser.new_context(viewport={'width':1440,'height':1100},service_workers='block'); context.route('**/*',self.guard)
        context.route_web_socket('**/*',lambda ws:(self.report['errors'].append(dict(source='blocked_websocket')),ws.close()))
        self.page=context.new_page(); self.page.set_default_timeout(10000)
        self.page.on('pageerror',lambda e:self.report['errors'].append(dict(source='pageerror',error=safe_error(e))))
        self.page.on('response',self.response); self.page.goto(ORIGIN+'/',wait_until='domcontentloaded')
        self.page.wait_for_function('()=>!!window.storageUI&&!!window.worldPreview&&!!window.characterSelectionUI')
        self.stage='login'; self.click('#character-login',LOGIN); s=self.wait(lambda s:s.get('phase') == 'selecting')
        self.identity=first.growth.lobby(s,self.epoch,self.protected)
        self.report['listed_full_rows']=copy(s['character_selection']['characters'])
        self.page.wait_for_function('id=>characterSelectionUI.valid&&characterSelectionUI.selection?.selection_id===id',arg=self.identity['selection_id'])
        self.stage='select'; self.page.locator('#character-selection input[type="radio"][value="2"]').check()
        with self.page.expect_response(lambda r:r.url == ORIGIN+SELECT) as reply: self.page.locator('#character-selection').get_by_role('button',name='进入游戏',exact=True).click()
        require(reply.value.status == 200,'Selection unknown; never retry')
        s=self.wait(lambda s:s.get('ready') is True and all(s.get('world',{}).get(k) is True for k in base.FIELDS[-3:]))
        self.baseline=public(s,self.epoch); self.actor=self.baseline['player']['entity_id']
        evasion.stable(evasion.selected(self.baseline),self.reference)
        require(self.baseline['player']['cell'] == [92,112] and self.baseline['player']['gold'] == 9000
            and len(self.baseline['inventory']['pocket']) == 12 and ordinary(self.baseline['inventory']['pocket'].get('3'),3),'Actual initial role/assets differ; stop')
        self.checkpoint=copy(self.baseline)
        self.snapshot('entry_verified',s)
        self.page.wait_for_function('e=>worldPreview.live.ready&&worldPreview.live.epoch===e&&storageUI.world===gameplay.world',arg=self.epoch)
        self.page.evaluate(OBSERVE); self.walk(); self.snapshot('confirmed_near_npc',self.inspect(self.state()))
        entry.Run.shot_panel(self,'#world','01-arrival.png')
        self.page.locator('[data-panel-target="storage-panel"]').click(); self.page.locator('#storage-list').select_option(self.npc['key'])
        s,f=self.read('open','#storage-open')
        if f['state']['catalog']['unowned'] == 1:
            self.read('quote','#storage-quote'); self.transact('purchase'); s,f=self.read('open','#storage-open')
            require(f['state']['catalog']['unowned'] == 0 and f['state']['catalog']['item_capacity'] == f['state']['catalog']['pet_capacity'] == 20,'Explicit new20 directory required')
        else: self.report['purchase_skipped_owned']=True
        for slot in sorted(f['state']['catalog']['items'],key=int):
            s,f=self.read('detail','#storage-items > div > button:first-child:text-matches("^槽 '+slot+' ·")')
        f=flow(s,self.npc,details=True); self.report['warehouse_before']=copy(f)
        self.transact('deposit'); s=self.transact('withdraw')
        require(flow(s,self.npc,details=True)['state']['catalog'] == f['state']['catalog']
            and flow(s,self.npc,details=True)['state']['item_details'] == f['state']['item_details'],'Warehouse roundtrip differs')
        self.close_storage(); s,reopened=self.read('open','#storage-open')
        require(reopened['state']['catalog'] == f['state']['catalog'],'Reopened directory differs')
        self.report['reopen_only_explicit_read']=True; self.close_storage()
        events=self.events()
        for kind,op in self.report['receipts'].items():
            matches=[e for e in events if e.get('epoch') == self.epoch and e.get('operation') == op]
            require(len(matches) == 1,'Unique original confirmed SSE receipt required')
        self.stage='refresh'; n=len(self.report['requests']); counts=first.business_counts(self.state())
        self.page.reload(wait_until='domcontentloaded')
        self.page.wait_for_function('e=>worldPreview.live.ready&&worldPreview.live.epoch===e&&storageUI.world===gameplay.world',arg=self.epoch)
        s=self.inspect(self.state())
        require(len(self.report['requests']) == n and first.business_counts(s) == counts,'Page refresh resent business')
        for kind,op in self.report['receipts'].items():
            key='storage_purchase_operations' if kind == 'purchase' else 'storage_operations'
            require([r for r in s.get(key,[]) if r.get('request_id') == op['request_id']] == [op],'Refresh changed confirmed receipt')
        self.report['refresh_zero_post']=True
        self.report['refresh_budget']=dict(posts_before=n,posts_after=len(self.report['requests']),counts_before=counts,counts_after=first.business_counts(s))
        self.snapshot('after_page_refresh',s)
        require(STATIC <= self.report['assets'].keys(),'Actual HTTP static hashes missing')
        self.stage='logout'; self.click('#live-disconnect',LOGOUT); ended=self.state()
        self.report['closes'].append(base.validate_closed(ended,self.epoch,1)); self.owned=False; self.report['ended_offline']=True
        audit(ended,self.budget,ready=True); self.report['status']='observed'

    def execute(self):
        try: self.normal()
        except BaseException as error:
            self.budget.poisoned=True; self.report.update(status='failed',failed_stage=self.stage,error=safe_error(error))
        finally:
            if self.page and not self.report.get('observed_events'):
                try: self.events()
                except BaseException as error: self.report['errors'].append(dict(source='events',error=safe_error(error)))
            self.end=time.monotonic()+35; self.remaining=8
            if self.owned:
                self.stage='cleanup'
                try:
                    self.report['closes'].append(entry.cleanup_owned(self.opener,self.state,self.epoch,self.budget,self.post_record))
                    self.owned=False; self.report['ended_offline']=True
                except BaseException as error: self.report.update(cleanup_error=safe_error(error),root_action_required=True)
            try: self.report['final_packet_counts']=audit(self.state(),self.budget)
            except BaseException as error: self.report.update(status='failed',final_budget_error=safe_error(error))
            for obj,method in ((self.browser,'close'),(self.playwright,'stop')):
                if obj:
                    try: getattr(obj,method)()
                    except BaseException as error: self.report['errors'].append(dict(source='browser_cleanup',error=safe_error(error)))
            try:
                unchanged(self.source,self.head)
                require(all(hashlib.sha256(base.read_regular(ROOT/('web/index.html' if p == '/' else 'web/'+p.lstrip('/')))).hexdigest() == sha
                    for p,sha in self.report['assets'].items()),'Observed HTTP source changed')
                self.report.update(source_hashes_stable=True,assets_stable=True,source_sha256_end=self.source,commit_end=self.head)
            except BaseException as error: self.report.update(status='failed',source_error=safe_error(error))
            if self.report['errors'] or self.owned: self.report['status']='failed'
            self.report.update(post_counts=self.budget.counts,finished_utc=datetime.now(timezone.utc).isoformat()); self.save()
            print(json.dumps({k:self.report.get(k) for k in ('status','ended_offline','root_action_required')}))
        return 0 if self.report['status'] == 'observed' else 1


def fresh_output(value):
    path=ROOT/value; require(not any(p.is_symlink() for p in (path,*path.parents)),'Output symlink refused')
    out=path.resolve()
    require(out.parent == ROOT/'var' and re.fullmatch('t471-[A-Za-z0-9_-]+',out.name) and not out.exists(),'Fresh dedicated output required; retain failures')
    return out


def main(argv=None):
    argv=list(sys.argv[1:] if argv is None else argv); flags=[v.split('=',1)[0] for v in argv if v.startswith('--')]
    require(len(flags) == len(set(flags)),'Duplicate option refused'); parser=base.parser(); parser.description=__doc__
    parser.add_argument('--execute',action='store_true'); args=parser.parse_args(argv)
    if args.print_source_digest:
        require(all(v in (None,False) for k,v in vars(args).items() if k != 'print_source_digest'),'Digest cannot execute')
        print(digest(hashes())); return 0
    require(args.execute and args.exclusive_root_lease and args.output and args.gateway_owner_cwd == str(ROOT)
        and type(args.gateway_owner_pid) is int and args.gateway_owner_pid > 0 and type(args.expected_offline_epoch) is int and args.expected_offline_epoch >= 0
        and ((args.fresh_start and args.expected_close_epoch is None and args.expected_zone_connections == 0) or
            (not args.fresh_start and type(args.expected_close_epoch) is int and args.expected_close_epoch in (args.expected_offline_epoch-1,args.expected_offline_epoch-2)
             and args.expected_zone_connections in (0,1,2))), 'Explicit execute/root lease/offline runtime attestations required')
    source,head=hashes(),selection.commit(); require(head == args.source_commit and digest(source) == args.source_digest,'Frozen source mismatch')
    tracked=base.tree_sources(source,head); require(set(OWN) <= tracked.keys(),'Committed driver required')
    loaded=base.tree_sources(source,args.loaded_gateway_commit,gateway_only=True)
    out=fresh_output(args.output); reference,protected=evasion.prior(); out.mkdir()
    run=Run(args,source,head,loaded,out,reference=reference,protected=protected)
    run.report['tool_tracked_tree_sha256']=tracked; return run.execute()


if __name__ == '__main__':
    try: raise SystemExit(main())
    except Exception as error:
        print(json.dumps(dict(status='failed',failed_stage='preflight',error=safe_error(error)))); raise SystemExit(1)
