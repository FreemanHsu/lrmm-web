"""T395 root-only normal reentry after the pinned T392 9004 round trip.

Import/help/digest/unit tests are offline. Only login/select/logout POSTs; never
88/89, movement, combat, assets, retries, SQL, credentials or process control.
"""
import argparse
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
_spec = importlib.util.spec_from_file_location('t395_equipment', ROOT/'tools/check_equipment_live.py')
base = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(base)
selection, helper = base.selection, base.helper
require, digest, copy, safe_error, ORIGIN = base.require, base.digest, base.copy, base.safe_error, base.ORIGIN
public_assets, owner, lobby, validate_closed = base.public_assets, base.owner, base.lobby, base.validate_closed
cleanup_logout = base.cleanup_logout
PRIOR = 'docs/evidence/t392-equipment-live-02/report.json'
PRIOR_SHA = 'e5e8f86bbc5d828943c07af0f406092aa4ef4771478da6db069cc4e8238fc14c'
PRIOR_COMMIT = 'e593c10f6a74873c91e40df4560f4a3e42e532a5'
PRIOR_LOADED = '2f19f8560649cf1941a542b849235f69803d6bbc'
OWN = ('tools/check_equipment_reentry.py', 'tests/unit/test_equipment_reentry_driver.py', 'docs/tasks/T395-equipment-reentry.md')
POSTS = ['/api/login', '/api/characters/select', '/api/logout']
SELECTED = dict(slot=6,item=9004,count=1,option=8,option_level=10,duration=0,synergy=194,synergy_level=24)


def hashes():
    result = base.hashes()
    for name in (*OWN, PRIOR):
        result[name] = hashlib.sha256(base.read_regular(ROOT/name)).hexdigest()
    require(result[PRIOR] == PRIOR_SHA, 'Pinned T392 bytes changed')
    return result


def tree_sources(source, head, *, gateway_only=False):
    result = base.tree_sources(source, head, gateway_only=gateway_only)
    if not gateway_only:
        require(set(OWN)|{PRIOR} <= result.keys(), 'Committed T395 and pinned evidence required')
    return result


def unchanged(source, head):
    require(hashes() == source and selection.commit() == head, 'Frozen sources changed')


def unique_pairs(pairs):
    value = {}
    for key, item in pairs:
        require(key not in value, 'Duplicate JSON key')
        value[key] = item
    return value


def selected_assets(public):
    require(digest(public['inventory']['equipment'].get('6')) == digest(SELECTED)
            and '19' not in public['inventory']['pocket']
            and public['map'] == '111'
            and all(type(public['player'].get(k)) is int and public['player'][k] == v
                    for k,v in dict(type=0,level=200,gold=4172224835).items())
            and public['player']['name'] == 'arlen1707' and public['player']['cell'] == [176,116],
            'Selected 9004 complete record, owner, balance or position differs')
    return copy(public['inventory']['equipment']['6'])


def pinned_prior(raw=None):
    raw = base.read_regular(ROOT/PRIOR) if raw is None else raw
    require(type(raw) is bytes and hashlib.sha256(raw).hexdigest() == PRIOR_SHA, 'Pinned T392 SHA differs')
    report = json.loads(raw, object_pairs_hook=unique_pairs)
    require(report['tool']=='T392' and report['status']=='observed' and report['errors']==[]
            and report['synthetic_events'] is False and report['actual_game_server'] is True
            and report['commit_start']==report['commit_end']==PRIOR_COMMIT
            and report['loaded_gateway_commit']==PRIOR_LOADED
            and all(report[k] is True for k in ('ended_offline','source_hashes_stable','assets_stable','refresh_zero_action')),
            'Actual completed fixed T392 required')
    require(report['closes']==[validate_closed(report['last_terminal_state'],51,1)]
            and [r['path'] for r in report['requests']]==base.POSTS
            and report['after_public']['epoch']==51
            and report['before_public']['inventory']==report['after_public']['inventory'], 'Pinned T392 round trip differs')
    selected_assets(report['after_public'])
    require(report['equip']['receipt']['item']==dict(SELECTED,slot=19)
            and report['equip']['receipt']['epoch']==51 and report['equip']['receipt']['status']=='confirmed',
            'Pinned equip receipt differs')
    return report


def differences(before, after, path=()):
    """Retain every changed leaf, including additions/removals and type changes."""
    if type(before) is dict and type(after) is dict:
        result=[]
        for key in sorted(before.keys()|after.keys()):
            if key not in before or key not in after:
                result.append(dict(path=list(path+(key,)),before=copy(before.get(key)),after=copy(after.get(key)),
                                   before_present=key in before,after_present=key in after))
            else: result.extend(differences(before[key],after[key],path+(key,)))
        return result
    if type(before) is list and type(after) is list and len(before)==len(after):
        return [row for i,(a,b) in enumerate(zip(before,after)) for row in differences(a,b,path+(i,))]
    return [] if type(before) is type(after) and before==after else [dict(path=list(path),before=copy(before),after=copy(after))]


def compare_reentry(prior, current):
    require(type(current.get('epoch')) is int and current['epoch']>prior['epoch'], 'Later entry epoch required')
    selected_ok = digest(current['inventory']['equipment'].get('6'))==digest(SELECTED) and '19' not in current['inventory']['pocket']
    rows = differences(prior,current)
    metadata = {'generation','projection_revision','provenance','record_hex','raw_hash','origin'}
    for row in rows:
        path=row['path']; category='unknown_asset_difference'
        if path==['epoch'] or path==['player','entity_id']: category='entry_metadata'
        elif (path==['player','free_points'] and row.get('before_present') is True
              and row.get('after_present') is False and type(row['before']) is int and row['before']==0):
            # T392 BC03 adds free_points=0. entry.map_entry (66) does not
            # project this key. Preserve absence, never synthesize the old 0.
            category='known_projection_unavailable'
        elif len(path)>=3 and path[0]=='pets' and path[2] in metadata: category='entry_evidence'
        elif (len(path)==4 and path[0]=='inventory' and path[3]=='duration'
              and type(row['before']) is int and type(row['after']) is int and 0<row['after']<row['before']):
            category='timer_decrease_unverified'
        row['classification']=category
    raw_comparison={}
    for key in sorted(prior['pets'].keys() & current['pets'].keys()):
        old,new=prior['pets'][key],current['pets'][key]
        a,b=bytes.fromhex(old['origin']['record_hex']),bytes.fromhex(new['origin']['record_hex'])
        require(len(a)==len(b)==120, 'Complete original pet records required')
        changed=[i for i in range(120) if a[i]!=b[i]]
        # BC can supersede original entry stats. Compare current parsed stats
        # separately above; never equate the old original stats with final view.
        explained=set(range(62,90))|{100}|set(range(96,100))
        unknown=[i for i in changed if i not in explained]
        raw_comparison[key]=dict(before_sha256=hashlib.sha256(a).hexdigest(),after_sha256=hashlib.sha256(b).hexdigest(),
            changed_bytes=[dict(offset=i,before=a[i],after=b[i]) for i in changed],unknown_offsets=unknown,
            wire96_basis='docs/tasks/T373-pet-reentry-timer.md',original_stats_are_not_latest_projection=True)
    blocked=[r for r in rows if r['classification']=='unknown_asset_difference']
    raw_unknown=any(r['unknown_offsets'] for r in raw_comparison.values())
    return dict(selected_equipment_matches=selected_ok,blocking_differences=blocked,raw_comparison=raw_comparison,
        differences=rows,unknown_raw_difference=raw_unknown,accepted_scope=selected_ok and not blocked and not raw_unknown,
        all_assets_identical=not rows,all_asset_semantics_verified=not rows,
        timer_semantics_verified=not any(r['classification']=='timer_decrease_unverified' for r in rows),
        free_points_persistence_verified=False,
        projection_gap_basis='gateway/entry.py::map_entry; gateway/standalone.py BC03 free_points projection',
        database_persistence_verified=False,permanent_pet_identity_inferred=False)


def historical_receipt(state, prior):
    expected=dict(copy(prior['equip']['receipt']),prior_session=True)
    require(state['epoch']>51 and digest(state.get('equipment_operation'))==digest(expected)
            and state.get('equipment_operations')==[], 'Only fixed historical T392 receipt and empty current history required')
    return expected


def validate_report(report):
    """Offline independent report checks; observations never prove SQL durability."""
    prior=pinned_prior()
    require(report.get('tool')=='T395' and report.get('status')=='observed'
            and report.get('errors')==[] and report.get('synthetic_events') is False
            and report.get('root_action_required') is not True and 'cleanup_error' not in report
            and all(report.get(k) is True for k in ('actual_game_server','observation_only','ended_offline',
                'selected_equipment_reentry_verified','normal_bag_ui_verified','refresh_zero_action',
                'source_hashes_stable','assets_stable')), 'Successful actual limited T395 required')
    require(report['prior_report']==PRIOR and report['prior_report_sha256']==PRIOR_SHA
            and digest(report['prior_after_public'])==digest(prior['after_public']), 'Fixed predecessor differs')
    current=report['reentry_public']; selected_assets(current)
    comparison=compare_reentry(prior['after_public'],current)
    require(comparison['accepted_scope'] and report['comparison']==comparison
            and digest(current)==digest(report['after_public'])==digest(report['last_public'])
            and report.get('same_entry_differences')==[], 'Final reentry comparison differs')
    require(report['historical_equipment_receipt']==dict(prior['equip']['receipt'],prior_session=True)
            and [r['path'] for r in report['requests'] if r['method']=='POST']==POSTS
            and report['closes']==[validate_closed(report['last_terminal_state'],current['epoch'],1)],
            'Passive requests, historical receipt or close differs')
    source=report['source_sha256_start']
    require(source==report['source_sha256_end'] and digest(source)==report['source_digest']
            and report['commit_start']==report['commit_end']
            and re.fullmatch('[0-9a-f]{40}',report['commit_start'])
            and set(OWN)|{PRIOR} <= report['tool_tracked_tree_sha256'].keys()
            and base.REQUIRED_STATIC <= report['assets'].keys(), 'Frozen evidence envelope differs')
    return comparison


class Budget:
    def __init__(self): self.used=set()
    def claim(self,path):
        require(path in POSTS and path not in self.used, 'Only one login/select/logout; never resend')
        self.used.add(path)


def permitted(method,url,static,stage,owned,body=None,identity=None):
    if method=='POST' and urlsplit(url).path not in POSTS: return False
    return base.permitted(method,url,static,stage,owned,body,identity)


def audit(state, used):
    require(not (set(used)-set(POSTS)), 'Forbidden action budget')
    return base.audit(state,set(used))


UI_VIEW = """()=>({epoch:worldPreview.live.epoch,ready:worldPreview.live.ready,busy:equipmentUI.busy,
 same_world:equipmentUI.world===gameplay.world,operation:equipmentUI.operation,previous:equipmentUI.previousOperation,
 status:document.getElementById('equipment-status').textContent,
 worn:[...document.getElementById('equipment-worn').options].map(x=>({value:x.value,text:x.textContent})),
 confirm_disabled:document.getElementById('equipment-confirm').disabled,choice:equipmentUI.choice,
 inventory:equipmentUI.world.inventory,player:equipmentUI.world.player})"""


class Run(base.Run):
    def __init__(self,*args,prior,**kwargs):
        super().__init__(*args,**kwargs)
        self.prior=copy(prior); self.budget=Budget()
        self.report.update(tool='T395',observation_only=True,prior_report=PRIOR,prior_report_sha256=PRIOR_SHA,
            prior_after_public=copy(prior['after_public']),selected_equipment_reentry_verified=False,
            actual_loaded_static_sha256=self.report['assets'],
            limits=['Normal slot0 arlen1707 login/select/bag/reload/logout; exactly three POSTs; no asset action or retry.',
                    'Selected ordinary 9004 and non-timer functional assets strictly compared to pinned T392.',
                    'Every field/raw byte difference retained; timer decreases are observations, not verified timer semantics.',
                    'Pinned free_points int0 becoming absent on 66 is an explicit projection gap, not verified persistence or synthesized zero.',
                    'Unknown functional/raw asset differences stop. No SQL/crash durability or permanent pet identity claim.',
                    'PID/cwd/loaded source identity independently attested by root. No process or credential IO.'])

    def state(self):
        state=super().state()
        if self.owned and selection.owned_context(state,self.epoch,0) and state.get('ready') and state.get('world'):
            self.report['last_public']['epoch']=self.epoch
            self.save()
        return state

    def inspect(self,state):
        owner(state,self.epoch); audit(state,self.budget.used)
        require(state.get('phase') not in ('failed','reconnecting'), 'Recovery outside normal reentry scope')
        if state.get('ready'):
            value=public_assets(state,self.epoch)
            comparison=compare_reentry(self.prior['after_public'],value)
            self.report.update(reentry_public=value,comparison=comparison)
            self.save()  # Save complete evidence BEFORE any comparison can stop.
            selected_assets(value)
            require(comparison['accepted_scope'], 'Unknown asset difference; preserve evidence and stop')
            historical_receipt(state,self.prior)
            if self.baseline is not None:
                changed=differences(self.baseline,value)
                self.report['same_entry_differences']=changed; self.save()
                require(not changed, 'Same-entry assets changed during passive observation')
        return state

    def guard(self,route):
        req=route.request
        try:
            self.bounded(); path=urlsplit(req.url).path; body=req.post_data_json if req.method=='POST' else None
            require(permitted(req.method,req.url,self.static,self.stage,self.owned,body,self.identity), 'Request outside passive allowlist')
            if req.method=='POST':
                require(not self.report['errors'], 'Earlier browser error'); unchanged(self.source,self.head)
                state=self.state()
                if path=='/api/login': self.preflight(state)
                else: self.inspect(state)
                if path=='/api/characters/select': require(lobby(state,self.epoch)==self.identity, 'Current lobby changed')
                self.budget.claim(path)
                if path=='/api/login': self.owned=True; self.report['ended_offline']=False
                self.post_record(path)
            route.continue_()
        except BaseException as error:
            self.report['errors'].append(dict(source='blocked_request',stage=self.stage,error=safe_error(error))); self.save(); route.abort()

    def check_ui(self,receipt):
        self.page.wait_for_function('op=>equipmentUI.previousOperation?.request_id===op.request_id&&!equipmentUI.busy',arg=receipt)
        view=self.page.evaluate(UI_VIEW)
        require(view['epoch']==self.epoch and view['ready'] and view['same_world'] and not view['busy']
                and view['operation'] is None and view['previous']==receipt and view['choice'] is None
                and view['confirm_disabled'] and '上次操作记录' in view['status'] and '此记录不确认当前操作' in view['status']
                and view['inventory']==self.baseline['inventory']
                and view['player']==self.baseline['player']
                and any(r['value']=='6' and '装备槽 6' in r['text'] for r in view['worn']), 'Current bag or read-only historical receipt differs')
        return view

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
        self.page.wait_for_function('()=>!!window.equipmentUI&&!!window.characterSelectionUI&&!!window.worldPreview')
        self.stage='login'; self.click('#character-login','/api/login')
        state=self.wait(lambda s:s.get('phase')=='selecting'); self.identity=lobby(state,self.epoch)
        self.report['selected_identity']=copy(self.identity)
        self.page.wait_for_function('id=>characterSelectionUI.visible&&characterSelectionUI.valid&&characterSelectionUI.selection?.selection_id===id',arg=self.identity['selection_id'])
        self.stage='select'; self.page.locator('#character-selection input[type="radio"][value="0"]').check()
        with self.page.expect_response(lambda r:r.url==ORIGIN+'/api/characters/select') as reply:
            self.page.locator('#character-selection').get_by_role('button',name='进入游戏',exact=True).click()
        require(reply.value.status==200, 'Selection HTTP failed')
        state=self.wait(lambda s:s.get('ready') is True)
        self.baseline=public_assets(state,self.epoch)
        receipt=historical_receipt(state,self.prior)
        self.report.update(reentry_public=copy(self.baseline),historical_equipment_receipt=receipt)
        self.page.wait_for_function('e=>worldPreview.live.ready&&worldPreview.live.epoch===e&&equipmentUI.world===gameplay.world',arg=self.epoch)
        self.stage='bag'; self.page.locator('[data-panel-target="bag-panel"]').click()
        self.report['bag_view']=self.check_ui(receipt); self.shot('01-reentry-bag.png')
        old=audit(self.state(),self.budget.used)
        self.stage='refresh'; self.page.reload(wait_until='domcontentloaded')
        self.page.wait_for_function('()=>!!window.equipmentUI&&!!window.worldPreview')
        self.page.locator('#live-refresh').click()
        self.page.wait_for_function('()=>worldPreview.live.ready&&equipmentUI.world===gameplay.world')
        self.page.locator('[data-panel-target="bag-panel"]').click()
        state=self.inspect(self.state()); historical_receipt(state,self.prior)
        after=audit(state,self.budget.used)
        require(all(after.get(k,0)==v for k,v in old.items() if ':send:' in k and k!='zone:send:None'), 'Reload resent action')
        self.report.update(after_public=public_assets(state,self.epoch),refresh_view=self.check_ui(receipt),refresh_zero_action=True,
                           normal_bag_ui_verified=True,selected_equipment_reentry_verified=True)
        self.shot('02-reloaded-bag.png')
        require(base.REQUIRED_STATIC<=self.report['assets'].keys(), 'Actual static responses absent')
        self.stage='logout'; self.click('#live-disconnect','/api/logout'); ended=self.state()
        self.report['closes'].append(validate_closed(ended,self.epoch,1)); self.owned=False; self.report['ended_offline']=True
        audit(ended,self.budget.used)
        require([r['path'] for r in self.report['requests']]==POSTS, 'Exactly three normal POSTs required')
        require(any(r['path']=='/api/events' and r['status']==200 for r in self.report['responses']), 'Actual SSE absent')
        self.report['status']='observed'
    def execute(self):
        try: self.normal()
        except BaseException as error:
            self.report.update(status='needs_current_candidate' if type(error) is helper.HarnessFailure and str(error)=='needs_current_candidate' else 'failed',failed_stage=self.stage,error=safe_error(error))
        finally:
            if self.owned:
                self.stage='cleanup'; self.end=time.monotonic()+35; self.remaining=8
                try:
                    state=self.state()
                    if helper.is_offline(state):
                        close=state.get('transport',{}).get('last_close',{})
                        zones=close.get('roles',[]).count('zone'); require(zones in (0,1),'Unknown owned close')
                        result=validate_closed(state,self.epoch,zones)
                    else: result=cleanup_logout(self.opener,self.state,self.epoch,self.budget,self.post_record)
                    self.report['closes'].append(result); self.owned=False; self.report['ended_offline']=True
                except BaseException as error: self.report.update(cleanup_error=safe_error(error),root_action_required=True)
            for obj,method in ((self.browser,'close'),(self.playwright,'stop')):
                if obj:
                    try: getattr(obj,method)()
                    except BaseException as error: self.report['errors'].append(dict(source='browser_cleanup',error=safe_error(error)))
            try:
                unchanged(self.source,self.head)
                require(all(hashlib.sha256(base.read_regular(ROOT/('web/index.html' if p=='/' else 'web/'+p.lstrip('/')))).hexdigest()==sha
                            for p,sha in self.report.get('assets',{}).items()), 'Observed browser resources changed')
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
    require(out.parent==ROOT/'var' and re.fullmatch('t395-equipment-reentry-[A-Za-z0-9_-]+',out.name) and not out.exists(),'Fresh dedicated output required')
    return out


def parser():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for name in ('exclusive-root-lease','print-source-digest','fresh-start'): p.add_argument('--'+name,action='store_true')
    for name in ('source-commit','source-digest','loaded-gateway-commit','output','gateway-owner-cwd'): p.add_argument('--'+name)
    for name in ('expected-offline-epoch','expected-close-epoch','expected-zone-connections','gateway-owner-pid'): p.add_argument('--'+name,type=int)
    return p


def main(argv=None):
    argv=list(sys.argv[1:] if argv is None else argv); flags=[v.split('=',1)[0] for v in argv if v.startswith('--')]
    require(len(flags)==len(set(flags)),'Duplicate option refused'); args=parser().parse_args(argv)
    if args.print_source_digest:
        require(all(v in (None,False) for k,v in vars(args).items() if k!='print_source_digest'),'Digest cannot execute')
        print(digest(hashes())); return 0
    require(args.exclusive_root_lease and args.output and args.gateway_owner_cwd==str(ROOT)
            and type(args.gateway_owner_pid) is int and args.gateway_owner_pid>0
            and type(args.expected_offline_epoch) is int and args.expected_offline_epoch>=0
            and ((args.fresh_start and args.expected_close_epoch is None and args.expected_zone_connections==0)
                 or (not args.fresh_start and type(args.expected_close_epoch) is int
                     and args.expected_close_epoch==args.expected_offline_epoch-1 and args.expected_zone_connections==1)),
            'Root lease and fresh offline/runtime attestations required')
    prior=pinned_prior()
    source,head=hashes(),selection.commit()
    require(head==args.source_commit and digest(source)==args.source_digest,'Frozen source mismatch')
    tracked=tree_sources(source,head); loaded=tree_sources(source,args.loaded_gateway_commit,gateway_only=True)
    out=fresh_output(args.output); out.mkdir(exist_ok=False)
    run=Run(args,source,head,loaded,out,prior=prior); run.report['tool_tracked_tree_sha256']=tracked
    return run.execute()


if __name__=='__main__':
    try: raise SystemExit(main())
    except Exception as error:
        print(json.dumps(dict(status='failed',failed_stage='preflight',error=safe_error(error)))); raise SystemExit(1)
