from pathlib import Path
import ast,json,subprocess,hashlib
result={}
for name in ('fireball_growth_once','fireball_growth_assets'):
 path='tests/browser/'+name+'.py';old=ast.parse(subprocess.check_output(['git','show','HEAD:'+path],text=True));new=ast.parse(Path(path).read_text())
 oldexpr=next(n.args[0]for n in ast.walk(old)if isinstance(n,ast.Call)and isinstance(n.func,ast.Name)and n.func.id=='require' and len(n.args)>1 and isinstance(n.args[1],ast.Constant)and n.args[1].value in ('Fresh complete ordinary pocket1/208 Lv20 full HPMP required','Ordinary full208 source for selected map'))
 newexpr=next(n.value for n in ast.walk(new)if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='normal_source'for t in n.targets))
 assert ast.dump(oldexpr)==ast.dump(newexpr),name
 result[path]=dict(default_source_predicate_AST_identical=True,sha256=hashlib.sha256(Path(path).read_bytes()).hexdigest())
Path('var/t1784/default-predicates.json').write_text(json.dumps(result,indent=2)+'\n');print('PASS unchanged normal source predicates; recovery scope separately explicit')
