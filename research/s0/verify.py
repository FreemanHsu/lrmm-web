"""S0 交叉验收。默认不要求镜像，--full 追加快照、ELF 和本地客户端核验。"""
from pathlib import Path
from collections import Counter,defaultdict
from urllib.parse import unquote
import csv,hashlib,json,re,subprocess,sys
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
SERVER=ROOT/'server'
def table(name):
    path=HERE/name
    with path.open() as f:
        rows=list(csv.DictReader(f,delimiter=',' if path.suffix=='.csv' else '\t'))
    assert all(None not in r and None not in r.values() for r in rows),name
    return rows
def summarize():
    out={}
    for name in ('a/assets','b/tables','d/scripts','d/npcs','d/quests','d/dynamic','e/features',
                 '../../server/contract/routes','../../server/contract/state','../../server/contract/events',
                 'h/client-maps','h/coverage'):
        rows=table(name+'.tsv')
        assert len(rows)==len({r['id'] for r in rows})
        out[name]=Counter(r['status'] for r in rows)
    for r in table('c/coverage.csv'):
        out['c/'+r['category']]=Counter({k:int(r[k]) for k in ('verified','partial','unknown','excluded')})
    out['g/historical']=Counter(verified=len(json.loads((SERVER/'regression/historical.json').read_text())))
    keys=['verified','partial','unknown','excluded']
    lines=['source\ttotal\t'+'\t'.join(keys)]
    for name,c in sorted(out.items()):
        assert not set(c)-set(keys)
        path=name+('.csv' if name.startswith('c/') else '.tsv')
        if name=='g/historical':path='../../server/regression/historical.json'
        assert (HERE/path).is_file()
        lines.append('\t'.join([path,str(c.total()),*[str(c[k]) for k in keys]]))
    body='\n'.join(lines)+'\n'
    if '--publish' in sys.argv:(HERE/'coverage.tsv').write_text(body)
    assert (HERE/'coverage.tsv').read_text()==body
    print(len(out),'coverage rows')
def join():
    b={r['id']:r for r in table('b/tables.tsv')}
    fields=defaultdict(dict)
    for r in table('b/fields.tsv'):
        cols=fields[r['table']]
        assert r['name'] not in cols and int(r['ordinal'])==len(cols)+1
        cols[r['name']]=r
    assert b.keys()==fields.keys() and sum(len(f) for f in fields.values())==2136
    keys=set()
    for r in table('b/keys.tsv'):
        ref=(r['table'],r['name'])
        assert ref not in keys
        keys.add(ref)
        for field in r['parts'].split(','):
            assert field.split('(')[0] in fields[r['table']]
    assert len(keys)==89
    for t,r in b.items():
        assert len(fields[t])==int(r['fields']) and sum(k==t for k,n in keys)==int(r['keys'])
    features={r['id']:r for r in table('e/features.tsv')}
    for r in table('h/coverage.tsv'):
        old=features.pop(r['id'])
        assert old['source'].replace('#L',':')=='REPO:'+r['source']
    assert not features
    names={r['id'] for r in table('c/maps.csv')}
    client=table('h/client-maps.tsv')
    assert names=={r['id'] for r in client} and sum(r['web_pin']=='match' for r in client)==37
    assert all(r['status']=='verified' for r in client if r['id'] in ('057','003','006','023'))
    for name in ('routes','state','events'):
        for r in table('../../server/contract/'+name+'.tsv'):
            for link in (r['source']+','+r.get('web_tokens',r.get('web_branch','-'))).split(','):
                if link=='-':continue
                path,n=link.split(':')
                assert 1<=int(n)<=len((ROOT/path).read_text().splitlines()),link
    for file in sorted(HERE.rglob('*.tsv'))+sorted(SERVER.rglob('*.tsv')):
        rows=table(str(file))
        if 'id' in rows[0]:
            assert len({row['id'] for row in rows})==len(rows),file
    print('cross-check: schema, maps, catalog, API references OK')
def publication():
    files=sorted(p for folder in (HERE,SERVER) for p in folder.rglob('*') if p.is_file() and '__pycache__' not in p.parts)
    files.append(HERE.parent/'README.md')
    paths={ROOT / k.removeprefix('REPO:') for k in json.loads((HERE/'g/sources.json').read_text())}
    paths.update(ROOT/k for k in json.loads((HERE/'c/provenance.json').read_text())['REPO'])
    paths.update(ROOT/r['source'].removeprefix('REPO:') for r in table('e/sources.tsv'))
    pattern=re.compile(r'-----BEGIN [A-Z ]*PRIVATE KEY-----|\b(?:[0-9]{1,3}\.){3}[0-9]{1,3}\b|(?:passwd|password|cookie|authorization|access_token)\s*[:=]\s*["\x27]?[A-Za-z0-9+/_=-]{6,}|[\w.]+@[\w.-]+\.(?:com|cn|net)\b',re.I)
    links=0
    for p in files:
        assert not p.is_symlink() and p.stat().st_size<1024*1024 and p.suffix in {'.md','.tsv','.csv','.py','.json','.sha256'},p
        content=p.read_text()
        assert not pattern.search(content),p
        if p.suffix!='.md':continue
        for href in re.findall(r'\]\(([^)\n]+)\)',content):
            if href.startswith(('https://','http://')):continue
            name,_,frag=unquote(href).partition('#')
            path=(p.parent/name).resolve() if name else p
            assert path.exists(),(p,href)
            if frag:assert 'id="'+frag+'"' in path.read_text(),(p,href)
            if path.is_file() and ROOT/'docs' in path.parents:paths.add(path)
            links+=1
    for r in table('e/mechanisms.tsv'):
        paths.update(ROOT/x for x in r['evidence'].split(';') if x.startswith(('docs/','tools/','gateway/')))
    paths.update(ROOT/x for x in ('docs/FEATURES.md','docs/CONTRACTS.md','tools/research_quest_entry.py',
                                  'tools/research_npc_dialog.py','tools/build_daily_routes.py',
                                  'docs/original-client/resources/world-npcs.tsv','docs/original-client/resources/world-quests.tsv'))
    pins=''.join(f'{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(ROOT)}\n' for p in sorted(paths))
    if '--publish' in sys.argv:(HERE/'references.sha256').write_text(pins)
    assert (HERE/'references.sha256').read_text()==pins
    print('publication:',len(files),'files,',links,'local links,',len(paths),'pinned references, largest',max(p.stat().st_size for p in files))
def run(script,*args):
    print('>',script,*args,flush=True)
    subprocess.run([sys.executable,'-B',script,*args],cwd=ROOT,check=True)
if __name__=='__main__':
    if not __debug__:raise ValueError('启用断言后重跑')
    run('server/check.py')
    for s in ['c/check','d/check','f/extract','g/extract','h/decisions','c/review']:
        run('research/s0/'+s+'.py')
    if '--full' in sys.argv:
        run('research/s0/a/inventory.py','--full')
        for s in ['b/schema','c/build','d/scan','d/dynamic','e/audit','h/clients','h/drop']:
            run('research/s0/'+s+'.py')
    else:
        run('research/s0/e/audit.py','--offline')
    summarize()
    join()
    publication()
