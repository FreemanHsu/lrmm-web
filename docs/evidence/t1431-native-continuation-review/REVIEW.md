# T1431 三活动宠原Windows实验：新有界接续建议

结论：可复用已完成的三召准备，但不能继续旧900秒租约，也不能把旧零连接采集当A/B。建议新增一个**零业务网页重建基线 → 原Windows A → 条件满足才B → 网页全资产补核及三收回**的独立有界接续。全程召唤预算为0。本文是接口候选，未实现、未执行或取得新的现场授权。

## 已存在的真实前像

T1418归档实际866已确认2035/2034分别入active1/2；543的active0来自原862，不能重召。866最后完整快照为057/(94,107)、三活动/五口袋。正常close866/offline867及released是历史事实，不是当前网关代次；此后slot2有真实业务，执行前必须由root fresh核最新全账号offline/last_close/全部旧租约。

复核归档report/raw/root-audit/released绑定及原5POST，仅两次summon槽1/2。866最后完整快照后有两个实际BD00：HP13136→13146、MP261→271。审计已保存真实tail派生pets，但`complete_public_snapshot_after_tail=false`。历史参考必须同时携带原完整快照、原两条尾包及独立派生pets；不能把派生行伪装后来收到的完整state，不能忽略尾包后拿261作退出MP。

本次读取的旧native.ndjson恰capture_listening/capture_stopped两行，connections=connections_completed=0、lease released。没有A、没有B、没有正常342退出样本。旧T1411 recall_predecessor位于var/t1411_web.py:237，要求真实closed_requires_web_assets边界并从旧prepared.observed_start_utc限900秒，现有材料不能通过。不得填假connection_id、复制A为B、移动旧开始时刻或改旧report状态。

## 最小新阶段与预算

1. **W1-new零业务网页fresh。** root先fresh核原EXE/观察器/自有转发/端口/原客户端未运行、同账号无使用者和唯一租约；这些历史记录不能代替现场。沿现make_session正常鉴权/选择slot0/arlen1707/057，取得真实完整66、八67、68、43/44/4A/46和原owner/PetLifecycle。只能三活动0/1/2=原543/2035/2034、五口袋1..5，全部身份由完整origin/current匹配，不按resource任选。零summon/recall/移动/物品/经济/施法/resync。长离线前像桥通过后，留完整current/raw、实际UTC与同host monotonic；正常关闭并留尾包，作为新W1。这个新网页阶段不是重新准备三宠动作。
2. **原A。** 被动采集从新日志/首连接之前开始，按原65早锚、三完整身份、BC/BD原序及正常342关闭契约。只站立自然等≤120秒。必须由**同次A**的BC得到实际较低maxMP，再在退出点击前已确认身份的2035或2034上看到currentMP严格大于该值。866的509/526/992、旧712或网页W1高值都不能作为A的门。原首BC可以早于67，仍保留当时未归属标志，后由同连接唯一67核身份，不回写事件。
3. **B仅一次。** A有门且原342/UI退出、双EOF、双writer正常close/无记录损失全部通过，才允许一次B；从新65/首BC/首67及后续BD观察≤30秒，再原正常342退出。退出点击后A/B尾部BC/BD全部保留；gate不是最终值，比较以A实际最后事件与B首链/末链分别列示。任何额外Zone、自动恢复、掉线、强制cancel、日志不完整均停止样本，不追第三次登录。
4. **W2网页完整补核→W3收回。** root先证明原游戏确已自行结束、所有连接正常关、capture正常停止、账号已交回且源/租约不漂移。W2正常零业务fresh全入图，与W1-new完整跨entry资产比较通过后，按现正常UI仅active0→首空0、active1→首空6、active2→首空7，各一次。首空必须每次由真实当前袋计算，不能只硬填历史槽。每笔53/8E/67+源BC/BD、真实PetRecall和完整八宠reducer先confirmed再下一笔；未知或非源stats/synergy变化立刻停，只正常close，不假称全部收回。W3八口袋完整后像及尾包单列，再正常网页退出。

新整段总窗建议仍900秒，从W1-new实际登录开始，网页基线/回收各≤180秒，A自然等≤120秒、B观察≤30秒、各原正常关闭等待≤30秒。最多4个计划会话，summon0、recall≤3、resync/move/economic/cast/item0。旧862/864/866和零连接采集留为独立历史尝试，不倒填进新四会话。root应在每阶段开始/派发前检查剩余总窗，为正常关闭留预算；到期只执行已拥有连接的正常cleanup，不继续业务。

**A无门分支必须真实。** A正常关闭后不再B，记录`no_discriminating_natural_sample`，可由新合同明确允许W2补核/三收回；边界只含一个实际A连接及关闭证据。旧analyze-budget.py强制两个不同Zone，不能直接用于A-only成功收尾。最小可另抽它的单连接完整性校验用于实际A-only边界，保持原双连接分析不变；不能用空B/虚拟B绕门。若根本没有A，不能构造native关闭证明进入本实验召回路径；是否另立纯回收任务由root显式决定。

## 两段时效与完整资产接口

**历史866→W1-new是唯一必需的小适配。** var/t1417/partial_assets_budget_bridge.py:72 compare_entries仅在`expected_active_slots==(0,)`启用长离线_partial_time，三活动仍硬限wall≤901。不要全局删900限制，也不要将三宠裁成一宠。建议封闭新接口：

`historical_three_active_fresh(reference, fresh, fresh_rows, *, current_start, current_fresh, reviewed_intervals) -> proof`

reference精确绑定866 report/raw/root-audit/released/582源tar与之前862/864链；内含原complete_snapshot、真实tail、tail_derived_pets及`complete_public_snapshot_after_tail=false`。用真实原PetLifecycle应用尾包，仅在内部比较视图使用派生pets并输出分类，不制造state.bridge_ms/record。新fresh先entry_proof；原完整八宠/源代次、九timer、全部库存八字段、六附加201、9003/9004、GP/SP/技能/任务/XP/44/owner14stats和空effects继续严格。

历史type2用真实866原68至新fresh墙钟；type1仅root已核slot0实际在线包络（至少866全在线和新fresh<=180秒），离线及其它角色在线不可当slot0装备在线。未知slot0中间使用则停，不能假设零。新fresh UTC/monotonic一致≤1秒、state时标在请求包络内；不沿用旧一秒读取额外门。九timer精确复用interval_budget/compare_inventory，正值单调/身份/过期原规则不变。三3709用当前view旧35040而非origin过旧值、真实在线预算；_duration最高905秒不需放大，因为两短在线段与长离线墙钟分离。

仅活动HP/MP跨entry差异属于本欠项，逐项保留前后14stats、raw120、实际BC/BD；非vital/max/synergy/budget不通配放行。2035/2034的pocket-origin budget3→新active67 budget0，只可复用inherited_budget_bridge全部精确前件；543已active0→0不可再借历史3。新W1全部原active67后，native A/B和W2通常应预算0→0，不能持续重复转换例外。五口袋raw只既有96..99例外且全decoded不变。owner仅新entity重绑定，其余保持；原包自然更新须独立真实owner replay，不按活动宠容差处理主人。

**W1-new→A/B→W2直接保留新900窗。** 用新W1实际完整entry/current为起点，T1413 compare_entries或已有budget_bridge三活动分支保持其wall≤901/online≤904；intervals分别真实W1网页、A、B、W2，不能把离线缝合为在线。新W1如有关闭尾包，按同样规则保留/重放，不强制伪空尾。T1414 plan原六键可保持：a/b/a_exit_at_ms/w1_pets/timer_clocks/online_intervals；w1_pets改绑定新实际active67完整view，不再引用旧866。timer_clocks起点在新W1原67/68之前，终点覆盖B全部关闭；旧README“早于8F”是原召唤准备的锚，新零召唤基线应在新合同明确改为实际67基线，代码没有必要追溯旧8F进新900窗。

## root最小接续边界

保留旧report/source/租约及旧recall_predecessor不变；新增封闭phase `reanchor_three_active`（业务0）和本次真实native boundary loader。边界建议字段：experiment_id、固定slot/name、historical_reference_sha、新W1 report/raw/audit/released SHA、actual_native_sessions（一A或真实A/B及各connection_id/UI退出时标/close证据）、journal SHA、analysis SHA、normal_close/game_absent/capture_stopped、真实online_intervals和UTC/mono、实验截止时刻、下一阶段允许动作。它必须逐字段核原件，不能由一个status代替所有前件。

回收复用原build()/make_session、T1416静止seed门、T1415自动恢复仅cleanup及正常close竞态修复；run_steps仅复用现recall循环，新的前置返回新W1和实际native边界，不能再调用旧prepared900窗。每个arm/dispatch现fresh、完整expected_source、请求ID、stage、首空、单次预算均核；不能把自动恢复当新业务许可。现T1413逐笔守卫不会保证所有原机制必被接受，尤其非源协同重算仍拒绝；本任务不扩大这一门。若发生，保留实际完成清单，不重发或改顺序追成功。

原观察器只保留活动宠BC/BD/67，主人/经济/技能原包及TX正文不透明；网页端点资产核同不证明native中间从未净零变化，双EOF也不是保存ACK。成功结论仅是本次原Windows A/B是否出现有区分力回退及已证收尾，不是全局HPMP修复/收益/保存通过。

## 本轮有限检查与交付

check.py仅stdlib读取指定脱敏归档及AST，未导入wrapper/attest或执行项目入口。核原866报告/raw/租约绑定、原两次召唤槽、真实尾两BD数值、三活动身份、旧native零连接、旧900和双连接强门；check01.log通过。没有新现场样本，没有SQL或服务操作；未修改任何公共/旧执行源。facts.json保存实际引用，sources.json给精确行范围及SHA。完成即停。
