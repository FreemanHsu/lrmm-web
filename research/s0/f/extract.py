"""静态两端审计。不 import 运行代码。"""
import io,sys,ast, csv, hashlib, re
from pathlib import Path
from collections import defaultdict,Counter
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
OUT=ROOT/'server/contract'
retire=set('arm delay fault teleporter resync quests/npc300-guidance quests/tree-handoff shop/buy-one'.split())
keep=set('events state logout characters/cancel characters/templates stop'.split())
phase={'characters':1,'login':1,'logout':1,'events':1,'config':1,'state':1,'move':2,'move-members':2,
       'move-actor':2,'player':3,'attack':3,'stop':3,'pickup':3,'inventory':4,'equipment':4,'shop':4,
       'storage':4,'pets':5,'core':5,'npc':6,'quests':6,'skill':6,'skills':6,'chat':7}
routes={};events=defaultdict(list);fields=defaultdict(set);state={};web=defaultdict(list)
assets={}
def read(p):
    s=p.read_text()
    assets[str(p.relative_to(ROOT))]=hashlib.sha256(p.read_bytes()).hexdigest()
    return s
def publish(file,body):
    if '--write' in sys.argv:file.write_text(body)
    else:assert file.read_text()==body,file
def save(name,header,rows):
    with io.StringIO() as f:
        w=csv.writer(f,delimiter='\t',lineterminator='\n')
        w.writerow(header.split());w.writerows(rows)
        publish(OUT/(name+".tsv"),f.getvalue())
def keys(obj,prefix=''):
    for k,v in zip(obj.keys,obj.values):
        if k is None:continue
        key=prefix+k.value
        state[key]=loc(k)
        if isinstance(v,ast.Dict):keys(v,key+'.')
def loc(node):
    return f'{file.relative_to(ROOT)}:{node.lineno}'
for file in sorted((ROOT/'gateway').glob('*.py')):
    tree=ast.parse(read(file))
    for f in ast.walk(tree):
        if not isinstance(f,(ast.AsyncFunctionDef,ast.FunctionDef)):continue
        if file.stem in ('standalone','bridge') and f.name in ('api_post','http'):
            tests=[n.test for n in f.body if isinstance(n,ast.If)] if f.name=='api_post' else ast.walk(f)
            for n in tests:
                if not (isinstance(n,ast.Compare) and ast.unparse(n.left)=='path'):continue
                if f.name=='http' and not isinstance(n.ops[0],ast.Eq):continue
                if not isinstance(n.ops[0],(ast.Eq,ast.In)):continue
                for x in ast.walk(n.comparators[0]):
                    if isinstance(x,ast.Constant) and str(x.value).startswith('/api/'):
                        path=x.value[5:]
                        if file.stem=='standalone' or path not in routes:
                            routes[path]=('GET' if f.name=='http' else 'POST',loc(x))
        if (file.stem,f.name) in [('standalone','state'),('entry','map_entry'),('character_creation_session','creation_summary')]:
            for node in f.body:
                if isinstance(node,ast.Return):
                    if isinstance(node.value,ast.Dict):keys(node.value,'world.' if f.name=='map_entry' else '')
                    else:
                        for a in node.value.keywords:state[a.arg]=loc(a)
    for n in ast.walk(tree):
        if (isinstance(n,ast.Subscript) and isinstance(n.ctx,ast.Store) and
            isinstance(n.slice,ast.Constant) and ast.unparse(n.value)=='self.world'):
            state.setdefault('world.'+n.slice.value,loc(n))
        if not isinstance(n,ast.Call):continue
        if ast.unparse(n.func)=='self.world.update':
            for a in n.keywords:
                if a.arg:state['world.'+a.arg]=loc(a)
        if not isinstance(n.func,ast.Attribute) or n.func.attr!='emit' or not n.args:continue
        arg=n.args[0]
        if isinstance(arg,ast.Constant) and isinstance(arg.value,str):
            events[arg.value].append(loc(n))
            fields[arg.value].update(a.arg or '**' for a in n.keywords)
def uses(name):
    return ','.join(locations[name][:4]) or '-'
locations=defaultdict(list)
listeners=defaultdict(list)
names=set(events)|{k.split('.')[-1] for k in state}
# 这些资源索引由本机导出，不属于消费事件的代码。出现新路径则停下复审。
generated=set('animations avatar-assets effect-assets game-catalog gameplay-assets npc-assets npc-marked-assets runtime-calibration world-data'.split())
for file in sorted((ROOT/'web').glob('*')):
    if file.suffix=='.js' and file.stem in generated:
        assert '/api/' not in file.read_text(),file
        continue
    if file.suffix not in ('.js','.html'):continue
    for lineno,line in enumerate(read(file).splitlines(),1):
        ref=f'{file.relative_to(ROOT)}:{lineno}'
        if file.name=='live-connection.js' and 'e.type' in line:
            for values,one in re.findall(r"\[([^\[\]]+)\]\.includes\(e.type\)|e.type==='([a-z0-9_]+)'",line):
                for name in re.findall(r"'([a-z0-9_]+)'",values) or [one]:listeners[name].append(ref)
        for key in set(re.findall(r'[A-Za-z0-9_]\w*',line)) & names:
            locations[key].append(ref)
        for s in re.findall(r"""['"`]/api/([\w/-]+)['"`]""",line):
            if s=='characters/' and 'startsWith' in line:continue
            if not s.endswith('/'):web[s].append(ref)
            else:
                choices={'equipment/':'equip unequip','pets/synthesis/':'open query',
                         'skill/':'monster-stun owner-weaken owner-bind',
                         'storage/':'pet gold purchase item' if 'choice.kind' in line else 'open quote detail pet_detail close'}
                for k in choices[s].split():web[s+k].append(ref+'*')
assert not web.keys()-routes.keys(),web.keys()-routes.keys()
rows=[]
for path,(method,ref) in sorted(routes.items()):
    plan='淘汰' if path in retire else '保留' if path in keep else '调整'
    stage='-' if path in retire else 'S'+str(phase[path.split('/')[0]])
    if path in ('storage/pet','storage/pet_detail','inventory/use-pet-stat'):stage='S5'
    if path in ('npc/starter-reward','inventory/enchant','inventory/synergy-upgrade','inventory/use-dye'):stage='S8'
    status='excluded' if path=='arm' else 'verified' if web[path] else 'partial'
    rows.append(['/api/'+path,method,ref,','.join(web[path]) or '-',status,plan,stage])
save('routes','id method source web status decision stage',rows)
print('routes',len(rows),Counter(r[4] for r in rows),Counter(r[5] for r in rows),[r[0] for r in rows if r[3]=='-'])
rows=[]
for key,refs in sorted(events.items()):
    old=key in ('connection','connection_error','codec_ready')
    plan='淘汰' if old or key in ('fault','delay','protocol','wire_update') else '保留' if key in ('phase','snapshot','character_selection') else '调整'
    rows.append([key,','.join(sorted(refs)),','.join(sorted(fields[key])) or '-',','.join(listeners[key]) or '-','excluded' if old else 'verified' if listeners[key] else 'partial',plan])
save('events','id source payload web_branch status decision',rows)
print('web only',sorted(k for k in listeners if k not in events))
print('events',len(rows),Counter(r[4] for r in rows),[r[0] for r in rows if r[3]=='-'])
rows=[]
for k,v in sorted(state.items()):
    plan='淘汰' if k.split('.')[0] in ('packet_counts','transport','delay_ms','dropped_old_updates','quest_handoff','npc300_guidance') else '保留' if k in ('epoch','entry_generation','phase','world','ready','last_event_id','world.map','world.player.cell') else '调整'
    rows.append([k,v,uses(k.split('.')[-1]),'verified' if locations[k.split('.')[-1]] else 'partial',plan])
save('state','id source web_tokens status decision',rows)
print('state',len(rows),Counter(r[3] for r in rows))
publish(HERE/'sources.sha256',''.join(f'{v}  {k}\n' for k,v in sorted(assets.items())))
