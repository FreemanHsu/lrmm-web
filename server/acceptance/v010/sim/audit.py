"""Extra controls run only against a candidate with the expansion and workshop."""
from collections import defaultdict
from statistics import mean
from report import STAGES, check, metrics, percentile

BOSSES = ('normal', 'boss180', 'boss200', 'rotate')
ORDERS = ('forward', 'reverse')
IV = ('iv-min', 'legacy', 'iv-max')


def extra_rows(stages):
    rows = {(mode, 200, 1, 0, 0) for mode in BOSSES}
    rows |= {(mode, s, 1, 0, 0) for mode in ('workshop', *IV) for s in stages}
    rows |= {(mode, s, 6, i, 0) for mode in ORDERS for s in stages for i in range(6)}
    rows |= {('restock', s, n, i, 0) for s in stages for n in (1, 2, 3, 6) for i in range(n)}
    return rows


def verify(r):
    mode = r['Mode']
    def value(key):
        check(len(r[key]) == len(r['Unit']) == 4, 'missing potion')
        return sum(x*y for x, y in zip(r[key], r['Unit']))
    check(value('Used') == r['CostUsed'] and value('Purchased') == r['GP']['Potions']
          and 0 <= r['Restock'] <= r['GP']['Potions'], 'potion ledger', r)
    for a, b, u, p in zip(r['StartStock'], r['EndStock'], r['Used'], r['Purchased']):
        check(min(a, b, u, p) >= 0 and b+u >= a+p, 'lost stock', r)
        if mode in ('restock', *BOSSES, *ORDERS, *IV):
            check(b >= a, 'not replenished', r)
    if mode in IV + ORDERS:
        iv = {'iv-min': -8, 'legacy': 0, 'iv-max': 8}.get(mode)
        if iv is None:
            iv = (-8, -4, -1, 1, 4, 8)[r['Seat']] * (-1 if mode == 'reverse' else 1)
        check(set(r['Profile']) == {iv}, 'profile mismatch', r)
    if mode in BOSSES:
        check(r['Bosses'] == (0 if mode == 'normal' else r['Kills']), 'bosses', r)
    if mode == 'workshop':
        i = STAGES.index(r['Stage'])
        check(r['Upgrade'] == (3,4,5,7,8)[i] and r['Target'] == (230,6091,236,6156,6292)[i]
              and r['EnhanceAttempts'] >= r['Upgrade'] and r['GP']['Craft'] > 0
              and r['GP']['Enhance'] > 0, 'workshop mismatch', r)
        if i == 0:
            check(1 <= r['MixAttempts'] <= 3 and r['GP']['Mix'] > 0, 'missing fusion', r)


def audit(rows, meta):
    groups = defaultdict(list)
    for r in rows:
        groups[r['Mode'],r['Stage'],r['Size']].append(r)
    def pair(values, fmt=',.0f'):
        return ' / '.join(format(percentile(values, p), fmt) for p in (50,95))

    print('\n## 分席资格和换序对照\n')
    print('四模板和种子合并。按角色编号从小到大逐席列出合格次数占击杀数比例。')
    print('party 为自然同装快照，restock 为八倍击杀数。forward 将宠物个体值按席位设为 −8、−4、−1、1、4、8，reverse 反序。')
    print('前后顺序仅改变个体值分布，角色 ID 和贡献资格规则均保持。最差席按同列所有样本合并后取最小值。\n')
    print('|阶段|场景|每席机会|席 1|席 2|席 3|席 4|席 5|席 6|最差席|')
    print('|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|')
    for s in STAGES:
        for mode in ('party', 'restock', *ORDERS):
            rs = groups[mode,s,6]
            n = sum(r['Kills'] for r in rs if r['Seat'] == 0)
            share = [sum(r['Eligible'] for r in rs if r['Seat'] == i)/n for i in range(6)]
            print(f'|{s}|{mode}|{n:,}|'+'|'.join(f'{x:.2%}' for x in [*share,min(share)])+'|')

    print('\n双人和三人队按同样口径分席列出。\n')
    print('|阶段|场景|人数|每席机会|席 1|席 2|席 3|最差席|')
    print('|---:|---|---:|---:|---:|---:|---:|---:|')
    for s in STAGES:
        for mode in ('party', 'restock'):
            for size in (2,3):
                rs = groups[mode,s,size]
                n = sum(r['Kills'] for r in rs if r['Seat'] == 0)
                share = [sum(r['Eligible'] for r in rs if r['Seat'] == i)/n for i in range(size)]
                values = [f'{x:.2%}' for x in share] + ['—'] * (3-size)
                print(f'|{s}|{mode}|{size}|{n:,}|'+'|'.join(values)+f'|{min(share):.2%}|')

    print('\n## 长场清货和补库\n')
    print(f"每个长场连续 {8*meta['params']['party_kills']} 杀。收尾回城卖可售装备，各种药补至不少于期初件数，超额库存不出售。")
    print('先按种子与职业求队内人均，再跨队取 p50 / p95。前四项为全场 GP，补库已包含在购药实付。')
    print('等值消耗按用掉的每瓶药乘当前商店报价，包括赠药和掉落药。最后两项按含等候的经过小时折算。')
    print('成本口径以消耗价值替换购药实付，不给药物掉落额外计收入。\n')
    print('|阶段|人数|卖装备|购药实付|其中补库|等值消耗|现金净额/h|按消耗成本净额/h|')
    print('|---:|---:|---:|---:|---:|---:|---:|---:|')
    for s in STAGES:
        for size in (1,2,3,6):
            teams = defaultdict(list)
            for r in groups['restock',s,size]:
                g = r['GP']
                m = metrics(r)
                adj = m['net_elapsed_h']+(g['Potions']-r['CostUsed'])/m['elapsed_h']
                teams[r['Seed'],r['Class']].append((g['Sale'],g['Potions'],r['Restock'],
                                                    r['CostUsed'],m['net_elapsed_h'],adj))
            cols = [pair([mean(t[i] for t in team) for team in teams.values()]) for i in range(6)]
            print(f'|{s}|{size}|'+'|'.join(cols)+'|')

    print('\n## 旧宠曲线与新个体边界\n')
    print('同一个自然快照的独立副本，保留物种、实级、加成及装备，按原生命与魔力比例向上取整。')
    print('仅对照战斗时长。IV 0 代表旧值曲线，此处不检验持久化升级。单位为每次击杀的战斗秒数 p50 / p95。\n')
    print('|阶段|−8|0|+8|')
    print('|---:|---:|---:|---:|')
    for s in STAGES:
        cols = [pair([r['Time']['Battle']/1000/r['Kills'] for r in groups[k,s,1]], '.2f') for k in IV]
        print(f'|{s}|'+'|'.join(cols)+'|')

    print('\n## 连续首领对照\n')
    print('同一 Lv190 附近快照，普通 2034、固定 1911、固定 2035 和 1911 ↔ 2035 轮转。')
    print('含实际跨图、各点独立刷新、回城清货和补库。人物经验为主宠分配后结算额，不外推全程速度。各列 p50 / p95。\n')
    print('|场景|末级|移动分钟|空闲分钟|人物 XP/经过小时|现金净额/经过小时|')
    print('|---|---:|---:|---:|---:|---:|')
    for key in BOSSES:
        rs = groups[key,200,1]
        values = [pair([r['Level'] for r in rs])]
        values += [pair([r['Time'][k]/60000 for r in rs],'.2f') for k in ('Move','Idle')]
        values += [pair([metrics(r)[k] for r in rs]) for k in ('xp_elapsed_h','net_elapsed_h')]
        print(f'|{key}|'+'|'.join(values)+'|')

    print('\n## 制作、强化、合成的独立分支\n')
    print('各阶段使用同一角色衍生的单人副本，先用已有自由材料，不足再战斗。只统计增量，结果不回流主线。')
    print('首段尝试 2+85，末段取得 1912、1905 并培养后合成 1268。各列 p50 / p95。\n')
    print('|阶段|物品|强化目标|强化次数|制作 GP|强化 GP|合成 GP|额外击杀|')
    print('|---:|---:|---:|---:|---:|---:|---:|---:|')
    for s in STAGES:
        rs = groups['workshop',s,1]
        values = [pair([r['EnhanceAttempts'] for r in rs])]
        values += [pair([r['GP'][k] for r in rs]) for k in ('Craft','Enhance','Mix')]
        values.append(pair([r['Kills'] for r in rs]))
        print(f"|{s}|{rs[0]['Target']}|+{rs[0]['Upgrade']}|"+'|'.join(values)+'|')
