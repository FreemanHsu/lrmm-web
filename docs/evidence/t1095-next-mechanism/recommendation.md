# T1095 下一机制筛选

推荐仅一项：**F 键对唯一当前成员直接使用已有 56 项非零间隔普通 HP/MP 药**。这是新增快捷操作覆盖，药效和协议已经实现；不能包装成新药品族或新的实服药效结论。在 other18 当前真实批次及必要资产/退出收束后实施，不继续追18随机成功、抵挡、效果保存等稀有边界。

参考主库读取时 HEAD `72e4c67de5f5be85c3f862439828a7c3f8e4f203`。只读本地；没有读取正在进行的 other18 运行报告，没有 HTTP、SQL、账号、浏览器、服务/进程操作或主库写入。本目录唯一产物是建议及可重跑归档核验。第二账号仍只阻塞多人机制，不需要再询问。

## 现支持与实际缺口

FEATURES 双队列明确把“延迟直用”保留；当前代码也确有缺口，不是索引滞后。`web/quickbar-integration.js` 的 `directItems` 仅十项 zero-delay；`activate` 仅这些 F 键进入 directItem，`directState` 同时要求主人/宠 zero-delay profile 与 delay=0。56 项已能绑定快捷栏，按 F 目前仍只选源预览。

已有的正常背包主人/宠物使用支持全部56项，可信 provider、完整八字段源、原84、85+正确对象BD双证、共享业务锁与迟HTTP/未知保护均已具备。`GameplayUI.useStat(beforeDispatch)` 与 `PetStatItemUI.confirm(beforeDispatch)` 已能执行延迟药；前者在回调后重新调用 consumableSelection，后者确认前核 delayRemaining。后端主人和宠 session 共用 `StatItemDelaySession`，最终 write guard 核同ID剩余间隔，实际write时登记；无需第二套计时器、新API或新经济会话。

这项不依赖学习/SP、战斗受伤、成长、复活、新地图、新NPC服务、第二账号或未知宠效果。工程与原机制依赖已满足；**fresh物品持有、角色完整状态与当前已加载capability仍是实际执行前件，不承诺历史配置就是当次运行事实。**

## 必要原证与本次核验

- `docs/tasks/T708-shortcut-behavior.md`：F物品分支476db6–476eda、首堆46cd70–46cd9f、目标字段加载425e28–425e3f；原目标列非零且四成员恰一选中才直接46ce20，鼠标仍进入目标选择，F按下沿而非repeat连发。
- `docs/evidence/t846-delayed-source/delayed-consumables-source.json`：本次逐项核 **56/56 原 client_row[8]=1**，列26等client_delay_ms；不能仅借T708的十项样本泛化。10个归档machine hex窗口各自SHA复算全同。这里只核已归档原文/字节，不冒称重读外部原EXE/ELF或新运行认证。
- 同归档/T846说明同ID跨槽间隔、20项全局容量、elapsed必须严格大于delay；登记与实际BD/85结果分离。原多项清理边缘未完全复刻仍欠，不为新增F入口补造Windows算法。
- `docs/evidence/t849-current-config-01.json`：SHA与当前provider固定值 `dacee8afe73d1a5125163ac0bf6838170f77a4cabf4bbcc5226a990f05923902` 一致；56项配置比较全true、complete且console正常退出。现 `gateway/delayed_consumable_provider.py` 已提供使用与普通购买profile；本次没有再查SQL。
- `docs/tasks/T851-delayed-live-driver.md`、`docs/evidence/t851-delayed-actual02/`、`t852-delayed-recovery-actual01/`：4376主人普通购买、消费及后续恢复已有有限原双证。原driver failed不能改成通过。
- `docs/evidence/t857-delayed-pet-actual01/`、`t857-root-acceptance.json`：4376对宠已实际原84/BD MP6→26、85清槽、召回/恢复/重登及正常退出。它是共同消费机制证据，不替代新F入口、其它55项或全局宠vital保存。
- 最近 `docs/tasks/T1085-next-pet-contract-review.md` 的relation2研究已经形成当前other18工作；其缺失宠效果表、随机结果及代际边界继续原合同，下一项不扩该稀有验收面。

## 有限交付文件归属

|归属|最小范围|
|---|---|
|输入适配组件|`web/quickbar-integration.js`：增精确56项原证集合/目标profile识别；复用现directState/directCurrent/directItem，不改Quickbar绑定格式或新造发送器。`tests/js/test_quickbar_member_item.js`补延迟主人/宠、首堆、间隔与冻结反例。|
|root公共UI与集成|`web/gameplay-ui.js` / `web/pet-stat-item-ui.js`仅在实际类链证明必要时作窄修改；现sender能接延迟profile，不预设要改。`web/index.html`只更新F提示；`tests/js/test_quickbar_item_dispatch.js`与`tests/browser/test_quickbar_member_item_offline.py`接少量真实sender/正常页面边界。公共后端保持既有使用协议/共享计时。|
|有限驱动|扩原 `tests/browser/quickbar_member_item_flow.py` 一个显式可信延迟模式，旧slot0/3704默认不变；原窄单元测试加该模式。复用 `test_mp_consumable_live.py` 的delayed_state/delayed_use_proof、既有普通购买与auth/close入口；不另建全新驱动、root壳或资产比较栈。|
|root合同/证据|冻结有限字段/输入来源及允许的角色/代表item，更新FEATURES/CONTRACTS/CURRENT，独占本批var；实服、loaded源码、lease和所有清理只由root负责。|

必须保留：只有 function-key 直用，pointer/技能/拖放仍零直接发送；唯一有效成员、移动slot0→用药3、移动slot1..3→宠0..2、源首堆不可跳过。完整owner/epoch/stream/entry/源八字段/member revision/宠代际和属性/profile冻结；同步paint/选源及最后派发再核。间隔未知/正值/同ID跨槽不得发；不得自动排队到期后发送。新的用户按键才是新意图。pending/unconfirmed不因间隔到期释放；迟HTTP不覆盖先到SSE，恢复不重发。

最小离线新增：延迟profile正确与伪造/重复拒绝、主人/宠当前唯一目标、同ID跨槽/跨主人宠共享间隔、等待同步与最后callback间隔变化、未知锁、首堆变化、旧generation/epoch、pointer/取消零POST。原间隔纯模型与已有双证无需机械重做大套，新增真实类链负责证明适配没有绕过它们。

## 预期首次真实完整流程

建议代表 **4376：MP20，231ms**，先主人目标。other18收束后，root另fresh选择合法既有角色并核完整66/六或八原67/68/43/44、当前首堆和capability；优先复用现持有合格源。不能从本报告推断源仍存在。

若没有源，既有057 NPC90普通商店已支持4376；只在root把**一次正常采购1件**写入固定本批预算后，按fresh可见NPC/近距/9C价格税率/完整85+BE购买，绝不用历史行号或坐标。可选既有slot2仍在057且other18已正常收尾的角色；角色/地图/来源由fresh决定，不能暗改旧slot0驱动的硬编码来混身份。无合格源且未纳入采购就零用药停止，不能换药碰运气。

流程：正常绑定 → 鼠标预览/取消零POST → 明确唯一主人 → 等当前共享间隔可用 → **一次F** → 唯一84(slot,3)，原源85精确减1/清槽与主人BD03 stat11双证。监听既有真实delay事件/快照记录正remaining；231ms窗口若未捕到仅标观察欠项，绝不再耗一件补样本。满MP允许消费但只能证明满值消耗，不说实际恢复20；缺MP时需分开自然回复。

硬刷新零POST、一次完成态正常恢复核原新66/67/68/43/44与剩余源/完整保护资产、正常logout；必要独立重登沿原工具而非重复用药。原报告遇任何未知或工具断言仍保持failed，root只收束本人连接；不会补发药物以凑完整流程。首次不召唤宠、不再施18、不故意受伤，也不复用已消费的历史4376。宠F路径先有限离线，真实样本列后续欠项。

## 不能推断与未选项

单次F不能证明56项逐一实服、服务端冷却拒绝、恰好231ms实时时序、20项满表、Windows输入/多标签、任意宠vital跨entry保存、序列号/数据库或崩溃持久性。间隔是原客户端使用门，与服务器权威结果互不替代。

不推荐把319强化当第二新增机制：当前 `gateway/enchant_profiles.py` 已有319 profile并接现有enchant入口，FEATURES所欠降级/销毁主要是随机验收，不能重做产品或刷结果。宠装备/制造未在本轮找到同等闭合的有证新入口，不为凑两个候选扩源研究；NPC300无任务写的其余分支/26–27/23–24/多人仍各有原前件，均不挤占这项已具备工程依赖的可玩增量。

本次只推荐上述一项。完整输入SHA与可复跑检查见 `audit.json` / `verify.py`。
