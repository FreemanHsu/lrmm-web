"""T590 offline: actual T587 public evidence, synthetic SQL/proof/console fixtures."""
import contextlib
import copy
import io
import json
from pathlib import Path
import re
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
import check_quest_bead_save as m


def evidence():
    report=json.loads((ROOT/'docs/evidence/t587-quest-collection-live-01/report.json').read_text())
    terminal=json.loads((ROOT/'docs/evidence/t587-offline-final-state.json').read_text())
    return report,terminal


def final(report):
    return next(s['state'] for s in report['steps'] if s['step']=='before_normal_close')


def fixtures():
    report,terminal=evidence()
    expected=m.model.snapshot(report,185,report['source_commit'])
    selected=json.loads((ROOT/'docs/evidence/t554-stack-purchase-save-01.json').read_text())
    data=dict(identity_before=[[1,2,int(m.model.SERIAL),0,1]],identity_after=[[1,2,int(m.model.SERIAL),0,1]],
        schema=selected['step_observations']['role_schema']['rows'],
        hero=[[1,2,int(m.model.SERIAL),0,expected['public_player']['gold']]],bag=[])
    for row in expected['inventory']:
        data['bag'].append([1,2,0,row['item'],0,row['slot'],row['count'],row['option'],row['option_level'],
                            row['duration'],row['synergy'],row['synergy_level']])
    args=SimpleNamespace(source_commit='a'*40,live_source_commit=report['source_commit'],offline_epoch=185,
        live_report=Path('/fixture/report'),live_report_sha256='b'*64,
        offline_state=Path('/fixture/offline'),offline_state_sha256='c'*64,
        root_verification=Path('/fixture/proof'),root_verification_sha256='d'*64,
        root_lease=Path('/fixture/lease'),root_lease_sha256='e'*64,setup_doc=Path('/never-read-credentials'))
    proof=dict(report_sha256=args.live_report_sha256,terminal_sha256=args.offline_state_sha256,
        source_commit=args.live_source_commit,save_inspection_authorized=True,
        complete_final_public_snapshot_verified=True,no_unresolved_economic_result=True)
    lease=dict(owner='root',status='active',character=m.model.NAME,slot=2,serial=m.model.SERIAL,
        source_commit=args.source_commit,live_source_commit=args.live_source_commit,offline_epoch=185,offline_retry=1,
        offline_state_sha256=args.offline_state_sha256,live_report_sha256=args.live_report_sha256,
        root_verification_sha256=args.root_verification_sha256,gateway_stopped=True,
        account_ref='configured test account (not emitted)',purpose='T590 selected save',expected_end='normal logout')
    inputs={args.live_report:report,args.offline_state:terminal,args.root_verification:proof,args.root_lease:lease}
    return args,expected,data,inputs


class Stream:
    def __init__(self,data,broken=False):
        self.sent=[];self.replies=[];self.closed=False;self.broken=broken
        for i,(step,_) in enumerate(m.QUERY_PLAN):
            self.replies.extend([dict(kind='ready',index=i),dict(kind='rows',index=i,frame='complete',rows=data[step])])
        self.replies.append(dict(kind='final',read_only=True,console_logged_out=True,completed=5,stopped=False,diagnostic=None))
    def send(self,value):
        self.sent.append(value)
        if value=='STOP\n':self.replies=[]
    def receive(self):
        if self.broken and len(self.replies)==1:raise ValueError('unknown exit')
        if not self.replies:raise ValueError('stopped')
        return self.replies.pop(0)
    def close(self):self.closed=True
    def finish(self):pass


class Tests(unittest.TestCase):
    def inspect(self,data,broken=False):
        args,expected,_,_=fixtures();result=dict(inspection_complete=False,observation_provisional=True)
        stream=Stream(data,broken)
        with contextlib.ExitStack() as stack:
            for target,name,value in ((m,'source_fingerprints',{}),(m,'verify_source_commit',None),
                (m,'read_inputs',expected),(m.safe,'persistent_epoch',{'epoch_high_water':185,'sha256':'f'*64}),
                (m.prior,'load_credentials',{}),(m.shared,'ConsoleStream',stream)):
                stack.enter_context(patch.object(target,name,return_value=value))
            try:m.inspect_save(result,args,{},expected)
            except ValueError:return result,stream,False
        return result,stream,True

    def test_actual_t587_final_image_and_pickup(self):
        args,expected,data,_=fixtures()
        self.assertEqual(len(expected['inventory']),14)
        self.assertEqual(expected['inventory'][13]['item'],356)
        self.assertEqual(expected['public_player']['gold'],172285)
        self.assertEqual(expected['confirmed_pickups'][0]['count'],1)
        result,stream,ok=self.inspect(data)
        self.assertTrue(ok);self.assertEqual(result['status'],'selected_fields_observed')
        self.assertEqual(result['console_sessions_started'],1);self.assertTrue(stream.closed)
        self.assertEqual(result['queries_dispatched'],5)
        self.assertFalse(result['comparison']['level_free_points_sql_verified'])
        self.assertFalse(result['comparison']['quest_sql_verified'])

    def test_current_epoch_gold_and_inventory_are_not_old_pins(self):
        report,terminal=evidence();state=final(report)
        report['pickups']=[];report['status']='partial';state['epoch']=199
        report['terminal_state']['epoch']=200;state['retry']=2;report['terminal_state']['retry']=2
        state['world']['player']['gold']=236080;state['world']['player']['level']=11
        row=copy.deepcopy(state['world']['inventory']['pocket']['13']);row.update(slot=14,item=354,count=2)
        state['world']['inventory']['pocket']['14']=row
        for quest in ({},{'1':0},{'1':1},{'1':2}):
            state['world']['quests']=quest
            expected=m.model.snapshot(report,200,report['source_commit'])
            self.assertEqual(len(expected['inventory']),15);self.assertEqual(expected['public_player']['gold'],236080)
            self.assertEqual(expected['public_quests'],quest)

    def test_root_proof_lease_and_terminal_binding(self):
        args,_,_,inputs=fixtures()
        with patch.object(m.safe,'read_json',side_effect=lambda p,*a:(inputs[p],'fixture')):
            self.assertEqual(m.read_inputs(args)['input_report_status'],'passed')
            inputs[args.live_report]['status']='partial'
            self.assertEqual(m.read_inputs(args)['input_report_status'],'partial')
            for key in ('save_inspection_authorized','complete_final_public_snapshot_verified','no_unresolved_economic_result'):
                inputs[args.root_verification][key]=False
                with self.subTest(key=key),self.assertRaises(ValueError):m.read_inputs(args)
                inputs[args.root_verification][key]=True
            for path,key,bad in ((args.root_verification,'report_sha256','0'*64),
                (args.root_verification,'terminal_sha256','0'*64),(args.root_verification,'source_commit','0'*40),
                (args.root_lease,'serial',int(m.model.SERIAL)),(args.root_lease,'offline_retry',0),
                (args.root_lease,'gateway_stopped',False),(args.root_lease,'root_verification_sha256','0'*64)):
                old=inputs[path][key];inputs[path][key]=bad
                with self.subTest(key=key),self.assertRaises(ValueError):m.read_inputs(args)
                inputs[path][key]=old
            inputs[args.offline_state]['bridge_ms']+=1
            m.read_inputs(args)  # Only observation time may differ.
            inputs[args.offline_state]['retry']=2
            with self.assertRaises(ValueError):m.read_inputs(args)

    def test_failed_synthetic_and_unresolved_reports_rejected(self):
        report,_=evidence()
        for key,bad in (('status','failed'),('actual_game_server',False),('synthetic_events',True),
            ('root_action_required',True),('source_hashes_stable',False),('protected_assets_verified',False),
            ('normal_close_verified',False)):
            r=copy.deepcopy(report);r[key]=bad
            with self.subTest(key=key),self.assertRaises(ValueError):m.model.snapshot(r,185,r['source_commit'])
        for path,key,bad in (('state','growth_operation',{'status':'unconfirmed'}),
            ('state','quest_action',{'operation':{'status':'pending'}}),
            ('state','npc_session',{'pending':None,'uncertain':True}),
            ('world','pickup_pending',{'9':100}),('world','inventory_operation',{'status':'conflict'})):
            r=copy.deepcopy(report);state=final(r);target=state if path=='state' else state['world'];target[key]=bad
            with self.subTest(key=key),self.assertRaises(ValueError):m.model.snapshot(r,185,r['source_commit'])

    def test_identity_incomplete_images_and_unknown_quests_rejected(self):
        report,_=evidence()
        mutations=[lambda s:s['world']['player'].__setitem__('name','other'),
            lambda s:s['world']['player'].__setitem__('gold',True),lambda s:s['world']['player'].pop('free_points'),
            lambda s:s['world']['quests'].__setitem__('2',1),lambda s:s['world']['quests'].__setitem__('1',True),
            lambda s:s['world'].__setitem__('quests_snapshot_complete',False),
            lambda s:s['world']['initial_sections'].pop('0x68'),
            lambda s:s['world']['inventory']['pocket']['0'].pop('duration'),
            lambda s:s['world']['inventory']['pocket']['0'].__setitem__('slot',1),
            lambda s:s['world']['inventory'].__setitem__('equipment',{'0':{}})]
        for mutate in mutations:
            r=copy.deepcopy(report);mutate(final(r))
            with self.assertRaises((ValueError,KeyError)):m.model.snapshot(r,185,r['source_commit'])

    def test_pickup_requires_quantity_full_slot_and_own_double_evidence(self):
        report,_=evidence()
        mutations=[lambda p:p['receipt'].__setitem__('own_pickup_observed',False),
            lambda p:p['receipt'].__setitem__('status','unconfirmed'),
            lambda p:p['body'].__setitem__('epoch',183),
            lambda p:p['receipt']['item_observed'].__setitem__('count',2),
            lambda p:p['after']['world']['inventory']['pocket']['1'].__setitem__('count',98)]
        for mutate in mutations:
            r=copy.deepcopy(report);mutate(r['pickups'][0])
            with self.assertRaises(ValueError):m.model.snapshot(r,185,r['source_commit'])

    def test_all_sql_fields_and_ownership_compared(self):
        _,expected,data,_=fixtures();metadata=m.model.schema(data['schema'])
        for index in range(12):
            r=copy.deepcopy(data['bag']);r[-1][index]+=1
            if index==2:continue  # Item serial is an observation, not a pinned identity.
            with self.subTest(index=index),self.assertRaises(ValueError):m.model.validate_step('bag',r,metadata,expected)
        for rows in (data['bag'][:-1],data['bag']+[data['bag'][0]],data['bag']+[[1,2,0,356,2,1,1,0,0,0,0,0]]):
            with self.assertRaises(ValueError):m.model.validate_step('bag',rows,metadata,expected)
        for value in (None,True,1.0,-1,2**64):
            r=copy.deepcopy(data['bag']);r[0][2]=value
            with self.subTest(value=value),self.assertRaises(ValueError):m.model.validate_step('bag',r,metadata,expected)

    def test_u64_and_repeated_zero_serials_remain_observations(self):
        _,expected,data,_=fixtures();data['bag'][0][2]=2**64-1
        rows=m.model.validate_step('bag',data['bag'],m.model.schema(data['schema']),expected)
        self.assertEqual(rows[0]['serial'],'18446744073709551615')
        self.assertEqual(rows[1]['serial'],'0');self.assertEqual(rows[2]['serial'],'0')
        self.assertEqual(m.observation('bag','complete',data['bag'])['rows'][0][2],'18446744073709551615')
        self.assertEqual(m.observation('identity_before','complete',data['identity_before'])['rows'][0][2],m.model.SERIAL)

    def test_schema_strictness_and_numeric_capacity(self):
        _,expected,data,_=fixtures()
        for mutate in (lambda r:r.pop(),lambda r:r.append(r[0]),lambda r:r[0].__setitem__(2,0),
            lambda r:r[0].__setitem__(0,999),lambda r:r[0].__setitem__(1,True),lambda r:r[2].__setitem__(3,0)):
            rows=copy.deepcopy(data['schema']);mutate(rows)
            with self.assertRaises(ValueError):m.model.schema(rows)
        metadata=m.model.schema(data['schema']);metadata['u_hero','gold']=('tinyint',1)
        with self.assertRaises(ValueError):m.model.validate_step('hero',data['hero'],metadata,expected)

    def test_each_failed_gate_stops_before_following_query(self):
        for index,(step,_) in enumerate(m.QUERY_PLAN):
            _,_,data,_=fixtures()
            if step=='schema':data[step].pop()
            else:data[step][0][0]=2
            result,stream,ok=self.inspect(data)
            with self.subTest(step=step):
                self.assertFalse(ok);self.assertEqual(result['queries_dispatched'],index+1)
                self.assertNotIn('CONTINUE '+str(index+1)+'\n',stream.sent)
                self.assertEqual(stream.sent.count('CONTINUE '+str(index)+'\n'),1)
                self.assertTrue(result['observation_provisional']);self.assertEqual(result['console_sessions_started'],1)
        _,_,data,_=fixtures();result,stream,ok=self.inspect(data,broken=True)
        self.assertFalse(ok);self.assertFalse(result['console_logged_out']);self.assertTrue(result['root_action_required'])
        self.assertFalse(result['inspection_complete']);self.assertEqual(result['queries_dispatched'],5)

    def test_input_drift_before_credentials_and_after_console_never_finalizes(self):
        args,expected,data,_=fixtures();result={}
        with patch.object(m,'source_fingerprints',return_value={}),patch.object(m,'verify_source_commit'), \
            patch.object(m,'read_inputs',return_value=expected),patch.object(m.safe,'persistent_epoch',side_effect=ValueError('drift')), \
            patch.object(m.prior,'load_credentials',side_effect=AssertionError('credentials')):
            with self.assertRaises(ValueError):m.inspect_save(result,args,{},expected)
        self.assertNotIn('queries_dispatched',result)
        stream=Stream(data);result=dict(inspection_complete=False,observation_provisional=True)
        with contextlib.ExitStack() as stack:
            for target,name,value in ((m,'verify_source_commit',None),(m,'read_inputs',expected),
                (m.safe,'persistent_epoch',{}),(m.prior,'load_credentials',{}),(m.shared,'ConsoleStream',stream)):
                stack.enter_context(patch.object(target,name,return_value=value))
            stack.enter_context(patch.object(m,'source_fingerprints',side_effect=[{}]*6+[{'drift':'yes'}]))
            with self.assertRaises(ValueError):m.inspect_save(result,args,{},expected)
        self.assertTrue(result['console_logged_out']);self.assertTrue(result['observation_provisional'])
        self.assertFalse(result['inspection_complete'])

    def test_strict_frame_and_fixed_whitelist(self):
        self.assertEqual(len(m.QUERY_PLAN),5)
        for _,sql in m.QUERY_PLAN:
            self.assertTrue(sql.startswith('SELECT '));self.assertEqual(sql.count(';'),1)
            self.assertNotRegex(sql,re.compile(r'\b(UPDATE|DELETE|INSERT|SET|CALL|OUTFILE|u_hench|u_store)\b',re.I))
        class ControlledFailure(Exception):pass
        ns=dict(re=re,ControlledFailure=ControlledFailure)
        exec('def parse(output):\n'+m.FRAME_BODY+'\n    return result_frame,rows',ns)
        self.assertEqual(ns['parse']('LRMM_ROWS_BEGIN\n7\tNULL\t0\nLRMM_QUERY_DONE:0')[1],[[7,None,0]])
        for text in ('password','1.5','True','123456789012345678901'):
            with self.assertRaises(ControlledFailure):ns['parse']('LRMM_ROWS_BEGIN\n'+text+'\nLRMM_QUERY_DONE:0')
        compile(m.REMOTE.replace('PAYLOAD','{}',1),'<offline remote>','exec')

    def test_preflight_has_no_credentials_registry_console_or_output(self):
        args,_,_,inputs=fixtures();sources=m.source_fingerprints()
        argv=['--preflight-only','--read-only','--exclusive-root-lease','--gateway-stopped']
        for key,value in vars(args).items():argv.extend(['--'+key.replace('_','-'),str(value)])
        argv.extend(['--source-digest',m.prior.source_digest(sources),'--output',str(ROOT/'var/t590-unittest/report.json')])
        with patch.object(m,'verify_source_commit'),patch.object(m.safe,'read_json',side_effect=lambda p,*a:(inputs[p],'fixture')), \
            patch.object(m.prior,'no_symlink',side_effect=lambda p:p), \
            patch.object(m.prior,'load_credentials',side_effect=AssertionError('credentials')), \
            patch.object(m.safe,'persistent_epoch',side_effect=AssertionError('registry')), \
            patch.object(m.shared,'ConsoleStream',side_effect=AssertionError('console')), \
            patch.object(m.shared,'ReportWriter',side_effect=AssertionError('output')),contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(m.main(argv),0)
        self.assertIn('preflight_passed',out.getvalue());self.assertFalse((ROOT/'var/t590-unittest').exists())


if __name__=='__main__':unittest.main()
