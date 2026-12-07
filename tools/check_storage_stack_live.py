"""T499 root-only normal Chrome slot2 quantity roundtrip. Import/help/digest offline.
Exactly deposit2/deposit3/withdraw1/withdraw4; unknown stops, no retry/purchase.
No SQL, credentials, service/process control, synthetic results or fault injection.
"""
from datetime import datetime, timezone
import base64
import hashlib
import json
from pathlib import Path
import re
import sys
import time
import types
from urllib.parse import urlsplit

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import check_storage_live as storage
import check_storage_reentry as reentry
sys.path.pop(0)
base,entry,selection,helper,first=storage.base,storage.entry,storage.selection,storage.helper,storage.first
reward=storage.reward
require,copy,digest,safe_error,ORIGIN=storage.require,storage.copy,storage.digest,storage.safe_error,storage.ORIGIN
LOGIN,SELECT,LOGOUT,MOVE=storage.LOGIN,storage.SELECT,storage.LOGOUT,storage.MOVE
OPEN,CLOSE,ITEM=storage.OPEN,storage.CLOSE,storage.ITEM
POSTS=(LOGIN,SELECT,MOVE,OPEN,ITEM,CLOSE,LOGOUT)
OWN=('tools/check_storage_stack_live.py','tests/unit/test_storage_stack_live_driver.py','docs/tasks/T499-storage-stack-browser.md')
PRIOR='docs/evidence/t482-withdraw-01/report.json'
PROFILE='docs/evidence/t494-storage-stack-profile-01.json'
PINNED={PRIOR:'78f7899a42af72c959ad2c1805f031a643aca7a3d06363cd6fad72e17990b3f4',
        PROFILE:'a8f001a9a8fb9b5b9694c513e39afae25f97f16a95b8890139bbe76296718364'}
STATIC=reentry.STATIC
RECEIPT_KEYS=reentry.RECEIPT_KEYS
MAX_MOVES=16
PLAN,CLICK_PLAN=storage.PLAN,storage.CLICK_PLAN
# Require real movement even when current66 is already near NPC84.
APPROACH=reward.APPROACH.replace("if(!v.nav.walkable({x,y}))continue;", "if(x===p.x&&y===p.y||!v.nav.walkable({x,y}))continue;")
# name, direction, quantity, before bag/store, after bag/store
STEPS=(('deposit2','deposit',2,10,0,8,2),('deposit3','deposit',3,8,2,5,5),
       ('withdraw1','withdraw',1,5,5,6,4),('withdraw4','withdraw',4,6,4,10,0))
CAPABILITIES={str(r):dict(open=True,map=m,item_ids=[5904,8115],stack_limits={'8115':999}) for r,m in ((84,'057'),(89,'111'))}
flow=storage.flow


def hashes():
    result=storage.hashes()
    # Freeze all actual local helper modules, including spec-loaded dependencies.
    seen=set(); pending=[storage,reentry]
    while pending:
        module=pending.pop()
        if id(module) in seen: continue
        seen.add(id(module)); file=getattr(module,'__file__',None)
        if not file: continue
        path=Path(file).resolve()
        if not path.is_relative_to(ROOT): continue
        if path.suffix=='.py': result[path.relative_to(ROOT).as_posix()]=hashlib.sha256(base.read_regular(path)).hexdigest()
        pending.extend(v for v in vars(module).values() if isinstance(v,types.ModuleType))
    for name in (*OWN,*PINNED): result[name]=hashlib.sha256(base.read_regular(ROOT/name)).hexdigest()
    require(all(result[n]==sha for n,sha in PINNED.items()),'Pinned T482/T494 evidence changed')
    return result


def unchanged(source,head):
    require(hashes()==source and selection.commit()==head,'Frozen sources changed')


def prior():
    for name,sha in PINNED.items(): require(hashlib.sha256(base.read_regular(ROOT/name)).hexdigest()==sha,'Pinned evidence changed')
    r=json.loads(base.read_regular(ROOT/PRIOR)); p=json.loads(base.read_regular(ROOT/PROFILE))
    require(r['ended_offline'] is True and r['normal_close_verified'] is True and r['source_hashes_stable'] is True
        and r['actual_game_server'] is True and r['synthetic_events'] is False,'Real normally closed T482 required')
    require(all(p[k] is True for k in ('configuration_eligible','inspection_complete','console_logged_out'))
        and p['configuration']['observed_row']==[8115,4,999,0,0,262,0,0],'Exact completed T494 profile required')
    rows=[s for s in r['steps'] if s['step']=='before_normal_close' and s['complete'] is True]
    require(len(rows)==1,'Unique complete T482 reference required')
    return copy(rows[0]['public'])


def lobby(state,epoch,original=None):
    rows=(state.get('character_selection') or {}).get('characters')
    require(type(rows) is list and len(rows)==3 and [r.get('slot') for r in rows]==[0,1,2],'Full three-role roster required')
    if original is not None: require(rows==original,'Full current roster changed before selection')
    return first.growth.lobby(state,epoch,rows[:2])


def ordinary(slot,count):
    return dict(slot=slot,item=8115,count=count,option=0,option_level=0,duration=0,synergy=0,synergy_level=0)


def public(state,epoch,actor=None):
    v=storage.public(state,epoch,actor); p=v['player']
    require(p['gold']==9000 and p.get('effects')==[] and p['stats'][10]==22 and 0<=p['stats'][11]<=p['stats'][13]
        and v['skills']==[dict(skill=1,level=1,allocated_sp=4)] and v['skill_points']==1
        and len(v['inventory']['pocket'])==12 and storage.ordinary(v['inventory']['pocket'].get('3'),3),'Dedicated slot2 assets differ')
    return v


def stable(before,after,*,item=False,historical=False):
    if historical:
        a,b=storage.evasion.selected(before),storage.evasion.selected(after)
    else:
        a,b=copy(before),copy(after)
        for v in (a,b): v.pop('epoch',None); v['player'].pop('cell',None)
    for v in (a,b):
        v['player']['stats'][11]=0
        if item:
            r=v['inventory']['pocket'].get('2')
            require(type(r) is dict and type(r.get('count')) is int and 1<=r['count']<=10 and r==ordinary(2,r['count'])
                and not any(x['item']==8115 for k,x in v['inventory']['pocket'].items() if k!='2'),'Target slot/type/attributes changed')
            v['inventory']['pocket'].pop('2')
    require(digest(a)==digest(b),'Non-target assets or identity changed')

def npc_target(state, near=False):
    rows = [e for e in state['world']['entities'].values() if e.get('kind') == 5 and e.get('resource') == 84]
    require(len(rows) == 1, 'Unique actual kind5 NPC84 required')
    n = rows[0]
    require(type(n.get('id')) is int and 0 <= n['id'] < 64 and n.get('key') == f"5:{n['id']}"
        and n.get('cell') == [72,82] and n.get('status') != 1, 'Actual configured NPC84 differs')
    require(state.get('storage_capabilities') == CAPABILITIES, 'Exact current storage capability whitelist required')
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


def endpoints(state,npc,bag,store):
    f=flow(state,npc,details=True); s=f['state']; records={'0':ordinary(0,store)} if store else {}
    catalog=dict(unowned=0,pet_capacity=60,pets={},item_capacity=60,items={k:{f:r[f] for f in ('slot','item','count')} for k,r in records.items()},stored_gold=4200000000)
    require(s['catalog']==catalog and s['item_details']==records,'Exact60/60 warehouse endpoints required')
    pocket=state['world']['inventory']['pocket']
    require(pocket.get('2')==ordinary(2,bag) and [k for k,r in pocket.items() if r['item']==8115]==['2'],'Exact bag2 target stack required')
    return f


class Budget:
    def __init__(self):
        self.used=set(); self.counts={}; self.ids=set(); self.confirmed=set(); self.poisoned=False

    def claim(self,path,body=None):
        body=body or {}; key='close' if path in (LOGOUT,entry.CANCEL) else path
        require(path in POSTS or path==entry.CANCEL,'Forbidden POST')
        require('close' not in self.used,'Close already attempted')
        if key!='close':
            require(not self.poisoned,'Unknown/rejected result; cleanup only')
            if path==LOGIN: require(not self.used,'Login never retries')
            elif path==SELECT: require(self.used=={LOGIN},'Selection never retries')
            else: require(SELECT in self.used,'Selection required')
            require(self.counts.get(path,0)<{LOGIN:1,SELECT:1,MOVE:MAX_MOVES,OPEN:1,ITEM:4,CLOSE:1}[path],'Attempt budget exhausted')
            if path==MOVE: require(OPEN not in self.used,'No movement after directory')
            if path in (ITEM,CLOSE): require(OPEN in self.used,'Directory required')
            if path==ITEM:
                i=self.counts.get(ITEM,0); name,direction,qty,*_=STEPS[i]
                require(len(self.confirmed)==i and (body.get('direction'),body.get('quantity'))==(direction,qty),'Only next confirmed-chain transfer allowed')
            if path in (OPEN,ITEM):
                rid=first.request_id(body); require(rid not in self.ids,'Request ID reused'); self.ids.add(rid)
        self.used.add(key); self.counts[key]=self.counts.get(key,0)+1

    def terminal(self,name,status):
        if status!='confirmed': self.poisoned=True
        require(status=='confirmed','Unknown/rejected result; cleanup only')
        i=len(self.confirmed)
        require(i<len(STEPS) and name==STEPS[i][0] and self.counts.get(ITEM)==i+1,'Unexpected confirmation order')
        self.confirmed.add(name)


def permitted(method,url,static,stage,owned,body=None):
    if method=='POST' and urlsplit(url).path not in POSTS: return False
    return storage.permitted(method,url,static,stage,owned,body)


def request(state,path,body,npc,step=None):
    require(npc_target(state,True)==npc,'Bound NPC changed')
    if path==OPEN:
        expected=dict(epoch=state['epoch'],request_id=first.request_id(body),npc_key=npc['key'],expected_resource=84)
    elif path==CLOSE:
        f=flow(state,npc,details=True); expected=dict(epoch=state['epoch'],session_id=f['session_id'])
    else:
        require(path==ITEM and step in STEPS,'Only planned quantity transfer allowed')
        _,direction,quantity,bag,store,*_=step; f=endpoints(state,npc,bag,store); slot=2 if direction=='deposit' else 0
        source=state['world']['inventory']['pocket'] if direction=='deposit' else f['state']['item_details']
        expected=dict(epoch=state['epoch'],request_id=first.request_id(body),session_id=f['session_id'],generation=f['generation'],revision=f['state']['revision'],
            direction=direction,source_slot=slot,quantity=quantity,expected_source=source[str(slot)])
    require(digest(body)==digest(expected),'Exact current quantity intent required')
    return copy(expected)


def confirmation(state,intent,before,npc,step):
    name,direction,qty,bag,store,after_bag,after_store=step
    op=state.get('storage_operation') or {}; counts=selection.counters(state); old=before['counts']
    require(op.get('status')=='confirmed' and not op.get('prior_session') and op.get('kind')=='storage_item'
        and all(op.get(k)==intent[k] for k in ('epoch','request_id','session_id','generation','direction','source_slot','quantity','expected_source'))
        and op.get('source_observed') is True and op.get('destination_observed') is True and op.get('item')==8115
        and type(op.get('target_slot')) is int and op['target_slot']==(0 if direction=='deposit' else 2),'Matching exact dual-domain receipt required')
    require(counts.get('zone:send:247',0)-old.get('zone:send:247',0)==1
        and counts.get('zone:receive:248',0)>old.get('zone:receive:248',0)
        and counts.get('zone:receive:133',0)>old.get('zone:receive:133',0),'Unique F7 and actual85/F8 required')
    now=public(state,intent['epoch']); stable(before['public'],now,item=True); f=endpoints(state,npc,after_bag,after_store)
    expected=copy(before['public']['inventory']); expected['pocket']['2']=ordinary(2,after_bag)
    require(now['inventory']==expected and bag+store==after_bag+after_store==10,'Exact inventory and conserved total required')
    require(all(f[k]==before['flow'][k] for k in ('session_id','generation','npc_key','resource')),'Warehouse binding changed')
    return copy(op)


def movement_confirmed(state,actor,old,before):
    rows=[m for m in state['latest'] if m.get('slot')==0]
    if len(rows)!=1: return False
    m=rows[0]
    return (state.get('pending') is None and actor['target']!=old['target'] and m.get('target')==actor['target']
        and m.get('generation')==actor['generation'] and m.get('received_ms',0)>old['received_ms']
        and m.get('position_valid') is True and not m.get('position_requires_resync')
        and selection.counters(state).get('zone:receive:117',0)>before.get('zone:receive:117',0))


def audit(state,budget,ready=False):
    counts=storage.audit(state,budget,ready)
    if ready: require(counts.get('zone:receive:102')==counts.get('zone:receive:104')==1 and counts.get('zone:receive:103')==6,'One fresh entry/six complete pets required')
    return counts


class Run(storage.Run):
    def __init__(self,*args,reference):
        super().__init__(*args,reference=reference,protected=None)
        self.budget=Budget(); self.roster=None; self.step=None
        self.report.update(tool='T499',prior_evidence_sha256=PINNED,ui=[],limits=[
            'One explicit slot2 login, 1..16 normal canvas moves, one fresh08, four unique quantity transfers.',
            'No purchase/quote/reward/revival/fault/SQL/credentials/process control. Unknown stops business; cleanup only.',
            'Same-entry full assets frozen except movement and natural own MP; type1 pocket8326 duration10800 exact.',
            'Hard reload GET/SSE is same-connection recovery, not economic disconnect or SQL persistence.',
            'Loaded gateway source independently attested by root; HTTP hashes prove served bytes only.'])

    def inspect(self,state):
        entry.owner(state,self.epoch); self.report['packet_counts']=audit(state,self.budget,state.get('ready') is True)
        require(state.get('connected') is True and state.get('phase') not in ('failed','reconnecting'),'Connection changed; cleanup only')
        if state.get('ready') and all(state.get('world',{}).get(k) is True for k in base.FIELDS[-3:]):
            value=public(state,self.epoch,self.actor); self.report['last_public']=value
            if self.checkpoint is not None: stable(self.checkpoint,value,item=self.active is not None)
            require(not (state.get('storage_session') or {}).get('uncertain'),'Warehouse unknown; cleanup only')
            if self.active:
                op=state.get('storage_operation') or {}
                if op.get('request_id')==self.report['intents'][self.active]['request_id'] and op.get('status') in ('rejected','unconfirmed','conflict'):
                    self.budget.terminal(self.active,op['status'])
        self.save(); return state

    def guard(self,route):
        req=route.request
        try:
            self.bounded(); path=urlsplit(req.url).path; body=req.post_data_json if req.method=='POST' else None
            require(permitted(req.method,req.url,self.static,self.stage,self.owned,body),'Outside quantity driver allowlist')
            if req.method=='POST':
                require(not self.report['errors'],'Earlier browser error'); unchanged(self.source,self.head); s=self.state()
                if path==LOGIN: self.preflight(s)
                else: self.inspect(s)
                if path==SELECT: require(body==lobby(s,self.epoch,self.roster),'Exact fresh slot2 selection required')
                if path==MOVE:
                    require(self.plan and body==dict(epoch=self.epoch,actors=self.plan['actors']) and s.get('pending') is None,'Exact normal canvas movement required')
                    current=self.page.evaluate(PLAN,dict(self.plan['next'],inFlight=True))
                    require(current and all(current.get(k)==self.plan[k] for k in ('epoch','map','actor','origin','next','actors')) and 1<len(current['native'])<=7,'Current navigation changed')
                if path in (OPEN,CLOSE,ITEM):
                    request(s,path,body,self.npc,self.step)
                    if path==ITEM:
                        require(self.report.get('invalid_cancel_zero_post') is True,'Invalid/cancel player evidence required')
                        name=self.step[0]; self.report['intents'][name]=copy(body)
                        self.report['preimages'][name]=dict(public=public(s,self.epoch,self.actor),flow=flow(s,self.npc,details=True),counts=selection.counters(s))
                        self.active=name
                if path==LOGOUT: require(body=={},'Normal logout body required')
                self.budget.claim(path,body)
                if path==LOGIN: self.owned=True; self.report['ended_offline']=False
                self.report['requests'].append(dict(method='POST',path=path,stage=self.stage,body=copy(body)))
            elif path in helper.READ_API: self.report['requests'].append(dict(method='GET',path=path,stage=self.stage))
            self.save(); route.continue_()
        except BaseException as error:
            self.budget.poisoned=True; self.report['errors'].append(dict(source='blocked_request',stage=self.stage,error=safe_error(error))); self.save(); route.abort()

    def walk(self):
        self.stage='move'
        for _ in range(160):
            self.bounded(); s=self.inspect(self.state())
            rows=[e for e in s['world']['entities'].values() if e.get('kind')==5 and e.get('resource')==84]
            if rows:
                n=npc_target(s); require(self.npc is None or n==self.npc,'Bound NPC changed'); self.npc=n
                if self.report['movement']:
                    try: npc_target(s,True); return
                    except helper.HarnessFailure: pass
            else: require(self.npc is None,'Bound NPC disappeared')
            require(self.budget.counts.get(MOVE,0)<MAX_MOVES,'Movement budget exhausted')
            self.page.locator('#world').scroll_into_view_if_needed()
            goal=self.page.evaluate(APPROACH,[72,82]); self.plan=self.page.evaluate(CLICK_PLAN,goal)
            if not self.plan or self.plan.get('arrived'): self.page.wait_for_timeout(100); continue
            require(len(self.plan['actors'])==1 and self.plan['actors'][0]['slot']==0,'Only undeployed slot2 move allowed')
            counts=selection.counters(s); old=next(m for m in s['latest'] if m['slot']==0); actor=self.plan['actors'][0]
            self.report['movement'].append(dict(plan=copy(self.plan),before_motion=copy(old),counts_before=counts))
            with self.page.expect_response(lambda r:r.url==ORIGIN+MOVE) as reply: self.page.mouse.click(**self.plan['click'])
            require(reply.value.status==200,'Movement unknown; never retry')
            s=self.wait(lambda s:movement_confirmed(s,actor,old,counts))
            self.report['movement'][-1].update(authoritative_latest=copy(s['latest']),counts=selection.counters(s)); self.save()
            self.page.wait_for_function('()=>!worldPreview.sim.player.route.length&&!worldPreview.sim.player.action&&!worldPreview.live.pending.size')
        require(False,'Bounded movement wait exhausted')

    def preview(self,step):
        self.stage='preview'; _,kind,qty,*_=step
        if kind=='deposit': self.page.locator('#storage-deposit').get_by_role('button',name=re.compile('背包槽 2）')).click()
        else:
            line=self.page.locator('#storage-items > div').filter(has=self.page.get_by_role('button',name=re.compile('^槽 0 ·')))
            line.get_by_role('button',name='取回',exact=True).click()
        self.page.wait_for_function('k=>storageUI.choice?.kind===k',arg=kind)
        self.page.locator('#storage-quantity').fill(str(qty))
        self.page.wait_for_function('q=>storageUI.choice?.body.quantity===q&&!document.getElementById("storage-confirm").disabled',arg=qty)

    def post_count(self): return sum(r['method']=='POST' for r in self.report['requests'])

    def cancel_check(self):
        self.preview(STEPS[0]); n=self.post_count(); counts=first.business_counts(self.state()); baseline=self.inspect(self.state())
        for value in ('0','11','1.5',''):
            self.page.locator('#storage-quantity').fill(value)
            require(self.page.locator('#storage-confirm').is_disabled() and self.page.locator('#storage-quantity-error').inner_text(),'Invalid input must disable confirmation with feedback')
        self.page.locator('#storage-cancel').click(); s=self.inspect(self.state())
        stable(public(baseline,self.epoch),public(s,self.epoch))
        require(self.post_count()==n and first.business_counts(s)==counts and s['storage_session']==baseline['storage_session']
            and self.page.evaluate('()=>!storageUI.choice&&!storageUI.operationFlight&&!storageUI.busy'),'Invalid editing/cancel must send zero business')
        self.report.update(invalid_cancel_zero_post=True,cancel_budget=dict(posts_before=n,posts_after=self.post_count(),counts_before=counts,counts_after=first.business_counts(s)))
        self.snapshot('invalid_inputs_cancelled_zero_POST',s)

    def transact(self,step):
        self.step=step; name,kind,*_=step; self.preview(step); self.stage=kind; self.click('#storage-confirm',ITEM)
        rid=self.report['intents'][name]['request_id']
        s=self.wait(lambda s:(s.get('storage_operation') or {}).get('request_id')==rid and s['storage_operation'].get('status') in ('confirmed','rejected','unconfirmed','conflict'))
        op=confirmation(s,self.report['intents'][name],self.report['preimages'][name],self.npc,step)
        self.budget.terminal(name,op['status']); self.report['receipts'][name]=op
        self.checkpoint=public(s,self.epoch,self.actor); self.active=None
        self.page.wait_for_function('id=>storageUI.operation?.request_id===id&&storageUI.operation.status==="confirmed"&&!storageUI.busy',arg=rid)
        self.check_ui(s); self.snapshot(name+'_confirmed',s); entry.Run.shot_panel(self,'#storage-panel',name+'-confirmed.png')
        return s

    def check_ui(self,state,closed=False):
        view=self.page.evaluate(reentry.UI_VIEW); self.report['ui'].append(dict(stage=self.stage,view=view)); self.save()
        stable(public(state,self.epoch,self.actor),dict({k:copy(view['world'][k]) for k in base.FIELDS},epoch=self.epoch))
        require(view['epoch']==self.epoch and view['ready'] is True and view['same_world'] is True and not view['busy']
            and view['flow']==state['storage_session'] and view['operation']==state.get('storage_operation')
            and view['content_hidden']==closed and view['confirm_disabled'] is True
            and view['role_name']=='1707120702' and view['role_level']=='6' and '9,000' in view['gold'],'Normal quantity UI/API differ')
        bag=[{k:r[k] for k in ('slot','item','count')} for _,r in sorted(state['world']['inventory']['pocket'].items(),key=lambda row:int(row[0]))]
        require(view['bag']==bag and view['item_rows']==(0 if closed else len(state['storage_session']['state']['catalog']['items'])),'Normal rendered endpoints differ')
        if (state.get('storage_operation') or {}).get('status')=='confirmed': require('仓库与背包变更已确认' in view['receipt_text'],'Confirmed result text absent')

    def normal(self):
        self.preflight(self.state()); self.report['ended_offline']=True
        from playwright.sync_api import sync_playwright
        self.playwright=sync_playwright().start()
        self.browser=self.playwright.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True,timeout=15000,args=['--disable-background-networking'])
        self.report['browser']=dict(version=self.browser.version,executable='Google Chrome')
        context=self.browser.new_context(viewport={'width':1440,'height':1100},service_workers='block'); context.route('**/*',self.guard)
        context.route_web_socket('**/*',lambda ws:(self.report['errors'].append(dict(source='blocked_websocket')),ws.close()))
        self.page=context.new_page(); self.page.set_default_timeout(10000)
        self.page.on('pageerror',lambda e:self.report['errors'].append(dict(source='pageerror',error=safe_error(e))))
        self.page.on('response',self.response); self.page.goto(ORIGIN+'/',wait_until='domcontentloaded')
        self.page.wait_for_function('()=>!!window.storageUI&&!!window.worldPreview&&!!window.characterSelectionUI')
        self.stage='login'; self.click('#character-login',LOGIN); s=self.wait(lambda s:s.get('phase') == 'selecting')
        self.identity=lobby(s,self.epoch); self.roster=copy(s['character_selection']['characters']); self.report['protected_full_rows']=copy(self.roster[:2])
        self.report['listed_full_rows']=copy(s['character_selection']['characters'])
        self.page.wait_for_function('id=>characterSelectionUI.valid&&characterSelectionUI.selection?.selection_id===id',arg=self.identity['selection_id'])
        self.stage='select'; self.page.locator('#character-selection input[type="radio"][value="2"]').check()
        with self.page.expect_response(lambda r:r.url == ORIGIN+SELECT) as reply: self.page.locator('#character-selection').get_by_role('button',name='进入游戏',exact=True).click()
        require(reply.value.status == 200,'Selection unknown; never retry')
        s=self.wait(lambda s:s.get('ready') is True and all(s.get('world',{}).get(k) is True for k in base.FIELDS[-3:]))
        self.baseline=public(s,self.epoch); self.actor=self.baseline['player']['entity_id']; stable(self.reference,self.baseline,historical=True)
        self.checkpoint=copy(self.baseline); self.report['actual_entry_cell']=copy(self.baseline['player']['cell'])
        self.report['entry_receipts']={k:copy(s.get(k)) for k in RECEIPT_KEYS}
        require(all(not rows for rows in (s.get('storage_operations'),s.get('storage_purchase_operations')))
            and all(s.get(k) is None or s[k].get('prior_session') is True for k in ('storage_operation','storage_purchase_operation')),'Unexpected current economic receipt')
        self.snapshot('fresh_slot2_full_baseline',s)
        self.page.wait_for_function('e=>worldPreview.live.ready&&worldPreview.live.epoch===e&&storageUI.world===gameplay.world',arg=self.epoch)
        self.page.evaluate(storage.OBSERVE); self.walk(); self.snapshot('actual75_near_NPC84',self.inspect(self.state()))
        entry.Run.shot_panel(self,'#world','01-arrival.png')
        self.page.locator('[data-panel-target="storage-panel"]').click(); self.page.locator('#storage-list').select_option(self.npc['key'])
        s,f=self.read('open','#storage-open'); endpoints(s,self.npc,10,0); self.report['warehouse_before']=copy(f)
        self.cancel_check()
        for step in STEPS: s=self.transact(step)
        stable(self.baseline,public(s,self.epoch)); self.report['warehouse_after']=endpoints(s,self.npc,10,0)
        events=self.events()
        for op in self.report['receipts'].values():
            require(len([e for e in events if e.get('epoch')==self.epoch and e.get('operation')==op])==1,'Unique original confirmed SSE receipt required')
        self.stage='refresh'; n=self.post_count(); counts=first.business_counts(s); transport=copy(s['transport'])
        receipts={k:copy(s.get(k)) for k in RECEIPT_KEYS}; old_flow=copy(s['storage_session'])
        self.page.reload(wait_until='domcontentloaded')
        self.page.wait_for_function('e=>window.worldPreview?.live.ready&&worldPreview.live.epoch===e&&window.storageUI?.world===window.gameplay?.world',arg=self.epoch)
        self.page.wait_for_timeout(500); s=self.inspect(self.state()); self.check_ui(s)
        require(self.post_count()==n and first.business_counts(s)==counts and s['transport']==transport and s['transport']['zone_connections']==1
            and {k:s.get(k) for k in RECEIPT_KEYS}==receipts and s['storage_session']==old_flow,'Hard reload changed connection/receipts/business')
        self.report.update(refresh_zero_post=True,refresh_same_connection=True,normal_ui_matches=True,
            refresh_budget=dict(posts_before=n,posts_after=self.post_count(),counts_before=counts,counts_after=first.business_counts(s),transport_before=transport,transport_after=copy(s['transport'])))
        self.snapshot('hard_reload_automatic_GET_SSE',s)
        if self.page.locator('#storage-panel').is_hidden(): self.page.locator('[data-panel-target="storage-panel"]').click()
        self.close_storage(); self.check_ui(self.inspect(self.state()),True)
        self.stage='logout'; self.click('#live-disconnect',LOGOUT); ended=self.state()
        self.report['closes'].append(base.validate_closed(ended,self.epoch,1)); self.owned=False; self.report['ended_offline']=True
        audit(ended,self.budget,True); self.report['status']='observed'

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
            self.report.update(post_counts=self.budget.counts,finished_utc=datetime.now(timezone.utc).isoformat())
            if self.report['status']=='observed':
                try: validate_report(self.report)
                except BaseException as error: self.report.update(status='failed',final_validation_error=safe_error(error))
            self.save()
            print(json.dumps({k:self.report.get(k) for k in ('status','ended_offline','root_action_required')}))
        return 0 if self.report['status'] == 'observed' else 1


def validate_report(r):
    require(r['ended_offline'] is True and not r['errors'] and r['source_hashes_stable'] is True and r['assets_stable'] is True
        and r['invalid_cancel_zero_post'] is True and r['refresh_zero_post'] is True and r['refresh_same_connection'] is True
        and r['normal_ui_matches'] is True and r['persistence_verified'] is False,'Incomplete normal quantity acceptance')
    require(1<=len(r['movement'])<=MAX_MOVES,'Real bounded movement required')
    paths=[x['path'] for x in r['requests'] if x['method']=='POST']
    require(paths==[LOGIN,SELECT]+[MOVE]*len(r['movement'])+[OPEN]+[ITEM]*4+[CLOSE,LOGOUT]
        and r['post_counts']=={LOGIN:1,SELECT:1,MOVE:len(r['movement']),OPEN:1,ITEM:4,CLOSE:1,'close':1}
        and r['final_packet_counts'].get('zone:send:247')==5,'Exact four-transfer/no-purchase budget required')
    require(list(r['receipts'])==[s[0] for s in STEPS] and len({op['request_id'] for op in r['receipts'].values()})==4,'Four unique receipts required')
    require(r['warehouse_before']['state']['catalog']==r['warehouse_after']['state']['catalog']
        and r['warehouse_after']['state']['item_details']=={},'Final warehouse must return to empty')
    require(STATIC<=r['assets'].keys() and any(x['path']=='/api/events' and x['status']==200 and x['stage']=='refresh' for x in r['responses'])
        and all(any(x['method']=='GET' and x['path']==p and x['stage']=='refresh' for x in r['requests']) for p in ('/api/config','/api/state','/api/events')),
        'Actual static/automatic reload GET/SSE required')
    r['f7_classification']={OPEN:1,ITEM:4}


def fresh_output(value):
    path=ROOT/value; require(not any(p.is_symlink() for p in (path,*path.parents)),'Output symlink refused')
    out=path.resolve()
    require(out.parent == ROOT/'var' and re.fullmatch('t499-[A-Za-z0-9_-]+',out.name) and not out.exists(),'Fresh dedicated output required; retain failures')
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
            (not args.fresh_start and type(args.expected_close_epoch) is int and args.expected_close_epoch==args.expected_offline_epoch-1
             and args.expected_zone_connections in (0,1))), 'Explicit execute/root lease/offline runtime attestations required')
    source,head=hashes(),selection.commit(); require(head == args.source_commit and digest(source) == args.source_digest,'Frozen source mismatch')
    tracked=base.tree_sources(source,head); require(set(OWN) <= tracked.keys(),'Committed driver required')
    loaded=base.tree_sources(source,args.loaded_gateway_commit,gateway_only=True)
    out=fresh_output(args.output); reference=prior(); out.mkdir()
    run=Run(args,source,head,loaded,out,reference=reference)
    run.report['tool_tracked_tree_sha256']=tracked; return run.execute()


if __name__=='__main__':
    try: raise SystemExit(main())
    except Exception as error:
        print(json.dumps(dict(status='failed',failed_stage='preflight',error=safe_error(error)))); raise SystemExit(1)
