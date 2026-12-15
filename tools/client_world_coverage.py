"""Regenerate phase 9 coverage from checked-in tables, code and reviewed notes only."""
import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs/evidence/client-phase-9'
S0 = ROOT / 'research/s0'
REGISTRIES = ('map-registered-regions.json', 'map-frontier.json')
ALTERNATE_GATES = frozenset((90, 198, 297, 324, 351, 369, 666, 693))
# Append new {"maps":{"NNN":{"sha256":"..."}}} registries here after review.
ADDITIONAL_REGISTRIES = ('map-travel.json',)
BASE = set('002 003 006 014 017 023 025 057 059 063 111 112 113 114 130'.split())
SIX = set('015 021 033 050 052 060 067 081 082 083 084 160 161'.split())
PASSAGE = set('031 035 066 085 131'.split())
STATIC = set('036 038 086 087'.split())
OLD = BASE | SIX
LEGACY = {
    '002': '交付106·四', '003': '往返·B01', '006': '战斗·远征', '014': '交付105·远征',
    '017': '神树·B01', '023': '战斗·远征', '025': '打材料·四', '057': '任务·六',
    '059': '交付142·远征', '063': '购买·四', '111': '雪地传送·雪',
    '112': '战斗·雪', '113': '内移恢复·113', '114': '有限往返·114', '130': '初始发放·六',
}
# Attribute-level records only. Do not derive these from a completed map count.
OLD_CROSSINGS = {45: 'B01', 432: 'B01', 882: '雪', 900: '113', 891: '113',
                 909: '113', 918: '114', 927: '114'}
CHANGE_FIELDS = '地图 结论 合法进入 离开落点 战果或交互 去向 复活核查 资源缺口 步行门偏移 依据'.split()
ISSUES = {'no_exact_reverse': '反向四元组缺', 'no_landing': '无安全落点',
          'no_exit': '缺源格', 'ambiguous_source': '源属性多义'}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read_rows(path):
    with path.open(encoding='utf-8', newline='') as stream:
        return list(csv.DictReader(stream, delimiter='\t' if path.suffix == '.tsv' else ','))


def unique(rows, key):
    result = {}
    for r in rows:
        k = key(r)
        require(k not in result, f'重复键 {k}')
        result[k] = r
    return result


def zone_id(value):
    return f'{int(value):03d}'


def registries():
    result = {}
    for file in REGISTRIES + ADDITIONAL_REGISTRIES:
        specs = json.loads((ROOT / 'tools' / file).read_text(encoding='utf-8'))['maps']
        require(result.keys().isdisjoint(specs), f'重复登记 {file}')
        result.update({k: s['sha256'] for k, s in specs.items()})
    return result


def read_routes(script, gates):
    # This is a literal data block. Never execute JS to enumerate exits.
    require(script.count('const rows={') == 1, '步行表不存在或不唯一')
    table = script.split('const rows={', 1)[-1].split('\n};', 1)[0]
    source = {(g['origin'], g['attr'], g['destination'], g['layer']): k for k, g in gates.items()}
    selected, pairs = set(), set()
    for line in table.strip().splitlines():
        match = re.fullmatch(r"\s*'(\d{3}):(\d{3})(:alt)?':(\[.*\]),?", line)
        require(match, f'无法核对步行表 {line[:36]}')
        a, b, extra, raw = match.groups()
        attr, bounds, layer, arrival, pin = json.loads(raw)
        key = source.get((str(int(a)), str(attr), str(int(b)), str(layer)))
        require(key is not None and key not in selected and (a, b, extra) not in pairs and
                (not extra or (a, b, None) in pairs), f'未知或重复步行方向 {a}→{b}')
        require((key in ALTERNATE_GATES) == bool(extra), f'常用与备选门不符 {a}→{b}')
        g = gates[key]
        require(bounds == json.loads(g['exit_bounds']) and arrival == json.loads(g['arrival_bounds'])
                and len(pin) == 2 and all(lo <= n <= hi for n, lo, hi in zip(pin, bounds[::2], bounds[1::2])),
                f'出口或落点范围不符 {key}')
        require(int(g['open_cells']) and int(g['lip_cells']) and
                set(json.loads(g['issues'])) <= {'no_exact_reverse'}, f'不具备普通步行条件 {key}')
        selected.add(key)
        pairs.add((a, b, extra))
    return selected


def validate_gates(gates, zones, original):
    require(set(gates) == set(range(0, 1260, 9)), '140 条门偏移不完整')
    require(len(original) == 80 and original <= gates.keys(), '历史 80 门不完整')
    graph = defaultdict(set)
    endpoints = set()
    for k, g in gates.items():
        a, b = zone_id(g['origin']), zone_id(g['destination'])
        endpoints.update((a, b))
        require(g['id'] == f'gate:{k}' and g['source'].endswith(f's_gate.MYD@{k}')
                and a in zones and b in zones, f'门来源或地图错误 {k}')
        if k in original:
            graph[a].add(b)
            require(g['status'] == 'verified' and a in OLD | PASSAGE | STATIC
                    and b in OLD | PASSAGE | STATIC, f'历史门不在原有步行图内 {k}')
        reverse = [i for i, t in gates.items() if t['origin'] == g['destination']
                   and t['destination'] == g['origin']]
        exact = [i for i in reverse if gates[i]['attr'] == g['layer'] and gates[i]['layer'] == g['attr']]
        require(exact == json.loads(g['reverse_offsets']) and bool(reverse) == (g['reverse_map'] == '1'),
                f'反向门不符 {k}')
        issues = json.loads(g['issues'])
        require(set(issues) <= ISSUES.keys() and bool(issues) == (g['status'] == 'partial')
                and ('no_exact_reverse' in issues) == (not exact), f'门异常标记不符 {k}')
    require(set(graph) == (OLD | PASSAGE | STATIC) - {'130'}, '36 张历史步行图不符')
    require(len(endpoints - set(graph)) == 35 and len(zones.keys() - endpoints - {'130'}) == 129,
            '未登记图的普通门统计有误')
    require(sum(zone_id(g['origin']) in graph for g in gates.values()) == 88
            and sum(g['status'] == 'partial' for g in gates.values()) == 26, '门分类统计不符')
    return graph


def reached(graph, start):
    seen, queue = {start}, [start]
    for a in queue:
        for b in graph.get(a, ()):
            if b not in seen:
                queue.append(b)
                seen.add(b)
    return seen


def evidence(name):
    require(re.fullmatch(r'[A-Za-z0-9_-]+\.md', name) and not name.startswith('coverage'),
            f'依据须为同目录独立的 Markdown 记录 {name}')
    path = OUT / name
    require(path.is_file() and not path.is_symlink(), f'缺少依据 {name}')
    return path.read_text(encoding='utf-8')


def read_changes():
    with (OUT / 'coverage-updates.tsv').open(encoding='utf-8', newline='') as stream:
        updates = csv.DictReader(stream, delimiter='\t')
        require(updates.fieldnames == CHANGE_FIELDS, '增量表标题不符')
        return list(updates)


def additions(rows, zones, web, gates):
    visits, used = defaultdict(list), defaultdict(list)
    for r in rows:
        require(list(r) == CHANGE_FIELDS and all(isinstance(x, str) and x.strip() == x
                and not any(c in x for c in '|\r\n') for x in r.values()), '增量表字段错误')
        z, state = r['地图'], r['结论']
        require(z in zones and state in ('实玩', '途经', '受阻'), f'无效图号或结论 {z}')
        require(re.search(rf'(?<![0-9]){z}(?![0-9])', evidence(r['依据'])), f'依据缺少图号 {z}')
        require(r['战果或交互'] not in ('', '-', '待核'), f'缺少结果或受阻原因 {z}')
        if state == '实玩':
            require(z in web and all(r[k] not in ('', '-', '待核') for k in CHANGE_FIELDS[2:8]),
                    f'实玩记录不完整或未登记 {z}')
        offsets = [] if r['步行门偏移'] == '-' else r['步行门偏移'].split(',')
        require(len(offsets) == len(set(offsets)) and (not offsets or state != '受阻'), '重复或未通过的门')
        for key in offsets:
            require(key.isdecimal() and str(int(key)) == key and int(key) in gates, f'非法门偏移 {key}')
            gate = gates[int(key)]
            require(z in (zone_id(gate['origin']), zone_id(gate['destination'])), f'非本图方向 {z} {key}')
            if r['依据'] not in used[int(key)]:
                used[int(key)].append(r['依据'])
        visits[z].append(r)
    return visits, used


def gate_table(gates, original, selected, used):
    lines = ['源图\t源属性\t目标图\t目标层\ts_gate偏移\t源格\t可达边缘格\t落点范围\t可走落点\t精确反向偏移\t地图级反向\t六期步行表\t现行步行表\t静态异常\t历史例证\t本期证据']
    for key, g in sorted(gates.items(), key=lambda kv: tuple(int(kv[1][k]) for k in
                        ('origin', 'attr', 'destination', 'layer'))):
        issues = '、'.join(ISSUES[x] for x in json.loads(g['issues']))
        reverse = ','.join(map(str, json.loads(g['reverse_offsets'])))
        values = [zone_id(g['origin']), g['attr'], zone_id(g['destination']), g['layer'], str(key),
                  g['exit_cells'], g['lip_cells'], g['arrival_bounds'] or '-', g['open_cells'],
                  reverse or '-', g['reverse_map'], str(int(key in original)), str(int(key in selected)),
                  issues or '-', OLD_CROSSINGS.get(key, '-'), ','.join(used.get(key, [])) or '-']
        lines.append('\t'.join(values))
    return '\n'.join(lines) + '\n'



def expedition_routes(maps, npcs, calls):
    """Static script calls only. A MoveZone is not a walk gate or a verified trip."""
    towns, rabbits, kambu = (57,59,63), (1,4,5,7,8), (9,10,11,12,13)
    islands = (192,193,194,195)
    matrix = {}
    for script, base, places in [('D092',323,rabbits),('D093',331,kambu)]:
        for index,origin in enumerate(towns+places):
            function = f'{script}.0.{index+1}'
            if index>=3:
                destinations, pcs = towns, (23,32,41)
            elif script=='D093':
                destinations, pcs = places, (60,87,114,141,168)
            elif origin==57:
                destinations, pcs = islands, (35,63,91,114)
            else:
                destinations, pcs = places, (65,112,159,206,253)
            matrix[function] = base+index,origin,list(zip(pcs,destinations))
    speakers = unique([r for r in npcs if r['functions'] in matrix],lambda r:r['functions'])
    transfers = defaultdict(list)
    for row in calls:
        fn = row['function']
        if fn in matrix and row['api']=='MoveZone':
            match = re.fullmatch(r'%cnum,(\d+),254',row['args'])
            require(match is not None, f'探险队落点层或参数变化 {fn}')
            transfers[fn].append((int(row['positions']),int(match[1])))
    lines = ['来源图\tNPC\t出生格\t函数\t调用位置\t目标图\t目标层\t配置落点范围\t反向函数\t结论']
    for fn,(rid,origin,expected) in matrix.items():
        npc = speakers.get(fn)
        require(npc and npc['id']==npc['header']==str(rid) and int(npc['zone'])==origin
                and npc['status']=='verified' and transfers[fn]==expected, f'探险队方向变化 {fn}')
        for pc,dest in expected:
            zone = zone_id(dest)
            bounds = json.loads(maps[zone]['layers']).get('254')
            require(bounds and all(len(b)==4 and 0<=b[0]<=b[1]<256 and 0<=b[2]<=b[3]<256
                                   for b in bounds), f'探险队未核落点 {zone}')
            reverse = [key for key,(_,source,targets) in matrix.items()
                       if source==dest and any(other==origin for _,other in targets)]
            require(len(reverse)<=1, '探险队反向函数有歧义')
            fields = [zone_id(origin),str(rid),npc['x']+','+npc['y'],fn,str(pc),zone,'254',
                      json.dumps(bounds,separators=(',',':')),reverse[0] if reverse else '-', '仅静态']
            lines.append('\t'.join(fields))
    return '\n'.join(lines)+'\n', {zone_id(i) for i in (*rabbits,*kambu,*islands)}


def generate():
    zones = unique(read_rows(S0 / 'c/zone.csv'), lambda r: zone_id(r['idx']))
    maps = unique(read_rows(S0 / 'c/maps.csv'), lambda r: r['id'])
    client = unique(read_rows(S0 / 'h/client-maps.tsv'), lambda r: r['id'])
    art = unique(read_rows(ROOT / 'docs/original-client/resources/world-maps.tsv'), lambda r: r['id'])
    require(len(zones) == 201 and len(maps) == 228 and maps.keys() == client.keys()
            and set(zones) == {k for k, m in maps.items() if m['configured'] == '1'}
            and zones.keys() <= art.keys(), '201 张配置图与 228 份资源对账失败')
    registry = registries()
    published = {k for k, m in maps.items() if m['web_registry'] != 'unlisted'}
    require(published == OLD | PASSAGE | STATIC and published <= registry.keys() <= zones.keys(),
            '历史 37 图或当前登记不符')
    for z, digest in registry.items():
        require(digest == client[z]['client_sha256'], f'客户端 XMP 登记摘要不符 {z}')
    require({z for z in published if maps[z]['sha256'] != registry[z]} == {'031', '038'},
            '历史 031、038 版本差异已变化，需复审')
    six_report = (OUT.parent / 't1802-world/stage-acceptance.md').read_text(encoding='utf-8')
    played = re.findall(r'^\|(\d{3}) [^|]+\|[^|]+\|\d+\|$', six_report, re.M)
    require(len(played) == len(SIX) and set(played) == SIX and set(LEGACY) == BASE, '旧图去重依据不符')

    gates = unique(read_rows(S0 / 'c/gates.csv'), lambda r: int(r['id'].split(':')[1]))
    trace = json.loads((S0 / 'c/roundtrip.json').read_text(encoding='utf-8'))
    original = {int(k.split(':')[1]) for k in trace['web_gates']}
    graph = validate_gates(gates, zones, original)
    selected = read_routes((ROOT / 'web/daily-route.js').read_text(encoding='utf-8'), gates)
    require(selected - original == ALTERNATE_GATES and original <= selected,
            '现行步行门应覆盖历史门和四组双向备选门')
    walk = reached(graph, '057')
    require(len(walk) == 32 and walk == {z for z in zones if maps[z]['round_trip'] == '1'}
            and reached(graph, '111') == set('111 112 113 114'.split()), '历史步行组不符')
    exits, bad = Counter(), Counter()
    for key, g in gates.items():
        a, b = zone_id(g['origin']), zone_id(g['destination'])
        exits[a] += 1
        bad[a] += g['status'] != 'verified'
        if key in selected:
            require(a in registry and b in registry, f'步行表涉及未登记图 {key}')

    npcs = Counter(zone_id(n['birth_zone_idx']) for n in read_rows(S0 / 'c/npc.csv'))
    kinds = defaultdict(set)
    for m in read_rows(S0 / 'c/mob.csv'):
        for _, z, _, rate, *_ in json.loads(m['spawns']):
            if z and rate > 0:
                kinds[zone_id(z)].add(m['monster_type'])
    expeditions,guide_maps = expedition_routes(maps,read_rows(S0/'d/npcs.tsv'),read_rows(S0/'d/calls.tsv'))
    visits, used = additions(read_changes(), zones, registry, gates)
    counted = {z for z, entries in visits.items() if any(e['结论'] == '实玩' for e in entries)}

    text = f"""# 九 A · 原服地图覆盖

**本期新增实玩 {len(counted - OLD)} 图，复验 {len(counted & OLD)} 图。** 当前登记 {len(registry)} 图，网页步行表 {len(selected)} 个方向。以编号去重。仅登记、路过、门口折返、遇袭或受阻均不算新增。

|六期结束时的基线|数量|口径|
|---|---:|---|
|原服配置图|201|228 份 XMP 索引中另有 27 份无配置。编号不连续|
|网页已登记|37|早期 15 图与六期扩展 22 图。早期图即使只核过局部也保守归入复验|
|六期扩展|22|13 图完成玩法，5 图仅途经或探路，036、038、086、087 仅静态|
|步行图|36|057 组 32 图、111 组 4 图。130 无普通门|
|未登记|164|35 图涉及普通门，129 图无普通门。传送或特殊入口须另核|
|[有向门](coverage-gates.tsv)|140|步行表 88，含原 80 条与新增 8 条备选。未登记图有 26 条静态合格、26 条异常|
|[两支探险队](coverage-expeditions.tsv)|59|脚本调用单列，29 个去程、30 个回程。只读首轮不计到达，不加入步行表|

## 逐图

- 来源为 [配置](../../../research/s0/c/zone.csv) 的 s_zone 字节偏移。按三位编号联查 [地图和落点层](../../../research/s0/c/maps.csv)、[原图资源](../../original-client/resources/world-maps.tsv) 和 [客户端与服务端差异](../../../research/s0/h/client-maps.tsv)。每个编号均有 XMP。小图列为素材宽×高及地图表音乐编号，网页列仅表示资源登记，未核本地缓存或当前开服。
- 步行列为六期步行组或组外状态，斜线后为原表出边数。NPC 与怪物分别统计 [出生记录](../../../research/s0/c/npc.csv) 和 [正出现率物种](../../../research/s0/c/mob.csv)，不代表现场存在。资格列依次为配置等级、restriction、item_idx，复活列仅列配置层，脚本条件和实际复活点须实测。
- 历史依据见 [四](../../tasks/T1800-world-loop.md)、[B01](../../FEATURES.md)、[远征](../t1802-world/expedition.md)、[六](../t1802-world/stage-acceptance.md)、[雪](../../tasks/T408-natural-growth-route.md)、[113](../../tasks/T799-map113-live-driver.md)、[114](../../tasks/T820-map114-review.md)。旧证与本期分开。未验表示此清单没有实走依据，不能推断禁入。旧证中 085 入场遇袭阵亡，未验证通路安全。
- 差异列按对象、格区、层段拆分。格后数字为碰撞低位差异格数。031 只差对象，038 另有 11 格碰撞差异，须核原件和可走格。余属未绑定高位属性，不能视作出口。异常门数按出边统计。

|编号与名称|来源|网页|小图／曲|步行／门|NPC／种|资格|复活|历史依据|本期|差异与不足|
|---|---:|---|---|---|---|---|---:|---|---|---|"""
    lines = [text]
    for z, zone in sorted(zones.items()):
        m, h, artrow = maps[z], client[z], art[z]
        require(zone['name'] == m['name'] and zone['source'].startswith('s_zone@')
                and zone['revive_zone_layernum'] in json.loads(m['layers']), f'配置或复活层不符 {z}')
        group = '057' if z in walk else '111' if z in graph else '组外' if exits[z] else '无门'
        web = '早期' if z in BASE else '六期' if z in published else '新增' if z in registry else '未登'
        history = LEGACY.get(z) or ('实玩·六' if z in SIX else '探路·六' if z in PASSAGE else
                                    '静态·六' if z in STATIC else '未验')
        issues = []
        if h['changed_segments']:
            labels = {'objects34': '对象', 'cells': '格' + h['flag_bit0'], 'layers': '层'}
            issues.extend(labels[s] for s in h['changed_segments'].split(','))
        if bad[z]:
            issues.append(f'异常门{bad[z]}')
        if json.loads(m['extra_attrs']):
            issues.append('余')
        if z in STATIC | PASSAGE and z not in counted:
            issues.append('待实玩')
        if z not in published and z not in counted:
            if z in guide_maps:
                issues.append('[探险队仅静态](travel.md)')
            elif z in ('070', '071'):
                label = '五城入口、三城返程仅静态' if z == '070' else '入口待核、复活点返程仅静态'
                issues.append(f'[{label}](../client-phase-10/events.md#L398)')
            elif '187' <= z <= '191':
                issues.append('[足球场级别与返程仅静态](../client-phase-10/events.md#L410)')
            else:
                issues.append('管理房间' if z == '255' else '待核入口')
        present = '、'.join(sorted({r['结论'] for r in visits.get(z, [])})) or '—'
        if '实玩' in present:
            present = present.replace('实玩', '复验' if z in OLD else '新增')
        fields = [z + ' ' + m['name'], zone['source'][7:], web,
                  f"{artrow['mm_w']}×{artrow['mm_h']}/{artrow['col5']}", f'{group}/{exits[z]}',
                  f'{npcs[z]}/{len(kinds[z])}',
                  f"{zone['min_level']}–{zone['max_level']}/{zone['restriction']}/{zone['item_idx']}",
                  zone['revive_zone_layernum'], history, present, '、'.join(issues) or '—']
        lines.append('|' + '|'.join(fields) + '|')

    lines.extend(['', '## 本期增量', ''])
    if not visits:
        lines.append('尚未录入本期实走或受阻证据。')
    for z, entries in sorted(visits.items()):
        for e in entries:
            state = ('复验' if z in OLD else '新增') if e['结论'] == '实玩' else e['结论']
            detail = ' · '.join(e[k] for k in CHANGE_FIELDS[2:8] if e[k] not in ('', '-'))
            lines.append(f"- [{z} {state}]({e['依据']})　{detail}")
    lines.append("""
## 复核与追加

[门表](coverage-gates.tsv) 以 [s_gate](../../../research/s0/c/gates.csv) 字节偏移保留不同属性和落点层，落点范围按 x 最小、最大和 y 最小、最大排列。六期步行表取 [历史索引](../../../research/s0/c/roundtrip.json)，现行表取 [网页路线](../../../web/daily-route.js)。1 表示存在，0 表示无。历史例证只摘录可明确方向的样本，空白不推断未走。095→094、099→098 无地图级反向边。禁止凭反向地图相同补出通路。

在 [增量表](coverage-updates.tsv) 每次追加一行，结论为“实玩”“途经”或“受阻”。依据填写本目录独立 Markdown 文件名，正文含三位图号。实玩须写明游戏内进入、离开落点、可核结果、去向、复活点核查与资源缺口。未观察到复活应如实记录。受阻原因写入战果或交互栏。步行门偏移只填实际通过的方向，多项用英文逗号，无则填短横线。多次实玩同一图仅计一次。人工复核原始证据，生成器只检查字段、关联和去重。

新增独立资源清单时，在生成器 ADDITIONAL_REGISTRIES 中追加 tools 下的文件名。保留两份历史清单。仓库根运行 `python3 -B tools/client_world_coverage.py --write` 更新本页、门表和探险队表，不加参数只比对。""")
    return {'coverage.md': '\n'.join(lines) + '\n',
            'coverage-gates.tsv': gate_table(gates, original, selected, used),
            'coverage-expeditions.tsv': expeditions}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='refresh derived map and route tables')
    args = parser.parse_args()
    for name, content in generate().items():
        path = OUT / name
        if args.write:
            path.write_bytes(content.encode('utf-8'))
        elif not path.is_file() or path.read_bytes() != content.encode('utf-8'):
            sys.exit(f'{name} differs. Review the sources and rerun with --write.')
    print('World coverage OK: 201 configured maps, 140 directed gates.')


if __name__ == '__main__':
    main()
