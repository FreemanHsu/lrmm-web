"""T475 offline-only SQL, framing, comparison and dispatch boundary tests."""
import _paths
import copy
import io
import ast
import socket
import tempfile
from pathlib import Path
import json
import re
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import check_storage_save as d
import storage_save_model as m

U64 = 2**64 - 1
CREDS = {k: 'synthetic_' + k for k in ('system_user', 'system_password', 'db_user', 'db_password')}


def metadata(tables):
    result = []
    for t in tables:
        for i, c in enumerate(m.COLUMNS[t], 1):
            dtype = 'bigint' if c == 'serial' else 'datetime' if c in ('last_store_time', 'last_check_time') else 'varchar' if c == 'name' else 'int'
            result.append([m.TABLE_TAGS[t]*100+i, i, m.TYPES.index(dtype)+1,
                           int(dtype not in ('datetime', 'varchar')), 1])
    return result


def data():
    identity = [[4750, 1, 1, 0, 1, U64, 2, 0]]
    counts = [[4751, 1], [4752, 0], [4753, 1]]
    return dict(tables=[[i, 1] for i in m.TABLE_TAGS.values()],
        storage_schema=metadata(('u_store', 'u_store_item')),
        role_schema=metadata(('u_hero', 'u_item')),
        identity_before=copy.deepcopy(identity), identity_after=copy.deepcopy(identity),
        counts_before=copy.deepcopy(counts), counts_after=copy.deepcopy(counts),
        store=[[4200000000, 3, 1, -1]], items=[], hero=[[U64, 2, 0, 9000]],
        bag=[[U64-1, 5904, 0, 3, 1, 0, 0, 0, 0, 0]])


def offline():
    expected = d.transport.expected_offline(104, 103)
    return dict(expected, world=None, transport=dict(expected['transport'],
                zone_connections=0, handoffs=[], manager_login_result=None, zone_port=None))


def envelope(rows, **changes):
    return dict(read_only=True, console_logged_out=True, npc_columns=[],
                tabular_rows=rows, result_frame='complete', **changes)


class ModelTests(unittest.TestCase):
    def test_fixed_sql_shared_account_read_only_and_limits(self):
        self.assertEqual(len(m.QUERY_PLAN), 11)
        self.assertEqual(len(set(n for n, _ in m.QUERY_PLAN)), 11)
        for sql in m.QUERIES:
            self.assertTrue(sql.startswith('SELECT '))
            self.assertEqual(sql.count(';'), 1)
            self.assertTrue(sql.endswith(';'))
            self.assertNotRegex(sql, r'\b(INSERT|UPDATE|DELETE|REPLACE|INTO|SLEEP|BENCHMARK)\b')
        for sql in (m.STORE_QUERY, m.ITEM_QUERY):
            self.assertIn('id_idx=(SELECT id_idx FROM gamedata.u_hero', sql)
            self.assertNotIn('id_idx=serial', sql)
            self.assertNotIn('hero_order', sql.split('WHERE id_idx=')[0])
        self.assertTrue(m.STORE_QUERY.endswith('LIMIT 2;'))
        self.assertTrue(m.ITEM_QUERY.endswith('LIMIT 61;'))
        self.assertTrue(m.metadata_query(('u_store', 'u_store_item')).endswith('LIMIT 16;'))
        self.assertTrue(m.BAG_QUERY.endswith('LIMIT 3;'))
        self.assertIn('(item_idx=5904 OR (socket_type=0 AND socket_num=3))', m.BAG_QUERY)
        self.assertNotIn('MIN(id_idx)', m.IDENTITY_QUERY)

    def test_metadata_complete_order_independent_no_guessed_time_schema(self):
        for tables in (('u_store', 'u_store_item'), ('u_hero', 'u_item')):
            good = metadata(tables)
            self.assertEqual(m.validate_metadata(good, tables), m.validate_metadata(good[::-1], tables))
            for bad in (good[:-1], good+[good[0]], [good[0]]+good[:-1]):
                with self.assertRaises(ValueError): m.validate_metadata(bad, tables)
            for index in range(len(good)):
                for col, value in ((0, 9999), (1, 0), (2, 0), (3, 2), (4, None)):
                    bad = copy.deepcopy(good); bad[index][col] = value
                    with self.assertRaises(ValueError): m.validate_metadata(bad, tables)
        good = metadata(('u_store', 'u_store_item'))
        for tag, kind, unsigned in ((104, 4, 1), (202, 5, 0)):
            bad = copy.deepcopy(good)
            row = next(r for r in bad if r[0] == tag); row[2:4] = [kind, unsigned]
            with self.assertRaises(ValueError): m.validate_metadata(bad, ('u_store', 'u_store_item'))

    def test_empty_match_u64_and_null_are_preserved(self):
        r = m.compare(data())
        self.assertEqual(r['state'], 'compared_fields_match')
        self.assertEqual(r['character']['serial'], str(U64))
        self.assertEqual(r['selected_inventory'][0]['serial'], str(U64-1))
        self.assertEqual(r['store']['last_store_time'], dict(is_null=True, unix_seconds=None))
        self.assertFalse(r['pet_storage_sql_verified'])
        self.assertNotIn('id_idx', json.dumps(r))
        for value in (0, 2**32-1):
            a = data(); a['store'][0][2:] = [0, value]
            self.assertEqual(m.compare(a)['store']['last_store_time']['unix_seconds'], value)
        for pair in ((1, 0), (0, -1), (None, -1), (0, 2**32)):
            a = data(); a['store'][0][2:] = pair
            with self.assertRaises(ValueError): m.compare(a)

    def test_numeric_fields_reject_null_bool_overflow_and_truncation(self):
        for field in ('store', 'hero', 'bag', 'identity_before', 'counts_before'):
            for row_index, row in enumerate(data()[field]):
                for index in range(len(row)):
                    for bad in (None, True, '1', 2**64):
                        a = data(); a[field][row_index][index] = bad
                        with self.subTest(field=field, row=row_index, index=index, bad=bad), self.assertRaises(ValueError):
                            m.compare(a)
            a = data(); a[field][0].pop()
            with self.assertRaises(ValueError): m.compare(a)

    def test_nonempty_actual_rows_are_mismatch_not_guessed_wire_match(self):
        a = data()
        a['items'] = [[9, 5905, 10, 1, 0, 0, 0, 1, -1, 0, 0],
                      [11, 5904, 2, 1, 0, 0, 0, 0, 100, 0, 0]]
        for k in ('counts_before', 'counts_after'): a[k][1][1] = 2
        r = m.compare(a)
        self.assertEqual([i['slot'] for i in r['items']], [2, 10])
        self.assertEqual(r['state'], 'mismatch')
        self.assertFalse(r['empty_item_warehouse_observed'])
        self.assertFalse(r['nonempty_item_details_compared'])
        for index in (0, 2):
            bad = copy.deepcopy(a); bad['items'][1][index] = bad['items'][0][index]
            with self.assertRaises(ValueError): m.compare(bad)
        bad = copy.deepcopy(a); bad['items'][0][0] = U64-1
        with self.assertRaises(ValueError): m.compare(bad)

    def test_overflow_and_identity_drift_never_silently_truncated(self):
        for field in ('store', 'hero', 'bag'):
            a = data(); a[field] *= 3
            with self.assertRaises(ValueError): m.compare(a)
        a = data(); a['items'] = [[i+1,5904,i,1,0,0,0,1,-1,0,0] for i in range(61)]
        for k in ('counts_before', 'counts_after'): a[k][1][1] = 61
        with self.assertRaises(ValueError): m.compare(a)
        for field, row, index in (('identity_after',0,5), ('identity_before',0,1), ('counts_after',1,1)):
            a = data(); a[field][row][index] -= 1
            with self.assertRaises(ValueError): m.compare(a)

    def test_expected_economic_differences_return_mismatch(self):
        for field, index, value in (('store',0,4199999999), ('store',1,2), ('hero',3,8999), ('bag',4,2)):
            a = data(); a[field][0][index] = value
            self.assertEqual(m.compare(a)['state'], 'mismatch')
        a = data(); a['bag'].append([50,5904,0,4,1,0,0,0,0,0])
        for k in ('counts_before','counts_after'): a[k][2][1] = 2
        self.assertFalse(m.compare(a)['checks']['selected_bag_5904'])

    def test_pinned_failed_report_reused_without_changing_overall_outcome(self):
        r = d.read_baseline()
        self.assertEqual((r['source_status'],r['source_failed_stage']), ('failed','refresh'))
        self.assertTrue(r['roundtrip_confirmed'])
        original = json.loads((d.ROOT/d.REPORT).read_text())
        for key, value in (('status','passed'), ('failed_stage','submit'), ('ended_offline',False)):
            bad = copy.deepcopy(original); bad[key] = value
            with self.assertRaises(ValueError): m.baseline(bad)


def diagnostic(*, logged_out=False, stage='logout', code='console_timeout'):
    return dict(stage=stage,code=code,console_logged_in=True,console_logged_out=logged_out,
        console_echo_disabled=True,console_echo_restored=True,received_bytes=1000,
        last_prompt='login' if logged_out else 'other',query_done=True,query_command_sent=True,
        query_exit_code=0,sql_error_code=None)


class DriverTests(unittest.TestCase):
    def invoke(self, *, values=None, final_error=False, state=None, drift=False):
        result=dict(console_logged_out=True,queries_dispatched=0,inspection_complete=False)
        args=SimpleNamespace(source_commit='a'*40,setup_doc='unused')
        source={'synthetic':'b'*64}; values=copy.deepcopy(data() if values is None else values)
        messages=[]
        for i,(step,_) in enumerate(m.QUERY_PLAN):
            messages.extend([dict(kind='ready',index=i),dict(kind='rows',index=i,frame='complete',rows=values[step])])
        final=dict(kind='final',read_only=True,console_logged_out=not final_error,
                   completed=11,stopped=False,diagnostic=diagnostic() if final_error else None)
        messages.append(final);sent=[];checkpoints=[]
        class Stream:
            stopped=False
            def __init__(self,credentials):self.credentials=credentials
            def send(self,value):
                sent.append(value)
                if value=='STOP\n':self.stopped=True
            def receive(self):
                if self.stopped:
                    return dict(kind='final',read_only=True,console_logged_out=True,completed=len(result.get('step_observations',{})),
                                stopped=True,diagnostic=diagnostic(logged_out=True,code='internal'))
                return messages.pop(0)
            def finish(self):pass
            def close(self):pass
        with patch.object(d,'source_fingerprints',return_value={} if drift else source), \
             patch.object(d,'verify_source_commit'), \
             patch.object(d.subprocess,'run',return_value=SimpleNamespace(returncode=0,stdout=('a'*40+'\n').encode())), \
             patch.object(d.prior,'load_credentials',return_value=dict(CREDS)) as creds, \
             patch.object(d,'offline_state',side_effect=state or (lambda:offline())), \
             patch.object(d,'ConsoleStream',side_effect=Stream) as stream:
            error=None
            try:d.inspect_save(result,args,source,d.transport.expected_offline(104,103),lambda:checkpoints.append(copy.deepcopy(result)))
            except Exception as exc:error=exc
        return result,sent,creds.call_count,stream.call_count,checkpoints,error

    def test_complete_single_session_gates_and_persists_every_step(self):
        r,sent,creds,sessions,saved,error=self.invoke()
        self.assertIsNone(error)
        self.assertEqual((creds,sessions),(1,1))
        self.assertEqual(sent,[f'CONTINUE {i}\n' for i in range(11) for _ in range(2)])
        self.assertEqual(len(r['offline_samples']),24)
        self.assertEqual(list(r['step_observations']),[step for step,_ in m.QUERY_PLAN])
        self.assertTrue(r['inspection_complete']);self.assertTrue(r['selected_fields_match'])
        self.assertFalse(r['comparison_provisional_until_normal_logout'])
        self.assertEqual(r['step_observations']['hero']['rows'][0][0],str(U64))
        self.assertTrue(any('comparison' in v and not v['console_logged_out'] for v in saved))

    def test_logout_timeout_preserves_all_rows_and_provisional_comparison(self):
        r,sent,_,sessions,saved,error=self.invoke(final_error=True)
        self.assertIsInstance(error,ValueError)
        self.assertEqual(sessions,1);self.assertEqual(len(sent),22)
        self.assertEqual(len(r['step_observations']),11)
        self.assertEqual(r['comparison']['state'],'compared_fields_match')
        self.assertTrue(r['comparison_provisional_until_normal_logout'])
        self.assertFalse(r['console_logged_out']);self.assertFalse(r['inspection_complete'])
        self.assertTrue(r['root_action_required'])
        self.assertEqual(r['console_diagnostic']['stage'],'logout')
        self.assertTrue(any('identity_after' in v.get('step_observations',{}) for v in saved))

    def test_unknown_schema_stops_before_identity_or_account_selects_and_logs_out(self):
        value=data();value['storage_schema'][3][2]=0
        r,sent,_,sessions,saved,error=self.invoke(values=value)
        self.assertIsInstance(error,ValueError)
        self.assertEqual(sessions,1)
        self.assertEqual(sent,['CONTINUE 0\n','CONTINUE 0\n','CONTINUE 1\n','STOP\n'])
        self.assertEqual(list(r['step_observations']),['tables','storage_schema'])
        self.assertEqual(r['step_observations']['storage_schema']['rows'][3][2],0)
        self.assertTrue(r['console_logged_out'])

    def test_identity_and_count_gates_stop_before_data(self):
        for step,row,column in (('identity_before',0,1),('counts_before',1,1)):
            value=data();value[step][row][column]=999
            r,sent,_,_,_,error=self.invoke(values=value)
            self.assertIsInstance(error,ValueError)
            self.assertEqual(list(r['step_observations'])[-1],step)
            self.assertNotIn('store',r['step_observations'])
            self.assertEqual(sent[-1],'STOP\n')

    def test_source_or_offline_fails_before_credentials_and_console(self):
        for options in (dict(drift=True),dict(state=lambda:dict(offline(),world={}))):
            _,sent,creds,sessions,_,error=self.invoke(**options)
            self.assertIsInstance(error,ValueError)
            self.assertEqual((sent,creds,sessions),([],0,0))

    def test_postquery_offline_change_keeps_sample_and_stops(self):
        samples=iter([offline(),offline(),dict(offline(),epoch=105)])
        r,sent,_,_,_,error=self.invoke(state=lambda:next(samples))
        self.assertIsInstance(error,ValueError)
        self.assertEqual(sent,['CONTINUE 0\n','STOP\n'])
        self.assertIn('tables',r['step_observations'])
        self.assertTrue(r['console_logged_out'])

    def test_strict_offline_rejects_same_epoch_live_or_partial_close(self):
        expected=d.transport.expected_offline(104,103)
        for key,value in (('world',{}),('epoch',105),('retry',1),('ready',True),('connected',True),
                          ('pending',{}),('character_selection',{})):
            state=offline();state[key]=value
            with self.assertRaises(ValueError):d.strict_offline(state,expected)
        for key,value in (('zone_connections',1),('zone_connections',False),('handoffs',[{}]),
                          ('last_close',dict(epoch=103,complete=True,roles=['login','zone']))):
            state=offline();state['transport'][key]=value
            with self.assertRaises(ValueError):d.strict_offline(state,expected)

    def test_observation_retains_null_redacts_invalid_and_strings_serial(self):
        self.assertEqual(d.observation('items','complete',[[U64,5904,0,1,0,0,0,1,-1,0,None]])['rows'][0][0],str(U64))
        self.assertIsNone(d.observation('items','complete',[[U64,5904,0,1,0,0,0,1,-1,0,None]])['rows'][0][-1])
        for bad in ([[1,'private']], [[1]*11]*62):
            self.assertIsNone(d.observation('items','complete',bad)['rows'])
        body='\n'.join(line[4:] for line in d.configuration.NEW_ROWS.splitlines())
        scope=dict(output='echo ignored\nLRMM_ROWS_BEGIN\n'+str(U64)+'\tNULL\tprivate\nLRMM_QUERY_DONE:0\n',re=re)
        exec(body,scope)
        self.assertEqual(scope['rows'],[[U64,None,None]])

    def test_atomic_report_preserves_progress_refuses_external_changes(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory).resolve()/'report.json';writer=d.ReportWriter(path)
            writer.write(dict(status='running',step=1));writer.write(dict(status='running',step=2))
            self.assertEqual(json.loads(path.read_text())['step'],2)
            self.assertEqual(list(Path(directory).resolve().iterdir()),[path])
            path.write_text('user edit')
            with self.assertRaises(ValueError):writer.write(dict(status='failed'))
            self.assertEqual(path.read_text(),'user edit')

    def test_help_and_refusal_do_not_network(self):
        with patch.object(d,'offline_state') as state, patch.object(d,'ConsoleStream') as console, \
             patch.object(d.prior,'load_credentials') as creds, patch('sys.stdout',new_callable=io.StringIO):
            with self.assertRaises(SystemExit) as e:d.main(['--help'])
            self.assertEqual(e.exception.code,0)
            for args in ([],['--read-only'],['--read-only','--read-only'],['--query','SELECT 1;']):
                self.assertEqual(d.main(args),1)
            state.assert_not_called();console.assert_not_called();creds.assert_not_called()


class StreamBoundsTests(unittest.TestCase):
    def test_fixed_bootstrap_chunked_stdin_and_bounded_response(self):
        class Pipe:
            closed=False
            def fileno(self):return 10
            def close(self):self.closed=True
            def read(self,size):return b''
        process=SimpleNamespace(stdin=Pipe(),stdout=Pipe(),poll=lambda:0,wait=lambda timeout:0)
        sent=[]
        def write(fd,raw):sent.append(raw);return len(raw)
        with patch.object(d.subprocess,'Popen',return_value=process) as spawn, \
             patch.object(d.os,'set_blocking'),patch.object(d.os,'write',side_effect=write), \
             patch.object(d.select,'select',return_value=([10],[10],[])), \
             patch.object(d.os,'read',return_value=b'{"kind":"ready","index":0}\n'):
            stream=d.ConsoleStream(dict(CREDS))
            self.assertEqual(spawn.call_args.args[0],d.SSH_COMMAND)
            self.assertTrue(all(len(chunk)<=4096 for chunk in sent))
            self.assertEqual(b''.join(sent).count(b'\n'),1)
            self.assertEqual(stream.receive(),dict(kind='ready',index=0))
            stream.finish();stream.close()
        self.assertTrue(process.stdin.closed);self.assertTrue(process.stdout.closed)

    def test_invalid_duplicate_oversized_eof_and_timeout_are_fixed_diagnostics(self):
        for raw in (b'private output\n',b'{"x":1,"x":2}\n',b'x'*32769,b''):
            stream=object.__new__(d.ConsoleStream)
            stream.process=SimpleNamespace(stdout=SimpleNamespace(fileno=lambda:10))
            stream.buffer=b'';stream.received=0;stream.deadline=d.time.monotonic()+10
            with patch.object(d.select,'select',return_value=([10],[],[])),patch.object(d.os,'read',return_value=raw):
                with self.assertRaises(d.transport.ConsoleFailure) as error:stream.receive()
                self.assertNotIn('private output',json.dumps(error.exception.diagnostic))
        stream=object.__new__(d.ConsoleStream);stream.deadline=0
        with self.assertRaises(d.transport.ConsoleFailure) as error:stream.remaining(10)
        self.assertEqual(error.exception.diagnostic['code'],'ssh_timeout')

    def test_bad_credential_shape_never_spawns(self):
        with patch.object(d.subprocess,'Popen') as spawn:
            for value in ({},dict(CREDS,query='SELECT 1;'),dict(CREDS,db_password='bad\nsecret')):
                with self.assertRaises(ValueError):d.ConsoleStream(value)
            spawn.assert_not_called()


class RemoteSessionTests(unittest.TestCase):
    def execute(self, *, initial_shell=False, logout_timeout=False, input_lines=None, bad_query=None):
        values=data()
        class Console:
            prompt=b'[root@test ~]# '
            pending=b'';sent=[];queries=0;closed=False;logout_started=False
            def __init__(self):self.sent=[]
            def settimeout(self,value):pass
            def connect(self,value):pass
            def sendall(self,raw):
                text=raw.decode().rstrip('\n');self.sent.append(text)
                if len(self.sent)==1:self.pending=self.prompt if initial_shell else b'login: '
                elif len(self.sent)==2:self.pending=b'Password: '
                elif len(self.sent)==3:self.pending=self.prompt
                elif text.startswith(('LRMM_Q=','LRMM_U=')):
                    marker=re.search(r'LRMM_SETUP:[0-9]+',text)[0]
                    self.pending=marker.encode()+b'\r\n'+self.prompt
                elif text.startswith('LRMM_TTY='):self.pending=b'LRMM_TTY_SAVED\r\n'+self.prompt
                elif text.startswith('stty -echo'):self.pending=b'LRMM_CREDENTIAL_READY\r\n'
                elif text==CREDS['db_password']:self.pending=b'LRMM_CREDENTIAL_SET\r\n'+self.prompt
                elif text.startswith("printf '\\nLRMM_ROWS_BEGIN"):
                    step=m.QUERY_PLAN[self.queries][0];self.queries+=1
                    body='\n'.join('\t'.join('NULL' if x is None else str(x) for x in row) for row in values[step])
                    if bad_query==step:body='ERROR 1146: private database detail';exit_code=1
                    else:exit_code=0
                    self.pending=('LRMM_ROWS_BEGIN\n'+body+'\nLRMM_QUERY_DONE:'+str(exit_code)+'\n').encode()+self.prompt
                elif text.startswith('unset MYSQL_PWD'):self.pending=b'LRMM_CLEARED\r\n'+self.prompt
                elif text=='exit':self.logout_started=True;self.pending=b'' if logout_timeout else b'login: '
                else:raise AssertionError('Unexpected console input')
            def recv(self,size):
                if self.pending:
                    result=self.pending;self.pending=b'';return result
                raise socket.timeout()
            def close(self):self.closed=True
        console=Console();clock_ticks=[0]
        def clock():
            if logout_timeout and console.logout_started:clock_ticks[0]+=20
            return clock_ticks[0]
        commands=input_lines if input_lines is not None else ''.join(f'CONTINUE {i}\n'*2 for i in range(11))
        output=io.StringIO()
        code=d.REMOTE.replace('PAYLOAD',repr(CREDS),1)
        with patch.object(socket,'socket',return_value=console),patch('sys.stdin',io.StringIO(commands)), \
             patch('sys.stdout',output),patch('time.monotonic',side_effect=clock):
            exec(compile(code,'<synthetic fixed console>','exec'),{})
        return console,[json.loads(line) for line in output.getvalue().splitlines()]

    def test_complete_actual_runner_one_login_query_markers_and_logout(self):
        console,messages=self.execute()
        self.assertEqual(console.queries,11)
        self.assertEqual(console.sent.count(CREDS['system_user']),1)
        self.assertEqual(console.sent.count(CREDS['system_password']),1)
        self.assertEqual(console.sent.count(CREDS['db_password']),1)
        self.assertEqual(console.sent.count('exit'),1)
        self.assertTrue(console.closed)
        self.assertEqual([v['kind'] for v in messages],['ready','rows']*11+['final'])
        self.assertTrue(messages[-1]['console_logged_out'])
        self.assertEqual(messages[-1]['completed'],11)
        self.assertEqual(messages[-2]['rows'],data()['identity_after'])
        for line in console.sent[3:]:
            if line!=CREDS['db_password']:self.assertLessEqual(len((line+'\n').encode()),192)
        self.assertNotIn(CREDS['db_password'],str(d.SSH_COMMAND))

    def test_actual_runner_logout_timeout_still_emits_all_eleven_rows(self):
        console,messages=self.execute(logout_timeout=True)
        self.assertEqual(console.queries,11)
        self.assertEqual(len([v for v in messages if v['kind']=='rows']),11)
        self.assertFalse(messages[-1]['console_logged_out'])
        self.assertEqual(messages[-1]['diagnostic']['code'],'console_timeout')
        self.assertTrue(messages[-1]['diagnostic']['query_done'])
        self.assertEqual(console.sent.count('exit'),1)

    def test_unknown_preexisting_shell_is_never_reused_or_exited(self):
        console,messages=self.execute(initial_shell=True)
        self.assertEqual(console.sent,[''])
        self.assertEqual(console.queries,0)
        self.assertEqual(messages[-1]['diagnostic']['code'],'existing_console_refused')

    def test_stop_after_schema_rows_prevents_remaining_queries_and_normal_exits(self):
        commands='CONTINUE 0\nCONTINUE 0\nCONTINUE 1\nSTOP\n'
        console,messages=self.execute(input_lines=commands)
        self.assertEqual(console.queries,2)
        self.assertTrue(messages[-1]['stopped']);self.assertTrue(messages[-1]['console_logged_out'])
        self.assertEqual(console.sent.count('exit'),1)

    def test_sql_error_never_continues_and_only_numeric_code_escapes(self):
        console,messages=self.execute(bad_query='store')
        self.assertEqual(console.queries,6)
        self.assertTrue(messages[-1]['console_logged_out'])
        self.assertEqual(messages[-1]['diagnostic']['sql_error_code'],1146)
        self.assertNotIn('private database detail',json.dumps(messages))

    def test_runner_reuses_reviewed_helper_prefix_and_fixed_plan_only(self):
        self.assertEqual(d.REMOTE_PREFIX,d.configuration.REMOTE.split('try:\n    s=socket.socket',1)[0])
        tree=ast.parse(d.REMOTE)
        plan=next(n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='PLAN' for t in n.targets))
        self.assertEqual(ast.literal_eval(plan.value),m.QUERY_PLAN)
        self.assertNotIn("p['query']",d.REMOTE)
        self.assertNotIn("exec(",d.REMOTE)
        bootstrap='exec('+repr(d.REMOTE.replace('PAYLOAD',repr(CREDS),1))+')\n'
        self.assertEqual(bootstrap.count('\n'),1)
        compile(bootstrap,'<one-line bootstrap>','exec')


if __name__=='__main__':unittest.main()
