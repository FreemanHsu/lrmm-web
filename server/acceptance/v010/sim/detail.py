"""Print disaggregated progression, economy and timing. See README for units."""
from report import CLOCK, COST, INCOME, TRANSFER, grouped


def detail(rows):
    groups = list(grouped(rows))
    print('\n## 单人分段明细\n')
    print('同职业同阶段各列独立取 p50 / p95。时长单位为小时，空闲不参与净活跃计时。')
    print('领赠品、未售装备与剩余库存不折现。现金流各列单位为 GP / 有效小时。\n')

    def table(labels, metrics, precision):
        print('|职业|段上限|' + '|'.join(labels) + '|')
        print('|---|---:|' + '---:|' * len(labels))
        for x in groups:
            if x['mode'] != 'solo':
                continue
            cells = [' / '.join(f"{x[k+'_p'+p]:,.{precision}f}" for p in ('50', '95'))
                     for k in metrics]
            print(f"|{x['class']}|{x['stage']}|" + '|'.join(cells) + '|')
        print()

    table(['战斗', '移动', '补给', '换装', '任务', '组队', '空闲'],
          ['time_'+k+'_h' for k in CLOCK], 4)
    table(['打怪', '任务', '卖装备', '其他回收', '药品', '换装', '人物复活', '宠物复活', '技能', '旅行'],
          ['gp_'+k+'_h' for k in INCOME+COST[:6]], 1)
    table(['合成', '强化', '制作', '转入', '转出'],
          ['gp_'+k+'_h' for k in COST[6:]+TRANSFER], 1)
    print('零额表示该路线没有发生此项交易，不作为该功能验收依据。\n')
    print('## 分职业队伍明细\n')
    print('单位为人均每经过小时，包含队伍等候和刷新。余额为各席期末余额的均值。')
    print('每个种子独立一队，先按席位换算再求队内均值，同职业各列独立取 p50 / p95，余额另列 p05。\n')
    print('|职业|段上限|人数|队数|有效小时|含等候小时|XP/h|收入/h|支出/h|净额/h|余额 p05 / p50 / p95|')
    print('|---|'+'---:|'*10)
    for x in groups:
        if x['mode'] != 'party':
            continue
        cells = []
        for k in ('active_h', 'elapsed_h', 'xp_elapsed_h', 'income_elapsed_h', 'spend_elapsed_h',
                  'net_elapsed_h', 'close'):
            pcts = ('5', '50', '95') if k == 'close' else ('50', '95')
            precision = 3 if k in ('active_h', 'elapsed_h') else 0
            cells.append(' / '.join(f"{x[k+'_p'+p]:,.{precision}f}" for p in pcts))
        print(f"|{x['class']}|{x['stage']}|{x['size']}|{x['n']}|" + '|'.join(cells) + '|')
