"""Synthetic reports/raw backed by real models; all external operations mocked."""
import _paths
from copy import deepcopy
from contextlib import redirect_stdout
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest
from unittest.mock import patch

import check_enchant_result_save as m
import test_refined_attack_live as live
import test_refined_attack_assets as assets_fixture

HELPERS=m._refined_helpers()


def sha(data):return hashlib.sha256(data).hexdigest()
def dump(path,value):path.write_text(json.dumps(value)+'\n')
def request(path,body=None):return dict(path=path,body=body or {},http_status=200)
def snap(label,s):return dict(step=label,state=deepcopy(s))
def terminal(s):
    return dict(epoch=s['epoch']+1,phase='offline',ready=False,connected=False,world=None,latest=[],pending=None,
        transport=dict(zone_connections=0,last_close=dict(epoch=s['epoch'],complete=True,roles=['login','manager','zone'])))
def report(mode,states,records,requests,source):
    return dict(mode=mode,refined_attack_mode='acquisition'if mode=='acquire'else mode,
        status='observed_refined_'+mode+'_requires_root_review',actual_game_server=True,
        synthetic_events=False,source_hashes_stable=True,ended_offline=True,normal_close_verified=True,
        refined_attack_observed=True,errors=[],steps=states,refined_attack_receipts=records,requests=requests,
        source_sha256={'gateway/fixture.py':sha(source.read_bytes())},terminal_state=terminal(states[-1]['state']))
def seal(folder,r,rows,status):
    folder.mkdir(parents=True,exist_ok=True)
    raw=b''.join((json.dumps(x)+'\n').encode()for x in rows);(folder/'packets.ndjson').write_bytes(raw)
    r['raw_sha256']=sha(raw);dump(folder/'report.json',r)
    dump(folder/'root-audit.json',dict(status=status,report_sha256=sha((folder/'report.json').read_bytes()),raw_sha256=sha(raw)))


def fixture(root,count=10,hole=None):
    source=root/'gateway/fixture.py';source.parent.mkdir(parents=True,exist_ok=True);source.write_text('# synthetic execution source\n')
    initial=live.fresh(prepared=False,count=count);initial['bridge_ms']=100000
    if hole is not None:del initial['world']['inventory']['pocket'][str(hole)]
    initial['packet_counts']={'zone:send:100':1,'zone:send:105':1}
    before=assets_fixture.purchase_before(initial);after,buy=assets_fixture.purchased(before)
    after['packet_counts']['zone:send:157']=1;buy['after']=deepcopy(after)
    quote,row=live.d.reviewed_quote(before['shop_session']['catalog'],201)
    body=dict(epoch=before['epoch'],npc_key='5:6',expected_resource=33,revision=2,slot=0,expected=quote,request_id=buy['receipt']['request_id'])
    slot=buy['receipt']['slot'];item=after['world']['inventory']['pocket'][str(slot)]
    rows=[dict(epoch=after['epoch'],received_ms=before['bridge_ms']+1,data=live.encode(item).hex()),
          dict(epoch=after['epoch'],received_ms=before['bridge_ms']+2,data=(b'\xbe'+after['world']['player']['gold'].to_bytes(4,'little')).hex())]
    final=deepcopy(after);final['bridge_ms']+=1;final['shop_session']['catalog']=None
    auth=[request('/api/login'),request('/api/characters/select',dict(slot=0,name='arlen1707'))]
    acq=report('acquire',[snap('refined_fresh',initial),snap('refined_purchase_confirmed',after),snap('refined_before_close',final)],[buy],
        auth+[request('/api/shop/open'),request('/api/shop/close'),request('/api/shop/open'),request('/api/shop/buy',body),request('/api/shop/close'),request('/api/logout')],source)
    afolder=root/'var/acquire';seal(afolder,acq,rows,'root_acquisition_verified')
    fresh=deepcopy(final);fresh['bridge_ms']+=1000;fresh['epoch']+=2;fresh['entry_generation']+=2
    fresh['world']['map_collision'].update(epoch=fresh['epoch'],entry_generation=fresh['entry_generation'])
    fresh['packet_counts']={'zone:send:100':1,'zone:send:105':1};fresh['world']['shop_operation']=None
    confirmed,body,rows=live.transact(fresh)
    rec=dict(kind='enchant',before=deepcopy(fresh),after=deepcopy(confirmed),receipt=deepcopy(confirmed['world']['inventory_operation']))
    reloaded=deepcopy(confirmed);reloaded['bridge_ms']+=1
    pre=deepcopy(reloaded);pre['bridge_ms']+=1
    recovered=deepcopy(pre);recovered['bridge_ms']+=1000;recovered['epoch']+=1;recovered['entry_generation']+=1
    recovered['world']['map_collision'].update(epoch=recovered['epoch'],entry_generation=recovered['entry_generation'])
    recovered['world']['inventory_operation']=None;recovered['packet_counts']={'zone:send:100':1,'zone:send:105':1}
    final=deepcopy(recovered);final['bridge_ms']+=1
    states=[snap(label,s)for label,s in [('refined_fresh',fresh),('refined_before_enchant',fresh),('refined_enchant_confirmed',confirmed),
        ('refined_reloaded',reloaded),('refined_before_resync',pre),('refined_recovered',recovered),('refined_before_close',final)]]
    r=report('prepared',states,[rec],auth+[request('/api/inventory/enchant',body),request('/api/resync',{'epoch':pre['epoch']}),request('/api/logout')],source)
    r['refined_enchant_proof']=live.d.refined_enchant_proof(fresh,confirmed,body,rows)
    r['acquisition_fresh_mapping']=dict(reference=dict(report_path='var/acquire/report.json',report_sha256=sha((afolder/'report.json').read_bytes()),audit_sha256=sha((afolder/'root-audit.json').read_bytes())),before_epoch=acq['steps'][-1]['state']['epoch'],fresh_epoch=fresh['epoch'])
    folder=root/'var/prepared';seal(folder,r,rows,'root_prepared_enchant_verified')
    return folder/'report.json',r,rows


class RefinedSaveTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name).resolve()
        self.root_patch=patch.object(m,'ROOT',self.root);self.root_patch.start()
        self.helpers=patch.object(m,'_refined_helpers',return_value=HELPERS);self.helpers.start()
    def tearDown(self):self.helpers.stop();self.root_patch.stop();self.temp.cleanup()
    def expected(self,path):return m.refined_expectation(path)[0]
    def reseal(self,path,r,rows):seal(path.parent,r,rows,'root_prepared_enchant_verified')

    def test_fixed_query_41_owned_numeric_columns_and_original_archived_text(self):
        self.assertEqual(len(m.REFINED_COLUMNS),41)
        self.assertEqual(m.REFINED_ALLOWED_QUERIES,(m.REFINED_QUERY,))
        self.assertEqual(sha(m.REFINED_QUERY.encode()),'1dc81ee82f44a9ea72ec4c4d790f4939cfe51fe12c1d36109563f8330d98210a')
        self.assertEqual(len(m.REFINED_QUERY.encode()),5167)
        self.assertEqual(set(re.findall(r'gamedata\.(\w+)',m.REFINED_QUERY)),{'u_hero','u_item'})
        self.assertEqual(set(re.findall(r'i.item_idx=(\d+)',m.REFINED_QUERY)),{'8593','876','201'})
        self.assertNotRegex(m.REFINED_QUERY,r'socket_(?:type|num)\s*=')

    def test_real_models_dynamic_first_empty_stack_consumption_and_complete41(self):
        path,r,rows=fixture(self.root,count=1);e=self.expected(path)
        self.assertEqual(e[m.REFINED_COLUMNS.index('item201.socket_num')],19)
        self.assertEqual(e[m.REFINED_COLUMNS.index('item876.rows')],0)
        actual=[7720000000000000000 if v is None else v for v in e]
        self.assertTrue(m.refined_matching_rows([actual],e))
        self.assertTrue(all(self.root.joinpath(k).is_file()for k in m.refined_expectation(path)[2]))
        path,_,_=fixture(self.root,count=10,hole=5);e=self.expected(path)
        self.assertEqual(e[m.REFINED_COLUMNS.index('item201.socket_num')],5)
        self.assertEqual(e[m.REFINED_COLUMNS.index('item876.count')],9)

    def test_absent_scroll_has_exact_sentinels_and_query_remains_fixed(self):
        path,_,_=fixture(self.root,hole=1);e=self.expected(path)
        start=m.REFINED_COLUMNS.index('item8593.rows')
        self.assertEqual(e[start:start+12],[0,0]+[-1]*10)
        self.assertEqual(e[m.REFINED_COLUMNS.index('item201.socket_num')],1)

    def test_strict_rows_types_duplicates_socket_fields_and_serial_rules(self):
        path,r,rows=fixture(self.root);e=self.expected(path);good=[99 if x is None else x for x in e]
        for bad in ([],[good,good],[good[:-1]],[[True]+good[1:]],[[1.0]+good[1:]]):self.assertFalse(m.refined_matching_rows(bad,e))
        for field,value in [('item876.serial',1),('item8593.serial',2),('item201.serial',0),('item201.socket_num',23),('item201.rows',2),('item876.count',8),('carried_gold',1)]:
            bad=good.copy();bad[m.REFINED_COLUMNS.index(field)]=value
            with self.subTest(field=field):self.assertFalse(m.refined_matching_rows([bad],e))

    def test_missing_wrong_order_late_or_duplicate_raw_refused(self):
        path,r,rows=fixture(self.root)
        cases=[rows[:2],list(reversed(rows)),rows+[deepcopy(rows[-1])]]
        late=deepcopy(rows);late[1]['epoch']+=1;cases.append(late)
        wrong=deepcopy(rows);wrong[1]['data']='c40200';cases.append(wrong)
        for raw in cases:
            self.reseal(path,r,raw)
            with self.subTest(raw=raw),self.assertRaises((ValueError,AssertionError)):self.expected(path)

    def test_report_flags_business_and_current_receipt_requirements(self):
        path,base,rows=fixture(self.root)
        edits=[lambda r:r.update(actual_game_server=1),lambda r:r.update(status='failed'),
               lambda r:r['requests'].insert(2,request('/api/move')),
               lambda r:r['refined_attack_receipts'][0]['receipt'].update(status='unconfirmed'),
               lambda r:r['refined_attack_receipts'][0]['after'].update(epoch=999),
               lambda r:r['terminal_state']['transport']['last_close'].update(complete=False),
               lambda r:next(x['state']for x in r['steps']if x['step']=='refined_reloaded')['packet_counts'].update({'zone:send:195':2}),
               lambda r:r['acquisition_fresh_mapping']['reference'].update(report_path='../elsewhere/report.json')]
        for edit in edits:
            r=deepcopy(base);edit(r);self.reseal(path,r,rows)
            with self.subTest(edit=edit),self.assertRaises((ValueError,AssertionError)):self.expected(path)

    def test_root_audits_and_source_drift_rejected_before_credentials(self):
        path,r,rows=fixture(self.root)
        audit=json.loads(path.with_name('root-audit.json').read_text());audit['status']='root_acquisition_verified';dump(path.with_name('root-audit.json'),audit)
        argv=['check','--material876','--setup-doc','NEVER-READ','--report',str(path),'--output',str(self.root/'var/no-result.json')]
        with patch.object(sys,'argv',argv),patch.object(m,'load_credentials')as credentials,patch.object(m,'run_fixed_query')as query,patch.object(m,'refined_offline')as offline,self.assertRaises(ValueError):m.main()
        credentials.assert_not_called();query.assert_not_called();offline.assert_not_called()
        self.reseal(path,r,rows);(self.root/'gateway/fixture.py').write_text('# changed\n')
        with self.assertRaises(ValueError):self.expected(path)

    def run_main(self,*,failure=False,drift=False):
        path,r,rows=fixture(self.root);e=self.expected(path);saved=[]
        def query(*args,**kwargs):
            self.assertEqual(args[1],m.REFINED_QUERY);self.assertEqual(kwargs,{'allowed_queries':m.REFINED_ALLOWED_QUERIES})
            if drift:path.with_name('packets.ndjson').write_text('[]\n')
            if failure:raise RuntimeError('SECRET must not appear')
            return dict(tabular_rows=[[123 if v is None else v for v in e]],console_logged_out=True)
        out=self.root/'var/result.json';argv=['check','--material876','--setup-doc','NEVER-READ','--report',str(path),'--output',str(out)]
        with patch.object(sys,'argv',argv),patch.object(m,'load_credentials',return_value={'mock':True})as credentials,patch.object(m,'run_fixed_query',side_effect=query)as run,patch.object(m,'refined_offline')as offline,patch.object(m,'_refined_source_hashes',return_value={'mock':'sha'}),patch.object(m.subprocess,'check_output',return_value='synthetic-head\n'),redirect_stdout(io.StringIO()):
            code=m.main();saved=json.loads(out.read_text())
        self.assertEqual(credentials.call_count,1);self.assertEqual(run.call_count,1);self.assertEqual(offline.call_count,2)
        return code,saved

    def test_main_one_mock_query_complete_and_selected_read(self):
        code,saved=self.run_main();self.assertEqual(code,0);self.assertTrue(saved['complete']);self.assertTrue(saved['serial_rule_matches'])
        self.assertFalse(saved['actual_game_server']);self.assertEqual(len(saved['selected_new_read']),41)

    def test_main_exception_deidentified_and_final_offline(self):
        code,saved=self.run_main(failure=True);self.assertEqual(code,1);self.assertEqual(saved['error_type'],'RuntimeError')
        self.assertNotIn('SECRET',json.dumps(saved));self.assertFalse(saved['complete'])

    def test_main_evidence_change_cannot_claim_complete(self):
        code,saved=self.run_main(drift=True);self.assertEqual(code,1);self.assertFalse(saved['evidence_stable']);self.assertIn('rows',saved)

    def test_help_and_mutually_exclusive_modes_have_zero_external_calls(self):
        for args in (['--help'],['--material876','--material311']):
            with patch.object(sys,'argv',['check',*args]),patch.object(m,'load_credentials')as c,patch.object(m,'run_fixed_query')as q,redirect_stdout(io.StringIO()),self.assertRaises(SystemExit):m.main()
            c.assert_not_called();q.assert_not_called()


if __name__=='__main__':unittest.main()
