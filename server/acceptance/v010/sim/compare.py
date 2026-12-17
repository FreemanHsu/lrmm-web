"""Compare archived/current runs with identical seeds, classes and action costs."""
from pathlib import Path
from report import STAGES, check, metrics, percentile, read
import argparse

TARGETS = {10: (20, 40), 20: (1, 2), 50: (6, 10), 100: (25, 35),
           150: (50, 70), 200: (80, 120)}


def pair(values, fmt=',.0f'):
    return ' / '.join(format(percentile(values, p), fmt) for p in (50, 95))


def compare(before, after):
    old, pre = read(before)
    new, post = read(after)
    check(old['archived'] and not new['archived'], 'check order')
    for key in ('params', 'classes', 'seeds'):
        check(old[key] == new[key], 'incompatible inputs', key)
    check(set(new['classes']) == set(range(4)), 'not all classes')
    check(new['params']['party_kills'] > 0 and len(new['seeds']) > 1, 'missing groups or seeds')
    print('# S8.2 调参前后配对复核\n')
    print(f"同一动作参数，每个模板 {len(new['seeds'])} 个种子。"
          '各列独立取 p50 / p95，最后一列为新版落入区间的种子数。')
    print('对照参数及输入指纹见[调参前](BEFORE.md)和[调参后](AFTER.md)。\n')
    print('|职业|达到|单位|目标|旧版|新版|新版区间内|')
    print('|---|---:|---|---:|---:|---:|---:|')
    issues = []
    for c in new['classes']:
        for level, (lo, hi) in TARGETS.items():
            key = str(level)
            unit, divisor = ('分钟', 60000) if level == 10 else ('小时', 3600000)

            def times(rows):
                return [r['Reached'][key]/divisor for r in rows
                        if r['Class'] == c and key in r['Reached']]

            x, y = times(pre), times(post)
            if not lo <= percentile(y, 50) <= hi:
                issues.append((c, level))
            print(f'|{c}|{level}|{unit}|{lo}–{hi}|{pair(x,".2f")}|{pair(y,".2f")}|'
                  f'{sum(lo <= t <= hi for t in y)} / {len(y)}|')
    print('\n## 单人现金流\n')
    print('每段合并四职业样本。按有效小时换算，保留最小段末余额。\n')
    print('|段上限|旧版每小时净额|新版每小时净额|新版药品/h|新版换装/h|新版段末余额最低|')
    print('|---:|---:|---:|---:|---:|---:|')
    for stage in STAGES:
        def solo(rows):
            return [metrics(r) for r in rows if r['Mode'] == 'solo' and r['Stage'] == stage]

        a, b = solo(pre), solo(post)
        print(f"|{stage}|{pair([x['net_h'] for x in a])}|{pair([x['net_h'] for x in b])}|"
              f"{pair([x['gp_Potions_h'] for x in b])}|{pair([x['gp_Gear_h'] for x in b])}|"
              f"{min(x['close'] for x in b):,}|")
    print('\n## 重复刷取\n')
    print('每个角色从同一满级快照独立分支，按含等待的经过小时计算。\n')
    print('|目标|旧版净额/h|新版净额/h|新版相对旧版的中位数变化|')
    print('|---:|---:|---:|---:|')
    for target in (197, 1911, 2034, 2035):
        def rates(rows):
            return [metrics(r)['net_elapsed_h'] for r in rows
                    if r['Mode'] == 'pressure' and r['Target'] == target]

        a, b = rates(pre), rates(post)
        print(f"|{target}|{pair(a)}|{pair(b)}|{percentile(b,50)/percentile(a,50)-1:+.1%}|")
    check(not issues, 'out-of-window median', issues)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('before', type=Path)
    parser.add_argument('after', type=Path)
    args = parser.parse_args()
    compare(args.before, args.after)
