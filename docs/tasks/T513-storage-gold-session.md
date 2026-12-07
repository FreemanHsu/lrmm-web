# T513 仓库金币协作会话

2026-12-08；基线 `ff1331d`；任务树 `/Users/jun/.codex/worktrees/t513/lrmm-web`；分支 `codex/t513-storage-gold-session`。本任务仅新增 `gateway/storage_gold_session.py`、`tests/unit/test_storage_gold_session.py` 和本文。沿 T509/T511 冻结契约完成金币会话，不重复原版研究；不联网、不使用账号/SQL/实服、不启动服务或改缓存/原资料。root 独占现有地图、移动及实服恢复验收。

## 实现与冻结接口

`StorageGoldSession` 是位于 `StoragePurchaseSession` 之前的 cooperative mixin，后续仍为 `StorageItemSession → StorageSession`。提供 `transfer_storage_gold(obj)`、`observe_storage_gold(value)`、`check_storage_gold_continuity()`、`storage_gold_operation_view()`、`storage_gold_operations_view()`；活动对象为 `storage_gold_pending`。生命周期 init/reset/phase/NPC/recovery/idle/operation 均保留 super 协作。

HTTP 精确字段为 epoch/request_id/session_id/generation/revision/direction/amount/expected_gold/expected_stored_gold；金额严格整数 1..4200000000，两余额 0..4200000000，拒绝 bool/float/string/额外字段。仅构造 T511 的 F7 npc 0A action amount:u32LE；有效数额不会因源不足/目的超限被本地禁止，实际 F8/05 的原拒绝与优先级交给模型验证。

入口与真实 Connection 写锁 guard 均核当前 NPC/原距离/地图/角色身份/健康/完整68/pets/skills/已购完整目录及共享操作门禁，重验两个余额与私有资产前像。复用 `_purchase_snapshot()`、`_purchase_character()` 和当前主机 `_storage_item_assets()`：去掉其中 gold，保留稳定宠物归属、origin、generation、装备；额外冻结完整 inventory、catalog 和已取得 item_details。要求 assets 包含 pets 投影，并在主机提供 `_owner_pet_current()` 时核其当前归属。原 Standalone 已提供两钩子。自然角色/宠物 HP/MP 不作为财产漂移；角色必须持续存活、快照完整。无本地余额预扣、退款或补偿写入。

同 ID 同完整意图与角色返回深拷贝旧收据；不同意图/身份拒绝。当前 entry 最多 256 条，达到上限不驱逐旧键或重发。operation/result 与 SSE 均是模型 public 加 epoch/session_id/generation/revision/npc_key/npc_resource。最后收据可跨同角色重入保留 `prior_session=true`；当前 operations 列表只含本 epoch 请求。不同角色不能继承或显示旧收据。新快照不补旧观察。

## 接线：root 必须完成

1. 主类 MRO 前置 `StorageGoldSession`；快照挂两个 view，SSE `storage_gold_operation` 的载荷键为 operation；POST `/api/storage/gold` 调 `transfer_storage_gold`。
2. BE 当前客户端包先应用 world 携带金币，再调 `observe_storage_gold(value)`；保留现有 purchase BE hook。两者被共享锁隔离。
3. `StorageSession.observe_storage` 的两处资产 delta 集合加入 `gold_update`。F8 必须先 strict decode，再 `StorageState.observe`，最后 `observe_storage_operation`。金币会话只允许这次已归约 0B 带来的库金绝对值与 revision 恰好加一；不会允许其它目录/详情漂移。重复同值 0B 可推进目录版本但不能补 BE 证据。接收序号屏障也在 decode/state reduction 前阻止旧包。
4. 每个当前客户端包末调用 `check_storage_gold_continuity()`；不能只在 BE/F8 后检查。完整68不得用于补金币回执；若 `storage_gold_pending` 存在须同步调用 `_recover_storage(_storage_context, storage_gold_pending)` 封存旧意图。root最终生产接线沿既有路径先安装权威inventory，随后在同一处理步骤且无中间await时恢复pending；7项生产dispatch专项和T515复核已确认其结果为unconfirmed，不会凭68补成功。重入后的68/08仅核当前状态。完整66继续现有 reset_storage_entry 路径。保持旧 client 包的主机过滤。
5. 主机共享 asset gates 仍调用 `check_storage_idle()`；仓库的 `check_storage_shared_idle()` 不能递归调用它。金币 guard 跳过自身预约，但继续 purchase/item/read 和主机全部共享门禁。

F8/05 与物品共用：有金币 pending 时先由金币会话独占路由，禁止先调用 purchase/item observer。还检查 item/purchase 不存在竞争 pending，任何歧义恢复；无金币 pending 时原 super 路径保持不变。root 单独的生产 dispatcher/router 测试验证公共接线，本任务不修改其文件。

## 终态、关闭与恢复

同一冻结意图的实际 BE 与 F8/0B 两域匹配才 confirmed；合法拒绝为 rejected，保留 raw_result，两余额不写。单域后拒绝、错误余额、拒绝与前像/原优先级不符由纯模型保留 conflict。非相关事件、非目标资产变化、未发送时回包、超时、断线、阶段/NPC变化或恢复请求将未完结模型封为 unconfirmed；模型已有 conflict 不被降级。

本地 close 只是隐藏，不清已发 pending 或经济锁。现有 StorageState 关闭后会失去 complete、详情并拒绝迟到 gold_update，所以本会话不绕过它重建“完整目录”，也不拿隐藏后的库金包冒充当前目录归约。关闭后的下一包连续性检查、BE/F8 hook 或3秒期限触发原连接权威恢复，保留已观察域与 unconfirmed 收据，要求新68+08核对当前余额。无需在关闭处理里发取消包；已在服务端发生的转账绝不声称取消。关闭排队未发送请求同样 guard 失败、零经济发送。

每个延迟发送、计时器、恢复都核原 operation 对象及 epoch/client/world/zone/entry 上下文。过期读取 timer 不得关闭后来金币意图，旧金币 timer 不得关闭新意图/连接。旧 world/client 已被替换时，仅封存原收据，不能向新流 emit 旧结果或 abort 新连接。同角色 reset 保留封存终态，不把待处理状态带入新 entry。

## 有限验证

`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests/unit:gateway python3 -m unittest test_storage_gold_session test_storage_gold test_storage_purchase_session test_storage_item_session test_storage_session test_storage_codec test_storage_state`

106 项通过，其中新会话 23 项。新增测试采用真实 Gold/Purchase/Item/Storage MRO、真实 GameClient.send_guarded、假的带锁 Connection；金库 0B 测试 dispatcher shim 明确模拟上述 root 独占的先归约接线，其余 F8 走真实 StorageSession。覆盖两方向和两到达顺序、同步写内回执、42亿/大总额、原拒绝优先级、部分证据+拒绝、单域重复、旧序号、严格 HTTP、发送锁内两余额/身份/资产/NPC/gates 重验、256缓存及深拷贝、自然HP/MP、隐藏/超时/实际取消、旧读/金币timer、新连接替换、68恢复协议和同角色历史。组合测试还保护无金币意图时原 purchase 私有 token 的超时/替换68恢复，金币层必须立即 delegate，不能用自身 token 过滤截断原扩容链。`git diff --check`通过。

这些都是离线合成验证，不代表当前实服金币成功、保存或网页反馈。后续由 root 完成现有地图玩家入口、两域真实回包、必要拒绝/断线/正常重登核对，复用已有可靠移动/保存材料，不扩展低风险研究或重跑已闭合验证。

## 交付与里程碑清理

提交后停止写入等待 root 验收。必要代码、测试和接口/异常说明全在三个跟踪文件；没有仅留在子 worktree var 中的独有必要产物。每个里程碑验收后，root 核子任务已停止、成果实际集成或 cherry-pick 补丁等价、无未提交或独有未保存内容，先归档必要证据和可复现材料，再清此任务工作树及临时分支；保留活跃/待验/未集成果、用户分支、当前主集成分支和 main，不重写历史、不推送。里程碑报告列出清理与保留原因。
