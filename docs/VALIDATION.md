> 本文记录迁移前的真实游戏验收。历史报告已归档至 `docs/evidence/`，其中旧路径与旧哈希保留不改写。持续包日志在旧项目保留；新网关写入忽略的 `var/`。当前目录与运行方式以根 README 为准。

# 网页客户端：真实战斗与物品闭环

2026-12-06。网页版是后续主方向。本轮使用现有 mini 测试服与 `arlen1707`，所有伤害、死亡、随机掉落、拾取和物品保存均来自正常游戏协议；未运行 Windows 客户端，未改数据库、角色属性或掉率，未使用 GM。

## 入口与操作

在项目根目录运行 `sh scripts/start.sh`，保留终端，打开 <http://127.0.0.1:18800> 并点击「独立登录测试服」。网关自身完成登录服、管理服和地图服认证；浏览器不持有游戏密码。已运行时直接打开入口即可。在线需要本机 Python 网关、SSH 和 mini 游戏服务；并非静态网页直接连接原 TCP 游戏协议。

- 点击地面移动，拖动地图查看，使用「跟随镜头」回到角色。
- 点击怪物或从附近列表选择，再点「普通攻击」。服务器自动接近并连续普攻。勾选「三宠共同参战」后再次发起攻击，可让三只出战宠物分别参战；不勾选时角色独自攻击。生命、命中及死亡由服务器确认；「停止攻击」或普通移动取消攻击预约。
- 从地面物品列表选择，点「靠近并拾取」。页面分段走到物品旁，发一次拾取请求，等服务器背包更新。无确认时提示靠近或归属限制，不做本地增加。掉落重叠时使用列表选择。
- 背包显示 80 槽，编号为协议原值 0–79；悬停查看完整名称。装备单独只读显示。
- 057 可「前往瞬移能手」→读取真实对话→传送布迈；111 点击「步行前往象牙海岸」进入 112。离线地图菜单不是在线传送。
- 「模拟断线恢复」只关闭此网关自有地图服连接；重连时旧目标、选择、拾取请求与时钟重建。玩完点击「退出并下线」，再停网关。

## 已取得的真实证据

1. `combat-first-probe.json`：112 雪地狮 4:27，HP 6628，角色自动接近，普通攻击约 685–690/次，包含未造成伤害样本；服务器确认死亡并生成物品 6162、4362、5400、5402 和宠物核心。
2. `pickup-first-probe.json`：6162 邪恶佩斯项链，原空槽 5 → 数量 1；随后正常下线只读 SQL 及重登均确认存在。
3. `gameplay-browser-validation.json`：浏览器两次超级呀呀鸟击杀，角色单独普攻和三宠参战分别有实际 0x7b/0x7c 样本。两次随机掉落 107 西斯塔娜之魂，槽 6 空→1→2。原脚本要求第三场时没有符合筛选的周边怪物而退出；两条闭环已完成并保存，脚本已收敛为两场。
4. `gameplay-recovery-validation.json`：战斗中、地面掉落存在时、背包更新确认后分别断开连接；均自动重登。地面物品由新的 0x70 重建。实际距离不足+重复请求不增加背包；拾取确认后立刻断线，107 数量 2→3，恢复后无重复。旧 epoch 的攻击/拾取/停止请求被拒绝。主动下线再登录，全部背包与装备 `(槽位,物品,数量)` 一致。
5. 新代码实际跨服往返、最终 SQL 对照及角色状态见 `gameplay-crosszone-validation.json` 和 `gameplay-delivery.json`。

掉落恢复的初版测试在 ready 当帧断言过早。服务器先发送必要入图段，再发送附近 0x70；实际掉落随后到达。测试改为等待真实掉落包，未从旧会话复制补齐。最初一次开发试验的 `emit` 参数重名已修复，并为未预期异常加入明确失败状态。原图标解析误用了通用动画路径，已按直接取图函数修正。

## 协议依据

原客户端 `MixMaster.exe` 静态代码、带符号 ZoneServer 反汇编、实际非认证包三者交叉确认。原始依据保留于 `docs/research/combat-packets-evidence.txt`；可复验样本 `tests/fixtures/gameplay-fixture.json`；连续抓取 `transition-packets.ndjson` 不含密码/认证票据。

| 消息 | 解释 / 来源 |
|---|---|
| 0x6a / 6b / 6c | 周边出现；6a 静态 kind:3/id:10/方向:3，6c kind:3/id:13；怪物资源/等级/HP 上限和当前值。6c 本轮取得实际样本。 |
| 0x78 / 6e / 6d | 移动、状态（1 死亡）、离开视野。死亡先于最后伤害包的实际顺序已处理。 |
| 0x7a | 原客户端 0x41c770 / 0x41c860，服务端 HZC_RequestMRAttack / XHERO::ComAttack；actor 0–2 宠物、3 角色，目标固定 kind4 怪物。不开放 PvP。服务器负责接近、距离、预约和攻击间隔。 |
| 0x7b / 7c | 自己及可见实体的普通攻击结果。只用实际 damage 更新怪物 HP，再由 HP/状态消息纠正；extra 字段保留但不猜测为额外伤害。 |
| 0xbd / bc | 单项/完整属性；14 个 u16，HP index10、maxHP12，不能拼成 u32。65535 为当前协议值，未声称更高数值精度。 |
| 0x70 / 71 / 77 | 地面出现 / 移除 / 子区视野清理。出现含 kind:3/id:13、item32、count16、x/y。kind0 物品，kind1 宠物核心。 |
| 0x81 / 87 | 请求拾取 drop id16 / 服务器拾取确认，Request_Pickup_Item。两秒无确认只取消等待并提示，不推测失败原因、不改变背包。 |
| 0x68 / 85 | 全量背包+装备 / 单槽增量。物品记录12字节，保留数量、选项、时效、协同；slot及计数严格边界验证。增量为槽位替换，重复确认不会累加。 |
| 0x72 | 普通移动。服务端 RequestMoveAll 清除角色与三宠攻击预约，亦用于停止攻击。 |

SCT 解密复用已有 cipher TABLE，seed123/mixTABLE[500]。monster 列2→mh资源（0x425a45→0x411194）；item 列4→十进制 action/step。图标函数 0x45b790 / 0x45b835 始终应用方向 stride，调用方传方向1；不同于通用动画 banks=0 路径。

## 验证命令与覆盖边界

```sh
.venv/bin/python -m unittest discover -s tests/unit
node tests/js/test_live_connection.js
.venv/bin/python -m unittest discover -s tests/assets -p test_world.py
node tests/js/test_multimap.js
node tests/js/test_runtime_calibration.js
node tests/js/test_catchup.js
.venv/bin/python tests/browser/test_world_browser.py
.venv/bin/python tests/browser/test_multimap_browser.py
.venv/bin/python tests/browser/test_runtime_browser.py
.venv/bin/python tests/browser/test_native_browser.py
```

以下命令**会正常操作真实测试角色并改变游戏存档**：`test_gameplay_browser.py`（112 已有怪物视野）、`test_gameplay_recovery.py`、`test_gameplay_crosszone.py`。随机掉落由服务器决定；需要有真实掉落样本才算通过。

已覆盖 21 个协议/会话测试、7 个地图解析测试，三地图144条路径/12条跟随，28条原版记录轨迹，七段浏览器回放，以及真实战斗/断线/拾取。旧 epoch 的移动和战斗物品事件有浏览器隔离回归；截断包、非法槽位、已死亡目标、已移除掉落和核心拾取有拒绝测试。

本轮不含完整技能、使用物品、装备变更、交易、制造、宠物核心拾取。三宠基础普攻已足够闭环，无需扩展技能。只导出当前用到的七种怪物/宠物资源；其他实体有明确临时标记。角色仍为演示造型，未还原账号装备/坐骑外观。攻击动作使用 INA 默认时长，完整特效、朝向和全部攻速表现尚未校准。4624 种名称映射中 17 种原资源无图标，用 ? 标记；本次实际背包和拾取物品有图标。未覆盖满背包、他人归属掉落竞争、全部怪物/地图、玩家死亡复活、交接认证中途故障、服务器重启或长时间离线。

## 最终状态与存档复核

最终在 112 象牙海岸 / (36,178)，角色存活、停止攻击，三宠出战。槽5 邪恶佩斯项链×1，槽6 西斯塔娜之魂×3；19个占用背包槽、11件装备。最终 HP、宠物生命值、会话和服务器数据以 `docs/evidence/gameplay-delivery.json` 为准。

持久化复验：正常停止攻击和下线，保留 `/api/state` 为 `web/gameplay-before-final-logout.json`；使用已有只读数据库访问执行 `docs/inventory-check.sql` 并导出带表头 TSV；再运行 `.venv/bin/python tests/browser/test_gameplay_final.py /path/to/fresh-export.tsv`。该测试独立登录，逐项比较下线前、SQL、重登入图的全部槽位/物品/数量，并保存截图。时效字段随在线时间正常变化，不用于数量槽位一致性比较。最终只读查询记录在 `docs/evidence/inventory-sql-final.json`。

新增跨服回归在 (36,178) 曾因附近没有怪物导致测试等待超时；未将空视野误判为实体恢复通过。随后实际走到 (55,160)，确认有怪物后断线，重新收到两条新会话实体，再返回最终位置；完整脚本退出成功。


## 本主聊天新增验证（2026-12-06，历史段落保留）
当前可复跑：`sh scripts/test.sh`（75 Python及JS，无地图跳过）、资源33测试；`test_avatar_browser.py`离线72动作方向染色，`test_effect_browser.py`20帧×2背景RGB565逐像素参考，`test_event_stream_browser.py`真实Chrome/隔离HTTP的SSE溢出、失败重试与EOF清理。各报告在docs/evidence/t009/t012/t016前缀，包含源码指纹，均不冒充实服证据。

真实资产操作脚本只能在主agent单一操作权下执行：`tests/browser/test_hp_item.py`使用1个普通3704，`test_hp_recovery.py`另使用1个并在真实角色HP包后断开自有连接。它们不会自动重发或还原数量；必须核对结果、重登并运行只读`tools/check_inventory_save.py`。de4af93已实际执行两项：988→987→986，正常下线/重登及SQL30条通过；两次均满血，受伤恢复净量仍待测，总复现目标未完成。

## T609–T610里程碑的默认回归与本机Node边界
冻结51617e0完整默认先通过4969Python/165.272s及此前Node阶段，在Node24.15.0/darwin/arm64的任务UI合成vm测试原生SIGSEGV（V8基线frame/GC根扫描）退出139；孤立重现，原日志保留。--no-sparkplug和诊断--jitless各完整19组通过。scripts/test.sh仅对该准确版本/平台的这一测试加--no-sparkplug，不改变断言、游戏代码或其它runtime。随后从该失败阶段到原脚本末尾全部通过，包含图标源像素、八图寻路/轨迹，无资源skip。evidence/t609-t610-regression.json及日志归档分别记录初次失败与补跑成功，不冒称初始整命令exit0或上游具体根因已修。Chrome离线T606与实际T609UI是独立已过证据。
