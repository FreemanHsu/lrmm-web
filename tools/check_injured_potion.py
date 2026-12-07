"""T398 root-only normal login/bag/single injured 3704/logout driver.

Import, --help and --print-source-digest are offline. No retry, reload, second
login, fault injection, raw capture, SQL, credential file or process control.
"""
from copy import deepcopy as copy
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys
import time
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location('t398_base', ROOT/'tools/check_equipment_live.py')
base = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(base)
helper, selection = base.helper, base.selection
require, digest, safe_error, ORIGIN = base.require, base.digest, base.safe_error, base.ORIGIN
USE = '/api/inventory/use-hp'
POSTS = ['/api/login', '/api/characters/select', USE, '/api/logout']
OWN = ('tools/check_injured_potion.py', 'tests/unit/test_injured_potion_driver.py', 'docs/tasks/T398-injured-potion-driver.md')
REQUIRED_STATIC = {'/', '/gameplay-ui.js', '/live-connection.js', '/character-selection-ui.js'}


def hashes():
    result = base.hashes()
    for name in (*OWN, 'docs/tasks/T397-injured-potion.md'):
        result[name] = hashlib.sha256(base.read_regular(ROOT/name)).hexdigest()
    return result


def unchanged(source, head):
    require(hashes() == source and selection.commit() == head, 'Frozen sources changed')


def tree_sources(source, commit, *, gateway_only=False):
    result = base.tree_sources(source, commit, gateway_only=gateway_only)
    if not gateway_only:
        require(set(OWN) <= result.keys(), 'Committed T398 source tree incomplete')
    return result


def candidate(before):
    row = before['inventory']['pocket'].get('18')
    require(before['player']['level'] == 200 and type(row) is dict and set(row) == base.ITEM_FIELDS
            and all(type(row[k]) is int for k in row)
            and row['slot'] == 18 and row['item'] == 3704 and 1 <= row['count'] <= 999
            and all(row[k] == 0 for k in ('duration','option','option_level','synergy','synergy_level')),
            'needs_current_candidate')
    p = before['player']
    require(type(p['hp']) is int and type(p['max_hp']) is int and 0 < p['hp'] < p['max_hp'] <= 65535
            and p.get('status') != 1, 'Fresh injured living character required; zero send')
    return copy(row)


def changes(a, b, path=()):
    """Retain every difference, including fields absent on one side."""
    if type(a) is dict and type(b) is dict:
        out=[]
        for key in sorted(a.keys() | b.keys()):
            if key not in a or key not in b:
                out.append(dict(path=list(path+(key,)),before=a.get(key),after=b.get(key),missing=True))
            else: out.extend(changes(a[key],b[key],path+(key,)))
        return out
    if type(a) is list and type(b) is list and len(a)==len(b):
        return [r for i,(x,y) in enumerate(zip(a,b)) for r in changes(x,y,path+(i,))]
    return [] if type(a) is type(b) and a==b else [dict(path=list(path),before=copy(a),after=copy(b))]


def asset_changes(before, after, *, consumed=False, partial=False):
    """Only named HP/MP projections and retained item timer decreases may vary.

    Maxima, other stats, GP, origin bytes, pet equipment and unknown fields stay
    exact. Natural vitals are observations, never attributed to the potion.
    """
    a,b=copy(before),copy(after)
    old=a['inventory']['pocket']['18']; new=b['inventory']['pocket'].get('18')
    if consumed or partial:
        reduced=copy(old); reduced['count']-=1
        expected=reduced if reduced['count'] else None
        require(new==expected or partial and new==old, 'Source quantity must decrease exactly one')
        if new==expected:
            if expected is None: a['inventory']['pocket'].pop('18')
            else: old['count']-=1
    result=changes(before,after)
    for row in changes(a,b):
        p=tuple(row['path']); x,y=row['before'],row['after']
        allowed=False
        if not row.get('missing'):
            if p in (('player','hp'),('player','stats',10),('player','stats',11)):
                allowed=type(x) is int and type(y) is int and 0<=y<=65535
            elif len(p)==4 and p[:1]==('inventory',) and p[1] in ('pocket','equipment') and p[3]=='duration' and p[2]!='18':
                allowed=type(x) is int and type(y) is int and 0<y<x
            elif len(p)>=3 and p[0]=='pets' and before['pets'][p[1]]['storage']==0:
                pet=after['pets'][p[1]]; previous=before['pets'][p[1]]
                provenance=(pet.get('provenance') in ('stats','stat_delta') and type(pet.get('projection_revision')) is int
                            and pet['projection_revision']>previous['projection_revision'] and pet.get('stats_current')==previous.get('stats_current'))
                if p[2:] in (('hp',),('stats',10),('stats',11)):
                    allowed=provenance and type(y) is int and 0<=y<=65535
                elif p[2:] in (('projection_revision',),('provenance',)):
                    allowed=provenance
        require(allowed, 'Unknown meaningful asset change: '+json.dumps(list(p)))
    return result


def idle(state):
    world=state['world']
    require(state.get('pending') is None and not world.get('pickup_pending') and not world.get('combat',{}).get('target'),
            'Movement/combat/pickup must be idle')
    for source in (state,world):
        for key,value in source.items():
            if key.endswith('_operation') and value:
                require(value.get('prior_session') is True or value.get('status') not in ('pending','unconfirmed','conflict'),
                        'Other operation is pending or uncertain')
    for key in ('npc_session','shop_session','shop_sale_session','pet_revive_service','starter_reward'):
        row=state.get(key) or {}
        require(not row.get('pending') and not row.get('uncertain'), 'Other service is pending or uncertain')


def intent(body, before):
    require(type(body) is dict and type(body.get('request_id')) is str
            and re.fullmatch('[A-Za-z0-9_-]{1,80}',body['request_id']), 'Fresh request ID required')
    expected=dict(epoch=before['epoch'],request_id=body['request_id'],source_slot=18,expected=candidate(before))
    require(digest(body)==digest(expected), 'Complete current source intent differs')
    return copy(expected)


class Budget:
    def __init__(self): self.used=set()
    def claim(self,path):
        require(path in POSTS and path not in self.used, 'Already attempted or forbidden; never resend')
        self.used.add(path)


def audit(state,used):
    counts=selection.counters(state)
    allowed={'zone:send:None','zone:send:100','zone:send:105'} | ({'zone:send:132'} if USE in used else set())
    for key,count in counts.items():
        if count and key.startswith('zone:send:'): require(key in allowed,'Unexpected game send')
        if count and key.startswith('manager:send:'): require(key in {'manager:send:0','manager:send:2','manager:send:6'},'Unexpected Manager send')
    for key in ('zone:send:100','zone:send:105','manager:send:0','manager:send:2','manager:send:6'):
        require(counts.get(key,0)<=1,'Login/entry packet budget exceeded')
    require(counts.get('zone:send:132',0)<=int(USE in used),'Single potion wire budget exceeded')
    return counts


def confirmation(state,before,body,counts_before):
    intent(body,before)
    current=base.public_assets(state,before['epoch'])
    expected=dict(kind='use_hp',request_id=body['request_id'],source_slot=18,item=body['expected'],status='confirmed')
    require(digest(state['world'].get('inventory_operation'))==digest(expected), 'Fresh current dual-confirmed receipt required')
    diffs=asset_changes(before,current,consumed=True)
    counts=audit(state,{USE})
    require(counts.get('zone:send:132',0)-counts_before.get('zone:send:132',0)==1, 'Exactly one actual 84 required')
    for key in ('zone:receive:133','zone:receive:189'):
        require(counts.get(key,0)>counts_before.get(key,0), 'Actual quantity and HP observation required')
    require(current['player']['hp']==before['player']['max_hp'] and current['player']['hp']>before['player']['hp'],
            'Authoritative injured-to-full result absent')
    return dict(receipt=expected,public=current,changes=diffs,packet_counts=counts,
                net_hp=current['player']['hp']-before['player']['hp'])


UI_VIEW="""()=>({epoch:worldPreview.live.epoch,ready:worldPreview.live.ready,busy:gameplay.busy,
 inventory:gameplay.world.inventory,player:gameplay.world.player,operation:gameplay.world.inventory_operation,
 selection:gameplay.inventorySelection,status:document.getElementById('inventory-status').textContent,
 health:document.getElementById('actor-health').textContent,
 source:document.querySelector('#bag-grid [data-slot="18"]')?.dataset,
 disabled:document.getElementById('inventory-use-hp').disabled})"""


class Run(base.Run):
    # Reuse bounded reads, browser byte capture, selection and single owned cleanup;
    # never inherit equipment preconditions, operations, comparisons or main().
    def __init__(self,*args):
        super().__init__(*args); self.budget=Budget(); self.frozen_hash=None; self.request=None
        self.report.update(tool='T398',limits=[
            'One normal login/select/bag/use/logout; no retry, reload, fault or second login.',
            'Confirmed is the current gateway dual HP/source observation contract; snapshots and counters do not prove raw packet order or unique healing causality.',
            'Natural HP/MP observations and positive retained item timer decreases are recorded separately; unknown meaningful changes fail.',
            'No SQL or subsequent-login persistence proof. PID/cwd and loaded commit are independently attested by root.'])

    def state(self):
        state=super().state()
        if self.owned and selection.owned_context(state,self.epoch,0) and state.get('world'):
            self.report['last_inventory_operation']=copy(state['world'].get('inventory_operation'))
        return state

    def inspect(self,state):
        base.owner(state,self.epoch); audit(state,self.budget.used)
        require(state.get('phase') not in ('failed','reconnecting'),'Recovery outside normal acceptance; stop actions')
        if state.get('ready') and self.baseline is not None:
            value=base.public_assets(state,self.epoch)
            self.report['observed_changes']=changes(self.baseline,value)
            asset_changes(self.baseline,value,partial=USE in self.budget.used)
        return state

    def response(self,reply):
        super().response(reply)
        if urlsplit(reply.url).path==USE:
            self.report['responses'].append(dict(path=USE,status=reply.status,stage=self.stage))

    def post_record(self,path,body=None):
        row=dict(method='POST',path=path,stage=self.stage)
        if path==USE: row['body']=copy(body)
        self.report['requests'].append(row); self.save()

    def freeze(self,state,body):
        before=base.public_assets(state,self.epoch); idle(state)
        require(state['world'].get('inventory_operation') is None, 'Existing inventory receipt before single use')
        if self.baseline is not None: asset_changes(self.baseline,before)
        request=intent(body,before)
        self.before=copy(before); self.request=request; self.frozen_hash=digest(before)
        self.counts_before=audit(state,self.budget.used)
        self.report.update(preimage=copy(before),preimage_sha256=self.frozen_hash,intent=copy(request),
                           packet_counts_before=copy(self.counts_before),preclick_changes=changes(self.baseline,before))

    def guard(self,route):
        req=route.request
        try:
            self.bounded(); parsed=urlsplit(req.url); path=parsed.path
            require(parsed.scheme=='http' and parsed.netloc=='127.0.0.1:18800' and not parsed.query and not parsed.fragment,'Request outside origin')
            if req.method=='GET': require(path in helper.READ_API or path in self.static and not path.startswith('/api'),'Read outside allowlist')
            else:
                require(req.method=='POST' and path in POSTS and not self.report['errors'],'POST outside allowlist')
                body=req.post_data_json; unchanged(self.source,self.head); state=self.state()
                if path=='/api/login':
                    require(self.stage=='login' and not self.owned and body=={'select_character':True},'Login differs'); self.preflight(state)
                else:
                    require(self.owned,'No owned connection'); self.inspect(state)
                    if path=='/api/characters/select':
                        require(self.stage=='select' and selection.selection_body(body) and body==self.identity==base.lobby(state,self.epoch),'Current selection differs')
                    elif path==USE:
                        require(self.stage=='use' and USE not in self.budget.used,'No second potion attempt')
                        self.freeze(state,body)
                    else:
                        require(self.stage=='logout' and body=={},'Normal logout differs')
                        require(self.request is not None and digest(self.before)==self.frozen_hash,'Frozen preimage changed')
                        final=confirmation(state,self.before,self.request,self.counts_before)
                        self.report.update(after_public=final['public'],final_changes=final['changes'])
                self.budget.claim(path)
                if path=='/api/login': self.owned=True; self.report['ended_offline']=False
                self.post_record(path,body)
            route.continue_()
        except BaseException as error:
            self.report['errors'].append(dict(source='blocked_request',stage=self.stage,error=safe_error(error))); self.save(); route.abort()

    def normal(self):
        state=self.state(); self.preflight(state); self.report['ended_offline']=True
        self.report['offline_preflight']=copy(self.report['last_terminal_state'])
        from playwright.sync_api import sync_playwright
        self.playwright=sync_playwright().start()
        self.browser=self.playwright.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True,timeout=15000,args=['--disable-background-networking'])
        context=self.browser.new_context(viewport={'width':1440,'height':1100},service_workers='block')
        context.route('**/*',self.guard)
        context.route_web_socket('**/*',lambda ws:(self.report['errors'].append(dict(source='blocked_websocket')),ws.close()))
        self.report['browser']=dict(version=self.browser.version,executable='Google Chrome')
        self.page=context.new_page(); self.page.set_default_timeout(10000)
        self.page.on('pageerror',lambda e:self.report['errors'].append(dict(source='pageerror',error=safe_error(e))))
        self.page.on('response',self.response); self.page.goto(ORIGIN+'/')
        self.page.wait_for_function('()=>!!window.gameplay&&!!window.characterSelectionUI&&!!window.worldPreview')
        self.stage='login'; self.click('#character-login','/api/login')
        state=self.wait(lambda s:s.get('phase')=='selecting'); self.identity=base.lobby(state,self.epoch)
        self.report['selected_identity']=copy(self.identity)
        self.page.wait_for_function('id=>characterSelectionUI.visible&&characterSelectionUI.valid&&characterSelectionUI.selection?.selection_id===id',arg=self.identity['selection_id'])
        self.stage='select'; self.page.locator('#character-selection input[type="radio"][value="0"]').check()
        with self.page.expect_response(lambda r:r.url==ORIGIN+'/api/characters/select') as reply:
            self.page.locator('#character-selection').get_by_role('button',name='进入游戏',exact=True).click()
        require(reply.value.status==200,'Selection HTTP failed')
        state=self.wait(lambda s:s.get('ready') is True); self.baseline=base.public_assets(state,self.epoch)
        self.report['entry_public']=copy(self.baseline); self.save(); candidate(self.baseline); idle(state)
        self.page.wait_for_function('e=>worldPreview.live.ready&&worldPreview.live.epoch===e&&!!gameplay.world',arg=self.epoch)
        self.page.locator('[data-panel-target="bag-panel"]').click()
        self.page.locator('#bag-grid [data-slot="18"]').click()
        view=self.page.evaluate(UI_VIEW)
        require(view['epoch']==self.epoch and view['ready'] and not view['busy'] and not view['disabled']
                and view['selection']==dict(source_slot=18,expected=self.baseline['inventory']['pocket']['18']), 'Normal potion selection differs')
        self.report['before_view']=view; self.shot('01-injured-selected.png')
        self.stage='use'; self.click('#inventory-use-hp',USE)
        require(self.request is not None and digest(self.before)==self.frozen_hash,'Frozen preimage changed')
        rid=self.request['request_id']
        state=self.wait(lambda s:(s.get('world',{}).get('inventory_operation') or {}).get('request_id')==rid
                        and (s['world']['inventory_operation']).get('status') in ('confirmed','rejected','unconfirmed','conflict'))
        result=confirmation(state,self.before,self.request,self.counts_before)
        self.report['result']=result
        self.page.wait_for_function('op=>gameplay.world?.inventory_operation?.request_id===op.request_id&&gameplay.world?.inventory_operation?.status==="confirmed"&&!gameplay.busy',arg=result['receipt'])
        view=self.page.evaluate(UI_VIEW)
        require(view['epoch']==self.epoch and view['ready'] and view['operation']==result['receipt']
                and '服务器已确认消耗1瓶HP药水，生命值已同步' in view['status']
                and view['player']['hp']==result['public']['player']['hp']
                and f"角色 {view['player']['hp']}/{view['player']['max_hp']}" in view['health']
                and view['inventory']==result['public']['inventory'],'Actual UI authority differs')
        source=result['public']['inventory']['pocket'].get('18')
        require((view['source'].get('item'),view['source'].get('count'))==
                ((str(source['item']),str(source['count'])) if source else (None,None)),'Rendered source quantity differs')
        self.report['after_view']=view; self.shot('02-healed-confirmed.png')
        state=self.inspect(self.state()); final=confirmation(state,self.before,self.request,self.counts_before)
        self.report.update(after_public=final['public'],final_changes=final['changes'])
        require(REQUIRED_STATIC<=self.report['assets'].keys(),'Required actual static responses absent')
        self.stage='logout'; self.click('#live-disconnect','/api/logout'); ended=self.state()
        self.report['closes'].append(base.validate_closed(ended,self.epoch,1)); self.owned=False; self.report['ended_offline']=True
        audit(ended,self.budget.used)
        require([r['path'] for r in self.report['requests']]==POSTS,'Exact POST sequence differs')
        require(any(r['path']=='/api/events' and r['status']==200 for r in self.report['responses']),'Actual SSE absent')
        self.report['status']='observed'

    def execute(self):
        try: self.normal()
        except BaseException as error:
            self.report.update(status='failed',failed_stage=self.stage,error=safe_error(error))
        finally:
            if self.owned:
                self.stage='cleanup'; self.end=time.monotonic()+35; self.remaining=8
                try:
                    state=self.state()
                    if helper.is_offline(state):
                        close=state.get('transport',{}).get('last_close') or {}
                        zones=close.get('roles',[]).count('zone'); require(zones in (0,1),'Unknown owned close')
                        result=base.validate_closed(state,self.epoch,zones)
                    else: result=base.cleanup_logout(self.opener,self.state,self.epoch,self.budget,self.post_record)
                    self.report['closes'].append(result); self.owned=False; self.report['ended_offline']=True
                except BaseException as error: self.report.update(cleanup_error=safe_error(error),root_action_required=True)
            for obj,method in ((self.browser,'close'),(self.playwright,'stop')):
                if obj:
                    try: getattr(obj,method)()
                    except BaseException as error: self.report['errors'].append(dict(source='browser_cleanup',error=safe_error(error)))
            try:
                unchanged(self.source,self.head)
                if self.before is not None: require(digest(self.before)==self.frozen_hash,'Frozen preimage changed')
                require(all(hashlib.sha256(base.read_regular(ROOT/('web/index.html' if p=='/' else 'web/'+p.lstrip('/')))).hexdigest()==sha
                            for p,sha in self.report['assets'].items()),'Observed resources changed')
                self.report.update(assets_stable=True,source_sha256_end=self.source,commit_end=self.head,source_hashes_stable=True)
            except BaseException as error: self.report.update(status='failed',source_error=safe_error(error))
            if self.report['errors'] or self.owned: self.report['status']='failed'
            self.report['finished_utc']=datetime.now(timezone.utc).isoformat(); self.save()
            print(json.dumps({k:self.report.get(k) for k in ('status','failed_stage','ended_offline','root_action_required')}))
        return 0 if self.report['status']=='observed' else 1


def fresh_output(value):
    path=ROOT/value
    require(not any(p.is_symlink() for p in (path,*path.parents)),'Output symlink refused')
    out=path.resolve()
    require(out.parent==ROOT/'var' and re.fullmatch('t398-injured-potion-[A-Za-z0-9_-]+',out.name) and not out.exists(),'Fresh dedicated output required')
    return out


def main(argv=None):
    argv=list(sys.argv[1:] if argv is None else argv); flags=[v.split('=',1)[0] for v in argv if v.startswith('--')]
    require(len(flags)==len(set(flags)),'Duplicate option refused'); p=base.parser(); p.description=__doc__; args=p.parse_args(argv)
    if args.print_source_digest:
        require(all(v in (None,False) for k,v in vars(args).items() if k!='print_source_digest'),'Digest cannot execute')
        print(digest(hashes())); return 0
    require(args.exclusive_root_lease and args.output and args.gateway_owner_cwd==str(ROOT)
            and type(args.gateway_owner_pid) is int and args.gateway_owner_pid>0
            and type(args.expected_offline_epoch) is int and args.expected_offline_epoch>=0
            and ((args.fresh_start and args.expected_close_epoch is None and args.expected_zone_connections==0)
                 or (not args.fresh_start and type(args.expected_close_epoch) is int
                     and args.expected_close_epoch==args.expected_offline_epoch-1 and args.expected_zone_connections in (0,1))),
            'Root lease and fresh offline/runtime attestations required')
    source,head=hashes(),selection.commit()
    require(head==args.source_commit and digest(source)==args.source_digest,'Frozen source mismatch')
    tracked=tree_sources(source,head); loaded=tree_sources(source,args.loaded_gateway_commit,gateway_only=True)
    out=fresh_output(args.output); out.mkdir(exist_ok=False)
    run=Run(args,source,head,loaded,out); run.report['tool_tracked_tree_sha256']=tracked
    return run.execute()


if __name__=='__main__':
    try: raise SystemExit(main())
    except Exception as error:
        print(json.dumps(dict(status='failed',failed_stage='preflight',error=safe_error(error)))); raise SystemExit(1)
