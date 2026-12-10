"""Fixed877 configuration checks; all console/credential/output calls mocked."""
import _paths
import copy
import hashlib
import importlib
import io
import itertools
import json
import re
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import check_enchant_configuration as d


class RefinedEvasionConfigurationTests(unittest.TestCase):
    def setUp(self):
        self.source,self.query,self.fields,self.expected=d.configuration(material877=True)

    def test_original_complete_49_fields_and_unique_effect(self):
        original=json.loads(self.source.read_bytes())
        self.assertEqual(hashlib.sha256(self.source.read_bytes()).hexdigest(),
                         '5226fe7116f7591c35ccde44c08181cf7d21996373ac56d73446004afc9878b1')
        by_id={r['item']:r['fields'] for r in original['item_rows']}
        self.assertEqual(self.expected,[[int(by_id[i][f])for f in d.FIELDS]+[1,1,3,1,2]for i in (201,877,5910)])
        self.assertEqual(len(original['effects']['877']),1)
        self.assertEqual(original['effects']['877'][0][1],['877','物品名字','3','1','2','暂无'])
        self.assertEqual(self.fields[:49],list(d.FIELDS))
        self.assertEqual(self.fields[49:],['item_count','effect877_count','effect877_type','effect877_sub_type','effect877_value'])
        self.assertEqual(len(set(self.fields)),54)
        self.expected[0][1]=-1
        self.assertEqual(d.configuration(material877=True)[3][0][1],5000)

    def test_query_only_fixed_readonly_configuration_and_bounded_rows(self):
        q=self.query
        self.assertEqual(q,d.QUERY.replace('e.item_idx=875','e.item_idx=877').replace('IN (201,875,5910)','IN (201,877,5910)'))
        self.assertTrue(q.startswith('SELECT '));self.assertTrue(q.endswith('ORDER BY i.idx LIMIT 4;'))
        self.assertEqual(q.count(';'),1);self.assertEqual(q.count('e.item_idx=877'),4)
        self.assertEqual(set(re.findall(r'FROM (S_Data\.\w+)',q)),{'S_Data.s_item','S_Data.s_ItemEffectiveData'})
        self.assertNotRegex(q,r'\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|REPLACE|INTO|UNION|CALL|SET)\b')
        self.assertNotRegex(q,r'[\r\n\0]');self.assertNotIn('SELECT *',q)
        depth,columns=0,1
        for char in q[7:q.rindex(' FROM S_Data.s_item i')]:
            if char=='(':depth+=1
            elif char==')':depth-=1
            elif char==',' and depth==0:columns+=1
        self.assertEqual((depth,columns),(0,54))

    def test_result_requires_all_fields_true_ints_unique_identities_not_sort_order(self):
        for order in itertools.permutations(self.expected):
            self.assertTrue(d.classify_rows(list(order),self.expected))
        for rows in ([],self.expected[:2],self.expected+[self.expected[0]],
                     [self.expected[0]]*3,[tuple(r)for r in self.expected],
                     [self.expected[0][:-1],*self.expected[1:]]):
            self.assertFalse(d.classify_rows(rows,self.expected))
        # Every returned column is required; no absent config, duplicate count,
        # wrong effect, boolean or numeric-string can masquerade as exact data.
        for column in range(54):
            for bad in (self.expected[1][column]+1,None,True,str(self.expected[1][column])):
                rows=copy.deepcopy(self.expected);rows[1][column]=bad
                with self.subTest(column=column,bad=bad):self.assertFalse(d.classify_rows(rows,self.expected))
        self.assertFalse(d.classify_rows(self.expected))
        self.assertFalse(d.classify_rows(d.configuration(material876=True)[3],self.expected))

    def test_old_modes_work_when877_evidence_is_absent_and_bad_hash_never_falls_back(self):
        old_default=d.configuration();old_attack=d.configuration(material876=True)
        read=Path.read_bytes
        def missing(path):
            if path==self.source:raise FileNotFoundError('Optional877 absent')
            return read(path)
        with patch.object(Path,'read_bytes',missing), \
             patch.object(d,'load_credentials',side_effect=AssertionError('No credentials')), \
             patch.object(d,'run_fixed_query',side_effect=AssertionError('No console')):
            importlib.reload(d)
            self.assertEqual(d.configuration(),old_default)
            self.assertEqual(d.configuration(material876=True),old_attack)
            with self.assertRaises(FileNotFoundError):d.configuration(material877=True)
        with patch.object(Path,'read_bytes',return_value=b'changed source'):
            with self.assertRaisesRegex(ValueError,'evidence changed'):d.configuration(material877=True)
        self.assertEqual(hashlib.sha256(d.QUERY.encode()).hexdigest(),'87245c6e1db72caf5f617a3b31bd64cff6b7212fd3ebe875331bb5401e00f407')

    def test_keyword_modes_are_bool_exclusive_and_not_arbitrary_input(self):
        with self.assertRaises(ValueError):d.configuration(material876=True,material877=True)
        for name in ('material876','material877'):
            for value in (0,1,None,'877',877,0.0):
                with self.subTest(name=name,value=value),self.assertRaises(ValueError):d.configuration(**{name:value})
        for kw in ({'material':877},{'query':'SELECT 1'},{'item':878}):
            with self.assertRaises(TypeError):d.configuration(**kw)

    def run_main(self,*,rows=None,logout=True,error=False,drift=False):
        output=d.ROOT/'var/t1187-memory-only.json'
        args=['check_enchant_configuration','--setup-doc','never-read-synthetic-setup',
              '--output',str(output),'--material877']
        calls={};read=Path.read_bytes
        def maybe_changed(path):
            calls[path]=calls.get(path,0)+1
            raw=read(path)
            return raw+b' drift' if drift and path==Path(d.__file__) and calls[path]>1 else raw
        with patch.object(sys,'argv',args), \
             patch.object(d,'load_credentials',return_value={'synthetic':'private-marker'}) as credentials, \
             patch.object(d,'run_fixed_query',return_value={'tabular_rows':copy.deepcopy(self.expected if rows is None else rows),
                         'console_logged_out':logout},side_effect=RuntimeError('private-marker')if error else None)as query, \
             patch.object(d.subprocess,'check_output',return_value='synthetic-head\n'), \
             patch.object(Path,'read_bytes',maybe_changed),patch.object(Path,'write_text')as write, \
             patch('sys.stdout',io.StringIO())as stdout:
            code=d.main()
        credentials.assert_called_once_with(Path('never-read-synthetic-setup'))
        query.assert_called_once_with({'synthetic':'private-marker'},self.query,allowed_queries=(self.query,))
        write.assert_called_once();serialized=write.call_args.args[0]
        self.assertNotIn('private-marker',serialized+stdout.getvalue())
        return code,json.loads(serialized)

    def test_real_cli_parser_selects_only877_single_console_call_and_frozen_report(self):
        code,r=self.run_main();self.assertEqual(code,0);self.assertIs(r['complete'],True)
        self.assertEqual(r['query'],self.query);self.assertEqual(r['fields'],self.fields)
        self.assertEqual(r['expected_original'],self.expected)
        self.assertIs(r['read_only'],True);self.assertIs(r['actual_game_server'],False)
        self.assertIn(self.source.relative_to(d.ROOT).as_posix(),r['source_sha256'])
        self.assertIn('tests/unit/test_refined_evasion_configuration.py',r['source_sha256'])
        self.assertNotIn(d.REFINED_SOURCE.relative_to(d.ROOT).as_posix(),r['source_sha256'])
        self.assertEqual(set(r),{'read_only','actual_game_server','source_commit','source_sha256','observed_at_utc',
            'query','fields','expected_original','complete','console_logged_out','limits','rows','diagnostic','source_hashes_stable'})

    def test_result_logout_drift_and_exception_fail_without_retry(self):
        for kwargs in ({'rows':self.expected[:2]},{'logout':False},{'logout':1},{'drift':True},{'error':True}):
            with self.subTest(kwargs=kwargs):
                code,r=self.run_main(**kwargs);self.assertEqual(code,1);self.assertIs(r['complete'],False)
                if kwargs.get('error'):self.assertEqual(r['error_type'],'RuntimeError')

    def test_real_cli_rejects_dual_or_arbitrary_modes_before_credentials(self):
        base=['check_enchant_configuration','--setup-doc','never-read','--output',str(d.ROOT/'var/t1187-memory-only.json')]
        for extra in (['--material876','--material877'],['--material','878'],['--query','SELECT 1'],['--material877','877']):
            with patch.object(sys,'argv',base+extra),patch.object(d,'load_credentials')as credentials, \
                 patch.object(d,'run_fixed_query')as query,patch.object(Path,'write_text')as write,patch('sys.stderr',io.StringIO()):
                with self.assertRaises(SystemExit)as caught:d.main()
                self.assertEqual(caught.exception.code,2)
                credentials.assert_not_called();query.assert_not_called();write.assert_not_called()


if __name__=='__main__':unittest.main()
