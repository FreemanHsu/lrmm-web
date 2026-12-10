"""Only synthetic in-memory report-shaped fixtures; not future actual evidence."""
from copy import deepcopy
from pathlib import Path
import ast,hashlib,json,unittest
import expected_candidate as m
P=Path(__file__).resolve().parent;ROOT=P.parents[1]

def synthetic():
    old=[dict(skill=1,level=2,allocated_sp=8),dict(skill=2,level=1,allocated_sp=3)]+[dict(skill=k,level=0,allocated_sp=0)for k in (3,4,8)]
    def state(epoch,gold,skills):return dict(epoch=epoch,phase='online',world=dict(map='057',player=dict(name='1707120702',type=0,gold=gold),skill_points=12,skills=skills,skills_snapshot_complete=True))
    fresh=state(10,12345,deepcopy(old));final=state(12,8345,old+[dict(skill=7,level=0,allocated_sp=0)])
    # These booleans exercise the existing actual-schema validator, not authenticity.
    return dict(status='passed',actual_game_server=True,synthetic_events=False,ended_offline=True,normal_close_verified=True,source_hashes_stable=True,errors=[],terminal_state=dict(epoch=13,phase='offline',connected=False,transport=dict(last_close=dict(epoch=12,complete=True,roles=['login','manager','zone']))),steps=[dict(step='fresh_entry',state=fresh),dict(step='recovered',state=final)],requests=[dict(path='/api/skills/learn',body=dict(skill=7))])

class Checks(unittest.TestCase):
    def test_original_projection_and_query_exact(self):
        source=(ROOT/'tools/check_learning_result_save.py').read_text();fn=next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef)and n.name=='expected_rows')
        original=ast.get_source_segment(source,fn);candidate=(P/'expected_candidate.py').read_text();fn2=next(n for n in ast.parse(candidate).body if isinstance(n,ast.FunctionDef)and n.name=='expected_rows')
        self.assertEqual(original,ast.get_source_segment(candidate,fn2))
        self.assertEqual((P/'query.sql').read_bytes(),(ROOT/'var/t1363/query.sql').read_bytes())
        self.assertEqual(hashlib.sha256((P/'query.sql').read_text().strip().encode()).hexdigest(),'32505de9946feaedd990044cef020554c820b56f9b1b5e2f320f7ed0236b91a3')
        self.assertTrue(all(isinstance(n,(ast.Expr,ast.FunctionDef))for n in ast.parse(candidate).body))
    def test_synthetic_complete_no_mutation(self):
        r=synthetic();before=deepcopy(r);out=m.expected_seven(r)
        self.assertEqual(out,[[0,8345,12,0,1],[1,1,2,8,1],[1,2,1,3,1],[1,3,0,0,1],[1,4,0,0,1],[1,7,0,0,1],[1,8,0,0,1]])
        self.assertEqual(r,before);self.assertTrue(m.matching_rows(out,out))
    def test_wrong_report_rejected(self):
        mutations=[lambda r:r.update(status='failed'),lambda r:r.update(failure='protected asset changed'),lambda r:r.update(synthetic_events=True),lambda r:r.update(ended_offline=False),lambda r:r.update(source_hashes_stable=False),lambda r:r['steps'].append(deepcopy(r['steps'][-1])),lambda r:r['steps'][0]['state']['world']['skills'].append(dict(skill=7,level=0,allocated_sp=0)),lambda r:r['steps'][-1]['state']['world']['player'].update(gold=8346),lambda r:r['steps'][-1]['state']['world'].update(skill_points=11),lambda r:r['steps'][-1]['state']['world']['skills'][-1].update(level=1),lambda r:r['steps'][-1]['state']['world']['skills'][0].update(allocated_sp=9),lambda r:r['requests'][0]['body'].update(skill=3),lambda r:r['requests'].append(deepcopy(r['requests'][0])),lambda r:r['terminal_state']['transport']['last_close'].update(roles=['zone']),lambda r:r['terminal_state'].update(epoch=14)]
        for i,change in enumerate(mutations):
            with self.subTest(case=i):
                r=synthetic();change(r)
                with self.assertRaises(ValueError):m.expected_seven(r)
    def test_types_bounds_and_missing_rows_rejected(self):
        for field,value in [('gold',True),('gold',1.0),('gold',2**32),('type',False)]:
            r=synthetic();r['steps'][-1]['state']['world']['player'][field]=value
            with self.subTest(field=field,value=value),self.assertRaises(ValueError):m.expected_seven(r)
        for change in (lambda w:w.update(skills_snapshot_complete=1),lambda w:w['skills'][-1].update(skill=True),lambda w:w['skills'][-1].update(allocated_sp=True),lambda w:w['skills'].pop(),lambda w:w['skills'].append(deepcopy(w['skills'][0]))):
            r=synthetic();change(r['steps'][-1]['state']['world'])
            with self.assertRaises(ValueError):m.expected_seven(r)
    def test_exact_sql_rows_match_only(self):
        expected=m.expected_seven(synthetic())
        variants=[expected[:-1],expected+[[1,9,0,0,1]],list(reversed(expected))]
        for index,value in [(1,True),(2,'12'),(4,2)]:
            rows=deepcopy(expected);rows[0][index]=value;variants.append(rows)
        rows=deepcopy(expected);rows[-2][2]=1;variants.append(rows)
        for rows in variants:self.assertFalse(m.matching_rows(rows,expected))
    def test_sources_remain_identical(self):
        pins=json.loads((P/'sources.json').read_text())['sources']
        self.assertTrue(all(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==sha for name,sha in pins.items()))

if __name__=='__main__':unittest.main(verbosity=2)
