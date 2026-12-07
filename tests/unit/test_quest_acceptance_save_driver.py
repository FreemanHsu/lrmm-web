"""T572 pure tests: pinned T569 evidence, synthetic SQL and console envelopes.
No real console, credentials, registry, network or process discovery.
"""
import contextlib
import copy
import io
import json
from pathlib import Path
import re
import sys
import subprocess
import unittest
from types import SimpleNamespace
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
import check_quest_acceptance_save as m


def fixtures():
    data=dict(identity_before=[[23,2,int(m.SERIAL),1]],identity_after=[[23,2,int(m.SERIAL),1]],
        quest_log=[[1,1,1796740000,None,0]],hidden_switches=[[7,None,None],[1000,1,0]],quest_schema=[])
    kinds=dict(id_idx='int',hero_order='tinyint',quest_index='smallint',quest_state='tinyint',
               end_count='smallint',switch_number='smallint',success_count='smallint')
    for table,columns in m.COLUMNS.items():
        for ordinal,column in enumerate(columns,1):
            time=column.endswith('_time')
            data['quest_schema'].append([m.TAGS[table]*100+ordinal,ordinal,
                m.TYPES.index('datetime' if time else kinds[column])+1,int(not time),int(time or column=='success_count')])
    return data


def lease_args():
    args=SimpleNamespace(root_lease=Path('/not-read-root-lease'),root_lease_sha256='a'*64,
                         source_commit='b'*40,setup_doc=Path('/not-read-credentials'))
    lease=dict(owner='root',status='active',character=m.NAME,slot=2,serial=m.SERIAL,source_commit=args.source_commit,
        offline_epoch=168,offline_retry=1,offline_state_sha256=m.PINS[m.OFFLINE],live_report_sha256=m.PINS[m.REPORT],
        root_verification_sha256=m.PINS[m.PROOF],gateway_stopped=True,account_ref='configured test account (not emitted)',
        purpose='T572 selected task save',expected_end='normal console logout then root review')
    return args,lease


class Stream:
    def __init__(self,data,broken=False):
        self.sent=[];self.replies=[];self.broken=broken;self.closed=False
        for i,(step,_) in enumerate(m.QUERY_PLAN):
            self.replies.extend([dict(kind='ready',index=i),dict(kind='rows',index=i,frame='complete',rows=data[step])])
        self.replies.append(dict(kind='final',read_only=True,console_logged_out=True,completed=5,stopped=False,diagnostic=None))
    def send(self,value):
        self.sent.append(value)
        if value=='STOP\n':self.replies=[]  # Unknown cleanup, never a manufactured normal exit.
    def receive(self):
        if self.broken and len(self.replies)==1:raise ValueError('unknown exit')
        if not self.replies:raise ValueError('no further frame')
        return self.replies.pop(0)
    def finish(self):pass
    def close(self):self.closed=True


class DriverTests(unittest.TestCase):
    def run_inspection(self,data,broken=False):
        stream=Stream(data,broken);result=dict(inspection_complete=False,observation_provisional=True)
        args,_=lease_args();expected=dict(character=dict(name=m.NAME,slot=2,serial=m.SERIAL))
        with contextlib.ExitStack() as stack:
            for target,name,value in ((m,'source_fingerprints',{}),(m,'verify_source_commit',None),
                    (m,'read_inputs',expected),(m.safe,'persistent_epoch',{'epoch_high_water':168,'epoch_state':'ready','sha256':'c'*64}),
                    (m.prior,'load_credentials',{}),(m.shared,'ConsoleStream',stream)):
                stack.enter_context(patch.object(target,name,return_value=value))
            try:m.inspect_save(result,args,{},expected)
            except ValueError:return result,stream,False
        return result,stream,True

    def test_actual_evidence_and_root_lease_binding(self):
        args,lease=lease_args();original=m.safe.read_json
        def read(path,*params):
            return (lease,args.root_lease_sha256) if path==args.root_lease else original(path,*params)
        with patch.object(m.safe,'read_json',side_effect=read):
            expected=m.read_inputs(args)
            self.assertEqual(expected['public_quest'],{'1':1});self.assertEqual(expected['snapshot_epoch'],167)
            for key,value in [('offline_retry',0),('gateway_stopped',False),('serial',int(m.SERIAL)),
                              ('source_commit','c'*40),('root_verification_sha256','d'*64)]:
                old=lease[key];lease[key]=value
                with self.subTest(key=key),self.assertRaises(ValueError):m.read_inputs(args)
                lease[key]=old

    def test_null_missing_and_public_hidden_separation(self):
        data=fixtures();schema=m.validate_schema(data['quest_schema'])
        log=m.validate_log(data['quest_log'],schema);hidden=m.validate_switches(data['hidden_switches'],schema)
        self.assertIsNone(log['end_time']);self.assertEqual(log['end_count'],0)
        self.assertEqual(hidden['7'],dict(present=True,success_count=None,success_time=None))
        self.assertEqual(hidden['8'],dict(present=False,success_count=None,success_time=None))
        self.assertEqual(hidden['1000']['success_count'],1)
        self.assertFalse(m.validate_switches([],schema)['1000']['present'])
        result,stream,ok=self.run_inspection(data)
        self.assertTrue(ok);self.assertFalse(result['comparison']['hidden_delta_verified'])
        self.assertFalse(result['comparison']['old_action_ack_inferred'])
        self.assertEqual(result['console_sessions_started'],1);self.assertTrue(stream.closed)

    def test_exact_u64_serial_and_identity_refusals(self):
        data=fixtures();rows=data['identity_before']
        self.assertEqual(m.observation('identity_before','complete',rows)['rows'][0][2],m.SERIAL)
        rows[0][2]=2**64-1
        self.assertEqual(m.observation('identity_before','complete',rows)['rows'][0][2],'18446744073709551615')
        with self.assertRaises(ValueError):m.identity(rows)
        for value in (True,None,2.0,0,2**32):
            rows=copy.deepcopy(data['identity_after']);rows[0][0]=value
            with self.subTest(owner=value),self.assertRaises(ValueError):m.identity(rows)
        for rows in ([],data['identity_after']*2,[[23,1,int(m.SERIAL),1]],[[23,2,int(m.SERIAL),0]]):
            with self.assertRaises(ValueError):m.identity(rows)
        rows=[[23,2,2**64,1]]
        self.assertIsNone(m.observation('identity_before','complete',rows)['rows'])

    def test_metadata_duplicate_type_null_and_bounds(self):
        rows=fixtures()['quest_schema']
        for mutate in (lambda r:r.append(r[0]),lambda r:r.pop(),lambda r:r[1].__setitem__(0,101),
                       lambda r:r[0].__setitem__(2,0),lambda r:r[0].__setitem__(2,6),
                       lambda r:r[4].__setitem__(2,4),lambda r:r[0].__setitem__(1,None),
                       lambda r:r[1].__setitem__(1,1)):
            r=copy.deepcopy(rows);mutate(r)
            with self.assertRaises(ValueError):m.validate_schema(r)
        schema=m.validate_schema(rows)
        for bad in ([[1,1,0,0,None]],[[1,2,0,0,1]],[],[[1,1,0,0,0]]*2,[[1,True,0,0,0]]):
            with self.assertRaises(ValueError):m.validate_log(bad,schema)
        for bad in ([[7,0,0],[7,0,0]],[[9,0,0]],[[1000,65536,0]],[[7,True,0]],[[7,0,2**32]]):
            with self.assertRaises(ValueError):m.validate_switches(bad,schema)
        schema['u_hero_quest','success_count']['nullable']=False
        with self.assertRaises(ValueError):m.validate_switches([[7,None,0]],schema)

    def test_strict_remote_frame_null_is_not_arbitrary_text(self):
        class ControlledFailure(Exception):pass
        namespace=dict(re=re,ControlledFailure=ControlledFailure)
        exec('def parse(output):\n'+m.FRAME_BODY+'\n    return result_frame,rows',namespace)
        parse=namespace['parse']
        self.assertEqual(parse('LRMM_ROWS_BEGIN\n7\tNULL\t0\nLRMM_QUERY_DONE:0'),('complete',[[7,None,0]]))
        self.assertEqual(parse('LRMM_ROWS_BEGIN\n18446744073709551615\nLRMM_QUERY_DONE:0')[1],[[2**64-1]])
        for bad in ('null','garbage','1.0','True','123456789012345678901',''):
            with self.subTest(bad=bad),self.assertRaises(ControlledFailure):
                parse('LRMM_ROWS_BEGIN\n7\t'+bad+'\t0\nLRMM_QUERY_DONE:0')
        self.assertEqual(parse('7\tNULL\t0\nLRMM_QUERY_DONE:0')[0],'missing_begin')
        compile(m.REMOTE.replace('PAYLOAD','{}',1),'<offline remote>','exec')

    def test_unknown_exit_and_each_query_gate_never_redispatch(self):
        result,stream,ok=self.run_inspection(fixtures(),broken=True)
        self.assertFalse(ok);self.assertEqual(result['queries_dispatched'],5)
        self.assertTrue(result['observation_provisional']);self.assertFalse(result['inspection_complete'])
        self.assertFalse(result['console_logged_out']);self.assertTrue(result['root_action_required'])
        for step,index,mutate in (
            ('identity_before',0,lambda r:r[0].__setitem__(1,0)),
            ('quest_schema',1,lambda r:r.pop()),('quest_log',2,lambda r:r[0].__setitem__(1,2)),
            ('hidden_switches',3,lambda r:r.append([1000,0,0])),
            ('identity_after',4,lambda r:r[0].__setitem__(0,24))):
            data=fixtures();mutate(data[step]);result,stream,ok=self.run_inspection(data)
            with self.subTest(step=step):
                self.assertFalse(ok);self.assertEqual(result['queries_dispatched'],index+1)
                self.assertEqual(stream.sent.count('CONTINUE '+str(index)+'\n'),1)
                self.assertNotIn('CONTINUE '+str(index+1)+'\n',stream.sent)
                self.assertEqual(result['console_sessions_started'],1)

    def test_guards_fail_before_credentials_or_console(self):
        args,_=lease_args();result={}
        with patch.object(m,'source_fingerprints',return_value={}),patch.object(m,'verify_source_commit'), \
             patch.object(m,'read_inputs',return_value={}),patch.object(m.safe,'persistent_epoch',side_effect=ValueError('not ready')), \
             patch.object(m.prior,'load_credentials',side_effect=AssertionError('credentials')), \
             patch.object(m.shared,'ConsoleStream',side_effect=AssertionError('console')):
            with self.assertRaises(ValueError):m.inspect_save(result,args,{},{})
        self.assertNotIn('queries_dispatched',result)

    def test_fixed_whitelist_and_offline_modes(self):
        self.assertEqual(len(m.QUERY_PLAN),5)
        # Full unittest discovery has imported unrelated repository modules;
        # measure this tool's import closure in a clean, network-disabled process.
        code = """import sys,socket,json
from pathlib import Path
def denied(*a,**k):raise AssertionError('offline import only')
socket.socket.connect=denied;socket.socket.connect_ex=denied;socket.create_connection=denied
sys.path.insert(0,'tools')
import check_quest_acceptance_save as tool
root=Path.cwd().resolve()
loaded={str(Path(module.__file__).resolve().relative_to(root))
 for module in list(sys.modules.values()) if getattr(module,'__file__',None)
 and Path(module.__file__).resolve().is_relative_to(root)}
assert loaded <= set(tool.SOURCE_NAMES), loaded-set(tool.SOURCE_NAMES)
"""
        result=subprocess.run([sys.executable,'-B','-c',code],cwd=ROOT,capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual({p:m.source_fingerprints()[p] for p in m.PINS},m.PINS)
        for step,sql in m.QUERY_PLAN:
            self.assertTrue(sql.startswith('SELECT '));self.assertEqual(sql.count(';'),1)
            self.assertIn('LIMIT ',sql)
            for forbidden in ('u_item','u_hench','u_store','INSERT ','UPDATE ','DELETE '):self.assertNotIn(forbidden,sql)
        self.assertIn('LIMIT 13',m.QUERY_PLAN[1][1]);self.assertIn('LIMIT 4',m.QUERY_PLAN[3][1])
        args=['--preflight-only','--read-only','--exclusive-root-lease','--gateway-stopped',
              '--source-commit','b'*40,'--source-digest','c'*64,'--root-lease-sha256','a'*64,
              '--root-lease','/not-read-lease','--setup-doc','/not-read-credentials','--output',str(ROOT/'var/t572-test.json')]
        with patch.object(m.prior,'load_credentials',side_effect=AssertionError('credentials')), \
             patch.object(m.safe,'persistent_epoch',side_effect=AssertionError('registry')), \
             patch.object(m.shared,'ConsoleStream',side_effect=AssertionError('console')), \
             patch.object(m,'source_fingerprints',return_value={}),patch.object(m.prior,'source_digest',return_value='c'*64), \
             patch.object(m,'verify_source_commit'),patch.object(m,'read_inputs',return_value={}), \
             contextlib.redirect_stdout(io.StringIO()):
            self.assertIn('preflight-only',m.argument_parser().format_help())
            self.assertEqual(m.main(['--print-source-digest']),0)
            self.assertEqual(m.main(args),0)
            self.assertEqual(m.main(args+['--gateway-stopped']),1)
            self.assertEqual(m.main(args+['--execute-fixed-queries']),1)
            self.assertEqual(m.main(['--execute-fixed-queries']),1)


if __name__=='__main__':unittest.main()
