"""T1207/T1228: isolated real877 source replay; only external boundaries mocked."""
import _paths
import _historical_evasion_save as historical
from copy import deepcopy
from contextlib import ExitStack, redirect_stdout, redirect_stderr
import gzip
import hashlib
import io
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import check_enchant_result_save as m


def archive(folder, name):
    return json.loads(gzip.decompress((m.ROOT / 'docs/evidence' / folder / 'actual' / name).read_bytes()))


def sql_rows(expected):
    result=[]
    for key, value in expected['expected_by_socket'].items():
        value=list(value)
        if value[-1] is None:value[-1]=7717507879908483080  # synthetic SQL response, never an actual observation
        result.append([1,0,0,expected['final_gold'],1,4,0,0,1,0,int(key.split(':')[1])]+value)
    return result


class RefinedEvasionSave(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not historical.IS_WORKER:
            cls.historical=historical.HistoricalEvasionRoot(m.ROOT)
            cls.addClassCleanup(cls.historical.close)
            return
        cls.tmp=tempfile.TemporaryDirectory(prefix='t1207-save-',dir=m.ROOT/'var')
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.src=Path(cls.tmp.name)/'report.json'
        cls.src.write_bytes(gzip.decompress((m.ROOT/'docs/evidence/t1201-prepared-actual01/actual/report.json.gz').read_bytes()))
        with ExitStack() as stack:
            for name in ('load_credentials','run_fixed_query','refined_offline'):
                stack.enter_context(patch.object(m,name,side_effect=AssertionError('Forbidden offline external operation')))
            cls.expected,cls.prepared,cls.files=m.evasion_expectation(cls.src)
        cls.acquire=archive('t1201-acquisition-actual01','report.json.gz')
        cls.audit=archive('t1201-prepared-actual01','root-audit.json.gz')
        cls.rows=[json.loads(v)for v in gzip.decompress((m.ROOT/'docs/evidence/t1201-prepared-actual01/actual/packets.ndjson.gz').read_bytes()).splitlines()]
        cls.helpers=m._refined_helpers()

    @historical.archived_test
    def test_actual_archive_full_replay_and_fixed_query(self):
        self.assertEqual(self.expected,dict(expected_by_socket={
            '0:1':[8593,93,0,0,0,0,0,0], '0:15':[876,9,0,0,0,0,0,0],
            '0:19':[201,1,2,1,0,0,0,7717507879908483079], '0:20':[201,1,4,1,0,0,0,None]},
            new_target_slot=20,final_gold=4164079835,old201_serial=7717507879908483079))
        self.assertEqual(m.EVASION_QUERY,(m.ROOT/'docs/evidence/t1203-review/selected877-query.sql').read_text().rstrip('\n'))
        self.assertEqual(len(m.EVASION_QUERY.encode()),1209)
        self.assertEqual(m.EVASION_ALLOWED_QUERIES,(m.EVASION_QUERY,))
        self.assertEqual(len(m.EVASION_COLUMNS),19)
        self.assertIn('docs/evidence/t1201-acquisition-actual01/execution-sources.tar.gz',self.files)
        self.assertIn('docs/evidence/t1201-prepared-actual01/execution-sources.tar.gz',self.files)
        self.assertIsNone(self.expected['expected_by_socket']['0:20'][-1])
        for helper in self.helpers[:2]:
            self.assertTrue(Path(helper.__file__).resolve().is_relative_to(m.ROOT))
        manifest=json.loads((m.ROOT/'var/historical-test-root.json').read_text())
        self.assertEqual(manifest['archive_members_verified'],[582,585])
        self.assertEqual(manifest['current_save_tool_sha256'],hashlib.sha256((historical.ORIGINAL_ROOT/'tools/check_enchant_result_save.py').read_bytes()).hexdigest())

    @historical.archived_test
    def test_fixed_rows_complete_socket_mapping_and_precise_serial(self):
        rows=sql_rows(self.expected)
        self.assertTrue(m.evasion_matching_rows(rows[::-1],self.expected))
        cases=[]
        for col,value in ((0,2),(3,self.expected['final_gold']+1),(4,2),(5,5),(6,1),(7,1),(8,2),(9,1),(10,2),(11,877),(12,94),(15,1),(18,1)):
            bad=deepcopy(rows);bad[0][col]=value;cases.append(bad)
        for index,col,value in ((2,18,7717507879908483078),(3,18,0),(3,18,self.expected['old201_serial']),(3,13,2),(3,14,2),(3,18,True),(3,18,1.0)):
            bad=deepcopy(rows);bad[index][col]=value;cases.append(bad)
        cases += [rows[:-1],rows+[rows[0]],rows[:3]+[rows[2]],tuple(rows),[r[:-1]for r in rows]]
        for bad in cases:
            with self.subTest(rows=bad):self.assertFalse(m.evasion_matching_rows(bad,self.expected))

    @historical.archived_test
    def test_only_reviewed_duplicate_labels_and_normal_success(self):
        m._evasion_steps(self.acquire,'acquire');m._evasion_steps(self.prepared,'prepared')
        mutations=[lambda r:r.update(status='failed'),lambda r:r.update(errors=['unconfirmed']),
            lambda r:r['steps'].append(deepcopy(r['steps'][2])),
            lambda r:next(x['state']for x in reversed(r['steps'])if x['step']=='refined_before_resync').update(bridge_ms=1),
            lambda r:r['terminal_state']['transport']['last_close'].update(complete=False)]
        for change in mutations:
            bad=deepcopy(self.prepared);change(bad)
            with self.subTest(change=change),self.assertRaises(ValueError):m._evasion_steps(bad,'prepared')

    @historical.archived_test
    def test_wrong_body_missing_packet_partial_receipt_and_middle_asset_rejected(self):
        for mutation in ('body','partial','middle','cancel'):
            bad=deepcopy(self.prepared)
            if mutation=='body':bad['requests'][2]['body']['material_slot']=15
            elif mutation=='partial':bad['refined_attack_receipts'][0]['receipt']['status']='unconfirmed'
            elif mutation=='middle':bad['root_write_preimages'][0]['state']['world']['player']['gold']-=1
            else:next(x['state']for x in bad['steps']if x['step']=='refined_enchant_cancel')['packet_counts']['zone:send:195']=1
            with self.subTest(mutation=mutation),self.assertRaises((AssertionError,ValueError)):
                m._evasion_replay(bad,self.rows,self.audit,'prepared',self.helpers)
        missing=[v for v in self.rows if not v['data'].startswith('c4')]
        with self.assertRaises((AssertionError,ValueError)):
            m._evasion_replay(self.prepared,missing,self.audit,'prepared',self.helpers)

    @historical.archived_test
    def test_extra_replay_request_and_wrong_budget_rejected(self):
        for field in ('request','budget','slot'):
            bad=deepcopy(self.prepared)
            if field=='request':bad['requests'].insert(3,deepcopy(bad['requests'][2]))
            elif field=='budget':bad['limits']['max_enchant']=2
            else:bad['requests'][1]['body']['slot']=True
            with self.subTest(field=field),self.assertRaises(ValueError):m._evasion_requests(bad,'prepared')

    @historical.archived_test
    def test_fixed_evidence_drift_and_input_mismatch_precede_external_access(self):
        name='docs/evidence/t1191-current877-01/t1191-current877-01.json'
        path=m.ROOT/name;original=path.read_bytes()
        try:
            path.write_bytes(b'{}')
            with self.assertRaisesRegex(ValueError,'SHA differs'):m._evasion_pinned(name,{})
        finally:path.write_bytes(original)
        original=self.src.read_bytes()
        try:
            self.src.write_bytes(b'{}')
            with patch.object(m,'load_credentials')as credentials,patch.object(m,'refined_offline')as http,patch.object(m,'run_fixed_query')as sql:
                with self.assertRaisesRegex(ValueError,'Input is not the audited first877 report'):
                    m.evasion_main(SimpleNamespace(),self.src,Path(self.tmp.name)/'unused.json')
                credentials.assert_not_called();http.assert_not_called();sql.assert_not_called()
        finally:self.src.write_bytes(original)

    @historical.archived_test
    def test_current_proof_source_drift_is_rejected_before_external_access(self):
        # Use actual current legitimate changes, never a fake source-reader result.
        changed=[]
        for name in ('gateway/standalone.py','gateway/inventory_history.py'):
            path=m.ROOT/name;before=path.read_bytes()
            current=(historical.ORIGINAL_ROOT/name).read_bytes()
            if current==before:continue
            changed.append(name)
            try:
                path.write_bytes(current)
                with patch.object(m,'load_credentials')as credentials,patch.object(m,'refined_offline')as http,patch.object(m,'run_fixed_query')as sql:
                    with self.assertRaisesRegex(ValueError,'Current877 proof implementation differs from execution'):
                        m.evasion_main(SimpleNamespace(),self.src,Path(self.tmp.name)/'never-created.json')
                    credentials.assert_not_called();http.assert_not_called();sql.assert_not_called()
                self.assertFalse((Path(self.tmp.name)/'never-created.json').exists())
            finally:path.write_bytes(before)
        self.assertTrue(changed,'Current 1018 source must differ from archived 877 implementation')

    @historical.archived_test
    def test_console_single_query_cleanup_and_failure_states(self):
        cases=('success','logout_false','exception','rows','drift','offline_after')
        for case in cases:
            with self.subTest(case=case),ExitStack()as stack:
                stack.enter_context(patch.object(m,'evasion_expectation',return_value=(self.expected,self.prepared,{str(self.src.relative_to(m.ROOT)):hashlib.sha256(self.src.read_bytes()).hexdigest()})))
                stack.enter_context(patch.object(m,'_evasion_source_hashes',side_effect=[{'x':'a'},{'x':'b'if case=='drift'else'a'}]))
                offline=stack.enter_context(patch.object(m,'refined_offline',side_effect=[None,ValueError('close')if case=='offline_after'else None]))
                credentials=stack.enter_context(patch.object(m,'load_credentials',return_value=object()))
                rows=sql_rows(self.expected)
                if case=='rows':rows[0][3]-=1
                query=stack.enter_context(patch.object(m,'run_fixed_query',side_effect=RuntimeError('secret must not appear')if case=='exception'else None,return_value=dict(tabular_rows=rows,console_logged_out=case!='logout_false')))
                stack.enter_context(patch.object(m.subprocess,'check_output',return_value='synthetic-main-test'))
                stack.enter_context(redirect_stdout(io.StringIO()))
                out=Path(self.tmp.name)/(case+'.json');args=SimpleNamespace(setup_doc=Path('/never-read'))
                result=m.evasion_main(args,self.src,out);saved=json.loads(out.read_text())
                self.assertEqual(result,0 if case=='success'else 1);self.assertEqual(offline.call_count,2)
                credentials.assert_called_once_with(args.setup_doc)
                query.assert_called_once_with(credentials.return_value,m.EVASION_QUERY,allowed_queries=(m.EVASION_QUERY,))
                self.assertNotIn('secret must not appear',out.read_text())
                self.assertEqual(saved['complete'],case=='success')

    @historical.archived_test
    def test_cli_877_is_exclusive_and_dispatches_before_old_mode(self):
        out=m.ROOT/'var/t1207-not-created.json'
        argv=['check','--setup-doc','/never-read','--report',str(self.src),'--output',str(out),'--material877']
        with patch('sys.argv',argv),patch.object(m,'evasion_main',return_value=7)as selected,patch.object(m,'refined_main')as old:
            self.assertEqual(m.main(),7);selected.assert_called_once();old.assert_not_called()
        legacy=SimpleNamespace(setup_doc=Path('/never-read'),report=self.src,output=out,material876=True)
        with patch.object(m.argparse.ArgumentParser,'parse_args',return_value=legacy),patch.object(m,'refined_main',return_value=9)as old:
            self.assertEqual(m.main(),9);old.assert_called_once()
        for option in ('--material311','--material319','--material876','--wear5910'):
            with patch('sys.argv',argv+[option]),redirect_stderr(io.StringIO()),self.assertRaises(SystemExit)as stopped:m.main()
            self.assertEqual(stopped.exception.code,2)


if __name__=='__main__':unittest.main()
