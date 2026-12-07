"""T419 root-only normal slot2 growth/save reentry, one session per invocation.

--mode allocate verifies T415 save, cancels a preview and confirms power once.
--mode reentry verifies a pinned successful T419 report, reads and logs out.
Import/help/digest are offline. No creation, movement, combat, SQL, credential
files, process control, asset/skill operation or automatic retry.
"""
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
spec = importlib.util.spec_from_file_location('t419_previous', ROOT/'tools/check_beginner_growth.py')
previous = importlib.util.module_from_spec(spec); spec.loader.exec_module(previous)
base, entry, selection, helper = previous.base, previous.entry, previous.selection, previous.helper
require, copy, digest, safe_error, ORIGIN = previous.require, previous.copy, previous.digest, previous.safe_error, previous.ORIGIN
LOGIN, SELECT, ALLOCATE, LOGOUT = previous.LOGIN, previous.SELECT, previous.ALLOCATE, previous.LOGOUT
POSTS = (LOGIN, SELECT, ALLOCATE, LOGOUT)
PRIOR = 'docs/evidence/t415-beginner-growth-01/report.json'
PRIOR_SHA = 'f48a431c4a6c76d6d067cca9a6a82afeeb26750449bb4d3cb9ad031e19accdb8'
OWN = ('tools/check_growth_reentry.py', 'tests/unit/test_growth_reentry_driver.py', 'docs/tasks/T419-growth-reentry.md')
STATIC = {'/', '/growth-ui.js', '/play-shell.js', '/live-connection.js', '/gameplay-ui.js'}
SAVED_PLAYER = ('name', 'type', 'level', 'free_points', 'stats', 'gold')


def hashes():
    result = previous.hashes()
    for name in (*OWN, PRIOR): result[name] = hashlib.sha256(base.read_regular(ROOT/name)).hexdigest()
    require(result[PRIOR] == PRIOR_SHA, 'Pinned failed T415 evidence changed')
    return result


def unchanged(source, head):
    require(hashes() == source and selection.commit() == head, 'Frozen sources changed')


def saved(current, reference):
    """Selected durable fields only; retain actual cell/entity/budget in reports."""
    require(all(current[k] == reference[k] for k in base.FIELDS if k != 'player')
        and all(current['player'][k] == reference['player'][k] for k in SAVED_PLAYER),
        'Saved growth/GP/SP/full public assets differ')


def stable(before, after, allocating=False):
    a, b = copy(before), copy(after)
    if allocating:
        for value in (a, b):
            for key in ('stats', 'free_points', 'budget', 'hp', 'max_hp'): value['player'].pop(key, None)
    require(a == b, 'Unrelated public state changed; close without further action')


def public(state, epoch, actor=None):
    value = previous.public(state, epoch, actor); p = value['player']
    require(type(p.get('cell')) is list and len(p['cell']) == 2 and all(type(v) is int and 0 <= v <= 255 for v in p['cell']), 'Actual entry cell missing')
    require(p['level'] == 6 and p['name'] == entry.NEW['name'] and p['type'] == 0, 'Dedicated level6 hero required')
    require(value['inventory'] == {'pocket':{}, 'equipment':{}} and value['pets'] == {}
        and value['skills'] == [] and value['quests'] == {} and value['skill_points'] == 5
        and p['gold'] == 12000, 'Dedicated empty assets/GP/SP changed')
    require(previous.healthy(value) and state.get('pending') is None and state['world']['combat']['target'] is None,
        'Healthy idle role required')
    return value


def lobby(state, epoch, protected):
    require(entry.owner(state, epoch) == 0 and state.get('connected') is True and state.get('phase') == 'selecting'
        and state.get('ready') is False and state.get('world') is None, 'Fresh owned Manager lobby required')
    row = state.get('character_selection') or {}; rows = row.get('characters')
    require(row.get('epoch') == epoch and row.get('status') == 'waiting' and type(row.get('selection_id')) is int
        and row['selection_id'] > 0 and type(rows) is list and len(rows) == 3 and rows[:2] == protected,
        'Full protected old02 rows changed')
    third = rows[2]
    require(type(third) is dict and set(third) == entry.ROW_FIELDS
        and all(type(third.get(k)) is type(v) and third[k] == v for k,v in dict(slot=2,name=entry.NEW['name'],type=0,level=6).items())
        and third['stats'] == [8569,0,0] and third['pets'] == []
        and type(third['status']) is int and 0 <= third['status'] <= 255
        and type(third['status_time']) is int and 0 <= third['status_time'] <= 0xffffffff, 'Complete current slot2 row differs')
    require(row.get('creation_operation') is None and row.get('creation_previous') is None, 'Unknown creation context')
    counts = selection.counters(state)
    require(all(counts.get(f'manager:{d}:{op}') == 1 for d in ('send','receive') for op in (0,2))
        and counts.get('manager:receive:7') == 1, 'Actual authenticated02 required')
    return dict(epoch=epoch,selection_id=row['selection_id'],slot=2,name=entry.NEW['name'])


class Budget:
    def __init__(self, mode='allocate'): self.used=set(); self.counts={}; self.mode=mode
    def claim(self, path):
        require(path in POSTS or path == entry.CANCEL, 'Forbidden POST')
        key = 'close' if path in (LOGOUT,entry.CANCEL) else path
        require('close' not in self.used and key not in self.used, 'Attempt already spent; never retry')
        if key != 'close':
            order = [LOGIN,SELECT]+([ALLOCATE] if self.mode == 'allocate' else [])
            require(len(self.used) < len(order) and path == order[len(self.used)], 'POST order/mode differs')
        self.used.add(key); self.counts[key]=1


def audit(state, budget, ready=False):
    return previous.audit(state, budget, ready=ready)


def permitted(method, url, static, stage, owned, body=None):
    if method == 'POST' and urlsplit(url).path not in POSTS: return False
    return previous.permitted(method,url,static,stage,owned,body)


def allocation(state, epoch, body, before, cancelled):
    require(cancelled is True, 'Normal zero-send cancellation required')
    stable(before,public(state,epoch,before['player']['entity_id']))
    require(body.get('request_id') != json.loads(base.read_regular(ROOT/PRIOR))['allocation_intent']['request_id'], 'Old failed request ID forbidden')
    return previous.allocation(state,epoch,body)


def confirmation(state, epoch, body, counts, before):
    stable(before,public(state,epoch,before['player']['entity_id']),allocating=True)
    require(state.get('growth_operations') == [state.get('growth_operation')], 'Unrelated growth receipt appeared')
    return previous.confirmation(state,epoch,body,counts)


def prior_allocation(report, natural):
    require(report.get('tool') == 'T419' and report.get('mode') == 'allocate' and report.get('status') == 'observed'
        and report.get('actual_game_server') is True and report.get('synthetic_events') is False
        and report.get('ended_offline') is True and not report.get('errors') and report.get('natural_growth_saved') is True
        and report.get('cancel_zero_post') is True and report.get('source_hashes_stable') is True
        and report.get('assets_stable') is True and report.get('protected_full_rows') == natural['protected_full_rows'],
        'Only completed real T419 allocation report permits passive reentry')
    before, after, body, op = (report[k] for k in ('allocation_before','after_public','allocation_intent','allocation_receipt'))
    saved(before,natural['allocation_before']); stable(before,after,allocating=True)
    require(body['epoch'] == before['epoch'] == after['epoch'] and body['attribute'] == 'power'
        and body['expected'] == {k:copy(before['player'][k]) for k in ('level','free_points','stats')}
        and op == dict(body,kind='allocate_stat',status='confirmed',observed={k:copy(after['player'][k]) for k in ('stats','free_points','budget')})
        and after['player']['free_points'] == 24 and report['closes'] == [dict(epoch=body['epoch'],complete=True,roles=['login','manager','zone'])],
        'Completed unique power receipt/owned close missing')
    require([r['path'] for r in report['requests']] == list(POSTS)
        and report['packet_counts'].get('zone:send:187',0)-report['allocation_counts_before'].get('zone:send:187',0) == 1
        and report['packet_counts'].get('zone:receive:188',0)>report['allocation_counts_before'].get('zone:receive:188',0), 'Real BB/BC evidence missing')
    return after


VIEW = """()=>({epoch:worldPreview.live.epoch,ready:worldPreview.live.ready,same_world:growthUI.world===gameplay.world,
 player:structuredClone(growthUI.world.player),busy:growthUI.busy,choice:growthUI.choice?{attribute:growthUI.choice.attribute,expected:structuredClone(growthUI.choice.expected)}:null,
 receipt:structuredClone(growthUI.operation),confirm_disabled:document.getElementById('growth-confirm').disabled,
 preview:document.getElementById('growth-preview').textContent,status:document.getElementById('growth-status').textContent,
 values:Object.fromEntries(['name','level','vitals','free-points','power','quick','accuracy','luck'].map(k=>[k,document.getElementById('role-'+k).textContent]))})"""


class Run(base.Run):
    def __init__(self,*args,prior,reference,allocation_file=None):
        super().__init__(*args); self.prior=prior; self.reference=reference; self.allocation_file=allocation_file
        self.budget=Budget(self.args.mode); self.actor=None; self.body=None; self.settled=None; self.entry_counts=None
        self.end=time.monotonic()+100
        self.report.update(tool='T419',mode=self.args.mode,prior_report=PRIOR,prior_report_sha256=PRIOR_SHA,
            allocation_report=self.args.allocation_report,allocation_report_sha256=self.args.allocation_report_sha256,
            limits=['One existing slot2 level6 login per invocation; no movement/combat/creation/skills/assets/SQL.',
                'Only saved level/free/stats/GP/SP/full public assets compared across epochs; actual cell/entity/budget retained.',
                'Allocate mode: local cancel then one normal power confirm. Unknown results never retried.',
                'Reentry mode: read-only role view then normal logout; no allocation allowed.',
                'PID/cwd/loaded source attested by root; snapshots/counters do not establish raw packet order.'])

    def inspect(self,state):
        entry.owner(state,self.epoch); audit(state,self.budget,ready=state.get('ready') is True)
        self.report['latest_growth_operation']=copy(state.get('growth_operation'))
        self.report['latest_growth_operations']=copy(state.get('growth_operations'))
        require(state.get('phase') not in ('failed','reconnecting'), 'Recovery forbids more actions')
        if state.get('ready'):
            self.report['last_public']={k:copy(state['world'].get(k)) for k in base.FIELDS}; self.save()
            value=public(state,self.epoch,self.actor)
            if self.baseline is not None:
                stable(self.settled or self.baseline,value,allocating=self.body is not None and self.settled is None)
                counts=selection.counters(state)
                require(all(counts.get(k,0)==self.entry_counts.get(k,0) for k in ('zone:receive:182','zone:receive:184')), 'Independent B6/B8 growth; close only')
            self.report.update(latest_public=value,packet_counts=selection.counters(state)); self.save()
        return state

    def guard(self,route):
        req=route.request
        try:
            self.bounded(); path=urlsplit(req.url).path; body=req.post_data_json if req.method=='POST' else None
            require(permitted(req.method,req.url,self.static,self.stage,self.owned,body),'Outside normal reentry allowlist')
            if req.method=='POST':
                require(not self.report['errors'],'Earlier browser error'); unchanged(self.source,self.head)
                if self.allocation_file: require(hashlib.sha256(base.read_regular(self.allocation_file)).hexdigest()==self.args.allocation_report_sha256,'Prior allocation report changed')
                state=self.state()
                if path==LOGIN:self.preflight(state)
                else:self.inspect(state)
                if path==SELECT: require(digest(body)==digest(lobby(state,self.epoch,self.prior['protected_full_rows'])),'Fresh slot2 selection differs')
                if path==ALLOCATE:
                    require(self.args.mode=='allocate','Passive mode forbids allocation')
                    self.body=allocation(state,self.epoch,body,self.baseline,self.report.get('cancel_zero_post'))
                    self.before_counts=selection.counters(state)
                    self.report.update(allocation_before=public(state,self.epoch,self.actor),allocation_intent=self.body,allocation_counts_before=self.before_counts)
                if path==LOGOUT:require(body=={},'Normal logout body required')
                self.budget.claim(path)
                if path==LOGIN:self.owned=True;self.report['ended_offline']=False
                self.report['requests'].append(dict(path=path,method='POST',stage=self.stage,body=body));self.save()
            route.continue_()
        except BaseException as error:
            self.report['errors'].append(dict(source='blocked_request',stage=self.stage,error=safe_error(error)));self.save();route.abort()

    def response(self,reply):
        super().response(reply)
        if urlsplit(reply.url).path==ALLOCATE:self.report['responses'].append(dict(path=ALLOCATE,status=reply.status,stage=self.stage))

    def role(self):
        view=self.page.evaluate(VIEW); p=self.inspect(self.state())['world']['player']
        require(view['epoch']==self.epoch and view['ready'] and view['same_world'] and view['player']==p,'Role authority differs')
        require(view['values']['name']==p['name'] and view['values']['level']==str(p['level'])
            and view['values']['free-points']==str(p['free_points'])
            and view['values']['vitals']==f"HP {p['stats'][10]}/{p['stats'][12]} · MP {p['stats'][11]}/{p['stats'][13]}"
            and all(view['values'][k]==str(p['stats'][i]) for i,k in enumerate(('power','quick','accuracy','luck'),1)), 'Actual role values differ')
        return view

    def preview(self):
        self.page.locator('#growth-power').click();view=self.role()
        require(view['choice']==dict(attribute='power',expected={k:copy(self.baseline['player'][k]) for k in ('level','free_points','stats')})
            and not view['confirm_disabled'] and '消耗 1 自由属性点' in view['preview'],'Normal power preview missing')
        return view

    def normal(self):
        self.preflight(self.state());self.report['ended_offline']=True
        from playwright.sync_api import sync_playwright
        self.playwright=sync_playwright().start()
        self.browser=self.playwright.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True,timeout=15000,args=['--disable-background-networking'])
        context=self.browser.new_context(viewport={'width':1440,'height':1100},service_workers='block');context.route('**/*',self.guard)
        context.route_web_socket('**/*',lambda ws:(self.report['errors'].append(dict(source='blocked_websocket')),ws.close()))
        self.page=context.new_page();self.page.set_default_timeout(10000)
        self.page.on('pageerror',lambda e:self.report['errors'].append(dict(source='pageerror',error=safe_error(e))))
        self.page.on('response',self.response);self.page.goto(ORIGIN+'/')
        self.page.wait_for_function('()=>!!window.growthUI&&!!window.worldPreview&&!!window.characterSelectionUI')
        self.stage='login';self.click('#character-login',LOGIN)
        state=self.wait(lambda s:s.get('phase')=='selecting');self.identity=lobby(state,self.epoch,self.prior['protected_full_rows'])
        self.report['protected_full_rows']=copy(state['character_selection']['characters'][:2]);self.report['listed_full_rows']=copy(state['character_selection']['characters'])
        self.page.wait_for_function('id=>characterSelectionUI.valid&&characterSelectionUI.selection?.selection_id===id',arg=self.identity['selection_id'])
        self.stage='select';self.page.locator('#character-selection input[type="radio"][value="2"]').check()
        with self.page.expect_response(lambda r:r.url==ORIGIN+SELECT) as reply:self.page.locator('#character-selection').get_by_role('button',name='进入游戏',exact=True).click()
        require(reply.value.status==200,'Selection unknown; never retry');state=self.wait(lambda s:s.get('ready') is True)
        self.baseline=public(state,self.epoch);self.actor=self.baseline['player']['entity_id'];self.entry_counts=selection.counters(state)
        self.report['entry_public']=copy(self.baseline);self.report['entry_visible_entities']=entry.visible_entities(state);saved(self.baseline,self.reference)
        self.report['natural_growth_saved' if self.args.mode=='allocate' else 'allocation_saved']=True
        self.page.wait_for_function('e=>worldPreview.live.ready&&worldPreview.live.epoch===e&&growthUI.world===gameplay.world',arg=self.epoch)
        self.stage='role';self.page.keyboard.press('y');require(self.page.locator('#role-panel').is_visible(),'Normal Y role entry missing')
        self.report['entry_role_view']=self.role();entry.Run.shot_panel(self,'#role-panel','01-saved-role.png')
        if self.args.mode=='allocate':
            self.stage='cancel';self.report['cancel_preview']=self.preview();count=len(self.report['requests'])
            self.page.locator('#growth-cancel').click();view=self.role();current=self.inspect(self.state())
            require(view['choice'] is None and not view['busy'] and view['confirm_disabled'] and '未发送加点请求' in view['status']
                and len(self.report['requests'])==count and ALLOCATE not in self.budget.used
                and selection.counters(current).get('zone:send:187',0)==0,'Cancel must emit zero allocation/BB')
            self.report['cancel_zero_post']=True;entry.Run.shot_panel(self,'#role-panel','02-cancel-zero-send.png')
            self.stage='preview';self.report['allocation_preview']=self.preview();self.stage='allocate';self.click('#growth-confirm',ALLOCATE)
            state=self.wait(lambda s:(s.get('growth_operation') or {}).get('status') in ('confirmed','unconfirmed','conflict'))
            receipt=confirmation(state,self.epoch,self.body,self.before_counts,self.baseline)
            self.settled=public(state,self.epoch,self.actor)
            self.page.wait_for_function('id=>growthUI.operation?.request_id===id&&growthUI.operation.status==="confirmed"&&!growthUI.busy',arg=self.body['request_id'])
            view=self.role();require(view['receipt']==receipt and '服务器已确认' in view['status'],'Current authoritative UI receipt missing')
            self.report.update(allocation_receipt=receipt,role_view=view);entry.Run.shot_panel(self,'#role-panel','03-real-receipt.png')
        state=self.inspect(self.state());self.report['after_public']=public(state,self.epoch,self.actor)
        self.report['final_visible_entities']=entry.visible_entities(state)
        require(STATIC<=self.report['assets'].keys(),'Actual HTTP static bodies missing')
        self.stage='logout';self.click('#live-disconnect',LOGOUT);ended=self.state()
        self.report['closes'].append(base.validate_closed(ended,self.epoch,1));self.owned=False;self.report['ended_offline']=True
        audit(ended,self.budget,ready=True)
        expected=[LOGIN,SELECT]+([ALLOCATE] if self.args.mode=='allocate' else [])+[LOGOUT]
        require([r['path'] for r in self.report['requests']]==expected,'Exact normal POST sequence differs')
        require(any(r['path']=='/api/events' and r['status']==200 for r in self.report['responses']),'Actual SSE missing')
        self.report['status']='observed'

    def execute(self):
        try:self.normal()
        except BaseException as error:self.report.update(status='failed',failed_stage=self.stage,error=safe_error(error))
        finally:
            if self.owned:
                self.stage='cleanup';self.end=time.monotonic()+35;self.remaining=8
                try:
                    self.report['closes'].append(entry.cleanup_owned(self.opener,self.state,self.epoch,self.budget,self.post_record))
                    self.owned=False;self.report['ended_offline']=True
                except BaseException as error:self.report.update(cleanup_error=safe_error(error),root_action_required=True)
            for obj,method in ((self.browser,'close'),(self.playwright,'stop')):
                if obj:
                    try:getattr(obj,method)()
                    except BaseException as error:self.report['errors'].append(dict(source='browser_cleanup',error=safe_error(error)))
            try:
                unchanged(self.source,self.head)
                require(all(hashlib.sha256(base.read_regular(ROOT/('web/index.html' if p=='/' else 'web/'+p.lstrip('/')))).hexdigest()==sha for p,sha in self.report['assets'].items()),'Observed static changed')
                self.report.update(source_hashes_stable=True,assets_stable=True,source_sha256_end=self.source,commit_end=self.head)
            except BaseException as error:self.report.update(status='failed',source_error=safe_error(error))
            if self.report['errors'] or self.owned:self.report['status']='failed'
            self.report['post_counts']=self.budget.counts;self.report['finished_utc']=datetime.now(timezone.utc).isoformat();self.save()
            print(json.dumps({k:self.report.get(k) for k in ('status','mode','ended_offline','root_action_required')}))
        return 0 if self.report['status']=='observed' else 1


def main(argv=None):
    argv=list(sys.argv[1:] if argv is None else argv);flags=[v.split('=',1)[0] for v in argv if v.startswith('--')]
    require(len(flags)==len(set(flags)),'Duplicate option refused');parser=base.parser();parser.description=__doc__
    parser.add_argument('--mode',choices=('allocate','reentry'))
    parser.add_argument('--allocation-report');parser.add_argument('--allocation-report-sha256');args=parser.parse_args(argv)
    if args.print_source_digest:
        require(all(v in (None,False) for k,v in vars(args).items() if k!='print_source_digest'),'Digest cannot execute')
        print(digest(hashes()));return 0
    require(args.mode and args.exclusive_root_lease and args.output and args.gateway_owner_cwd==str(ROOT)
        and type(args.gateway_owner_pid) is int and args.gateway_owner_pid>0 and type(args.expected_offline_epoch) is int and args.expected_offline_epoch>=0
        and ((args.fresh_start and args.expected_close_epoch is None and args.expected_zone_connections==0) or
             (not args.fresh_start and type(args.expected_close_epoch) is int and args.expected_close_epoch==args.expected_offline_epoch-1 and args.expected_zone_connections in (0,1))), 'Root lease/fresh runtime/offline attestations required')
    source,head=hashes(),selection.commit();require(head==args.source_commit and digest(source)==args.source_digest,'Frozen source mismatch')
    tracked=base.tree_sources(source,head);require(set(OWN)|{PRIOR}<=tracked.keys(),'Committed driver/evidence required')
    loaded=base.tree_sources(source,args.loaded_gateway_commit,gateway_only=True)
    path=ROOT/args.output;require(not any(p.is_symlink() for p in (path,*path.parents)),'Output symlink refused');out=path.resolve()
    require(out.parent==ROOT/'var' and re.fullmatch('t419-[A-Za-z0-9_-]+',out.name) and not out.exists(),'Fresh dedicated output required')
    prior=json.loads(base.read_regular(ROOT/PRIOR));reference=prior['allocation_before'];allocation_file=None
    if args.mode=='reentry':
        require(args.allocation_report and re.fullmatch('[0-9a-f]{64}',args.allocation_report_sha256 or ''),'Pinned allocation report required')
        allocation_file=ROOT/args.allocation_report;raw=base.read_regular(allocation_file)
        require(hashlib.sha256(raw).hexdigest()==args.allocation_report_sha256,'Allocation report SHA differs')
        reference=prior_allocation(json.loads(raw),prior)
    else:require(args.allocation_report is None and args.allocation_report_sha256 is None,'Allocate uses only pinned T415')
    out.mkdir();run=Run(args,source,head,loaded,out,prior=prior,reference=reference,allocation_file=allocation_file)
    run.report['tool_tracked_tree_sha256']=tracked;return run.execute()


if __name__=='__main__':
    try:raise SystemExit(main())
    except Exception as error:
        print(json.dumps(dict(status='failed',failed_stage='preflight',error=safe_error(error))));raise SystemExit(1)
