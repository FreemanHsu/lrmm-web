"""In-memory traces. No file reads, profile, installation or browser."""
import csv
import io
import json
from copy import deepcopy
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from . import table
from .checks import audit
from .test_traceaudit import fixture
from .. import report


def sample():
    data,log=fixture()
    for r in data['metrics']:
        r.update(phase='chase',at=0)
    files={'samples.jsonl':json.dumps(data),'network.jsonl':'\n'.join(map(json.dumps,log))}

    class Memory:
        def __truediv__(self,name):
            return SimpleNamespace(read_text=lambda:files[name])

    source=report.summary(Memory())
    source.update(mode='pair',trial=1,issues=['document.hidden not observed'],reconnect_ms=[225,225])
    trace=audit(data,log,'pair')
    trace.update(mode='pair',trial=1,folder='private-sample-A',separate=source['issues'],
                 formal_issues=[],ready=source['ready'],second_frame=source['second_frame'],
                 gaps=[],position_rate=source['position_rate'])
    return trace,source


class Table(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sample=sample()

    def setUp(self):
        self.identity=dict(chrome='159.0.8154.112',chrome_args=table.FIXED,
                           screen=dict(width=1920,height=1080,dpr=1),platform='private-platform')
        self.traces={}
        self.original=dict(identity=self.identity,package=table.lab.PINS['base2'],rounds=[],issues=[])
        for mode,n in table.ORDER:
            trace,source=deepcopy(self.sample)
            source.update(mode=mode,trial=n,presence={'3/0/0' if mode=='solo' else '3/1/3':601})
            trace.update(mode=mode,trial=n,folder='private-'+mode+str(n))
            self.traces[mode,n]=trace
            self.original['rounds'].append(source)
            self.original['issues'].append([mode,n,source['issues'][0]])

    def export(self):
        paths=list(reversed(table.ORDER))
        with patch.object(table,'inspect',side_effect=lambda p,n:(self.traces[p],self.identity)), \
                patch.object(table.compare,'collect',return_value=self.original) as collect:
            text,code=table.table(paths,'base2')
            collect.assert_called_once_with(paths,'base2')
        self.assertNotIn('private-',text)
        return list(csv.DictReader(io.StringIO(text),delimiter='\t')),code

    def test_six_sorted_rows(self):
        rows,code=self.export()
        self.assertEqual(code,0)
        self.assertEqual(len({r['run_id'] for r in rows}),6)
        self.assertEqual([(r['mode'],int(r['trial'])) for r in rows],table.ORDER)
        r=rows[0]
        self.assertEqual(r['sample_status'],'正式轮')
        self.assertEqual(r['separate_background'],'document.hidden not observed')
        self.assertEqual([r['target_41'],r['target_77']],['301','300'])
        self.assertEqual(r['manual_checks'],'0')
        self.assertEqual(r['usable_p95_ms'],'50')
        self.assertEqual(r['second_frame_max_ms'],'31')
        self.assertEqual(r['reconnect_2_check_ms'],'225')
        self.assertEqual(r['chase_dom_connected_last'],'900')
        self.assertEqual(r['chase_http_max'],'0')
        self.assertEqual(r['all_sse_first'],'1')
        self.assertEqual(r['all_listeners_last'],'314')
        self.assertEqual(r['all_nodes_max'],'800')
        self.assertEqual(r['all_http_event_peak'],'1')

    def test_failed_refresh_and_review_remain_visible(self):
        issue='60 Hz not confirmed'
        self.original['rounds'][0]['ready']['p50']=13.9
        self.traces['solo',1]['formal_issues']=[issue]
        self.original['issues'].append(['solo',1,issue])
        self.traces['pair',2]['review']=['sparse movement']
        rows,code=self.export()
        self.assertEqual(code,2)
        self.assertEqual(rows[0]['sample_status'],'未达标')
        self.assertIn(issue,rows[0]['formal_issues'])
        self.assertEqual(rows[4]['sample_status'],'待复核')
        self.assertEqual(rows[4]['trace_review'],'sparse movement')

    def test_historical_configuration(self):
        self.identity['chrome_args']=table.DEFAULT
        rows,code=self.export()
        self.assertEqual(code,2)
        self.assertTrue(all(r['sample_status']=='历史对照' for r in rows))

    def test_no_raw_unknown_alert(self):
        issue='=private-rule\tprivate-user\n'
        self.original['issues'].append(['pair',3,issue])
        self.traces['pair',3]['formal_issues']=[issue]
        rows,code=self.export()
        self.assertEqual(code,2)
        self.assertIn('redacted',rows[-1]['formal_issues'])

    def test_refuse_missing_duplicate_and_mismatch(self):
        for paths in (table.ORDER[:5],table.ORDER[:5]+[table.ORDER[0]]):
            with self.assertRaises(ValueError):
                table.table(paths,'base2')
        self.original['rounds'][0]['reconnect_ms']=[225,221]
        with self.assertRaises(AssertionError):
            self.export()

    def test_reject_bad_number(self):
        self.traces['pair',3]['metrics']['http']['max']=float('nan')
        with self.assertRaises(ValueError):
            self.export()
