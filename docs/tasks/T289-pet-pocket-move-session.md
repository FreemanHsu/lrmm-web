# T289 — 宠物口袋移动会话接线（root）

基线36da017，依赖T287纯确认器（尚在实现）。root独占gateway/pet_pocket_move_session.py及后续standalone路由、新会话测试、公共契约；T287不改这些文件。已接Standalone生产路由并完成定向离线验证；尚无UI或实服验证。

请求 /api/pets/move，精确六字段epoch/request_id/source_slot/target_slot/expected_source/expected_target。两个槽均口袋0..19且不同；空target为null，非空完整目标投影确认交换。复用现有pet_summon_pending/requests/last/共享锁、单次send_guarded、超时恢复及真实owner观察；不新增并发经济操作锁，不重发83。不修改物品移动/背包数量语义。

写前重复核当前实际lifecycle全snapshot及world全宠物投影；完整入图、角色存活及其它共享操作门禁；cached ID不同intent拒绝；失败/跳过owner观察为unconfirmed并重同步。纯模块的支持域、确认序列和不可归因限制以T287主审后契约为准；尚不把此草稿视为已满足。

下一步：审查T287真实依据及纯状态机后接路由，定向测试实际Standalone+Connection互斥、空目标/交换/同ID/写前变化/失败枚举/重连与旧回调。所有测试离线；此任务无实服操作与消费，root仍唯一实服操作权。


实际离线结果：新增8项会话测试通过，连同T287纯模块/召唤/收回会话共82项通过（1.992秒）。真实Standalone、Connection锁及owner归约，transport为mock writer；精确83 01源目标只发一次，源91后保持pending、目标67后确认，交换双67同理。还覆盖双方完整确认类型、ID跨kind与反向共锁、写锁等待期间同字节换代零发送、失败枚举conflict、遗漏owner观察unconfirmed、超时自有transport恢复不重发。

首轮8项中1测试错误：原测试期望恢复后旧ID还能返回缓存；实际set_phase(reconnecting)失效owner context，既有入图门禁拒绝旧身份。检查owner_pet_current及现有召回恢复契约后改为要求拒绝并保留原unconfirmed收据、零重发；未改生产逻辑来凑通过。网关仍运行loaded8b7d068，此API磁盘接入不等于已部署。

追加历史真实输入检查：从固定SHA T266-03 after_public提取6份原120B（starter-records.json），验证variant1/零装备槽均可离线准备0..5→空19，0→3不同resource交换也可准备；未生成响应、未发送请求、未声称当次资产或实服成功。test_pet_pocket_move_samples 1项通过，生命周期输入保持不变。

## Root集成默认回归发现与修复

var/t286-291-integrated-default-01.log记录2331Python/16失败，均为T289将共享锁提示统一后丢失“召唤”，旧召唤门禁断言不匹配。未删除或改松原测试。root改为按真实pending receipt.kind显示具体动作；首修只用动作名又触发19个通用“宠物操作”断言（var/t289-busy-message-regression-01.log），最终“请等待宠物操作（召唤／收回／口袋移动／交换）结果同步”同时保留一般类型与具体操作。77真实Standalone/会话离线测试2.176秒通过，var/t289-busy-message-regression-02.log。无协议或锁逻辑变更。随后默认2356Python/41.841秒及全部配置JS通过、无资源跳过，var/t286-293-integrated-default-02.log；T293后续UI更新另行复验。
