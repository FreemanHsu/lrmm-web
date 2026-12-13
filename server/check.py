"""仅使用 server 目录和 Python 标准库的 S0 长期检查。"""
import csv,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def load(name):
    return json.loads((ROOT/name).read_text())
def main():
    if not __debug__:raise RuntimeError('检查需要开启断言')
    for path in ('world/check.py','contract/check.py','migration/test_projection.py','regression/test_compare.py'):
        subprocess.run([sys.executable,'-B',path],cwd=ROOT,check=True)
    world=load('world/057.json')
    hero=load('migration/synthetic.json')['hero']
    cases={x['case']:x for x in load('contract/examples.json')}
    entry=cases['refresh']['response']['world']
    assert int(entry['map'])==world['zone']==hero['now_zone_idx']
    assert entry['player']['cell']==world['spawn']==[hero['now_zone_x'],hero['now_zone_y']]
    with (ROOT/'design/rules.tsv').open() as f:
        decisions=list(csv.DictReader(f,delimiter='\t'))
    seen=set()
    for d in decisions:
        assert all(d.values()) and d['decision'] in {'保留','修复','重做','暂缓'}
        for span in d['operations'].split(','):
            lo,_,hi=span[1:].partition('-')
            for i in range(int(lo),int(hi or lo)+1):
                key=(span[0],i)
                assert key not in seen,key
                seen.add(key)
    assert seen=={(k,i+1) for k,n in zip('LVIBWK',[10,16,112,116,58,40]) for i in range(n)}
    assert len(decisions)==len({d['id'] for d in decisions})==35
    print('server: 352 decisions mapped, spawn consistent across contract, storage and map')
if __name__=='__main__':main()
