"""T304 PREPARED ONLY: one root-owned normal UI occupied swap 19 -> 3.

Import/help/digest are offline. No restart, retry, reverse/restore, reward,
consumption, summon, revive, SQL, console or process control. Flags grant no lease.
Only a normal closed starting session is accepted; root reviews current sources.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import time
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location('t304_passive_helpers',Path(__file__).with_name('test_pet_pocket_reentry_live.py'))
passive = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(passive)
move, base = passive.move, passive.base
observe,reward,menu,reentry = move.observe,move.reward,move.menu,move.reentry
selection,creation,helper = move.selection,move.creation,move.helper
require,digest,ORIGIN,copy,safe_error = move.require,move.digest,move.ORIGIN,move.copy,move.safe_error
MOVE,POSTS,REQUIRED_STATIC,UI_VIEW = move.MOVE,move.POSTS,move.REQUIRED_STATIC,move.UI_VIEW
Budget,packet_row,idle,audit = move.Budget,move.packet_row,move.idle,move.audit
OPERATION_SHA = passive.OPERATION_SHA
REENTRY = 'docs/evidence/t296-pet-pocket-reentry-live-01/report.json'
SAVE = 'docs/evidence/t300-pet-pocket-save-01.json'
OLD_SQL = 'docs/evidence/t250-starter-reward-save-04.json'
PINS = {REENTRY:'72566263efefbfec14510b15c83992c75f156fc3c82aebbdc2a93d0ba886bd5e',
        SAVE:'8bbbd6f625520222f0fabacf47f3e5b631d5015fdb53de569ce02a6ae7562302',
        OLD_SQL:'5b2ab1911e4619aec3187aaee767fb0ce79f5b10fbe0178c2e1d3135bd25745e'}
SAVE_COMMIT = '7743a40c2dd12e36939b4623da84264b72162491'
OWN = ('tests/browser/test_pet_pocket_swap_live.py','tests/unit/test_pet_pocket_swap_live_driver.py',
       'tools/pet_pocket_save_model.py','tools/starter_reward_save_model.py')


def save_model():
    # Import pure validators only; never import the SQL/console executor.
    import sys
    sys.path[:0] = [str(ROOT/'tools'),str(ROOT/'gateway')]
    try:
        import pet_pocket_save_model
        return pet_pocket_save_model
    finally:
        del sys.path[:2]


def hashes():
    result = passive.hashes()
    for name in (*OWN,*PINS):
        result[name] = hashlib.sha256(creation.read_regular(ROOT/name,128*1024*1024)).hexdigest()
    require(all(result[p] == h for p,h in PINS.items()), 'Pinned prior evidence changed')
    return result


def unchanged(source, head):
    require(hashes() == source and selection.commit() == head, 'Frozen sources changed')


def tool_tree_sources(source, commit):
    result = passive.tool_tree_sources(source,commit)
    require(set(OWN)|set(PINS) <= result.keys(), 'Frozen tree lacks T304 or prior evidence')
    return result


def historical_save_sources(report):
    """Archived T300 bytes bind its commit, never today's edited task docs."""
    source = report['source_sha256_start']
    require(source == report['source_sha256_end'] and source and report['source_commit_attested'] == SAVE_COMMIT
            and report['source_digest'] == digest(source), 'T300 frozen source envelope differs')
    names = observe.subprocess.check_output(['git','ls-tree','-r','--name-only',SAVE_COMMIT],cwd=ROOT,text=True).splitlines()
    tracked = {}
    for name in sorted(set(names)&set(source)):
        raw = observe.subprocess.check_output(['git','show',SAVE_COMMIT+':'+name],cwd=ROOT)
        require(hashlib.sha256(raw).hexdigest() == source[name], 'T300 historical Git blob differs')
        tracked[name] = source[name]
    require({'tools/check_pet_pocket_save.py','tools/pet_pocket_save_model.py',
             'docs/tasks/T300-pet-pocket-save-driver.md'} <= tracked.keys(), 'T300 historical sources missing')
    return tracked


def pinned_history(raws=None):
    if raws is None:
        raws = {name:creation.read_regular(ROOT/name,4*1024*1024) for name in PINS}
    require(set(raws) == set(PINS) and all(type(raws[p]) is bytes and len(raws[p]) <= 4*1024*1024
            and hashlib.sha256(raws[p]).hexdigest() == h for p,h in PINS.items()), 'Pinned history SHA differs')
    previous = passive.pinned_prior()
    later = json.loads(raws[REENTRY],object_pairs_hook=creation.unique_pairs)
    stored = json.loads(raws[SAVE],object_pairs_hook=creation.unique_pairs)
    require(later['tool'] == 'T296' and later['status'] == 'observed' and later['errors'] == []
            and all(later[k] is True for k in ('actual_game_server','ended_offline','passive_reentry_matches',
                  'original_reward_unchanged','source_hashes_stable','assets_stable'))
            and later['synthetic_events'] is False
            and later['closes'] == [dict(epoch=17,complete=True,roles=['login','manager','zone'])]
            and later['original_reward_operation_sha256'] == later['original_reward_operation_sha256_after'] == OPERATION_SHA,
            'Actual closed T296 prior required')
    require([r['path'] for r in later['requests'] if r['method'] == 'POST'] ==
            ['/api/login','/api/characters/select','/api/logout'], 'Prior passive paths differ')
    passive.compare_reentry(previous['after_public'],later['reentry_public'])
    require(digest(later['reentry_public']) == digest(later['last_public'])
            and later['protected_full_public_row_sha256'] == previous['protected_full_public_row_sha256']
            and digest(later['original_receipt_before']) == digest(previous['original_receipt_before']), 'Prior full state differs')
    require(stored['tool'] == 'T300' and stored['status'] == 'selected_fields_observed'
            and all(stored[k] is True for k in ('read_only','selected_fields_match','inspection_complete','console_logged_out'))
            and stored['game_actions'] is False and type(stored['retries']) is int and stored['retries'] == 0
            and stored['queries_dispatched'] == stored['maximum_queries'] == 9
            and stored['uid'] == stored['slot'] == 1 and stored['serial'] == '7716319698333339649'
            and stored['persistence'] == 'partial_field_observation'
            and stored['original_reward_operation_sha256'] == OPERATION_SHA
            and digest(stored['current_public']) == digest(later['reentry_public']), 'Actual T300 selected observation differs')
    model = save_model()
    comparison = stored['comparison']
    rows = {t:[[model.MARKERS[t]]+([1] if t == 'u_hero' else [])+
              [int(r[c]) for c in model.COLUMNS[t]] for r in comparison['stored'][t]] for t in model.TABLES}
    recomputed = model.compare_pocket_save(stored['current_public'],old_sql_report_bytes=raws[OLD_SQL],
        move_report_bytes=creation.read_regular(ROOT/passive.PRIOR,4*1024*1024),
        table_rows=[dict(ordinal=1,name=t) for t in model.TABLES],metadata=stored['metadata'],rows=rows,
        counts_before=stored['counts_before'],counts_after=stored['counts_after'])
    require(digest(comparison) == digest(recomputed) and recomputed['state'] == 'compared_fields_match'
            and recomputed['permanent_pet_identity_inferred'] is False, 'T300 selected fields cannot be reproduced')
    return dict(reentry=later,save=stored,prior=previous)


def initial_assets(state,epoch,history):
    public = base.public_assets(state,epoch)
    require(public['epoch'] > history['reentry']['reentry_public']['epoch'], 'New actual entry required')
    passive.compare_reentry(history['reentry']['reentry_public'],public)
    require(public['pets']['1:19']['resource'] == 208 and public['pets']['1:3']['resource'] == 341,
            'Fixed distinct-resource occupied swap required')
    return public


def compare_assets(before,after,*,moved=False,partial=False):
    a,b = copy(before),copy(after)
    pa,pb = a.pop('pets'),b.pop('pets')
    require(digest(a) == digest(b), 'Non-pet assets changed')
    require(set(pa) == set(pb) == {f'1:{s}' for s in (1,2,3,4,5,19)}, 'Six occupied addresses must remain')
    untouched = {k:v for k,v in pa.items() if k not in ('1:19','1:3')}
    require(digest(untouched) == digest({k:v for k,v in pb.items() if k not in ('1:19','1:3')}), 'Other pets changed')
    if not moved and not partial:
        require(digest(pa) == digest(pb), 'Pre-submit pets changed')
        return
    def changed(key,original):
        row = pb[key]
        raw = packet_row(row)
        require(raw[:2] == bytes((1,int(key[2:]))) and raw[2:] == packet_row(original)[2:]
                and row['generation'] > max(p['generation'] for p in pa.values()), 'Swapped full record differs')
    # Only prestate, ordered first source67, or full swap may be observed.
    if digest(pb['1:19']) == digest(pa['1:19']):
        require(not moved and digest(pb) == digest(pa), 'Target changed before source')
        return
    changed('1:19',pa['1:3'])
    if digest(pb['1:3']) == digest(pa['1:3']):
        require(partial and not moved, 'Two fresh records required')
        return
    changed('1:3',pa['1:19'])
    require(pb['1:3']['generation'] > pb['1:19']['generation'], 'Ordered distinct new generations required')


def intent(body,epoch,baseline):
    require(type(body) is dict and type(body.get('request_id')) is str
            and re.fullmatch('[A-Za-z0-9_-]{1,80}',body['request_id'])
            and body['request_id'] != base.REWARD_ID, 'Fresh swap ID required')
    expected = dict(epoch=epoch,request_id=body['request_id'],source_slot=19,target_slot=3,
                    expected_source=baseline['pets']['1:19'],expected_target=baseline['pets']['1:3'])
    require(reentry.exact_fields(body,expected) and digest(body) == digest(expected), 'Exact occupied-swap intent required')
    return copy(expected)


def receive_deltas(counts,before):
    require(counts.get('zone:receive:103',0)-before.get('zone:receive:103',0) == 2
            and counts.get('zone:receive:145',0)-before.get('zone:receive:145',0) == 0,
            'Exactly two67 and zero91 required')


def confirmed(state,before,body,counts_before):
    after = base.public_assets(state,body['epoch'])
    compare_assets(before,after,moved=True)
    expected = dict(kind='pet_pocket_move',request_id=body['request_id'],source_slot=19,target_slot=3,
        source_generation=body['expected_source']['generation'],target_generation=body['expected_target']['generation'],
        epoch=body['epoch'],status='confirmed')
    require(reentry.exact_fields(state['world'].get('pet_operation'),expected), 'Current authoritative confirmed receipt required')
    counts = audit(state,True,complete=True)
    receive_deltas(counts,counts_before)
    return dict(receipt=copy(expected),source_record=copy(after['pets']['1:19']),target_record=copy(after['pets']['1:3']),
        non_address_bytes_preserved_per_record=118,packet_counts_before=copy(counts_before),packet_counts_after=copy(counts),
        ordering_source='T287/T289 authoritative confirmed observer; public counters alone do not prove order',
        raw_wire_capture=False,permanent_pet_identity_inferred=False)


def permitted(method,url,static,stage,owned,body=None,identity=None,baseline=None):
    if method != 'POST' or urlsplit(url).path != MOVE:
        return reentry.permitted_request(method,url,static,stage,owned,body,identity)
    if url != ORIGIN+MOVE or stage != 'submit' or not owned or not selection.cancel_body(identity) or baseline is None:
        return False
    try:
        intent(body,identity['epoch'],baseline)
        return True
    except (AssertionError,KeyError,TypeError,ValueError):
        return False


class Run(base.Run):
    def __init__(self,*args,history,**kwargs):
        require(not kwargs.get('fresh_start',False), 'T304 requires a normally closed prior session')
        super().__init__(*args,**kwargs)
        self.history = copy(history)
        self.budget = Budget()
        self.move_intent = self.counts_before = None
        self.report.update(tool='T304',read_only_service=False,first_grant=False,revived=False,
            source_slot=19,target_slot=3,expected_uid=1,uid_is_root_attestation=True,swap=True,summoned=False,persistence_verified=False,
            actual_loaded_static_sha256=self.report['assets'],
            limits=['One ordinary login/select, local preview/cancel with zero POST, one occupied pocket19 to pocket3 swap and normal logout.',
                    'No second move, restore, retry, consumption, summon, revive, reward, SQL, console or process control.',
                    'Source/tree hashes and root-attested loaded gateway bytes are separate; process provenance is not self-proven.',
                    'Confirmed receipt plus current full records and two 67 and zero 91 count deltas; no raw wire capture or permanent pet identity.',
                    'Pinned T292/T296/T300 establish prior public and selected SQL observations only; new swap persistence is unverified.'])
        for k in ('target_resource','mode','walks','npc_observations','exact_target_fee_verified'):
            self.report.pop(k,None)

    def inspect(self,s):
        base.owner(s,self.epoch)
        audit(s,MOVE in self.budget.used,selected=self.stage != 'login')
        if s.get('phase') == 'online' and s.get('ready') is True:
            # Retain raw own public even if unexpected pet count makes validation fail.
            current = reward.public_snapshot(s)
            self.report['last_public'] = current
            self.save()
            if self.baseline is not None:
                compare_assets(self.baseline,current,partial=MOVE in self.budget.used)
                if 'after_public' in self.report:
                    require(digest(current) == digest(self.report['after_public']), 'Confirmed full after-state changed')
            if hasattr(self,'initial_receipt'):
                current_receipt = base.original_receipt(s)
                self.report['original_receipt_last'] = current_receipt
                require(digest(current_receipt) == digest(self.initial_receipt), 'Original reward receipt changed')
            op = s['world'].get('pet_operation')
            if self.move_intent is not None and op is not None:
                require(op.get('request_id') == self.move_intent['request_id']
                        and op.get('status') in ('pending','confirmed'), 'Move unknown or conflict; never resend')
        return s

    def guard(self,route):
        req = route.request
        try:
            self.check_time()
            self.http_count += 1
            require(self.http_count <= 1200, 'Browser request budget exhausted')
            body = req.post_data_json if req.method == 'POST' else None
            path = urlsplit(req.url).path
            require(permitted(req.method,req.url,self.static,self.stage,self.owned,body,self.identity,self.baseline), 'Request outside allowlist')
            if req.method == 'POST':
                require(not self.report['errors'], 'Previous browser error')
                unchanged(self.source,self.head)
                s = self.state()
                if path == '/api/login':
                    self.offline_preflight(s)
                    op,_ = self.journal(self.offline_epoch)
                    require(digest(op) == digest(self.initial_operation), 'Original operation changed before login')
                else:
                    self.inspect(s)
                if path == '/api/characters/select':
                    require(reentry.lobby(s,self.epoch,self.old_hash) == self.identity, 'Lobby changed')
                if path == MOVE:
                    idle(s)
                    current = initial_assets(s,self.epoch,self.history)
                    compare_assets(self.baseline,current)
                    require(self.report.get('cancel_zero_post') is True and self.move_intent is None, 'Cancel proof or fresh intent missing')
                    self.move_intent = intent(body,self.epoch,current)
                    self.counts_before = audit(s)
                    require(body['request_id'] not in {base.REWARD_ID, self.request_id,
                        self.history['prior']['move_intent']['request_id']}, 'Request ID reused')
                    self.request_id = body['request_id']
                    self.report.update(move_intent=self.move_intent,before_move_public=current,counts_before=self.counts_before)
                if path == '/api/logout':
                    self.capture_close(s)
                self.budget.claim(path)
                if path == '/api/login':
                    self.owned,self.report['ended_offline'],self.closed_epoch = True,False,None
                self.report['requests'].append(dict(method='POST',path=path,stage=self.stage,body=copy(body)))
                self.save()
            elif path in reentry.READ_API:
                self.report['requests'].append(dict(method='GET',path=path,stage=self.stage))
            route.continue_()
        except Exception as error:
            self.report['errors'].append(dict(source='blocked_request',stage=self.stage,error=safe_error(error)))
            self.save()
            route.abort()

    def response(self,reply):
        super().response(reply)
        if urlsplit(reply.url).path == MOVE:
            entry = dict(path=MOVE,status=reply.status,stage=self.stage)
            self.report['responses'].append(entry)
            try:
                raw = reply.body()
                require(type(raw) is bytes and len(raw) <= 64*1024, 'Bounded move response required')
                entry['body_sha256'] = hashlib.sha256(raw).hexdigest()
                payload = json.loads(raw,object_pairs_hook=creation.unique_pairs)
                receipt = payload
                require(type(receipt) is dict and set(receipt) == {'kind','request_id','source_slot','target_slot',
                    'source_generation','target_generation','epoch','status'}, 'Public move receipt fields required')
                require(self.move_intent is not None and receipt['status'] in ('pending','confirmed'), 'Current pending or confirmed HTTP receipt required')
                expected = dict(kind='pet_pocket_move',request_id=self.move_intent['request_id'],
                    source_slot=19,target_slot=3,source_generation=self.move_intent['expected_source']['generation'],
                    target_generation=self.move_intent['expected_target']['generation'],epoch=self.epoch,status=receipt['status'])
                require(reentry.exact_fields(receipt,expected), 'HTTP receipt identity differs')
                entry['body'] = copy(payload)
            except Exception as error:
                self.report['errors'].append(dict(source='swap_response',error=safe_error(error)))

    def shot(self,name):
        path = self.out/name
        self.page.locator('#pet-move-panel').screenshot(path=str(path),timeout=5000)
        self.report['screenshots'].append(dict(file=name,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),kind='pet_move_panel_only'))

    def select_pair(self):
        self.page.locator('#pet-move-source').select_option('19')
        self.page.locator('#pet-move-target').select_option('3')
        view = self.page.evaluate(UI_VIEW)
        require(view['epoch'] == self.epoch and view['ready'] is True and view['same_world'] is True
                and view['busy'] is False and view['source'] == '19' and view['target'] == '3'
                and view['confirm_disabled'] is False and view['cancel_disabled'] is False
                and '交换双方：槽 19' in view['preview'] and '→ 槽 3；槽 3' in view['preview']
                and '→ 槽 19。' in view['preview']
                and digest(view['pets']) == digest(self.baseline['pets']), 'Actual occupied-swap UI preview differs')
        return view

    def cleanup(self):
        # T296 rechecks owner on EVERY read including the read after config.
        # It delegates only T292 cleanup; never either old normal/action flow.
        passive.Run.cleanup(self)

    def journal(self, epoch):
        operation, raw_hash = super().journal(epoch)
        require(digest(operation) == OPERATION_SHA, 'Fixed original reward operation changed')
        return operation, raw_hash

    def normal(self):
        before = self.state()
        self.report['offline_preflight'], self.report['prior_close'] = self.offline_preflight(before)
        self.epoch = self.offline_epoch+1
        self.report['ended_offline'] = True
        self.closed_epoch = self.offline_epoch
        self.initial_operation, raw_hash = self.journal(self.offline_epoch)
        base.unselected_receipts(before)
        self.report.update(original_reward_operation_sha256=digest(self.initial_operation), journal_sha256_before=raw_hash)
        self.record('offline_before', before)
        from playwright.sync_api import sync_playwright
        self.playwright = sync_playwright().start()
        self.browser = self.playwright.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless=True, timeout=15000, args=['--disable-background-networking'])
        context = self.browser.new_context(viewport={'width':1440,'height':1100}, service_workers='block')
        context.route('**/*', self.guard)
        context.route_web_socket('**/*', lambda ws:(self.report['errors'].append(dict(source='blocked_websocket')), ws.close()))
        self.report['browser'] = dict(version=self.browser.version)
        self.page = context.new_page()
        self.page.set_default_timeout(10000)
        self.page.on('pageerror', lambda e:self.report['errors'].append(dict(source='pageerror', **safe_error(e))))
        self.page.on('response', self.response)
        self.page.goto(ORIGIN+'/')
        self.page.wait_for_function('()=>!!window.petUI&&!!window.characterSelectionUI&&!!window.worldPreview&&!!window.gameplay&&!!document.getElementById("pet-move-panel")')
        self.stage = 'login'
        self.click('#character-login', '/api/login')
        waiting = self.wait(lambda s:s.get('phase') == 'selecting' and s.get('character_selection') is not None)
        base.unselected_receipts(waiting)
        self.identity = reentry.lobby(waiting, self.epoch, self.old_hash)
        self.capture_close(waiting)
        self.record('actual02_protected_identity', waiting)
        self.page.wait_for_function('id=>characterSelectionUI.visible&&characterSelectionUI.valid&&characterSelectionUI.selection?.selection_id===id', arg=self.identity['selection_id'])
        self.stage = 'select'
        self.page.locator('#character-selection input[type="radio"][value="1"]').check()
        with self.page.expect_response(lambda r:urlsplit(r.url).path == '/api/characters/select') as reply:
            self.page.locator('#character-selection').get_by_role('button', name='进入游戏', exact=True).click()
        require(reply.value.status == 200, 'Selection HTTP failed')
        s = self.wait(lambda s:s.get('phase') == 'online' and s.get('ready') is True)
        self.capture_close(s)
        idle(s)
        self.baseline = initial_assets(s,self.epoch,self.history)
        self.report['before_public'] = self.baseline
        self.initial_receipt = base.original_receipt(s)
        self.report['original_receipt_before'] = self.initial_receipt
        require(digest(self.initial_receipt) == digest(self.history['reentry']['original_receipt_before']), 'Historical reward receipt differs')
        self.save()
        self.page.wait_for_function('e=>petUI.world===gameplay.world&&worldPreview.live.epoch===e&&worldPreview.live.ready&&!document.getElementById("pet-move-source").disabled',arg=self.epoch)
        self.stage = 'cancel_preview'
        posts_before = len([r for r in self.report['requests'] if r['method'] == 'POST'])
        self.report['cancel_preview'] = self.select_pair()
        self.page.locator('#pet-move-cancel').click()
        view = self.page.evaluate(UI_VIEW)
        require(view['confirm_disabled'] is True and view['cancel_disabled'] is True
                and view['operation'] is None and '已取消选择，未发送请求' in view['status'], 'Local cancel not reflected')
        self.inspect(self.state())
        require(len([r for r in self.report['requests'] if r['method'] == 'POST']) == posts_before
                and MOVE not in self.budget.used and not self.report['errors'], 'Cancel submitted a request')
        self.report.update(cancel_zero_post=True,cancel_view=view)
        self.shot('01-cancel.png')
        self.stage = 'preview'
        self.report['submit_preview'] = self.select_pair()
        self.shot('02-preview.png')
        self.stage = 'submit'
        self.click('#pet-move-confirm',MOVE)
        require(self.move_intent is not None, 'Move not captured by HTTP guard')
        s = self.wait(lambda s:(s.get('world',{}).get('pet_operation') or {}).get('status') == 'confirmed')
        self.report['confirmation_evidence'] = confirmed(s,self.baseline,self.move_intent,self.counts_before)
        self.report['after_public'] = reward.public_snapshot(s)
        self.report['swap_context'] = {k:copy(s[k]) for k in ('mode','phase','connected','ready','epoch','retry','transport','packet_counts','latest','pending') if k in s}
        self.report['current_starter_snapshot_available'] = False
        self.page.wait_for_function('v=>JSON.stringify(petUI.world?.pet_operation)===JSON.stringify(v)&&!petUI.busy',arg=s['world']['pet_operation'])
        view = self.page.evaluate(UI_VIEW)
        require(view['epoch'] == self.epoch and view['same_world'] is True and view['busy'] is False
                and view['ready'] is True and view['operation'] == s['world']['pet_operation']
                and digest(view['pets']) == digest(s['world']['pets']) and '服务器已确认' in view['status'], 'UI lacks authoritative confirmation')
        self.report['confirmed_view'] = view
        self.shot('03-confirmed.png')
        last = self.inspect(self.state())
        confirmed(last,self.baseline,self.move_intent,self.counts_before)
        require(REQUIRED_STATIC <= self.report['assets'].keys(), 'Actual required static responses absent')
        self.stage = 'logout'
        self.click('#live-disconnect','/api/logout')
        ended = self.state()
        self.report['closes'].append(reward.validate_closed(ended,*self.close_observation))
        self.owned,self.report['ended_offline'],self.closed_epoch = False,True,ended['epoch']
        receive_deltas(audit(ended,True,complete=True),self.counts_before)
        base.unselected_receipts(ended)
        self.record('normally_closed',ended)
        final,raw_hash = self.journal(ended['epoch'])
        self.report.update(original_reward_operation_sha256_after=digest(final),journal_sha256_after=raw_hash)
        require(digest(final) == digest(self.initial_operation), 'Original reward operation changed')
        paths = [r['path'] for r in self.report['requests'] if r['method'] == 'POST']
        require(paths == ['/api/login','/api/characters/select',MOVE,'/api/logout'], 'POST sequence differs')
        require(any(r['path'] == '/api/events' and r['status'] == 200 for r in self.report['responses']), 'Actual SSE absent')
        self.report.update(status='observed',bounded_swap_confirmed=True,other_assets_unchanged=True,original_reward_unchanged=True)

    def execute(self):
        try:
            self.normal()
        except BaseException as error:
            self.report.update(status='failed', failed_stage=self.stage, error=safe_error(error))
        finally:
            if self.owned:
                self.stage = 'cleanup'
                try:
                    self.cleanup()
                except BaseException as error:
                    self.report.update(cleanup_error=safe_error(error), root_action_required=True)
            for obj, method in ((self.browser,'close'),(self.playwright,'stop')):
                if obj:
                    try:
                        getattr(obj,method)()
                    except BaseException as error:
                        self.report['errors'].append(dict(source='browser_cleanup', **safe_error(error)))
            if self.closed_epoch is not None and hasattr(self, 'initial_operation'):
                try:
                    final, raw_hash = self.journal(self.closed_epoch)
                    self.report.update(original_reward_operation_sha256_after=digest(final), journal_sha256_after=raw_hash)
                    require(digest(final) == digest(self.initial_operation), 'Original reward operation changed')
                    self.report['original_reward_unchanged'] = True
                except BaseException as error:
                    self.report.update(status='failed', reward_integrity_error=safe_error(error))
            try:
                unchanged(self.source, self.head)
                require(all(hashlib.sha256(creation.read_regular(ROOT/('web/index.html' if p == '/' else 'web/'+p.lstrip('/')),128*1024*1024)).hexdigest() == h
                            for p,h in self.report['assets'].items()), 'Loaded static bytes changed')
                self.report.update(source_hashes_stable=True, assets_stable=True, source_sha256_end=self.source, commit_end=self.head)
            except BaseException as error:
                self.report.update(status='failed', source_hashes_stable=False, source_error=safe_error(error))
            if not self.report['ended_offline'] or self.report['errors']:
                self.report['status'] = 'failed'
            self.report['finished_utc'] = datetime.now(timezone.utc).isoformat()
            self.save()
            print(json.dumps({k:self.report.get(k) for k in ('status','failed_stage','ended_offline','root_action_required')}))
        return 0 if self.report['status'] == 'observed' else 1


def fresh_output(value):
    path = ROOT/value
    require(not any(p.is_symlink() for p in (path,*path.parents)), 'Output symlink refused')
    out = path.resolve()
    require(out.parent == ROOT/'var'/'t304' and re.fullmatch(r'pet-pocket-swap-[A-Za-z0-9_-]+',out.name)
            and not out.exists(), 'Fresh dedicated var/t304 output required')
    return out


def parser():
    p = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for name in ('exclusive-root-lease','allow-pocket-swap','print-source-digest'):
        p.add_argument('--'+name,action='store_true')
    for name in ('source-commit','source-digest','loaded-gateway-commit','output'):
        p.add_argument('--'+name)
    for name in ('expected-offline-epoch','expected-close-epoch','expected-zone-connections'):
        p.add_argument('--'+name,type=int)
    return p


def main(argv=None):
    import sys
    argv = list(sys.argv[1:] if argv is None else argv)
    flags = [s.split('=',1)[0] for s in argv if s.startswith('--')]
    require(len(flags) == len(set(flags)), 'Duplicate option refused')
    args = parser().parse_args(argv)
    if args.print_source_digest:
        require(all(v in (None,False) for k,v in vars(args).items() if k != 'print_source_digest'), 'Digest cannot execute')
        print(digest(hashes()))
        return 0
    require(args.exclusive_root_lease and args.allow_pocket_swap and args.output
            and type(args.expected_offline_epoch) is int and args.expected_offline_epoch >= 18
            and type(args.expected_close_epoch) is int and args.expected_close_epoch > 0
            and args.expected_zone_connections == 1, 'Root lease/one-swap/normal prior close attestation required')
    require(type(args.source_commit) is str and re.fullmatch('[0-9a-f]{40}',args.source_commit)
            and type(args.source_digest) is str and re.fullmatch('[0-9a-f]{64}',args.source_digest), 'Frozen source required')
    reward.close_identity(args.expected_close_epoch,args.expected_offline_epoch-1,args.expected_zone_connections)
    source,head = hashes(),selection.commit()
    require(head == args.source_commit and digest(source) == args.source_digest, 'Frozen source mismatch')
    move.ui_sources(source)
    tracked = tool_tree_sources(source,head)
    loaded = observe.loaded_gateway_sources(args.loaded_gateway_commit)
    history = pinned_history()
    historical = historical_save_sources(history['save'])
    old_hash = reentry.pinned_creation()
    require(old_hash == history['reentry']['protected_full_public_row_sha256'], 'Original full old lobby identity differs')
    out = fresh_output(args.output)
    out.mkdir(parents=True,exist_ok=False)
    run = Run(out,source,head,old_hash,args.expected_offline_epoch,args.expected_close_epoch,
              args.expected_zone_connections,args.loaded_gateway_commit,loaded,history=history)
    run.report.update(tool_tracked_tree_sha256=tracked,historical_t300_tracked_tree_sha256=historical,
                      historical_evidence_sha256={**PINS,passive.PRIOR:passive.PRIOR_SHA},
                      prior_public=copy(history['reentry']['reentry_public']),
                      prior_selected_fields=copy(history['save']['comparison']),
                      prior_sql_is_new_swap_observation=False)
    return run.execute()


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except Exception as error:
        print(json.dumps(dict(status='failed',failed_stage='preflight',error=safe_error(error))))
        raise SystemExit(1)
