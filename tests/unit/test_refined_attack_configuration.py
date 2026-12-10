"""Fixed876 configuration template/memory checks; no real credentials or SQL."""
import _paths
import copy
import hashlib
import importlib
import io
import itertools
import json
import re
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import check_enchant_configuration as d


class RefinedAttackConfigurationTests(unittest.TestCase):
    def setUp(self):
        self.source,self.query,self.fields,self.expected=d.configuration(material876=True)

    def test_exact_original_three_rows_and_readonly_54_column_template(self):
        checks=json.loads((d.ROOT/'docs/evidence/t1157-refined-attack-source/checks01.json').read_text())
        self.assertEqual(hashlib.sha256(self.source.read_bytes()).hexdigest(),d.REFINED_SOURCE_SHA256)
        self.assertEqual(checks['configuration_expected'],dict(items=[201,876,5910],fields=self.fields,rows=self.expected))
        self.assertEqual([row[49:] for row in self.expected],[[1,1,3,1,1]]*3)
        self.assertEqual(len(self.fields),54)
        self.assertEqual(len(set(self.fields)),54)
        self.assertEqual(self.fields[:49],list(d.FIELDS))
        q=self.query
        self.assertEqual(q,d.QUERY.replace('e.item_idx=875','e.item_idx=876').replace('IN (201,875,5910)','IN (201,876,5910)'))
        self.assertTrue(q.startswith('SELECT '))
        self.assertTrue(q.endswith(' FROM S_Data.s_item i WHERE i.idx IN (201,876,5910) ORDER BY i.idx LIMIT 4;'))
        self.assertEqual(q.count(';'),1)
        self.assertEqual(q.count('e.item_idx=876'),4)
        self.assertIn('WHERE d.idx=i.idx',q)
        self.assertNotIn('875',q)
        self.assertNotIn('170',q)
        self.assertEqual(set(re.findall(r'FROM (S_Data\.\w+)',q)),{'S_Data.s_item','S_Data.s_ItemEffectiveData'})
        self.assertNotRegex(q,r'\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|REPLACE|INTO|UNION|CALL|SET)\b')
        self.assertNotRegex(q,r'[\r\n\0]')
        self.assertNotIn('SELECT *',q)
        self.assertLessEqual(len(q.encode()),12000)
        depth,columns=0,1
        for char in q[7:q.rindex(' FROM S_Data.s_item i')]:
            if char=='(':depth+=1
            elif char==')':depth-=1
            elif char==',' and depth==0:columns+=1
        self.assertEqual((depth,columns),(0,54))

    def test_identity_order_is_not_database_text_sort_order(self):
        for rows in itertools.permutations(self.expected):
            self.assertTrue(d.classify_rows(copy.deepcopy(list(rows)),self.expected))
        self.assertFalse(d.classify_rows(self.expected))
        self.assertFalse(d.classify_rows(d.EXPECTED,self.expected))

    def test_missing_duplicate_extra_rows_and_shapes_fail_closed(self):
        for rows in (None,{},tuple(self.expected),[],self.expected[:2],self.expected+[self.expected[0]],
                     [self.expected[0]]*3,[tuple(r) for r in self.expected],
                     [self.expected[0][:-1],*self.expected[1:]],
                     [self.expected[0]+[0],*self.expected[1:]]):
            with self.subTest(rows=rows):self.assertFalse(d.classify_rows(rows,self.expected))
        extra=copy.deepcopy(self.expected);extra[1][0]=170
        self.assertFalse(d.classify_rows(extra,self.expected))

    def test_every_numeric_value_counts_and_effect_are_exact_true_ints(self):
        for row_index in range(3):
            for column in range(54):
                value=self.expected[row_index][column]
                for bad in (value+1,-1,None,True,False,float(value),str(value)):
                    rows=copy.deepcopy(self.expected);rows[row_index][column]=bad
                    with self.subTest(row=row_index,field=self.fields[column],bad=bad):
                        self.assertFalse(d.classify_rows(rows,self.expected))
        for column in (49,50):
            for bad in (0,2,4):
                rows=copy.deepcopy(self.expected);rows[1][column]=bad
                self.assertFalse(d.classify_rows(rows,self.expected))

    def test_default875_constants_result_shape_and_classification_unchanged(self):
        self.assertEqual(hashlib.sha256(d.QUERY.encode()).hexdigest(),
                         '87245c6e1db72caf5f617a3b31bd64cff6b7212fd3ebe875331bb5401e00f407')
        self.assertEqual(d.configuration(),(d.SOURCE,d.QUERY,d.RESULT_FIELDS,d.EXPECTED))
        self.assertEqual(d.RESULT_FIELDS[49:],['item_count','effect875_count','effect875_type','effect875_sub_type','effect875_value'])
        original=json.loads(d.SOURCE.read_text())
        by_id={int(row['fields']['idx']):row['fields'] for row in original['item_rows']}
        self.assertEqual(d.EXPECTED,[[int(by_id[item][field]) for field in d.FIELDS]+[1,1,3,1,0] for item in (201,875,5910)])
        for rows in itertools.permutations(d.EXPECTED):self.assertTrue(d.classify_rows(list(rows)))
        for bad in (True,201.0,'201'):
            rows=copy.deepcopy(d.EXPECTED);rows[0][0]=bad;self.assertFalse(d.classify_rows(rows))

    def test_optional_source_is_lazy_missing_or_changed_never_falls_back(self):
        original=Path.read_bytes
        def missing(path):
            if path==self.source:raise FileNotFoundError('Optional876 absent')
            return original(path)
        with patch.object(Path,'read_bytes',missing), \
             patch.object(d,'load_credentials',side_effect=AssertionError('No setup access')), \
             patch.object(d,'run_fixed_query',side_effect=AssertionError('No SQL')):
            importlib.reload(d)
            self.assertEqual(d.configuration()[1],d.QUERY)
            with self.assertRaises(FileNotFoundError):d.configuration(material876=True)
        with patch.object(Path,'read_bytes',return_value=b'changed original'):
            with self.assertRaisesRegex(ValueError,'evidence changed'):d.configuration(material876=True)
        for value in (1,876,'876',None):
            with self.assertRaises(ValueError):d.configuration(material876=value)
        with self.assertRaises(TypeError):d.configuration(material=876)
        self.expected[0][1]=-1
        self.assertEqual(d.configuration(material876=True)[3][0][1],5000)

    def memory_main(self,*,mode,logout=True,changed=False,error=False,invalid_output=False):
        # Every credential/query/subprocess/output action is a memory mock.
        # The only real read is fixed public source evidence; no setup is opened.
        output=Mock();output.resolve.return_value=output;output.parent=d.ROOT/'var'
        output.exists.return_value=invalid_output
        args=SimpleNamespace(material876=mode,output=output,setup_doc=Path('never-read-synthetic-setup'))
        original=self.source.read_bytes();calls={}
        def bytes_for(path):
            calls[path]=calls.get(path,0)+1
            if path==self.source:return original
            return b'changed' if changed and calls[path]>1 else b'public source placeholder'
        result_rows=self.expected if mode else d.EXPECTED
        with patch.object(d.argparse.ArgumentParser,'parse_args',return_value=args), \
             patch.object(d,'load_credentials',return_value={'synthetic_private':'never-log-marker'}) as credentials, \
             patch.object(d,'run_fixed_query',return_value={'tabular_rows':copy.deepcopy(result_rows),'console_logged_out':logout},
                          side_effect=RuntimeError('never-log-marker') if error else None) as run, \
             patch.object(d.subprocess,'check_output',return_value='synthetic-head\n'), \
             patch.object(Path,'read_bytes',bytes_for),patch('sys.stdout',io.StringIO()) as stdout, \
             patch('sys.stderr',io.StringIO()):
            if invalid_output:
                with self.assertRaises(SystemExit):d.main()
                credentials.assert_not_called();run.assert_not_called();output.write_text.assert_not_called()
                return None
            code=d.main()
        credentials.assert_called_once_with(args.setup_doc)
        query=self.query if mode else d.QUERY
        run.assert_called_once_with({'synthetic_private':'never-log-marker'},query,allowed_queries=(query,))
        report=json.loads(output.write_text.call_args.args[0])
        self.assertNotIn('never-log-marker',stdout.getvalue()+output.write_text.call_args.args[0])
        return code,report

    def test_mock_cli_uses_only_selected_query_and_preserves_default_source_set(self):
        base_paths={'tools/check_enchant_configuration.py','tools/owned_console_query.py',
            'tools/check_starter_reward_save.py','tools/check_inventory_save.py',
            'docs/evidence/t790-enchant-acquisition.json','docs/evidence/t790-equipment-upgrade-source.json'}
        for mode in (False,True):
            code,r=self.memory_main(mode=mode)
            self.assertEqual(code,0);self.assertTrue(r['complete'])
            self.assertIs(r['read_only'],True);self.assertIs(r['actual_game_server'],False)
            self.assertEqual(r['fields'],self.fields if mode else d.RESULT_FIELDS)
            self.assertEqual(r['expected_original'],self.expected if mode else d.EXPECTED)
            self.assertEqual(set(r),{'read_only','actual_game_server','source_commit','source_sha256',
                'observed_at_utc','query','fields','expected_original','complete','console_logged_out',
                'limits','rows','diagnostic','source_hashes_stable'})
            expected=base_paths|({'docs/evidence/t1157-refined-attack-source/source-evidence03.json',
                'docs/evidence/t1157-refined-attack-source/checks01.json','docs/tasks/T1157-refined-attack-source.md',
                'docs/tasks/T1158-refined-attack-shared-contract.md','tests/unit/test_refined_attack_configuration.py',
                'docs/tasks/T1161-refined-attack-config.md'} if mode else set())
            self.assertEqual(set(r['source_sha256']),expected)

    def test_mock_cli_logout_source_drift_or_error_never_complete(self):
        for values in ({'logout':1},{'logout':False},{'changed':True},{'error':True}):
            with self.subTest(values=values):
                code,r=self.memory_main(mode=True,**values)
                self.assertEqual(code,1);self.assertIs(r['complete'],False)
                if values.get('error'):self.assertEqual(r['error_type'],'RuntimeError')
        self.memory_main(mode=True,invalid_output=True)

    def test_cli_flag_is_explicit_and_not_an_arbitrary_query_or_material(self):
        parser=d.argparse.ArgumentParser()
        parser.add_argument('--material876',action='store_true')
        self.assertFalse(parser.parse_args([]).material876)
        self.assertTrue(parser.parse_args(['--material876']).material876)
        # The actual main exposes only the same boolean mode; no SQL/id parameter.
        import ast
        tree=ast.parse(Path(d.__file__).read_text())
        main=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main')
        args=[n.args[0].value for n in ast.walk(main) if isinstance(n,ast.Call)
              and isinstance(n.func,ast.Attribute) and n.func.attr=='add_argument']
        self.assertEqual(args,['--setup-doc','--output','--material876','--material877','--material878','--material879','--material880','--material881'])


if __name__=='__main__':unittest.main()
