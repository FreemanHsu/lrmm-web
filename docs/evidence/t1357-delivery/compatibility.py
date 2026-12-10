from pathlib import Path
import ast,subprocess,json
p='tests/browser/test_learning_playable_live.py';old=ast.parse(subprocess.check_output(['git','show','714c859f:'+p],text=True));new=ast.parse(Path(p).read_text());unchanged=[]
for n in old.body:
 if not isinstance(n,ast.FunctionDef)or n.name in ('main','run_target_learning'):continue
 m=next(m for m in new.body if isinstance(m,ast.FunctionDef)and m.name==n.name)
 for tree in (n,m):
  for t in ast.walk(tree):
   if isinstance(t,ast.Constant)and isinstance(t.value,str):
    for name in ('worldPreview','skillLearningUI','npcUI'):t.value=t.value.replace('window.'+name,name)
 assert ast.dump(n)==ast.dump(m),n.name
 unchanged.append(n.name)
print(json.dumps({'old_function_AST_unchanged_except_window':unchanged},indent=2))
