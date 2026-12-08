# T788 染色生产会话测试与独立异常审查

2026-12-09；root 分派的有限离线任务。仅新增本记录及 `tests/unit/test_dye_item_session.py`，不提交、不实服、不启动网关、不读秘密。分派基线 62debb3；公共接线由 root 同时集成，首次记录时 HEAD 已为 1352c5e85926d66e837cce904f643bab893d5f4f。结论绑定下列源码指纹，不冒称冻结版实服验收。

## 生产会话覆盖

复用现有 HP/gameplay/Standalone 的 fixture，实际构造 `StandaloneBridge`，经 `api_post('/api/inventory/use-dye', ...)` 和 `on_packet` 路由；没有重复混入 session 的测试 MRO。网络仅使用内存 send/guard/abort fixture，写锁竞争由 Event 定点控制。真实连接内部锁与原服务器均未运行。

- 三个固定 profile 独立硬编码校验：806→8569、807→23017、808→22176；均唯一 `84 12 03`，FC/85 两顺序都需要双证。重复 ID 不重发、返回深拷贝。同色仍要实际 85 清槽；原槽保持不算消费。
- 严格 API 字段、旧 epoch、bool/越界、不同 expected、未知物品、数量/时效拒绝；与移动/拾取共享未决锁和 ID，等待 request_lock 后复核 epoch。
- 等待写锁后源、发色、死亡、owner、实体、姓名、entry 变化零写；写前 FC/85 只更新权威状态，不累积操作证据；RX floor 同值不确认。
- 实际空全量 68 只能 unconfirmed，不能补消费证据；错误固定色/源替换 conflict，同时保留真实颜色与物品。未知 FC 子型和畸形长度不投影颜色、不推进 RX floor。
- 无染色意图时 FC 仍更新当前主人并发出当前 epoch 的 character_color；不修改远端实体。断线后缓冲 FC 不更新旧世界。
- owner/entity/name/entry/epoch/client/zone/world 八坐标变化，FC先到和85先到两顺序都不允许迟到第二证确认。
- partial 超时、模糊写异常仅恢复且一次写；旧发送成功/失败不关闭新会话、不安排旧超时。真实新66经 dispatcher 恢复只读历史，后续同色/清槽不倒填、不重发，历史 ID 禁止再提交。

## 独立发现与修复归属

1. **85 证据缺 owner/current 检查（静态发现）。** 原 observe_inventory 路径仅核 pending、写门和 RX floor；FC 路径才核染色主人。可能在已收FC后上下文更换时以迟到85错误确认。另外原 `_dye_owner` 未直接捕获 epoch/client/zone。已即时报告 root；root 添加完整上下文并在85观察前核 `dye_item_current`。首次测试执行时公共修复已在，未伪造“修复前已运行失败”；八坐标×双顺序回归通过。
2. **迟到未知FC覆盖终态（动态复现）。** `use→85清源→FC23017` 已 conflict，随后 `FC 01 79 21` 被异常分支无条件 `finish_inventory('unconfirmed')`，world/cache 变 unconfirmed，而纯 intent 与历史保持 conflict。18项执行中17通过，`test_late_malformed_fc_cannot_rewrite_conflict_receipt` 明确失败（3.401s）。已报告 root，建议异常FC仅对当前上下文且缓存pending的染色意图终止/恢复；已有终态与旧主人只作忽略诊断。另补旧主人未知FC不得abort的回归。

代理没有修改公共生产实现。

## 验证记录

命令：`python3 -m unittest discover -s tests/unit -p test_dye_item_session.py -v`。

第一次14项：13通过、1测试fixture错误。空68错误地多加一个零字节，严格parser报 `Unexpected protocol tail`；已按原 parser 的 pocket_count/equipment_count 修正为 `68 00 00` 并补 fixture 的 initial_sections。此错误不是产品问题，也未放松parser。

第二次17项全部通过（3.377s）。第三次18项17通过、1产品缺陷失败（上列终态覆盖）。root 已将 malformed FC 分支限制为 `dye_item_current(operation)` 且缓存状态 pending，root 自测19项通过（3.393s）；本代理独立复跑最终19项全部通过（3.398s），无skip/expectedFailure。终态与历史不再被迟到未知FC改写，旧主人未知FC不会abort替代会话。两个发现均已由 root 修复，本有限离线范围无剩余已知失败。

阶段指纹（新增终态回归后，root修复前）：

| 文件 | SHA256 |
| --- | --- |
| gateway/dye_item.py | 7e8385f70763645581fcde27fc55d0f2d3b566392662819dbefe1d487ac82423 |
| gateway/dye_profiles.py | 1b181a207a4bdda1d9b93503c82c8fc75e04088fea9cbdda668a8298ed971af1 |
| gateway/dye_item_session.py | 789e4f507347fb809d779df201c8ce3d686ad28d423e2e545df0183c626c61b8 |
| gateway/standalone.py | 737b79c549061eba318e1266008df2511084df332b2775a4b09ce5b51bb942c0 |
| gateway/inventory_history.py | e931b0ec1d8866afac8acea31c92b0bafdbc5e8eba62c79a43393fc2c1428e3b |
| tests/unit/test_dye_item_session.py | 9bff53cb359c66cd0eb41df518d411e2c7545154dfcaf73f92cb5bc48e2d200b |

最终复跑 HEAD 仍为1352c5e85926d66e837cce904f643bab893d5f4f；公共未提交 `gateway/standalone.py` SHA256 为 `f55fd48ade854698e5949ceb771f60b0de38d55dd0ef6177e17e397e91b453b1`，其余上列文件指纹不变。该版本已包含两项root修复。代理停止，无活跃测试进程或实服连接，未创建worktree/分支/额外产物。

## 边界与欠项

本任务只证明合成离线生产会话行为，不证明真实消费、服务器拒绝、存档发色/资产耐久、断线切点、浏览器交互或Windows表现。染色无独立拒绝ACK；测试中的拒绝是API/写门拒绝，不能代替真实服务器拒绝。正常实服与恢复交由root单一操作权按现契约实施；未对无关低风险资源重复全套经济检查。

## 追加：实服验证脚本只读独审

root 追加有限审查 `tests/browser/test_dye_item_live.py`。未运行该脚本、未启动浏览器/网关、未执行实服，未重跑19项生产测试，未修改任何代码。审查时 driver SHA256：`28b896b0cf92967f91189be6e7d5a03fc66d128410ee094f1b71cc4f50cc11f6`；复用 `live_owned_session.py` SHA256：`3cc129ce0fcbb5c39c17ed45f5b5dad55272168bca3fb0e6fe74f961845b22fd`；`test_area_stun_live.py` SHA256：`39294e34f2cb035ed602504e37a9d1caf4711dd121f3bf27721d0ca5e9dbd1f0`。

**一次消费边界结论：** 当前脚本仅从fresh完整背包选既有普通806×1（附加字段全零），固定主人slot0/arlen1707；无购买、替代物品、循环消费或自动重试。正常背包点击/染色预览/取消后重新选择，唯一一处确认经 OwnedSession 的精确body、fresh UUID、单次arm和源hash门禁；未armed的POST被阻断。确认后只同步/正常退出/重登，不再选择或确认806。每个已登录路径由finally调用正常logout，要求offline、连接关闭complete和zone_connections=0；失败不会把未知结果写成成功。

**权威证据结论：** 使用前raw字节offset、同epoch实际85源槽清除和严格 `FC 00 79 21`，再核源消失/发色8569；实际84以网关发送计数恰+1核对（不是抓到TX原包，不应误称TX原包证据）。恢复和重登的新会话发送计数必须恰64/69；Standalone每次run_session确实重置计数。完整state和raw最终都会落盘，未知结果保留 `observed_<status>_requires_asset_review`，不自动宣告完整验收。同色样本明确不证明真实变色。

具体缺口已同步 root：

1. **MP差异漏列。** driver58/63行 `differences(assets(...), assets(...))` 复用area assets→stable_assets；该helper剔除主人 `stats[11]`，故差异报告不含主人MP。完整before/recovered/relogged快照仍保留此值，未丢原始状态，但不能把该differences称“完整资产差异”。建议染色脚本本地补入完整player.stats再比较，或根审明确逐快照核对MP；不要更改技能脚本有意排除自然回复值的共享语义。
2. **真实重复请求未测。** 当前脚本只验证一次use-dye HTTP以及恢复/重登零84；没有同ID再次提交或旧epoch请求的真实探针。可复用本T788离线幂等/旧epoch证据，真实范围标欠项，不为这项额外消费。不能把恢复零重放等同于真实重复请求零写。
3. **快速自动恢复的安全失败边界。** 第45行只查当前world.inventory_operation。若unconfirmed/conflict立即触发自动重连且轮询漏过旧world，终态可能仅在inventory_previous里，driver会超时并finally退出。不存在再次消费，但这是脚本观察窗口限制；已有快照/raw应先根审，不应因为该轮driver失败重新消耗806。正常confirmed路径不受此自动恢复竞态影响。

没有发现当前脚本会自动二次消耗、虚构FC/85、购买替代或跳过正常退出。以上是静态脚本结论，不替代实际执行证据。追加审查到此停止。

root后续：实服驱动已局部补回完整player.stats（包括MP）做差异，不修改共享技能helper；真实重复ID留欠项，不增加经济POST。
