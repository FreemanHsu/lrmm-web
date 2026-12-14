"""Reconcile simulation rows and summarize independent seeds with nearest ranks."""
import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha256
from itertools import product
import json
from math import ceil
from pathlib import Path
from statistics import mean

STAGES = (20, 50, 100, 150, 200)
LEVELS = (10, *STAGES)
INCOME = ('Kill', 'Quest', 'Sale', 'OtherSale')
COST = ('Potions', 'Gear', 'Revive', 'PetRevive', 'Skills', 'Travel', 'Mix', 'Enhance', 'Craft')
TRANSFER = ('TransferIn', 'TransferOut')
CLOCK = ('Battle', 'Move', 'Supply', 'Equip', 'Quest', 'Party', 'Idle')


def check(condition, *message):
    if not condition:
        raise ValueError(message)


def percentile(values, pct):
    return sorted(values)[ceil(len(values) * pct / 100) - 1]


def read(path):
    with path.open() as src:
        meta = json.loads(next(src))
        rows = [json.loads(x) for x in src]
    by_run = defaultdict(list)
    for row in rows:
        by_run[row['Seed'], row['Class']].append(row)
    expected = set(product(meta['seeds'], meta['classes']))
    check(set(by_run) == expected, 'missing seed or class')
    for key, items in by_run.items():
        solo = sorted((r for r in items if r['Mode'] == 'solo'), key=lambda r: r['Stage'])
        check([r['Stage'] for r in solo] == list(STAGES), 'bad stages', key)
        check(solo[0]['StartLevel'] == 1 and solo[0]['GP']['Open'] == 1000, 'start', key)
        check(solo[-1]['Level'] == 200, 'level', key)
        for a, b in zip(solo, solo[1:]):
            check(a['GP']['Close'] == b['GP']['Open'] and a['EndStock'] == b['StartStock']
                  and a['Level'] == b['StartLevel'], 'stage discontinuity', key)
        levels = [int(l) for r in solo for l in r['Reached']]
        times = [v for r in solo for v in r['Reached'].values()]
        check(sorted(levels) == list(LEVELS) and times == sorted(times), 'milestones', key)
        crystals = Counter()
        for r in solo:
            crystals.update(r['Materials'])
        check(all(crystals[k] == v for k, v in zip(('8624', '8627', '8630', '8633'), (8, 8, 8, 15))),
              'crystals', key, crystals)
        check(sum(r['Completed'] for r in solo) >= 11, 'quest count', key)
        if meta.get('expanded'):
            ids = {1, 2, *range(201, 210), *range(301, 308), *range(401, 408),
                   *range(501, 511), *range(601, 613), *range(701, 714), *range(801, 816)}
            chapters = [q for r in solo for q in r.get('Chapters', [])]
            check(len(chapters) == len(ids) and set(chapters) == ids, 'chapters', key)
            check(all(len(r.get('Chapters', [])) == r['Completed'] for r in solo),
                  'chapter accounting', key)
            check(sum(r['Bosses'] for r in solo) >= 16, 'boss count', key)
        bonus = meta['params']['party_kills']
        wanted = {('solo', stage, 1, 0, 0) for stage in STAGES}
        if bonus:
            wanted |= {('party', stage, n, i, 0) for stage in STAGES
                       for n in (1, 2, 3, 6) for i in range(n)}
            wanted |= {('pressure', 200, 1, 0, mob) for mob in (197, 1911, 2034, 2035)}
        if meta.get('audit'):
            from audit import extra_rows
            wanted |= extra_rows(STAGES)
        for r in items:
            mode = r['Mode']
            identity = (mode, r['Stage'], r['Size'], r['Seat'], r['Target'] if mode == 'pressure' else 0)
            check(identity in wanted, 'duplicate or unexpected row', key, identity)
            wanted.remove(identity)
            g = r['GP']
            income = sum(g[k] for k in INCOME)
            cost = sum(g[k] for k in COST)
            check(all(type(v) is int and v >= 0 for v in g.values()), 'negative amount', key)
            check(g['Open'] + income - cost + g['TransferIn'] - g['TransferOut'] == g['Close']
                  and g['Bound'] <= g['Close'], 'ledger', key)
            if meta.get('audit'):
                from audit import verify
                verify(r)
            wanted_kills = bonus * (8 if mode == 'restock' else 1)
            check(0 <= r['Eligible'] <= r['Kills'] and (mode in ('solo','workshop') or r['Kills'] == wanted_kills),
                  'eligibility or kills', key)
            check(r['Size'] > 1 or r['Eligible'] == r['Kills'], 'uncredited solo kill', key)
            check(set(r['Time']) == set(CLOCK) and all(x >= 0 for x in r['Time'].values()),
                  'invalid clock', key)
        check(not wanted, 'missing scenario', key, wanted)
    return meta, rows


def metrics(r):
    g = r['GP']
    active = sum(r['Time'][k] for k in CLOCK[:-1]) / 3600000
    elapsed = active + r['Time']['Idle'] / 3600000
    check(active > 0, 'zero active')
    income, cost = (sum(g[k] for k in cols) for cols in (INCOME, COST))
    out = dict(active_h=active, elapsed_h=elapsed, income_h=income / active,
               spend_h=cost / active, net_h=(income-cost) / active,
               income_elapsed_h=income / elapsed, spend_elapsed_h=cost / elapsed,
               net_elapsed_h=(income-cost) / elapsed, close=g['Close'],
               free=g['Close']-g['Bound'], xp_h=r['XP'] / active,
               xp_elapsed_h=r['XP'] / elapsed, eligible=r['Eligible'] / max(1, r['Kills']),
               kills=r['Kills'], deaths=r.get('Deaths', 0), sale=g['Sale'], core_rolls=r['CoreDrops'])
    out.update({f'time_{k}_h': r['Time'][k] / 3600000 for k in CLOCK})
    out.update({f'gp_{k}_h': g[k] / active for k in INCOME + COST + TRANSFER})
    return out


def grouped(rows):
    # Compute each seat's rate before averaging its party. Seats from the
    # same world and seed are correlated and do not increase sample size.
    groups = defaultdict(lambda: defaultdict(list))
    for r in rows:
        target = r['Target'] if r['Mode'] == 'pressure' else 0
        identity = (r['Mode'], r['Class'], r['Stage'], r['Size'], target)
        groups[identity][r['Seed']].append(metrics(r))
    for key, seeds in sorted(groups.items()):
        out = dict(zip(('mode', 'class', 'stage', 'size', 'target'), key))
        out['n'] = len(seeds)
        for metric in next(iter(seeds.values()))[0]:
            values = [mean(m[metric] for m in seats) for seats in seeds.values()]
            for pct in (5, 50, 95):
                out[f'{metric}_p{pct}'] = round(percentile(values, pct), 5)
        yield out


def render(meta, rows, digest):
    data = list(grouped(rows))
    print('# 四职业成长与收益对照')
    print(f"\n基准提交 `{meta['commit']}`，模拟输入树 SHA-256 `{meta['source_sha256']}`。")
    print(f"原始 JSONL SHA-256 `{digest}`，共 {len(rows):,} 行样本。")
    print(f"\n种子 {meta['seeds']}，职业 {meta['classes']}。每组样本量 {len(meta['seeds'])}。")
    print(f"\n参数 `{json.dumps(meta['params'],sort_keys=True)}`。")
    print(f"\n倍率 `{json.dumps(meta['rates'],sort_keys=True)}`。")
    print('\n## 首次到达的累计有效小时，p50 / p95\n')
    print('|模板|' + '|'.join(f'Lv{v}' for v in LEVELS) + '|')
    print('|---|' + '---:|' * len(LEVELS))
    for c in meta['classes']:
        line = []
        for l in LEVELS:
            times = [r['Reached'][str(l)] / 3600000 for r in rows
                     if r['Class'] == c and str(l) in r['Reached']]
            line.append(' / '.join(f'{percentile(times,p):.2f}' for p in (50, 95)))
        print(f'|{c}|' + '|'.join(line) + '|')
    if meta.get('expanded'):
        print('\n## 章节与首领\n')
        print('逐角色核对任务号集合、交付数和结晶。可重复悬赏各做一次。以下各列为所有完整路线的最小至最大值。\n')
        print('|段上限|交付任务|首领击杀|角色死亡|')
        print('|---:|---:|---:|---:|')
        for stage in STAGES:
            rs = [r for r in rows if r['Mode'] == 'solo' and r['Stage'] == stage]
            def span(k):
                values = [r.get(k, 0) for r in rs]
                return f'{min(values)}–{max(values)}'
            print(f"|{stage}|{span('Completed')}|{span('Bosses')}|{span('Deaths')}|")
    print('\n## 单人分段现金流\n')
    print('每列独立取分位数，小时收入、支出和净流入均按有效时长计算。\n')
    print('|模板|段上限|有效小时 p50 / p95|含等候小时 p50|收入/h p50|支出/h p50|净额/h p50 / p95|段末余额 p05 / p50 / p95|')
    print('|---|---:|---:|---:|---:|---:|---:|---:|')
    for x in data:
        if x['mode'] == 'solo':
            print(f"|{x['class']}|{x['stage']}|{x['active_h_p50']:.2f} / {x['active_h_p95']:.2f}|"
                  f"{x['elapsed_h_p50']:.2f}|{x['income_h_p50']:,.0f}|{x['spend_h_p50']:,.0f}|"
                  f"{x['net_h_p50']:,.0f} / {x['net_h_p95']:,.0f}|{x['close_p5']:,.0f} / "
                  f"{x['close_p50']:,.0f} / {x['close_p95']:,.0f}|")
    if not meta['params']['party_kills']:
        return
    print('\n## 同阶段队伍与满级回收\n')
    print('每队每个阶段固定击杀数，按席位先计算再平均。以下按模板和种子等权汇总。')
    print('队伍表为同阶段同职业同装备短场，除背包压力和补药外不回城清货。\n')
    print('|段上限|人数|合格比例均值|人均 XP/经过小时 p50|人均 GP 净额/经过小时 p50|')
    print('|---:|---:|---:|---:|---:|')
    for stage, n in product(STAGES, (1, 2, 3, 6)):
        rs = [r for r in rows if r['Mode'] == 'party' and r['Stage'] == stage and r['Size'] == n]
        teams = defaultdict(list)
        for r in rs:
            teams[r['Seed'], r['Class']].append(metrics(r))
        def team_p50(k):
            return percentile([mean(m[k] for m in seat) for seat in teams.values()], 50)
        print(f"|{stage}|{n}|{mean(r['Eligible']/r['Kills'] for r in rs):.1%}|"
              f"{team_p50('xp_elapsed_h'):,.0f}|{team_p50('net_elapsed_h'):,.0f}|")
    print('\n满级压力样本从同一通关角色分别出发，每场结束回城清货。\n')
    print('|怪物 ID|击杀|装备回收 p50 / p95|每经过小时净流入 p50 / p95|')
    print('|---:|---:|---:|---:|')
    for target in (197, 1911, 2034, 2035):
        ms = [metrics(r) for r in rows if r['Mode'] == 'pressure' and r['Target'] == target]
        def pair(k):
            return ' / '.join(f'{percentile([m[k] for m in ms], p):,.0f}' for p in (50, 95))
        print(f"|{target}|{meta['params']['party_kills']}|{pair('sale')}|{pair('net_elapsed_h')}|")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('rows', type=Path)
    parser.add_argument('--csv', type=Path)
    parser.add_argument('--detail', action='store_true')
    args = parser.parse_args()
    meta, rows = read(args.rows)
    if args.csv:
        data = list(grouped(rows))
        with args.csv.open('x', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=data[0])
            writer.writeheader()
            writer.writerows(data)
    render(meta, rows, sha256(args.rows.read_bytes()).hexdigest())
    if meta.get('audit'):
        from audit import audit
        audit(rows, meta)
    if args.detail:
        from detail import detail
        detail(rows)


if __name__ == '__main__':
    main()
