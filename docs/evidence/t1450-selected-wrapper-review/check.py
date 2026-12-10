"""Finite static comparison and pure projection; never imports a wrapper."""
import ast, copy, hashlib, json, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
OLD=ast.parse((ROOT/'var/t1428_selected_save.py').read_text())
NEW=ast.parse((ROOT/'var/t1449_selected_save.py').read_text())
PURE=ast.parse((ROOT/'var/t1447/expected_candidate.py').read_text())
def calls(tree,name):
 return [x for x in ast.walk(tree) if isinstance(x,ast.Call) and isinstance(x.func,ast.Name) and x.func.id==name]
def dump(x):return ast.dump(x,include_attributes=False)
class Checks(unittest.TestCase):
 def test_query_and_transport_unchanged(self):
  query=(ROOT/'var/t1424/query.sql').read_text().strip()
  values={n.targets[0].id:ast.literal_eval(n.value) for n in PURE.body if isinstance(n,ast.Assign)}
  self.assertEqual(query,values['QUERY']);self.assertEqual(hashlib.sha256(query.encode()).hexdigest(),values['QUERY_SHA256'])
  self.assertEqual(len(calls(NEW,'run_fixed_query')),1)
  self.assertEqual(dump(calls(NEW,'run_fixed_query')[0]),dump(calls(OLD,'run_fixed_query')[0]))
  self.assertEqual(dump(calls(NEW,'load_credentials')[0]),dump(calls(OLD,'load_credentials')[0]))
 def test_source_precedes_dynamic_import(self):
  fn=next(n for n in NEW.body if isinstance(n,ast.FunctionDef)and n.name=='main')
  first=calls(fn,'module')[0].lineno
  source_checks=[n for n in ast.walk(fn)if isinstance(n,ast.Assert)and "frozen['source_sha256']" in ast.unparse(n)]
  self.assertTrue(any(n.lineno<first for n in source_checks),'actual source hashes must be verified before dynamic wrapper import')
  required=next(n for n in fn.body if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='required'for t in n.targets))
  self.assertIn('var/t1444_completed.py',ast.unparse(required))
 def test_pure_actual_projection_and_wrong_rows(self):
  self.assertTrue(all(isinstance(n,(ast.Expr,ast.Assign,ast.FunctionDef))for n in PURE.body))
  self.assertFalse(any(isinstance(n,(ast.Import,ast.ImportFrom))for n in ast.walk(PURE)))
  env={};exec(compile(PURE,'pure_expected_candidate','exec'),env)
  report=json.loads((ROOT/'var/t1444-completed01/report.json').read_text())
  prior=json.loads((ROOT/'var/t1433-single7-02/report.json').read_text())
  rows=env['expected_completed_seven'](report,prior)
  self.assertEqual(rows,env['TARGET_ROWS']);self.assertTrue(env['matching_rows'](rows,rows))
  for alter in ('boolean','duplicate','old_level','gp'):
   bad=copy.deepcopy(rows)
   if alter=='boolean':bad[0][4]=True
   if alter=='duplicate':bad.append(bad[-1])
   if alter=='old_level':bad[5][2:4]=[0,0]
   if alter=='gp':bad[0][1]+=4000
   self.assertFalse(env['matching_rows'](bad,rows),alter)
 def test_close_and_release_same(self):
  oldmain=next(n for n in OLD.body if isinstance(n,ast.FunctionDef)and n.name=='main')
  newmain=next(n for n in NEW.body if isinstance(n,ast.FunctionDef)and n.name=='main')
  oldtry=next(n for n in oldmain.body if isinstance(n,ast.Try))
  newtry=next(n for n in newmain.body if isinstance(n,ast.Try))
  self.assertEqual(dump(oldtry),dump(newtry))
  release=lambda fn:next(n for n in fn.body if isinstance(n,ast.If) and "console_logged_out" in ast.unparse(n.test))
  self.assertEqual(dump(release(oldmain)),dump(release(newmain)))
if __name__=='__main__':unittest.main(verbosity=2)
