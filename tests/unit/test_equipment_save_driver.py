"""T394 offline SQL/transport fixtures; no actual console, credentials or game IO."""
from contextlib import ExitStack, redirect_stdout
import copy
import io
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
import _paths
import check_equipment_save as d

SOURCES={'offline_unit_only':'a'*64}


def fixture():
    # Read immutable evidence only; all SQL/serial values below are fabricated
    # exclusively in memory and never presented as actual persistence evidence.
    current=copy.deepcopy(d.read_evidence()['after_public'])
    ident=[[3940,1,1,0,1234567890123456789,0,200]]
    metadata=[]
    for table in d.TABLES:
        for i,column in enumerate(d.COLUMNS[table]+(('name',) if table=='u_hero' else ())):
            dtype='varchar' if column=='name' else 'bigint' if column=='serial' else 'int'
            metadata.append(dict(ordinal=i+1,name=f'{table}__{column}__{dtype}__1__0'))
    p=current['player']
    hero=dict(id_idx=1,hero_order=0,serial=ident[0][4],hero_type=0,nickname=p['nickname'],
        now_zone_idx=int(current['map']),now_zone_x=p['cell'][0],now_zone_y=p['cell'][1],
        revive_zone_idx=111,gold=p['gold'],skill_point=current['skill_points'],
        baselevel=p['level'],hp=p['hp'],mp=p['stats'][11])
    rows={'u_hero':[[3942,1]+[hero[c] for c in d.COLUMNS['u_hero']]],'u_item':[]}
    for bag,kind in (('pocket',0),('equipment',2)):
        for key,item in current['inventory'][bag].items():
            value=dict(id_idx=1,hero_order=0,serial=0,item_idx=item['item'],socket_type=kind,
                socket_num=int(key),count=item['count'],opt=item['option'],opt_level=item['option_level'],
                duration=item['duration'],synergy=item['synergy'],synergy_level=item['synergy_level'])
            rows['u_item'].append([3943]+[value[c] for c in d.COLUMNS['u_item']])
    count=[[3944,1],[3945,31]]
    values=[ident,[dict(ordinal=1,name=t) for t in d.TABLES],metadata,count,
            rows['u_hero'],rows['u_item'],count,ident]
    replies=[]
    for value,(_,_,key) in zip(values,d.QUERY_PLAN):
        reply=dict(read_only=True,console_logged_out=True,npc_columns=[],tabular_rows=[])
        reply[key]=copy.deepcopy(value); replies.append(reply)
    return current,ident,metadata,rows,count,replies


class EquipmentSaveTests(unittest.TestCase):
    def setUp(self):
        self.stack=ExitStack(); self.addCleanup(self.stack.close)
        for name in ('socket.socket','socket.create_connection','subprocess.Popen','urllib.request.urlopen'):
            self.stack.enter_context(patch(name,side_effect=AssertionError('Real IO forbidden')))
        self.current,self.ident,self.metadata,self.rows,self.count,self.replies=fixture()
        self.state=copy.deepcopy(d.expected_offline(52,51)); self.state['world']=None
        self.state['transport'].update(zone_connections=0,handoffs=[])

    def compare(self):
        return d.compare(self.current,d.identity(self.ident),self.metadata,self.rows,self.count,self.count)

    def mocks(self):
        result={}
        for name,kwargs in (
            ('source_fingerprints',dict(return_value=SOURCES)),
            ('offline_state',dict(return_value=self.state)),
            ('load_credentials',dict(return_value={'system_user':'UNIT','system_password':'SECRET_SENTINEL',
                'db_user':'UNIT','db_password':'SECRET_SENTINEL'})),
            ('run_console',dict(side_effect=self.replies))):
            result[name]=self.stack.enter_context(patch.object(d,name,**kwargs))
        result['guard']=Mock(); return result

    def inspect(self,mocks,result=None):
        result={} if result is None else result
        d.inspect_save(result,SOURCES,Path('/never-read'),d.expected_offline(52,51),self.current,mocks['guard'])
        return result

    def test_pinned_actual_report_read_only_validation(self):
        self.assertEqual(d.validate_report(d.read_evidence()),self.current)
        self.assertEqual(d.sha((d.ROOT/d.REPORT).read_bytes()),d.REPORT_SHA)

    def test_preflight_preserves_cipher_freeze_but_loaded_python_scope(self):
        report=d.read_evidence()
        # This offline preflight fixture follows the checkout; immutable evidence stays unchanged.
        report['gateway_owner_cwd']=str(d.ROOT)
        sources=dict(report['source_sha256_start'])
        sources.update({p:'a'*64 for p in d.OWN})
        sources['gateway/cipher-table.json']='b'*64
        args=SimpleNamespace(loaded_gateway_commit=d.LOADED,gateway_owner_pid=80279,source_commit='a'*40)
        with patch.object(d.transport,'git_fingerprints',return_value=sources) as freeze,\
             patch.object(d.live,'tree_sources',return_value=report['loaded_gateway_sha256']) as loaded:
            self.assertEqual(d.preflight(args,sources,report),self.current)
            self.assertIn('gateway/cipher-table.json',freeze.call_args.args[1])
            self.assertNotIn('gateway/cipher-table.json',loaded.call_args.args[0])
            self.assertTrue(all(p.endswith('.py') for p in loaded.call_args.args[0]))
        args.gateway_owner_pid=1
        with self.assertRaises(ValueError): d.preflight(args,sources,report)

    def test_all_items_complete_slot11_and_large_gold_hp(self):
        result=self.compare()
        self.assertEqual(result['state'],'compared_fields_match')
        self.assertEqual(result['differences'],[])
        self.assertEqual(len(result['stored']['u_item']),31)
        self.assertEqual(result['stored']['u_hero'][0]['serial'],str(self.ident[0][4]))
        self.assertEqual(result['stored']['u_hero'][0]['gold'],4172224835)
        self.assertEqual(result['stored']['u_hero'][0]['hp'],37609)
        self.assertFalse(result['max_hp_verified']); self.assertFalse(result['pet_fields_verified'])
        self.assertEqual(len(result['duration_observations']),31)
        self.assertTrue(any(x['address']==[2,11] for x in result['duration_observations']))

    def test_identity_wrong_uid_slot_type_level_serial_count_refused(self):
        for i,value in ((1,0),(1,2),(2,2),(3,1),(4,0),(5,1),(6,1),(2,True)):
            rows=copy.deepcopy(self.ident); rows[0][i]=value
            with self.subTest(i=i,value=value),self.assertRaises(ValueError): d.identity(rows)

    def test_identity_after_change_stops_no_retry(self):
        self.replies[-1]['tabular_rows'][0][4]+=1
        mocks=self.mocks(); result={}
        with self.assertRaises(ValueError): self.inspect(mocks,result)
        self.assertEqual(result['queries_dispatched'],8)
        self.assertNotIn('inspection_complete',result)

    def test_eight_queries_eighteen_samples_credential_cleanup(self):
        mocks=self.mocks(); result=self.inspect(mocks)
        self.assertTrue(result['selected_fields_match']); self.assertTrue(result['inspection_complete'])
        self.assertEqual(result['queries_dispatched'],8)
        self.assertEqual(mocks['offline_state'].call_count,18)
        self.assertEqual(mocks['guard'].call_count,18)
        self.assertEqual([c.args[0]['query'] for c in mocks['run_console'].call_args_list],list(d.QUERIES))
        self.assertEqual(mocks['load_credentials'].return_value,{})
        self.assertNotIn('SECRET_SENTINEL',json.dumps(result))

    def test_first_offline_failure_precedes_credentials(self):
        mocks=self.mocks(); self.state['epoch']=54
        with self.assertRaises((ValueError,AssertionError)): self.inspect(mocks)
        mocks['load_credentials'].assert_not_called(); mocks['run_console'].assert_not_called()

    def test_query_postsample_drift_stops_before_second(self):
        mocks=self.mocks(); altered=copy.deepcopy(self.state); altered['world']={}
        mocks['offline_state'].side_effect=[self.state,self.state,altered]
        result={}
        with self.assertRaises((ValueError,AssertionError)): self.inspect(mocks,result)
        self.assertEqual(mocks['run_console'].call_count,1)
        self.assertTrue(result['console_logged_out'])
        self.assertEqual(mocks['load_credentials'].return_value,{})

    def test_ambiguous_identity_blocks_remaining_queries(self):
        self.replies[0]['tabular_rows'][0][1]=2
        mocks=self.mocks()
        with self.assertRaises(ValueError): self.inspect(mocks)
        self.assertEqual(mocks['run_console'].call_count,1)

    def test_tables_schema_and_counts_fail_closed(self):
        for index,key in ((1,'npc_columns'),(2,'npc_columns'),(3,'tabular_rows')):
            with self.subTest(index=index):
                replies=copy.deepcopy(self.replies); replies[index][key].pop()
                mocks=self.mocks(); mocks['run_console'].side_effect=replies
                with self.assertRaises(ValueError): self.inspect(mocks)
                self.assertEqual(mocks['run_console'].call_count,index+1)

    def test_zero_or_truncated_item_rows_refused(self):
        for rows in ([],self.rows['u_item'][:-1]):
            original=self.rows['u_item']; self.rows['u_item']=rows
            with self.assertRaises(ValueError): self.compare()
            self.rows['u_item']=original

    def test_wrong_container_missing_pocket19_and_item_options_are_differences(self):
        restored=next(r for r in self.rows['u_item'] if r[1+d.COLUMNS['u_item'].index('item_idx')]==9004)
        restored[1+d.COLUMNS['u_item'].index('opt_level')]=9
        result=self.compare()
        self.assertEqual(result['state'],'mismatch')
        self.assertEqual(result['differences'][0]['path'],'items.2:6.opt_level')
        restored[1+d.COLUMNS['u_item'].index('socket_type')]=0
        restored[1+d.COLUMNS['u_item'].index('socket_num')]=19
        self.assertEqual(self.compare()['differences'][0]['path'],'items.addresses')

    def test_each_affix_quantity_and_gold_hp_is_compared(self):
        for column in ('count','opt','opt_level','synergy','synergy_level','item_idx'):
            pos=1+d.COLUMNS['u_item'].index(column); self.rows['u_item'][0][pos]+=1
            self.assertEqual(self.compare()['state'],'mismatch'); self.rows['u_item'][0][pos]-=1
        for column in ('gold','hp','mp','baselevel'):
            pos=2+d.COLUMNS['u_hero'].index(column); self.rows['u_hero'][0][pos]+=1
            self.assertEqual(self.compare()['state'],'mismatch'); self.rows['u_hero'][0][pos]-=1

    def test_null_boolean_negative_overflow_and_duplicate_refused(self):
        for value in (None,True,-1,2**64):
            original=self.rows['u_item'][0][1]; self.rows['u_item'][0][1]=value
            with self.subTest(value=value),self.assertRaises(ValueError): self.compare()
            self.rows['u_item'][0][1]=original
        self.rows['u_item'][1]=self.rows['u_item'][0][:]
        with self.assertRaises(ValueError): self.compare()

    def test_actual_fixed_get_validates_fields_before_legacy_summary_strips_them(self):
        state=copy.deepcopy(d.expected_offline(52,51));state['world']=None
        state['transport'].update(zone_connections=0,handoffs=[])
        reply=Mock();reply.status=200;reply.geturl.return_value=d.prior.STATE_URL
        reply.__enter__=Mock(return_value=reply);reply.__exit__=Mock(return_value=False)
        opener=Mock();opener.open.return_value=reply
        with patch.object(d.urllib.request,'build_opener',return_value=opener):
            reply.read.return_value=json.dumps(state).encode()
            actual=d.offline_state()
            self.assertIsNone(actual['world']);self.assertEqual(actual['transport']['zone_connections'],0)
            self.assertEqual(opener.open.call_args.args[0].get_method(),'GET')
            self.assertEqual(opener.open.call_args.args[0].full_url,d.prior.STATE_URL)
            missing=copy.deepcopy(state);del missing['world']
            active=copy.deepcopy(state);active['transport']['zone_connections']=1
            omitted=copy.deepcopy(state);del omitted['transport']['handoffs']
            for bad in (missing,active,omitted):
                reply.read.return_value=json.dumps(bad).encode()
                with self.assertRaises(ValueError):d.offline_state()

    def test_timed_duration_difference_retained_as_unmapped(self):
        pos=1+d.COLUMNS['u_item'].index('duration'); self.rows['u_item'][0][pos]+=100
        result=self.compare()
        self.assertEqual(result['state'],'compared_fields_match')
        row=result['duration_observations'][0]
        self.assertNotEqual(row['stored_raw'],row['public_raw'])
        self.assertEqual(row['interpretation'],'unmapped_not_compared')

    def test_selected_ordinary_9004_duration_must_be_zero(self):
        row=next(r for r in self.rows['u_item'] if r[1+d.COLUMNS['u_item'].index('item_idx')]==9004)
        row[1+d.COLUMNS['u_item'].index('duration')]=1
        result=self.compare()
        self.assertEqual(result['state'],'mismatch')
        self.assertEqual(result['differences'],[dict(path='items.2:6.duration',expected=0,actual=1)])
        target=next(r for r in result['duration_observations'] if r['address']==[2,6])
        self.assertEqual(target['interpretation'],'ordinary_9004_zero_compared')

    def test_schema_types_duplicates_and_observed_unsigned_bounds(self):
        for value in ('u_item__count__float__1__0','u_item__count__int__x__0'):
            with self.assertRaises(ValueError): d.schema([dict(self.metadata[0],name=value)]+self.metadata[1:])
        with self.assertRaises(ValueError): d.schema(self.metadata[:-1]+[self.metadata[0]])
        for r in self.metadata:
            if r['name'].startswith('u_hero__gold__'): r['name']='u_hero__gold__int__0__0'
        with self.assertRaises(ValueError): self.compare()

    def test_console_failure_diagnostic_retained_and_never_retried(self):
        mocks=self.mocks(); mocks['run_console'].side_effect=d.transport_failure('ssh_timeout')
        result={}
        with self.assertRaises(d.ConsoleFailure): self.inspect(mocks,result)
        self.assertEqual(mocks['run_console'].call_count,1)
        self.assertEqual(result['console_diagnostic']['code'],'ssh_timeout')
        self.assertFalse(result['console_logged_out'])

    def test_arbitrary_sql_and_legacy_slot1_query_rejected_before_process(self):
        credentials=dict(system_user='UNIT',system_password='UNIT',db_user='UNIT',db_password='UNIT')
        for sql in ('SELECT 1;',d.transport.QUERIES[-1],'UPDATE gamedata.u_item SET count=1;'):
            with self.assertRaises(ValueError): d.run_console(dict(credentials,query=sql))
        self.assertIsNot(d.QUERIES,d.transport.QUERIES)

    def test_console_uses_fixed_stdin_and_shared_bounded_script(self):
        credentials=dict(system_user='UNIT',system_password='SECRET_SENTINEL',db_user='UNIT',db_password='SECRET_SENTINEL')
        with patch('subprocess.run',return_value=SimpleNamespace(returncode=0,
                stdout=json.dumps(self.replies[0]))) as run:
            self.assertEqual(d.run_console(dict(credentials,query=d.QUERIES[0])),self.replies[0])
        self.assertEqual(run.call_args.args[0],['ssh','-o','BatchMode=yes','mini','python3','-'])
        self.assertNotIn('SECRET_SENTINEL',str(run.call_args.args))
        self.assertIn('SECRET_SENTINEL',run.call_args.kwargs['input'])
        self.assertTrue(run.call_args.kwargs['capture_output'])
        self.assertEqual(run.call_args.kwargs['timeout'],50)
        self.assertIs(d.REMOTE,d.transport.REMOTE)

    def test_invalid_console_output_redacts_secret_and_fails_closed(self):
        credentials=dict(system_user='UNIT',system_password='UNIT',db_user='UNIT',db_password='UNIT')
        with patch('subprocess.run',return_value=SimpleNamespace(returncode=0,stdout='SECRET_SENTINEL')):
            with self.assertRaises(d.ConsoleFailure) as exc:
                d.run_console(dict(credentials,query=d.QUERIES[0]))
        self.assertNotIn('SECRET_SENTINEL',str(exc.exception))
        self.assertEqual(exc.exception.diagnostic['code'],'invalid_reply')

    def test_source_or_evidence_drift_prevents_credentials(self):
        mocks=self.mocks(); mocks['source_fingerprints'].return_value={}
        with self.assertRaises(ValueError): self.inspect(mocks)
        mocks['load_credentials'].assert_not_called()
        mocks['source_fingerprints'].return_value=SOURCES
        mocks['guard'].side_effect=ValueError('evidence changed')
        with self.assertRaises(ValueError): self.inspect(mocks)
        mocks['load_credentials'].assert_not_called()

    def test_fixed_queries_only_select_no_login_or_mutation(self):
        self.assertEqual(len(d.QUERY_PLAN),8)
        self.assertTrue(all(q.startswith('SELECT ') and q.count(';')==1 and q.endswith(';') for q in d.QUERIES))
        self.assertFalse(any('hero_order=1' in q or 'u_hench' in q for q in d.QUERIES))
        self.assertIn('LIMIT 96',d.DATA_QUERIES['u_item'])

    def test_missing_duplicate_unknown_or_mixed_cli_refused_offline(self):
        for args in ([],['--read-only','--read-only'],['--query','SELECT 1'],['--print-source-digest','--read-only']):
            with redirect_stdout(io.StringIO()) as output:
                self.assertEqual(d.main(args),1)
            self.assertEqual(json.loads(output.getvalue())['status'],'refused')

    def test_digest_has_no_credentials_or_network(self):
        with patch.object(d,'source_fingerprints',return_value=SOURCES),patch.object(d,'load_credentials') as loader:
            with redirect_stdout(io.StringIO()) as out: self.assertEqual(d.main(['--print-source-digest']),0)
            self.assertEqual(out.getvalue().strip(),d.prior.source_digest(SOURCES)); loader.assert_not_called()


if __name__=='__main__': unittest.main()
