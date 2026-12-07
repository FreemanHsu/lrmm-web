"""T475 offline-only SQL, framing, comparison and dispatch boundary tests."""
import _paths
import copy
import io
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


class DriverTests(unittest.TestCase):
    def test_strict_offline_rejects_same_epoch_live_or_partial_close(self):
        expected = d.transport.expected_offline(104,103)
        self.assertIsNone(d.strict_offline(offline(),expected)['world'])
        for key,value in (('world',{}),('epoch',105),('retry',1),('ready',True),('connected',True),
                          ('pending',{}),('character_selection',{})):
            state=offline();state[key]=value
            with self.assertRaises(ValueError): d.strict_offline(state,expected)
        for key,value in (('zone_connections',1),('zone_connections',False),('handoffs',[{}]),
                          ('last_close',dict(epoch=103,complete=True,roles=['login','zone']))):
            state=offline();state['transport'][key]=value
            with self.assertRaises(ValueError):d.strict_offline(state,expected)
        state=offline();del state['world']
        with self.assertRaises(ValueError):d.strict_offline(state,expected)

    def test_framed_transport_retains_null_and_u64_without_raw_text(self):
        body='\n'.join(line[4:] for line in d.configuration.NEW_ROWS.splitlines())
        scope=dict(output='echo ignored\nLRMM_ROWS_BEGIN\n'+str(U64)+'\tNULL\tprivate\nLRMM_QUERY_DONE:0\n',re=re)
        exec(body,scope)
        self.assertEqual(scope['rows'],[[U64,None,None]])
        self.assertEqual(d.REMOTE,d.configuration.REMOTE)

    def test_console_allowlist_and_diagnostic_redaction(self):
        with patch.object(d.subprocess,'run') as run:
            with self.assertRaises(ValueError):d.run_console(CREDS,'SELECT 1;')
            run.assert_not_called()
        ok=SimpleNamespace(returncode=0,stdout=json.dumps(envelope([])),stderr='private')
        with patch.object(d.subprocess,'run',return_value=ok) as run:
            self.assertEqual(d.run_console(CREDS,m.ITEM_QUERY),[])
            self.assertEqual(run.call_count,1)
            self.assertEqual(run.call_args.args[0],['ssh','-o','BatchMode=yes','mini','python3','-'])
        for bad in ('private text','{"read_only":true,"read_only":true}'):
            with patch.object(d.subprocess,'run',return_value=SimpleNamespace(returncode=0,stdout=bad)):
                with self.assertRaises(d.transport.ConsoleFailure) as e:d.run_console(CREDS,m.ITEM_QUERY)
                self.assertEqual(e.exception.diagnostic['code'],'invalid_reply')
                self.assertNotIn('private',json.dumps(e.exception.diagnostic))
        with patch.object(d.subprocess,'run',side_effect=TimeoutError('private text')) as run:
            with self.assertRaises(d.transport.ConsoleFailure):d.run_console(CREDS,m.ITEM_QUERY)
            self.assertEqual(run.call_count,1)

    def invoke(self, *, failure=None, state=None, drift=False, override=None):
        result=dict(console_logged_out=True,queries_dispatched=0)
        args=SimpleNamespace(source_commit='a'*40,setup_doc='unused')
        source={'synthetic':'b'*64}; values=data(); calls=[]
        if override: values.update(override)
        def console(credentials,query):
            # Repeated identity/count SQL use current dispatch position.
            step=m.QUERY_PLAN[len(calls)][0]
            self.assertEqual(query,m.QUERY_PLAN[len(calls)][1]); calls.append(step)
            if failure and step==failure[0]:raise failure[1]
            return copy.deepcopy(values[step])
        with patch.object(d,'source_fingerprints',return_value={} if drift else source), \
             patch.object(d,'verify_source_commit'), \
             patch.object(d.subprocess,'run',return_value=SimpleNamespace(returncode=0,stdout=('a'*40+'\n').encode())), \
             patch.object(d.prior,'load_credentials',return_value=dict(CREDS)) as creds, \
             patch.object(d,'offline_state',side_effect=state or (lambda:offline())), \
             patch.object(d,'run_console',side_effect=console):
            try:d.inspect_save(result,args,source,d.transport.expected_offline(104,103))
            except Exception as error:return result,calls,creds.call_count,error
        return result,calls,creds.call_count,None

    def test_complete_dispatch_samples_before_after_every_query_and_clears_credentials(self):
        r,calls,creds,error=self.invoke()
        self.assertIsNone(error)
        self.assertEqual(calls,[n for n,_ in m.QUERY_PLAN])
        self.assertEqual(len(r['offline_samples']),2*len(m.QUERY_PLAN)+2)
        self.assertTrue(r['selected_fields_match'])
        self.assertTrue(r['console_logged_out'])

    def test_source_and_offline_fail_before_credentials(self):
        for options in (dict(drift=True),dict(state=lambda:dict(offline(),world={}))):
            r,calls,creds,error=self.invoke(**options)
            self.assertIsInstance(error,ValueError)
            self.assertEqual((calls,creds),([],0))

    def test_unknown_metadata_stops_before_identity_and_account_data(self):
        unknown=metadata(('u_store','u_store_item'));unknown[3][2]=0
        r,calls,_,error=self.invoke(override={'storage_schema':unknown})
        self.assertEqual(calls,['tables','storage_schema'])
        self.assertIsInstance(error,ValueError)
        self.assertEqual(r['metadata_observations']['storage_schema'],unknown)
        self.assertTrue(r['console_logged_out'])

    def test_console_failure_consumes_once_and_requires_root_for_unknown_logout(self):
        r,calls,_,error=self.invoke(failure=('items',d.transport.transport_failure('ssh_timeout')))
        self.assertIsInstance(error,d.transport.ConsoleFailure)
        self.assertEqual(calls[-1],'items')
        self.assertEqual(r['queries_dispatched'],len(calls))
        self.assertFalse(r['console_logged_out'])
        self.assertEqual(len(r['offline_samples']),2*len(calls)+1)

    def test_frame_failure_preserves_proven_normal_logout(self):
        r,calls,_,error=self.invoke(failure=('store',d.configuration.ConfigurationFailure('missing_begin')))
        self.assertEqual(calls[-1],'store')
        self.assertTrue(r['console_logged_out'])
        self.assertIsInstance(error,ValueError)

    def test_offline_change_after_dispatch_stops_without_retry(self):
        samples=iter([offline(),offline(),dict(offline(),epoch=105)])
        r,calls,_,error=self.invoke(state=lambda:next(samples))
        self.assertEqual(calls,['tables'])
        self.assertIsInstance(error,ValueError)
        self.assertTrue(r['console_logged_out'])

    def test_help_and_refusal_do_not_network(self):
        with patch.object(d,'offline_state') as state, patch.object(d,'run_console') as console, \
             patch.object(d.prior,'load_credentials') as creds, patch('sys.stdout',new_callable=io.StringIO):
            with self.assertRaises(SystemExit) as e:d.main(['--help'])
            self.assertEqual(e.exception.code,0)
            for args in ([],['--read-only'],['--read-only','--read-only'],['--query','SELECT 1;']):
                self.assertEqual(d.main(args),1)
            state.assert_not_called();console.assert_not_called();creds.assert_not_called()


if __name__=='__main__':unittest.main()
