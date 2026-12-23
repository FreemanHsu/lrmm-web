"""Produce anonymous, distinct coverage counts from completed S8-E browser evidence."""
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from tests.integration import audit
from tests.recovery.restore.verify import verify


def render(folder):
    report = verify(folder, audit)
    assert report == json.loads((folder/'complete.json').read_bytes())['verified']
    now = defaultdict(set)
    old = defaultdict(set)
    names = dict(maps='地图',monsters='怪宠',items='物品',mix='有向配方')
    now['maps'].update(json.loads((folder/'report.json').read_bytes())['visited'])
    kills = Counter()
    for death in json.loads((folder/'kills-after.json').read_bytes()):
        kills[death['shares'][0]['species']] += 1
    now['monsters'].update(map(str,kills))
    for entry in json.loads((folder/'ledger-after.json').read_bytes()).values():
        for row in entry['items']:
            if row['current_state']:
                now['items'].add(str(row['current_state']['kind']))
        edits = defaultdict(list)
        for row in entry['pets']:
            edits[row['version']].append(row)
            if row['current_state']:
                now['monsters'].add(str(row['current_state']['kind']))
        for changes in edits.values():
            consumed = [r['prior'] for r in changes if not r['current_state']]
            if not consumed:
                continue
            product, = [r['current_state'] for r in changes if not r['prior']]
            main,sub = sorted(consumed,key=lambda p:p['slot']!=product['slot'])
            now['mix'].add(f"{main['kind']}+{sub['kind']}")
    assert len(now['maps'])==47 and now['mix']=={'2+85','197+193'}
    counts = []
    details = []
    for kind,label in names.items():
        with (HERE.parents[1]/'integration/coverage'/(kind+'.tsv')).open() as f:
            catalog = list(csv.DictReader(f,delimiter='\t'))
        old[kind] = {r['key'] for r in catalog if r['tested']=='1'}
        playable = {r['key'] for r in catalog if r['playable']=='1'}
        union = old[kind] | now[kind]
        assert union <= playable
        counts.append(f'|{label}|{len(catalog)}|{len(playable)}|{len(old[kind])}|{len(now[kind])}|{len(union)}|')
        details.append('- '+label+'　'+'、'.join(sorted(now[kind],key=lambda k:[int(n) for n in k.split('+')])))
    return f"""# v0.9 网页覆盖复核

[逐项状态与开放原因](../../integration/coverage/COVERAGE.md)保留 S8-C 提交时的实测列。以下按同一发布清单 v07 合并其登记 ID 与恢复后长测。定义按原始行数，其他列按键去重。

|类别|定义|可玩|S8-B/C 登记|独立 S8-E|合并去重|
|---|---:|---:|---:|---:|---:|
{chr(10).join(counts)}

S8-E 只计时钟和账本均复核通过的一轮。地图要求普通网页到达，另逐门复核 {report['gates']} 个有向出口。怪宠计实际结算的物种或实际取得的宠物，物品计流水出现过的新增或变更后实例，配方只计成功消耗双亲并产出新宠的方向。取得不等于穿戴、培养或完整通关。未计外观细节、预览和模拟。

## S8-E 实测键

{chr(10).join(details)}

## 实战击杀

物种号与击杀次数合计 {sum(kills.values())} 次。每个死亡事件只计一次，协作双方不重复加总。

|物种号|死亡次数|
|---|---:|
{chr(10).join(f'|{k}|{n}|' for k,n in sorted(kills.items()))}
"""


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=2:
        raise SystemExit('usage: covered.py <completed evidence dir>')
    print(render(Path(sys.argv[1])),end='')
