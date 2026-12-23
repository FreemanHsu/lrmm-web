"""Build the phase 11 evidence index. No live calls and no implicit sign-off."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
from datetime import date
import io
import json
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
BASE = '131f3a0b3095c940270f004b619d0b7d99f36ea9'
OLD = 'server/acceptance/v010/matrix/'
HISTORICAL = {
    '1e10ed4f11fb753766a1ff7f5db71dbab1d382704eb96182468a2adfee0075e3',
    '096db8e984ab1d12324fa5b1dc465c20b1f1b3810705b9477d9103800f1b03ad',
}
BATCH = {'A1': [1, 2, 12, 16], 'A2': [3, 4, 5, 13], 'A3': [6, 7, 8, 10, 11, 20],
         'A4': [9, 21], 'A5': [14, 15, 18, 22], 'A6': [17, 19, 20, 21]}
EXTRA = {
    '11A03': 'HP 严格低于 40%，4338 优先于 8344。停战、转火和断流终止辅助，不续发',
    '11A04': '核 30 技能的资格、耗蓝、冷却和打断，双端区分命中、抵抗和未知，分测音效与音乐',
    '11A05': '按 v0.10 参数分列四模板首段、自然成长、模拟和预置',
    '11A06': '确认制作 201、代表套装和 +10 转手，故障注入单列',
    '11A08': '自动核 120 有向配方，网页核 2+85、反向、失败保护与绑定保底',
    '11A09': '自动核 80 阶段，网页验五段、1/2 三珠、138/139、201/202 红晶 3+5、401、重复悬赏、510、035/085/108/114 及材料用途。无取消入口登记差异',
    '11A12': '81 图逐图加载、碰撞、标记、图集和进退，分等级段实走，057 站出发 40 GP',
    '11A13': '死亡费用 440、9、0 GP 分测，回村满血蓝，旧点重登与宠物恢复另核',
    '11A14': '本人和旁观端逐席核伤害、实际治疗及收益，断线资格和重登单列',
    '11A15': '报价、取消再成交，锁后断线、丢响应、过期、并发、刷新和独立重登逐笔查原号，第三端无私有数据',
    '11A16': '一页仅一个有效订阅，旧会话无写权，重启重新认证，不重放',
    '11A17': '查提示和无写入口，不执行破坏性动作',
    '11A18': '单人建会，撤权后旧菜单不能写，重登读会籍',
    '11A19': '保留 I26 管理公告只读，逐项验边界无误导、无越权写入',
    '11A20': '已开放 1330 腰带穿脱、满包拒绝，其他宠装不扩围',
    '11A21': '不执行旧扩槽、售弃、改造、保护道具及后续剧情操作',
    '11A22': '另核屏蔽与解除、过期名册和私聊收件范围',
    '11B01': '四档 Chrome 各 20 场景，实机 macOS Chrome/Safari、Windows 11 Chrome 分测中文输入、点击、交易取消、刷新及退出',
    '11B02': '相同设备 60 Hz，050 单人与多人各 3×10 分钟，每版 30 次切图、10 次断流。就绪帧间隔与操作至第二帧 p95 ≤33.4/100 ms，切图 p95 与核位率各 ≤基线 120%，零基线新增及冻结超过一秒逐次核查',
    '11B03': '独立恢复核账后单角色同次登录净活跃 ≥7200 秒，刷新和断流后保持登录。另验普通新号自然 Lv50、其他模板首段及 1911/2035/2034 收益',
    '11B04': '分测多人、慢 SSE、重连、结算、退出。按影响判断容量与长稳，旧 66 小时不抵扣',
    '11C01': '空库、自研 v0.9 合成档两次独立升级、新资产读回及冲突样本。核 schema、资源、内容与回执，不导入原服',
    '11C02': '停写清租约及待存，新集群恢复核账，120 分钟后写增量、重启并重登。分别演练写前撤回、写后保全增量及 PID 异常',
    '11D01': '独立副本先回归 401 和琥珀球，另从无增量版发布新任务与宠物，旧页、热缓存和全新环境核地图、图集、过期预览、获核、培养、交付、图鉴及重登',
    '11D02': '独立副本核运营与只读权限、规则预设与自定义、过期报价、并发、中断、恢复、停用和降级阻断，回归未变任务、背包、宠物及交易',
}
SPECIAL = {
    'W07': '空槽、一宠、三宠同格分辨。召回、换图、重登清旧标记',
    'W08': '同屏队员按授权显示，离图、离队和不可见后隐藏',
    'I09': '只关音效，音乐不变，战斗和拾取静音，重开不重放',
    'I10': '调音效音量，音乐不变，测零值、恢复、切图及换号',
    'I16': '对照拒绝陌生人私聊、按名拉黑与解除。既有好友和第三端另验，不推定全局拒收',
    'I26': '只读管理员公告，常驻条单核，普通玩家无广播或活动发奖权',
    'B103': '1330 单件穿戴，逐实例核加成，重复确认不复制',
    'B104': '满包卸带拒绝并保留，腾位后仅返一件，再交易和重登',
    'K12': '核单件饰品槽与冲突提示，不以穿戴成功推断第二槽',
    'L02': '同源入口选择世界，旧选服列表取消，失败不回落',
    'W25': '单世界换图，核入图代次，无跨服切连接和旧操作重放',
    'I70': '单人创建公会，核重名与唯一会长，不触发旧集签',
}
# Later legacy observations supersede narrow early handoff notes where applicable.
CHECKPOINT = {
    'I60': '七，邀请撤回和服务端时限未证',
    'K30': '七，成交和取消、丢响应及双方重登有样本，双方权威查询仍缺',
    'B91': '八，攻击宠技双端位置、抵挡与结算前打断待验',
    'B112': '八 W，原服断流后合成失败已核账',
    'W27': '九，四次各 500 GP，末程即时落点与重登坐标不同，原因未证',
    'W37': '九，262 合法入口未证',
    'W56': '九，新增 8 个任务号含在途，145/146 与独立击杀信号待核',
    'I73': '十，邀请过期未取得服务端回执',
    'I89': '十 AZ，普通药水一瓶交存与领取，限当时样本',
}
WEB_ONLY = {'B09': '11B01', 'I01': '11A16', 'I04': '11A16', 'I07': '11A01,11A16',
            'I08': '11B02,11B04', 'I09': '11B02,11B03', 'I10': '11B01', 'I11': '11C01,11D01'}


def check(ok, context):
    if not ok:
        raise ValueError(context)


def table(path):
    # Freeze historical data even if a current checkout updates a contract or evidence sheet.
    raw = subprocess.check_output(['git', 'show', BASE + ':' + path], cwd=ROOT)
    return list(csv.DictReader(io.StringIO(raw.decode('utf8')), delimiter='\t'))


def index(rows, field, count):
    result = {r[field]: r for r in rows}
    check(len(result) == len(rows) == count, f'{field} must have {count} unique rows')
    return result


def joined(values):
    return ','.join(sorted(set(values)))


def batch(case):
    return joined(k for k, numbers in BATCH.items() if int(case[-2:]) in numbers) if case.startswith('11A') else case[2:]


def disposition(row, review):
    key, finding = row['id'], review['finding']
    if key in SPECIAL:
        return SPECIAL[key]
    if finding == '延期':
        return f"{row['name']}不开放，核入口、范围提示和无写入。{review['delta']}"
    if review['ref'].startswith('skill:'):
        return f"按新键 {review['ref'][6:]} 验施法与实际结算，旧编号不移植。{review['delta']}"
    if finding == '待适配':
        return f"查{row['name']}入口和操作，缺失单列，不以相近按钮代签。{review['delta']}"
    if finding == '局部':
        return f"分测{row['name']}已有能力与差异。{review['delta']}"
    return review['delta']


def catalog():
    matrix = index(table(OLD + 'matrix.tsv'), 'id', 352)
    reviews = {}
    for r in table(OLD + 'review.tsv'):
        for key in r['ids'].split(','):
            check(key not in reviews, key)
            reviews[key] = r
    check(reviews.keys() == matrix.keys(), 'review IDs')
    coverage = index(table('research/s0/h/coverage.tsv'), 'id', 352)
    rules = index(table('server/design/rules.tsv'), 'id', 35)
    systems = {name: table('docs/original-client/systems/' + name + '.tsv')
               for name in ['actors', 'world', 'economy', 'session', 'interface']}
    web = index(table('docs/original-client/resources/crosswalk.tsv'), 'web', 102)
    links = defaultdict(list)
    for name, r in web.items():
        if r['research'] == '-':
            check(name in WEB_ONLY, name)
        else:
            for key in r['research'].split(','):
                links[key].append('WEB:' + name)
    check(links.keys() == matrix.keys() and sum(map(len, links.values())) == 941, 'WEB mapping')
    old = index(table(OLD + 'runtime.tsv'), 'case', 30)
    cases = index(table(OLD + 'handoff.tsv'), 'case', 30)
    check(hashlib.sha256((HERE / 'focus.tsv').read_bytes()).hexdigest() ==
          '8f891eccf81da23b8559d08508a69b6e02f0cc09ad925e25e47b9b1bf14f476b', 'plan appendix drift')
    with (HERE / 'focus.tsv').open(encoding='utf8') as f:
        focus = index(list(csv.DictReader(f, delimiter='\t')), 'case', 30)
    flows = index(table(OLD + 'flows.tsv'), 'flow', 16)
    related = defaultdict(set)
    for case, c in cases.items():
        for key in c['ids'].split(','):
            related[key].add(case)
    check(len(related) == 169 and related.keys() <= matrix.keys(), 'original handoff')
    items = []
    for key, m in matrix.items():
        r = reviews[key]
        case = r['case']
        related[key].add(case)
        h = m['h']
        check(coverage[key]['decision_id'] == h and rules[h]['decision'] == m['h_policy'], key)
        file, line = m['source'].split('#L')
        src = systems[Path(file).stem][int(line) - 2]
        check(src['id'] == key and src['name'] == m['name'], m['source'])
        batches = {b for c in related[key] for b in batch(c).split(',')}
        if key in ('I09', 'I10', 'I11', 'I12', 'V07', 'V08', 'V09', 'V11', 'V12', 'V13'):
            batches.add('A2')
        if r['finding'] in ('延期', '取消'):
            batches.add('A6')
        items.append(dict(id=key, name=m['name'], batch=joined(batches), flow=m['flow'], case=case,
                          cases=joined(related[key]), web=joined(links[key]), h=h, h_policy=m['h_policy'],
                          policy=m['v010_policy'], finding=r['finding'], expected=disposition(m, r),
                          entry=m['new_web_ui'], go=m['go'], old_ref=r['ref'], old_capability=m['capability'],
                          decisions=joined(d for c in related[key] for d in cases[c]['decisions'].split(',')),
                          owner=old[case]['owner'], retest=m['gap'], source=m['source'], original_entry=src['entry'],
                          behavior=src['behavior'], exceptions=src['exceptions'], original=m['original'],
                          original_case=m['original_case'], legacy_web_s0=m['legacy_web_s0'],
                          phase=m['phase'], legacy_web_7_10=m['legacy_web_7_10'],
                          legacy_checkpoint=CHECKPOINT.get(key, '见阶段范围，不作单项补证')))
    check({x['h'] for x in items} == rules.keys() and {x['flow'] for x in items} == flows.keys(), 'rules/flows')
    scenarios = []
    for case, c in cases.items():
        history = old[case]
        check(focus[case]['old'] == history['status'], case)
        expected = focus[case]['focus'] + '。' + EXTRA.get(case, c['scenario'])
        scenarios.append(dict(id=case, batch=batch(case), flow=c['flow'], expected=expected, entry=c['refs'],
                              retest=c['limit'], owner=history['owner'], decisions=c['decisions'],
                              items=joined(k for k, cs in related.items() if case in cs),
                              old_status=history['status'], old_channel=history['channel'],
                              old_observation=history['observation'], old_evidence=history['evidence']))
    journeys = []
    for key, f in flows.items():
        case = '11A' + key[1:]
        check(cases[case]['flow'] == key and set(f['core_cases'].split(',')) <= matrix.keys(), key)
        journeys.append(dict(id=key, name=f['name'], case=case, batch=batch(case), core=f['core_cases'],
                             cases=joined(k for k, c in cases.items() if c['flow'] == key),
                             owner=old[case]['owner'], entry=cases[case]['refs'],
                             expected=focus[case]['focus'] + '。' + EXTRA.get(case, cases[case]['scenario']),
                             retest=cases[case]['limit'], old_acceptance=f['v010_acceptance']))
    crosswalk = []
    for key, row in web.items():
        ids = row['research'].split(',')
        targets = WEB_ONLY[key] if ids == ['-'] else joined(c for i in ids for c in related[i])
        crosswalk.append(dict(web='WEB:' + key, name=row['feature'], items=row['research'],
                              cases=targets, old_gap=row['gap']))
    return {'items': items, 'cases': scenarios, 'flows': journeys, 'web': crosswalk}


CHANNELS = {'合成', '原服离线', '自研接口', '自研网页', '服务负载', '存档演练', '管理页'}
RUN = 'date worktree commit binary package content schema system browser sample channel evidence reviewer'.split()
ROW = 'id action page accepted write event final relogin actual gap result'.split()


def unique(pairs):
    obj = dict(pairs)
    check(len(obj) == len(pairs), 'duplicate JSON field')
    return obj


def scalar(obj, fields):
    for key in fields:
        text = obj.get(key)
        check(isinstance(text, str) and text.strip() and not re.search(r'[\x00-\x1f]', text), key)


def digest(value):
    check(isinstance(value, str) and re.fullmatch('[a-f0-9]{64}', value), 'invalid SHA256')


def read_runs(base):
    for path in sorted((base / 'runs').glob('*.json')):
        run = json.loads(path.read_text(encoding='utf8'), object_pairs_hook=unique)
        scalar(run, RUN)
        check(set(run) == {*RUN, 'rows'} and isinstance(run['rows'], list) and run['rows'], path)
        check(re.fullmatch(r'[A-Za-z0-9_-]+', path.stem), path)
        check(date.fromisoformat(run['date']) >= date(2026, 12, 17), path)
        check(re.fullmatch('[0-9a-f]{40}', run['commit']), path)
        subprocess.run(['git', 'merge-base', '--is-ancestor', BASE, run['commit']], cwd=ROOT, check=True)
        check(run['channel'] in CHANNELS, path)
        for field in ('binary', 'package'):
            digest(run[field])
        ref = (ROOT / run['evidence']).resolve()
        check((ref.is_relative_to(HERE.parent) and not ref.is_relative_to(HERE)
               or ref == ROOT / 'server/acceptance/CLIENT-11.md') and ref.is_file()
              and ref.suffix in ('.md', '.tsv') and ref.stat().st_size > 0, 'report: ' + str(ref))
        yield path.stem, run


def evaluate(data, runs, target):
    check(target.keys() <= {'AC', 'D'}, 'unknown target')
    for value in target.values():
        digest(value)
        check(value not in HISTORICAL, 'historical package')
    records = {x['id']: x for group in ('items', 'cases', 'flows') for x in data[group]}
    for key, sheet in records.items():
        pin = target.get('D' if key.startswith('11D') else 'AC')
        sheet.update(package=pin or '未冻结', result='待验', actual='无本轮记录', gap='未复验', reviewer='未复核',
                     run='-', observations='-')
    for name, run in runs:
        seen = set()
        for row in run['rows']:
            scalar(row, ROW)
            key = row['id']
            check(key in records and key not in seen, 'unknown or duplicate ID ' + key)
            seen.add(key)
            sheet = records[key]
            status = row['result']
            check(status in {'通过', '失败', '待验', '不适用'}, key)
            check(set(ROW) <= row.keys() <= {*ROW, 'supersedes', 'reason', 'active_seconds', 'lv50_run'}, key)
            channel = run['channel']
            check(('reason' in row) == (status == '不适用'), key + ' reason')
            if status == '不适用':
                check(channel == '自研网页' and run['package'] not in HISTORICAL, key + ' boundary evidence')
                scalar(row, ['reason'])
                check(sheet.get('finding') in {'延期', '取消'} and key in row['reason'], key + ' 单项依据')
            if channel == '原服离线':
                check(status == '待验', key + ' legacy observations only')
            if status == '通过':
                allowed = {'11B04': '服务负载', '11C01': '存档演练', '11D02': '管理页'}.get(key, '自研网页')
                check(channel == allowed and run['package'] not in HISTORICAL, key + ' evidence type')
                check(all(row[f] not in {'-', '未知', '待验', '未核'} for f in ROW), key + ' incomplete')
                if key == '11B03':
                    seconds = row.get('active_seconds')
                    check(type(seconds) in (float, int) and 7200 <= seconds < float('inf'), key)
                    scalar(row, ['lv50_run'])
                    check(name != row['lv50_run'], 'natural and restored samples must differ')
                check(row['gap'] == '无' and row['actual'] not in ('-', '待验', '未知'), key + ' unresolved')
            summary = name + '/' + channel + '/' + status
            sheet['observations'] = ('' if sheet['observations'] == '-' else sheet['observations'] + ',') + summary
            if run['package'] != sheet['package']:
                continue
            if channel == '原服离线' or (status == '待验' and sheet['result'] != '待验'):
                continue
            if sheet['result'] != '待验':
                check(row.get('supersedes') == sheet['run'], key + ' requires explicit supersedes')
            sheet.update(result=status, actual=row['actual'], gap=row.get('reason', row['gap']),
                         reviewer=run['reviewer'], run=name)
    if records['11B03']['result'] == '通过':
        runs_by_id = dict(runs)
        sample = runs_by_id[records['11B03']['run']]
        ref = next(r['lv50_run'] for r in sample['rows'] if r['id'] == '11B03')
        other = runs_by_id[ref]
        check(other['channel'] == '自研网页' and other['package'] == sample['package']
              and other['sample'] != sample['sample'] and any(
                  r['id'] == '11B03' and r['result'] == '待验' and 'Lv50' in r['actual'] for r in other['rows']),
              'separate natural Lv50 route')
    return records


def render(rows):
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), delimiter='\t', lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode('utf8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='regenerate four TSV indexes')
    parser.add_argument('--strict', action='store_true', help='also reject pending or failed items')
    parser.add_argument('--show', metavar='ID', help='show one entry and every related observation')
    parser.add_argument('--template', nargs='+', metavar='ID', help='print a pending sample as JSON')
    args = parser.parse_args()
    data = catalog()
    if args.template:
        ids = {r['id'] for k in ('items', 'cases', 'flows') for r in data[k]}
        check(len(set(args.template)) == len(args.template) and set(args.template) <= ids, 'check IDs')
        rows = [{**dict.fromkeys(ROW, ''), 'id': key, 'result': '待验'} for key in args.template]
        print(json.dumps({**dict.fromkeys(RUN, ''), 'rows': rows}, ensure_ascii=False, indent=2))
        return
    target = json.loads((HERE / 'target.json').read_text(encoding='utf8'), object_pairs_hook=unique)
    runs = list(read_runs(HERE))
    records = evaluate(data, runs, target)
    for name, rows in data.items():
        path = HERE / (name + '.tsv')
        output = render(rows)
        if args.write:
            path.write_bytes(output)
        else:
            check(path.read_bytes() == output, f'{name}.tsv differs, inspect inputs then --write')
        print(name, len(rows), dict(Counter(r['result'] for r in rows)) if name != 'web' else '941 links')
    if args.show:
        evidence = [{**r, 'run': n, 'rows': [x]} for n, r in runs for x in r['rows'] if x['id'] == args.show]
        print(json.dumps([records[args.show], *evidence], ensure_ascii=False, indent=2))
    if args.strict:
        check(all(r['result'] in {'通过', '不适用'} for r in records.values()), '仍有待验或失败，禁止签收')


if __name__ == '__main__':
    try:
        main()
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
