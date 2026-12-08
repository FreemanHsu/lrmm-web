"""T830 synthetic IN-MEMORY contract cases only; no live report/SQL/credentials."""
import copy
import contextlib
import hashlib
import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
import check_enchant_result_save as m


def fixture(branches=(1,)):
    """Minimal synthetic T828 schema, never written or presented as actual evidence."""
    item=m._option_item
    pocket={str(i):item(i,1000+i) for i in range(18)}
    pocket.update({'12':item(12,201,level=1),'13':item(13,311),'14':item(14,201,level=1)})
    gold=12345; steps=[]; receipts={};proofs={};requests=[];attempts=[];ledger=[]
    r=dict(status='observed_option_upgrade_confirmed_requires_root_asset_review',actual_game_server=True,
        synthetic_events=False,ended_offline=True,normal_close_verified=True,source_hashes_stable=True,
        errors=[],fully_accepted=False,random_attempt_limit=4,steps=steps,receipts=receipts,raw_proofs=proofs,
        requests=requests,random_attempts=attempts,carried_gold_ledger=ledger,
        historical_bank_reference=dict(stored_gold=4196989900,freshly_observed=False,no_bank_requests=True))
    def snapshot(label,epoch=10,t=1):
        s=dict(epoch=epoch,ready=True,phase='online',bridge_ms=t,world=dict(player=dict(name='1707120702',type=0,gold=gold),inventory=dict(pocket=copy.deepcopy(pocket),equipment={})))
        steps.append(dict(step=label,state=s));return s
    def request(path,body=None):requests.append(dict(path=path,body=body or {},http_status=200))
    def raw(data,t):return dict(epoch=10,received_ms=t,data=data.hex(),synthetic_unit_test=True)
    for path in ('/api/login','/api/characters/select','/api/logout','/api/shop/open','/api/shop/close'):
        for _ in range(2):request(path,dict(slot=2,name='1707120702') if path=='/api/characters/select' else {})
    request('/api/resync')
    r['initial_assets']=copy.deepcopy(snapshot('initial_assets')['world'])
    snapshot('fresh_entry');snapshot('before_buy_319_batch4',t=2)
    r.update(protected_existing201=copy.deepcopy(pocket['12']),upgrade_target=copy.deepcopy(pocket['14']))
    request('/api/shop/buy',dict(epoch=10,request_id='synthetic-buy',expected_resource=77,
        expected=dict(resource=319,kind=2,quantity=4,base_price=0,total=0,tax_ratio=100,profile_id='ordinary-319-v1')))
    receipts['buy_result_319_batch4']=dict(kind='shop_purchase',status='confirmed',profile_id='ordinary-319-v1',
        request_id='synthetic-buy',item=319,slot=18,quantity=4,unit_price=0,total_price=0,gold_before=gold,
        expected_gold_after=gold,inventory_observed=True,gold_observed=True,gold_received=True,epoch=10,npc_resource=77)
    pocket['18']=item(18,319,4)
    proofs['buy_319_batch4']=dict(goldBE=[raw(b'\xbe'+gold.to_bytes(4,'little'),3)],slot85_18=[raw(m._option_delta(18,pocket['18']),3)])
    snapshot('buy_confirmed_319_batch4',t=4)
    for n,code in enumerate(branches,1):
        label='upgrade_'+str(n);rid='synthetic-'+str(n)
        snapshot('upgrade_trial_'+str(n)+'_full_before',t=n*10);snapshot('before_'+label,t=n*10+1)
        material=copy.deepcopy(pocket['18']);target=copy.deepcopy(pocket['14'])
        remaining=dict(material,count=material['count']-1)if material['count']>1 else None
        after={1:dict(target,option_level=2),2:target,3:None,4:dict(target,option=0,option_level=0)}[code]
        request('/api/inventory/enchant',dict(epoch=10,request_id=rid,material_slot=18,expected_material=material,target_slot=14,expected_target=target))
        attempts.append(dict(attempt=n,branch=code,request_id=rid,target_before=target,target_after=after,
            material_before=material,material_after=remaining,raw_proof_label=label))
        receipts[label+'_result']=dict(kind='enchant_item',status='confirmed',request_id=rid,
            profile_id='ordinary-option-upgrade-319-v1',material_slot=18,target_slot=14,material=material,target=target,
            expected_after=dict(material=remaining,target=after),observed=dict(material=True,target=True,result=dict(result=code,target_slot=14 if code==1 else None)))
        proofs[label]=dict(slot85_18=[raw(m._option_delta(18,remaining),n*10+2)],
            slot85_14=[raw(m._option_delta(14,after),n*10+3)],
            enchantC4=[raw(bytes((196,1,0,14))if code==1 else bytes((196,code,0)),n*10+2.5)])
        for slot,row in ((18,remaining),(14,after)):
            if row is None:pocket.pop(str(slot))
            else:pocket[str(slot)]=copy.deepcopy(row)
        snapshot(label+'_confirmed',t=n*10+4)
    observed=sorted(set(branches));last=branches[-1]
    r.update(observed_random_branches=observed,missing_random_branches=sorted(set((1,2,3,4))-set(observed)),
        remaining319=copy.deepcopy(pocket.get('18')),stop_reason={1:'target_upgraded_to_level2',2:'four_attempt_limit',3:'target_destroyed',4:'target_property_cleared'}[last])
    for label,epoch in (('recovered',11),('relogged',13),('final_assets',13)):
        snapshot(label,epoch,100);ledger.append(dict(phase=label,epoch=epoch,initial=gold,carried=gold,purchase_cost=0,expected=gold))
    def terminal(closed):return dict(epoch=closed+1,phase='offline',ready=False,world=None,connected=False,latest=[],transport=dict(zone_connections=0,last_close=dict(complete=True,epoch=closed)))
    r['completed_logouts']=[terminal(11)];r['terminal_state']=terminal(13)
    r['action_budget']={p:sum(q['path']==p for q in requests)for p in ('/api/login','/api/characters/select','/api/logout','/api/move','/api/shop/open','/api/shop/close','/api/shop/buy','/api/inventory/enchant','/api/resync')}
    return r


class OptionSaveTests(unittest.TestCase):
    def test_fixed_query_owner_slots_dimensions_and_bound(self):
        self.assertEqual(len(m.OPTION_COLUMNS),50)
        self.assertLessEqual(len(m.OPTION_QUERY.encode()),12000)
        self.assertEqual(m.OPTION_ALLOWED_QUERIES,(m.OPTION_QUERY,))
        self.assertEqual(m.OPTION_QUERY.count(';'),1)
        self.assertTrue(m.OPTION_QUERY.startswith('SELECT '))
        for phrase in ('h.id_idx=1','h.hero_order=2',"BINARY h.name=BINARY '1707120702'",'LIMIT 2;'):
            self.assertIn(phrase,m.OPTION_QUERY)
        import re
        self.assertEqual(set(re.findall(r'socket_num=(\d+)',m.OPTION_QUERY)),{'12','13','14','18'})
        self.assertEqual(set(re.findall(r'i.item_idx=(\d+)',m.OPTION_QUERY)),{'201','311','319'})

    def test_four_branches_all_finite_lengths_and_serial_rules(self):
        for last in (1,3,4):
            for n in range(1,5):
                r=fixture((2,)*(n-1)+(last,));e=m.option_expectation(r)
                row=[999 if v is None else v for v in e];row[6]=0
                self.assertTrue(m.option_matching_rows([row],e))
                self.assertEqual(m.option_serial_columns(e),[16]if last==3 else [16,34])
                if last==3:self.assertEqual(e[26:35],[0]+[-1]*8)
                if n==4:self.assertEqual(e[35:44],[0]+[-1]*8)
                for slot in (13,18):
                    col=m.OPTION_COLUMNS.index('slot'+str(slot)+'.serial')
                    if e[col]==0:
                        bad=row.copy();bad[col]=1;self.assertFalse(m.option_matching_rows([bad],e))
        e=m.option_expectation(fixture((2,2,2,2)))
        self.assertEqual(e[26:35],[1,201,1,1,1,0,0,0,None])
        self.assertEqual(e[35:44],[0]+[-1]*8)

    def test_bank_independent_integer_range_and_no_positive_serial_inference(self):
        e=m.option_expectation(fixture());self.assertIsNone(e[6]);self.assertNotIn(6,m.option_serial_columns(e))
        row=[1 if v is None else v for v in e]
        for bank in (0,1,4196989900,4200000000):
            row[6]=bank;self.assertTrue(m.option_matching_rows([row],e))
        for bank in (-1,4200000001,None,True,0.0):
            row[6]=bank;self.assertFalse(m.option_matching_rows([row],e))
        row[6]=0
        for serial in (0,-1,True):
            bad=row.copy();bad[16]=serial;self.assertFalse(m.option_matching_rows([bad],e))

    def test_missing_proofs_wrong_epochs_rejected_chain_and_asset_drift(self):
        edits=[lambda r:r.update(status='failed'),lambda r:r.update(synthetic_events=True),
            lambda r:r['receipts']['upgrade_1_result'].update(status='unconfirmed'),
            lambda r:r['receipts']['upgrade_1_result']['observed'].update(target=False),
            lambda r:r['receipts']['upgrade_1_result']['observed']['result'].update(result=4),
            lambda r:r['raw_proofs']['upgrade_1']['enchantC4'].clear(),
            lambda r:r['raw_proofs']['upgrade_1']['slot85_14'][0].update(epoch=11),
            lambda r:r['raw_proofs']['upgrade_1']['slot85_14'][0].update(received_ms=1),
            lambda r:r['random_attempts'][0]['material_after'].update(count=True),
            lambda r:r['requests'].append(dict(path='/api/storage/open',http_status=200,body={})),
            lambda r:r['terminal_state'].update(connected=True),
            lambda r:r.update(remaining319=None),lambda r:r.update(stop_reason='four_attempt_limit'),
            lambda r:r['steps'].append(copy.deepcopy(r['steps'][0]))]
        for label in ('before_upgrade_1','upgrade_1_confirmed','recovered','relogged','final_assets'):
            edits.append(lambda r,label=label:next(x['state']for x in r['steps']if x['step']==label)['world']['inventory']['pocket']['12'].update(option=0))
            edits.append(lambda r,label=label:next(x['state']for x in r['steps']if x['step']==label)['world']['player'].update(gold=999))
        for edit in edits:
            r=fixture();edit(r)
            with self.assertRaises((ValueError,KeyError)):m.option_expectation(r)
        with self.assertRaises(ValueError):m.option_expectation(fixture((2,)))
        r=fixture((2,1));r['random_attempts'][0]['branch']=1
        with self.assertRaises(ValueError):m.option_expectation(r)
        r=fixture((2,2,2,2));r['random_attempts'][1]['request_id']=r['random_attempts'][0]['request_id']
        with self.assertRaises(ValueError):m.option_expectation(r)

    def test_archive_hash_and_row_binding_are_pure(self):
        r=fixture();rows=[row for proof in r['raw_proofs'].values()for group in proof.values()for row in group]
        raw=b'\n'.join(json.dumps(row).encode()for row in rows);r['raw_sha256']=hashlib.sha256(raw).hexdigest()
        with patch.object(Path,'read_bytes',return_value=raw):self.assertEqual(m.option_archive(r,Path('/unused')),r['raw_sha256'])
        r['raw_proofs']['upgrade_1']['enchantC4'][0]['received_ms']+=0.01
        with patch.object(Path,'read_bytes',return_value=raw),self.assertRaises(ValueError):m.option_archive(r,Path('/unused'))
        with patch.object(Path,'read_bytes',return_value=b''),self.assertRaises(ValueError):m.option_archive(r,Path('/unused'))

    def test_mutually_exclusive_modes_fail_before_any_io(self):
        argv=['save','--material311','--material319','--setup-doc','/never','--report','/never','--output','/never']
        with contextlib.redirect_stderr(io.StringIO()),patch.object(sys,'argv',argv),patch.object(m,'load_credentials',side_effect=AssertionError('credentials')),patch.object(m,'offline',side_effect=AssertionError('network')),patch.object(m,'run_fixed_query',side_effect=AssertionError('SQL')),self.assertRaises(SystemExit)as e:
            m.main()
        self.assertEqual(e.exception.code,2)

    def test_executor_fixed_allowlist_and_historical_bank_not_current_preimage(self):
        # All I/O mocked; synthetic input/output exists only in memory.
        r=fixture();expected=m.option_expectation(r);row=[123 if v is None else v for v in expected];row[6]=0
        archive=b'synthetic-only';archive_sha=hashlib.sha256(archive).hexdigest()
        src=ROOT/'var/t830-synthetic-never-written/report.json';out=ROOT/'var/t830-synthetic-never-written.json'
        original_read=Path.read_bytes;written=[]
        def read(path):
            if path==src:return json.dumps(r).encode()
            if path==src.parent/'packets.ndjson':return archive
            return original_read(path)
        argv=['save','--material319','--setup-doc','/never-read','--report',str(src),'--output',str(out)]
        with patch.object(sys,'argv',argv),patch.object(Path,'read_bytes',read),patch.object(Path,'write_text',lambda path,text:written.append((path,text))),patch.object(m,'option_archive',return_value=archive_sha),patch.object(m,'offline')as offline,patch.object(m,'load_credentials',return_value={})as credentials,patch.object(m,'run_fixed_query',return_value=dict(tabular_rows=[row],console_logged_out=True))as query,patch.object(m.subprocess,'check_output',return_value='synthetic-no-commit'),contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(m.main(),0)
        query.assert_called_once_with({},m.OPTION_QUERY,allowed_queries=m.OPTION_ALLOWED_QUERIES)
        credentials.assert_called_once_with(Path('/never-read'));self.assertEqual(offline.call_count,2)
        self.assertEqual(len(written),1);self.assertEqual(written[0][0],out)
        result=json.loads(written[0][1]);self.assertTrue(result['complete']);self.assertEqual(result['serial_columns'],[16,34])
        self.assertIsNone(result['expected'][6]);self.assertEqual(result['selected_new_read']['shared_bank_gold'],0)
        self.assertFalse(result['selected_new_read']['shared_bank_equals_historical'])


if __name__=='__main__':unittest.main()
