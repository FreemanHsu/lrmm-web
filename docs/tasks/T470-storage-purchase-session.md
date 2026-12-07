# T470 仓库开通与扩容经济会话

2026-12-07，分支 `codex/t470-storage-purchase-session`，基线 `1f782b6`。仅新增 `gateway/storage_purchase_session.py`、`tests/unit/test_storage_purchase_session.py` 和本记录。复用 T460/T465/T466，不新增原版研究；未联网、调用 API/SQL、读取账户、操作服务进程/缓存或修改公共接线。

本任务服从当前推进安排：收束区域研究，优先接入地图、真实移动反馈与恢复，以玩家入口、服务器权威结果和异常闭环为验收单位。已有可靠证据直接复用；保留经济、随机结果和断线恢复必要验证。本交付是独立会话实现，不将阶段报告作为审批节点或实服验收。

## root 接线

无基类 cooperative mixin `StoragePurchaseSession`，置于 `StorageItemSession, StorageSession, ...` 之前。测试直接使用 `Host(StoragePurchaseSession, StorageSession)`，不依赖未交付的 T467。以下覆盖均调用 super，保留其他域：`init_storage_session/reset_storage_entry/invalidate_storage_phase/invalidate_storage_npc/check_storage_idle/observe_storage_operation/_recover_storage`。

- `/api/storage/purchase` 映射到 `await purchase_storage(obj)`；严格 body `{epoch,request_id,session_id,generation,revision,expected_quote,expected_gold}`。报价必须是完整当前 `storage_quote`，即 `{request_id,current_state,price}`，含原报价读取 ID。bool 不冒充整数。
- `storage_purchase_pending` 为当前经济 reservation 对象或 None，仅供门禁/生命周期使用，不直接序列化。读取和其他经济域通过 `check_storage_idle()` 共享互斥。
- `storage_purchase_operation_view()` 返回最后当前操作/同角色 prior_session 收据或 None；`storage_purchase_operations_view()` 返回当前 epoch 当前角色的全部收据。全部深拷贝。收据基础字段为 T466 `public()`，另加 `epoch,session_id,generation,revision,npc_key,npc_resource`。
- SSE `storage_purchase_operation`，payload 为 `operation=收据或None`。root 将两个 view 接入正常 world/API 状态，不从 pending 私有对象生成 UI 数据。
- 只将当前连接实际 BE 在更新 `world['player']['gold']` 后传给 `observe_storage_purchase_gold(value)`。必须使用与 F8 相同的真实 `skill_rx_seq`。未经 world 更新的调用不能形成扣费证据。
- 每个当前连接包完成投影后调用 `check_storage_purchase_continuity()`，核对完整 inventory、冻结 catalog 和金币状态。HP/MP 不属于冻结资产比较，正常 HP/MP 变化不破坏购买；角色死亡/不再 ready 仍不能继续归属。
- F8 继续经过 StorageSession codec/state 后进入 `observe_storage_operation`；经济归属返回非 None。未知/畸形 F8 走继承恢复入口。其他 mixin hook 始终获得独立事件副本。
- 复用 host `_storage_policy` 和 `check_storage_shared_idle`；后者只检查仓库外其他域，不能反调本仓库 gate。实际写入 guard 另调用 super 的 `check_storage_idle`，保留物品会话门禁而绕过自己的 reservation。

## 发送与归属

唯一 request_lock 下验证当前 epoch、原完整目录和 revision、同 session/generation、原 NPC 身份/policy、半径16的可信服务器位置、ready/online、完整68、宠物与技能快照、存活状态、完整当前报价和当前金币。T466 仅允许已证实的五档 state/capacity/price 关联，费用取自当前服务报价并核原表；无自造价格/容量。冻结完整 catalog（含物品/宠物/仓库金）、完整 `world.inventory`（pocket/equipment）及金币。

仅发一次 `F7 npc 01 01`。实际 `GameClient.send_guarded`/连接写锁内再核所有输入、资产与共享门禁，再以当前真实 RX 序号创建确认模型并冻结屏障。同步提高只读 F8 接收下界，确保连畸形旧序号包也在 codec 前隔离。发送、结果均3秒界限。无盲目重试、退款、预测金币或容量。

F8/03/01 必须携带原目录旧容量，BE 必须精确为 `gold_before-price`，顺序任意，两证完整才 confirmed。BE 只扣款或 F8 只成功仍 pending。未出现部分成功证据时 mode2/3 为 rejected；部分成功后拒绝、强制关闭、资产变化、超时或断线为 conflict。没有部分证据的异常为 unconfirmed；模型发现错误容量/异常余额直接 conflict。终态保存真实 raw_result 和证据字段，不倒填。

Readonly close 只隐藏窗口、清失效 quote/详情，不取消已发送经济操作；pending 继续占门禁，私有 catalog 不受隐藏影响。关闭后的真实双证仍形成收据并保持窗口关闭。新 open/quote/detail 在经济 pending 时拒绝；服务端 F8/0C 为异常，恢复而不是当成功。

confirmed 后清 quote、使旧 state.complete=false，收据 `capacity_refresh_required=true`；不替换旧 catalog、不生成新容量、不自动发送目录或经济请求。玩家必须显式重新08/open获取新完整目录后才可继续资产操作。拒绝保持原目录，但不会自动重发。

当前 epoch 最多256购买 ID，不淘汰；同 ID 同完整意图返回缓存，异意图拒绝。同 ID 缓存可在窗口已关闭或恢复阶段读取而不重发。reset 清当前 ID，仅将同角色最后收据标记 prior_session；角色由所选 slot 与 world player name/type 组合隔离，slot 必须为 int 0..255（拒 bool），selected.name 必须等于非空 player.name；空/未知身份不能购买或继承，跨角色不暴露旧结果。新的完整68/08不能作为旧操作成功证据。

context 绑定 epoch/client/world/zone/entry_generation 和对象身份；旧 timer、旧读 timer、旧发送错误不能结束新操作或 abort 新连接。phase/reset 终结当前经济证据后委托 super，避免覆盖其他域恢复。receipt 始终保存，即使窗口已经关闭；正确双证结果优先于随后旧发送异常。

## 验证与未验范围

`python3 -B -m unittest discover -s tests/unit -p 'test_storage*.py' -v`：105 tests PASS，其中本任务新增19组。使用合成包、生产 codec/StorageState/StoragePurchase/StorageSession 和真实 GameClient.send_guarded，仅实际 ZoneConnection 写入替换为离线连接；配置测试也使用既有离线 mocks，不访问 SQL/远程服务。

覆盖五档已知关联、旧容量成功、精确扣至0、双证两序、明确拒绝及部分证据冲突、关闭后收据、256ID同意图缓存、strict body、quote/revision/catalog/gold失效、完整快照、实际写锁下 NPC/位置/共享锁/资产变化、真实排队写锁、旧接收屏障含畸形包、发送超时/取消、成功后发送错误、旧 epoch/client/world/zone/entry/reset隔离、NPC移除、F8/0C、畸形F8、完整 inventory 变化、HP/MP变化、BE必须先应用、同角色历史与跨角色清理。已有模型边界由既有测试复用。

另只读加载 root 当前 `gateway/storage_item_session.py`，用 `CombinedHost -> Host -> StoragePurchaseSession -> StorageItemSession -> StorageSession` 组合复跑上述19组购买会话测试，全部通过；未复制或改写 T467 文件。该检查验证 cooperative 初始化/恢复/观察链的兼容性，不代替完整 standalone 集成与物品操作交叉验收。

未验证 root 最终 MRO、公共 API/SSE/UI 接线、真实 NPC/报价/购买、08新容量、地图移动反馈、真实断线重入和保存；由 root 完整可玩功能集成验收。没有新增宠物或金币仓库操作。

## 里程碑清理

代码、契约与可复跑测试全部随提交归档；没有只存在本 worktree var 的必要证据。交付 commit 后停止写入。root 每个里程碑验收后统一确认 agent 停用、成果已集成（cherry-pick 校核补丁等价/实际集成记录）、无未提交或独有未保存成果，再清理该任务工作树和临时本地分支。保留活跃、待验收/未集成成果、用户分支、当前集成分支和 main；不改历史、不推送、不自行删除。
