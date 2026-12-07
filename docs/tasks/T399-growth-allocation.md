# T399：角色单点成长分配的原版依据

2026-12-07；分派基线 `ec29cd8`。只新增本文，未修改生产、既有记录或资产，未提交；无实服、网络、SQL、凭据、进程或缓存操作。沿用 T396/T043 的 stats、66/BC/BD 依据；这是静态协议调查，不是实际加点验收。

## 可立即实施的范围

**原版角色四项加点正文为 `bb 03 index`，严格3字节，index=1/2/3/4，对应力量/敏捷/准确/幸运。每次固定加1基础属性、扣1自由属性点；没有数量字段、角色ID、事务ID或独立成功/拒绝ACK。** 四个正常按钮的范围已足以实施；禁止让HTTP调用者任意选择source、index或count。`46`是技能点，与此消费无关；自由属性点来自 `66 record[97:99]` 或 `BC03 body[30:32]`。

`arlen1707`最近已知自由点为0，不能承诺它可以验证正常加点；T396解析改动是否已加载由root决定。本任务没有操作专用初始角色，也没有认定其当前点数。可在正常游玩自然升级后，以实际66/BC确认有点，再走一次正常入口；不能制造点数、改存档或GM补点。

## 原入口、按钮及属性字段

原 `h001.sct`（原文行2–4）说明Y或右下“角色”按钮打开角色信息。其行5–11依次使用“力量”“敏捷”“准确”“幸运”；这里保留原名称，不改称智力、体质。帮助文字对效果的描述不是本地计算公式，网页数值仍全部来自服务器。

原 `data/interface/game.ace` 同序资源名：

| 项目 | 子按钮字符串文件偏移 | 数值框字符串文件偏移 | 点击矩形字符串文件偏移 |
|---|---|---|---|
| 力量 / POWER | `f022 ID_SUB_CHARACINFO_POWER_PLUSBUTTON` | `10bb6 ID_RECT_CHARACINFO_POWER` | `11980 ID_RECT_CHARACINFO_POWER_PLUSBUTTON` |
| 敏捷 / QUICK | `f2e4 ID_SUB_CHARACINFO_QUICK_PLUSBUTTON` | `10e78 ID_RECT_CHARACINFO_QUICK` | `11c42 ID_RECT_CHARACINFO_QUICK_PLUSBUTTON` |
| 准确 / ACCURACY | `f5a6 ID_SUB_CHARACINFO_ACCURACY_PLUSBUTTON` | `1113a ID_RECT_CHARACINFO_ACCURACY` | `11f04 ID_RECT_CHARACINFO_ACCURACY_PLUSBUTTON` |
| 幸运 / LUCK | `f868 ID_SUB_CHARACINFO_LUCK_PLUSBUTTON` | `113fc ID_RECT_CHARACINFO_LUCK` | `121c6 ID_RECT_CHARACINFO_LUCK_PLUSBUTTON` |

自由点框为 `116be ID_RECT_CHARACINFO_SPARE`。原资源名及顺序与下面原EXE四分支/四显示框相符；本轮未运行Windows验证像素、鼠标、快捷键焦点，不把资源文字当成Windows交互实测。

EXE事件分派 `0048a5c1..0048a5d6` 用 `00492054[event−8]` 再查 `00491c74[index]`，事件 `66/67/68/69` 分别到 `0048afa7/0048afcc/0048aff1/0048b016`。此处**事件66不是网络入图66**。四分支均比较 `word[00891a82]` 与0（EBP在`0048a58f`清零），非零才 `push index; push 3; call 00481150`。这些按钮后面另关闭/复位的控件号57–5a，不要误作分派事件号。

| 原属性 / index | 修改的服务器基础u16 | Refresh初始复制到实际u16 | BC stats零起始索引 / body偏移 | Windows BC字段 / 数值控件 |
|---|---|---|---|---|
| 力量 / 1 | XHERO+`82` | XHERO+`54` | `stats[1]` / `[4:6]` | `00891a56` / `61` |
| 敏捷 / 2 | XHERO+`84` | XHERO+`56` | `stats[2]` / `[6:8]` | `00891a58` / `62` |
| 准确 / 3 | XHERO+`86` | XHERO+`58` | `stats[3]` / `[8:10]` | `00891a5a` / `63` |
| 幸运 / 4 | XHERO+`88` | XHERO+`5a` | `stats[4]` / `[10:12]` | `00891a5c` / `64` |
| 自由点 | XHERO+`b6` | 无转换 | `free_points` / `[30:32]` | `00891a82` / `65` |

偏移均十六进制；stats是14个u16，服务器起点XHERO+52，Windows起点00891a54，**stats[0]不是力量，base+82不是BC的+82**。显示框逐项读证据为`00461196..0046131c`。基础字段加1后，`Refresh@080b1de0`先在`080b1df1..080b1e37`复制这四项，再继续装备/效果及派生量计算。因此不能把完整BC/HP/MP的预期写成“只改变一个stats +1，其余严格不变”；加1承诺针对基础分配值，实际显示由原服重算。不需要重写Refresh公式才能接入这个闭环。

## 双端协议和成功/失败语义

客户端 `00481185..004811c4` 依次 AddByte(BB)、AddByte(source)、AddByte(index)，调用既有发送队列`004141e0`。例如 `bb0301` 只是力量单点的合成编码，本文没有发送。

服务端分发表 `0812cdd8 + 4*(BB−3F) = 0812cfc8` 的值为`08088a9c`，该stub调用`HZC_Request_STS_Up@080e0270`：

1. `080e0286..080e0293`连续两次ExtractByte，无count字段。
2. source=3到`080e02d5`，把index的低8位传给当前连接所属XHERO的`STS_Up@080b4770`。不接受客户端提供任意目标ID。
3. source=0..2直接返回，没有加点或正常失败包；source>3调用`Make_ZC_Disconnect(client,1,7,7)`。这些不是可测试的宠物加点接口。
4. `STS_Up`在`080b477e`检查`word[hero+b6]`；0则直接返回，无刷新、无拒绝ACK。非0时`080b4793`执行`word[hero+80+2*index] += 1`，`080b479c`执行free_points−=1，再调用Refresh、尾调SendRefreshSTS。
5. **本handler和STS_Up没有index范围检查。** 原正常按钮只给1..4；网关必须拒绝0、5..255、负数、bool、浮点、字符串及超范围值，不可将客户端任意byte当合法索引，不得实服试非法值。调查到此停止，不扩大成安全扫描。

该局部路径没有等级、金币、消耗物品、冷却或死亡检查；不能据此宣称全局dispatcher或所有异常角色状态都允许加点。网页首片可沿已有ready、完整角色状态、活着、无战斗/未决资产/换图限制，明确它们是当前可靠操作范围，非新发明原版消费规则。无需NPC、商店、宠物或技能界面前置。

成功回传复用T043确认的 **`bc 03 stats[14]:u16LE free_points:u16LE budget:u8`，33字节**。`SendRefreshSTS@0809de00`从hero+52复制28字节，替换其中既有派生字段，`0809de5d..0809dec6`依次写BC/03/stats/free_points/budget，`0809dee0`加入本人发送队列，之后还调用SendPartyHP。后者不是独立加点ACK，也不要求无组队的首片新增队伍机制。客户端BC由`00403180`接收，实际stats与free_points沿现有完整player_stats更新；BD继续独立同步生命，不把BD当加点确认。

## 最小生产接线与结果归因

在现有地图的“角色”面板提供四项服务器实际值、自由属性点及对应“+1”入口，按Y入口现有焦点规则接入。可有预览/确认，但不能伪称原客户端有确认对话框；原四点击分支直接发送。无点显示0并禁用，未知点数显示待同步而非0。不得用技能点46启用按钮。请求未确认前不本地加stats、不扣free_points、不回滚服务器后续BC。

建议意图只接受epoch、request_id、attribute及expected（至少free_points、level、完整14项stats）；网关将枚举映射固定`BB 03 01..04`，不开放count/source。和现有资产/移动/战斗/NPC共享锁，锁内重验当前client/world/epoch、ready、最新expected与free_points>0；只有一个pending，同ID不重发。发送后同步到达BC应可先于HTTP返回，终态不得被迟到HTTP降级；界面收起不撤销已发送意图。

**确认限制：BC本身没有事务号，也没有“刚分配的基础索引”。** 串行且无并发成长/装备/效果变更的正常范围内，请求之后收到自己BC03，完整权威free_points从P变P−1，是确认这次单点消费的必要依据；任意BC、同值BC、只见某stats增加、BD回血或HTTP成功均不足。应同时记录所选属性与完整前后stats供核对，但不要用不成立的“实际值必+1”公式替代服务器。若同期level/经验成长/其它动作使归因不唯一，保持unknown/conflict并同步，不能凑一个expected差值判成功。特别是自然升级也会发BC，需监听/隔离级别与经验更新；正常首验选择停止战斗后的稳定场景。

零点客户端应发送前拒绝。已经发送后未收到确认，不可把超时叫“点数不足”或“确定失败”；本路径无这样的ACK。原状态BC也可能来自其它刷新，不能当业务拒绝。发送异常、确认前断开、部分观测或会话更换沿既有受控恢复：冻结新分配，关闭仅自己的旧连接、正常认证重入获取66完整stats/free_points，**不自动重发BB、不退款、不恢复旧expected**。新66证明重同步状态，不凭它虚构旧事务ACK。旧epoch/client/timer不能写新世界；浏览器刷新只恢复收据与SSE/快照，不创建新分配。

## 最小验证计划及停止点

- 离线覆盖四个3B编码、严格枚举/0点/旧expected/旧epoch拒绝、重复ID与双击只发送一次；BC-first/HTTP-first、无关或同值BC不确认、自然level变化冲突、超时/发送不明不重发、新66及旧timer隔离。复用既有完整BC/BD/66解析测试，不重复整个成长系统调查。
- 正常浏览器先核四项标签/字段与服务器投影、0点禁用、预览关闭零POST、pending按钮互斥；合成非零不能当真实点数。
- root在实际66/BC证明自然有点的稳定角色上，从地图内角色面板只分配一次，记录唯一BB、完整前像/BC后像/free_points−1及实际值；刷新验证相同结果零新BB。没有自然可用点时保留正常实服缺口，完成可交付入口与离线恢复即可，不试0点凑成功。
- 需要实际中断验证时由root在已授权单次操作中选择一个受控切点；unknown后只重入核点数/属性，保留无法归因的真实结论。正常退出/重登可证明正常保存恢复；仅BC不证明落盘，崩溃耐久仍未验。本任务不新增SQL查询计划。

以上已足够实施一个正常单点循环。本轮停止于字段/按钮/有限结果链；没有查洗点、多点批量、宠物加点、完整经验/等级公式、全效果数值、所有死亡状态或长期持久性。

## 固定源与最小机器码复验

四源本次重新SHA256一致，路径沿用`tools/research_inventory.py`；原服二进制不自动等同root当前运行构建。

| 源 | 路径 | SHA256 |
|---|---|---|
| client | `/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe` | `666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a` |
| server | `/private/tmp/lrmm-growth.eTFN7n/ZoneServer` | `5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb` |
| client_asm | `/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt` | `baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e` |
| server_asm | `/private/tmp/lrmm-growth.eTFN7n/ZoneServer.asm` | `dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea` |
| h001 | 同client目录`data/script/h001.sct` | `4c7a988defb6502e096d14ec6f78b4801b5c08eee581ae6e15e14a3cce9df6cb` |
| game.ace | 同client目录`data/interface/game.ace` | `1c3a62ac22b85b35f9669b2d2fbc056fae26e48a881c4e872d217b417642b7ca` |

以下VA不是文件偏移，仅保留请求、按钮、基础字段和显示字段的最小窗；BC布局和66同源机器窗复用T396/T043，不复制整份反汇编。

| 源 | VA | bytes hex |
|---|---|---|
| server | `0812cfc8` | `9c8a0808` |
| server | `08088a9c` | `8d95e2efffff89542404893c24e8c2770500` |
| server | `080e0286` | `891c24e862c5feff891c2489c6e858c5feff89f280fa0377117434` |
| server | `080e02b0` | `0fb7c7c744240c07000000c744240807000000c744240401000000890424e8cd460000` |
| server | `080e02d5` | `0fb6c08b5df489450c0fb7c78b75f869c090da01008b7dfc0305dc05100983c06c89450889ec5de96f44fdff` |
| server | `080b477a` | `0fb6450c6683bbb600000000750883c4045b5dc366900fb6c06683844380000000016683abb600000001891c24e834d6ffff895d0883c4045b5de94796feff` |
| server | `080b1df1` | `0fb7868200000066c786b2000000000066c786b4000000000066c7466a0000668946540fb7868400000066c7466c0000668946560fb78686000000668946580fb786880000006689465a` |
| client | `00481185` | `68bb0000008d4c2404c78424f815000000000000e82204fdff8b8424fc150000508d4c2404e81104fdff8b8c2400160000518d4c2404e80004fdff8d142452e81730f9ff` |
| client | `0048afa7` | `66392d821a8900740c6a016a03e89761ffff` |
| client | `0048afcc` | `66392d821a8900740c6a026a03e87261ffff` |
| client | `0048aff1` | `66392d821a8900740c6a036a03e84d61ffff` |
| client | `0048b016` | `66392d821a8900740c6a046a03e82861ffff` |
| client | `004920b2` | `12131415` |
| client | `00491cbc` | `a7af4800ccaf4800f1af480016b04800` |
| client | `00461196` | `6a61e803f8fdff0fb715561a8900` |
| client | `004611f4` | `6a62e8a5f7fdff0fb715581a8900` |
| client | `00461252` | `6a63e847f7fdff0fb7155a1a8900` |
| client | `004612b0` | `6a64e8e9f6fdff0fb7155c1a8900` |
| client | `0046130e` | `6a65e88bf6fdff0fb715821a8900` |

复验命令（只读、`-B`不写pycache）：

```sh
python3 -B - <<'PY'
import hashlib, re, struct, sys
from pathlib import Path
sys.path.insert(0, 'tools')
from research_inventory import virtual_read, HASHES, CLIENT, SERVER, CLIENT_ASM, SERVER_ASM
blobs = {}
for name, path in [('client', CLIENT), ('server', SERVER), ('client_asm', CLIENT_ASM), ('server_asm', SERVER_ASM)]:
    blobs[name] = path.read_bytes()
    assert hashlib.sha256(blobs[name]).hexdigest() == HASHES[name], name
report = Path('docs/tasks/T399-growth-allocation.md').read_text()
rows = re.findall(r'^\| (client|server) \| `([0-9a-f]{8})` \| `([0-9a-f]+)` \|$', report, re.M)
assert len(rows) == 19
for name, va, expected in rows:
    assert virtual_read(blobs[name], int(va, 16), len(bytes.fromhex(expected))).hex() == expected
for event, target in zip(range(0x66, 0x6a), (0x48afa7, 0x48afcc, 0x48aff1, 0x48b016)):
    index = virtual_read(blobs['client'], 0x492054 + event - 8, 1)[0]
    assert struct.unpack('<I', virtual_read(blobs['client'], 0x491c74 + 4*index, 4))[0] == target
assert struct.unpack('<I', virtual_read(blobs['server'], 0x812cdd8 + 4*(0xbb - 0x3f), 4))[0] == 0x8088a9c
for rel, expected in [('data/script/h001.sct', '4c7a988defb6502e096d14ec6f78b4801b5c08eee581ae6e15e14a3cce9df6cb'),
                      ('data/interface/game.ace', '1c3a62ac22b85b35f9669b2d2fbc056fae26e48a881c4e872d217b417642b7ca')]:
    assert hashlib.sha256((CLIENT.parent / rel).read_bytes()).hexdigest() == expected
ace = (CLIENT.parent / 'data/interface/game.ace').read_bytes()
for offset, label in [(0xf022, 'POWER'), (0xf2e4, 'QUICK'), (0xf5a6, 'ACCURACY'), (0xf868, 'LUCK')]:
    name = ('ID_SUB_CHARACINFO_' + label + '_PLUSBUTTON').encode()
    assert ace[offset:offset + len(name)] == name
print('PASS: 6 source hashes, 19 machine windows, BB dispatch, 4 native event targets and ACE names; no live operation.')
PY
```

上述命令本次实际执行通过；没有新增提取器或生产测试，避免为这19个固定窗引入框架。
