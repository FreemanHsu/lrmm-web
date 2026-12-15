"""Check the 9D delivery matrix. Private runs are optional and never copied."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import io
import json
import sys

import client_world_coverage as world
from client_world_coverage import OUT, ROOT, S0, read_rows, require, unique, zone_id

sys.path.insert(0, str(ROOT / 'gateway'))
from map_collision import load_collision

REPORT = OUT / 'coverage-delivery.tsv'
WEB = ROOT / 'web'
FIELDS = '地图 名称 配置偏移 本地资源 小图提示数 音乐 百轮在线代数 原服到达 九阶段网页实玩 具体玩法或受阻原因 复活层 复活观察 等级限制 限制码 物品号 版本差异 风险与复验条件'.split()


def audit_counts():
    from review_kambu_guides import RUNS, collect
    regions, totals, observed, online = {}, Counter(), Counter(), set()
    require(len(set(RUNS)) == len(RUNS) == 100, '现场批次变化')
    for run in RUNS:
        with (ROOT / 'var' / ('multi-' + run) / 'timeline.ndjson').open() as stream:
            rows = list(map(json.loads, stream))
        collect(run, rows, regions, totals, observed, contacts=())
        online.update((r['seat'], r['epoch']) for r in rows
                      if r['kind'] == 'audit' and r['phase'] == 'online')
    require((totals['audit'], totals['online'], len(regions), len(online)) ==
            (2473, 2126, 807, 780), '现场样本变化')
    return Counter(regions[key] for key in online)


def checked(name, manifest):
    raw = (WEB / name).read_bytes()
    require(manifest.get(name) == dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest()),
            f'缓存与资源清单不一致 {name}')
    return raw


def decode_script(raw, prefix, suffix):
    script = raw.decode().strip()
    require(script.startswith(prefix) and script.endswith(suffix), '地图脚本绑定不符')
    return json.loads(script[len(prefix):-len(suffix)])


def resources(registry):
    files = json.loads((ROOT / 'assets-manifest.json').read_bytes())['files']
    mini = decode_script(checked('minimap/maps.js', files), 'window.MINIMAPS=', ';')
    checked('minimap/atlas.png', files)
    bgm = json.loads(checked('map-bgm/manifest.json', files))
    art = unique(read_rows(ROOT / 'docs/original-client/resources/world-maps.tsv'), lambda r: r['id'])
    require(mini['maps'].keys() == registry.keys() == bgm['maps'].keys(), '小图、音乐登记范围改变')
    require(sorted(m['y'] for m in mini['maps'].values()) == list(range(0, mini['height'], 140))
            and mini['width'] == 280, '小图切片重叠或缺失')
    tracks = set(bgm['maps'].values())
    for name in ['map-bgm-assets.js', *(f'{n}.mp3' for n in sorted(tracks))]:
        raw = checked('map-bgm/' + name, files)
        require(hashlib.sha256(raw).hexdigest() == bgm['output_sha256'][name], '音乐文件错版')
    result = {}
    for z, digest in registry.items():
        base = '' if z == '057' else f'maps/{z}/'
        data = json.loads(checked(base + 'world.json', files))
        validation = json.loads(checked(base + 'world-validation.json', files))
        prefix = f'window.MAP_WORLDS = window.MAP_WORLDS || {{}}; window.MAP_WORLDS["{z}"] = '
        suffix = ';window.MAP_WORLD = window.MAP_WORLDS["057"];' if z == '057' else ';'
        require(data == decode_script(checked(base + 'world-data.js', files), prefix, suffix),
                f'网页与网关缓存不同 {z}')
        require(data['map'] == validation['map'] == z and
                validation['source_sha256'][f'map/{z}.xmp'] == digest == load_collision(data, z)[2],
                f'原件或碰撞绑定不符 {z}')
        for layer in ('ground', 'objects'):
            atlas = layer + '-atlas.png'
            require(data[layer + '_atlas'] == base + atlas, f'图集引用错误 {z}')
            checked(base + atlas, files)
        require(int(art[z]['col5']) == bgm['maps'][z], f'原曲编号不符 {z}')
        result[z] = len(mini['maps'][z]['hints']), bgm['maps'][z]
    return result


def disposition(z, registered, visits, guides, bad):
    if z == '255':
        return '管理房间，排除玩家验收'
    if not registered:
        if z == '070':
            return '五城到101层、274回三城仅静态，待核资格、实际非对战区域和返程'
        if z == '071':
            return '275、276指向复活点，待核合法入口与角色实际回迁，不能套用070落点'
        if '187' <= z <= '191':
            entry = '两套等级条件' if z <= '189' else '票券与体验条件'
            return f'{entry}仅静态，待核实际入口和{int(z)+539}的回程菜单'
        if z in guides:
            return '暂缓，核票种、往返脚本和隔离条件后再导入'
        if bad[z]:
            return '暂缓，先核异常门属性及安全落点，再审入口与资源'
        return '暂缓，先核合法入口、资格与返程，再导入'
    if visits:
        return '、'.join(dict.fromkeys(r['资源缺口'] for r in visits))
    if z == '184':
        return '暂缓，须单验巴勒特目的层与返程，不沿用183'
    if z == '085':
        return '暂缓，旧证有入场死亡，先核生存与退出'
    if z in ('086', '087'):
        return '暂缓，须先验证第五层安全通行和回迁'
    return '九阶段未计，需补普通页面进出、移动、交互或战果'


def generate(online):
    for name, content in world.generate().items():
        require((OUT / name).read_bytes() == content.encode(), f'先复核 {name}')
    zones = unique(read_rows(S0 / 'c/zone.csv'), lambda r: zone_id(r['idx']))
    versions = unique(read_rows(S0 / 'h/client-maps.tsv'), lambda r: r['id'])
    guides = {r['目标图'] for r in read_rows(OUT / 'coverage-expeditions.tsv')}
    bad = Counter(r['源图'] for r in read_rows(OUT / 'coverage-gates.tsv') if r['静态异常'] != '-')
    assets = resources(world.registries())
    require(online.keys() <= assets.keys() and len(online) == 30 and sum(online.values()) == 780
            and all(type(n) is int and n > 0 for n in online.values()), '在线代次与地图范围不符')
    visits = defaultdict(list)
    for r in world.read_changes():
        visits[r['地图']].append(r)
    require(visits.keys() <= online.keys(), '缺独立到达依据')
    output = io.StringIO()
    rows = csv.writer(output, delimiter='\t', lineterminator='\n')
    rows.writerow(FIELDS)
    for z, cfg in sorted(zones.items()):
        h = versions[z]
        changes = h['changed_segments'] or '同版'
        if 'cells' in changes:
            changes += f" / 碰撞差{h['flag_bit0']}格"
        records = visits[z]
        played = any(r['结论'] == '实玩' for r in records)
        verdict = ('复验' if z in world.OLD else '新增') if played else (
            '、'.join(sorted({r['结论'] for r in records})) or '未计')
        rows.writerow([z, cfg['name'], cfg['source'][7:], '已核' if z in assets else '未登记',
                       *assets.get(z, ('-', '-')), online.get(z, 0), '已见' if z in online else '未见',
                       verdict, '、'.join(r['战果或交互'] for r in records) or '-',
                       cfg['revive_zone_layernum'], '、'.join(dict.fromkeys(r['复活核查'] for r in records)) or '-',
                       cfg['min_level'] + '–' + cfg['max_level'], cfg['restriction'], cfg['item_idx'],
                       changes, disposition(z, z in assets, records, guides, bad)])
    return output.getvalue().encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--private', action='store_true', help='recount from the frozen local audit window')
    parser.add_argument('--write', action='store_true', help='refresh from the private recount only')
    args = parser.parse_args()
    if args.write and not args.private:
        parser.error('--write requires --private')
    counts = audit_counts() if args.private else {
        r['地图']: int(r['百轮在线代数']) for r in read_rows(REPORT) if r['百轮在线代数'] != '0'}
    data = generate(counts)
    if args.write:
        REPORT.write_bytes(data)
    require(REPORT.read_bytes() == data, '逐图结论变化，须核对来源')
    print('201 maps checked, 30 observed across 780 online epochs', '(private recount)' if args.private
          else '(published counts)')


if __name__ == '__main__':
    main()
