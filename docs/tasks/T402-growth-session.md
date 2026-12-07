# T402：角色单点成长会话

2026-12-07。基线 `3256d99`，独占新增 `gateway/growth_session.py`、`tests/unit/test_growth_session.py`、本文。依赖 root 已主审的 T400 原提交 `3e5e947e28d28e97b0bbf42e09381ef701bbb798`；在本任务分支单独 cherry-pick 为 `cc337c0`，模型不是 T402 成果。没有网络、实服、SQL、凭据、进程操作、缓存改写或真实角色资产操作。

## 已实现的会话边界

`GrowthSession(EquipmentSession)`复用既有 init/reset/invalidate/check_shop_purchase_idle 生命周期。`allocate_player_stat`严格接受 `{epoch,request_id,attribute,expected}`；expected 为完整 level/free_points/14项stats，枚举和整数域由 T400 模型校验。当前entry只允许一个pending、保留最多256个request_id且不逐出；同编号同语义读原收据，不重复发送；异语义拒绝。返回纯模型public加epoch，不提供乐观stats/自由点更新。

发送使用真实 `GameClient.send_guarded → 当前zone.send`，同步guard在 `Connection.lock` 内、任何 framing/bytes 之前执行。guard再次核对 epoch/client/world/zone/entry_generation/owner context、ready/alive、全套初始资产、静止服务器位置、完整expected、完整角色/物品/owner宠物快照和所有共享未决门禁，并以实际写时 `skill_rx_seq` 重建模型floor。三秒发送deadline及独立三秒结果deadline。BC早于drain成功、迟到OSError或发送超时均不得降级confirmed。

每包成功投影后，observer复用现有合法角色BC/BD及宠BC/BD投影。只有严格当前BC03的自由点P→P−1确认，P不变仍pending；等级、身份、非预期资产变化或消费跳变conflict。完整inventory/GP冻结，宠物来源或布局变化conflict，但合法HP/MP/宠stats变化可继续观察。actual stats不要求只加1；不本地预测派生值。结果不明或冲突按现有重连流程恢复，只终止仍属于本操作的zone，不重发BB、不补点、不回滚。旧observer/timer/send完成不修改新world；同角色重新入图只保留 `prior_session` 只读历史。

## root 必须接入的生产钩子

1. StandaloneBridge 的 `EquipmentSession` 基类替换为 `GrowthSession`，保持原类顺序及已有 init/reset/invalidate 调用。继承链已包含EquipmentSession，不重复加入第二份。
2. `/api/player/allocate` 直接派发 `allocate_player_stat(obj)`。保持完整HTTP失败/本地校验的既有serverRejected语义；未知结果不自动重放。
3. 顶层snapshot增加 `growth_operation: growth_operation_view()`、`growth_operations: growth_operations_view()`。会话通过既有emit发送 `growth_operation {operation,epoch}`，epoch由Standalone.emit添加。
4. 只有本包仍属于原world/owner/entry且成功投影后调用 `observe_growth(body, sequence=skill_rx_seq)`；随后调用 `check_growth_continuity()`。原66/reset不可倒填旧成功；异常解析不要调用observer。延迟投影仍需既有归属门禁。
5. 正常UI角色入口和全局共享busy按T400–402契约接线；UI预览不是服务器状态。后端既有check_shop_purchase_idle动态分派可阻止growth pending期间的其它资产/移动/技能入口；root应以真实API验证入口没有绕过门禁。

## 离线验证及限度

- `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p test_growth_session.py -v`：26/26通过。
- 原 `test_equipment_operation_session.EquipmentSessionTests` 在测试类 `EquipmentBridge=GrowthBridge` 下运行：29/29通过，验证新继承链保留普通装备生命周期与门禁。没有替换生产API、observer、reducer或实际Connection锁。
- 聚焦测试用 `GrowthBridge(GrowthSession,StandaloneBridge)`，先调用原 `on_packet`，再明确调用新growth observer/continuity。使用历史66/完整entry fixture和合成BC/BD/宠/GP；writer假实现、Connection锁为真。此组合证明会话语义，**不声称已验证root生产API/snapshot/dispatcher接线**。
- 覆盖固定四正文、非法schema/expected零写、256编号上限无逐出、相同并发请求、双向共享门禁、写锁前像/GP/装备不明重验、实际RXfloor、同点数/BD不确认、合法宠BC/BD、自由点跳变、等级/身份/GP/物品/宠来源冲突、结果/发送超时、取消、确认先于迟错误或超时、旧entry/timer/owner/world隔离、同角色只读历史。
- 无实服加点、重登持久化或Windows对照验收。原服没有事务ACK，此收据仅是串行窗口内的BC消费观察；不唯一归因并发外部成长，不能宣称持久化证明。root继续完成正常入口和真实恢复闭环，无需重复已可靠的协议研究。

## 里程碑清理交接

本任务没有必要产物只保存在var；全部源码、测试及证据说明在这三个文件和明确T400依赖提交中。主agent验收并集成T402后可按持久规则核对补丁等价、确认本子任务停写及无未保存成果，再清理任务worktree/临时分支；不要删除仍活跃或尚未集成成果。
