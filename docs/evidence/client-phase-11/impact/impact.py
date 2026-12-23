"""Read-only A–C replay queue. No service, private logs or candidate access."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'matrix'))
import matrix as m

BASE = '7be3120fe4fd433a8af67a21f36a9ddb59e04abe'
RC6 = '890f5f0398bdbfc2f92f50f3943cb0a0aea3af143aa2ad8c38a8345d115145d9'
# Each line covers ten frozen run numbers, starting with 001. D is excluded.
GROUPS = """
party party social social competition entry boundaries/run.py entry/draft.py desktop/run.py controls
feedback scope bands bands progression shops workshop relations coverage/run.py+abnormal/run.py upgrade/run.py+abnormal/run.py+recovery.py
revivecheck journal.py layers soundcheck channelcheck walking combatcheck dropcheck recovery.py+progression restart+recovery.py
upgrade/run.py+recovery.py storage bands+progression bands bands bands storage petchecks storage terrain
skillplay skillplay contribution contribution skillplay skillplay craftcheck corecheck bands announce
visibility limits limits progression corecheck castchange groupkeys jewelry panels impact.py
announce skillplay skillplay controls groupkeys visibility petchecks corecheck terrain relations
announce channelcheck panels journal.py bands bands - - compat/window.py+compat/peer.py panelviews
walkchecks visualchecks switchkeys partyexpiry compat/window.py+compat/peer.py performance/run.py+performance/series.py performance/run.py+performance/series.py mapreview jewelry terrain
bands visualchecks panels walkchecks compat/window.py+compat/peer.py
""".split()
SPECIAL = {
    '11B01': '双系统实机和两引擎，逐端核 POST、快捷键、焦点和输入法',
    '11B02': '同设备同负载复测 050、帧时、堆与断流，异版仅供对照',
    '11B03': '新包自然 Lv50 和独立恢复后单登净活跃 ≥7200 秒，另核模板与收益',
    '11B04': '核二进制和协议差异，单列无浏览器负载，不能证明 POST',
    '11C01': '独立库升级、备份、恢复与撤回，不能以同二进制代替新包部署',
    '11C02': '恢复后实玩、再写、重启、独立重登和核账',
    '11A15': '成交丢响应、刷新、断流、过期与双方独立重登，核单次结算',
}


def history(runs):
    path = (m.HERE / 'runs').relative_to(m.ROOT)
    lines = subprocess.check_output(['git','ls-tree',BASE+':'+str(path)], cwd=m.ROOT, text=True)
    frozen = []
    for line in lines.splitlines():
        _, _, oid, filename = line.split()
        raw = (m.HERE/'runs'/filename).read_bytes()
        blob = b'blob %d\0' % len(raw) + raw
        m.check(hashlib.sha1(blob).hexdigest() == oid, '旧记录改变 '+filename)
        name = Path(filename).stem
        frozen.append((name, runs[name]))
    m.check(len(frozen)==len(GROUPS)==95, '历史记录数')
    return frozen


def scripts(name):
    for s in GROUPS[int(name.split('-')[1])-1].split('+'):
        path = s if s.endswith('.py') else s+'/main.py'
        m.check((m.ROOT/'server/acceptance/client11'/path).is_file(), path)
        yield path


def observation(row):
    return tuple(row[k].strip() for k in ('accepted','write','event','final','relogin','actual'))


def guard(old, fresh):
    seen = {(r['id'], observation(r)) for _, run in old for r in run['rows']}
    samples = {run['sample'].strip() for _, run in old}
    for name, run in fresh:
        m.check(run['sample'].strip() not in samples, name+' 沿用旧样本')
        for row in run['rows']:
            m.check((row['id'], observation(row)) not in seen, name+' 复制旧观测 '+row['id'])


def by_id(runs):
    result = defaultdict(list)
    for name, run in runs:
        for row in run['rows']:
            result[row['id']].append(name)
    return result


def queue():
    runs = dict(m.read_runs(m.HERE))
    old = history(runs)
    target = json.loads((m.HERE/'target.json').read_text(), object_pairs_hook=m.unique)
    pin = target.get('AC')
    previous = m.evaluate(m.catalog(), old, {'AC':RC6})
    current = m.evaluate(m.catalog(), list(runs.items()), target)
    if pin and pin!=RC6:
        m.check(pin not in {r['package'] for _,r in old}, '历史参考包不可当新包')
    fresh = [(n,r) for n,r in runs.items() if r['package']==pin and pin!=RC6]
    guard(old, fresh)
    prior, incoming = by_id(old), by_id(fresh)
    rows = []
    for key, before in previous.items():
        if key.startswith('11D'):
            continue
        names = prior[key]
        refs = dict.fromkeys(s for name in names for s in scripts(name))
        boundary = before['result']=='不适用'
        after = current[key] if incoming[key] else None
        rows.append(dict(id=key, scripts=','.join(refs), rc6_selected=before['run'],
                         rc6_status=before['result'],
                         trace=' | '.join(n+'='+ '+'.join(scripts(n)) for n in names),
                         rc6_runs=','.join(n for n in names if runs[n]['package']==RC6),
                         references=','.join(n for n in names if runs[n]['package']!=RC6),
                         reuse='旧范围与依据' if boundary else '旧操作与对照值',
                         impact=SPECIAL.get(key, '网页核入口、限制、无写和本项理由' if boundary else
                                            '核同源 POST 受理、拒绝、回执、终态与重登，纯展示另核入口'),
                         retest=before['retest'], target=pin if pin!=RC6 and pin else '-',
                         target_runs=','.join(incoming[key]), selected=after['run'] if after else '-',
                         matrix_status=after['result'] if after else '待验',
                         gap=after['gap'] if after else '缺本次实测',
                         review='待人工复核'))
    m.check(len(rows)==396 and all(r['scripts'] for r in rows), 'A–C 清单不完整')
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--script', help='filter by exact relative script path')
    parser.add_argument('--missing', action='store_true', help='only pending/failed rows')
    parser.add_argument('--strict', action='store_true', help='require full A–C matrix coverage')
    args = parser.parse_args()
    rows = queue()
    counts = Counter(r['matrix_status'] for r in rows)
    print(len(rows), dict(counts), file=sys.stderr)
    writer = csv.DictWriter(sys.stdout, fieldnames=list(rows[0]), delimiter='\t', lineterminator='\n')
    writer.writeheader()
    if args.script:
        rows = [r for r in rows if args.script in r['scripts'].split(',')]
        m.check(rows, '没有对应脚本')
    for row in rows:
        if not args.missing or row['matrix_status'] in ('待验','失败'):
            writer.writerow(row)
    if args.strict:
        m.check(not (counts['待验'] or counts['失败']), '仍缺 A–C 复验')


if __name__ == '__main__':
    try:
        main()
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError) as err:
        sys.exit(str(err))
