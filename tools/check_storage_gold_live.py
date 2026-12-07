"""T514 root-only normal Chrome gold acceptance; import/help/digest are offline.
Exactly deposit1 refusal3, withdraw4200000000 refusal4, withdraw100, deposit100.
No retries, compensation, movement, fault, SQL, credentials or service control.
Only --execute with frozen sources and exclusive root runtime attestation networks.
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

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import check_storage_stack_live as stack
sys.path.pop(0)
storage,reentry=stack.storage,stack.reentry
base,entry,selection,helper,first=stack.base,stack.entry,stack.selection,stack.helper,stack.first
require,copy,digest,safe_error,ORIGIN=stack.require,stack.copy,stack.digest,stack.safe_error,stack.ORIGIN
LOGIN,SELECT,LOGOUT,OPEN,CLOSE=stack.LOGIN,stack.SELECT,stack.LOGOUT,stack.OPEN,stack.CLOSE
GOLD='/api/storage/gold'
POSTS=(LOGIN,SELECT,OPEN,GOLD,CLOSE,LOGOUT)
OWN=('tools/check_storage_gold_live.py','tests/unit/test_storage_gold_live.py','docs/tasks/T514-storage-gold-live.md')
PRIOR='docs/evidence/t508-stack-withdraw-01/report.json'
PROOF='docs/evidence/t508-root-verification.json'
REVIEW='docs/evidence/t510-stack-withdraw-actual-review.json'
PINNED={PRIOR:'19dab6f2d6e1d9acaba937c036d03e9352a6fe005344fa28f0c03dc8e4a844fb',
        PROOF:'dd37be19d8ea0b82afbe27c3fdfba56f8bf1245c6dce544d2a5e03733a36c5c0',
        REVIEW:'2f73c21651ded73abce9441fe77c98efa404cf8d20a4b09d5843df495c6ea5f8'}
STATIC=stack.STATIC
RECEIPT_KEYS=(*stack.RECEIPT_KEYS,'storage_gold_operation','storage_gold_operations')
CAPABILITIES={k:dict(v,gold=True,max_gold=4200000000) for k,v in stack.CAPABILITIES.items()}
# name, direction, amount, before P/S, after P/S, status, raw refusal
STEPS=(('deposit1_refused','deposit',1,9000,4200000000,9000,4200000000,'rejected',3),
       ('withdraw4200000000_refused','withdraw',4200000000,9000,4200000000,9000,4200000000,'rejected',4),
       ('withdraw100','withdraw',100,9000,4200000000,9100,4199999900,'confirmed',None),
       ('deposit100','deposit',100,9100,4199999900,9000,4200000000,'confirmed',None))
REFUSALS={3:'仓库已经满了，不能再存放更多的物品',4:'物品栏已满，不能再携带更多物品'}
flow=storage.flow
lobby=stack.lobby
OBSERVE=storage.OBSERVE.replace("'storage_purchase_operation'", "'storage_purchase_operation','storage_gold_operation'")
UI_VIEW=reentry.UI_VIEW.replace('gold:document', "gold_balances:document.getElementById('storage-gold-balance').textContent,gold:document")


def hashes():
    result=stack.hashes()
    for name in (*OWN,*PINNED):result[name]=hashlib.sha256(base.read_regular(ROOT/name)).hexdigest()
    require(all(result[n]==sha for n,sha in PINNED.items()),'Pinned T508/T510 evidence changed')
    return result


def unchanged(source,head):
    require(hashes()==source and selection.commit()==head,'Frozen sources changed')


def prior():
    for name,sha in PINNED.items():require(hashlib.sha256(base.read_regular(ROOT/name)).hexdigest()==sha,'Pinned evidence changed')
    r=json.loads(base.read_regular(ROOT/PRIOR));proof=json.loads(base.read_regular(ROOT/PROOF));review=json.loads(base.read_regular(ROOT/REVIEW))
    require(r['status']=='passed' and all(r[k] is True for k in ('ended_offline','normal_close_verified','source_hashes_stable','actual_game_server','final_budget_verified'))
        and r['synthetic_events'] is False and proof['files_sha256']['report.json']==PINNED[PRIOR]
        and review['root_verification_sha256']==PINNED[PROOF] and review['blocking_findings']==[], 'Verified actual T508/T510 required')
    terminal=r['terminal_state']
    require(helper.is_offline(terminal) and terminal['epoch']==129 and terminal['retry']==1 and terminal['world'] is None
        and terminal['transport']['zone_connections']==0 and terminal['transport']['last_close']==dict(epoch=128,complete=True,roles=['login','manager','zone']),
        'Complete actual offline129/close128/retry1 required')
    rows=[s for s in r['steps'] if s['step']=='late_timers_inert' and s.get('complete') is True]
    require(len(rows)==1,'Unique complete T508 late-timer reference required')
    value=copy(rows[0]['public']);p=value['player'];c=rows[0]['storage']['state']['catalog']
    require(p['cell']==[75,91] and p['gold']==9000 and value['inventory']['pocket']['2']==stack.ordinary(2,10)
        and len(value['inventory']['pocket'])==12 and not value['inventory']['equipment'] and len(value['pets'])==6
        and all(p['storage']==1 for p in value['pets'].values()) and c==catalog(4200000000),'Exact latest assets required')
    return value


def catalog(gold):
    return dict(unowned=0,pet_capacity=60,pets={},item_capacity=60,items={},stored_gold=gold)


def public(state,epoch,actor=None):
    v=storage.public(state,epoch,actor);p=v['player']
    require(type(p['gold']) is int and p['gold'] in (9000,9100) and p['cell']==[75,91] and p.get('effects')==[]
        and p['stats'][10]==22 and 0<=p['stats'][11]<=p['stats'][13] and v['skills']==[dict(skill=1,level=1,allocated_sp=4)]
        and v['skill_points']==1 and len(v['inventory']['pocket'])==12 and v['inventory']['pocket']['2']==stack.ordinary(2,10)
        and storage.ordinary(v['inventory']['pocket'].get('3'),3),'Dedicated complete slot2 assets differ')
    return v


def stable(before,after,*,gold=False,historical=False):
    a,b=(storage.evasion.selected(before),storage.evasion.selected(after)) if historical else (copy(before),copy(after))
    for v in (a,b):
        v.pop('epoch',None);v['player']['stats'][11]=0
        if gold:v['player'].pop('gold')
    require(digest(a)==digest(b),'Non-target assets or identity changed')


def npc_target(state,near=False):
    require(state.get('storage_capabilities')==CAPABILITIES,'Exact gold capability whitelist required')
    rows = [e for e in state['world']['entities'].values() if e.get('kind') == 5 and e.get('resource') == 84]
    require(len(rows) == 1, 'Unique actual kind5 NPC84 required')
    n = rows[0]
    require(type(n.get('id')) is int and 0 <= n['id'] < 64 and n.get('key') == f"5:{n['id']}"
        and n.get('cell') == [72,82] and n.get('status') != 1, 'Actual configured NPC84 differs')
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



def endpoints(state,npc,gold,stored):
    f=flow(state,npc,details=True)
    require(type(state['world']['player']['gold']) is int and state['world']['player']['gold']==gold
        and type(f['state']['catalog'].get('stored_gold')) is int and f['state']['catalog']==catalog(stored) and f['state']['item_details']=={},'Exact two balances/empty60 warehouse required')
    return f


class Budget:
    def __init__(self):
        self.used=set();self.counts={};self.ids=set();self.completed=[];self.poisoned=False

    def claim(self,path,body=None):
        body=body or {};key='close' if path in (LOGOUT,entry.CANCEL) else path
        require(path in POSTS or path==entry.CANCEL,'Forbidden POST')
        require('close' not in self.used,'Close already attempted')
        if key!='close':
            require(not self.poisoned,'Unknown result; cleanup only')
            if path==LOGIN:require(not self.used,'Login never retries')
            elif path==SELECT:require(self.used=={LOGIN},'Selection never retries')
            else:require(SELECT in self.used,'Selection required')
            require(self.counts.get(path,0)<{LOGIN:1,SELECT:1,OPEN:1,GOLD:4,CLOSE:1}[path],'Attempt budget exhausted')
            if path in (GOLD,CLOSE):require(OPEN in self.used,'Directory required')
            if path==CLOSE:require(len(self.completed)==4,'Only normal four-action completion may close warehouse')
            if path==GOLD:
                i=self.counts.get(GOLD,0);step=STEPS[i]
                require(len(self.completed)==i and body.get('direction')==step[1] and type(body.get('amount')) is int and body['amount']==step[2],
                    'Only next verified fixed intent allowed')
            if path in (OPEN,GOLD):
                rid=first.request_id(body);require(rid not in self.ids,'Request ID reused');self.ids.add(rid)
        self.used.add(key);self.counts[key]=self.counts.get(key,0)+1

    def terminal(self,name,op):
        i=len(self.completed)
        valid=(i<len(STEPS) and name==STEPS[i][0] and self.counts.get(GOLD)==i+1 and op.get('status')==STEPS[i][7]
               and op.get('raw_result')==STEPS[i][8])
        if not valid:self.poisoned=True
        require(valid,'Unexpected/unknown result; cleanup only')
        self.completed.append(name)


def permitted(method,url,static,stage,owned,body=None):
    u=urlsplit(url)
    if u.scheme!='http' or u.netloc!='127.0.0.1:18800' or '?' in url or '#' in url:return False
    if method=='GET':return u.path in helper.READ_API or u.path in static and not u.path.startswith('/api')
    if method!='POST' or type(body) is not dict or u.path not in POSTS:return False
    if u.path==GOLD:return owned and stage in ('deposit','withdraw') and stage==body.get('direction')
    return storage.permitted(method,url,static,stage,owned,body)


def request(state,path,body,npc,step=None):
    require(npc_target(state,True)==npc,'Bound NPC changed')
    if path==OPEN:expected=dict(epoch=state['epoch'],request_id=first.request_id(body),npc_key=npc['key'],expected_resource=84)
    elif path==CLOSE:
        f=flow(state,npc,details=True);expected=dict(epoch=state['epoch'],session_id=f['session_id'])
    else:
        require(path==GOLD and step in STEPS,'Only planned gold transfer allowed')
        _,direction,amount,p,s,*_=step;f=endpoints(state,npc,p,s)
        expected=dict(epoch=state['epoch'],request_id=first.request_id(body),session_id=f['session_id'],generation=f['generation'],revision=f['state']['revision'],
            direction=direction,amount=amount,expected_gold=p,expected_stored_gold=s)
    require(digest(body)==digest(expected),'Exact current gold intent required')
    return copy(expected)


def confirmation(state,intent,before,npc,step):
    _,direction,amount,p,s,after_p,after_s,status,raw=step
    op=state.get('storage_gold_operation') or {};counts=selection.counters(state);old=before['counts'];success=status=='confirmed'
    expected={k:intent[k] for k in ('epoch','request_id','session_id','generation','revision','direction','amount')}
    expected.update(status=status,kind='storage_gold',npc_key=npc['key'],npc_resource=84,gold_before=p,stored_gold_before=s,
        raw_result=raw,gold_observed=success,stored_gold_observed=success,transfer_possible=success,
        expected_gold_after=after_p if success else None,expected_stored_gold_after=after_s if success else None)
    require(not op.get('prior_session') and expected.keys()<=op.keys() and digest({k:op[k] for k in expected})==digest(expected),
        'Exact current dual-balance or original-refusal receipt required')
    require(counts.get('zone:send:247',0)-old.get('zone:send:247',0)==1
        and counts.get('zone:receive:248',0)-old.get('zone:receive:248',0)==1
        and counts.get('zone:receive:190',0)-old.get('zone:receive:190',0)==int(success),
        'Exactly one F7/F8 and only success BE required')
    now=public(state,intent['epoch']);stable(before['public'],now,gold=success);f=endpoints(state,npc,after_p,after_s)
    require(p+s==after_p+after_s==4200009000 and all(f[k]==before['flow'][k] for k in ('session_id','generation','npc_key','resource')),
        'Total or warehouse binding changed')
    old_state=copy(before['flow']['state']);old_state['catalog']['stored_gold']=after_s;old_state['revision']+=int(success)
    require(f['state']==old_state,'Unrelated warehouse state changed')
    require([r for r in state.get('storage_gold_operations',[]) if r.get('request_id')==intent['request_id']]==[op], 'Canonical receipt history required')
    return copy(op)


def audit(state,budget,ready=False):
    counts=selection.counters(state)
    caps={100:int(SELECT in budget.used),105:int(SELECT in budget.used),247:sum(budget.counts.get(p,0) for p in (OPEN,GOLD))}
    for key,n in counts.items():
        if key.startswith('zone:send:') and n:
            op=key.rsplit(':',1)[1]
            require(op=='None' or op.isdecimal() and int(op) in caps and n<=caps[int(op)],'Forbidden or excess Zone send')
        if key.startswith('manager:send:') and n:
            require(key in {'manager:send:0','manager:send:2','manager:send:6'} and n==1 and LOGIN in budget.used
                and (key!='manager:send:6' or SELECT in budget.used),'Forbidden Manager send')
    if ready:require(counts.get('zone:send:100')==counts.get('zone:send:105')==counts.get('zone:receive:102')==counts.get('zone:receive:104')==1
        and counts.get('zone:receive:103')==6,'One fresh66/six67/68 entry required')
    return counts


class Run(storage.Run):
    def __init__(self,*args,reference):
        super().__init__(*args,reference=reference,protected=None)
        self.budget=Budget();self.roster=None;self.step=None
        self.report.update(tool='T514',real_browser=True,prior_evidence_sha256=PINNED,ui=[],
            prior_terminal_state=copy(json.loads(base.read_regular(ROOT/PRIOR))['terminal_state']),limits=[
            'Exactly one slot2 entry and four fixed intents; only verified refusal3/4 or dual balance success advances.',
            'No movement: reuse T499 real movement; actual [75,91] and NPC84 near16 must still match.',
            'Unknown stops immediately; no retry, compensation, purchase, SQL, process control or credentials.',
            'Full same-entry non-gold public assets frozen; only previously proved natural own MP may vary.',
            'Hard reload is GET/SSE on same connection, not disconnect/reentry, durable save or crash atomicity.',
            'Source-insufficient9 not live covered: total exceeds cap; destination overflow takes priority.',
            'Loaded gateway provenance is independent root attestation; HTTP SHA proves served bytes only.'])

    def preflight(self,state):
        storage.Run.preflight(self,state)
        self.report['gateway_fresh_offline_state']=copy(state)
        self.save()

    def inspect(self,state):
        entry.owner(state,self.epoch);self.report['packet_counts']=audit(state,self.budget,state.get('ready') is True)
        require(state.get('connected') is True and state.get('phase') not in ('failed','reconnecting'),'Connection changed; cleanup only')
        if state.get('ready') and all(state.get('world',{}).get(k) is True for k in base.FIELDS[-3:]):
            value=public(state,self.epoch,self.actor);self.report['last_public']=value
            if self.checkpoint is not None:
                stable(self.checkpoint,value,gold=self.active is not None and self.step[7]=='confirmed')
                allowed=(self.step[3],self.step[5]) if self.active else (self.checkpoint['player']['gold'],)
                require(value['player']['gold'] in allowed,'Unplanned carrying balance')
            require(not (state.get('storage_session') or {}).get('uncertain'),'Warehouse unknown; cleanup only')
            if self.active:
                op=state.get('storage_gold_operation') or {}
                require(op.get('request_id')==self.report['intents'][self.active]['request_id'],'Current receipt missing or replaced')
                require(op.get('status') in ('pending',self.step[7]),'Unknown/unexpected receipt; cleanup only')
            for name,accepted in self.report['receipts'].items():
                require([op for op in state.get('storage_gold_operations',[]) if op.get('request_id')==accepted['request_id']]==[accepted],
                    'Previous gold receipt changed or disappeared')
            if hasattr(self,'baseline_receipts'):
                require({k:state.get(k) for k in stack.RECEIPT_KEYS}==self.baseline_receipts,'Other/old receipt changed')
        self.save();return state

    def snapshot(self,name,state):
        self.report['steps'].append(dict(step=name,public=public(state,self.epoch,self.actor),storage={k:copy(state.get(k)) for k in RECEIPT_KEYS},
            storage_session=copy(state.get('storage_session')),latest=copy(state.get('latest')),packet_counts=selection.counters(state)))
        self.save()

    def guard(self,route):
        req=route.request
        try:
            self.bounded();path=urlsplit(req.url).path;body=req.post_data_json if req.method=='POST' else None
            require(permitted(req.method,req.url,self.static,self.stage,self.owned,body),'Outside gold driver allowlist')
            if req.method=='POST':
                require(not self.report['errors'],'Earlier browser error');unchanged(self.source,self.head);s=self.state()
                if path==LOGIN:self.preflight(s)
                else:self.inspect(s)
                if path==SELECT:require(body==lobby(s,self.epoch,self.roster),'Exact fresh slot2 selection required')
                if path in (OPEN,CLOSE,GOLD):
                    request(s,path,body,self.npc,self.step)
                    if path==GOLD:
                        require(self.report.get('invalid_cancel_zero_post') is True,'Empty/MAX/invalid/cancel evidence required')
                        name=self.step[0];self.report['intents'][name]=copy(body)
                        self.report['preimages'][name]=dict(public=public(s,self.epoch,self.actor),flow=flow(s,self.npc,details=True),counts=selection.counters(s))
                        self.active=name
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
        if urlsplit(reply.url).path==GOLD:self.report['responses'].append(dict(path=GOLD,status=reply.status,stage=self.stage))

    def preview(self,step,fill=True):
        self.stage='preview';self.page.locator('#storage-gold-'+step[1]).click()
        self.page.wait_for_function('()=>storageUI.choice?.kind==="gold"')
        require(self.page.locator('#storage-gold-amount').input_value()=='' and self.page.locator('#storage-confirm').is_disabled(),'Empty initial amount required')
        if fill:
            self.page.locator('#storage-gold-amount').fill(str(step[2]))
            self.page.wait_for_function('a=>storageUI.choice?.body.amount===a&&!document.getElementById("storage-confirm").disabled',arg=step[2])

    def post_count(self):return sum(r['method']=='POST' for r in self.report['requests'])

    def cancel_check(self):
        n=self.post_count();baseline=self.inspect(self.state());counts=first.business_counts(baseline);checks=[]
        for step in STEPS[:2]:
            self.preview(step,False)
            self.page.locator('#storage-gold-max').click();source=step[3] if step[1]=='deposit' else step[4]
            require(self.page.locator('#storage-gold-amount').input_value()==str(source),'MAX must fill exact source balance')
            checks.append(dict(direction=step[1],max_source=source))
            for value in ('0','4200000001','1.5','-1','1e2',''):
                self.page.locator('#storage-gold-amount').fill(value)
                require(self.page.locator('#storage-confirm').is_disabled() and self.page.locator('#storage-gold-error').inner_text(),'Invalid input must disable confirm with feedback')
            self.page.locator('#storage-cancel').click();s=self.inspect(self.state())
            stable(public(baseline,self.epoch),public(s,self.epoch))
            require(self.post_count()==n and first.business_counts(s)==counts and s['storage_session']==baseline['storage_session']
                and self.page.evaluate('()=>!storageUI.choice&&!storageUI.operationFlight&&!storageUI.busy'),'Editing/MAX/cancel must send zero business')
        self.report.update(invalid_cancel_zero_post=True,cancel_checks=checks,cancel_budget=dict(posts_before=n,posts_after=self.post_count(),counts_before=counts,counts_after=first.business_counts(s)))
        self.snapshot('empty_MAX_invalid_cancel_zero_POST',s)

    def transact(self,step):
        self.step=step;name,kind,*_=step;self.preview(step);self.stage=kind;self.click('#storage-confirm',GOLD)
        rid=self.report['intents'][name]['request_id']
        s=self.wait(lambda s:(s.get('storage_gold_operation') or {}).get('request_id')==rid and s['storage_gold_operation'].get('status')!='pending')
        op=confirmation(s,self.report['intents'][name],self.report['preimages'][name],self.npc,step)
        self.budget.terminal(name,op);self.report['receipts'][name]=op
        self.checkpoint=public(s,self.epoch,self.actor);self.active=None
        self.page.wait_for_function('v=>storageUI.operation?.request_id===v.id&&storageUI.operation.status===v.status&&!storageUI.busy',arg=dict(id=rid,status=step[7]))
        self.check_ui(s);self.snapshot(name+'_'+op['status'],s)
        if name in ('deposit1_refused','withdraw100','deposit100'):entry.Run.shot_panel(self,'#storage-panel',name+'.png')
        return s

    def check_ui(self,state,closed=False):
        view=self.page.evaluate(UI_VIEW);self.report['ui'].append(dict(stage=self.stage,view=view));self.save()
        stable(public(state,self.epoch,self.actor),dict({k:copy(view['world'][k]) for k in base.FIELDS},epoch=self.epoch))
        require(view['epoch']==self.epoch and view['ready'] is True and view['same_world'] is True and not view['busy']
            and view['flow']==state['storage_session'] and view['operation']==state.get('storage_gold_operation')
            and view['content_hidden']==closed and view['confirm_disabled'] is True and view['role_name']=='1707120702' and view['role_level']=='6', 'Normal gold UI/API differ')
        if not closed:
            p=state['world']['player']['gold'];s=state['storage_session']['state']['catalog']['stored_gold']
            require(view['gold_balances']==f'携带金币：{p} GP；仓库金币：{s} GP','Both actual balances must be rendered')
        op=state.get('storage_gold_operation') or {}
        if op.get('status')=='rejected':require(REFUSALS[op['raw_result']] in view['receipt_text'],'Original refusal text absent')
        if op.get('status')=='confirmed':require('金币存取已确认' in view['receipt_text'],'Confirmed result text absent')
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
        self.baseline_receipts={k:copy(s.get(k)) for k in stack.RECEIPT_KEYS}
        require(all(not rows for rows in (s.get('storage_operations'),s.get('storage_purchase_operations'),s.get('storage_gold_operations')))
            and all(s.get(k) is None or s[k].get('prior_session') is True for k in ('storage_operation','storage_purchase_operation','storage_gold_operation')),'Unexpected current economic receipt')
        self.snapshot('fresh_slot2_full_baseline',s)
        self.page.wait_for_function('e=>worldPreview.live.ready&&worldPreview.live.epoch===e&&storageUI.world===gameplay.world',arg=self.epoch)
        self.page.evaluate(OBSERVE); self.npc=npc_target(s,True); self.snapshot('actual_entry_near_NPC84_no_move',s)
        self.page.locator('[data-panel-target="storage-panel"]').click(); self.page.locator('#storage-list').select_option(self.npc['key'])
        s,f=self.read('open','#storage-open'); endpoints(s,self.npc,9000,4200000000); self.report['warehouse_before']=copy(f)
        self.cancel_check()
        for step in STEPS: s=self.transact(step)
        stable(self.baseline,public(s,self.epoch)); self.report['warehouse_after']=endpoints(s,self.npc,9000,4200000000)
        events=self.events()
        for op in self.report['receipts'].values():
            require(len([e for e in events if e.get('epoch')==self.epoch and e.get('operation')==op])==1,'Unique original terminal SSE receipt required')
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
        self.report['closes'].append(base.validate_closed(ended,self.epoch,1)); self.report['terminal_state']=copy(ended); self.owned=False; self.report['ended_offline']=True
        audit(ended,self.budget,True); self.report.update(status='observed',normal_close_verified=True)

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
        and r['normal_ui_matches'] is True and r['normal_close_verified'] is True and r['persistence_verified'] is False,'Incomplete normal gold acceptance')
    paths=[x['path'] for x in r['requests'] if x['method']=='POST']
    require(paths==[LOGIN,SELECT,OPEN]+[GOLD]*4+[CLOSE,LOGOUT]
        and r['post_counts']=={LOGIN:1,SELECT:1,OPEN:1,GOLD:4,CLOSE:1,'close':1}
        and r['final_packet_counts'].get('zone:send:247')==5 and len(r['screenshots'])==3,'Exact four-gold/no-other-economic budget required')
    require(list(r['receipts'])==[s[0] for s in STEPS] and len({op['request_id'] for op in r['receipts'].values()})==4,'Four unique receipts required')
    for step in STEPS:
        op=r['receipts'][step[0]]
        require(op['status']==step[7] and op['raw_result']==step[8],'Planned refusal/success differs')
    require(r['warehouse_before']['state']['catalog']==r['warehouse_after']['state']['catalog']==catalog(4200000000)
        and r['warehouse_after']['state']['item_details']=={},'Final warehouse must return to empty/full gold')
    require(STATIC<=r['assets'].keys() and any(x['path']=='/api/events' and x['status']==200 and x['stage']=='refresh' for x in r['responses'])
        and all(any(x['method']=='GET' and x['path']==p and x['stage']=='refresh' for x in r['requests']) for p in ('/api/config','/api/state','/api/events')),
        'Actual static/automatic reload GET/SSE required')
    r['f7_classification']={OPEN:1,GOLD:4}


def fresh_output(value):
    path=ROOT/value;require(not any(p.is_symlink() for p in (path,*path.parents)),'Output symlink refused')
    out=path.resolve()
    require(out.parent==ROOT/'var' and re.fullmatch('t514-[A-Za-z0-9_-]+',out.name) and not out.exists(),'Fresh dedicated output required; retain failures')
    return out


def main(argv=None):
    argv=list(sys.argv[1:] if argv is None else argv);flags=[v.split('=',1)[0] for v in argv if v.startswith('--')]
    require(len(flags)==len(set(flags)),'Duplicate option refused');parser=base.parser();parser.description=__doc__
    parser.add_argument('--execute',action='store_true');args=parser.parse_args(argv)
    if args.print_source_digest:
        require(all(v in (None,False) for k,v in vars(args).items() if k!='print_source_digest'),'Digest cannot execute')
        print(digest(hashes()));return 0
    require(args.execute and args.exclusive_root_lease and args.output and args.gateway_owner_cwd==str(ROOT)
        and type(args.gateway_owner_pid) is int and args.gateway_owner_pid>0 and args.expected_offline_epoch==129
        and args.fresh_start and args.expected_close_epoch is None and args.expected_zone_connections==0,
        'Explicit execute/exclusive root/new normal gateway at epoch129 attestations required')
    source,head=hashes(),selection.commit();require(head==args.source_commit and digest(source)==args.source_digest,'Frozen source mismatch')
    tracked=base.tree_sources(source,head);require(set(OWN)<=tracked.keys(),'Committed driver required')
    loaded=base.tree_sources(source,args.loaded_gateway_commit,gateway_only=True)
    out=fresh_output(args.output);reference=prior();out.mkdir()
    run=Run(args,source,head,loaded,out,reference=reference)
    run.report['tool_tracked_tree_sha256']=tracked;return run.execute()


if __name__=='__main__':
    try:raise SystemExit(main())
    except Exception as error:
        print(json.dumps(dict(status='failed',failed_stage='preflight',error=safe_error(error))));raise SystemExit(1)
