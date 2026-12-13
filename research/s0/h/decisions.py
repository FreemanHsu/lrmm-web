"""把决策与原版目录做一对一覆盖检查，默认只比较。"""
import csv,sys
from pathlib import Path
from collections import Counter
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
def load(p):
    with p.open() as f:return list(csv.DictReader(f,delimiter='\t'))
def expand(expr):
    for rng in expr.split(','):
        a,_,b=rng.partition('-')
        for i in range(int(a[1:]),int(b or a[1:])+1):
            yield f'{a[0]}{i:02d}'
def check():
    decisions=load(ROOT/'server/design/rules.tsv')
    by_id={}
    assert len(decisions)==len({d['id'] for d in decisions})
    for row in decisions:
        assert all(row.values())
        for k in expand(row['operations']):
            assert k not in by_id,k
            by_id[k]=row
    out=['id\tsource\tdecision_id\tdecision\tstatus']
    for name in ('session','actors','interface','economy','world'):
        file=ROOT/f'docs/original-client/systems/{name}.tsv'
        for i,r in enumerate(load(file),2):
            k=r['id']
            d=by_id.pop(k)
            out.append('\t'.join((k,f'{file.relative_to(ROOT)}:{i}',d['id'],d['decision'],'verified')))
    assert not by_id and len(out)==353
    path=HERE/'coverage.tsv'
    if '--write' in sys.argv:path.write_text('\n'.join(out)+'\n')
    assert path.read_text().splitlines()==out
    print(len(decisions),Counter(d['decision'] for d in decisions),Counter(r.split('\t')[3] for r in out[1:]))
if __name__=='__main__':check()
