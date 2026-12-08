"""T671 offline tests. All new T670/SQL rows below are SYNTHETIC, not observations."""
import contextlib
import copy
import io
import importlib.util
import json
from pathlib import Path
import socket
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tests/browser'))
spec=importlib.util.spec_from_file_location("t671_save_driver",ROOT/"tests/browser/test_synthesis_result_save.py")
m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)


def fixture(raw_path):
    baseline=m.baseline()
    states=[]
    for epoch in (310,311):
        s=copy.deepcopy(baseline);s['epoch']=epoch;s['retry']=epoch-310
        s['pet_synthesis_operation']=None
        for k in ('service','pending','result','candidate'):s['pet_synthesis_service'][k]=None
        s['pet_synthesis_service']['uncertain']=False
        states.append(s)
    terminal=json.loads((ROOT/m.CLOSE).read_text())['final_state'];terminal['epoch']=312
    terminal['pet_synthesis_operation']=None;terminal['transport']['last_close']['epoch']=311
    historical=m.live.raw_rows((ROOT/m.RAW).read_bytes())
    raw=[dict(r,epoch=s['epoch']) for s in states for r in historical if r['epoch']==308]
    data=(''.join(json.dumps(r)+'\n' for r in raw)).encode();raw_path.write_bytes(data)
    report=dict(tool='T670',status='passed',actual_game_server=True,synthetic_events=False,
        root_action_required=False,errors=[],source_commit='a'*40,source_sha256={'synthetic-source.py':'b'*64},
        steps=[dict(step='entry_'+str(s['epoch']),state=s) for s in states]+[dict(step='before_normal_close',state=states[-1])],
        entries=[dict(epoch=s['epoch'],raw=m.live.entry_raw(s,raw)) for s in states],
        terminal_state=terminal,close_identity=dict(attempt=311,public=311,zones=1,retry=1),
        requests=[dict(path='/api/login',body={}),dict(path='/api/characters/select',body=dict(slot=2,name=m.model.NAME)),
            dict(path='/api/resync',body={'epoch':310}),dict(path='/api/logout',body={})],
        recovery={k:True for k in ('no_old_POST_replay','full_assets_verified','actual44_verified','new_receipt_absent',
            'old307_conflict_not_upgraded','old_service_and_selection_isolated')},raw_sha256=m.sha(data),
        **{k:True for k in m.model.SUCCESS_FLAGS})
    report['source_digest']=m.prior.source_digest(report['source_sha256'])
    args=SimpleNamespace(source_commit='c'*40,live_source_commit='a'*40,offline_epoch=312,
        live_report=raw_path.with_name('report.json'),live_report_sha256='d'*64,
        offline_state=Path('/synthetic/offline'),offline_state_sha256='e'*64,
        root_verification=Path('/synthetic/proof'),root_verification_sha256='f'*64,
        root_lease=Path('/synthetic/lease'),root_lease_sha256='1'*64,setup_doc=Path('/never-read-credentials'))
    proof=dict(status='verified_synthesis_result_display_and_recovery',report_sha256=args.live_report_sha256,
        source_commit=args.live_source_commit,raw_sha256=report['raw_sha256'],**{k:True for k in m.model.PROOF_FLAGS})
    lease=dict(owner='root',status='active',character=m.model.NAME,slot=2,serial=m.model.SERIAL,
        source_commit=args.source_commit,live_source_commit=args.live_source_commit,offline_epoch=312,offline_retry=1,
        offline_state_sha256=args.offline_state_sha256,live_report_sha256=args.live_report_sha256,
        root_verification_sha256=args.root_verification_sha256,gateway_stopped=True,
        account_ref='configured test account (not emitted)',purpose='T671 synthetic test',expected_end='normal logout')
    inputs={args.live_report:report,args.offline_state:terminal,args.root_verification:proof,args.root_lease:lease}
    expected=m.model.snapshot(report,312,args.live_source_commit,baseline)
    expected.update(input_report_status='passed',raw_sha256=report['raw_sha256'])
    sql={}
    sql['identity_before']=sql['identity_after']=[[1,2,int(m.model.SERIAL),0,1]]
    sql['schema']=[]
    for table,cols in m.model.COLUMNS.items():
        for i,col in enumerate(cols,1):
            bits=m.model.mapped._supported_bits(table,col)
            kind=9 if col=='name' else {8:1,16:2,32:4,64:5}[bits]
            sql['schema'].append([m.model.TAGS[table]*100+i,i,kind,0 if col=='name' else 1,0])
    sql['hero']=[[1,2,int(m.model.SERIAL),0,2825212]]
    sql['bag']=[[1,2,0,p['item'],0,p['slot'],p['count'],p['option'],p['option_level'],p['duration'],p['synergy'],p['synergy_level']]
        for p in expected['inventory']]
    sql['pets']=[]
    for i,slot in enumerate(m.model.PET_SLOTS):
        p=expected['pets']['1:'+str(slot)]
        row=dict(m.model.pet_values(p),id_idx=1,hero_order=2,serial=2**63+i)
        sql['pets'].append([int(row[c]) for c in m.model.PET_COLUMNS])
    return args,inputs,expected,sql


class Stream:
    def __init__(self,data,broken=False):
        self.sent=[];self.replies=[];self.closed=False;self.broken=broken
        for i,(step,_) in enumerate(m.QUERY_PLAN):
            self.replies.extend([dict(kind='ready',index=i),dict(kind='rows',index=i,frame='complete',rows=data[step])])
        self.replies.append(dict(kind='final',read_only=True,console_logged_out=True,completed=6,stopped=False,diagnostic=None))
    def send(self,value):
        self.sent.append(value)
        if value=='STOP\n':self.replies=[]
    def receive(self):
        if self.broken and len(self.replies)==1:raise ValueError('SYNTHETIC unknown logout')
        if not self.replies:raise ValueError('stopped')
        return self.replies.pop(0)
    def close(self):self.closed=True
    def finish(self):pass


class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.args,self.inputs,self.expected,self.sql=fixture(Path(self.tmp.name).resolve()/'transition-packets.ndjson')
        self.network=patch.object(socket.socket,'connect',side_effect=AssertionError('offline tests prohibit network'))
        self.network.start();self.addCleanup(self.network.stop)
        self.read_json=m.safe.read_json
    def read(self,p,*a):
        return (self.inputs[p],'synthetic') if p in self.inputs else self.read_json(p,*a)
    def inspect(self,sql=None,broken=False,drift=False):
        stream=Stream(self.sql if sql is None else sql,broken);result=dict(inspection_complete=False,observation_provisional=True)
        with contextlib.ExitStack() as stack:
            for target,name,value in ((m,'verify_source_commit',None),(m.safe,'persistent_epoch',{'epoch_high_water':312}),
                (m.prior,'load_credentials',{}),(m.shared,'ConsoleStream',stream),(m,'read_inputs',self.expected)):
                stack.enter_context(patch.object(target,name,return_value=value))
            stack.enter_context(patch.object(m,'source_fingerprints',return_value={},side_effect=[{}]*7+[{'drift':True}] if drift else None))
            try:m.inspect_save(result,self.args,{},self.expected)
            except ValueError:return result,stream,False
        return result,stream,True

    def test_actual308_reference_and_fixed_selected_readonly_plan(self):
        b=m.baseline();self.assertEqual(b['pet_synthesis_operation']['status'],'conflict')
        self.assertEqual(b['world']['pets']['1:0']['equipment_slots'],1)
        self.assertEqual([s for s,_ in m.QUERY_PLAN],['identity_before','schema','hero','bag','pets','identity_after'])
        for step,q in m.QUERY_PLAN:
            self.assertTrue(q.startswith('SELECT '));self.assertEqual(q.count(';'),1);self.assertIn(' LIMIT ',q)
            self.assertNotRegex(q.lower(),r'\b(update|insert|delete|replace|account|u_store)\b')
            if step!='schema':self.assertIn('WHERE id_idx=1 AND hero_order=2',q)
        self.assertIn('LIMIT 13',dict(m.QUERY_PLAN)['bag']);self.assertIn('LIMIT 7',dict(m.QUERY_PLAN)['pets'])
        self.assertEqual(len(m.driver.QUERY_PLAN),5) # No mutation of original driver globals.
        self.assertIs(m.inspect_save.__code__,m.driver.inspect_save.__code__)

    def test_each_selected_value_and_cardinality_fail_closed(self):
        meta=m.model.schema(self.sql['schema'])
        for step in ('hero','bag','pets'):
            for row in range(len(self.sql[step])):
                for col in range(len(self.sql[step][row])):
                    if col==2 and step!='hero':continue # Unpinned newly observed serials.
                    data=copy.deepcopy(self.sql[step]);data[row][col]+=1
                    with self.subTest(step=step,row=row,col=col),self.assertRaises(ValueError):
                        m.model.validate_step(step,data,meta,self.expected)
        for step in ('bag','pets'):
            for rows in (self.sql[step][:-1],self.sql[step]+[self.sql[step][0]]):
                with self.assertRaises(ValueError):m.model.validate_step(step,rows,meta,self.expected)
        for invalid in (None,True,1.0,str(2**63),2**64):
            rows=copy.deepcopy(self.sql['pets']);rows[0][2]=invalid
            with self.assertRaises(ValueError):m.model.validate_step('pets',rows,meta,self.expected)
        rows=copy.deepcopy(self.sql['pets']);rows[1][2]=rows[0][2]
        with self.assertRaises(ValueError):m.model.validate_step('pets',rows,meta,self.expected)

    def test_transport_success_preserves_precision_and_explicit_unknowns(self):
        result,stream,ok=self.inspect();self.assertTrue(ok)
        self.assertEqual(result['queries_dispatched'],6);self.assertEqual(result['console_sessions_started'],1)
        self.assertEqual(stream.sent,['CONTINUE '+str(i)+'\n' for i in range(6) for _ in range(2)])
        self.assertTrue(stream.closed);self.assertFalse(result['observation_provisional'])
        c=result['comparison'];self.assertEqual(c['pets'][0]['serial'],str(2**63));self.assertEqual(c['pets'][0]['exp'],'23569')
        self.assertEqual(c['pets'][0]['item_slot_total'],1);self.assertTrue(c['inventory_sql_verified'])
        for key in ('techniques_sql_verified','owner_cumulative_XP_compared','full_save_verified',
            'permanent_wire_identity_verified','pet_serial_continuity_verified','atomic_multi_table_save_verified','crash_durability_verified'):
            self.assertFalse(c[key])
        self.assertEqual(c['historical_receipt_status'],'conflict_prior_session_preserved')

    def test_metadata_failure_stops_before_asset_reads_no_retry_on_unknown_or_drift(self):
        sql=copy.deepcopy(self.sql);sql['schema'][0][2]=0
        result,stream,ok=self.inspect(sql);self.assertFalse(ok)
        self.assertEqual(result['queries_dispatched'],2);self.assertIn('STOP\n',stream.sent)
        for broken,drift in ((True,False),(False,True)):
            result,stream,ok=self.inspect(broken=broken,drift=drift);self.assertFalse(ok)
            self.assertTrue(result['observation_provisional']);self.assertFalse(result['inspection_complete'])
            self.assertEqual(result['console_sessions_started'],1);self.assertEqual(result['queries_dispatched'],6)

    def test_actual_report_raw_proof_and_lease_binding(self):
        with patch.object(m.safe,'read_json',side_effect=self.read):self.assertEqual(m.read_inputs(self.args),self.expected)
        original=copy.deepcopy(self.inputs)
        for path,key in [(self.args.root_verification,k) for k in (*m.model.PROOF_FLAGS,'source_commit','report_sha256','raw_sha256')]+[
            (self.args.root_lease,'gateway_stopped'),(self.args.root_lease,'live_source_commit')]:
            self.inputs=copy.deepcopy(original);self.inputs[path][key]=False
            with self.subTest(key=key),patch.object(m.safe,'read_json',side_effect=self.read),self.assertRaises(ValueError):m.read_inputs(self.args)
        self.inputs=original
        raw=self.args.live_report.with_name('transition-packets.ndjson');raw.write_bytes(raw.read_bytes()+b'\n')
        with patch.object(m.safe,'read_json',side_effect=self.read),self.assertRaises(ValueError):m.read_inputs(self.args)

    def test_complete_assets_and_old_receipt_cannot_be_upgraded(self):
        original=copy.deepcopy(self.inputs[self.args.live_report]);base=m.baseline()
        changes=[lambda r:r.__setitem__('status','failed'),lambda r:r.__setitem__('synthetic_events',True),
            lambda r:r['requests'].append(dict(path='/api/pets/synthesis/execute',body={})),
            lambda r:r['steps'][-1]['state']['world']['inventory']['pocket']['2'].__setitem__('count',9),
            lambda r:r['steps'][-1]['state']['world']['player'].__setitem__('gold',2827812),
            lambda r:r['steps'][-1]['state']['world']['synthesis_techniques'].__setitem__(1,0),
            lambda r:r['steps'][-1]['state']['world']['pets']['1:0'].__setitem__('equipment_slots',0),
            lambda r:r['steps'][-1]['state'].__setitem__('pet_synthesis_operation',{'status':'confirmed'}),
            lambda r:r['recovery'].__setitem__('old307_conflict_not_upgraded',False)]
        for change in changes:
            r=copy.deepcopy(original);change(r)
            with self.assertRaises(ValueError):m.model.snapshot(r,312,self.args.live_source_commit,base)
        # Self-consistent changed wire fields must also fail the full baseline comparison.
        r=copy.deepcopy(original);s=r['steps'][-1]['state'];old=s['world']['pets']['1:0'];raw=bytearray.fromhex(old['record_hex'])
        raw[31]+=1
        s['world']['pets']['1:0']=m.model.saved.row_from_view(m.model.saved.PetView.from_packet(b'\x67'+raw),old['generation'])
        with self.assertRaises(ValueError):m.model.snapshot(r,312,self.args.live_source_commit,base)

    def test_missing_entry_and_economic_raw_cannot_hide_in_valid_proof(self):
        original=copy.deepcopy(self.inputs)
        r=self.inputs[self.args.live_report];r['steps']=[x for x in r['steps'] if x['step']!='entry_310']
        with patch.object(m.safe,'read_json',side_effect=self.read),self.assertRaises(ValueError):m.read_inputs(self.args)
        self.inputs=original;raw=self.args.live_report.with_name('transition-packets.ndjson')
        data=raw.read_bytes()+json.dumps(dict(epoch=311,received_ms=1,data='befc1b2b00')).encode()+b'\n';raw.write_bytes(data)
        self.inputs[self.args.live_report]['raw_sha256']=self.inputs[self.args.root_verification]['raw_sha256']=m.sha(data)
        with patch.object(m.safe,'read_json',side_effect=self.read),self.assertRaises(ValueError):m.read_inputs(self.args)

    def test_preflight_never_reads_credentials_registry_or_network(self):
        argv=['--preflight-only','--read-only','--exclusive-root-lease','--gateway-stopped',
            '--source-digest',m.prior.source_digest({}),'--output',str(ROOT/'var/t671-synthetic/report.json')]
        for k,v in vars(self.args).items():argv.extend(['--'+k.replace('_','-'),str(v)])
        with contextlib.ExitStack() as stack:
            for target,name in ((m.prior,'load_credentials'),(m.safe,'persistent_epoch'),(m.shared,'ConsoleStream'),(m.shared,'ReportWriter')):
                stack.enter_context(patch.object(target,name,side_effect=AssertionError(name)))
            stack.enter_context(patch.object(m,'source_fingerprints',return_value={}))
            stack.enter_context(patch.object(m,'verify_source_commit',return_value=None))
            stack.enter_context(patch.object(m.prior,'no_symlink',side_effect=lambda p:p))
            stack.enter_context(patch.object(m.prior,'validate_output',return_value=ROOT/'var/t671-synthetic/report.json'))
            stack.enter_context(patch.object(m.safe,'read_json',side_effect=self.read))
            out=stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
            self.assertEqual(m.main(argv),0);self.assertEqual(json.loads(out.getvalue())['status'],'preflight_passed')


if __name__=='__main__':unittest.main()
