# T821 · 原角色面板战斗属性

2026-12-09；独立分支 `codex/t821-character-stats`，基线 `9a13c027c67374ea25006db728f348f59480e91a`。只修改 `web/growth-ui.js`、`web/index.html` 角色区域、`tests/js/test_growth_ui.js` 和本文。额外只读输入为主库 T819 任务及 `var/t819-review/evidence.json`，无未提交代码依赖。

**角色（Y）新增原“攻击力 / 命中率 / 回避率”，按已同步的完整14项服务器属性复现原客户端只读显示公式。** 不预测加点/穿脱结果，不写回stats、HP、资产或收据，不新增请求、能力或属性分配按钮；四项分配及共享权限不变。沿已有GameplayUI先投影、GrowthUI后绘制顺序，快照、BC、BD、B8都会刷新。缺少合法完整stats时三项均为“待同步”，断开/换角色/换会话沿现clear/sync清理，旧epoch/stream事件无效。

## 已核原映射与中文

原 `data/interface/statuswin.an` 唯一帧329×334已用现有 `research_core_icons.an_frames/pixels` 离线解码目检：右列由上至下确为“攻击力”“命中率”“回避率”。不把率加百分号，原控件只显示整数。`game.ace` 对应名称/文件偏移依次为 `ID_RECT_CHARACINFO_ATTACK@12488`、`HITRATE@1274a`、`EVASION@12a0c`；与原数值控件6a/6b/6c顺序一致。临时查看图 `/tmp/t821-statuswin.png` 只含原帧解码，不是网页截图或Windows实测；没有必须保留的独有worktree var产物。

三段同一数组核对：

1. 服务端 `SendRefreshSTS@0809de08..0809de58` 先复制 `hero+52` 的28B到栈上；随后 `hero+ae`、`hero+b0` **覆盖发送块的索引7、8**。这两项不能直接沿内部角色结构或GetHITOptVal英文命名解读。发送布局复用T043/T399，完整 `BC03 + 14*u16 + free_points:u16 + budget:u8`。
2. 客户端 `004031b6..004031c8` 的source3分支直接 `ExtractStruct(0x1c,00891a54)`。`00451760..00451797` 用 `rep movsd/movsb` 原样复制，没有属性重排或换算。因此下面数组索引就是现有网关公开的wire stats索引，绝非任意内部STS索引。
3. 原Y绘制 `0046136c..004614bb` 读取此数组，按下表组合。网关既有BC/BD/B8/66投影未改；B8与初始入图依据复用T404/T396。

| 原显示 | 原字段地址及wire索引 | 精确显示公式 |
|---|---|---|
| 命中率，控件6b | `00891a5e=s[5]`、`00891a5a=s[3]` | `s[5]+s[3]` |
| 回避率，控件6c | `00891a60=s[6]`、`00891a58=s[2]` | `s[6]+s[2]` |
| 攻击力，控件6a | `00891a62=s[7]`、`00891a64=s[8]`，基础项用`00891a56=s[1]`及`00891a5a=s[3]` | `base=floor((2*s[1]+floor(s[3]/2))/5)`；显示`(s[7]+base)~(s[8]+base)` |

索引9未在该原Y数值路径使用，本范围不猜中文或显示速度/防御等新值。原四项仍为力量1、敏捷2、准确3、幸运4；生命10/12、魔法11/13保持。

**T819命名纠正交接：** 其option1/level1直接增加内部stats5的原字节结论成立，但“因此不是命中”不能成立。stats5确参与原UI命中率；GetHITOptVal中的HIT不能仅按英文翻成该UI命中率，BC wire7/8又被攻击范围覆盖。原资源名“命中石”也不能单独证明结果；本任务凭上述完整客户端链纠正语义。无其它变化、无饱和值时，实际服务器stats5增加1会使原显示命中率增加1；网页始终等实际同步，不自行假定本次强化/穿戴必有该差值。root负责追加T819纠正记录，不重写旧证据。

## 位宽与截断

输入均`movzx`读取u16。命中、回避用32位`add`后直接`push`给`%d`，没有u16截断或百分比换算。攻击先 `shr edx,1` 得准确的非负整数半值，再 `lea edx,[edx+eax*2]`。`imul 0x66666667; sar edx,1`及符号校正是原signed整数除5；输入范围0..163837，全部非负且不溢出32位，等价于JS `Math.floor(n/5)`。最后上下界各32位`add`并直接`push`，没有word写回/截断。`0051d370`原格式为 `%d~%d\0`；上界先push、下界后push，所以最终仍是下界~上界。

这些只是原客户端对服务器已确认值的只读格式化，不替代服务器计算战斗/装备/成长结果。主agent明确确认该含义符合“不预测属性”的边界，允许精确复现此原显示公式。

## 固定源与有限复验

原路径与 `tools/research_inventory.py` 相同。四源已本次完整SHA核同；没有网络、API、SQL、Chrome、进程、凭据、实服、config或共享cache操作。

| 源 | SHA256 |
|---|---|
| MixMaster.exe | `666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a` |
| client-disassembly.txt | `baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e` |
| ZoneServer | `5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb` |
| ZoneServer.asm | `dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea` |
| game.ace | `1c3a62ac22b85b35f9669b2d2fbc056fae26e48a881c4e872d217b417642b7ca` |
| statuswin.an | `f5b2dfc4ed068942cd6a70ad7c46e944a0939f43d1775202e7573a0a571d8deb` |

以下六窗为原VA及实际原字节；有限复验不需要重跑经济验证。

| 源 | VA | bytes hex |
|---|---|---|
| client | `004031b6` | `3c0375316a1c68541a89008bcfe898e50400` |
| client | `00451760` | `668b5424088bc153560fb7b0e4150000578b7c24100fb7ca8bd9c1e9028d740606f3a58bcb83e103f3a4660190e41500005f5e5bc20800` |
| client | `0046136c` | `6a6be82df6fdff0fb7155e1a89000fb70d5a1a89008bb80801000003d18b8804010000` |
| client | `004613d3` | `6a6ce8c6f5fdff0fb715581a89000fb70d601a89008bb00801000003ca8b9004010000` |
| client | `0046143a` | `6a6ae85ff5fdff0fb7155a1a89008bc80fb705561a8900d1ea8d1442b867666666f7ead1fa8bc2c1e81f03c20fb715641a89008bb10801000003d0520fb715621a890003d08b810c010000528b9104010000` |
| server | `0809de08` | `8b5d088d75dc8b43528d53528945dc8b42048945e08b42088945e48b420c8945e88b42108945ec8b42148945f08b42188945f40fb783ae000000668945ea0fb783b0000000c70424c0092508668945ec` |

可复验命令（仅源读，不运行原二进制）：

```sh
python3 -B - <<'PY'
import hashlib, re, sys
from pathlib import Path
sys.path.insert(0, 'tools')
from research_inventory import virtual_read, CLIENT, CLIENT_ASM, SERVER, SERVER_ASM, HASHES
sources = {}
for key, path in [('client', CLIENT), ('client_asm', CLIENT_ASM), ('server', SERVER), ('server_asm', SERVER_ASM)]:
    sources[key] = path.read_bytes()
    assert hashlib.sha256(sources[key]).hexdigest() == HASHES[key]
rows = re.findall(r'^\| (client|server) \| `([0-9a-f]{8})` \| `([0-9a-f]+)` \|$', Path('docs/tasks/T821-character-stats.md').read_text(), re.M)
assert len(rows) == 6
for key, address, expected in rows:
    assert virtual_read(sources[key], int(address, 16), len(bytes.fromhex(expected))).hex() == expected
assert virtual_read(sources['client'], 0x51d370, 6) == b'%d~%d\0'
ace = (CLIENT.parent / 'data/interface/game.ace').read_bytes()
for offset, name in [(0x12488, 'ATTACK'), (0x1274a, 'HITRATE'), (0x12a0c, 'EVASION')]:
    label = ('ID_RECT_CHARACINFO_' + name).encode()
    assert ace[offset:offset+len(label)] == label
print('PASS: four original hashes, six windows, three original control names and range format.')
PY
```

## 实际验证与剩余界限

- `node tests/js/test_growth_ui.js`：22组通过（原19组全部保留）。新增正常14值、零值、奇数准确/除5边界、全u16上界、索引9不影响显示、缺数据清空、断开/换角色/新epoch/旧stream隔离、装备事件不预测、实际BC投影后刷新、BD和B8更新、只读不改world、HTML中文标签及无调试字段。全65535输入显示攻击`98302~98302`、命中/回避`131070`，保持原32位加和。
- `node tests/js/test_growth_transport.js`、`node tests/js/test_player_growth_ui.js`、`node tests/js/test_growth_hud.js`：三项均通过，复用现有投影与事件链。
- 上面六窗复验命令实际通过；`git diff --check`通过。
- 首次尝试旧decoder的Pillow环境不可用，改用现有纯AN解析与stdlib PNG编码查看原帧；未安装依赖或改缓存。该查看是原资源静态证据，不是网页浏览器验收。

尚未进行本任务浏览器布局、真实装备BC和Windows对照。没有声称5910附加穿脱/恢复已实际通过，没有改变T819经济验收状态。交付本地提交后停止，root负责集成、正常页有限浏览器验证、必要实际样本及里程碑清理；主线不被重复经济验证阻塞。

## root有限验收

原提交b4928448589641d44d710cc7ca7dd701f094495d已集成f4c40523。复用正常页growth浏览器驱动扩展只读属性断言，Chrome159.0.8154.58十组通过，source hashes稳定、浏览器及静态服务均关闭。root目检桌面截图，三项中文标签和整数/区间正确；另含窄屏B8、待确认、BC更新及旧会话清空，未增加任何请求。报告及五张图见docs/evidence/t821-character-stats/browser。这里只验原显示公式与正常页，不将合成数据称为实服或Windows对照；5910实际强化穿脱仍欠验。
