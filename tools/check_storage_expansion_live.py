"""T483 root-only normal Chrome 40/40 -> 50/50 warehouse expansion.

Import/help/digest/tests are offline. Exactly one quoted 500000 GP purchase;
no item/gold/pet transfer, SQL, fault, process control, login retry or raw auth.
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
import check_storage_live as storage
import check_storage_reentry as reentry
sys.path.pop(0)
base, entry, selection, helper, first = storage.base, storage.entry, storage.selection, storage.helper, storage.first
reward = storage.reward
require, copy, digest, safe_error, ORIGIN = storage.require, storage.copy, storage.digest, storage.safe_error, storage.ORIGIN
LOGIN, SELECT, LOGOUT, MOVE = storage.LOGIN, storage.SELECT, storage.LOGOUT, storage.MOVE
OPEN, QUOTE, DETAIL, CLOSE, PURCHASE = storage.OPEN, storage.QUOTE, storage.DETAIL, storage.CLOSE, storage.PURCHASE
POSTS = (LOGIN, SELECT, MOVE, OPEN, QUOTE, DETAIL, PURCHASE, CLOSE, LOGOUT)
OWN = ('tools/check_storage_expansion_live.py','tests/unit/test_storage_expansion_live_driver.py','docs/tasks/T483-storage-expansion-live.md')
STATIC = storage.STATIC | {'/gameplay-ui.js','/growth-ui.js'}
MAX_MOVES, PRICE = 16, 500000
RECEIPT_KEYS = reentry.RECEIPT_KEYS

# Keep the proven navigation and hit-test helper; add the normal accompanying
# pets exactly as world-player.command/live.move do. All expressions are reads.
_BASE_PLAN = reward.PLAN.replace("v.liveWorld.map!=='130'", "v.liveWorld.map!=='111'")
_BASE_PLAN = _BASE_PLAN.replace("v.live.pending.size===1&&v.live.pending.has(0)", "[...v.live.pending].every(s=>v.live.slots.includes(s))")
PLAN = """goal=>{const plan=("""+_BASE_PLAN+""")(goal);if(!plan||plan.arrived)return plan;
 const v=worldPreview,p=v.sim.player,r=v.sim.find(p.cell,plan.next);
 if(r.status!=='ok'||JSON.stringify(r.path)!==JSON.stringify(plan.native))throw Error('Normal route differs');
 const prior=[...p.history].reverse().concat(r.path.slice(0,-1)).reverse();
 const targets=[plan.next,...v.sim.pets.map(a=>prior[Math.min(a.serverSlot-1,prior.length-1)])];
 if(v.live.ownerRevision===null||targets.length!==v.live.slots.length)throw Error('Complete live actors required');
 const actors=[];for(const [i,slot] of v.live.slots.entries()){
 const m=v.live.motion.get(slot),pet=slot?v.live.ownerPets[`0:${slot-1}`]:null;
 if(slot&&(!pet||![0,1].includes(pet.variant)))throw Error('Unknown pet motion form');
 if(slot&&pet.variant===1)continue;
 if(!m||slot&&pet.generation!==m.generation)throw Error('Actor generation changed');
 actors.push({slot,generation:m.generation,target:[targets[i].x,targets[i].y]});}
 return {...plan,actors};}"""
CLICK_PLAN = reward.CLICK_PLAN.replace(reward.PLAN, PLAN)


def hashes():
    result=storage.hashes()
    for name in (*OWN,'tools/check_storage_reentry.py'):
        result[name]=hashlib.sha256(base.read_regular(ROOT/name)).hexdigest()
    return result


def unchanged(source,head):
    require(hashes()==source and selection.commit()==head,'Frozen sources changed')


def lobby(state,epoch,original=None):
    intent=base.lobby(state,epoch)
    rows=state['character_selection']['characters']
    require(type(rows) is list and len(rows)==3 and {r.get('slot') for r in rows}=={0,1,2},'Fresh complete three-role 02 required')
    require(all(type(r) is dict and type(r.get('slot')) is int and type(r.get('name')) is str and r['name'] for r in rows),'Unknown role identity')
    if original is not None: require(rows==original,'Current full roster changed before selection')
    return intent


def public(state,epoch,actor=None):
    value=base.public_assets(state,epoch); w=state['world']; p=value['player']
    require(state.get('character_selection') is None and p.get('name')=='arlen1707' and type(p.get('type')) is int and p['type']==0
        and p.get('level')==200 and (actor is None or p.get('entity_id')==actor)
        and state.get('map')==value['map']=='111','Complete slot0 arlen1707/map111 required')
    require(type(p.get('gold')) is int and 0<=p['gold']<=4294967295 and len(value['pets'])==8
        and type(w.get('skills')) is list and type(w.get('skill_points')) is int and w['skill_points']>=0,'Fresh complete eight pets/skills/GP required')
    require(reward.walk.healthy(value) and not w.get('pickup_pending') and w.get('combat',{}).get('target') is None,'Healthy noncombat role required')
    reward._inventory(value['inventory']); reward._pets(value['pets']); reward._quests(value['quests'])
    return value


def stable(before,after,*,gold=False):
    # Freeze all public ownership, record origins, equipment, timers and skills.
    # Only current HP/MP and movement/projection metadata may change naturally.
    def selected(value):
        base.stats(value['player'])
        for pet in value['pets'].values():base.stats(pet)
        v=copy(value); v.pop('epoch',None)
        p=v['player']
        for key in ('cell','hp'): p.pop(key,None)
        p['stats'][10:12]=[0,0]
        if gold:p.pop('gold')
        for pet in v['pets'].values():
            for key in ('projection_revision','provenance','hp'):pet.pop(key,None)
            if pet['storage']==0:pet['stats'][10:12]=[0,0]
            else:pet['hp']=pet['stats'][10]
        return v
    require(digest(selected(before))==digest(selected(after)),'Non-target assets or stable identity changed')


def catalog(f,capacity,*,details=False):
    s=f['state']; c=s['catalog']; items=c.get('items')
    require(c.get('unowned')==0 and c.get('pet_capacity')==c.get('item_capacity')==capacity
        and c.get('stored_gold')==4200000000 and c.get('pets')=={} and type(items) is dict
        and (items=={} or items=={'0':dict(slot=0,item=5904,count=1)}),'Only actual empty or ordinary5904 shared warehouse allowed')
    if details:
        require(set(s.get('item_details',{}))==set(items) and all(storage.ordinary(r,int(k)) for k,r in s['item_details'].items()),'Full ordinary stored records required')
    return copy(c)


def same_contents(before,after):
    a,b=copy(before['state']['catalog']),copy(after['state']['catalog'])
    for c in (a,b):
        c.pop('item_capacity');c.pop('pet_capacity')
    require(a==b and before['state']['item_details']==after['state']['item_details'],'Stored contents or gold changed')

def npc_target(state, near=False):
    rows = [e for e in state['world']['entities'].values() if e.get('kind') == 5 and e.get('resource') == 89]
    require(len(rows) == 1, 'Unique actual kind5 NPC89 required')
    n = rows[0]
    require(type(n.get('id')) is int and 0 <= n['id'] < 64 and n.get('key') == f"5:{n['id']}"
        and n.get('cell') == [134,137] and n.get('status') != 1, 'Actual configured NPC89 differs')
    # Opening/expanding this warehouse does not depend on transfer item profiles.
    # Actual contents, quote and exact debit are validated separately below.
    cap=state.get('storage_capabilities', {}).get('89')
    require(type(cap) is dict and cap.get('open') is True and cap.get('map')=='111', 'Storage policy differs')
    if near:
        rows = [m for m in state['latest'] if m.get('slot') == 0]
        require(len(rows) == 1, 'One current own motion required')
        m = rows[0]; c = state['world'].get('map_collision') or {}
        require(c.get('status') == 'active' and c.get('epoch') == state['epoch'] and c.get('map') == '111'
            and c.get('width') == c.get('height') == 256, 'Current map collision required')
        flags = base64.b64decode(c.get('flags_b64',''), validate=True)
        require(len(flags) == 65536 and state.get('pending') is None and m.get('position_valid') is True
            and not m.get('position_requires_resync')
            and first.reported_near(m,n['cell'],16,flags,256,256), 'Server-confirmed whole-path near16 proof required')
    return {k:copy(n[k]) for k in ('key','id','kind','resource','cell')}


def flow(state, npc, *, details=False):
    f = state.get('storage_session') or {}; s = f.get('state') or {}; c = s.get('catalog') or {}
    require(f.get('npc_key') == npc['key'] and f.get('resource') == 89 and f.get('closed') is False
        and f.get('uncertain') is False and f.get('pending') is None and s.get('complete') is True
        and s.get('epoch') == state['epoch'] and s.get('generation') == f.get('generation')
        and s.get('npc_key') == npc['key'] and s.get('resource') == 89
        and type(s.get('revision')) is int and type(f.get('session_id')) is str,
        'Current complete warehouse directory required')
    require(type(c.get('items')) is dict and len(c['items']) <= 1
        and c.get('unowned') in (0,1) and type(c.get('item_capacity')) is int
        and 0 <= c['item_capacity'] <= 60, 'Bounded actual catalog required')
    if details:
        require(set(s.get('item_details',{})) == set(c['items'])
            and all({k:r[k] for k in ('slot','item','count')} == c['items'][slot]
                for slot,r in s['item_details'].items()), 'All stored full records required')
    return copy(f)


class Budget:
    def __init__(self):
        self.used=set();self.counts={};self.ids=set();self.details=set();self.confirmed=set();self.poisoned=False

    def claim(self,path,body=None):
        body=body or {};key='close' if path==LOGOUT else path
        require(path in POSTS and 'close' not in self.used,'Forbidden or repeated close POST')
        if path!=LOGOUT:
            require(not self.poisoned,'Unknown/rejected result; cleanup only')
            if path==LOGIN:require(not self.used,'Login never retries')
            elif path==SELECT:require(self.used=={LOGIN},'Selection never retries')
            else:require(SELECT in self.used,'Selection required')
            caps={LOGIN:1,SELECT:1,MOVE:MAX_MOVES,OPEN:2,QUOTE:1,DETAIL:2,PURCHASE:1,CLOSE:1}
            require(self.counts.get(path,0)<caps[path],'Attempt budget exhausted')
            if path==MOVE:require(OPEN not in self.used,'No move after warehouse open')
            if path in (QUOTE,DETAIL,PURCHASE,CLOSE):require(OPEN in self.used,'Directory required')
            if path==OPEN and OPEN in self.used:require('purchase' in self.confirmed,'Only confirmed purchase authorizes second08')
            if path==QUOTE:require(PURCHASE not in self.used,'No quote after purchase')
            if path==PURCHASE:require(QUOTE in self.used,'Quote required')
            if path==DETAIL:
                key_detail=(self.counts.get(OPEN,0),body.get('slot'))
                require(type(body.get('slot')) is int and body['slot']==0 and key_detail not in self.details,'One detail per actual directory')
                self.details.add(key_detail)
            if path in (OPEN,QUOTE,DETAIL,PURCHASE):
                rid=first.request_id(body);require(rid not in self.ids,'Request ID reused');self.ids.add(rid)
        self.used.add(key);self.counts[key]=self.counts.get(key,0)+1

    def terminal(self,kind,status):
        if status!='confirmed':self.poisoned=True
        require(kind=='purchase' and status=='confirmed','Unknown or rejected purchase; no retry')
        self.confirmed.add(kind)


def audit(state,budget,ready=False):
    counts=storage.audit(state,budget,ready)
    if ready:
        require(counts.get('zone:receive:102')==counts.get('zone:receive:104')==1
            and counts.get('zone:receive:103')==8,'One fresh66/68 and eight full67 required')
    return counts



def movement_confirmed(state,actors,old_motion,before_counts):
    """Actual 75 player / 76 pets have different position-proof fields."""
    changed=[a for a in actors if old_motion[a['slot']]['target']!=a['target']]
    latest={m['slot']:m for m in state['latest']}
    if not changed or state.get('pending') is not None:return False
    for actor in actors:
        m=latest.get(actor['slot'],{})
        if m.get('generation')!=actor['generation'] or m.get('target')!=actor['target']:return False
        if actor['slot']==0 and (m.get('position_valid') is not True or m.get('position_requires_resync')):return False
    if any(latest[a['slot']].get('received_ms',0)<=old_motion[a['slot']]['received_ms'] for a in changed):return False
    counts=selection.counters(state)
    return all(counts.get(key,0)-before_counts.get(key,0)>=sum((a['slot']==0)==player for a in changed)
        for key,player in (('zone:receive:117',True),('zone:receive:118',False)))


def permitted(method,url,static,stage,owned,body=None):
    if method=='POST' and urlsplit(url).path not in POSTS:return False
    return storage.permitted(method,url,static,stage,owned,body)


def request(state,path,body,npc):
    require(npc_target(state,True)==npc,'Bound NPC changed')
    if path in (OPEN,QUOTE):
        expected=dict(epoch=state['epoch'],request_id=first.request_id(body),npc_key=npc['key'],expected_resource=89)
        if path==QUOTE:catalog(flow(state,npc,details=True),40,details=True)
    else:
        f=flow(state,npc,details=path==PURCHASE);s=f['state'];c=s['catalog']
        expected=dict(epoch=state['epoch'],session_id=f['session_id'])
        if path!=CLOSE:expected.update(request_id=first.request_id(body),generation=f['generation'],revision=s['revision'])
        if path==DETAIL:
            slot=body.get('slot');require(type(slot) is int and str(slot) in c['items'],'Current stored slot required')
            expected.update(slot=slot,expected={k:c['items'][str(slot)][k] for k in ('item','count')})
        elif path==PURCHASE:
            catalog(f,40,details=True);q=f.get('quote') or {};gp=state['world']['player']['gold']
            require(set(q)=={'request_id','current_state','price'} and q['current_state']==3 and q['price']==PRICE and first.request_id(q)==q['request_id']
                and type(gp) is int and PRICE<=gp<=4294967295,'Only actual state3/500000GP quote allowed')
            expected.update(expected_quote=q,expected_gold=gp)
    require(digest(body)==digest(expected),'Exact current warehouse intent required')
    return copy(expected)


def confirmation(state,intent,before,counts,npc):
    op=state.get('storage_purchase_operation') or {};now=public(state,intent['epoch'])
    require(op.get('status')=='confirmed' and not op.get('prior_session')
        and all(op.get(k)==intent[k] for k in ('request_id','epoch','session_id','generation','revision'))
        and op.get('npc_key')==npc['key'] and op.get('npc_resource')==89,'Current matching purchase receipt required')
    stable(before['public'],now,gold=True);c=selection.counters(state);gp=before['public']['player']['gold']
    require(c.get('zone:send:247',0)-counts.get('zone:send:247',0)==1
        and c.get('zone:receive:248',0)-counts.get('zone:receive:248',0)==1
        and c.get('zone:receive:190',0)-counts.get('zone:receive:190',0)==1,'Unique F7/F803/BE required')
    require(op.get('kind')=='storage_purchase' and op.get('reply_observed') is True and op.get('gold_observed') is True
        and op.get('gold_received') is True and op.get('raw_result')==1 and op.get('capacity_refresh_required') is True
        and op.get('quote')==dict(current_state=3,price=PRICE) and op.get('gold_before')==gp
        and op.get('catalog_before')==dict(unowned=0,pet_capacity=40,item_capacity=40)
        and op.get('expected_gold_after')==now['player']['gold']==gp-PRICE,'Actual old40 F803 and exact500000 BE debit required')
    f=state['storage_session']
    require(f['state']['complete'] is False and f.get('quote') is None
        and f['state']['catalog']==before['flow']['state']['catalog'],'Purchase must invalidate old40 directory without fabricating50')
    return copy(op)


OBSERVE=storage.OBSERVE.replace('t471','t483')
UI_VIEW=reentry.UI_VIEW


class Run(base.Run):
    def preview(self,kind):
        require(kind=='purchase','Only purchase preview allowed')
        self.stage='preview';self.page.locator('#storage-buy').click()
        self.page.wait_for_function('()=>storageUI.choice?.kind==="purchase"&&!document.getElementById("storage-confirm").disabled')


    def __init__(self,*args):
        super().__init__(*args);self.budget=Budget();self.actor=None;self.npc=None;self.plan=None
        self.active=None;self.checkpoint=None;self.roster=None;self.old_receipts=None;self.store_before=None
        self.remaining=5000;self.end=time.monotonic()+420
        self.report.update(tool='T483',movement=[],intents={},preimages={},receipts={},ui=[],npc_observations=[],
            exclusive_root_lease=self.args.exclusive_root_lease,expected_offline_epoch=self.args.expected_offline_epoch,
            limits=['One explicit slot0 arlen1707 login; fresh complete current roster and all selected assets, eight pets.',
                'At most16 normal canvas steps with actual player75 and accompanying pet76; dynamic NPC89/map111 near16.',
                'One state3/500000GP purchase; old40 F803 and BE receipt, then explicit08 new50; no other economic action.',
                'Hard reload normal automatic GET/SSE only; same epoch, no attach/marker injection or economic resend.',
                'HP/MP are natural current vitals; original pet records and stable ownership/assets/timers remain frozen.',
                'No raw wire/order proof, SQL persistence, disconnect recovery or crash claim. PID/cwd are root attestations.'])

    def preflight(self,state):
        require(helper.is_offline(state) and state.get('epoch')==self.args.expected_offline_epoch
            and type(state.get('retry')) is int and state['retry']>=0 and state.get('world') is None
            and state.get('character_selection') is None and state.get('pending') is None
            and state.get('transport',{}).get('zone_connections')==0,'Actual offline preflight differs')
        if self.args.fresh_start:
            require(state['transport'].get('last_close') is None,'Fresh process has close history')
        else:
            expected=dict(epoch=self.args.expected_close_epoch,complete=True,
                roles=['login','manager']+['zone']*self.args.expected_zone_connections)
            require(state['transport'].get('last_close')==expected,'Root-attested normal close differs')
        self.report['offline_preflight']={k:copy(state.get(k)) for k in ('mode','phase','epoch','retry','ready','connected','world','transport')};self.save()

    def inspect(self,state):
        base.owner(state,self.epoch)
        self.report['packet_counts']=audit(state,self.budget,ready=state.get('ready') is True)
        require(state.get('connected') is True and state.get('phase') not in ('failed','reconnecting'),'Connection changed; cleanup only')
        if state.get('ready') and all(state.get('world',{}).get(k) is True for k in base.FIELDS[-3:]):
            value=public(state,self.epoch,self.actor);self.report['last_public']=value
            if self.checkpoint is not None:
                stable(self.checkpoint,value,gold=self.active=='purchase');gp=self.checkpoint['player']['gold']
                require(value['player']['gold'] in ((gp,gp-PRICE) if self.active=='purchase' else (gp,)),'Unexpected GP transition')
            f=state.get('storage_session') or {};require(not f.get('uncertain'),'Unknown storage read; no repeat')
            if self.old_receipts is not None:
                require(all(state.get(k)==self.old_receipts[k] for k in ('storage_operation','storage_operations')),'Unrelated item receipt changed')
                if PURCHASE not in self.budget.used:
                    require(all(state.get(k)==self.old_receipts[k] for k in ('storage_purchase_operation','storage_purchase_operations')),'Unrequested purchase receipt')
            if 'purchase' in self.report['receipts']:
                receipt=self.report['receipts']['purchase']
                require(state.get('storage_purchase_operation')==receipt and state.get('storage_purchase_operations')==[receipt],
                    'Confirmed purchase receipt changed or another purchase appeared')
            if self.active:
                op=state.get('storage_purchase_operation') or {}
                if op.get('request_id')==self.report['intents']['purchase']['request_id'] and op.get('status') in ('rejected','unconfirmed','conflict'):
                    self.budget.terminal('purchase',op['status'])
        self.report['last_storage']={k:copy(state.get(k)) for k in ('storage_session',*RECEIPT_KEYS)}
        self.report['last_motion']=copy(state.get('latest'));self.save();return state

    def snapshot(self,name,state):
        self.report['steps'].append(dict(step=name,public=public(state,self.epoch,self.actor),
            storage={k:copy(state.get(k)) for k in ('storage_session',*RECEIPT_KEYS)},
            latest=copy(state.get('latest')),packet_counts=selection.counters(state)))
        self.save()

    def guard(self,route):
        req=route.request
        try:
            self.bounded();path=urlsplit(req.url).path;body=req.post_data_json if req.method=='POST' else None
            require(permitted(req.method,req.url,self.static,self.stage,self.owned,body),'Outside expansion allowlist')
            if req.method=='POST':
                require(not self.report['errors'],'Earlier browser error');unchanged(self.source,self.head);s=self.state()
                if path==LOGIN:self.preflight(s)
                else:self.inspect(s)
                if path==SELECT:require(body==lobby(s,self.epoch,self.roster),'Fresh slot0 selection required')
                if path==MOVE:
                    require(self.plan and body==dict(epoch=self.epoch,actors=self.plan['actors']) and s.get('pending') is None,'Exact normal canvas actor movement required')
                    current=self.page.evaluate(PLAN,dict(self.plan['next'],inFlight=True))
                    require(current and all(current.get(k)==self.plan[k] for k in ('epoch','map','actor','origin','next','actors'))
                        and 1<len(current['native'])<=7,'Current navigation or actor generation changed')
                if path in (OPEN,QUOTE,DETAIL,CLOSE,PURCHASE):
                    request(s,path,body,self.npc)
                    if path==PURCHASE:
                        require(self.report.get('purchase_cancel_zero_post') is True,'Preview cancellation evidence required')
                        same_contents(self.store_before,flow(s,self.npc,details=True))
                        self.report['intents']['purchase']=copy(body)
                        self.report['preimages']['purchase']=dict(public=public(s,self.epoch,self.actor),flow=flow(s,self.npc,details=True),counts=selection.counters(s))
                        self.active='purchase'
                if path==LOGOUT:require(body=={},'Normal logout body required')
                self.budget.claim(path,body)
                if path==LOGIN:self.owned=True;self.report['ended_offline']=False
                self.report['requests'].append(dict(method='POST',path=path,stage=self.stage,body=copy(body)))
            elif path in helper.READ_API:self.report['requests'].append(dict(method='GET',path=path,stage=self.stage))
            self.save();route.continue_()
        except BaseException as error:
            self.budget.poisoned=True;self.report['errors'].append(dict(source='blocked_request',stage=self.stage,error=safe_error(error)));self.save();route.abort()

    def response(self,reply):
        super().response(reply)
        if urlsplit(reply.url).path in (MOVE,OPEN,QUOTE,DETAIL,CLOSE,PURCHASE):
            self.report['responses'].append(dict(path=urlsplit(reply.url).path,status=reply.status,stage=self.stage))

    def walk(self):
        self.stage='move'
        for _ in range(160):
            self.bounded(); s=self.inspect(self.state())
            visible=[e for e in s['world']['entities'].values() if e.get('kind') == 5 and e.get('resource') == 89]
            self.report['npc_observations'].append(dict(entity_count=len(s['world']['entities']),candidates=copy(visible),counts=selection.counters(s)));self.save()
            if visible:
                n=npc_target(s); require(self.npc is None or n == self.npc,'Bound NPC changed'); self.npc=n
                try: npc_target(s,True); return
                except helper.HarnessFailure: pass
            else: require(self.npc is None,'Bound NPC disappeared')
            require(self.budget.counts.get(MOVE,0)<MAX_MOVES,'Movement budget exhausted')
            self.page.locator('#world').scroll_into_view_if_needed()
            goal=self.page.evaluate(reward.APPROACH,[134,137]); self.plan=self.page.evaluate(CLICK_PLAN,goal)
            if not self.plan: self.page.wait_for_timeout(100); continue
            if self.plan.get('arrived'):
                self.page.wait_for_timeout(100);continue
            counts=selection.counters(s); self.report['movement'].append(dict(plan=copy(self.plan),npc=copy(self.npc)))
            with self.page.expect_response(lambda r:r.url == ORIGIN+MOVE) as reply: self.page.mouse.click(**self.plan['click'])
            require(reply.value.status == 200,'Movement unknown; no retry')
            actors=copy(self.plan['actors']);old_motion={m['slot']:m for m in s['latest']}
            changed=[a for a in actors if old_motion[a['slot']]['target']!=a['target']]
            require(changed,'Movement must request a new target')
            s=self.wait(lambda s:movement_confirmed(s,actors,old_motion,counts))
            self.report['movement'][-1].update(changed_actors=changed,authoritative_latest=copy(s['latest']),public=public(s,self.epoch,self.actor),counts=selection.counters(s)); self.save()
            self.page.wait_for_function('()=>[worldPreview.sim.player,...worldPreview.sim.pets].every(a=>!a.route.length&&!a.action)&&!worldPreview.live.pending.size')
        require(False,'Bounded arrival wait exhausted')

    def read(self,kind,selector):
        self.stage=kind; before=selection.counters(self.state()); path='/api/storage/'+kind
        self.click(selector,path)
        s=self.wait(lambda s:not (s.get('storage_session') or {}).get('pending'))
        f=flow(s,self.npc)
        counts=selection.counters(s)
        require(counts.get('zone:send:247',0)-before.get('zone:send:247',0) == 1
            and counts.get('zone:receive:248',0)-before.get('zone:receive:248',0) == 1,'Actual read F7/F8 required')
        self.page.wait_for_function('()=>!storageUI.flight&&!storageUI.flow.pending&&!storageUI.uncertain')
        self.snapshot(kind,s); return s,f

    def transact(self,kind):
        require(kind=='purchase','Only purchase allowed')
        self.preview(kind); entry.Run.shot_panel(self,'#storage-panel',kind+'-preview.png')
        n=len([r for r in self.report['requests'] if r['method']=='POST']); counts=first.business_counts(self.state())
        self.page.locator('#storage-cancel').click()
        cancelled=self.inspect(self.state()); after_counts=first.business_counts(cancelled)
        after_posts=len([r for r in self.report['requests'] if r['method']=='POST'])
        require(after_posts == n and after_counts == counts
            and self.page.evaluate('()=>!storageUI.choice&&!storageUI.operationFlight&&!storageUI.busy'),'Cancel must send zero POST/game request')
        self.report[kind+'_cancel_zero_post']=True
        self.report.setdefault('cancellations',{})[kind]=dict(posts_before=n,posts_after=after_posts,counts_before=counts,counts_after=after_counts)
        self.snapshot(kind+'_preview_cancelled',cancelled); self.preview(kind)
        self.stage=kind; self.click('#storage-confirm',PURCHASE)
        s=self.wait(lambda s:(s.get('storage_purchase_operation') or {}).get('status') in ('confirmed','rejected','unconfirmed','conflict'))
        before=self.report['preimages'][kind]; intent=self.report['intents'][kind]
        op=confirmation(s,intent,before,before['counts'],self.npc); self.budget.terminal(kind,op['status'])
        self.report['receipts'][kind]=op; self.checkpoint=public(s,self.epoch,self.actor); self.active=None
        self.page.wait_for_function('id=>storageUI.operation?.request_id===id&&storageUI.operation.status==="confirmed"&&!storageUI.busy',arg=intent['request_id'])
        self.snapshot(kind+'_confirmed',s); entry.Run.shot_panel(self,'#storage-panel',kind+'-confirmed.png')
        return s

    def events(self):
        require(not self.page.evaluate('()=>window.t483Overflow===true'),'Original SSE overflow')
        rows=self.page.evaluate('()=>structuredClone(window.t483Events||[])')
        self.report['observed_events']=rows; self.save(); return rows

    def close_storage(self):
        self.stage='close'; counts=first.business_counts(self.state()); self.click('#storage-close',CLOSE)
        s=self.wait(lambda s:(s.get('storage_session') or {}).get('closed') is True)
        require(first.business_counts(s) == counts,'Local warehouse close sent game packet')
        self.snapshot('storage_closed',s)


    def show_storage(self):
        if self.page.locator('#storage-panel').is_hidden():
            self.page.locator('[data-panel-target="storage-panel"]').click()

    def details(self,state,f):
        for slot in sorted(f['state']['catalog']['items'],key=int):
            state,f=self.read('detail','#storage-items > div > button:first-child:text-matches("^槽 '+slot+' ·")')
        return state,flow(state,self.npc,details=True)

    def check_ui(self,state,closed=False):
        self.page.wait_for_function('e=>worldPreview.live.ready&&worldPreview.live.epoch===e&&storageUI.world===gameplay.world',arg=self.epoch)
        view=self.page.evaluate(UI_VIEW);self.report['ui'].append(dict(stage=self.stage,view=view));self.save()
        w=public(state,self.epoch,self.actor);ui={k:copy(view['world'][k]) for k in base.FIELDS}
        stable(w,ui)
        # Current vitals may advance while GET and SSE are read independently;
        # ownership and all non-vital assets must agree exactly.
        expected=state.get('storage_purchase_operation') or state.get('storage_operation')
        require(view['epoch']==self.epoch and view['ready'] is True and view['same_world'] is True
            and view['flow']==state['storage_session'] and view['operation']==expected and view['busy'] is False
            and view['content_hidden']==closed and view['confirm_disabled'] is True
            and view['role_name']=='arlen1707' and view['role_level']=='200'
            and f"{w['player']['gold']:,}" in view['gold'],'Normal UI/API projection differs')
        c=state['storage_session']['state']['catalog']
        require(view['item_rows']==(0 if closed else len(c['items']))
            and (closed or f"物品容量 {c['item_capacity']}" in view['summary'] and f"宠物容量 {c['pet_capacity']}" in view['summary']), 'Displayed catalog differs')
        if expected:
            text=('扩容扣款已确认' if expected.get('kind')=='storage_purchase' else '仓库与背包变更已确认') if expected.get('status')=='confirmed' else '不会重发'
            require(text in view['receipt_text'] and (not expected.get('prior_session') or view['receipt_text'].startswith('上次操作记录：')),'Original receipt not rendered')

    def normal(self):
        self.preflight(self.state());self.report['ended_offline']=True
        from playwright.sync_api import sync_playwright
        self.playwright=sync_playwright().start()
        self.browser=self.playwright.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True,timeout=15000,args=['--disable-background-networking'])
        self.report['browser']=dict(version=self.browser.version,executable='Google Chrome')
        context=self.browser.new_context(viewport={'width':1440,'height':1100},service_workers='block');context.route('**/*',self.guard)
        context.route_web_socket('**/*',lambda ws:(self.report['errors'].append(dict(source='blocked_websocket')),ws.close()))
        self.page=context.new_page();self.page.set_default_timeout(10000)
        self.page.on('pageerror',lambda e:self.report['errors'].append(dict(source='pageerror',error=safe_error(e))))
        self.page.on('response',self.response);self.page.goto(ORIGIN+'/',wait_until='domcontentloaded')
        self.page.wait_for_function('()=>!!window.selfEvasionUI&&!!window.storageUI&&!!window.characterSelectionUI')
        self.stage='login';self.click('#character-login',LOGIN);s=self.wait(lambda s:s.get('phase')=='selecting')
        self.identity=lobby(s,self.epoch);self.roster=copy(s['character_selection']['characters'])
        self.report.update(listed_full_rows=self.roster,protected_full_rows=[copy(r) for r in self.roster if r['slot']!=0])
        self.page.wait_for_function('id=>characterSelectionUI.valid&&characterSelectionUI.selection?.selection_id===id',arg=self.identity['selection_id'])
        self.stage='select';self.page.locator('#character-selection input[type="radio"][value="0"]').check()
        with self.page.expect_response(lambda r:r.url==ORIGIN+SELECT) as reply:
            self.page.locator('#character-selection').get_by_role('button',name='进入游戏',exact=True).click()
        require(reply.value.status==200,'Selection unknown; never retry')
        s=self.wait(lambda s:s.get('ready') is True and all(s.get('world',{}).get(k) is True for k in base.FIELDS[-3:]))
        self.baseline=public(s,self.epoch);self.actor=self.baseline['player']['entity_id'];self.checkpoint=copy(self.baseline)
        require(self.baseline['player']['gold']>=PRICE,'Current GP insufficient; never switch roles')
        self.old_receipts={k:copy(s.get(k)) for k in RECEIPT_KEYS}
        require(s.get('storage_operations')==s.get('storage_purchase_operations')==[]
            and all(s.get(k) is None or s[k].get('prior_session') is True for k in ('storage_operation','storage_purchase_operation')),'Unexpected current economic receipt')
        self.report['entry_receipts']=copy(self.old_receipts);self.snapshot('fresh_complete_slot0_baseline',s)
        self.page.wait_for_function('e=>worldPreview.live.ready&&worldPreview.live.epoch===e&&storageUI.world===gameplay.world',arg=self.epoch)
        self.page.evaluate(OBSERVE);self.walk();self.snapshot('actual_near_NPC89',self.inspect(self.state()))
        entry.Run.shot_panel(self,'#world','01-arrival.png')
        self.show_storage();self.page.locator('#storage-list').select_option(self.npc['key'])
        s,f=self.read('open','#storage-open');catalog(f,40);s,f=self.details(s,f);catalog(f,40,details=True)
        self.store_before=copy(f);self.report['warehouse_before']=copy(f);self.check_ui(s)
        s,f=self.read('quote','#storage-quote');catalog(f,40,details=True)
        require((f.get('quote') or {}).get('current_state')==3 and f['quote']['price']==PRICE,'Actual state3/500000 quote required')
        self.transact('purchase')
        s,f=self.read('open','#storage-open');catalog(f,50);s,f=self.details(s,f);catalog(f,50,details=True)
        same_contents(self.store_before,f);self.report['warehouse_after']=copy(f)
        self.check_ui(s);self.snapshot('explicit08_new50_contents_unchanged',s)
        entry.Run.shot_panel(self,'#storage-panel','04-explicit-new50.png')
        events=self.events();op=self.report['receipts']['purchase']
        require(len([e for e in events if e.get('epoch')==self.epoch and e.get('operation')==op])==1,'Unique original confirmed purchase SSE required')
        self.stage='refresh';n=len([r for r in self.report['requests'] if r['method']=='POST'])
        counts=first.business_counts(s);transport=copy(s['transport']);receipts={k:copy(s.get(k)) for k in RECEIPT_KEYS};old_flow=copy(s['storage_session'])
        self.page.reload(wait_until='domcontentloaded')
        self.page.wait_for_function('e=>window.selfEvasionUI&&window.worldPreview?.live.ready&&worldPreview.live.epoch===e&&window.storageUI?.world===window.gameplay?.world',arg=self.epoch)
        self.page.wait_for_timeout(500);s=self.inspect(self.state());self.check_ui(s)
        after=len([r for r in self.report['requests'] if r['method']=='POST'])
        require(after==n and first.business_counts(s)==counts and s['transport']==transport and s['transport']['zone_connections']==1
            and {k:s.get(k) for k in RECEIPT_KEYS}==receipts and s['storage_session']==old_flow,'Hard reload changed connection, receipts or business')
        self.report.update(refresh_zero_post=True,refresh_same_connection=True,normal_ui_matches=True,
            refresh_budget=dict(posts_before=n,posts_after=after,counts_before=counts,counts_after=first.business_counts(s),transport_before=transport,transport_after=copy(s['transport'])))
        self.snapshot('hard_reload_automatic_GET_SSE',s);self.show_storage()
        entry.Run.shot_panel(self,'#storage-panel','05-reloaded-new50.png')
        self.close_storage();self.check_ui(self.inspect(self.state()),True)
        self.stage='logout';self.click('#live-disconnect',LOGOUT);ended=self.state()
        self.report['closes'].append(base.validate_closed(ended,self.epoch,1));self.owned=False;self.report['ended_offline']=True
        audit(ended,self.budget,True);self.report['status']='observed'

    def cleanup(self):
        current=self.state()
        if helper.is_offline(current):
            zones=(current.get('transport',{}).get('last_close') or {}).get('roles',[]).count('zone')
            require(zones in (0,1),'Unknown close ownership');return base.validate_closed(current,self.epoch,zones)
        return base.cleanup_logout(self.opener,self.state,self.epoch,self.budget,self.post_record)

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
                    self.report['closes'].append(self.cleanup())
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
            self.report.update(post_counts=self.budget.counts,finished_utc=datetime.now(timezone.utc).isoformat())
            if self.report['status']=='observed':
                try:validate_report(self.report)
                except BaseException as error:self.report.update(status='failed',final_validation_error=safe_error(error))
            self.save()
            print(json.dumps({k:self.report.get(k) for k in ('status','ended_offline','root_action_required')}))
        return 0 if self.report['status'] == 'observed' else 1



def validate_report(r):
    require(r['ended_offline'] is True and not r['errors'] and r['source_hashes_stable'] is True and r['assets_stable'] is True
        and r['refresh_zero_post'] is True and r['refresh_same_connection'] is True and r['normal_ui_matches'] is True
        and r['purchase_cancel_zero_post'] is True and r['persistence_verified'] is False,'Incomplete normal expansion acceptance')
    paths=[x['path'] for x in r['requests'] if x['method']=='POST']
    expected=[LOGIN,SELECT]+[MOVE]*len(r['movement'])+[OPEN]+[DETAIL]*len(r['warehouse_before']['state']['catalog']['items'])
    expected += [QUOTE,PURCHASE,OPEN]+[DETAIL]*len(r['warehouse_after']['state']['catalog']['items'])+[CLOSE,LOGOUT]
    require(paths==expected and r['post_counts'].get(PURCHASE)==1 and r['post_counts'].get(OPEN)==2,'Exact single-purchase request sequence required')
    f7=sum(r['post_counts'].get(p,0) for p in (OPEN,QUOTE,DETAIL,PURCHASE))
    require(r['final_packet_counts'].get('zone:send:247')==f7,'All F7 must classify as directory/quote/detail/unique purchase')
    r['f7_classification']={p:r['post_counts'].get(p,0) for p in (OPEN,QUOTE,DETAIL,PURCHASE)}
    require(STATIC<=r['assets'].keys() and any(x['path']=='/api/events' and x['status']==200 and x['stage']=='refresh' for x in r['responses'])
        and all(any(x['method']=='GET' and x['path']==p and x['stage']=='refresh' for x in r['requests']) for p in ('/api/config','/api/state','/api/events')),
        'Actual HTTP/static/automatic reload GET/SSE evidence required')
    catalog(r['warehouse_before'],40,details=True);catalog(r['warehouse_after'],50,details=True)
    same_contents(r['warehouse_before'],r['warehouse_after'])

def fresh_output(value):
    path=ROOT/value; require(not any(p.is_symlink() for p in (path,*path.parents)),'Output symlink refused')
    out=path.resolve()
    require(out.parent == ROOT/'var' and re.fullmatch('t483-[A-Za-z0-9_-]+',out.name) and not out.exists(),'Fresh dedicated output required; retain failures')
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
            (not args.fresh_start and type(args.expected_close_epoch) is int and args.expected_close_epoch == args.expected_offline_epoch-1
             and args.expected_zone_connections in (0,1))), 'Explicit execute/root lease/offline runtime attestations required')
    source,head=hashes(),selection.commit(); require(head == args.source_commit and digest(source) == args.source_digest,'Frozen source mismatch')
    tracked=base.tree_sources(source,head); require(set(OWN) <= tracked.keys(),'Committed driver required')
    loaded=base.tree_sources(source,args.loaded_gateway_commit,gateway_only=True)
    out=fresh_output(args.output); out.mkdir()
    run=Run(args,source,head,loaded,out)
    run.report['tool_tracked_tree_sha256']=tracked; return run.execute()


if __name__ == '__main__':
    try: raise SystemExit(main())
    except Exception as error:
        print(json.dumps(dict(status='failed',failed_stage='preflight',error=safe_error(error)))); raise SystemExit(1)
