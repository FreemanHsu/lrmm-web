import ast,hashlib,json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'var/t1463';checks=[]
def ok(name,value):assert value,name;checks.append(name)
s=(ROOT/'tools/build_world_map_assets.py').read_text();tree=ast.parse(s)
values={n.targets[0].id:ast.literal_eval(n.value)for n in tree.body if isinstance(n,ast.Assign)and isinstance(n.targets[0],ast.Name)and n.targets[0].id in ('PINS','DEPENDENCY_PINS','EVIDENCE_SHA256')}
candidate=ast.parse((ROOT/'var/t1460/build_world_map_assets.py').read_text());ok('builder AST equals final T1460 candidate except reviewed docstring',ast.dump(ast.Module(body=tree.body[1:],type_ignores=[]))==ast.dump(ast.Module(body=candidate.body[1:],type_ignores=[])))
ok('five fixed named sources exclude alternate cursor',set(values['PINS'])=={'MixMaster.exe','data/sprite/et009.ina','data/sprite/et009.an','data/script/map.sct','data/script/h007.sct'})
ok('five exact decoder dependency digests',len(values['DEPENDENCY_PINS'])==5 and all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h for p,h in values['DEPENDENCY_PINS'].items()))
# Only extract pure integer/table validation, no builder import or output writes.
env={};nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name in ('require','map_table')];exec(compile(ast.Module(body=nodes,type_ignores=[]),'pure_world_map_table','exec'),env)
rows=['%s\tn%d\t%d\t0\t0\t0\t0\t0'%(i,i,1 if i<=36 else 0)for i in range(1,213)]
t=env['map_table']('\n'.join(rows));ok('zero x retained, not invented',t['130']['x']==0 and len(t)==212)
for label,mut in [('duplicate',rows+[rows[0]]),('negative',rows[:1]+[rows[1].replace('\t1\t0','\t-1\t0')]+rows[2:]),('out_of_bounds',[rows[0].replace('\t1\t0','\t800\t0')]+rows[1:]),('missing',rows[:-1])]:
 try:env['map_table']('\n'.join(mut))
 except ValueError:checks.append('reject '+label)
 else:raise AssertionError(label)
html=(ROOT/'web/index.html').read_text();scripts=re.findall(r'<script src="([^"]+)"',html)
ok('asset/UI precede world player',scripts.index('world-map/world-map-assets.js')<scripts.index('world-map-ui.js')<scripts.index('world-player.js'))
ok('native dialog and adapted marker wording','<dialog data-shell-panel' in html and 'id="world-map-panel"' in html and '当前位置标记为网页适配' in html)
player=(ROOT/'web/world-player.js').read_text();ok('clear and sync match existing minimap lifecycle',player.count('window.worldMapUI?.clear()')==player.count('window.minimapUI?.clear()') and 'window.worldMapUI?.sync(state,live.generation)'in player)
(OUT/'phase1-checks.json').write_text(json.dumps({'status':'passed_limited_static','checks':checks,'final_ui_reviewed':False,'browser_or_runtime_verified':False},indent=2)+'\n');print('PASS',len(checks),'finite static checks')
