# T205 · PetSummon 生产会话接线（离线待验收）

2026-12-07。按 root 给定 `98181f2` 基线实施，没有调用 Git 核对、切换或提交。只修改 `gateway/pet_summon_session.py`、`gateway/standalone.py`、`tests/unit/test_pet_summon_session.py` 和本报告；T145 pure 与 OwnerPetSession 模块未改。没有 HTTP/SQL/Chrome、实服连接、配置修改、构建或服务进程操作，没有使用任何真实宠物。

## 实现

`StandaloneBridge` 新增 `PetSummonSession` mixin，路由 `POST /api/pets/summon`。请求严格为 T202 的六项字段：`epoch`、`request_id`、`pocket_slot`、`active_slot`、完整扁平 `expected_source`、显式 null `expected_target`。epoch 非负安全整数，槽位严格整数，源深结构比较不接受 bool/int/float 互换。源与实际 `world.pets` 行及同源 lifecycle `_rows` 同时核对，转换来源缺少顶层 record_hex/raw_hash 的合法行也支持；不把 origin 或本地 generation 称永久身份。

初始要求真实完整 entry、online/ready/loaded、当前 owner context、全部 REQUIRED section、宠物与技能完整屏障、角色存活，以及 living ordinary variant0 / equipment_slots3 源、目标 active 空、无动作残留、retired 全空。只发一次 T145 payload 原 8D；没有 8C、83、自动召回、自动补偿或自动重发。

每 entry 最多 256 个独立私有收据；重复 ID 在源/目标和 busy 核查之前比较原完整请求，源已经迁走后的相同请求仍返回缓存终态。`world.pet_operation` 与 `pet_operation` SSE 公开 pure 的六身份字段及 adapter 锁存 status。没有放进 inventory_intent。新 entry 公开 `pet_operation=null`，缓存重置。本轮不实现跨 epoch 的 `pet_previous` 展示；被异步回调捕获的旧收据可私有结案，但不发布到新 world/SSE，也不凭新快照改 confirmed。

`StandaloneBridge.check_shop_idle` override 给既有共享门禁增加召唤 busy。反向核 shop/skill、inventory、pickup、dialog pending/uncertain、移动和战斗；请求锁覆盖 schema→查重→登记→单次 send，网络回复期间通过 pending 保有互斥。

真实 Connection 写锁内 guard 复核 client/world/zone/epoch/entry_generation/owner context identity、完整源 record、公开行、目标与全部屏障/其它 busy，最后一步才设置 `write_started=True`。任何写前已归约 owner 包保守终止为 unconfirmed 并恢复，不当 90 拒绝或 8F 成功。写后 send/drain 与 reply 各 3 秒边界；取消继续传播。已锁存终态先于迟到 send 异常、取消或 timer。

外层 `StandaloneBridge.observe_owner_pet` wrapper 保留真实 PetLifecycle before/after、原 body 与真实 receive sequence，只在当前 context 且归约产生新对象时调用观察。67 的原解析返回仍供 CorePickup；其原始证据和容器控制冲突逻辑不改。90 只产生 pet_notice 而没有 owner_pets 时，召唤仍能归因结案。BC03/远端 6E 不进召唤观察。主人 6E 先真实归约，再保守 unconfirmed 和重同步；不交给不支持 6E 的 pure。突发完整 68 也不能倒填确认。

8F 先变真实资产但仍 pending，同代完整 BC 后才 confirmed。BD 不替代 BC；其它无关 67/90 可穿插。源同字节新代冲突。rejected 后迟到匹配 8F 仍按真实 reducer 更新资产，历史 rejected 保持并保守恢复。logout/transition/retry 在变 epoch/world 前封存旧 pending；所有非 online phase 在撤 owner context 前封存。恢复只 abort 原当前 zone，不发送宠物取消包。

## 离线检查

新增 `python3 -m unittest discover -s tests/unit -p test_pet_summon_session.py -v`：**22 tests PASS**。测试通过真实 StandaloneBridge、OwnerPetSession、PetLifecycle、PetSummon、GameClient.send_guarded 和 Connection.send；mock writer.write/drain 与本地 map fixture，不运行网络。

- 实际完整 entry/69 后 8D→8F pending→BC confirmed，slot0/slot19 与 active0/active2 的 motion +1；原始 payload、receipt/event 顺序、无 inventory intent。
- 真实 90 无 owner_pets 也 rejected；无关 90/67/远端 6E 不确认；主人 6E 的真实死亡投影先应用；BC03 与完整 68 不补成功。
- 严格 schema、bool/float/超安全 epoch、完整源字段、converted origin 行、同字节新 generation、variant1/2、equipment_slots2、死亡、retired、占用、零宠、256 上限、完整 expected body <4096B。
- 共享 move/attack/stop/pickup/core/inventory move/use/transfer/shop open/buy/NPC open/select/teleporter/self-heal/resync 全拒绝新写；反向各 pending/uncertain/战斗/移动与屏障逐项拒绝。
- 真实 Connection.lock 排队期间源换代、目标占用、公开源变化、motion残留、ready变化、写前90/8F与六上下文坐标变化均零 write。
- 六坐标 epoch/entry_generation/world/client/zone/owner context identity × drain return/error/cancel/reply timer 旧回调均不改新 world、不发新事件、不 abort 新连接。
- drain 后先收到双证再异常仍 confirmed；confirmed 后取消不降级；send 超时/等待回复超时/只有8F/取消为 unconfirmed 且不重发；transition/logout 旧结果在原 epoch 封存、旧 timer inert。

相关既有模块合计 **148 tests PASS**：`test_pet_summon`、`test_owner_pet_dispatch`、`test_owner_pet_session`、`test_owner_pet_review_regressions`、`test_standalone`、`test_shop_purchase_session`、`test_inventory_transfer_session`、`test_inventory_session`、`test_core_pickup`、`test_skill_session`、`test_shop_integration`。这些是本轮执行数，不沿用历史通过数。

## 待验收范围

交付为源码与离线结果，待 root 独立审查/集成；不是部署或实服通过。前端与总文档由 root 负责。本轮没有跨 epoch 用户可见历史、永久 request ID、SQL保存确认或原客户端交互验收。普通 variant0 三装备槽只为本有限接口准入；其余服务器时效/等级条件、静默拒绝、真实90、网络中断和持久化仍须分开验证。只有后续自然取得且明确授权的普通存活口袋样本和空 active 槽才可做实服试验；旧重要宠物不在授权内。
