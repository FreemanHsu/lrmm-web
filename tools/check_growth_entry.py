"""T407 root-only real role panel / zero-point gate / T398 bottle reentry.

Only normal login/select/logout POSTs. No allocation, asset operation, retries,
SQL, credential files or process control. Import/help/source digest are offline.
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
_spec = importlib.util.spec_from_file_location('t407_base', ROOT/'tools/check_equipment_live.py')
base = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(base)
selection, helper = base.selection, base.helper
require, digest, copy, safe_error = base.require, base.digest, base.copy, base.safe_error
POSTS = ['/api/login', '/api/characters/select', '/api/logout']
PRIOR = 'docs/evidence/t398-injured-potion-01/report.json'
PRIOR_SHA = '71c962e515de5907afb468d96ae64d1035b37c3635d5e655a8772460aec0310e'
OWN = ('tools/check_growth_entry.py', 'tests/unit/test_growth_entry_driver.py', 'docs/tasks/T407-growth-entry.md')
STATIC = {'/', '/growth-ui.js', '/play-shell.js', '/live-connection.js', '/gameplay-ui.js'}


def hashes():
    result = base.hashes()
    for name in (*OWN, PRIOR):
        result[name] = hashlib.sha256(base.read_regular(ROOT/name)).hexdigest()
    require(result[PRIOR] == PRIOR_SHA, 'Pinned T398 evidence changed')
    return result


def unchanged(source, head):
    require(hashes() == source and selection.commit() == head, 'Frozen sources changed')


def candidate(current, prior):
    """Selected persistence only; all other differences remain in full reports."""
    old = prior['after_public']
    require(current['player'].get('free_points') == 0 and type(current['player']['free_points']) is int,
            'Zero-point candidate required; never send allocation')
    require(current['inventory']['pocket'].get('18') == old['inventory']['pocket']['18']
            and old['inventory']['pocket']['18']['item'] == 3704
            and old['inventory']['pocket']['18']['count'] == 985,
            'T398 selected bottle persistence differs')
    require(current['inventory']['equipment'].get('6') == old['inventory']['equipment']['6']
            and '19' not in current['inventory']['pocket']
            and current['player']['gold'] == old['player']['gold'], 'Selected gear/GP differs')


class Budget:
    def __init__(self): self.used = set()
    def claim(self, path):
        require(path in POSTS and path not in self.used, 'Only single login/select/logout allowed')
        self.used.add(path)


def permitted(method, url, static, stage, owned, body=None, identity=None):
    if method == 'POST' and urlsplit(url).path not in POSTS: return False
    return base.permitted(method, url, static, stage, owned, body, identity)


VIEW = """()=>({epoch:worldPreview.live.epoch,ready:worldPreview.live.ready,
 player:structuredClone(growthUI.world.player),same_world:growthUI.world===gameplay.world,
 busy:growthUI.busy,choice:growthUI.choice,operation:growthUI.operation,
 values:Object.fromEntries(['name','level','vitals','free-points','power','quick','accuracy','luck'].map(k=>[k,document.getElementById('role-'+k).textContent])),
 disabled:['power','quick','accuracy','luck','confirm'].every(k=>document.getElementById('growth-'+k).disabled),
 status:document.getElementById('growth-status').textContent})"""


class Run(base.Run):
    def __init__(self, *args, prior):
        super().__init__(*args)
        self.prior = copy(prior); self.budget = Budget()
        self.report.update(tool='T407', observation_only=True, prior_report=PRIOR, prior_report_sha256=PRIOR_SHA,
            prior_after_public=copy(prior['after_public']), limits=[
                'Normal role/Y/zero-point gate and read-only selected T398 bottle persistence only; no BB allocation.',
                'Full entry/final assets retained, but only bottle18, equipment6, pocket19 absence and GP compared across login.',
                'No general timer/pet/raw-field persistence or SQL durability claim; no simulated browser events.',
                'Runtime PID/cwd/loaded commit independently attested by root.'])

    def inspect(self, state):
        base.owner(state, self.epoch); base.audit(state, self.budget.used)
        require(state.get('phase') not in ('failed','reconnecting'), 'Unexpected recovery; stop')
        if state.get('ready'):
            value = base.public_assets(state, self.epoch)
            self.report['latest_public'] = value; self.save()
            candidate(value, self.prior)
            require(state.get('growth_operation') is None and state.get('growth_operations') == [],
                    'Unexpected growth receipt')
        return state

    def guard(self, route):
        req = route.request
        try:
            self.bounded(); path=urlsplit(req.url).path
            body=req.post_data_json if req.method=='POST' else None
            require(permitted(req.method, req.url, self.static, self.stage, self.owned, body, self.identity),
                    'Outside read-only entry allowlist')
            if req.method == 'POST':
                require(not self.report['errors'], 'Earlier browser error'); unchanged(self.source, self.head)
                state=self.state()
                if path=='/api/login': self.preflight(state)
                else: self.inspect(state)
                if path=='/api/characters/select': require(base.lobby(state,self.epoch)==self.identity,'Lobby changed')
                self.budget.claim(path)
                if path=='/api/login': self.owned=True; self.report['ended_offline']=False
                self.post_record(path)
            route.continue_()
        except BaseException as error:
            self.report['errors'].append(dict(source='blocked_request',stage=self.stage,error=safe_error(error)))
            self.save(); route.abort()

    def shot_panel(self, panel, name):
        path=self.out/name; self.page.locator(panel).screenshot(path=str(path),timeout=5000)
        self.report['screenshots'].append(dict(file=name,sha256=hashlib.sha256(path.read_bytes()).hexdigest())); self.save()

    def normal(self):
        state=self.state(); self.preflight(state); self.report['ended_offline']=True
        self.report['offline_preflight']=copy(self.report['last_terminal_state'])
        from playwright.sync_api import sync_playwright
        self.playwright=sync_playwright().start()
        self.browser=self.playwright.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
            headless=True,timeout=15000,args=['--disable-background-networking'])
        context=self.browser.new_context(viewport={'width':1440,'height':1100},service_workers='block')
        context.route('**/*',self.guard)
        context.route_web_socket('**/*',lambda ws:(self.report['errors'].append(dict(source='blocked_websocket')),ws.close()))
        self.report['browser']=dict(version=self.browser.version,executable='Google Chrome')
        self.page=context.new_page(); self.page.set_default_timeout(10000)
        self.page.on('pageerror',lambda e:self.report['errors'].append(dict(source='pageerror',error=safe_error(e))))
        self.page.on('response',self.response); self.page.goto(base.ORIGIN+'/')
        self.page.wait_for_function('()=>!!window.growthUI&&!!window.characterSelectionUI&&!!window.worldPreview')
        self.stage='login'; self.click('#character-login','/api/login')
        state=self.wait(lambda s:s.get('phase')=='selecting'); self.identity=base.lobby(state,self.epoch)
        self.report['selected_identity']=copy(self.identity)
        self.page.wait_for_function('id=>characterSelectionUI.visible&&characterSelectionUI.valid&&characterSelectionUI.selection?.selection_id===id',arg=self.identity['selection_id'])
        self.stage='select'; self.page.locator('#character-selection input[type="radio"][value="0"]').check()
        with self.page.expect_response(lambda r:r.url==base.ORIGIN+'/api/characters/select') as reply:
            self.page.locator('#character-selection').get_by_role('button',name='进入游戏',exact=True).click()
        require(reply.value.status==200,'Selection failed')
        state=self.wait(lambda s:s.get('ready') is True)
        self.baseline=base.public_assets(state,self.epoch); self.report['entry_public']=copy(self.baseline)
        self.page.wait_for_function('e=>worldPreview.live.ready&&worldPreview.live.epoch===e&&growthUI.world===gameplay.world',arg=self.epoch)
        self.stage='role'; self.page.locator('[data-panel-target="role-panel"]').click()
        require(self.page.locator('#role-panel').is_visible(),'Normal role entry absent')
        view=self.page.evaluate(VIEW)
        require(view['epoch']==self.epoch and view['ready'] and view['same_world'] and not view['busy']
                and view['choice'] is None and view['operation'] is None and view['disabled']
                and view['values']['free-points']=='0' and '没有可分配' in view['status'], 'Zero-point gate/UI differs')
        for index,key in enumerate(('power','quick','accuracy','luck'),1):
            require(view['values'][key]==str(view['player']['stats'][index]), 'Role actual stat differs')
        require(view['player']['stats'][1:5]==self.baseline['player']['stats'][1:5], 'Role stats differ from HTTP authority')
        self.report['role_view']=view; self.shot_panel('#role-panel','01-role-zero-points.png')
        self.page.keyboard.press('y'); require(self.page.locator('#role-panel').is_hidden(),'Y close failed')
        self.page.keyboard.press('y'); require(self.page.locator('#role-panel').is_visible(),'Y open failed')
        self.page.locator('[data-panel-target="bag-panel"]').click()
        require(self.page.locator('#bag-grid [data-slot="18"]').get_attribute('data-count')=='985','Normal bag count differs')
        self.shot_panel('#bag-panel','02-saved-bottle-985.png')
        state=self.inspect(self.state()); self.report['after_public']=base.public_assets(state,self.epoch)
        self.report['packet_counts']=base.audit(state,self.budget.used)
        require(STATIC<=self.report['assets'].keys(),'Actual required statics absent')
        self.stage='logout'; self.click('#live-disconnect','/api/logout'); ended=self.state()
        self.report['closes'].append(base.validate_closed(ended,self.epoch,1)); self.owned=False; self.report['ended_offline']=True
        base.audit(ended,self.budget.used)
        require([r['path'] for r in self.report['requests']]==POSTS,'Exact passive POST sequence differs')
        require(any(r['path']=='/api/events' and r['status']==200 for r in self.report['responses']),'Actual SSE absent')
        self.report.update(status='observed',role_zero_points_verified=True,selected_bottle_reentry_verified=True)

    def execute(self):
        try: self.normal()
        except BaseException as error: self.report.update(status='failed',failed_stage=self.stage,error=safe_error(error))
        finally:
            if self.owned:
                self.stage='cleanup'; self.end=time.monotonic()+35; self.remaining=8
                try:
                    state=self.state()
                    if helper.is_offline(state):
                        zones=(state.get('transport',{}).get('last_close') or {}).get('roles',[]).count('zone')
                        require(zones in (0,1),'Unknown close'); closed=base.validate_closed(state,self.epoch,zones)
                    else: closed=base.cleanup_logout(self.opener,self.state,self.epoch,self.budget,self.post_record)
                    self.report['closes'].append(closed); self.owned=False; self.report['ended_offline']=True
                except BaseException as error: self.report.update(cleanup_error=safe_error(error),root_action_required=True)
            for obj,method in ((self.browser,'close'),(self.playwright,'stop')):
                if obj:
                    try: getattr(obj,method)()
                    except BaseException as error: self.report['errors'].append(dict(source='browser_cleanup',error=safe_error(error)))
            try:
                unchanged(self.source,self.head)
                require(all(hashlib.sha256(base.read_regular(ROOT/('web/index.html' if p=='/' else 'web/'+p.lstrip('/')))).hexdigest()==sha
                    for p,sha in self.report['assets'].items()),'Observed resources changed')
                self.report.update(assets_stable=True,source_sha256_end=self.source,commit_end=self.head,source_hashes_stable=True)
            except BaseException as error: self.report.update(status='failed',source_error=safe_error(error))
            if self.report['errors'] or self.owned: self.report['status']='failed'
            self.report['finished_utc']=datetime.now(timezone.utc).isoformat(); self.save()
            print(json.dumps({k:self.report.get(k) for k in ('status','failed_stage','ended_offline','root_action_required')}))
        return 0 if self.report['status']=='observed' else 1


def main(argv=None):
    argv=list(sys.argv[1:] if argv is None else argv); flags=[v.split('=',1)[0] for v in argv if v.startswith('--')]
    require(len(flags)==len(set(flags)),'Duplicate option refused'); args=base.parser().parse_args(argv)
    if args.print_source_digest:
        require(all(v in (None,False) for k,v in vars(args).items() if k!='print_source_digest'),'Digest cannot execute')
        print(digest(hashes())); return 0
    require(args.exclusive_root_lease and args.output and args.gateway_owner_cwd==str(ROOT)
        and type(args.gateway_owner_pid) is int and args.gateway_owner_pid>0
        and type(args.expected_offline_epoch) is int and args.expected_offline_epoch>=0
        and ((args.fresh_start and args.expected_close_epoch is None and args.expected_zone_connections==0)
             or (not args.fresh_start and type(args.expected_close_epoch) is int
                 and args.expected_close_epoch==args.expected_offline_epoch-1 and args.expected_zone_connections in (0,1))),
        'Root lease and fresh runtime/offline attestations required')
    source,head=hashes(),selection.commit()
    require(head==args.source_commit and digest(source)==args.source_digest,'Frozen source mismatch')
    tracked=base.tree_sources(source,head); require(set(OWN)|{PRIOR}<=tracked.keys(),'Committed tool/evidence required')
    loaded=base.tree_sources(source,args.loaded_gateway_commit,gateway_only=True)
    path=ROOT/args.output
    require(not any(p.is_symlink() for p in (path,*path.parents)),'Output symlink refused')
    out=path.resolve()
    require(out.parent==ROOT/'var' and re.fullmatch('t407-growth-entry-[A-Za-z0-9_-]+',out.name) and not out.exists(),'Fresh dedicated output required')
    prior=json.loads(base.read_regular(ROOT/PRIOR)); require(prior['status']=='observed','Prior sample not observed')
    out.mkdir(); run=Run(args,source,head,loaded,out,prior=prior); run.report['tool_tracked_tree_sha256']=tracked
    return run.execute()


if __name__=='__main__':
    try: raise SystemExit(main())
    except Exception as error:
        print(json.dumps(dict(status='failed',failed_stage='preflight',error=safe_error(error)))); raise SystemExit(1)
