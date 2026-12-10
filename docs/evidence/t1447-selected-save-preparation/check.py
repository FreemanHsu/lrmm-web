"""T1447 only synthetic future reports/SQL rows. No query/credential imports."""
from copy import deepcopy
from pathlib import Path
import ast,hashlib,json,sys,unittest
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
sys.path.insert(0,str(D));import expected_candidate as p
prior=json.loads((ROOT/'var/t1433-single7-02/report.json').read_text())

def future():
    # Intentionally synthetic future shape. Flags simulate schema only, never
    # written as an actual report or accepted source for transport.
    old=next(x['state']for x in prior['steps']if x['step']=='root_failed_current')
    f=deepcopy(old);f['epoch']=876
    q=deepcopy(f);q['epoch']=877
    terminal=deepcopy(prior['terminal_state']);terminal['epoch']=878;terminal['transport']['last_close']=dict(epoch=877,complete=True,roles=['login','manager','zone'])
    return dict(status='passed',actual_game_server=True,synthetic_events=False,normal_close_verified=True,ended_offline=True,source_hashes_stable=True,errors=[],
        completed_reentry_verified=True,completed_recovery_verified=True,zero_business=True,completed_refresh_zero_POST=True,
        completed_predecessor_mapping=dict(prior_epoch=874,fresh_epoch=876,full_assets=True,owner_exact=True,zero_business=True),
        steps=[dict(step='fresh_entry',state=f),dict(step='recovered',state=q),dict(step='completed_before_close',state=deepcopy(q))],terminal_state=terminal,
        requests=[dict(path=path,body=body,http_status=200)for path,body in zip(p.POSTS,[dict(select_character=True),dict(epoch=876,selection_id=1,slot=2,name='1707120702'),dict(epoch=876),{}])])

class Projection(unittest.TestCase):
    def test_exact_original_query_and_reused_functions(self):
        self.assertEqual(p.QUERY,(ROOT/'var/t1424/query.sql').read_text().strip())
        self.assertEqual(hashlib.sha256(p.QUERY.encode()).hexdigest(),p.QUERY_SHA256)
        self.assertEqual((D/'query.sql').read_bytes(),(ROOT/'var/t1424/query.sql').read_bytes())
        old=ast.parse((ROOT/'var/t1424/expected_candidate.py').read_text());new=ast.parse((D/'expected_candidate.py').read_text())
        for name in('expected_rows','valid_rows'):
            a=next(x for x in old.body if isinstance(x,ast.FunctionDef)and x.name==name);b=next(x for x in new.body if isinstance(x,ast.FunctionDef)and x.name==name)
            self.assertEqual(ast.dump(a,include_attributes=False),ast.dump(b,include_attributes=False))
    def test_expected_seven_rows_and_nonmutation(self):
        r=future();before=deepcopy((r,prior));rows=p.expected_completed_seven(r,prior)
        self.assertEqual(rows,p.TARGET_ROWS);self.assertTrue(p.matching_rows(rows,rows));self.assertEqual((r,prior),before)
    def test_future_failure_missing_recovery_business_or_identity_rejects(self):
        changes=[lambda r:r.update(status='failed'),lambda r:r.update(synthetic_events=True),lambda r:r.update(failure={'type':'AssertionError'}),lambda r:r.update(raw_archive_error='Error'),lambda r:r.update(completed_refresh_zero_POST=False),lambda r:r['steps'].pop(1),lambda r:r['steps'].append(deepcopy(r['steps'][1])),lambda r:r['requests'].insert(2,dict(path='/api/skill/self-effect',body={},http_status=200)),lambda r:r['requests'][2]['body'].update(epoch=True),lambda r:r['requests'][1]['body'].update(slot=True),lambda r:r['terminal_state']['transport']['last_close'].update(complete=False)]
        for change in changes:
            r=future();change(r)
            with self.assertRaises((ValueError,KeyError)):p.expected_completed_seven(r,prior)
    def test_all_six_skills_gold_sp_type_exact(self):
        for stage in range(3):
            for field,val in(('gold',True),('gold',7978625),('type',False)):
                r=future();r['steps'][stage]['state']['world']['player'][field]=val
                with self.assertRaises(ValueError):p.expected_completed_seven(r,prior)
            for idx in range(6):
                for field,val in(('level',True),('allocated_sp',1)):
                    r=future();r['steps'][stage]['state']['world']['skills'][idx][field]=val
                    with self.assertRaises(ValueError):p.expected_completed_seven(r,prior)
            r=future();r['steps'][stage]['state']['world']['skill_points']=3.0
            with self.assertRaises(ValueError):p.expected_completed_seven(r,prior)
    def test_original_failed_cannot_be_relabelled_or_receipt_unconfirmed(self):
        for change in(lambda r:r.update(status='passed'),lambda r:r['root_cast_receipt']['receipt'].update(status='unconfirmed'),lambda r:r['root_allocation_receipt']['receipt'].update(points=True),lambda r:r['requests'][2]['body'].update(skill=9)):
            old=deepcopy(prior);change(old)
            with self.assertRaises(ValueError):p.expected_completed_seven(future(),old)
        with self.assertRaises((ValueError,KeyError)):p.expected_completed_seven(prior,prior)
    def test_sql_rows_null_bool_float_duplicate_extra_wrong_count(self):
        expected=p.expected_completed_seven(future(),prior)
        variants=[expected[:-1],expected+[expected[-1]],expected[::-1]]
        for ri,col,value in((0,4,2),(0,1,-1),(0,2,None),(1,4,2),(5,2,0),(5,3,0),(0,1,7978624.0),(1,0,True)):
            rows=deepcopy(expected);rows[ri][col]=value;variants.append(rows)
        for rows in variants:self.assertFalse(p.matching_rows(rows,expected))

if __name__=='__main__':
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Projection))
    (D/'check-result.json').write_text(json.dumps(dict(status='synthetic_projection_checks_passed'if result.wasSuccessful()else'failed',tests=result.testsRun,SQL_executed=False,actual_future_read=False,query_sha256=p.QUERY_SHA256,synthetic_expected=p.TARGET_ROWS),indent=2)+'\n')
    raise SystemExit(0 if result.wasSuccessful()else 1)
