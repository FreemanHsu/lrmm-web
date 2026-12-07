"""T474 root-only passive slot2 reentry and normal hard-page reload.

Import/help/digest/tests are offline. Never repeats T471's confirmed transfers.
No economic request, move, fault, SQL, process control or credential-file read.
"""
from datetime import datetime, timezone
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
sys.path.pop(0)
base, entry, selection, helper, first = storage.base, storage.entry, storage.selection, storage.helper, storage.first
require, copy, digest, safe_error, ORIGIN = storage.require, storage.copy, storage.digest, storage.safe_error, storage.ORIGIN
LOGIN, SELECT, LOGOUT, OPEN, CLOSE = storage.LOGIN, storage.SELECT, storage.LOGOUT, storage.OPEN, storage.CLOSE
POSTS = (LOGIN, SELECT, OPEN, CLOSE, LOGOUT)
OWN = ('tools/check_storage_reentry.py', 'tests/unit/test_storage_reentry_driver.py', 'docs/tasks/T474-storage-reentry.md')
PRIOR = 'docs/evidence/t471-storage-01/report.json'
PRIOR_SHA = '14cdc98b439c76a7de4145050e544a585012318374a1682b593b06bf7b5d8e88'
VERIFIED = 'docs/evidence/t471-root-verification.json'
VERIFIED_SHA = '9257262cc751c2d130d65c45c4df00b9129e821f248a78c7d4ee0b2037d4b5fd'
RECEIPT_KEYS = ('storage_operation','storage_operations','storage_purchase_operation','storage_purchase_operations')
CATALOG = dict(unowned=0,pet_capacity=40,pets={},item_capacity=40,items={},stored_gold=4200000000)
STATIC = storage.STATIC | {'/gameplay-ui.js','/growth-ui.js'}
ATTEMPT = 'docs/evidence/t474-reentry-01/report.json'
ATTEMPT_SHA = '8c682ec882b5ade83b520a8f5151babcd3def081e0e4810e8842e0847356e3a4'
ATTEMPT_VERIFIED = 'docs/evidence/t474-root-verification-01.json'
ATTEMPT_VERIFIED_SHA = 'c0e67b922ef1c1a70f34ad15f74beb7c80c1be77aa01bff6abe6afa10109c06e'
ATTEMPT_COMMIT = 'a55bb5a77b43ac46f6b40e6c86021f01857c8993'


def pinned_prior():
    raw, verified = base.read_regular(ROOT/PRIOR), base.read_regular(ROOT/VERIFIED)
    require(hashlib.sha256(raw).hexdigest() == PRIOR_SHA and hashlib.sha256(verified).hexdigest() == VERIFIED_SHA, 'Pinned T471 evidence changed')
    r, v = json.loads(raw), json.loads(verified)
    # Bridge the verified partial result without relabeling T471 as passed.
    require(r['status'] == 'failed' and r['failed_stage'] == 'refresh' and r['ended_offline'] is True
        and r['actual_game_server'] is True and r['synthetic_events'] is False
        and r['source_hashes_stable'] is True and r['assets_stable'] is True and not r['errors']
        and v['report_sha256'] == PRIOR_SHA and v['normal_deposit_withdraw_confirmed'] is True
        and v['normal_close'] == dict(epoch=101,complete=True,roles=['login','manager','zone'])
        and v['offline_epoch'] == 102 and v['lease'] == 'released', 'Verified partial T471 close required')
    final = r['steps'][-1]
    require(final['step'] == 'storage_closed' and final['storage']['storage_session']['closed'] is True
        and final['storage']['storage_session']['state']['catalog'] == CATALOG
        and r['post_counts'].get(storage.ITEM) == 2 and not r['post_counts'].get(storage.PURCHASE), 'Exact T471 final warehouse required')
    for direction, rid in (('deposit','92821260-e804-49b4-81e8-6d1cdb7ffedc'),('withdraw','937fd091-952a-417a-b24e-bdbc88305393')):
        op = r['receipts'][direction]
        require(op['request_id'] == rid and op['status'] == 'confirmed' and op['epoch'] == 101
            and op['source_observed'] is True and op['destination_observed'] is True, 'Original confirmed transfer evidence required')
    reference = copy(final['public'])
    require(reference['player']['gold'] == 9000 and storage.ordinary(reference['inventory']['pocket']['3'],3), 'T471 final bag/GP differs')
    storage.stable(reference,r['last_public'])
    return reference, copy(r['listed_full_rows'][:2]), copy(r['receipts'])


def validate_attempt(r,v):
    require(r['tool'] == 'T474' and r['status'] == 'failed' and r['failed_stage'] == 'select'
        and r['error'] == dict(type='HarnessFailure',message='Unique actual kind5 NPC84 required')
        and r['actual_game_server'] is True and r['synthetic_events'] is False
        and r['prior_report_sha256'] == PRIOR_SHA and r['expected_offline_epoch'] == 102
        and r['commit_start'] == r['commit_end'] == ATTEMPT_COMMIT
        and r['source_hashes_stable'] is True and r['assets_stable'] is True
        and r['ended_offline'] is True and not r['errors'], 'Only pinned T47401 NPC-entry failure can authorize offline104')
    expected_counts={LOGIN:1,SELECT:1,'close':1}
    require(r['post_counts'] == expected_counts
        and [row['path'] for row in r['requests'] if row['method'] == 'POST'] == [LOGIN,SELECT,LOGOUT],
        'Prior attempt must have zero warehouse/economic/movement requests')
    b=Budget(); b.claim(LOGIN); b.claim(SELECT); b.claim(LOGOUT)
    audit(dict(packet_counts=r['final_packet_counts']),b,True)
    close=dict(epoch=103,complete=True,roles=['login','manager','zone'])
    require(r['closes'] == [close] and base.validate_closed(r['last_terminal_state'],103,1) == close,
        'Prior attempt normal close103/offline104 required')
    reference,protected,_=pinned_prior(); storage.stable(reference,r['last_public'])
    require(r['last_public']['epoch'] == 103 and r['last_public']['player']['cell'] == [75,92]
        and r['listed_full_rows'][:2] == protected, 'Prior attempt complete reentry/protected assets differ')
    require(v['report_sha256'] == ATTEMPT_SHA and v['source_commit'] == ATTEMPT_COMMIT
        and v['status'] == 'failed_before_warehouse_read' and v['zero_economic_and_movement'] is True
        and v['post_counts'] == expected_counts and v['normal_close'] == close and v['offline_epoch'] == 104
        and v['lease'] == 'released', 'Root-confirmed T47401 close and released lease required')


def pinned_attempt():
    raw,verified=base.read_regular(ROOT/ATTEMPT),base.read_regular(ROOT/ATTEMPT_VERIFIED)
    require(hashlib.sha256(raw).hexdigest() == ATTEMPT_SHA and hashlib.sha256(verified).hexdigest() == ATTEMPT_VERIFIED_SHA,
        'Pinned T47401 report/root verification changed')
    validate_attempt(json.loads(raw),json.loads(verified))
    return {ATTEMPT:ATTEMPT_SHA,ATTEMPT_VERIFIED:ATTEMPT_VERIFIED_SHA}


def runtime_boundary(args):
    expected=(104,103) if args.after_t474_01 else (102,101)
    require((args.expected_offline_epoch,args.expected_close_epoch) == expected and args.expected_zone_connections == 1,
        'Only original102/101 or explicitly pinned T47401 successor104/103 allowed')
    return expected


def hashes(after_t474_01=False):
    result = storage.hashes()
    for name in (*OWN, PRIOR, VERIFIED): result[name] = hashlib.sha256(base.read_regular(ROOT/name)).hexdigest()
    require(result[PRIOR] == PRIOR_SHA and result[VERIFIED] == VERIFIED_SHA, 'Pinned T471 evidence changed')
    if after_t474_01: result.update(pinned_attempt())
    return result


def unchanged(source, head, after_t474_01=False):
    require(hashes(after_t474_01) == source and selection.commit() == head, 'Frozen sources changed')


def public(state, epoch, actor=None):
    value = storage.public(state,epoch,actor); p = value['player']
    require(type(p.get('cell')) is list and len(p['cell']) == 2 and all(type(n) is int and 0 <= n <= 255 for n in p['cell'])
        and p['gold'] == 9000 and 0 <= p['stats'][11] <= p['stats'][13] and p.get('effects') == [] and state.get('pending') is None
        and len(value['inventory']['pocket']) == 12 and storage.ordinary(value['inventory']['pocket'].get('3'),3)
        and value['skills'] == [dict(skill=1,level=1,allocated_sp=4)] and value['skill_points'] == 1, 'Current complete durable slot2 assets differ')
    return value


def receipts(state, prior):
    value = {k:copy(state.get(k)) for k in RECEIPT_KEYS}
    require(value['storage_purchase_operation'] is None and value['storage_purchase_operations'] == [], 'Unexpected purchase receipt')
    rows = value['storage_operations']; require(type(rows) is list and len(rows) <= 2, 'Unexpected storage receipt list')
    expected = {r['request_id']:dict(r,prior_session=True) for r in prior.values()}
    require(len({r.get('request_id') for r in rows}) == len(rows) and all(r == expected.get(r.get('request_id')) for r in rows)
        and (value['storage_operation'] is None if not rows else value['storage_operation'] == rows[-1]),
        'Only absent or exact historical T471 receipts allowed; never new confirmation')
    return value


class Budget:
    def __init__(self): self.used=set(); self.counts={}; self.ids=set(); self.poisoned=False

    def claim(self,path,body=None):
        require(path in POSTS, 'Forbidden POST; no economic/move/fault actions')
        key = 'close' if path == LOGOUT else path; require('close' not in self.used, 'Logout already attempted')
        if path != LOGOUT:
            require(not self.poisoned, 'Unknown/rejected result: cleanup only')
            if path == LOGIN: require(not self.used, 'Login never retries')
            elif path == SELECT: require(self.used == {LOGIN}, 'Select never retries')
            else: require(SELECT in self.used, 'Selection required')
            require(self.counts.get(key,0) < {LOGIN:1,SELECT:1,OPEN:2,CLOSE:2}[path], 'Attempt budget exhausted')
            if path == OPEN:
                require(self.counts.get(OPEN,0) == self.counts.get(CLOSE,0), 'Explicit close before second open')
                rid = first.request_id(body or {}); require(rid not in self.ids, 'Read ID reused'); self.ids.add(rid)
            if path == CLOSE: require(self.counts.get(CLOSE,0) < self.counts.get(OPEN,0), 'Open required before close')
        self.used.add(key); self.counts[key] = self.counts.get(key,0)+1


def audit(state,budget,ready=False):
    counts = storage.audit(state,budget,ready)
    require(counts.get('zone:send:247',0) <= budget.counts.get(OPEN,0), 'Read-only F7 budget exceeded')
    if ready:
        require(counts.get('zone:receive:102') == counts.get('zone:receive:104') == 1
            and counts.get('zone:receive:103') == 6, 'One fresh66/68 and six complete pet67 records required')
    return counts


def permitted(method,url,static,stage,owned,body=None):
    if method == 'POST' and urlsplit(url).path not in POSTS: return False
    return storage.permitted(method,url,static,stage,owned,body)


def validate_report(r):
    require(r['ended_offline'] is True and not r['errors'] and r['source_hashes_stable'] is True and r['assets_stable'] is True
        and r['reentry_matches'] is True and r['refresh_zero_post'] is True and r['refresh_same_connection'] is True
        and r['normal_ui_matches'] is True, 'Incomplete read-only acceptance')
    paths = [x['path'] for x in r['requests'] if x['method'] == 'POST']
    require(paths == [LOGIN,SELECT,OPEN,CLOSE,OPEN,CLOSE,LOGOUT], 'Exact bounded normal read/close sequence required')
    require(r['post_counts'] == {LOGIN:1,SELECT:1,OPEN:2,CLOSE:2,'close':1}
        and r['final_packet_counts'].get('zone:send:247') == 2 and r['persistence_verified'] is False, 'Final no-economic budget/boundary differs')
    require(STATIC <= r['assets'].keys() and any(x['path'] == '/api/events' and x['status'] == 200
        and x['stage'] == 'refresh' for x in r['responses']), 'Actual normal reload SSE/static evidence missing')


UI_VIEW = """()=>({epoch:worldPreview.live.epoch,ready:worldPreview.live.ready,
 same_world:storageUI.world===gameplay.world,world:structuredClone(gameplay.world),
 flow:structuredClone(storageUI.flow),operation:structuredClone(storageUI.operation),busy:storageUI.busy,
 content_hidden:document.getElementById('storage-content').hidden,summary:document.getElementById('storage-summary').textContent,
 receipt_text:document.getElementById('storage-operation-status').textContent,confirm_disabled:document.getElementById('storage-confirm').disabled,
 role_name:document.getElementById('role-name').textContent,role_level:document.getElementById('role-level').textContent,
 gold:document.getElementById('gold-balance').textContent,bag_count:document.getElementById('bag-count').textContent,
 bag:Array.from(document.querySelectorAll('#bag-grid [data-item]'),n=>({slot:Number(n.dataset.slot),item:Number(n.dataset.item),count:Number(n.dataset.count)})),
 item_rows:document.querySelectorAll('#storage-items > div').length})"""


class Run(base.Run):
    preflight = storage.reward.Run.preflight
    snapshot = storage.Run.snapshot

    def __init__(self,*args,reference,protected,prior_receipts):
        super().__init__(*args)
        self.reference,self.protected,self.prior_receipts = reference,protected,prior_receipts
        self.after_t474_01=self.args.after_t474_01
        self.budget=Budget(); self.actor=None; self.npc=None; self.receipt_baseline=None
        self.remaining=3000; self.end=time.monotonic()+180
        self.report.update(tool='T474',prior_report=PRIOR,prior_report_sha256=PRIOR_SHA,prior_status='failed_refresh_only',
            exclusive_root_lease=self.args.exclusive_root_lease,expected_offline_epoch=self.args.expected_offline_epoch,ui=[],npc_observations=[],
            after_t474_01=self.after_t474_01,prior_attempt_dependency=pinned_attempt() if self.after_t474_01 else None,
            limits=['One normal slot2 entry; two explicit empty-directory reads and two local closes; no economic/move/fault POST.',
                'Hard page.reload uses normal startup GET/SSE only, same epoch and one Zone connection; no driver attach/marker writes.',
                'Durable public projection allows natural MP, new entity/epoch and actual persisted position; old92,112 is not final movement.',
                'Read-only reentry/page resume are not SQL persistence, crash or economic disconnect recovery.',
                'PID/cwd/loaded commit are explicit root attestations, not process inspection.'])

    def inspect(self,state):
        entry.owner(state,self.epoch)
        require(state.get('connected') is True and state.get('phase') not in ('failed','reconnecting'), 'Connection changed; cleanup only')
        self.report['packet_counts']=audit(state,self.budget,ready=state.get('ready') is True)
        if state.get('ready') and all(state.get('world',{}).get(k) is True for k in base.FIELDS[-3:]):
            value=public(state,self.epoch,self.actor); self.report['last_public']=value; self.save()
            storage.stable(self.reference,value); current=receipts(state,self.prior_receipts)
            if self.receipt_baseline is not None: require(current == self.receipt_baseline,'Passive entry receipts changed')
            require(not (state.get('storage_session') or {}).get('uncertain'), 'Unknown storage read; no repeat')
            if self.baseline is not None: require(value['player']['cell'] == self.baseline['player']['cell'], 'Unexpected position change')
        self.save(); return state

    def guard(self,route):
        req=route.request
        try:
            self.bounded(); path=urlsplit(req.url).path; body=req.post_data_json if req.method == 'POST' else None
            require(permitted(req.method,req.url,self.static,self.stage,self.owned,body), 'Outside passive storage allowlist')
            if req.method == 'POST':
                require(not self.report['errors'],'Earlier browser error'); unchanged(self.source,self.head,getattr(self,'after_t474_01',False)); s=self.state()
                if path == LOGIN: self.preflight(s)
                else: self.inspect(s)
                if path == SELECT: require(body == first.growth.lobby(s,self.epoch,self.protected), 'Exact protected slot2 selection required')
                if path in (OPEN,CLOSE): storage.request(s,path,body,self.npc)
                if path == LOGOUT: require(body == {}, 'Normal logout body required')
                self.budget.claim(path,body)
                if path == LOGIN: self.owned=True; self.report['ended_offline']=False
                self.report['requests'].append(dict(method='POST',path=path,stage=self.stage,body=copy(body)))
            elif path in helper.READ_API: self.report['requests'].append(dict(method='GET',path=path,stage=self.stage))
            self.save(); route.continue_()
        except BaseException as error:
            self.budget.poisoned=True
            self.report['errors'].append(dict(source='blocked_request',stage=self.stage,error=safe_error(error))); self.save(); route.abort()

    def response(self,reply):
        super().response(reply)
        if urlsplit(reply.url).path in (OPEN,CLOSE): self.report['responses'].append(dict(path=urlsplit(reply.url).path,status=reply.status,stage=self.stage))

    def wait_for_npc(self):
        self.stage='npc_wait'
        def present(state):
            entities=state['world']['entities']
            rows=[copy(e) for e in entities.values() if e.get('kind') == 5 and e.get('resource') == 84]
            self.report.setdefault('npc_observations',[]).append(dict(epoch=state['epoch'],
                last_event_id=state.get('last_event_id'),entity_count=len(entities),
                kind5_count=sum(e.get('kind') == 5 for e in entities.values()),
                candidates=rows,packet_counts=selection.counters(state)))
            self.save()
            if not rows: return False
            # A missing late spawn may wait; duplicates/bad identity/near proof
            # fail immediately, never wait until contradictory evidence vanishes.
            self.npc=storage.npc_target(state,True)
            return True
        return self.wait(present)

    def read(self):
        self.stage='open'; before=selection.counters(self.inspect(self.state())); self.click('#storage-open',OPEN)
        s=self.wait(lambda s:not (s.get('storage_session') or {}).get('pending'))
        f=storage.flow(s,self.npc,details=True); counts=selection.counters(s)
        require(f['state']['catalog'] == CATALOG and f['state']['item_details'] == {}
            and counts.get('zone:send:247',0)-before.get('zone:send:247',0) == 1
            and counts.get('zone:receive:248',0)-before.get('zone:receive:248',0) == 1, 'Exact empty40/40 F8 directory required')
        self.page.wait_for_function('()=>!storageUI.busy&&storageUI.flow.state?.complete')
        self.snapshot('opened_empty_directory',s); self.check_ui(s,False); return s

    def close_storage(self):
        self.stage='close'; before=first.business_counts(self.inspect(self.state())); self.click('#storage-close',CLOSE)
        s=self.wait(lambda s:(s.get('storage_session') or {}).get('closed') is True)
        require(first.business_counts(s) == before, 'Local close sent game business'); self.snapshot('local_close_zero_game_packets',s)
        self.page.wait_for_function('()=>storageUI.flow.closed&&!storageUI.busy'); self.check_ui(s,True); return s

    def check_ui(self,state,closed):
        self.page.wait_for_function('e=>worldPreview.live.ready&&worldPreview.live.epoch===e&&storageUI.world===gameplay.world',arg=self.epoch)
        view=self.page.evaluate(UI_VIEW); self.report['ui'].append(dict(stage=self.stage,view=view)); self.save()
        expected=state.get('storage_purchase_operation') or state.get('storage_operation')
        storage.stable(public(state,self.epoch,self.actor),view['world'])
        bag=[{k:r[k] for k in ('slot','item','count')} for _,r in sorted(state['world']['inventory']['pocket'].items(),key=lambda row:int(row[0]))]
        require(view['epoch'] == self.epoch and view['ready'] is True and view['same_world'] is True
            and view['flow'] == state['storage_session'] and view['operation'] == expected and not view['busy']
            and view['content_hidden'] is closed and view['confirm_disabled'] is True and view['item_rows'] == 0 and view['bag'] == bag
            and view['gold'] == '金币 9,000 GP' and view['bag_count'] == '背包 12/80 · 槽位编号 0–79'
            and '1707120702' in view['role_name'] and view['role_level'] == '6'
            and view['summary'] == ('' if closed else '物品容量 40，已用 0；宠物容量 40。')
            and view['receipt_text'] == ('' if expected is None else ('上次操作记录：' if expected.get('prior_session') else '')+'仓库与背包变更已确认。'), 'Normal character/bag/storage/receipt UI differs from API')

    def normal(self):
        self.preflight(self.state()); self.report['ended_offline']=True
        from playwright.sync_api import sync_playwright
        self.playwright=sync_playwright().start()
        self.browser=self.playwright.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True,timeout=15000,args=['--disable-background-networking'])
        context=self.browser.new_context(viewport={'width':1440,'height':1100},service_workers='block'); context.route('**/*',self.guard)
        context.route_web_socket('**/*',lambda ws:(self.report['errors'].append(dict(source='blocked_websocket')),ws.close()))
        self.report['browser']=dict(version=self.browser.version)
        self.page=context.new_page(); self.page.set_default_timeout(10000)
        self.page.on('pageerror',lambda e:self.report['errors'].append(dict(source='pageerror',error=safe_error(e))))
        self.page.on('response',self.response); self.page.goto(ORIGIN+'/',wait_until='domcontentloaded')
        self.page.wait_for_function('()=>!!window.selfEvasionUI&&!!window.storageUI&&!!window.characterSelectionUI&&!!window.worldPreview')
        self.stage='login'; self.click('#character-login',LOGIN); s=self.wait(lambda s:s.get('phase') == 'selecting')
        self.identity=first.growth.lobby(s,self.epoch,self.protected); self.report['listed_full_rows']=copy(s['character_selection']['characters'])
        self.page.wait_for_function('id=>characterSelectionUI.valid&&characterSelectionUI.selection?.selection_id===id',arg=self.identity['selection_id'])
        self.stage='select'; self.page.locator('#character-selection input[type="radio"][value="2"]').check()
        with self.page.expect_response(lambda r:r.url == ORIGIN+SELECT) as reply:
            self.page.locator('#character-selection').get_by_role('button',name='进入游戏',exact=True).click()
        require(reply.value.status == 200,'Selection unknown; never retry')
        s=self.wait(lambda s:s.get('ready') is True and all(s.get('world',{}).get(k) is True for k in base.FIELDS[-3:]))
        self.baseline=public(s,self.epoch); self.actor=self.baseline['player']['entity_id']
        motion=[m for m in s['latest'] if m.get('slot') == 0]
        require(len(motion) == 1 and motion[0]['cell'] == motion[0]['target'] == self.baseline['player']['cell'], 'Actual stationary new66 position required; no movement fallback')
        self.receipt_baseline=receipts(s,self.prior_receipts)
        self.report.update(reentry_matches=True,actual_entry_cell=copy(self.baseline['player']['cell']),reentry_receipts=self.receipt_baseline)
        self.snapshot('new_complete_entry_matches_T471_final',s)
        s=self.wait_for_npc(); self.snapshot('actual_NPC84_near16_observed',s)
        self.page.wait_for_function('e=>worldPreview.live.ready&&worldPreview.live.epoch===e&&storageUI.world===gameplay.world',arg=self.epoch)
        self.page.locator('[data-panel-target="storage-panel"]').click(); self.page.locator('#storage-list').select_option(self.npc['key'])
        self.read(); entry.Run.shot_panel(self,'#storage-panel','01-reentry-empty-storage.png'); closed=self.close_storage()
        self.stage='refresh'; n=len([r for r in self.report['requests'] if r['method']=='POST']); counts=first.business_counts(closed)
        transport=copy(closed['transport']); receipt_before=receipts(closed,self.prior_receipts)
        self.page.reload(wait_until='domcontentloaded')
        # Observe production startup, never call attach/refresh/resume or write markers/SSE/state.
        self.page.wait_for_function('e=>window.worldPreview?.live.ready&&worldPreview.live.epoch===e&&window.storageUI?.world===window.gameplay?.world',arg=self.epoch)
        self.page.wait_for_timeout(500); s=self.inspect(self.state()); self.check_ui(s,True)
        after=len([r for r in self.report['requests'] if r['method']=='POST'])
        require(after == n and first.business_counts(s) == counts and s['transport'] == transport
            and s['transport']['zone_connections'] == 1 and receipts(s,self.prior_receipts) == receipt_before
            and s['storage_session'] == closed['storage_session'], 'Hard reload changed connection, business or receipts')
        self.report.update(refresh_zero_post=True,refresh_same_connection=True,
            refresh_budget=dict(posts_before=n,posts_after=after,counts_before=counts,counts_after=first.business_counts(s),transport_before=transport,transport_after=copy(s['transport'])))
        self.snapshot('hard_reload_automatic_GET_SSE_resume',s)
        self.page.locator('[data-panel-target="storage-panel"]').click(); self.page.locator('#storage-list').select_option(self.npc['key'])
        self.read(); entry.Run.shot_panel(self,'#storage-panel','02-reload-explicit-open.png')
        self.page.locator('[data-panel-target="role-panel"]').click(); entry.Run.shot_panel(self,'#role-panel','03-reloaded-role.png')
        self.page.locator('[data-panel-target="bag-panel"]').click(); entry.Run.shot_panel(self,'#bag-panel','04-reloaded-bag.png')
        if self.page.locator('#storage-panel').is_hidden():
            self.page.locator('[data-panel-target="storage-panel"]').click()
        self.close_storage(); self.report['normal_ui_matches']=True
        self.stage='logout'; self.click('#live-disconnect',LOGOUT); ended=self.state()
        self.report['closes'].append(base.validate_closed(ended,self.epoch,1)); self.owned=False; self.report['ended_offline']=True
        self.report['final_packet_counts']=audit(ended,self.budget,True); self.report['status']='observed'

    def cleanup(self):
        # Independent bounded normal logout also covers a partial lobby; no cancel/select retry.
        current=self.state()
        if helper.is_offline(current):
            zones=(current.get('transport',{}).get('last_close') or {}).get('roles',[]).count('zone')
            require(zones in (0,1),'Unknown closed Zone count'); return base.validate_closed(current,self.epoch,zones)
        zones=entry.owner(current,self.epoch); selected=copy(current.get('character_selection'))
        require('close' not in self.budget.used,'Logout already attempted; root action required')
        with self.opener.open(ORIGIN+'/api/config',timeout=5) as reply:
            require(reply.status == 200 and reply.geturl() == ORIGIN+'/api/config','Cleanup config differs'); raw=reply.read(4*1024*1024+1)
        require(len(raw)<=4*1024*1024,'Cleanup config too large'); token=json.loads(raw,object_pairs_hook=entry.creation.unique_pairs).get('token')
        require(type(token) is str and token,'Cleanup token unavailable')
        latest=self.state(); require(entry.owner(latest,self.epoch) == zones and latest.get('character_selection') == selected,'Cleanup ownership changed')
        self.budget.claim(LOGOUT); self.post_record(LOGOUT)
        request=base.urllib.request.Request(ORIGIN+LOGOUT,data=b'{}',method='POST',headers={'Content-Type':'application/json','X-Bridge-Token':token})
        with self.opener.open(request,timeout=15) as reply:
            require(reply.status == 200 and reply.geturl() == ORIGIN+LOGOUT,'Cleanup logout failed'); reply.read(4096)
        return base.validate_closed(self.state(),self.epoch,zones)

    def execute(self):
        try: self.normal()
        except BaseException as error:
            self.budget.poisoned=True; self.report.update(status='failed',failed_stage=self.stage,error=safe_error(error))
        finally:
            self.end=time.monotonic()+35; self.remaining=8
            if self.owned:
                self.stage='cleanup'
                try:
                    self.report['closes'].append(self.cleanup()); self.owned=False; self.report['ended_offline']=True
                except BaseException as error: self.report.update(cleanup_error=safe_error(error),root_action_required=True)
            try: self.report['final_packet_counts']=audit(self.state(),self.budget)
            except BaseException as error: self.report.update(status='failed',final_budget_error=safe_error(error))
            for obj,method in ((self.browser,'close'),(self.playwright,'stop')):
                if obj:
                    try: getattr(obj,method)()
                    except BaseException as error: self.report['errors'].append(dict(source='browser_cleanup',error=safe_error(error)))
            try:
                unchanged(self.source,self.head,getattr(self,'after_t474_01',False)); pinned_prior()
                require(all(hashlib.sha256(base.read_regular(ROOT/('web/index.html' if p == '/' else 'web/'+p.lstrip('/')))).hexdigest() == sha
                    for p,sha in self.report['assets'].items()),'Observed HTTP source changed')
                self.report.update(source_hashes_stable=True,assets_stable=True,source_sha256_end=self.source,commit_end=self.head)
            except BaseException as error: self.report.update(status='failed',source_error=safe_error(error))
            self.report['post_counts']=self.budget.counts
            if self.report['errors'] or self.owned: self.report['status']='failed'
            if self.report['status'] == 'observed':
                try: validate_report(self.report)
                except BaseException as error: self.report.update(status='failed',final_validation_error=safe_error(error))
            self.report['finished_utc']=datetime.now(timezone.utc).isoformat(); self.save()
            print(json.dumps({k:self.report.get(k) for k in ('status','failed_stage','ended_offline','root_action_required')}))
        return 0 if self.report['status'] == 'observed' else 1


def fresh_output(value):
    path=ROOT/value; require(not any(p.is_symlink() for p in (path,*path.parents)),'Output symlink refused'); out=path.resolve()
    require(out.parent == ROOT/'var' and re.fullmatch('t474-[A-Za-z0-9_-]+',out.name) and not out.exists(),'Fresh dedicated output required; retain failures')
    return out


def main(argv=None):
    argv=list(sys.argv[1:] if argv is None else argv); flags=[v.split('=',1)[0] for v in argv if v.startswith('--')]
    require(len(flags) == len(set(flags)),'Duplicate option refused'); parser=base.parser(); parser.description=__doc__
    parser.add_argument('--execute',action='store_true'); parser.add_argument('--after-t474-01',action='store_true'); args=parser.parse_args(argv)
    if args.print_source_digest:
        require(all(v in (None,False) for k,v in vars(args).items() if k not in ('print_source_digest','after_t474_01')),'Digest cannot execute')
        print(digest(hashes(args.after_t474_01))); return 0
    require(args.execute and args.exclusive_root_lease and args.output and not args.fresh_start
        and args.gateway_owner_cwd == str(ROOT) and type(args.gateway_owner_pid) is int and args.gateway_owner_pid > 0
        and type(args.expected_offline_epoch) is int and type(args.expected_close_epoch) is int,
        'Explicit root lease and complete offline runtime required')
    runtime_boundary(args)
    source,head=hashes(args.after_t474_01),selection.commit(); require(head == args.source_commit and digest(source) == args.source_digest,'Frozen source mismatch')
    tracked=base.tree_sources(source,head); require(set(OWN) <= tracked.keys(),'Committed driver required')
    if args.after_t474_01: require({ATTEMPT,ATTEMPT_VERIFIED} <= tracked.keys(),'Committed T47401 evidence dependency required')
    loaded=base.tree_sources(source,args.loaded_gateway_commit,gateway_only=True)
    reference,protected,prior_receipts=pinned_prior(); out=fresh_output(args.output); out.mkdir()
    run=Run(args,source,head,loaded,out,reference=reference,protected=protected,prior_receipts=prior_receipts)
    run.report['tool_tracked_tree_sha256']=tracked; return run.execute()


if __name__ == '__main__':
    try: raise SystemExit(main())
    except Exception as error:
        print(json.dumps(dict(status='failed',failed_stage='preflight',error=safe_error(error)))); raise SystemExit(1)
