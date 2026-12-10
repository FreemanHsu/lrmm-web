# T1143 · 口袋宠物普通3709脱下纯意图

基线 `e48a3276`，按 [T1142](T1142-pet-unequip-shared-contract.md) 冻结接口实现。只新增纯 `PetUnequipIntent`、三字节 `unequip_request` 与指定单测；没有发送器、实服、网络、SQL、浏览器、服务、缓存或主库修改。T1137 已验穿装不重放。所有新交易均为离线合成，不能称4D实际验收。

模型准入核完整真实 PetLifecycle / `_rows` 当前行、同源generation/origin、存活完整口袋、开放占用3709/正actual duration、完整库存首空及严格整型。三装备槽双零一致、闭槽全零；其它开放占用槽只当前可信3709，不把未知配置当无依赖。脱下不沿用穿装require_level，也不要求历史穿装收据。profile_id精确匹配当前可信provider；会话仍负责完整49字段、owner/entry/位置及共享锁准入。

实际成功须完整有序 `85 → BC → 4C → BC`。85严格首空/item3709/count1/冻结duration，完整八字段原值记录，非零aux允许；`hidden_source_fields_verified`恒false。两BC分别保存实际14统计/synergy和严格递增sequence，即使字节相同也不去重。前BC不清装备，所选 `4C storage1/reason0` 才清装备，后BC才confirmed。源原67和origin保持，不预测属性收益。

复用T1130 `_replay_pet` 和既有库存/金币精确parser，核真实 `copy.copy(before).apply` 完整after；所有解析/前后像校验先完成，畸形或伪造transition原子raise且不推进seq。观察连续全资产前像，合法非目标宠统计/被动3D/4C可以继续，目标未证3D、额外库存、GP变化、混入4E或容器变化停止。所有成功observations仅留合法有序前缀；非原子缺85/被动BC→4C不能补返还。

干净 `4B kind2/code2或255` 才rejected；code1/其它未知无证据为unconfirmed，部分证据后任何4B为conflict且记录实际rejection。新67/68只unconfirmed，不能补旧ACK；timeout只封账。旧epoch/sequence先隔离、public/输入深副本、终态锁存。沿原4F边界，6E实际生命周期变化和owner8A/8B实际库存变化保守conflict，远端不改前后像则可继续；本批没有新增timer宽免或actor归属推断。

## 验证与原证

- `python3 -m unittest discover -s tests/unit -p 'test_pet_unequip_intent.py' -v`：19项首轮通过，`var/t1143/unit-01.log`。
- `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests/unit python3 -m unittest test_pet_equipment test_pet_equipment_intent test_pet_equipment_projection test_pet_unequip_intent -v`：72项通过，`var/t1143/adjacent-01.log`，含原4F、codec、真实不可变投影及新四段。没有完整回归或实服测试。
- 新case覆盖两份同字节BC、非零actual aux、三种partial、缺85非原子/被动移除、乱序/重复、错地址/装备槽/reason/时长、非首空、明确拒绝/未知、完整67/68不可ACK、非目标合法自然包、未观察前像、原子错误/旧context、独立输入和终态锁存。
- 测试采用原785 fixture并明确合成已装source，未伪造实际脱下证据；额外只读核T1137原788三包和789目标原67，后者仅说明已有可表示的当前装备。T1140完整REVIEW及source-evidence中的原队列、首空、85序列化和非原子边界为本批协议依据。
- 首轮模型/相邻检查均无失败；未删除或覆盖日志。`var/t1143/sha256.json`保存本批源、原证、日志与交付文档指纹。T1144只读借本树真实模型/codec完成26项会话测试，其证据由T1144交付。

模型SHA256 `ca0cf6cd5e8acf06fe6cb1ae7d53e2cdd6a1bac10b7376a95dc3e945735bb7be`；codec `8032f0a17a5da90ac05368a19cc21603abbd7e37a1ae66a8039248a047e7add0`。模型冻结后只整理文档和指纹，有限提交后停止待root顺序审查/集成。所选SQL、真实部分/拒绝/计时变化、Windows、经验收益及其它物品仍未验证。
