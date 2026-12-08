"""T626 SYNTHETIC future T615/SQL/console fixtures; never live success or input."""
import contextlib
import copy
import io
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
import check_quest2_completion_save as m
import test_quest2_acceptance_save as previous


def fixtures(count=1, gold=792535):
    args, _, data, inputs = previous.fixtures()
    state = inputs[args.live_report]['steps'][0]['state']
    # Deliberately sparse, 12 final slots, different gold, complete item metadata.
    del state['world']['inventory']['pocket']['12']
    state['world']['player']['gold'] = gold
    state['quest_action'] = dict(pending=None, uncertain=False, operation=None)
    state['world']['quests'] = {'1': 2, '2': 1}
    state['epoch'] = args.offline_epoch - 2
    leaf = dict(slot=19, item=357, count=count, option=0, option_level=0,
                duration=0, synergy=0, synergy_level=0)
    state['world']['inventory']['pocket']['19'] = leaf
    before = copy.deepcopy(state)
    body = dict(epoch=state['epoch'], request_id='synthetic-submit-only', npc_key='5:0', revision=3,
        action='submit', expected=dict(inventory=copy.deepcopy(state['world']['inventory']),
            quests=copy.deepcopy(state['world']['quests']), gold=gold))
    remaining = dict(leaf, count=count-1) if count > 1 else None
    receipt = dict(body, kind='quest_action', quest=2, status='confirmed', write_started=True,
        observed=dict(quest=dict(quest=2, state=2), consumed=[dict(item=357, quantity=1,
            slot=19, before=copy.deepcopy(leaf), after=remaining)]))
    state['world']['quests'] = {'1': 2, '2': 2}
    if remaining is None: del state['world']['inventory']['pocket']['19']
    else: state['world']['inventory']['pocket']['19'] = copy.deepcopy(remaining)
    state['quest_action']['operation'] = copy.deepcopy(receipt)
    after = copy.deepcopy(state)
    state['epoch'] += 1
    state['quest_action']['operation'] = dict(copy.deepcopy(receipt), prior_session=True)
    report = dict(tool='T615', status='passed', actual_game_server=True, synthetic_events=False,
        root_action_required=False, errors=[], source_commit=args.live_source_commit,
        terminal_state=inputs[args.offline_state], steps=[dict(step='before_normal_close', state=state)],
        submit_receipt=copy.deepcopy(receipt), submit=dict(before=before, after=after, body=body, receipt=receipt),
        close_identity=dict(attempt=state['epoch'], public=state['epoch'], zones=1, retry=state['retry']),
        recovery=dict(fresh66_68_43=True, new43_preserves_task=True, prior_receipt_unchanged=True,
            no_old_POST_replay=True, new_attempt=state['epoch'], public_epoch=state['epoch']),
        **{k: True for k in m.model.SUCCESS_FLAGS})
    inputs[args.live_report] = report
    proof = inputs[args.root_verification]
    proof.pop('quest2_acceptance_confirmed')
    proof['quest2_completion_confirmed'] = True
    inputs[args.root_lease]['purpose'] = 'T626 selected save'
    data['quest_log'][1] = [2, 2, m.model.HISTORICAL_START, m.model.HISTORICAL_START+100, 1]
    data['hidden_switches'] = [[8, 1, 0], [9, 1, None], [1001, 1, 0]]
    data['hero'][0][-1] = gold
    expected = m.model.snapshot(report, args.offline_epoch, args.live_source_commit)
    expected['input_report_status'] = 'passed'
    data['bag'] = [[1,2,0,r['item'],0,r['slot'],r['count'],r['option'],r['option_level'],
        r['duration'],r['synergy'],r['synergy_level']] for r in expected['inventory']]
    return args, expected, data, inputs


def recovery_fixtures():
    """Synthetic T630 only; known origin identifiers are not live result evidence."""
    args, _, data, inputs = fixtures()
    report = inputs[args.live_report]
    report['tool'] = 'T630'
    historical = report.pop('submit')
    historical.update(report_sha256=m.model.SUBMISSION_REPORT_SHA,
        source_commit=m.model.SUBMISSION_SOURCE_COMMIT)
    report['historical_submission'] = historical
    del report['submit_receipt']
    for key in set(m.model.SUCCESS_FLAGS)-set(m.model.RECOVERY_FLAGS): del report[key]
    report.update({key:True for key in m.model.RECOVERY_FLAGS})
    report['recovery'].pop('prior_receipt_unchanged')
    report['recovery']['current_receipt_absent'] = True
    final = report['steps'][0]['state']; final['quest_action']['operation'] = None
    report['steps'].insert(0,dict(step='after_owned_recovery',state=copy.deepcopy(final)))
    for key in ('report_sha256','source_commit'):
        inputs[args.root_verification]['submission_'+key] = historical[key]
    expected = m.model.snapshot(report,args.offline_epoch,args.live_source_commit)
    expected['input_report_status'] = 'passed'
    return args,expected,data,inputs


class Tests(unittest.TestCase):
    def inspect(self, data=None, broken=False, drift=False, frame=None):
        args, expected, default, _ = fixtures(); data = default if data is None else data
        result = dict(inspection_complete=False, observation_provisional=True)
        stream = previous.Stream(data, broken)
        if frame:
            for row in stream.replies:
                if row.get('kind') == 'rows' and row['index'] == frame[0]: row['frame'] = frame[1]
        with contextlib.ExitStack() as stack:
            for target, name, value in ((m, 'verify_source_commit', None),
                (m.safe, 'persistent_epoch', {'epoch_high_water': args.offline_epoch, 'sha256': 'f'*64}),
                (m.prior, 'load_credentials', {}), (m.shared, 'ConsoleStream', stream)):
                stack.enter_context(patch.object(target, name, return_value=value))
            stack.enter_context(patch.object(m, 'read_inputs', return_value=expected,
                side_effect=[expected]*9+[{}] if drift == 'input' else None))
            stack.enter_context(patch.object(m, 'source_fingerprints', return_value={},
                side_effect=[{}]*9+[{'changed': True}] if drift == 'source' else None))
            try: m.inspect_save(result, args, {}, expected)
            except ValueError: return result, stream, False
        return result, stream, True

    def test_t630_synthetic_recovery_and_historical_consumption_separate(self):
        args,expected,_,inputs = recovery_fixtures()
        with patch.object(m.safe,'read_json',side_effect=lambda p,*a:(inputs[p],'synthetic')):
            self.assertEqual(m.read_inputs(args),expected)
        self.assertEqual(expected['historical_submission'],dict(
            report_sha256=m.model.SUBMISSION_REPORT_SHA,source_commit=m.model.SUBMISSION_SOURCE_COMMIT,
            current_session_receipt_absent=True,new_snapshot_is_submission_ack=False))
        # Same unchanged eight-SELECT executor, now with T630 expected evidence.
        with patch(__name__+'.fixtures',return_value=(args,expected,recovery_fixtures()[2],inputs)):
            result,stream,ok = self.inspect()
        self.assertTrue(ok); self.assertEqual(result['queries_dispatched'],8)
        self.assertEqual(result['console_sessions_started'],1)
        self.assertEqual(result['comparison']['submission_evidence'],expected['historical_submission'])
        self.assertFalse(result['comparison']['old_action_ack_inferred'])

    def test_t630_rejects_missing_flags_current_receipts_and_wrong_origin(self):
        args,_,_,inputs = recovery_fixtures(); report=inputs[args.live_report]
        changes=[lambda r,k=k:r.__setitem__(k,False) for k in m.model.RECOVERY_FLAGS]
        changes += [lambda r:r.__setitem__('status','failed'),lambda r:r.__setitem__('tool','T631'),
            lambda r:r.__setitem__('submit',r['historical_submission']),
            lambda r:r.__setitem__('submit_receipt',r['historical_submission']['receipt']),
            lambda r:r['historical_submission'].__setitem__('report_sha256','0'*64),
            lambda r:r['historical_submission'].__setitem__('source_commit','0'*40),
            lambda r:r['recovery'].__setitem__('current_receipt_absent',False),
            lambda r:r['historical_submission']['receipt'].__setitem__('status','unknown'),
            lambda r:r['historical_submission']['body'].__setitem__('request_id','different'),
            lambda r:r['historical_submission']['before']['world']['inventory']['pocket'].pop('19'),
            lambda r:r['steps'][-1]['state']['world']['player'].__setitem__('gold',0)]
        for index in (0,1):
            changes.append(lambda r,i=index:r['steps'][i]['state']['quest_action'].__setitem__(
                'operation',dict(r['historical_submission']['receipt'],prior_session=True)))
        for mutate in changes:
            r=copy.deepcopy(report); mutate(r)
            with self.assertRaises(ValueError):m.model.snapshot(r,args.offline_epoch,args.live_source_commit)

    def test_t630_root_proof_binds_both_source_reports(self):
        args,_,_,inputs=recovery_fixtures()
        for key in ('submission_report_sha256','submission_source_commit','report_sha256','source_commit'):
            for value in (None,'0'*64):
                changed=copy.deepcopy(inputs);changed[args.root_verification][key]=value
                with self.subTest(key=key,value=value),patch.object(m.safe,'read_json',side_effect=lambda p,*a:(changed[p],'synthetic')):
                    with self.assertRaises(ValueError):m.read_inputs(args)

    def test_synthetic_success_once_eight_and_dynamic_final_assets(self):
        result, stream, ok = self.inspect()
        self.assertTrue(ok); self.assertTrue(result['inspection_complete'])
        self.assertEqual(result['queries_dispatched'], 8); self.assertEqual(result['console_sessions_started'], 1)
        self.assertEqual([v for v in stream.sent if v.startswith('CONTINUE')], ['CONTINUE '+str(i)+'\n' for i in range(8) for _ in range(2)])
        self.assertTrue(stream.closed); self.assertFalse(result['observation_provisional'])
        c = result['comparison']; self.assertEqual(c['gold'], 792535); self.assertEqual(len(c['inventory']), 12)
        self.assertEqual(c['equipment'], {}); self.assertFalse(c['hidden_switches']['10']['present'])
        for k in ('hidden_delta_verified', 'old_action_ack_inferred', 'atomic_multi_table_save_verified',
                  'pets_sql_verified', 'full_save_verified'): self.assertFalse(c[k])
        for count, gold in ((2, 5), (99, 1234567)):
            args, expected, data, inputs = fixtures(count, gold)
            self.assertEqual(len(expected['inventory']), 13)
            self.assertEqual(expected['submitted_leaf']['after']['count'], count-1)
            meta = m.model.public.schema(data['schema'])
            m.model.public.validate_step('hero', data['hero'], meta, expected)
            m.model.public.validate_step('bag', data['bag'], meta, expected)

    def test_task1_retained_task2_completed_once_real_endtime(self):
        _, _, data, _ = fixtures(); schema = m.model.selected.validate_schema(data['quest_schema'])
        m.model.validate_log(data['quest_log'], schema)
        for task in (0, 1):
            for col in range(5):
                values = (None, True, -1, 0) if col == 3 else (None, True, -1, data['quest_log'][task][col]+1)
                for value in values:
                    rows = copy.deepcopy(data['quest_log']); rows[task][col] = value
                    with self.subTest(task=task, col=col, value=value), self.assertRaises(ValueError): m.model.validate_log(rows, schema)
        for end in (m.model.HISTORICAL_START, m.model.HISTORICAL_START-1, 2**32):
            rows = copy.deepcopy(data['quest_log']); rows[1][3] = end
            with self.assertRaises(ValueError): m.model.validate_log(rows, schema)
        for rows in ([], data['quest_log'][:1], data['quest_log']*2, list(reversed(data['quest_log']))):
            with self.assertRaises(ValueError): m.model.validate_log(rows, schema)

    def test_switch9_required_switch10_only_observed_null_zero_distinct(self):
        _, _, data, _ = fixtures(); schema = m.model.selected.validate_schema(data['quest_schema'])
        for count, time in ((0, 0), (7, None), (1, 1796740000)):
            rows = data['hidden_switches'][:2] + [[10, count, time]] + data['hidden_switches'][2:]
            got = m.model.validate_switches(rows, schema)['10']
            self.assertEqual(got, dict(present=True, success_count=count, success_time=time))
        for key in (8, 9, 1001):
            for count in (0, 2, None, True):
                rows = copy.deepcopy(data['hidden_switches'])
                next(r for r in rows if r[0] == key)[1] = count
                with self.assertRaises(ValueError): m.model.validate_switches(rows, schema)
            with self.assertRaises(ValueError): m.model.validate_switches([r for r in data['hidden_switches'] if r[0] != key], schema)
        for rows in (data['hidden_switches']*2, list(reversed(data['hidden_switches']))):
            with self.assertRaises(ValueError): m.model.validate_switches(rows, schema)

    def test_complete_dynamic_sql_assets_all_fields_and_equipment(self):
        _, expected, data, _ = fixtures(); meta = m.model.public.schema(data['schema'])
        for slot in range(len(data['bag'])):
            for col in range(12):
                if col == 2: continue  # SQL item serial is observed, not a public identity.
                rows = copy.deepcopy(data['bag']); rows[slot][col] += 1
                with self.subTest(slot=slot, col=col), self.assertRaises(ValueError): m.model.public.validate_step('bag', rows, meta, expected)
        for rows in (data['bag'][:-1], data['bag']+[data['bag'][0]]):
            with self.assertRaises(ValueError): m.model.public.validate_step('bag', rows, meta, expected)
        for col in range(5):
            rows = copy.deepcopy(data['hero']); rows[0][col] += 1
            with self.assertRaises(ValueError): m.model.public.validate_step('hero', rows, meta, expected)

    def test_refuse_failed_partial_missing_final_flags_and_unresolved(self):
        args, _, _, inputs = fixtures(); report = inputs[args.live_report]
        changes = [(k,False) for k in m.model.SUCCESS_FLAGS] + [('status','failed'),('status','partial'),
            ('tool','T609'),('actual_game_server',False),('synthetic_events',True),('root_action_required',True),
            ('errors',['bad']),('source_commit','0'*40)]
        for key, value in changes:
            r = copy.deepcopy(report); r[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError): m.model.snapshot(r, args.offline_epoch, args.live_source_commit)
        for mutate in (lambda r:r['steps'].clear(), lambda r:r['steps'].append(r['steps'][0]),
            lambda r:r['steps'][0]['state'].__setitem__('pending', {'kind':'quest'}),
            lambda r:r['steps'][0]['state']['world'].__setitem__('quests_snapshot_complete',False),
            lambda r:r['steps'][0]['state']['world']['inventory'].__setitem__('equipment',{'0':123}),
            lambda r:r['steps'][0]['state']['world']['player'].__setitem__('gold',282476),
            lambda r:r['close_identity'].__setitem__('attempt',0),
            lambda r:r['recovery'].__setitem__('no_old_POST_replay',False)):
            r = copy.deepcopy(report); mutate(r)
            with self.assertRaises(ValueError): m.model.snapshot(r, args.offline_epoch, args.live_source_commit)

    def test_leaf_consumption_bound_to_current_receipt_and_restored_bag(self):
        args, _, _, inputs = fixtures(); report = inputs[args.live_report]
        mutations = [lambda r:r['submit']['before']['world']['inventory']['pocket'].pop('19'),
            lambda r:r['submit']['body'].__setitem__('request_id','different'),
            lambda r:r['submit']['receipt'].__setitem__('prior_session',True),
            lambda r:r['submit']['receipt'].__setitem__('status','unknown'),
            lambda r:r['submit_receipt']['observed']['consumed'].clear(),
            lambda r:r['submit']['after']['world']['inventory']['pocket']['0'].__setitem__('duration',0),
            lambda r:r['steps'][0]['state']['quest_action']['operation'].pop('prior_session'),
            lambda r:r['submit']['before']['world']['player'].__setitem__('gold',0)]
        for mutate in mutations:
            r = copy.deepcopy(report); mutate(r)
            with self.assertRaises(ValueError): m.model.snapshot(r, args.offline_epoch, args.live_source_commit)
        # A fully coherent receipt still cannot consume a later numeric leaf slot.
        r = copy.deepcopy(report)
        extra = dict(r['submit']['before']['world']['inventory']['pocket']['19'], slot=2)
        for state in (r['submit']['before'],r['submit']['after'],r['steps'][0]['state']):
            state['world']['inventory']['pocket']['2'] = copy.deepcopy(extra)
        for value in (r['submit']['body'],r['submit']['receipt'],r['submit_receipt'],
            r['submit']['after']['quest_action']['operation'],r['steps'][0]['state']['quest_action']['operation']):
            value['expected']['inventory']['pocket']['2'] = copy.deepcopy(extra)
        with self.assertRaises(ValueError): m.model.snapshot(r, args.offline_epoch, args.live_source_commit)

    def test_proof_lease_terminal_bindings(self):
        args, expected, _, inputs = fixtures()
        with patch.object(m.safe,'read_json',side_effect=lambda p,*a:(inputs[p],'synthetic')):
            self.assertEqual(m.read_inputs(args),expected)
        changes = [(args.root_verification,k,False) for k in m.model.PROOF_FLAGS]
        changes += [(args.root_verification,k,'0'*64) for k in ('report_sha256','terminal_sha256','source_commit')]
        changes += [(args.root_lease,k,None) for k in inputs[args.root_lease]]
        changes += [(args.offline_state,'retry',9),(args.offline_state,'bridge_ms',float('inf'))]
        for path,key,value in changes:
            changed = copy.deepcopy(inputs); changed[path][key] = value
            with self.subTest(path=path,key=key), patch.object(m.safe,'read_json',side_effect=lambda p,*a:(changed[p],'synthetic')):
                with self.assertRaises(ValueError): m.read_inputs(args)

    def test_each_rejected_or_missing_frame_stops_dispatch(self):
        for index,(step,_) in enumerate(m.QUERY_PLAN):
            _,_,data,_ = fixtures()
            if step in ('quest_schema','schema'): data[step].pop()
            elif step == 'hidden_switches': data[step][1][1] = 0
            elif step == 'quest_log': data[step][1][3] = None
            else: data[step][0][0] = 2
            for changed,frame in ((data,None),(None,(index,'missing'))):
                result,stream,ok = self.inspect(changed,frame=frame)
                with self.subTest(step=step,frame=frame):
                    self.assertFalse(ok); self.assertEqual(result['queries_dispatched'],index+1)
                    self.assertNotIn('CONTINUE '+str(index+1)+'\n',stream.sent)
                    self.assertTrue(result['observation_provisional']); self.assertFalse(result['inspection_complete'])
                    self.assertEqual(result['console_sessions_started'],1)

    def test_unknown_exit_and_final_drift_never_retry(self):
        for options in (dict(broken=True),dict(drift='source'),dict(drift='input')):
            result,stream,ok = self.inspect(**options)
            self.assertFalse(ok); self.assertFalse(result['inspection_complete'])
            self.assertTrue(result['observation_provisional']); self.assertEqual(result['queries_dispatched'],8)
            self.assertEqual(result['console_sessions_started'],1)
            self.assertEqual(sum(v.startswith('CONTINUE') for v in stream.sent),16)  # Dispatch + accepted-frame handshake, no redispatch.
        result,_,_ = self.inspect(broken=True)
        self.assertFalse(result['console_logged_out']); self.assertTrue(result['root_action_required'])
        args,expected,_,_ = fixtures(); result = {}
        with patch.object(m,'source_fingerprints',return_value={}),patch.object(m,'verify_source_commit'), \
            patch.object(m,'read_inputs',side_effect=ValueError('input changed')), \
            patch.object(m.prior,'load_credentials',side_effect=AssertionError('credentials')):
            with self.assertRaises(ValueError): m.inspect_save(result,args,{},expected)
        self.assertNotIn('queries_dispatched',result)

    def test_executor_namespace_isolated_and_exact_query_plan(self):
        old = m.accepted_driver
        for name in ('inspect_save','verify_source_commit','argument_parser'):
            a,b = getattr(m,name),getattr(old,name)
            self.assertIs(a.__code__,b.__code__); self.assertIs(a.__globals__,vars(m))
            self.assertIs(b.__globals__,vars(old)); self.assertIsNot(a.__globals__,b.__globals__)
        self.assertIs(m.QUERY_PLAN,old.QUERY_PLAN); self.assertIs(m.REMOTE,old.REMOTE)
        self.assertEqual(len(m.QUERY_PLAN),8)
        self.assertIs(old.model,previous.m.model); self.assertIsNot(old.model,m.model)
        old_inputs,old_sources = old.read_inputs,old.SOURCE_NAMES
        self.inspect()
        self.assertIs(old.read_inputs,old_inputs); self.assertIs(old.SOURCE_NAMES,old_sources)
        self.assertNotIn('tools/check_quest2_completion_save.py',old.SOURCE_NAMES)
        class ControlledFailure(Exception): pass
        ns = dict(re=m.re,ControlledFailure=ControlledFailure)
        exec('def parse(output):\n'+m.FRAME_BODY+'\n    return result_frame,rows',ns)
        self.assertEqual(ns['parse']('LRMM_ROWS_BEGIN\n9\tNULL\t0\nLRMM_QUERY_DONE:0')[1],[[9,None,0]])
        with self.assertRaises(ControlledFailure): ns['parse']('LRMM_ROWS_BEGIN\ninvalid\nLRMM_QUERY_DONE:0')
        compile(m.REMOTE.replace('PAYLOAD','{}',1),'<synthetic remote>','exec')
        code = "import sys,json;sys.path.insert(0,'tools');import check_quest2_completion_save;print(json.dumps([getattr(m,'__file__',None) for m in tuple(sys.modules.values())]))"
        completed = subprocess.run([sys.executable,'-B','-c',code],cwd=ROOT,capture_output=True,text=True,check=True)
        for path in json.loads(completed.stdout):
            if path and Path(path).is_relative_to(ROOT): self.assertIn(str(Path(path).relative_to(ROOT)),m.SOURCE_NAMES)

    def test_offline_help_digest_synthetic_preflight_no_side_effects(self):
        args,_,_,inputs = fixtures(); sources = m.source_fingerprints()
        argv = ['--preflight-only','--read-only','--exclusive-root-lease','--gateway-stopped']
        for key,value in vars(args).items(): argv.extend(['--'+key.replace('_','-'),str(value)])
        argv.extend(['--source-digest',m.prior.source_digest(sources),'--output',str(ROOT/'var/t626-unittest/report.json')])
        with patch.object(m,'verify_source_commit'),patch.object(m.safe,'read_json',side_effect=lambda p,*a:(inputs[p],'synthetic')), \
            patch.object(m.prior,'no_symlink',side_effect=lambda p:p), \
            patch.object(m.prior,'load_credentials',side_effect=AssertionError('credentials')), \
            patch.object(m.safe,'persistent_epoch',side_effect=AssertionError('registry')), \
            patch.object(m.shared,'ConsoleStream',side_effect=AssertionError('console')), \
            patch.object(m.shared,'ReportWriter',side_effect=AssertionError('output')),contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(m.main(argv),0); self.assertEqual(m.main(['--print-source-digest']),0)
            with self.assertRaises(SystemExit) as exited: m.main(['--help'])
            self.assertEqual(exited.exception.code,0)
            wrong = argv.copy(); wrong[wrong.index('--output')+1] = str(ROOT/'var/t610-unittest/report.json')
            self.assertEqual(m.main(wrong),1)
        self.assertIn('preflight_passed',out.getvalue()); self.assertFalse((ROOT/'var/t626-unittest').exists())


if __name__ == '__main__': unittest.main()
