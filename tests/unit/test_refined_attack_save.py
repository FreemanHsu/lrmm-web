"""Synthetic reports/raw backed by real models; all external operations mocked."""
import _paths
from copy import deepcopy
from contextlib import redirect_stdout
import hashlib
import io
import json
from pathlib import Path
import re
import struct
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


def tail_fixture(root):
    """Synthetic exact45/BC expiry; actual audit is never manufactured here."""
    from skill_effects import (reset_skill_effect_state,apply_skill_effect_snapshot,
                              skill_effects,reduce_skill_effects)
    path,r,rows=fixture(root)
    for step in r['steps']:
        s=step['state'];owner=s['world']['player']['entity_id']
        model=apply_skill_effect_snapshot(reset_skill_effect_state(s['epoch'],owner),bytes((1,29,14)),epoch=s['epoch'],entity=owner)
        s['world']['skill_effects']=model.public()
    r['refined_attack_receipts'][0]['before']=deepcopy(next(x['state']for x in r['steps']if x['step']=='refined_before_enchant'))
    r['refined_attack_receipts'][0]['after']=deepcopy(next(x['state']for x in r['steps']if x['step']=='refined_enchant_confirmed'))
    rec=next(x['state']for x in r['steps']if x['step']=='refined_recovered')
    final=r['steps'][-1]['state'];r['steps'][-1]['step']='root_failed_current'
    packet=bytes((0x45,3))+owner.to_bytes(2,'little')+bytes((1,1,29,14))
    event=skill_effects(packet);model=reduce_skill_effects(model,event,epoch=final['epoch'])
    final['world']['skill_effects']=model.public();final['world']['player']['effects']=[]
    final['world']['player']['budget']=final['latest'][0]['budget']=5
    final['packet_counts']['zone:receive:69']=1;final['packet_counts']['zone:receive:188']=1
    bc=bytes((0xbc,3))+struct.pack('<14HHB',*final['world']['player']['stats'],final['world']['player']['free_points'],5)
    tail=[dict(epoch=rec['epoch'],received_ms=rec['bridge_ms']+.2,data=packet.hex(),redactions=[]),
          dict(epoch=rec['epoch'],received_ms=rec['bridge_ms']+.4,data=bc.hex())]
    rows+=tail;r['status']='failed';r['failure']=deepcopy(m.REFINED_TAIL_FAILURE)
    r.pop('refined_attack_observed');r['root_action_required']=False;r['root_assets']=[dict(stage='recovered')]
    pre=next(x for x in r['steps']if x['step']=='refined_before_resync');r['steps'].insert(r['steps'].index(pre),deepcopy(pre))
    normalized=deepcopy(final);normalized['world']['player']['effects']=deepcopy(rec['world']['player']['effects'])
    expected=dict(classification=m.REFINED_TAIL_CLASS,raw=tail,event=event,model=model.public(),budget_before=7,budget_after=5,
        entire_world_and_latest_replayed=True,asset_observation=HELPERS[5](rec,rec,normalized),
        full_asset_observation=HELPERS[1].asset_observation(r['steps'][0]['state'],rec,normalized,r['refined_attack_receipts']))
    audit=dict(original_status='failed',original_failure=deepcopy(r['failure']),final_step='root_failed_current',post_recovery_effect_end=expected)
    tail_seal(path,r,rows,audit)
    return path,r,rows,audit


def tail_seal(path,r,rows,audit):
    seal(path.parent,r,rows,'root_prepared_enchant_verified')
    complete=json.loads(path.with_name('root-audit.json').read_text());complete.update(deepcopy(audit))
    dump(path.with_name('root-audit.json'),complete)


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

    def test_tail_exact_replay_keeps_original_failed_and_actual_final_label(self):
        path,r,rows,audit=tail_fixture(self.root);before=path.read_bytes()
        e,observed,files=m.refined_expectation(path)
        self.assertEqual(observed['status'],'failed');self.assertEqual(path.read_bytes(),before)
        self.assertNotIn('refined_before_close',[x['step']for x in observed['steps']])
        self.assertEqual(e[m.REFINED_COLUMNS.index('item201.opt')],2)
        self.assertEqual(e[m.REFINED_COLUMNS.index('item876.count')],9)

    def test_tail_raw_order_missing_old_owner_other_effect_and_extra_packet_rejected(self):
        path,r,rows,audit=tail_fixture(self.root)
        changes=[]
        for mode in ('missing','duplicate','reverse','epoch','owner','start','skill','slot','bc_stats','bc_budget','extra_economic','late'):
            raw=deepcopy(rows)
            if mode=='missing':raw.pop()
            elif mode=='duplicate':raw.append(deepcopy(raw[-1]))
            elif mode=='reverse':raw[-2:]=list(reversed(raw[-2:]))
            elif mode=='epoch':raw[-2]['epoch']-=1
            elif mode=='extra_economic':raw.append(dict(raw[-1],data='be00000000'))
            elif mode=='late':raw[-1]['received_ms']=r['steps'][-1]['state']['bridge_ms']+1
            else:
                at=-1 if mode.startswith('bc_')else-2;b=bytearray.fromhex(raw[at]['data'])
                b[{'owner':2,'start':4,'skill':6,'slot':7,'bc_stats':2,'bc_budget':32}[mode]]^=1;raw[at]['data']=b.hex()
            tail_seal(path,r,raw,audit)
            with self.subTest(mode=mode),self.assertRaises((ValueError,AssertionError)):self.expected(path)

    def test_tail_full_world_latest_stats_timer_and_terminal_not_whitelisted(self):
        path,base,rows,audit=tail_fixture(self.root)
        for mode in ('other_world','timer','stat','budget','latest','entry','failure','finish','audit','count'):
            r=deepcopy(base);a=deepcopy(audit);f=r['steps'][-1]['state']
            if mode=='other_world':f['world']['entities']['5:6']['resource']=34
            elif mode=='timer':f['world']['inventory']['pocket']['0']['duration']-=1
            elif mode=='stat':f['world']['player']['stats'][1]+=1
            elif mode=='budget':f['world']['player']['budget']=6
            elif mode=='latest':f['latest'][0]['cell'][0]+=1
            elif mode=='entry':f['entry_generation']+=1
            elif mode=='failure':r['failure']['message']='different'
            elif mode=='finish':r['refined_attack_observed']=True
            elif mode=='audit':a['post_recovery_effect_end']['classification']='generic_expiry'
            else:f['packet_counts']['zone:receive:133']=1
            tail_seal(path,r,rows,a)
            with self.subTest(mode=mode),self.assertRaises((ValueError,AssertionError)):self.expected(path)

    def test_only_two_strictly_identical_resync_states_allowed(self):
        path,r,rows=fixture(self.root)
        pre=next(x for x in r['steps']if x['step']=='refined_before_resync');r['steps'].insert(4,deepcopy(pre))
        self.reseal(path,r,rows);self.expected(path)
        for mode in ('three','different','type','other'):
            changed=deepcopy(r)
            copies=[x for x in changed['steps']if x['step']=='refined_before_resync']
            if mode=='three':changed['steps'].insert(4,deepcopy(pre))
            elif mode=='different':copies[0]['state']['last_event_id']+=1
            elif mode=='type':copies[0]['state']['epoch']=float(copies[0]['state']['epoch'])
            else:changed['steps'].insert(0,deepcopy(changed['steps'][0]))
            self.reseal(path,changed,rows)
            with self.subTest(mode=mode),self.assertRaises(ValueError):self.expected(path)

    def test_tail_main_records_failed_origin_without_modifying_input_or_query(self):
        path,r,rows,audit=tail_fixture(self.root);source=path.read_bytes();expected=self.expected(path)
        out=self.root/'var/selected.json'
        argv=['check','--material876','--setup-doc','NEVER-READ','--report',str(path),'--output',str(out)]
        with patch.object(sys,'argv',argv),patch.object(m,'load_credentials',return_value={'mock':True}),patch.object(m,'run_fixed_query',return_value=dict(tabular_rows=[[123 if x is None else x for x in expected]],console_logged_out=True))as query,patch.object(m,'refined_offline')as offline,patch.object(m,'_refined_source_hashes',return_value={'mock':'sha'}),patch.object(m.subprocess,'check_output',return_value='synthetic-head\n'),redirect_stdout(io.StringIO()):
            self.assertEqual(m.main(),0)
        saved=json.loads(out.read_text());self.assertEqual(saved['source_report_status'],'failed')
        self.assertEqual(saved['final_step'],'root_failed_current');self.assertEqual(saved['accepted_tail'],audit['post_recovery_effect_end'])
        self.assertEqual(path.read_bytes(),source);self.assertEqual(query.call_count,1);self.assertEqual(offline.call_count,2)


if __name__=='__main__':unittest.main()
