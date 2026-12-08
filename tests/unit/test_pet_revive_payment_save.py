"""T643 synthetic in-memory fixtures only; never an actual payment/save report."""
import contextlib
import copy
import io
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
import check_pet_revive_payment_save as m


def fixtures(tax=100):
    baseline_report=json.loads((ROOT/m.model.BASELINE).read_text())
    baseline=next(s['state'] for s in baseline_report['steps'] if s['step']=='before_normal_close')
    before=copy.deepcopy(baseline);before['epoch']=260;before['world']['map']='057'
    service=dict(service='pet_revive',npc=1,mode=0,tax_ratio_raw=tax,resource=28,request_id='synthetic-open',revision=1)
    before['pet_revive_service']['service']=service
    fee=(1024*tax+50)//100
    body=dict(epoch=260,request_id='synthetic-paid',pocket_slot=1,expected_source=copy.deepcopy(before['world']['pets']['1:1']),
        expected_service=service,expected_fee=fee,expected_gold=1719915)
    receipt=dict(kind='pet_revive',request_id=body['request_id'],pocket_slot=1,
        source_generation=body['expected_source']['generation'],epoch=260,npc=1,resource=28,tax_ratio_raw=tax,
        service_request_id=service['request_id'],service_revision=1,fee=fee,gold_before=1719915,status='confirmed')
    after=copy.deepcopy(before);after['world']['player']['gold']-=fee
    after['world']['pets']['1:1']=m.model.row_from_view(m.model.pet(body['expected_source'],'1:1').revived(),body['expected_source']['generation'])
    after['pet_revive_operation']=copy.deepcopy(receipt);after['pet_revive_operations']=[copy.deepcopy(receipt)]
    final=copy.deepcopy(after);final['epoch']=261
    final['pet_revive_operation']=dict(receipt,prior_session=True);final['pet_revive_operations']=[]
    for address,row in final['world']['pets'].items():
        raw=bytearray.fromhex(row['record_hex']);raw[96:100]=b'\x00'*4
        if address=='1:1':raw[30]=0;raw[81:85]=raw[85:89]
        final['world']['pets'][address]=m.model.row_from_view(m.model.PetView.from_packet(b'\x67'+raw),row['generation']+20)
    terminal=copy.deepcopy(baseline_report['terminal_state']);terminal['epoch']=262
    terminal['transport']['last_close']['epoch']=261
    report=dict(tool='T641',status='passed',actual_game_server=True,synthetic_events=False,root_action_required=False,
        errors=[],source_commit='a'*40,source_sha256={'synthetic-source.py':'b'*64},
        payment=dict(before=before,after=after,body=body,receipt=receipt),
        steps=[dict(step='before_normal_close',state=final)],terminal_state=terminal,
        close_identity=dict(attempt=261,public=261,zones=1,retry=final['retry']),
        requests=[dict(path='/api/pets/revive/one',body=copy.deepcopy(body))],
        events=[dict(type='gold',gold=1719915-fee,epoch=260,id=before['last_event_id']+1),
            dict(type='owner_pets',opcode=164,epoch=260,id=before['last_event_id']+2),
            dict(type='pet_revive_operation',operation=copy.deepcopy(receipt),epoch=260,id=before['last_event_id']+3)],
        recovery=dict(new_attempt=261,public_epoch=261,fresh66_six67_68_43=True,prior_receipt_unchanged=True,no_old_POST_replay=True),
        **{k:True for k in m.model.SUCCESS_FLAGS})
    report['source_digest']=m.prior.source_digest(report['source_sha256'])
    args=SimpleNamespace(source_commit='c'*40,live_source_commit='a'*40,offline_epoch=262,
        live_report=Path('/synthetic/report'),live_report_sha256='d'*64,
        offline_state=Path('/synthetic/offline'),offline_state_sha256='e'*64,
        root_verification=Path('/synthetic/proof'),root_verification_sha256='f'*64,
        root_lease=Path('/synthetic/lease'),root_lease_sha256='1'*64,setup_doc=Path('/never-read-credentials'))
    proof=dict(report_sha256=args.live_report_sha256,terminal_sha256=args.offline_state_sha256,
        source_commit=args.live_source_commit,source_digest=report['source_digest'],**{k:True for k in m.model.PROOF_FLAGS})
    lease=dict(owner='root',status='active',character=m.model.NAME,slot=2,serial=m.model.SERIAL,
        source_commit=args.source_commit,live_source_commit=args.live_source_commit,offline_epoch=262,
        offline_retry=terminal['retry'],offline_state_sha256=args.offline_state_sha256,
        live_report_sha256=args.live_report_sha256,root_verification_sha256=args.root_verification_sha256,
        gateway_stopped=True,account_ref='configured test account (not emitted)',purpose='T643 selected save',expected_end='normal logout')
    inputs={args.live_report:report,args.offline_state:terminal,args.root_verification:proof,args.root_lease:lease,
        ROOT/m.model.BASELINE:baseline_report}
    expected=m.model.snapshot(report,262,args.live_source_commit,baseline);expected['input_report_status']='passed'
    metadata=[]
    for table,cols in m.model.COLUMNS.items():
        for ordinal,col in enumerate(cols,1):
            dtype='char' if col=='name' else {8:'tinyint',16:'smallint',32:'int',64:'bigint'}[m.model.mapped._supported_bits(table,col)]
            metadata.append([m.model.TAGS[table]*100+ordinal,ordinal,m.model.model.TYPES.index(dtype)+1,int(col!='name'),0])
    data=dict(identity_before=[[1,2,int(m.model.SERIAL),0,1]],identity_after=[[1,2,int(m.model.SERIAL),0,1]],
        schema=metadata,hero=[[1,2,int(m.model.SERIAL),0,expected['gold']]],pets=[])
    for i,row in enumerate(expected['pets'].values()):
        values=dict(id_idx=1,hero_order=2,serial=2**63+i,**m.model.pet_values(row))
        data['pets'].append([int(values[c]) for c in m.model.PET_COLUMNS])
    data['pets'].sort(key=lambda r:r[4])
    return args,expected,data,inputs,baseline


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
        if self.broken and len(self.replies)==1:raise ValueError('synthetic unknown logout')
        if not self.replies:raise ValueError('stopped')
        return self.replies.pop(0)
    def close(self):self.closed=True
    def finish(self):pass


class Tests(unittest.TestCase):
    def inspect(self,data=None,broken=False,drift=False):
        args,expected,default,_,_=fixtures();data=default if data is None else data
        result=dict(inspection_complete=False,observation_provisional=True);stream=Stream(data,broken)
        with contextlib.ExitStack() as stack:
            for target,name,value in ((m,'verify_source_commit',None),(m.safe,'persistent_epoch',{'epoch_high_water':262}),
                (m.prior,'load_credentials',{}),(m.shared,'ConsoleStream',stream),(m,'read_inputs',expected)):
                stack.enter_context(patch.object(target,name,return_value=value))
            stack.enter_context(patch.object(m,'source_fingerprints',return_value={},side_effect=[{}]*6+[{'drift':True}] if drift else None))
            try:m.inspect_save(result,args,{},expected)
            except ValueError:return result,stream,False
        return result,stream,True

    def test_fixed_readonly_plan_order_and_namespace_isolation(self):
        self.assertEqual([s for s,_ in m.QUERY_PLAN],['identity_before','schema','hero','pets','identity_after'])
        self.assertEqual(len(m.QUERY_PLAN),5)
        for _,query in m.QUERY_PLAN:
            self.assertTrue(query.startswith('SELECT '));self.assertEqual(query.count(';'),1)
            self.assertNotRegex(query.lower(),r'\b(update|insert|delete|replace|u_item|u_questlog|u_hero_quest|account)\b')
            self.assertIn(' LIMIT ',query)
        self.assertIsNot(m.QUERY_PLAN,m.accepted_driver.QUERY_PLAN)
        self.assertEqual(len(m.accepted_driver.QUERY_PLAN),8)
        result,stream,ok=self.inspect();self.assertTrue(ok)
        self.assertEqual(result['queries_dispatched'],5);self.assertEqual(result['console_sessions_started'],1)
        self.assertEqual(stream.sent,['CONTINUE '+str(i)+'\n' for i in range(5) for _ in range(2)])
        self.assertTrue(stream.closed);self.assertFalse(result['observation_provisional'])
        self.assertEqual(result['comparison']['pets'][0]['serial'],str(2**63))
        self.assertIsInstance(result['comparison']['pets'][0]['exp'],str)
        for k in ('immediate_SQL_before_state_available','pet_serial_continuity_verified','permanent_wire_identity_verified',
            'atomic_multi_table_save_verified','crash_durability_verified','full_save_verified'):
            self.assertFalse(result['comparison'][k])

    def test_positive_actual_tax_and_exact_protected_assets(self):
        for tax in (1,99,100,255):
            args,expected,_,inputs,baseline=fixtures(tax)
            self.assertEqual(expected['gold'],1719915-(1024*tax+50)//100)
            self.assertEqual(m.model.snapshot(inputs[args.live_report],262,args.live_source_commit,baseline)['gold'],expected['gold'])
        args,_,_,inputs,baseline=fixtures();report=inputs[args.live_report]
        mutations=[lambda r:r.__setitem__('status','failed'),lambda r:r.__setitem__('source_commit','0'*40),
            lambda r:r['payment']['receipt'].__setitem__('status','unconfirmed'),
            lambda r:r['payment']['body'].__setitem__('expected_fee',0),lambda r:r['requests'].append(r['requests'][0]),
            lambda r:r['payment']['after']['world']['inventory']['pocket']['2'].__setitem__('count',8),
            lambda r:r['steps'][0]['state']['world']['player'].__setitem__('gold',1719915),
            lambda r:r['steps'][0]['state']['pet_revive_operation'].pop('prior_session'),
            lambda r:r['payment']['body']['expected_source'].__setitem__('generation',99),
            lambda r:r['payment']['after']['world']['pets']['1:2'].__setitem__('experience','23570'),
            lambda r:r['events'][0].__setitem__('id',r['events'][1]['id']+1),
            lambda r:r['events'][1].__setitem__('epoch',259),
            lambda r:r['recovery'].__setitem__('fresh66_six67_68_43',False),
            lambda r:r['steps'][0]['state']['pet_revive_operations'].append(r['payment']['receipt'])]
        for mutate in mutations:
            r=copy.deepcopy(report);mutate(r)
            with self.assertRaises((ValueError,KeyError)):m.model.snapshot(r,262,args.live_source_commit,baseline)

    def test_all_selected_fields_sql_cardinality_and_u64_precision(self):
        _,expected,data,_,_=fixtures();meta=m.model.schema(data['schema'])
        for slot in range(6):
            for col in range(len(m.model.PET_COLUMNS)):
                if col==2:continue # New SQL serial is observed, no preimage continuity claim.
                rows=copy.deepcopy(data['pets']);rows[slot][col]+=1
                with self.subTest(slot=slot,col=col),self.assertRaises(ValueError):m.model.validate_step('pets',rows,meta,expected)
        for rows in (data['pets'][:-1],data['pets']+[data['pets'][0]],list(reversed(data['pets']))):
            with self.assertRaises(ValueError):m.model.validate_step('pets',rows,meta,expected)
        for step,col,value in (('hero',4,1719915),('pets',2,True),('pets',10,None),('pets',10,float(2**63))):
            rows=copy.deepcopy(data[step]);rows[0][col]=value
            with self.assertRaises(ValueError):m.model.validate_step(step,rows,meta,expected)
        observed=m.model.observation('pets','complete',data['pets'])
        self.assertEqual(observed['rows'][0][2],str(2**63));self.assertIsInstance(observed['rows'][0][10],str)

    def test_schema_gate_unknown_logout_and_final_guard_never_retry(self):
        _,_,data,_,_=fixtures();data['schema'][0][2]=0
        result,stream,ok=self.inspect(data);self.assertFalse(ok)
        self.assertEqual(result['queries_dispatched'],2);self.assertIn('STOP\n',stream.sent)
        for broken,drift in ((True,False),(False,True)):
            result,stream,ok=self.inspect(broken=broken,drift=drift);self.assertFalse(ok)
            self.assertTrue(result['observation_provisional']);self.assertFalse(result['inspection_complete'])
            self.assertEqual(result['console_sessions_started'],1);self.assertLessEqual(result['queries_dispatched'],5)

    def test_root_proof_and_lease_binding(self):
        args,expected,_,inputs,_=fixtures()
        with patch.object(m.safe,'read_json',side_effect=lambda p,*a:(inputs[p],'synthetic')):
            self.assertEqual(m.read_inputs(args),expected)
        for path,key in [(args.root_verification,k) for k in (*m.model.PROOF_FLAGS,'source_digest','report_sha256')]+[
            (args.root_lease,'gateway_stopped'),(args.root_lease,'live_source_commit')]:
            changed=copy.deepcopy(inputs);changed[path][key]=False
            with patch.object(m.safe,'read_json',side_effect=lambda p,*a:(changed[p],'synthetic')):
                with self.assertRaises(ValueError):m.read_inputs(args)

    def test_valid_offline_preflight_binds_inputs_without_registry_or_setup_contents(self):
        args,_,_,inputs,_=fixtures()
        argv=['--preflight-only','--read-only','--exclusive-root-lease','--gateway-stopped',
            '--source-digest',m.prior.source_digest({}),'--output',str(ROOT/'var/t643-synthetic/report.json')]
        for key,value in vars(args).items():argv.extend(['--'+key.replace('_','-'),str(value)])
        with contextlib.ExitStack() as stack:
            credentials=stack.enter_context(patch.object(m.prior,'load_credentials',side_effect=AssertionError('credentials')))
            registry=stack.enter_context(patch.object(m.safe,'persistent_epoch',side_effect=AssertionError('registry')))
            network=stack.enter_context(patch.object(m.shared,'ConsoleStream',side_effect=AssertionError('network')))
            writer=stack.enter_context(patch.object(m.shared,'ReportWriter',side_effect=AssertionError('write')))
            stack.enter_context(patch.object(m,'source_fingerprints',return_value={}))
            stack.enter_context(patch.object(m,'verify_source_commit',return_value=None))
            stack.enter_context(patch.object(m.prior,'no_symlink',side_effect=lambda p:p))
            stack.enter_context(patch.object(m.prior,'validate_output',return_value=ROOT/'var/t643-synthetic/report.json'))
            stack.enter_context(patch.object(m.safe,'read_json',side_effect=lambda p,*a:(inputs[p],'synthetic')))
            output=stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
            self.assertEqual(m.main(argv),0)
            self.assertEqual(json.loads(output.getvalue())['status'],'preflight_passed')
        for mock in (credentials,registry,network,writer):mock.assert_not_called()

    def test_import_help_digest_preflight_do_not_load_credentials_or_registry(self):
        with patch.object(m.prior,'load_credentials',side_effect=AssertionError('credentials')) as credentials, \
             patch.object(m.safe,'persistent_epoch',side_effect=AssertionError('registry')) as registry, \
             patch.object(m.shared,'ConsoleStream',side_effect=AssertionError('network')) as network, \
             contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(m.main(['--print-source-digest']),0)
            self.assertEqual(m.main(['--preflight-only']),1)
            with self.assertRaises(SystemExit) as exit_code:m.argument_parser().parse_args(['--help'])
            self.assertEqual(exit_code.exception.code,0)
        credentials.assert_not_called();registry.assert_not_called();network.assert_not_called()


if __name__=='__main__':unittest.main()
