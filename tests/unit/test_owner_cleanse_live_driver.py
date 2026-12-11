"""T1010: archived625 is synthetic input only; no live/server/browser access."""
import _paths
import ast
from copy import deepcopy
import gzip
import json
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0,str(_paths.ROOT/'tests/browser'))
import test_self_effect_family_live as d
import owner_weaken_assets as assets


def archived():
    report=json.loads(gzip.decompress((_paths.ROOT/'docs/evidence/t990-observe01/report.json.gz').read_bytes()))
    return deepcopy(next(r['state'] for r in report['steps'] if r['step']=='fresh_entry'))


def fixture():
    s=archived(); s['owner_cleanse_capability']=deepcopy(d.CLEANSE_PROFILE)
    return s


def effect(s, rows):
    s['world']['skill_effects']['effects']=deepcopy(rows)
    s['world']['player']['effects']=[dict(kind=r['skill'],slot=r['effect']) for r in rows]


def result(before, choice='self', code=1, ends=()):
    target=d.cleanse_scope(before,choice,castable=True); mp=before['world']['player']['stats'][11]
    body=dict(epoch=before['epoch'],expected=dict(skill=25,level=3,mp=mp),target=target)
    pre=d.cleanse_preimage(before,target); confirmed=code==1
    expected=pre['effects']; matched=[r for r in expected if r in ends]
    after=deepcopy(before); after['bridge_ms']+=1000
    after['world']['player']['stats'][11]-=60 if confirmed else 0
    after['world']['skill_operation']=dict(kind='owner_cleanse',epoch=before['epoch'],request_id='r1',skill=25,level=3,
        target=deepcopy(target),expected=dict(mp=mp,cost=60,effects=expected),status='confirmed' if confirmed else 'rejected',
        raw_result=code,cast_confirmed=confirmed,mp_observed=confirmed,success_observed=confirmed,
        effects_complete=pre['complete'],ended_effects_observed=list(ends),expected_effects_ended_observed=matched,
        expected_effects_all_ended_observed=bool(expected) and matched==expected,effect_end_causality_proven=False)
    packets=([struct.pack('<BBBH',0xbd,3,11,mp-60)] if confirmed else [])+[
        struct.pack('<BHBHH',0x99,(3<<13)|(target['kind']<<10)|target['id'],code,25,65535)]
    if ends:
        packets.append(struct.pack('<BBHBB',0x45,target['kind'],target['id'],1,len(ends))+
                       bytes(v for r in ends for v in (r['skill'],r['effect'])))
    rows=[dict(epoch=before['epoch'],data=b.hex()) for b in packets]
    after['packet_counts']['zone:send:152']=1
    return after,body,rows


def session(s):
    return SimpleNamespace(report=dict(requests=[dict(path=p,body={}) for p in d.CLEANSE_POSTS[:2]],errors=[]),
        save=Mock(),page=Mock(),state=Mock(return_value=s))


class OwnerCleanseLiveTests(unittest.TestCase):
    def test_archived_state_never_authorizes_and_four_targets(self):
        with self.assertRaisesRegex(AssertionError,'capability'): d.cleanse_scope(archived(),'self',castable=True)
        s=fixture()
        for choice,kind in (('self',3),('pet0',0),('pet1',1),('pet2',2)):
            t=d.cleanse_scope(s,choice,castable=True)
            self.assertEqual(t['id'],s['world']['player']['entity_id']); self.assertEqual(t['kind'],kind)
            self.assertEqual(d.cleanse_preimage(s,t)['complete'],kind==3)
        self.assertTrue(assets.check(s,s,s,prepared=True,skill=9)['safe'])

    def test_fresh_structural_skill_and_capability_gates(self):
        edits=[lambda s:s.update(connected=False),lambda s:s['world'].update(skills_snapshot_complete=False),
            lambda s:s['world'].update(pets_snapshot_complete=False),lambda s:s['world'].update(synthesis_techniques_complete=False),
            lambda s:s['world']['player'].update(name='other'),lambda s:s['world']['player'].update(type=1),
            lambda s:s['world']['player'].update(level=199),lambda s:s['world']['skills'].append(dict(skill=25,level=3,allocated_sp=63)),
            lambda s:next(r for r in s['world']['skills'] if r['skill']==25).update(allocated_sp=62),
            lambda s:next(r for r in s['world']['skills'] if r['skill']==25).update(level=2),
            lambda s:s['owner_cleanse_capability'].update(mp_cost=59),lambda s:s['owner_cleanse_capability'].update(duration_ms=False),
            lambda s:s['world']['player']['stats'].__setitem__(11,59),lambda s:s.update(pending={}),
            lambda s:s['world']['combat'].update(target='4:1'),lambda s:s['latest'][0].update(target=[0,0]),
            lambda s:s['world']['skill_effects'].update(complete=False),lambda s:s['world']['skill_effects'].update(epoch=0),
            lambda s:s['world']['pets'].pop('1:1')]
        for edit in edits:
            with self.subTest(edit=edit):
                s=fixture();edit(s)
                with self.assertRaises(AssertionError): d.cleanse_scope(s,'self',castable=True)

    def test_owner10_self_only_and_pet_preimage_unknown(self):
        s=fixture();effect(s,[dict(skill=88,effect=10),dict(skill=23,effect=8),dict(skill=31,effect=15)])
        with self.assertRaises(AssertionError): d.cleanse_scope(s,'self',castable=True)
        for choice in ('pet0','pet1','pet2'):
            t=d.cleanse_scope(s,choice,castable=True)
            self.assertEqual(d.cleanse_preimage(s,t),dict(complete=False,effects=[]))

    def test_pet_identity_life_motion_range_no_fallback(self):
        edits=[lambda s:s['world']['pets']['0:0'].update(variant=1),
            lambda s:s['world']['pets']['0:0'].update(stats_current=False),
            lambda s:s['world']['pets']['0:0'].update(generation=99),
            lambda s:s['world']['pets']['0:0'].update(hp=0),
            lambda s:s['latest'][1].update(position_valid=False),lambda s:s['latest'][1].update(target=[0,0]),
            lambda s:s['latest'][1].update(cell=[49,181],target=[49,181]),
            lambda s:s['world']['map_collision'].update(map='057')]
        for edit in edits:
            s=fixture();edit(s)
            with self.assertRaises(AssertionError):d.cleanse_scope(s,'pet0',castable=True)
        s=fixture();s['latest'][1].update(cell=[48,181],target=[48,181]);d.cleanse_scope(s,'pet0',castable=True)
        with self.assertRaises(AssertionError):d.cleanse_scope(s,'pet3',castable=True)

    def test_no_poison_consumption_needs_no45(self):
        for choice in ('self','pet0','pet1','pet2'):
            s=fixture();a,b,rows=result(s,choice)
            p=d.cleanse_receipt(a,s,b,'r1',rows)
            self.assertTrue(p['consumption_only']);self.assertFalse(p['poison_clear_causality_verified'])
            self.assertEqual(p['target_effect_packets45'],[]);self.assertNotIn('damage',p['alarms99'][0])

    def test_poison_end_pairs_late_append_and9_preserved(self):
        s=fixture();effect(s,[dict(skill=23,effect=8),dict(skill=31,effect=15),dict(skill=24,effect=9)])
        a,b,rows=result(s);d.cleanse_receipt(a,s,b,'r1',rows)
        for ends in ([dict(skill=25,effect=10)],[dict(skill=99,effect=8)],
                     [dict(skill=23,effect=8)], [dict(skill=23,effect=8),dict(skill=31,effect=15)]):
            a,b,rows=result(s,ends=ends);p=d.cleanse_receipt(a,s,b,'r1',rows)
            self.assertEqual(p['receipt']['expected_effects_ended_observed'],[r for r in s['world']['skill_effects']['effects'] if r['effect'] in (8,15) and r in ends])
            self.assertEqual(p['owner_effect9_before'],p['owner_effect9_after']);self.assertFalse(p['effect_end_causality_proven'])

    def test_strict_unique_current99_and_adjacent_owner_bd(self):
        s=fixture();a,b,rows=result(s)
        for altered in (rows[:1],rows+rows[-1:],rows[1:],
            [dict(rows[0],epoch=s['epoch']-1),rows[1]],
            [dict(rows[0],data=struct.pack('<BBBH',0xbd,0,11,b['expected']['mp']-60).hex()),rows[1]],
            [dict(rows[0],data=struct.pack('<BBBH',0xbd,3,11,b['expected']['mp']-59).hex()),rows[1]]):
            with self.assertRaises(AssertionError):d.cleanse_receipt(a,s,b,'r1',altered)
        wrong=deepcopy(rows);raw=bytearray.fromhex(wrong[1]['data']);raw[4]=24;wrong[1]['data']=raw.hex()
        with self.assertRaises(AssertionError):d.cleanse_receipt(a,s,b,'r1',wrong)
        bad=deepcopy(rows);bad[1]['data']+='00'
        with self.assertRaises(ValueError):d.cleanse_receipt(a,s,b,'r1',bad)
        bc=bytearray(33);bc[:2]=b'\xbc\x03';bc[24:26]=(b['expected']['mp']-60).to_bytes(2,'little')
        with self.assertRaises(AssertionError):d.cleanse_receipt(a,s,b,'r1',[dict(rows[0],data=bc.hex()),rows[1]])

    def test_regen_chain_and_wrong_debit_before_cast(self):
        s=fixture();a,b,rows=result(s);mp=b['expected']['mp']
        updates=[dict(epoch=s['epoch'],data=struct.pack('<BBBH',0xbd,3,11,v).hex()) for v in (mp+2,mp-58,mp-57)]
        a['world']['player']['stats'][11]=mp-57
        p=d.cleanse_receipt(a,s,b,'r1',updates+rows[1:])
        record=assets.check(s,s,a,prepared=True,skill=9,cast=True)
        self.assertEqual(d.cleanse_review_assets(record,p),['owner:owner_cast_mp_requires_root_review'])
        record['vitals'][0]['before']+=1
        with self.assertRaises(AssertionError):d.cleanse_review_assets(record,p)

    def test_rejected_terminal_and_unknown_stop(self):
        s=fixture()
        for code in range(2,9):
            a,b,rows=result(s,code=code);d.cleanse_receipt(a,s,b,'r1',rows)
        for code in (0,9,14,255):
            a,b,rows=result(s,code=code);a['world']['skill_operation']['status']='unconfirmed'
            with self.assertRaises(AssertionError):d.cleanse_receipt(a,s,b,'r1',rows)
        a,b,rows=result(s,code=2);rows.insert(0,dict(epoch=s['epoch'],data=struct.pack('<BBBH',0xbd,3,11,b['expected']['mp']-60).hex()))
        with self.assertRaises(AssertionError):d.cleanse_receipt(a,s,b,'r1',rows)

    def test_receipt_identity_ended_forgery_and_pet_not_complete(self):
        s=fixture();a,b,rows=result(s,'pet1')
        for change in (dict(effects_complete=True),dict(effect_end_causality_proven=True),dict(epoch=0),
                       dict(prior_session=True),dict(target=dict(b['target'],id=1)),
                       dict(ended_effects_observed=[dict(skill=23,effect=8)]),dict(expected_effects_all_ended_observed=True)):
            bad=deepcopy(a);bad['world']['skill_operation'].update(change)
            with self.assertRaises(AssertionError):d.cleanse_receipt(bad,s,b,'r1',rows)

    def test_asset_full_economy_identity_and_vital_guards(self):
        s=fixture();a,b,rows=result(s);proof=d.cleanse_receipt(a,s,b,'r1',rows)
        d.cleanse_review_assets(assets.check(s,s,a,prepared=True,skill=9,cast=True),proof)
        edits=[lambda q:q['world']['player'].update(gold=1),lambda q:q['world'].update(skill_points=1),
            lambda q:q['world']['inventory']['pocket']['1'].update(count=93),
            lambda q:q['world']['pets']['0:1'].update(name='changed'),
            lambda q:q['world']['pets']['0:1']['stats'].__setitem__(11,730),
            lambda q:q['world']['player']['stats'].__setitem__(10,1),
            lambda q:next(r for r in q['world']['skills'] if r['skill']==25).update(allocated_sp=62)]
        for edit in edits:
            q=deepcopy(a);edit(q)
            with self.assertRaises(AssertionError):d.cleanse_review_assets(assets.check(s,s,q,prepared=True,skill=9,cast=True),proof)
        q=deepcopy(s);q['epoch']+=1;q['world']['map_collision']['epoch']=q['epoch']
        q['world']['pets']['0:1']['stats'][11]-=1
        with self.assertRaises(AssertionError):d.cleanse_review_assets(assets.check(s,s,q,prepared=True,skill=9))

    def test_budget_exact_http_counter_and600s(self):
        s=fixture();x=session(s);f=d.CleanseFlow(x,s,'self');f.check(s,'baseline')
        for path in ('/api/move','/api/resync','/api/skills/allocate','/api/skill/self-effect'):
            x.report['requests'].append(dict(path=path,body={}))
            with self.assertRaises(AssertionError):f.budget(s)
            x.report['requests'].pop()
        q=deepcopy(s);q['packet_counts']['zone:send:152']=1
        with self.assertRaises(AssertionError):f.budget(q)
        x.report['requests'].append(dict(path=d.CLEANSE_POSTS[2],body={}))
        f.budget(q)
        x.report['requests'].append(dict(path=d.CLEANSE_POSTS[2],body={}))
        with self.assertRaises(AssertionError):f.budget(q)
        x.report['requests'].pop();f.started-=601
        with self.assertRaises(AssertionError):f.budget(q)

    def test_full_sanitized_capture_keeps66_67_but_never98(self):
        s=fixture();a,b,rows=result(s)
        rows += [dict(epoch=s['epoch'],data=op) for op in ('66aa','67bb','9803190301000102030400')]
        rows.append(dict(epoch=s['epoch'],direction='send',data='9803190301000102030400'))
        with TemporaryDirectory() as folder:
            p=Path(folder)/'packets';p.write_text(''.join(json.dumps(r)+'\n' for r in rows))
            safe=d.cleanse_rows(p,0);codes=[bytes.fromhex(r['data'])[0] for r in safe]
            self.assertIn(0x66,codes);self.assertIn(0x67,codes);self.assertNotIn(0x98,codes)
            alarm=next(r for r in safe if r['data'].startswith('99'));self.assertTrue(alarm['data'].endswith('0000'))
            d.cleanse_receipt(a,s,b,'r1',safe)
            p.write_text(json.dumps(dict(epoch=s['epoch'],data='9900'))+'\n')
            with self.assertRaises(ValueError):d.cleanse_rows(p,0)

    def test_cli_fixed_output_target_and_offline_boundary(self):
        args=['--owner-cleanse','--cleanse-target','pet2','--execute','--gateway-pid','123','--output','var/t1007-cleanse-actual01']
        self.assertEqual(d.cleanse_arguments(args).cleanse_target,'pet2')
        for out in ('var/t1007-cleanse-actual','var/t1007-cleanse-actual01-pet2','var/t1007-cleanse-actual１２','var/nested/t1007-cleanse-actual01','/tmp/t1007-cleanse-actual01'):
            with self.assertRaises(AssertionError):d.cleanse_arguments(args[:-1]+[out])
        with self.assertRaises(AssertionError):d.cleanse_arguments(['--owner-cleanse','--cleanse-target','self','--execute'])
        with self.assertRaises(AssertionError):d.cleanse_arguments(args+['--self-check'])
        d.cleanse_arguments(['--owner-cleanse','--cleanse-target','self','--self-check'])

    def test_import_help_and_original_functions_ast(self):
        script=_paths.ROOT/'tests/browser/test_self_effect_family_live.py'
        old=subprocess.check_output(['git','show','a68ddf2b07bfe60bcf4909762910b12a6572918c:'+str(script.relative_to(_paths.ROOT))],cwd=_paths.ROOT,text=True)
        old_nodes={n.name:ast.dump(n,include_attributes=False) for n in ast.parse(old).body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
        new_nodes={n.name:ast.dump(n,include_attributes=False) for n in ast.parse(script.read_text()).body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
        self.assertTrue(old_nodes);self.assertTrue(all(new_nodes[k]==v for k,v in old_nodes.items()))
        command="import sys;sys.path.insert(0,'tests/browser');import test_self_effect_family_live;assert 'playwright.sync_api' not in sys.modules"
        self.assertEqual(subprocess.run([sys.executable,'-B','-c',command],cwd=_paths.ROOT,capture_output=True).returncode,0)
        p=subprocess.run([sys.executable,'-B',str(script),'--owner-cleanse','--help'],cwd=_paths.ROOT,capture_output=True,text=True)
        self.assertEqual(p.returncode,0);self.assertIn('--cleanse-target',p.stdout)
        self.assertIn('tests/unit/test_owner_cleanse_live_driver.py',d.CLEANSE_EXTRA)

    def test_normal_ui_run_cancel_refresh_single_cast_and_rejection(self):
        for choice,code in (('self',1),('pet0',1),('pet1',2),('pet2',1)):
            with self.subTest(choice=choice), TemporaryDirectory() as folder:
                s=fixture();a,b,rows=result(s,choice,code);x=session(s);x.report['requests']=[]
                x.page.locator.return_value.is_hidden.return_value=True
                x.page.locator.return_value.is_visible.return_value=True;x.page.evaluate.return_value=True
                x.select_owned_character=Mock(side_effect=lambda *args:x.report['requests'].extend(dict(path=p,body={}) for p in d.CLEANSE_POSTS[:2]))
                current=[s];x.wait=Mock(side_effect=lambda pred:current[0]);x.shot=Mock()
                x.snapshot=Mock(side_effect=lambda label,state=None:current[0] if state is None else state)
                raw=Path(folder)/'packets';raw.touch()
                def confirm(selector,path,body,**kw):
                    self.assertEqual(body,b);self.assertTrue(kw['fresh'])
                    x.report['requests'].append(dict(path=path,body=dict(body,request_id='r1')))
                    raw.write_text(''.join(json.dumps(r)+'\n' for r in rows));current[0]=a
                x.click=Mock(side_effect=confirm)
                d.run_cleanse(x,raw,choice)
                self.assertEqual(x.report['status'],'observed_cleanse_'+('confirmed' if code==1 else 'rejected'))
                self.assertTrue(x.report['cancel_zero_POST']);self.assertTrue(x.report['hard_refresh_zero_POST'])
                self.assertEqual(x.click.call_count,1);x.page.reload.assert_called_once()

    def test_confirmed45_append_monotonic_and_fixed_timestamp(self):
        s=fixture();effect(s,[dict(skill=23,effect=8)])
        a,b,rows=result(s);op=a['world']['skill_operation'];op['started_ms']=123
        end,_,_=result(s,ends=[dict(skill=23,effect=8)]);later=end['world']['skill_operation'];later['started_ms']=123
        d.cleanse_progress(op,later)
        with self.assertRaises(AssertionError):d.cleanse_progress(later,op)
        later['started_ms']=124
        with self.assertRaises(AssertionError):d.cleanse_progress(op,later)

    def test_main_always_closes_without_retry_and_failure_stays_failure(self):
        for fails in (False,True):
            with self.subTest(fails=fails), TemporaryDirectory() as folder:
                root=Path(folder).resolve();(root/'var').mkdir()
                x=SimpleNamespace(report=None,extra_sources=(),source={},owned=True,save=Mock(),snapshot=Mock())
                browser=Mock();browser.version='synthetic';pw=Mock();pw.chromium.launch.return_value=browser
                context=Mock();context.__enter__=Mock(return_value=pw);context.__exit__=Mock(return_value=False)
                module=SimpleNamespace(sync_playwright=lambda:context)
                def create(page,out,report,**kwargs):
                    x.report=report;report.update(requests=[],errors=[]);return x
                def close():
                    x.owned=False;x.report.update(normal_close_verified=True,ended_offline=True)
                x.close=Mock(side_effect=close)
                def run(*args):
                    if fails: raise AssertionError('Unknown result; no retry')
                    x.report['status']='observed_cleanse_rejected'
                argv=['driver','--owner-cleanse','--cleanse-target','self','--execute','--gateway-pid','123','--output','var/t1007-cleanse-actual01']
                with patch.object(d,'ROOT',root),patch.object(sys,'argv',argv),patch.dict(sys.modules,{'playwright.sync_api':module}), \
                     patch.object(d,'OwnedSession',side_effect=create),patch.object(d,'run_cleanse',side_effect=run), \
                     patch.object(d,'source_hashes',return_value={}),patch.object(d.subprocess,'check_output',return_value='synthetic'):
                    self.assertEqual(d.cleanse_main(),1 if fails else 0)
                x.close.assert_called_once();browser.close.assert_called_once()
                self.assertEqual(x.report['status'],'failed' if fails else 'observed_cleanse_rejected')
                if fails:self.assertEqual(x.report['failure']['message'],'Unknown result; no retry')

    def test_precondition_stop_has_no_cast(self):
        with TemporaryDirectory() as folder:
            s=fixture();s['owner_cleanse_capability']=None;x=session(s)
            x.page=Mock();x.select_owned_character=Mock();x.wait=Mock(return_value=s);x.snapshot=Mock();x.click=Mock()
            raw=Path(folder)/'packets';raw.touch();d.run_cleanse(x,raw,'self')
            self.assertEqual(x.report['status'],'stopped_precondition');x.click.assert_not_called()


if __name__=='__main__': unittest.main()
