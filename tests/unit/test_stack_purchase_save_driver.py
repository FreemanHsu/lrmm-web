"""T554 offline fixtures: actual T552/T541 projections; synthetic SQL envelopes."""
import copy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from types import SimpleNamespace

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
import check_stack_purchase_save as m


def fixtures():
    base,historical=m.read_baseline()
    expected=dict(base,stored_gold=4199989900,store_state=5,historical_pets=historical)
    old=json.loads((ROOT/m.T541).read_text())
    identity=copy.deepcopy(old['step_observations']['identity_before']['rows'])
    identity[0][5]=int(identity[0][5])
    data=dict(tables=[[i,1] for i in m.TAGS.values()],identity_before=identity,
        identity_after=copy.deepcopy(identity),hero=[[int(m.SERIAL),2,0,base['gold']]],
        store=[[4199989900,5]],empty_stores=[[1,0],[2,0]],bag=[],pets=[])
    # Typed metadata envelopes are synthetic. Values/layout below use actual evidence.
    for name,tables in m.SCHEMA_GROUPS.items():
        data[name]=[]
        for t in tables:
            for i,c in enumerate(m.COLUMNS[t],1):
                kind=9 if c=='name' else 5 if c=='serial' else 4
                data[name].append([m.TAGS[t]*100+i,i,kind,0 if c=='name' else 1,0])
    for r in base['inventory']:
        data['bag'].append([0,r['item'],0,r['slot'],r['count'],r['option'],r['option_level'],
                            r['duration'],r['synergy'],r['synergy_level']])
    for p in historical:data['pets'].append([int(p['serial']),p['storage'],p['slot'],p['resource']])
    return data,expected


class DriverTests(unittest.TestCase):
    def test_actual_recent_shapes_and_selected_match(self):
        data,expected=fixtures();out=m.compare(data,expected)
        self.assertEqual(out['character']['gold'],9100)
        self.assertEqual(out['inventory'][12]['count'],2)
        self.assertEqual(out['pets'][5]['serial'],'7716543578150952972')
        self.assertTrue(out['selected_fields_match'])

    def test_latest_snapshot_is_actual_not_count_override(self):
        report=json.loads((ROOT/m.T552).read_text())
        self.assertEqual(m.snapshot(report,2,153)['inventory'][0]['duration'],10800)
        for count,epoch in ((3,153),(2,156)):
            with self.subTest(count=count,epoch=epoch),self.assertRaises(ValueError):m.snapshot(report,count,epoch)
        report['normal_close_verified']=False
        with self.assertRaises(ValueError):m.snapshot(report,2,153)

    def test_bad_wallet_stack_slot_fields_and_warehouse_fail(self):
        cases=[('hero',0,3,4100),('bag',12,4,3),('bag',12,3,11),('bag',0,7,10799),
               ('bag',0,2,2),('store',0,0,4199999900),('store',0,1,3),('empty_stores',1,1,1)]
        for group,row,column,value in cases:
            with self.subTest(group=group,column=column):
                data,expected=fixtures();data[group][row][column]=value
                with self.assertRaises(ValueError):m.compare(data,expected)

    def test_role_owner_shard_and_pet_serial_fail(self):
        for group,column,value in [('identity_before',8,0),('identity_before',1,2),
                ('identity_before',5,int(m.SERIAL)+1),('identity_after',6,0),('pets',0,7716543578150952972),
                ('pets',1,2),('pets',2,5),('pets',3,341)]:
            with self.subTest(group=group,column=column):
                data,expected=fixtures();data[group][0][column]=value
                with self.assertRaises(ValueError):m.compare(data,expected)

    def test_serial_zero_repeats_and_u64_remain_exact(self):
        data,expected=fixtures();data['bag'][1][0]=2**64-1
        result=m.compare(data,expected)
        self.assertEqual(result['inventory'][0]['serial'],'0')
        self.assertEqual(result['inventory'][1]['serial'],'18446744073709551615')
        observed=m.observation('bag','complete',data['bag'])
        self.assertEqual(observed['rows'][1][0],'18446744073709551615')
        self.assertIsInstance(m.observation('identity_before','complete',data['identity_before'])['rows'][0][5],str)
        data['bag'][1][0]=2**64
        with self.assertRaises(ValueError):m.compare(data,expected)

    def test_bool_null_float_duplicate_or_missing_rows_fail(self):
        for value in (True,None,2.0):
            data,expected=fixtures();data['bag'][12][4]=value
            with self.subTest(value=value),self.assertRaises(ValueError):m.compare(data,expected)
        data,expected=fixtures();data['pets'].append(data['pets'][0])
        with self.assertRaises(ValueError):m.compare(data,expected)
        data,expected=fixtures();data['bag'].pop()
        with self.assertRaises(ValueError):m.compare(data,expected)

    def test_schema_bounds_and_no_arbitrary_sql(self):
        data,expected=fixtures();data['role_schema'][3][2]=4  # serial cannot be int
        with self.assertRaises(ValueError):m.compare(data,expected)
        self.assertEqual(len(m.QUERY_PLAN),11)
        for _,sql in m.QUERY_PLAN:
            self.assertTrue(sql.startswith('SELECT '));self.assertEqual(sql.count(';'),1)
            self.assertIn('LIMIT ',sql);self.assertNotIn('id_idx=1',sql)
        self.assertLess([n for n,_ in m.QUERY_PLAN].index('identity_before'),[n for n,_ in m.QUERY_PLAN].index('pets'))

    def test_normal_logout_is_required_for_nonprovisional(self):
        good=dict(status='running',observation_provisional=True,inspection_complete=False,
            comparison=dict(selected_fields_match=True),console_logged_out=True,
            queries_dispatched=11,console_completed_steps=11)
        for change in ({'console_logged_out':False},{'console_completed_steps':10},{'queries_dispatched':10}):
            result=dict(good,**change)
            with self.assertRaises(ValueError):m.finalize(result)
            self.assertTrue(result['observation_provisional']);self.assertFalse(result['inspection_complete'])
        m.finalize(good);self.assertEqual(good['status'],'selected_fields_observed')

    def test_single_console_host_identity_gate_and_unknown_logout(self):
        data,expected=fixtures()
        class Stream:
            def __init__(self,broken=False):
                self.sent=[];self.replies=[];self.broken=broken
                for i,(step,_) in enumerate(m.QUERY_PLAN):
                    self.replies.extend([dict(kind='ready',index=i),dict(kind='rows',index=i,frame='complete',rows=data[step])])
                self.replies.append(dict(kind='final',read_only=True,console_logged_out=True,completed=11,stopped=False,diagnostic=None))
            def send(self,text):self.sent.append(text)
            def receive(self):
                if self.broken and len(self.replies)==1:raise ValueError('unknown logout')
                return self.replies.pop(0)
            def finish(self):pass
            def close(self):pass
        for broken in (False,True):
            result=dict(status='running',queries_dispatched=0,observation_provisional=True,inspection_complete=False)
            stream=Stream(broken)
            args=SimpleNamespace(source_commit='a'*40,offline_epoch=153,offline_state_sha256='b'*64,
                                 root_lease_sha256='c'*64,setup_doc=Path('/not-read'))
            with patch.object(m,'source_fingerprints',return_value={}),patch.object(m,'verify_source_commit'), \
                 patch.object(m,'read_inputs',return_value=expected),patch.object(m.safe,'persistent_epoch',return_value={'epoch':153}), \
                 patch.object(m.prior,'load_credentials',return_value={}),patch.object(m.shared,'ConsoleStream',return_value=stream):
                if broken:
                    with self.assertRaises(ValueError):m.inspect_save(result,args,{},expected)
                    self.assertTrue(result['observation_provisional']);self.assertFalse(result['inspection_complete'])
                    self.assertTrue(result['root_action_required']);self.assertEqual(result['console_sessions_started'],1)
                else:
                    m.inspect_save(result,args,{},expected)
                    self.assertEqual(result['status'],'selected_fields_observed')
                    self.assertEqual(result['queries_dispatched'],11)
        # Identity mismatch must stop before any hero/item/pet query is permitted.
        data['identity_before'][0][8]=0;stream=Stream();result={}
        def gate(i,step):result['queries_dispatched']=i+1
        def observe(i,step,frame,rows):
            if step=='identity_before':m.identity(rows)
        with self.assertRaises(ValueError):
            m.shared.run_console({},gate,observe,result,lambda:None,query_plan=m.QUERY_PLAN,stream_factory=lambda _:stream)
        self.assertEqual(result['queries_dispatched'],5)
        self.assertNotIn('CONTINUE 5\n',stream.sent)

    def test_actual_extra_get_time_only_and_strict_input_binding(self):
        original=m.safe.read_json
        terminal=json.loads((ROOT/'docs/evidence/t552-offline-final-state-02.json').read_text())
        args=SimpleNamespace(live_report=ROOT/m.T552,live_report_sha256=m.PINS[m.T552],expected_count=2,
            offline_epoch=153,offline_state=ROOT/'docs/evidence/t552-offline-final-state-02.json',
            offline_state_sha256=m.sha((ROOT/'docs/evidence/t552-offline-final-state-02.json').read_bytes()),
            root_lease=Path('/not-read-lease'),root_lease_sha256='a'*64,source_commit='b'*40)
        lease=dict(owner='root',status='active',character=m.NAME,slot=2,purpose='T554',expected_end='root-owned test',
            source_commit=args.source_commit,offline_epoch=153,offline_state_sha256=args.offline_state_sha256,
            live_report_sha256=args.live_report_sha256,expected_count=2,account_ref='configured test account (not emitted)')
        def read(path,*a):
            if path==args.root_lease:return lease,'a'*64
            if path==args.offline_state:return terminal,args.offline_state_sha256
            return original(path,*a)
        with patch.object(m.safe,'read_json',side_effect=read):
            self.assertEqual(m.read_inputs(args)['gold'],9100)
            terminal['retry']=1
            with self.assertRaises(ValueError):m.read_inputs(args)
            terminal['retry']=0;lease['expected_count']=3
            with self.assertRaises(ValueError):m.read_inputs(args)

    def test_asset_unknown_stops_before_next_query(self):
        data,expected=fixtures()
        for step in ('hero','store','bag','pets','empty_stores'):
            m.validate_asset_step(step,data[step],expected)
        data['bag'][12][4]=3
        with self.assertRaises(ValueError):m.validate_asset_step('bag',data['bag'],expected)

    def test_help_digest_preflight_paths_have_no_external_calls(self):
        with patch.object(m.prior,'load_credentials',side_effect=AssertionError('credentials')), \
             patch.object(m.safe,'persistent_epoch',side_effect=AssertionError('registry')), \
             patch.object(m.shared,'ConsoleStream',side_effect=AssertionError('console')):
            m.argument_parser().format_help()
            self.assertIsInstance(m.prior.source_digest(m.source_fingerprints()),str)
            self.assertEqual(m.main(['--preflight-only']),1)


if __name__=='__main__':unittest.main()
