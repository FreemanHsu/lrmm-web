# T340 — 单只复活生产会话/API与报价投影

基线`e148f34`；分支`codex/t340-revive-session`。本任务仅改新增付款mixin、现有只读service适配、Standalone接线、新测试和本任务记录。遵循用户最新推进方向，复用T206/T215/T219/T220/T227/T336的原规则与生命周期证据，完成可操作API到服务器权威结果及异常恢复的接线；不重复区域或费用数学研究。

没有读取凭据、联网、登录、实服操作、SQL、进程/缓存操作、实际付费或网页验收。所有正价、BE/A4和writer均明确离线合成。生产默认费用提供器仍返回`None`，无正价、无三等级常量，没有默认开放实际9F。

## 已接合同

- 新`PetRevivePaymentSession(PetReviveSession)`，Standalone采用此mixin。`POST /api/pets/revive/one`严格只接受`epoch, request_id, pocket_slot, expected_source, expected_service, expected_fee, expected_gold`。完整公开`world.pets`行及完整七字段服务前像均严格类型比较；HTTP金额只作前像，费用必须重新来自服务器侧provider。
- `_pet_revive_quote(level, tax)`合同为`{fee: u32, price_profile: 非空字符串}|None`。默认`None`。报价仅对完整真实生命周期、全公开pets一致、无retired、variant1、stats_current、装备槽0..3和当前9C服务/NPC位置成立的候选。满HP不额外禁用。缺失/坏状态只产生空报价，不破坏旧只读服务查询。
- 顶层`snapshot.pet_revive_service`保持`service,pending,uncertain`并加`quotes`。每项精确`pocket_slot,source_generation,level,fee,price_profile,affordable`。服务SSE携同投影；金币和主人生命周期改变后仅投影确实改变才广播。付款未决时空报价；生产默认始终空报价。
- 顶层`snapshot.pet_revive_operation`和`pet_revive_operation` SSE的`operation`携T336公开字段加`status`。同角色恢复历史增加可选`prior_session:true`；历史不重解释为新会话成功。`last_pet_revive_operation`私有绑定发送时`world.player.name`，新66只有同角色可见，换角色隐藏。旧HTTP/timer不覆盖历史或新世界。
- request_lock内准备，在真实Connection写锁guard再次核完整生命周期快照、公开行、服务、NPC同对象/位置、权威距≤16、可靠位置、费用及profile、金币、完整入图屏障、共享操作锁；以guard当时RX floor重新建立T336。仅同一冻结9F payload写一次。内部`write_started`保留实际guard到write事实；预写变化为零9F且未确认，不称拒绝或已扣款。
- 独立每entry 256收据、不淘汰、不重发；同ID相同完整前像返回既有结果，改变前像拒绝。共享shop gate与召唤/收回/口袋、背包、技能、商店、奖励、移动、战斗、拾取、NPC/服务读取及手动同步互斥。关闭服务只隐藏窗口，已发付款锁保留到结果/恢复。
- 每个真实BE和每次已应用owner lifecycle传入T336。真实金币/宠物先沿既有生产路径更新；BE→A4才confirmed。90不是复活拒绝；6E不能纯模型复演时先正常应用再未确认恢复。异额/来源换代冲突，单证/超时/取消/68全量/服务或NPC失效均不重发、不退款、不造67，只恢复捕获的自有连接。正常服务关闭后仍可接收原付款BE/A4；不同服务前像不能确认。
- 非BE金币变动在下一实际分发或owner模型连续性检查中未确认/冲突恢复。旧epoch/client/world/zone/entry/owner context/服务flow回调不写新世界、不终止新连接；发送后异常返回终态收据，不能用普通400误导UI成“未提交”。取消保留终态并继续抛取消。

## 检查

新增29项`test_pet_revive_payment_session`使用真实历史脱敏67（T287 fixture固定SHA由复用helper核验），真实Standalone分发及Connection写锁，synthetic provider显式命名`synthetic-offline-only`。覆盖默认无报价、完整六候选/affordable/SSE去重、严格schema/前像、费用重算、零费真实BE、双证、单证超时、顺序/异额冲突、同字节新generation、无关owner连续观察、close、跨操作锁、完整屏障、14类guard后变化、7类旧context、发送/取消/迟drain、真实68与6E、NPC移除/距离16、服务更换、256收据以及实际新66同/异角色历史隔离。

定向组合实际运行：

```sh
PYTHONPATH=tests/unit python3 -B -m unittest test_pet_revive_payment_session test_pet_revive_intent test_pet_revive_session test_pet_revive_dispatch test_pet_revive_service test_pet_revive_update test_pet_revive test_pet_summon_session test_pet_recall_session test_pet_pocket_move_session test_owner_pet_dispatch test_shop_purchase_session test_starter_reward_session test_inventory_transfer_session test_skill_session test_standalone -q
```

250 tests / 3.662s，退出0。`git diff --check`通过。未重跑全仓、浏览器、价格原库探针或实服。

## 后续边界

待root顺序集成与主审。T339负责正常付款UI，root负责web连接白名单/世界入口，未触碰其文件。root后续接经过验证的精确费用provider，同时将现有能力投影`read_only:true`改为`read_only:false,single_revive:true`；本阶段保留旧能力兼容，UI以可信quotes为门禁。

本任务不是D09实服完成，也不证明真实收费、BE/A4因果事务身份、保存持久性、真实断线切点或真实重登一致性。后续实际收费仍受资金/资产授权边界约束，不得改库、卖/丢未知资产、转旧角色资产或重跑已验经济实验。所有已验证恢复/地图证据继续复用，不以阶段报告作为新审批节点。
