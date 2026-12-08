"""T630 root-only completed task2 reentry, zero-POST refresh and owned recovery.

Offline import/help/digest/preflight. Never open NPC251 or repeat submission.
"""
import argparse
from copy import deepcopy
from pathlib import Path
import json
import re
import sys
import time
from types import FunctionType
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_quest2_return_submit_live as t

ROOT, require, digest, sha, read = t.ROOT, t.require, t.digest, t.sha, t.read
LOGIN, SELECT, RESYNC, LOGOUT = t.LOGIN, t.SELECT, t.RESYNC, t.LOGOUT
POSTS = {LOGIN, SELECT, RESYNC, LOGOUT}
INPUTS = ('completion_report', 'completion_terminal', 'completion_proof', 'offline_state')
REPORT_SHA = 'e4d8e17a7a90eafb2d308604554ad946582f4c21a69a3d88917c575ea79fc589'
SUBMISSION_COMMIT = 'a0574a15830f3fde89f0f98988a2eb2e06316700'


def hashes():
    result = t.hashes()
    for path in ('tests/browser/test_quest2_completed_recovery_live.py',
                 'tests/unit/test_quest2_completed_recovery_live_driver.py',
                 'docs/tasks/T630-quest2-completed-recovery-live.md'):
        result[path] = sha(ROOT/path)
    return result


def completion_reference(r, terminal, proof, *, report_sha, terminal_sha, source_commit):
    require(report_sha == REPORT_SHA and source_commit == SUBMISSION_COMMIT,
            'Only SHA-bound actual02 submission may enter T630')
    require(r.get('tool') == 'T615' and r.get('status') == 'failed'
        and r.get('error') == dict(type='AssertionError', message='Actual unique42/85/A7 packet metadata required')
        and r.get('unresolved_result') is True and r.get('root_action_required') is True
        and r.get('ended_offline') is True and r.get('errors') == []
        and r.get('actual_game_server') is True and r.get('real_browser') is True
        and r.get('synthetic_events') is False, 'Original diagnostic failure flags must remain unchanged')
    require(proof.get('status') == 'verified_submission_despite_diagnostic_metadata_failure'
        and proof.get('report_sha256') == report_sha and proof.get('terminal_sha256') == terminal_sha
        and proof.get('source_commit') == r.get('source_commit') == source_commit
        and proof.get('source_digest') == r.get('source_digest') == digest(r['source_sha256'])
        and proof.get('source_files_verified') == len(r['source_sha256'])
        and all(proof.get(k) is True for k in ('full_other_assets_verified',
            'no_unresolved_economic_result', 'normal_close', 'quest2_completion_confirmed')),
        'Independent original packet/asset/terminal root proof required')
    def step(name):
        rows = [x['state'] for x in r['steps'] if x['step'] == name]
        require(len(rows) == 1, 'Unique original submission snapshot required')
        return rows[0]
    require(proof.get('submit_before_step') == 'before_submit'
        and proof.get('submit_after_step') == proof.get('baseline_step') == 'before_owned_cleanup',
        'Original pre-submit and actual cleanup baseline required')
    before, after = step('before_submit'), step('before_owned_cleanup')
    require(digest(after) == proof.get('baseline_state_sha256'), 'Root final baseline SHA differs')
    requests = [x for x in r['requests'] if x['path'] == t.ACTION]
    require(len(requests) == 1, 'Exactly one historical submission required')
    body = requests[0]['body']; receipt = t.receipt(after, body)
    require(receipt['request_id'] == proof.get('submit_request_id')
        and digest(receipt) == proof.get('submit_receipt_sha256')
        and body['expected'] == dict(quests=before['world']['quests'],
            gold=before['world']['player']['gold'], inventory=before['world']['inventory'])
        and before['epoch'] == after['epoch'] == body['epoch'] == 241,
        'Original request, preimage and confirmed receipt must bind root evidence')
    reference = {k: deepcopy(before['world'][k]) for k in t.FIELDS}
    t.assets(reference, after, stage='complete')
    require(set(after['world']['inventory']['pocket']) == {str(i) for i in range(12)}
        and not after['world']['inventory']['equipment']
        and set(after['world']['pets']) == {'1:'+str(i) for i in range(6)},
        'Actual final twelve bag slots and six pocket pets required')
    for key, pet in after['world']['pets'].items(): t.validate_pet(key, pet)
    identity = r['close_identity']
    require({k:v for k,v in terminal.items() if k != 'bridge_ms'} ==
        {k:v for k,v in r['terminal_state'].items() if k != 'bridge_ms'}, 'Original terminal differs')
    t.offline(terminal, 242, attempt=241, zones=1, retry=0)
    require(identity == dict(attempt=241, public=241, zones=1, retry=0)
        and proof.get('offline_epoch') == 242, 'Actual02 owned terminal required')
    cells = t.saved_path(after)
    require(cells == proof.get('possible_owner_cells'), 'Actual saved native segment required')
    history = dict(report_sha256=report_sha, source_commit=source_commit,
        before=deepcopy(before), after=deepcopy(after), body=deepcopy(body), receipt=deepcopy(receipt))
    return reference, cells, history


def preflight(a):
    source = hashes(); current = t.head()
    require(re.fullmatch('[0-9a-f]{40}', a.source_commit or '') and a.source_commit == current
        and a.loaded_gateway_commit == current and a.source_digest == digest(source), 'Frozen loaded source differs')
    for name in (*INPUTS, 'root_lease'):
        require(sha(Path(getattr(a, name)).resolve()) == getattr(a, name+'_sha256'), 'Exact input SHA required: '+name)
    r, terminal, proof = (read(Path(getattr(a, name)).resolve()) for name in INPUTS[:3])
    reference, cells, history = completion_reference(r, terminal, proof,
        report_sha=a.completion_report_sha256, terminal_sha=a.completion_terminal_sha256,
        source_commit=a.completion_source_commit)
    require(type(a.before_epoch) is int and a.before_epoch == terminal['epoch']
        and type(a.gateway_pid) is int and a.gateway_pid > 1 and a.exclusive_root_lease,
        'Independent fresh gateway/PID/root lease required')
    t.offline(read(Path(a.offline_state).resolve()), a.before_epoch)
    lease = read(Path(a.root_lease).resolve())
    expected = dict(owner='root', status='active', character='1707120702', slot=2,
        source_commit=current, loaded_gateway_commit=current, gateway_pid=a.gateway_pid,
        before_offline_epoch=a.before_epoch, offline_state_sha256=a.offline_state_sha256,
        account_ref='configured test account (not emitted)', completion_source_commit=a.completion_source_commit)
    expected.update({name+'_sha256':getattr(a,name+'_sha256') for name in INPUTS[:3]})
    require(all(lease.get(k) == v for k,v in expected.items()) and 'T630' in lease.get('purpose','')
        and isinstance(lease.get('expected_end'),str) and bool(lease['expected_end']), 'Current bound root lease required')
    a.saved_cells, a.start_map, a.historical_submission = cells, '017', history
    return source, reference


def current_receipt_absent(s):
    require(s['quest_action']['operation'] is None and s['quest_action']['candidate'] is None,
        'Fresh gateway cannot import historical submission or fill an old ACK')


class Budget:
    def __init__(self): self.counts = {}; self.poisoned = False
    def claim(self, path, body, expected):
        try:
            require(path in POSTS and digest(body) == digest(expected) and not self.counts.get(LOGOUT),
                'Only exact login/select/resync/logout allowed; no NPC/economic/move request')
            require(not self.counts.get(path), 'Each POST at most once')
            if path == LOGOUT: require(self.counts.get(LOGIN) == 1 and body == {}, 'Only owned login may close')
            else:
                require(not self.poisoned, 'Unknown outcome; close only')
                expected_prior = {LOGIN: {}, SELECT: {LOGIN:1}, RESYNC:{LOGIN:1,SELECT:1}}[path]
                require(self.counts == expected_prior, 'Exact bounded request order required')
            self.counts[path] = 1
        except Exception: self.poisoned = True; raise


def expected_post(path, *args, **kwargs):
    require(path in POSTS, 'No movement, NPC or economic POST permitted')
    return t.expected_post(path, *args, **kwargs)


# Reuse both dispatch guard layers verbatim with this module's narrower globals.
# No mutation of T615 globals or runner; its asset and auth checks remain intact.
_guard_globals = dict(t.Run.guard.__globals__, POSTS=POSTS, expected_post=expected_post)


class Run(t.Run):
    guard = FunctionType(t.Run.guard.__code__, _guard_globals)
    def __init__(self, a, source, reference, out):
        t.q.Run.__init__(self, a, source, reference, out)
        self.budget = Budget(); self.gates = 0; self.cross_pending = False; self.gate_before = None
        self.auth_cleanup_proof = None; self.consumption = 'complete'; self.end = time.monotonic()+570
        self.report.update(tool='T630', completion_recovered=False, recovery_verified=False,
            historical_submission=deepcopy(a.historical_submission),
            historical_submission_source='SHA-bound actual02 original report; not dispatched in this run',
            input_bindings={k:dict(sha256=getattr(a,k+'_sha256')) for k in INPUTS},
            limits=['Only one normal login/select/resync/logout; 600 seconds including reserved close.',
                'Zero movement/NPC/economic requests; current receipt remains None.',
                'Original failed/unresolved/root-action flags remain in historical source report.',
                'New entry proves current completion/assets; never supplements original ACK; no SQL.'])
    def frozen(self):
        require(t.head() == self.args.source_commit and hashes() == self.source, 'Frozen source changed')
        for name in (*INPUTS, 'root_lease'):
            require(sha(Path(getattr(self.args,name)).resolve()) == getattr(self.args,name+'_sha256'), 'Frozen input changed')
        require(all(sha(ROOT/'web'/p) == v for p,v in self.report['static_sha256'].items()), 'Loaded static changed')
    def inspect(self, s):
        current_receipt_absent(s)
        return super().inspect(s)
    def recover(self):
        before = self.inspect(self.state()); self.snapshot('before_resync',before); self.collect()
        previous = dict(epoch=self.attempt,complete=True,roles=['login','manager','zone'])
        self.before=before; self.armed=RESYNC; self.recover_pending=True; count=len(self.report['requests'])
        result=self.page.evaluate('epoch => worldPreview.live.post("/api/resync",{epoch})',self.epoch)
        require(self.armed is None and result == dict(resyncing=True,epoch=self.epoch), 'Unknown own resync outcome')
        s,auth=self.wait_auth(start_epoch=self.epoch+1,start_retry=self.retry+1,goal='online',origin_close=previous)
        require(s['world']['map']=='017' and s['world']['player']['cell'] in t.saved_path(before)
            and t.collision(s)['entry_generation']>t.collision(before)['entry_generation'], 'Actual saved017 fresh entry required')
        current_receipt_absent(s)
        require([r['path'] for r in self.report['requests'][count:]]==[RESYNC], 'No old POST replay during recovery')
        self.epoch=self.attempt=s['epoch']; self.retry=s['retry']
        self.recover_pending=False; self.entry_pending=True; self.entry(s)
        self.panel('quest-panel')
        self.page.wait_for_function('() => document.getElementById("quest-action-status").textContent.includes("已完成")')
        self.report['recovery']=dict(prior_connection_close=previous,old_attempt=previous['epoch'],new_attempt=self.attempt,
            public_epoch=self.epoch,authentication=auth,fresh66_68_43=True,new43_preserves_task=True,
            current_receipt_absent=True,no_old_POST_replay=True)
        self.snapshot('after_owned_recovery',s); self.shot('quest-recovered')
    def normal(self):
        self.page.goto(t.ORIGIN+'/',wait_until='domcontentloaded')
        self.page.wait_for_function('() => !!window.worldPreview && !!window.gameplay && !!window.characterSelectionUI && !!window.questActionUI')
        s=self.state(); self.fresh_gateway(s); self.snapshot('fresh_gateway',s); self.observe()
        self.click('#character-login',LOGIN,s)
        s,auth=self.wait_auth(start_epoch=self.epoch,start_retry=self.retry,goal='selecting',timeout=45)
        self.epoch=self.attempt=s['epoch']; self.retry=s['retry']; self.snapshot('actual_roster',s)
        expected_post(SELECT,s,self.epoch,{},level=self.reference['player']['level'])
        self.page.locator('#character-selection input[type="radio"][value="2"]').check()
        self.click('#character-selection button:has-text("进入游戏")',SELECT,s)
        self.entry(self.wait(lambda v:v['ready'],timeout=45),initial=True)
        self.refresh(); self.recover()
        before=self.inspect(self.state()); self.collect(); self.snapshot('before_normal_close',before)
        identity=dict(attempt=self.attempt,public=self.epoch,zones=before['transport']['zone_connections'],retry=self.retry)
        self.report['close_identity']=identity; self.click('#live-disconnect',LOGOUT,before)
        final=self.wait(lambda v:v['phase']=='offline',cleanup=True)
        t.offline(final,self.epoch+1,attempt=self.attempt,zones=identity['zones'],retry=self.retry)
        self.owned=False; self.report.update(ended_offline=True,normal_close_verified=True,terminal_state=final)
        require(self.budget.counts=={LOGIN:1,SELECT:1,RESYNC:1,LOGOUT:1}
            and not self.report['errors'] and not self.budget.poisoned, 'Exact completed recovery sequence required')
        self.frozen(); self.report.update(status='passed',source_hashes_stable=True,protected_assets_verified=True,
            completion_recovered=True,recovery_verified=True,selected_sql_save_verified=False)


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for name in ('print-source-digest','preflight-only','execute-quest2-completed-recovery-live','exclusive-root-lease'):
        p.add_argument('--'+name,action='store_true')
    names=('source_commit','source_digest','loaded_gateway_commit','completion_source_commit',
        *INPUTS,*(n+'_sha256' for n in INPUTS),'root_lease','root_lease_sha256')
    for name in (*names,'output'): p.add_argument('--'+name.replace('_','-'))
    p.add_argument('--before-epoch',type=int); p.add_argument('--gateway-pid',type=int); a=p.parse_args(argv)
    if a.print_source_digest: print(digest(hashes())); return 0
    require(all(getattr(a,n) is not None for n in (*names,'before_epoch','gateway_pid')), 'Complete root attestations required')
    source,reference=preflight(a)
    if a.preflight_only:
        print(json.dumps(dict(status='offline_preflight_passed',source_digest=digest(source),before_epoch=a.before_epoch))); return 0
    require(a.execute_quest2_completed_recovery_live and a.output, 'Explicit root execution and fresh output required')
    out=(ROOT/a.output).resolve()
    require(out.is_relative_to((ROOT/'var').resolve()) and out!=(ROOT/'var').resolve()
        and out.relative_to((ROOT/'var').resolve()).parts[0].startswith('t630-') and not out.exists(), 'Fresh var/t630-* output required')
    out.mkdir(parents=True,exist_ok=False); run=Run(a,source,reference,out); run.save(); result=run.execute()
    print(json.dumps({k:run.report.get(k) for k in ('status','completion_recovered','ended_offline','root_action_required','error')}))
    return result


if __name__=='__main__': raise SystemExit(main())
