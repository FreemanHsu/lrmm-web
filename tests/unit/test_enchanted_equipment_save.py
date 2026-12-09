"""T892 synthetic in-memory cases only; no real credentials, SQL or gateway."""
import contextlib
import copy
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
import check_enchant_result_save as m


def fixture(branch=1,material_count=1,target_slot=21,material_slot=37,final_slot=0):
    skipped=branch is None
    initial=dict(player=dict(name='1707120702',type=0,gold=12345),inventory=dict(pocket={
        str(target_slot):m._option_item(target_slot,5910,level=int(skipped)),
        str(material_slot):m._option_item(material_slot,311,material_count)},equipment={}))
    final=copy.deepcopy(initial)
    pocket=final['inventory']['pocket']
    if not skipped:
        if material_count==1:del pocket[str(material_slot)]
        else:pocket[str(material_slot)]['count']-=1
    target=pocket.pop(str(target_slot))
    slot=target_slot if branch==2 else final_slot
    pocket[str(slot)]=dict(target,slot=slot,option=0 if branch==2 else 1,option_level=0 if branch==2 else 1)
    def state(world,epoch):return dict(epoch=epoch,phase='online',ready=True,world=copy.deepcopy(world))
    return dict(mode='wear5910',actual_game_server=True,synthetic_events=False,source_hashes_stable=True,
        errors=[],ended_offline=True,normal_close_verified=True,initial_assets=initial,
        enchant_branch=branch,enchant_skipped=skipped,wear_completed=branch!=2,receipts={},
        steps=[dict(step=label,state=state(world,epoch))for label,world,epoch in (
            ('initial_assets',initial,10),('recovered',final,11),('relogged',final,13),('final_assets',final,13))],
        terminal_state=dict(epoch=14,phase='offline',ready=False,world=None,connected=False,latest=[],
            transport=dict(zone_connections=0,last_close=dict(complete=True,epoch=13))))


def finish_fixture(material_count=0):
    r=fixture(None,material_count=max(1,material_count))
    r.update(mode='finish_worn5910',resume_source_report_sha256='a'*64,
        receipts=dict(unequip_result=dict(status='confirmed')))
    for world in [r['initial_assets'],r['steps'][0]['state']['world']]:
        item=world['inventory']['pocket'].pop('21')
        world['inventory']['equipment']['6']=dict(item,slot=6)
    if not material_count:
        for world in [r['initial_assets']]+[x['state']['world']for x in r['steps']]:
            del world['inventory']['pocket']['37']
    return r


class EnchantedEquipmentSaveTests(unittest.TestCase):
    def test_finish_worn_only_unequips_full_record_with_material_and_gp_unchanged(self):
        query=m.WEAR_QUERY
        for count in (0,1,3):
            r=finish_fixture(count);expected=m.wear_expectation(r)
            self.assertEqual(expected[:15],[1,2,0,12345,1,1,0,0,5910,1,1,1,0,0,0])
            self.assertEqual(expected[-2:],[int(count>0),count])
            self.assertTrue(m.wear_matching_rows([[0 if v is None else v for v in expected]],expected))
        self.assertEqual(m.WEAR_QUERY,query)
        code,written,offline,_=self.run_main(report=finish_fixture())
        self.assertEqual(code,0);self.assertTrue(written[0]['complete']);self.assertEqual(offline.call_count,2)
        self.assertEqual(written[0]['report_mode'],'finish_worn5910')

    def test_finish_worn_rejects_wrong_initial_container_branch_receipts_or_final_assets(self):
        def initial(r):return r['initial_assets']['inventory']
        edits=[lambda r:r.update(enchant_branch=1,enchant_skipped=False),
            lambda r:r.update(wear_completed=False),lambda r:r['receipts'].clear(),
            lambda r:r['receipts'].update(equip_result=dict(status='confirmed')),
            lambda r:r['receipts'].update(random_1_result=dict(status='confirmed')),
            lambda r:r['receipts']['unequip_result'].update(status='unknown'),
            lambda r:initial(r)['equipment'].clear(),
            lambda r:initial(r)['equipment'].update({'5':initial(r)['equipment'].pop('6')}),
            lambda r:initial(r)['equipment']['6'].update(option=0),
            lambda r:initial(r)['equipment']['6'].update(count=True),
            lambda r:initial(r)['pocket'].update({'21':m._option_item(21,5910,level=1)}),
            lambda r:r['steps'][0]['state']['world']['inventory']['equipment'].clear()]
        for label in ('recovered','relogged','final_assets'):
            edits.extend([
                lambda r,l=label:next(x['state']['world']['inventory']['pocket']for x in r['steps']if x['step']==l).update({'37':m._option_item(37,311,2)}),
                lambda r,l=label:next(x['state']['world']['inventory']['equipment']for x in r['steps']if x['step']==l).update({'6':m._option_item(6,5910,level=1)}),
                lambda r,l=label:next(x['state']['world']['player']for x in r['steps']if x['step']==l).update(gold=12346)])
        for edit in edits:
            r=finish_fixture(3);edit(r)
            with self.assertRaises((ValueError,KeyError)):m.wear_expectation(r)

    def test_fixed_query_owner_item_scope_no_socket_filter_bank_or_auth(self):
        self.assertEqual(len(m.WEAR_COLUMNS),18)
        self.assertEqual(m.WEAR_ALLOWED_QUERIES,(m.WEAR_QUERY,))
        self.assertEqual(m.WEAR_QUERY.count(';'),1)
        self.assertLess(len(m.WEAR_QUERY.encode()),12000)
        self.assertTrue(m.WEAR_QUERY.startswith('SELECT '))
        self.assertEqual(set(re.findall(r'gamedata\.(\w+)',m.WEAR_QUERY)),{'u_hero','u_item'})
        self.assertEqual(set(re.findall(r'i.item_idx=(\d+)',m.WEAR_QUERY)),{'5910','311'})
        self.assertNotRegex(m.WEAR_QUERY,r'socket_(?:num|type)\s*=')
        for phrase in ('h.id_idx=1','h.hero_order=2','h.hero_type=0',"BINARY h.name=BINARY '1707120702'",'LIMIT 2;'):
            self.assertIn(phrase,m.WEAR_QUERY)
        self.assertEqual(m.WEAR_QUERY.count('FROM gamedata.u_item i WHERE '+m.OWNER),13)

    def test_success_failure_skip_and_dynamic_final_slot(self):
        for branch in (1,2,None):
            for count in (1,3):
                r=fixture(branch,count,57,79,3);e=m.wear_expectation(r)
                self.assertEqual(len(e),18)
                self.assertEqual(e[:8],[1,2,0,12345,1,1,0,57 if branch==2 else 3])
                self.assertEqual(e[8:15],[5910,1,0 if branch==2 else 1,0 if branch==2 else 1,0,0,0])
                remaining=count-(branch is not None)
                self.assertEqual(e[-2:],[int(remaining>0),remaining])
                self.assertIsNone(e[15])

    def test_skip_without_material_and_material_order_is_not_semantic(self):
        r=fixture(None)
        for world in [r['initial_assets']]+[x['state']['world']for x in r['steps']]:
            del world['inventory']['pocket']['37']
        self.assertEqual(m.wear_expectation(r)[-2:],[0,0])
        r=fixture(None)
        for world in [r['initial_assets']]+[x['state']['world']for x in r['steps']]:
            world['inventory']['pocket']['9']=m._option_item(9,311,2)
        r['steps'][-1]['state']['world']['inventory']['pocket']=dict(reversed(list(r['steps'][-1]['state']['world']['inventory']['pocket'].items())))
        self.assertEqual(m.wear_expectation(r)[-2:],[2,3])

    def test_numeric_shape_exact_values_and_nonnegative_serial(self):
        e=m.wear_expectation(fixture());row=[0 if x is None else x for x in e]
        for serial in (0,1,4294967295):
            row[15]=serial;self.assertTrue(m.wear_matching_rows([row],e))
        for serial in (-1,True,None,0.0,'0'):
            row[15]=serial;self.assertFalse(m.wear_matching_rows([row],e))
        row[15]=0
        for rows in ([],[row,row],row,[row[:-1]],[row+[0]],(row,)):
            self.assertFalse(m.wear_matching_rows(rows,e))
        for col in range(len(row)):
            bad=row.copy();bad[col]=True;self.assertFalse(m.wear_matching_rows([bad],e))
            if col!=15:
                bad=row.copy();bad[col]+=1;self.assertFalse(m.wear_matching_rows([bad],e))

    def test_report_flags_branch_identity_and_closure_rejections(self):
        edits=[lambda r:r.update(mode='material311'),lambda r:r.update(actual_game_server=1),
            lambda r:r.update(synthetic_events=True),lambda r:r.update(source_hashes_stable=False),
            lambda r:r.update(errors=['failed']),lambda r:r.update(ended_offline=False),
            lambda r:r.update(normal_close_verified=False),lambda r:r.update(enchant_branch=True),
            lambda r:r.update(enchant_branch=3),lambda r:r.update(enchant_skipped=True),
            lambda r:r.update(wear_completed=False),lambda r:r['steps'].append(copy.deepcopy(r['steps'][0])),
            lambda r:r['terminal_state'].update(connected=True),lambda r:r['terminal_state'].update(epoch=15),
            lambda r:r['terminal_state']['transport']['last_close'].update(complete=False),
            lambda r:r['terminal_state']['transport'].update(zone_connections=True)]
        for label in ('initial_assets','recovered','relogged','final_assets'):
            for field,value in (('name','other'),('type',True),('gold',True),('gold',12346)):
                edits.append(lambda r,l=label,f=field,v=value:next(x['state']['world']['player']for x in r['steps']if x['step']==l).update({f:v}))
            edits.append(lambda r,l=label:next(x['state']for x in r['steps']if x['step']==l).update(ready=False))
        for edit in edits:
            r=fixture();edit(r)
            with self.assertRaises((ValueError,KeyError)):m.wear_expectation(r)

    def test_target_material_full_records_and_branch_assets_rejected(self):
        for branch in (1,2,None):
            for field,value in (('count',2),('option',2),('option_level',2),('duration',1),('synergy',1),('synergy_level',1),('slot',True)):
                r=fixture(branch);p=r['steps'][-1]['state']['world']['inventory']['pocket']
                next(x for x in p.values()if x['item']==5910)[field]=value
                with self.assertRaises(ValueError):m.wear_expectation(r)
        for edit in (
            lambda p:p.update({'6':m._option_item(6,5910,level=1)}),
            lambda p:p.update({'37':m._option_item(37,311)}),
            lambda p:p.clear()):
            r=fixture();edit(r['steps'][-1]['state']['world']['inventory']['pocket'])
            with self.assertRaises(ValueError):m.wear_expectation(r)
        r=fixture(2);r['wear_completed']=True
        with self.assertRaises(ValueError):m.wear_expectation(r)
        r=fixture();r['initial_assets']['inventory']['equipment']['6']=m._option_item(6,5910)
        with self.assertRaises(ValueError):m.wear_expectation(r)

    def test_optional_receipts_cannot_contradict_branch(self):
        r=fixture();r['receipts']={key:dict(status='confirmed')for key in ('equip_result','unequip_result')}
        r['receipts']['random_1_result']=dict(status='confirmed',observed=dict(result=dict(result=1)))
        m.wear_expectation(r)
        r['receipts']['random_1_result']['observed']['result']['result']=2
        with self.assertRaises(ValueError):m.wear_expectation(r)
        r=fixture(2);r['receipts']['equip_result']=dict(status='confirmed')
        with self.assertRaises(ValueError):m.wear_expectation(r)

    def test_archive_hash_is_bound_and_empty_archive_rejected(self):
        raw=b'{"synthetic_unit_test":true}\n';r=fixture();r['raw_sha256']=hashlib.sha256(raw).hexdigest()
        with patch.object(Path,'read_bytes',return_value=raw):self.assertEqual(m.wear_archive(r,Path('/unused')),r['raw_sha256'])
        with patch.object(Path,'read_bytes',return_value=b'changed'),self.assertRaises(ValueError):m.wear_archive(r,Path('/unused'))
        r['raw_sha256']=hashlib.sha256(b'').hexdigest()
        with patch.object(Path,'read_bytes',return_value=b''),self.assertRaises(ValueError):m.wear_archive(r,Path('/unused'))

    def run_main(self,report=None,query_result=None,query_error=None,change_archive=False,offline_error=None,change_report=False,change_source=False):
        r=fixture()if report is None else report
        archive=b'{"synthetic_unit_test":true}\n';r['raw_sha256']=hashlib.sha256(archive).hexdigest()
        row=[0 if v is None else v for v in m.wear_expectation(fixture())]
        src=ROOT/'var/t892-never-written/report.json';out=ROOT/'var/t892-never-written.json';written=[];reads=0;report_reads=0;source_reads=0
        original_read=Path.read_bytes
        def read(path):
            nonlocal reads,report_reads,source_reads
            if path==src:
                report_reads+=1;return b'changed'if change_report and report_reads>1 else json.dumps(r).encode()
            if path==src.parent/'packets.ndjson':
                reads+=1;return b'changed'if change_archive and reads>1 else archive
            if path==Path(m.__file__):
                source_reads+=1
                if change_source and source_reads>1:return b'changed'
            return original_read(path)
        argv=['save','--wear5910','--setup-doc','/never-read','--report',str(src),'--output',str(out)]
        with patch.object(sys,'argv',argv),patch.object(Path,'read_bytes',read),patch.object(Path,'write_text',lambda path,text:written.append(json.loads(text))),patch.object(m,'offline',side_effect=offline_error)as offline,patch.object(m,'load_credentials',return_value={})as credentials,patch.object(m,'run_fixed_query',side_effect=query_error,return_value=query_result or dict(tabular_rows=[row],console_logged_out=True))as query,patch.object(m.subprocess,'check_output',return_value='synthetic-no-commit'),contextlib.redirect_stdout(io.StringIO()):
            try:code=m.main()
            except (ValueError,KeyError):
                credentials.assert_not_called();query.assert_not_called();raise
        return code,written,offline,query

    def test_executor_fixed_allowlist_pre_post_offline_and_no_bank(self):
        code,written,offline,query=self.run_main()
        self.assertEqual(code,0);self.assertEqual(offline.call_count,2)
        query.assert_called_once_with({},m.WEAR_QUERY,allowed_queries=m.WEAR_ALLOWED_QUERIES)
        r=written[0];self.assertTrue(r['complete']);self.assertEqual(r['columns'],m.WEAR_COLUMNS)
        self.assertEqual(r['serial_columns'],[]);self.assertTrue(r['raw_archive_stable'])
        self.assertNotIn('selected_new_read',r)

    def test_failures_incomplete_redacted_and_still_postcheck(self):
        for kwargs in (dict(query_result=dict(tabular_rows=[],console_logged_out=True)),
                dict(query_result=dict(tabular_rows=[],console_logged_out=False)),
                dict(query_error=RuntimeError('private sentinel')),
                dict(change_archive=True),dict(change_report=True),dict(change_source=True),
                dict(offline_error=[None,ValueError('private sentinel')])):
            code,written,offline,_=self.run_main(**kwargs)
            self.assertEqual(code,1);self.assertFalse(written[0]['complete']);self.assertEqual(offline.call_count,2)
            self.assertNotIn('private sentinel',json.dumps(written))
        r=fixture();r['errors']=['failed']
        with self.assertRaises(ValueError):self.run_main(report=r)
        with self.assertRaises(ValueError):self.run_main(offline_error=ValueError('not offline'))

    def test_mutual_exclusion_and_help_without_io(self):
        for args,exit_code in ((['--help'],0),(['--wear5910','--material311'],2),(['--wear5910','--material319'],2)):
            argv=['save']+args+([]if args==['--help']else ['--setup-doc','/never','--report','/never','--output','/never'])
            with patch.object(sys,'argv',argv),patch.object(m,'load_credentials',side_effect=AssertionError('credentials')),patch.object(m,'offline',side_effect=AssertionError('network')),patch.object(m,'run_fixed_query',side_effect=AssertionError('SQL')),patch.object(Path,'read_bytes',side_effect=AssertionError('read')),contextlib.redirect_stderr(io.StringIO()),contextlib.redirect_stdout(io.StringIO()),self.assertRaises(SystemExit)as result:m.main()
            self.assertEqual(result.exception.code,exit_code)


if __name__=='__main__':unittest.main()
