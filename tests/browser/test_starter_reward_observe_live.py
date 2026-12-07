"""T251 root-only passive observation after an uncertain T248 first grant.

Preparation/import/help/digest are offline. Never call T248 main, send an NPC
request, retry a grant, mutate a journal, run SQL or perform a game action.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys
import subprocess
import time
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location('t251_reward', Path(__file__).with_name('test_starter_reward_live.py'))
reward = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(reward)
menu, reentry = reward.menu, reward.reentry
selection, creation, helper = reward.selection, reward.creation, reward.helper
require, digest, safe_error, ORIGIN = reward.require, reward.digest, reward.safe_error, reward.ORIGIN
PROFILE = 'starter383-first-grant-v1'
JOURNAL = ROOT/'var/starter-reward-journal.json'


def hashes():
    result = reward.hashes()
    for path in (Path(__file__), ROOT/'tests/unit/test_starter_reward_observe_harness.py',
                 ROOT/'tests/unit/test_starter_reward_observe_review.py'):
        result[path.relative_to(ROOT).as_posix()] = hashlib.sha256(creation.read_regular(path,128*1024*1024)).hexdigest()
    return result


def unchanged(source, head):
    require(hashes() == source and selection.commit() == head, 'Frozen source changed')



def loaded_gateway_sources(commit):
    """Compare current gateway bytes to the separately attested loaded commit.

    Git proves local byte identity; the root operator attests process provenance.
    No process identity or source loading is inferred from these hashes alone.
    """
    require(type(commit) is str and re.fullmatch('[0-9a-f]{40}',commit), 'Loaded gateway commit required')
    names=subprocess.check_output(['git','ls-tree','-r','--name-only',commit,'--','gateway/'],cwd=ROOT,text=True).splitlines()
    require(names and len(names)==len(set(names)), 'Tracked gateway sources required')
    result={}
    for name in names:
        require(name.startswith('gateway/') and '..' not in Path(name).parts, 'Unexpected gateway path')
        original=subprocess.check_output(['git','show',commit+':'+name],cwd=ROOT)
        current=creation.read_regular(ROOT/name,128*1024*1024)
        require(original==current,'Loaded gateway source bytes differ')
        result[name]=hashlib.sha256(current).hexdigest()
    return result


def journal_metadata(data):
    checked=validate_journal(data)
    return {k:checked[k] for k in ('schema','profile','revision','epoch_high_water','tombstone')}


def prior_evidence(value, request_id):
    """Bind the pinned T248 intent and its unique attempted reward POST.

    This alone is NOT delivery proof. The fixed journal must separately prove
    may_have_sent after the first GET proves a completely closed offline owner.
    """
    require(type(value) is dict and value.get('tool') == 'T248'
            and value.get('status') == 'failed' and value.get('actual_game_server') is True
            and value.get('synthetic_events') is False and value.get('first_grant') is True
            and value.get('fixed_target') == reentry.NEW, 'Failed real fixed-role T248 report required')
    intent = value.get('reward_intent')
    require(type(intent) is dict and set(intent) == {'epoch','request_id','profile','npc_key','expected_resource','revision','baseline_digest'}
            and intent.get('request_id') == request_id and intent.get('profile') == PROFILE
            and type(intent.get('epoch')) is int and intent['epoch'] > 0
            and type(intent.get('revision')) is int and intent['revision'] > 0
            and type(intent.get('expected_resource')) is int and intent['expected_resource'] == 383
            and type(intent.get('npc_key')) is str and re.fullmatch(r'5:(?:[0-9]|[1-5][0-9]|6[0-3])',intent['npc_key'])
            and type(intent.get('baseline_digest')) is str and re.fullmatch('[0-9a-f]{64}',intent['baseline_digest']),
            'Fixed prior submitted intent required')
    rows = [value[k] for k in ('destination_receipt','reentry_receipt') if value.get(k) is not None]
    attempted = [r for r in value.get('requests',[]) if r.get('method') == 'POST'
                 and r.get('path') == reward.REWARD]
    require(len(attempted) == 1 and attempted[0].get('stage') == 'submit'
            and attempted[0].get('cycle') == 0, 'One prior attempted reward POST required')
    for row in rows:
        require(type(row) is dict and row.get('request_id') == request_id and row.get('profile') == PROFILE
                and digest(row.get('intent')) == digest(intent)
                and row.get('delivery') == {'state':'may_have_sent','reason':None}
                and row.get('stored_delivery') == row['delivery'] and row.get('storage_fault') is False
                and row.get('prevents_profile_repeat') is True
                and row.get('identity') == {'slot':1,'name':'1707120701','type':0},
                'Prior valid marked receipt required; never retry prepared/not_sent')
    return dict(intent=json.loads(json.dumps(intent)), receipts=json.loads(json.dumps(rows)))


def read_prior(path, expected_sha, request_id):
    require(re.fullmatch('[0-9a-f]{64}',expected_sha) is not None, 'Prior report SHA required')
    raw = creation.read_regular(path,4*1024*1024)
    require(hashlib.sha256(raw).hexdigest() == expected_sha, 'Prior report bytes differ')
    return prior_evidence(json.loads(raw,object_pairs_hook=creation.unique_pairs),request_id)


def validate_journal(data):
    # Importing these modules is inert; never instantiate StarterRewardJournal.
    sys.path.insert(0,str(ROOT/'gateway'))
    try:
        from starter_reward_journal import _validate
    finally:
        sys.path.pop(0)
    return _validate(data)


def operation_evidence(data, prior):
    checked=validate_journal(data)
    identity=prior['intent']['request_id']
    require(checked['tombstone']==identity,'Permanent tombstone differs')
    rows=[r for r in checked['operations'] if r['request']['request_id']==identity]
    require(len(rows)==1 and rows[0]['delivery']=={'state':'may_have_sent','reason':None},
            'Unique durable may_have_sent operation required')
    op=rows[0];req=op['request']
    submitted=dict(epoch=req['epoch'],request_id=identity,profile=PROFILE,npc_key='5:'+str(req['npc']['id']),
                   expected_resource=383,revision=req['menu_revision'],baseline_digest=op['baseline']['digest'])
    require(digest(submitted)==digest(prior['intent']),'Prior/journal intent differs')
    for receipt in prior['receipts']:
        for stage,result in op['postcondition'].items():
            earlier=receipt['postcondition'][stage]
            if earlier is not None:
                require(result is not None and digest(earlier)==digest(project_postcondition(result)),
                        'Prior observed stage differs from stored stage')
    return json.loads(json.dumps(op,allow_nan=False))


def project_postcondition(result):
    return None if result is None else {
        **{k:result[k] for k in ('stage','state','checks','differences','diagnostics','revive','persistence','digest')},
        'epoch':result['snapshot']['epoch'],'entry_generation':result['snapshot']['entry_generation']}


def observed_receipt(state, prior, initial):
    row=reward.receipt(state,prior['intent']['request_id'])
    require(digest(row.get('intent'))==digest(prior['intent'])
            and row.get('stored_delivery')=={'state':'may_have_sent','reason':None}
            and row.get('storage_fault') is False
            and row.get('identity')=={'slot':1,'name':'1707120701','type':0},
            'Current marked receipt differs from proven prior intent')
    require(digest(row.get('postcondition',{}).get('destination_entry'))
            ==digest(project_postcondition(initial['postcondition']['destination_entry'])),
            'Original destination evidence changed')
    return json.loads(json.dumps(row,allow_nan=False))


def journal_evidence(data, prior, initial, receipt, public):
    """Recompute stored facts and compare the exact public receipt, without a store.

    Missing/mismatched destination is retained. An existing immutable reentry
    stays historical; public equality never invents its barriers in a new epoch.
    """
    sys.path.insert(0,str(ROOT/'gateway'))
    try:
        from starter_reward_journal import _validate, _input_snapshot
        from starter_reward_snapshot import normalize_snapshot
    finally:
        sys.path.pop(0)
    checked = _validate(data)
    identity = prior['intent']['request_id']
    op = operation_evidence(checked,prior)
    for key in ('request','baseline','manifest','delivery','source','persistence'):
        require(digest(op[key])==digest(initial[key]),'Original journal evidence changed')
    for stage in ('destination_entry','reentry'):
        if stage=='destination_entry' or initial['postcondition'][stage] is not None:
            require(digest(op['postcondition'][stage])==digest(initial['postcondition'][stage]),
                    'Immutable original postcondition changed')
    req = op['request']
    intent = dict(epoch=req['epoch'],request_id=identity,profile=PROFILE,npc_key='5:'+str(req['npc']['id']),
                  expected_resource=383,revision=req['menu_revision'],baseline_digest=op['baseline']['digest'])
    require(digest(intent) == digest(prior['intent']), 'Prior/journal intent differs')
    source = {k:op['source'][k] for k in ('state','reason','write_sequence','last_sequence')}
    source['observation_count'] = len(op['source']['events'])
    require(type(receipt.get('prior_session')) is bool, 'Receipt restart provenance missing')
    if receipt['prior_session'] and source['state'] == 'observing':
        source.update(state='sealed',reason='restart')
    posts = {}
    for stage, result in op['postcondition'].items():
        posts[stage] = project_postcondition(result)
    require(posts['reentry'] is not None, 'Complete stored reentry required')
    expected = dict(request_id=identity,profile=PROFILE,original_epoch=req['epoch'],intent=intent,
        identity=op['baseline']['snapshot']['identity'],operation_revision=op['revision'],
        journal_revision=receipt.get('journal_revision'),delivery=op['delivery'],stored_delivery=op['delivery'],
        source=source,postcondition=posts,expected_manifest=dict(state='configuration_derived',
        digest=op['manifest']['digest'],provenance='external_loader_responsibility'),
        persistence={'state':'unverified'},prior_session=receipt['prior_session'],storage_fault=False,
        blocks_actions=posts['reentry']['state']!='visible_targets_match',prevents_profile_repeat=True)
    # Normal logout advances the journal epoch/revision after the online receipt.
    require(type(receipt.get('journal_revision')) is int
            and op['revision'] <= receipt['journal_revision'] <= checked['revision'], 'Receipt revision differs')
    require(digest(receipt) == digest(expected), 'Exact journal/API receipt differs')
    snapshot = normalize_snapshot(_input_snapshot(op['postcondition']['reentry']['snapshot']))
    require(snapshot['complete'] is True, 'Complete stored reentry required')
    historical = initial['postcondition']['reentry'] is not None
    require(snapshot['epoch'] < public['epoch'] if historical else snapshot['epoch'] == public['epoch'],
            'Stored reentry epoch does not match observation provenance')
    world = snapshot['world']
    observed = {k:public[k] for k in reward.FIELDS if k != 'epoch'}
    observed['player']={k:public['player'].get(k) for k in world['player']}
    differences=[k for k in observed if digest(observed[k])!=digest(world[k])]
    comparison=dict(kind='historical_public_comparison' if historical else 'new_reentry',
        stored_snapshot_epoch=snapshot['epoch'],current_epoch=public['epoch'],
        current_public_matches_stored_snapshot=not differences,differences=differences,
        current_barriers_inferred=False)
    require(historical or not differences,'New stored reentry differs from current public')
    return json.loads(json.dumps(op,allow_nan=False)),comparison



class Run(menu.Run):
    # Reuse only transport/report helpers. T216/T248 normal/execute are never run.
    def __init__(self,out,source,head,old_hash,offline_epoch,prior,prior_sha,*,close_epoch=None,zone_connections=1,loaded_gateway_commit=None,loaded_gateway_sha256=None):
        super().__init__(out,source,head,old_hash,[],offline_epoch)
        self.budget = reentry.Once()
        self.prior = prior
        self.close_epoch = offline_epoch-1 if close_epoch is None else close_epoch
        self.zone_connections = zone_connections
        self.report.update(loaded_gateway_commit=loaded_gateway_commit,loaded_gateway_sha256=loaded_gateway_sha256)
        self.report.update(tool='T251',first_grant=False,observation_only=True,
            prior_report_sha256=prior_sha,request_id=prior['intent']['request_id'],
            reward_intent=prior['intent'],prior_receipts=prior['receipts'],
            limits=['Only one passive manual login/select/logout; no NPC, reward or other game action.',
                    'Destination may be missing/mismatched and is never repaired or overwritten.',
                    'Visible comparison is not grant ACK, revive-point proof or database persistence.'])

    def owned_state(self,state):
        require(selection.owned_context(state,self.epoch,0), 'Owned epoch/retry changed')
        if state.get('world'):
            player=state['world'].get('player',{})
            require(player.get('name') == '1707120701' and type(player.get('type')) is int
                    and player['type'] == 0, 'Fixed owner changed')
        return state

    def guard(self,route):
        req=route.request
        try:
            body=req.post_data_json if req.method=='POST' else None
            path=urlsplit(req.url).path
            require(reentry.permitted_request(req.method,req.url,self.static,self.stage,self.owned,body,self.identity),
                    'Outside passive request allowlist')
            if req.method=='POST':
                require(not self.report['errors'], 'Prior browser error blocks request')
                unchanged(self.source,self.head)
                state=self.state()
                if path=='/api/login':reentry.offline_preflight(state,self.offline_epoch)
                else:self.owned_state(state)
                if path=='/api/logout':reentry.audit_packets(state,selected=True)
                if path=='/api/characters/select':
                    require(reentry.lobby(state,self.epoch,self.old_hash)==self.identity,'Selection changed')
                self.budget.claim(path)
                if path=='/api/login':self.owned=True;self.report['ended_offline']=False
            if req.method=='POST' or path in reentry.READ_API:
                self.report['requests'].append(dict(method=req.method,path=path,stage=self.stage));self.save()
            route.continue_()
        except Exception:
            self.report['errors'].append(dict(source='blocked_request',stage=self.stage));route.abort()

    def wait(self,predicate):
        deadline=time.monotonic()+45
        while time.monotonic()<deadline:
            require(not self.report['errors'],'Browser error; no retry')
            state=self.state()
            if self.stage=='login' and state.get('epoch')==self.epoch-1:
                reentry.offline_preflight(state,self.offline_epoch)
                self.page.wait_for_timeout(100);continue
            self.owned_state(state)
            require(state.get('phase') not in ('failed','reconnecting'),'Recovery forbidden')
            reentry.audit_packets(state,selected=self.stage!='login',complete=False)
            if predicate(state):return state
            self.page.wait_for_timeout(100)
        raise helper.HarnessFailure('Observation timeout; never resend')

    def normal(self):
        before=self.state()  # First network access; no existing-session takeover.
        self.report['offline_preflight']=reentry.offline_preflight(before,self.offline_epoch)
        require(type(before.get('starter_reward')) is dict and before['starter_reward'].get('storage_fault') is False,
                'Healthy reward observation capability required')
        require(self.offline_epoch>0,'Prior grant requires a completed earlier session')
        require(type(self.zone_connections) is int and self.zone_connections in (1,2),'One or two prior Zone connections required')
        close=reward.validate_closed(before,self.close_epoch,self.offline_epoch-1,self.zone_connections)
        self.report['prior_close_attestation']=dict(offline_epoch=self.offline_epoch,connection_epoch=self.close_epoch,
            zone_connections=self.zone_connections,close=close)
        raw=creation.read_regular(JOURNAL,1024*1024)  # First GET has proved normal offline closure.
        initial_data=json.loads(raw,object_pairs_hook=creation.unique_pairs)
        self.initial_operation=operation_evidence(initial_data,self.prior)
        metadata=journal_metadata(initial_data)
        require(metadata['epoch_high_water']==before['epoch'],'Initial journal epoch differs from closed session')
        self.report.update(prior_journal_evidence=self.initial_operation,prior_journal_metadata=metadata)
        self.report.update(prior_journal_sha256=hashlib.sha256(raw).hexdigest(),
            prior_may_have_sent_proven=True,prior_reentry_present=self.initial_operation['postcondition']['reentry'] is not None)
        self.epoch=before['epoch']+1
        self.report['ended_offline']=True
        self.record('offline_before',before)
        from playwright.sync_api import sync_playwright
        self.playwright=sync_playwright().start()
        self.browser=self.playwright.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True,args=['--disable-background-networking'])
        context=self.browser.new_context(viewport={'width':1440,'height':1100},service_workers='block')
        self.report['browser']=dict(version=self.browser.version,channel='actual Chrome executable')
        context.route('**/*',self.guard)
        context.route_web_socket('**/*',lambda ws:(self.report['errors'].append(dict(source='blocked_websocket')),ws.close()))
        self.page=context.new_page();self.page.set_default_timeout(15000)
        self.page.on('pageerror',lambda e:self.report['errors'].append(dict(source='pageerror',**safe_error(e))))
        self.page.on('response',self.response)
        self.page.goto(ORIGIN+'/')
        self.page.wait_for_function('!!window.starterRewardUI&&!!window.characterSelectionUI')
        self.stage='login';self.page.locator('#character-login').click()
        waiting=self.wait(lambda s:s.get('phase')=='selecting' and s.get('character_selection') is not None)
        self.identity=reentry.lobby(waiting,self.epoch,self.old_hash)
        self.record('protected_actual02',waiting)
        self.page.wait_for_function('id=>characterSelectionUI.visible&&characterSelectionUI.valid&&characterSelectionUI.selection?.selection_id===id',arg=self.identity['selection_id'])
        self.stage='select'
        self.page.locator('#character-selection input[type="radio"][value="1"]').check()
        with self.page.expect_response(lambda r:urlsplit(r.url).path=='/api/characters/select') as response:
            self.page.evaluate_handle('()=>characterSelectionUI.confirmButton').as_element().click()
        require(response.value.status==200,'Selection failed')
        current=self.wait(lambda s:s.get('phase')=='online' and s.get('ready') is True
            and type(s.get('world')) is dict
            and all(s['world'].get(k) is True for k in reward.FIELDS[-3:]))
        self.stage='observe'
        row=observed_receipt(current,self.prior,self.initial_operation)  # No qualifying receipt means cleanup, never a grant.
        self.report['observed_receipt']=row
        self.report['current_public']=reward.public_snapshot(current)
        self.save()
        require(row['postcondition'].get('reentry') is not None,'Complete reentry receipt required')
        stored_epoch=row['postcondition']['reentry'].get('epoch')
        require(type(stored_epoch) is int and (stored_epoch<self.epoch if self.initial_operation['postcondition']['reentry'] is not None
                else stored_epoch==self.epoch),'Reentry epoch provenance differs')
        reentry.audit_packets(current,selected=True)
        require(current.get('character_selection') is None
                and current.get('transport',{}).get('zone_connections')==1,'Single passive entry required')
        self.page.wait_for_function('v=>worldPreview.live.ready&&worldPreview.live.epoch===v.epoch&&gameplay.world?.map===v.map&&starterRewardUI.world===gameplay.world&&JSON.stringify(starterRewardUI.state.operations.find(r=>r.request_id===v.receipt.request_id))===JSON.stringify(v.receipt)',
            arg=dict(epoch=self.epoch,map=current['world']['map'],receipt=row))
        path=self.out/'01-observed-reentry.png'
        self.page.locator('#starter-reward-panel').screenshot(path=str(path))
        self.report['screenshots'].append(dict(file=path.name,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),kind='own_reward_panel_only'))
        self.stage='logout';self.click('#live-disconnect','/api/logout')
        ended=self.state()
        self.report['closes'].append(reentry.validate_closed(ended,self.epoch,['login','manager','zone']))
        self.owned=False;self.report['ended_offline']=True
        reentry.audit_packets(ended,selected=True)
        self.page.wait_for_function("document.getElementById('network-status').textContent.includes('已退出在线预览并释放独立游戏会话')")
        self.record('normally_closed',ended)
        self.stage='journal'
        raw=creation.read_regular(JOURNAL,1024*1024)  # Only after the normal owned close above.
        final_data=json.loads(raw,object_pairs_hook=creation.unique_pairs)
        metadata=journal_metadata(final_data)
        require(metadata['epoch_high_water']==ended['epoch'] and metadata['revision']>self.report['prior_journal_metadata']['revision'],
            'Final journal epoch or revision differs from completed observation')
        self.report['final_journal_metadata']=metadata
        evidence,comparison=journal_evidence(final_data,
            self.prior,self.initial_operation,row,self.report['current_public'])
        self.report.update(journal_evidence=evidence,current_public_comparison=comparison,
            current_public_matches_stored_snapshot=comparison['current_public_matches_stored_snapshot'])
        self.report['journal_sha256']=hashlib.sha256(raw).hexdigest()
        self.report['reentry_receipt']=row
        self.report['stored_reentry_state']=row['postcondition']['reentry']['state']
        paths=[r['path'] for r in self.report['requests'] if r['method']=='POST']
        require(paths==['/api/login','/api/characters/select','/api/logout'],'Unexpected POST sequence')
        require(any(r['path']=='/api/events' and r['method']=='GET' for r in self.report['requests'])
                and any(r['path']=='/api/events' and r['status']==200 for r in self.report['responses']),'Actual SSE GET/200 missing')
        self.report['status']='observed'  # A mismatch is observed evidence, never reward success.

    def execute(self):
        try:self.normal()
        except BaseException as error:self.report.update(status='failed',failed_stage=self.stage,error=safe_error(error))
        finally:
            if self.owned:
                self.stage='cleanup'
                try:
                    self.owned_state(self.state())
                    def record(path):
                        self.report['requests'].append(dict(method='POST',path=path,stage='cleanup'));self.save()
                    self.report['closes'].append(reentry.cleanup_owned(self.opener,self.state,self.epoch,self.budget,record))
                    self.owned=False;self.report['ended_offline']=True
                except BaseException as error:self.report.update(cleanup_error=safe_error(error),root_action_required=True)
            for obj,method in ((self.browser,'close'),(self.playwright,'stop')):
                if obj:
                    try:getattr(obj,method)()
                    except BaseException as error:self.report['errors'].append(dict(source='browser_cleanup',**safe_error(error)))
            try:
                unchanged(self.source,self.head)
                require(all(hashlib.sha256(creation.read_regular(ROOT/'web'/path.lstrip('/'),128*1024*1024)).hexdigest()==h
                            for path,h in self.report['assets'].items()),'Loaded assets changed')
                self.report.update(source_hashes_stable=True,assets_stable=True,source_sha256_end=self.source,commit_end=self.head)
            except BaseException as error:self.report.update(status='failed',source_hashes_stable=False,source_error=safe_error(error))
            if not self.report['ended_offline'] or self.report['errors']:self.report['status']='failed'
            self.report['finished_utc']=datetime.now(timezone.utc).isoformat();self.save()
            print(json.dumps({k:self.report.get(k) for k in ('status','failed_stage','error','ended_offline','source_hashes_stable')}))
        return 0 if self.report['status']=='observed' else 1


def parser():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for flag in ('exclusive-root-lease','allow-passive-observation','print-source-digest'):p.add_argument('--'+flag,action='store_true')
    for flag in ('source-commit','loaded-source-digest','request-id','prior-report','prior-report-sha256','output'):p.add_argument('--'+flag)
    for flag in ('expected-offline-epoch','expected-close-epoch','expected-zone-connections'):p.add_argument('--'+flag,type=int)
    p.add_argument('--loaded-gateway-commit')
    return p


def main(argv=None):
    args=parser().parse_args(argv)
    optins=(args.exclusive_root_lease,args.allow_passive_observation,args.source_commit,args.loaded_source_digest,
            args.request_id,args.prior_report,args.prior_report_sha256,args.output,args.loaded_gateway_commit)
    if args.print_source_digest:
        if any(optins) or any(v is not None for v in (args.expected_offline_epoch,args.expected_close_epoch,args.expected_zone_connections)):parser().error('Digest-only cannot execute')
        print(digest(hashes()));return 0
    if not all(optins) or args.expected_offline_epoch is None or args.expected_offline_epoch<0 or args.expected_close_epoch is None or args.expected_zone_connections not in (1,2):
        parser().error('Root lease, passive permission, frozen source, offline epoch, fixed request ID and pinned prior report required')
    require(re.fullmatch('[0-9a-f]{40}',args.source_commit) is not None,'Full frozen commit required')
    require(re.fullmatch(r'[A-Za-z0-9_-]{1,80}',args.request_id) is not None,'Fixed request ID required')
    source=hashes();head=selection.commit()
    require(head==args.source_commit and digest(source)==args.loaded_source_digest,'Frozen source differs')
    loaded=loaded_gateway_sources(args.loaded_gateway_commit)
    prior=read_prior(ROOT/args.prior_report,args.prior_report_sha256,args.request_id)
    old_hash=reentry.pinned_creation()
    out=(ROOT/args.output).resolve()
    require(out.parent==ROOT/'var' and out.name.startswith('t251-starter-reward-observe-') and not out.exists(),
            'Fresh dedicated output required')
    require(not any(p.is_symlink() for p in (ROOT/args.output,*(ROOT/args.output).parents)),'Output symlink refused')
    out.mkdir(exist_ok=False)
    return Run(out,source,head,old_hash,args.expected_offline_epoch,prior,args.prior_report_sha256,
        close_epoch=args.expected_close_epoch,zone_connections=args.expected_zone_connections,
        loaded_gateway_commit=args.loaded_gateway_commit,loaded_gateway_sha256=loaded).execute()


if __name__=='__main__':
    try:raise SystemExit(main())
    except Exception as error:
        print(json.dumps(dict(status='failed',failed_stage='preflight',error=safe_error(error))))
        raise SystemExit(1)
