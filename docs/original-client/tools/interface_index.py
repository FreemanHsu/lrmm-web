"""Offline ACE, AN and help index. No executables, user configuration or network."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path
from struct import unpack_from as unpack

GAME = """聊天记录 聊天输入 小地图 快捷栏 快捷栏收起钮 状态收起钮 宠物三状态 宠物二状态 宠物一状态 角色状态条
主菜单 角色属性 宠物信息 物品 技能 任务 系统 NPC 消息框 复活宠物
合成 宠物改名 商店 玩家右键 数量 交易 自由市场 摊位商店 摊位管理 摊位查看
外置血条 帮助 攻城清单 加入公会 城属公会信息 PK标识 合成技能 表情 教程 道具制作
公会信息 公会创建 公会申请 公会管理 公会仓库 公会记录 会员信息 好友 我的状态 好友管理
队伍 队员管理 商城仓库 拍卖 仓库 摊位数量 嵌套框候选 税率 公会名单 入会审核
公会图标 物品详情 商城框 公告 开场框 仓库宠物 喇叭 合成状态 共鸣转移 属性转移""".split()
HELP = """角色入口与属性说明|背包与GP、右键详情|技能的角色及三宠来源|宠物栏与双击装备|社区列表|一般及世界任务|地图方位、箭头与坐标|两页快捷格|声音、帮助、选角与回村|聊天激活与快捷键隔离
悬停头像读经验|左键移动与右拖选择|莫纳斯、戒指与费用|反引号和数字选择|锤形光标左击打猎|与15正文相同，插图号不同|药物绑定与目标|技能绑定与敌我目标|休息恢复与起身|右键交换
交友与同屏经验说明|空输入退出聊天|密语、回复和拒绝|井号公会聊天|美元符号好友或派对聊天|表情入口和示例|免费声明，时效未知|商城入口，外站可用性未知|界面操作社区阅读顺序|角色携宠成长
石化与出战概念|打猎获取宠物|打开初始背包|双击新手武器和防具|沿黄箭头出村|确认马吉利塔北部|新手怪物与休息|死亡回村|再出村|目标改为获取宠物
取得首只宠物|带回村复活|认识合成助手|复活合成改名出售|回城找助手|坐标122,159与恢复确认|T双击装备|双宠合成目标|异性和公式|指南结束与论坛提示""".replace("\n","|").split("|")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def write(path, fields, rows):
    with path.open("w", encoding="utf8", newline="") as stream:
        out = csv.writer(stream, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE)
        out.writerow(fields.split())
        out.writerows(rows)
    print(path.name, len(rows), sha(path.read_bytes()))


def records(raw):
    offset = 4
    for panel in range(unpack("<I", raw)[0]):
        count = unpack("<I", raw, offset + 706)[0]
        for child in range(count + 1):
            uid = raw[offset:offset + 200].split(b"\0")[0].decode("ascii")
            name = raw[offset + 459:offset + 560].split(b"\0")[0]
            # Skip the empty and non-ASCII rectangle sentinel. Never export embedded paths.
            if not name.isascii():
                assert name == b"\xbf\xb5\xbf\xaa", name
                name = b""
            geom = unpack("<6i", raw, offset + 560)
            yield panel, child, offset, uid, name.decode("ascii"), geom
            offset += 706 + 4 * (child == 0)
    assert offset == len(raw)


def frames(raw):
    offset = 4
    sizes = Counter()
    for _ in range(unpack("<I", raw)[0]):
        if raw[offset:offset + 2] == b"\x30\x75":
            sizes["empty"] += 1
            offset += 2
        else:
            x, y, w, h, size = unpack("<hhHHI", raw, offset)
            sizes[f"{w}x{h}"] += 1
            offset += 12 + size
    assert offset == len(raw)
    return ",".join(f"{s}*{n}" for s, n in sizes.items())


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("data", type=Path, help="client data directory")
    p.add_argument("table", type=Path, help="gateway/cipher-table.json")
    p.add_argument("resources", type=Path)
    p.add_argument("manifests", type=Path)
    args = p.parse_args()
    root = args.data / "interface"
    table = json.loads(args.table.read_bytes())
    labels = {"game": GAME, "800": GAME, "1024": GAME,
              "ServerSelect": ["选服", "消息框"], "newchr": ["选角", "创建", "消息框"],
              "selectchr": ["选角", "创建", "消息框", "重名"]}
    controls, panels, assets = [], [], []
    refs = defaultdict(list)
    paths = {x.stem.lower(): x for x in root.glob("*.an")}
    assert len(paths) == len(list(root.glob("*.an")))
    for src in sorted(root.glob("*.ace")):
        data = src.read_bytes()
        names = labels[src.stem if src.stem in labels else src.stem[:-1]]
        parts = list(records(data))
        counts = Counter(t[0] for t in parts)
        assert len(counts) == len(names)
        for idx, (panel, child, offset, uid, name, geom) in enumerate(parts):
            filename = paths[name.lower()].name if name else "-"
            if name:
                refs[filename].append(f"{src.stem}/{panel}.{child}")
            if not child:
                panels.append((src.name, panel, names[panel], hex(idx), offset, uid,
                               filename, *geom[:2], *geom[-2:], counts[panel]-1, sha(data)))
            controls.append((src.name, panel, child, hex(idx), offset, uid, filename, *geom))
    for path in sorted(paths.values()):
        raw = path.read_bytes()
        assets.append((path.name, len(raw), sha(raw), "unknown" if path.name == "plis.an" else frames(raw), len(refs.get(path.name, [])),
                       ",".join(refs.get(path.name, [])) or "-"))

    def script(name):
        raw = (args.data / "script" / (name+".sct")).read_bytes()
        decoded = bytes(v ^ table[511-2*(i & 255)] ^ table[247] ^ table[500]
                        for i, v in enumerate(raw))
        return decoded.decode("gb18030").splitlines(), sha(raw)

    index, digest = script("help")
    entries = [x.rstrip().split("\t") for x in index]
    assert set(int(row[3]) for row in entries) == set(range(51)) - {16}
    assert len(HELP) == 50
    helps = []
    for key, parent, kids, page, title in entries+[["-", "-", "-", "16", "未挂接"]]:
        if int(page):
            f = f"h{int(page):03}"
            lines, fp = script(f)
            extra = [f+".sct", len(lines), ",".join(lines[0].split()), HELP[int(page)-1], fp]
        else:
            extra = ["help.sct", key, "-", "目录", digest]
        helps.append((key, parent, kids, title, *extra))
    write(args.resources/"interface-panels.tsv",
          "ace panel label index offset id image x y width height children sha256", panels)
    write(args.resources/"interface-help.tsv",
          "node parent declared_children title file lines_or_node header summary sha256", helps)
    write(args.resources/"interface-controls.tsv", "panel child index id image dx dy width height",
          [(g, c, i, uid, name, *geom[2:]) for src, g, c, i, offset, uid, name, *geom in controls
           if src == "game.ace" and c])
    write(args.manifests/"interface-ace.tsv",
          "ace panel child index offset id image x y dx dy width height", controls)
    write(args.manifests/"interface-an.tsv", "file bytes sha256 sizes ref_count refs", assets)
    print("referenced files", len(refs), "unlinked", len(assets)-len(refs))


if __name__ == "__main__":
    main()
