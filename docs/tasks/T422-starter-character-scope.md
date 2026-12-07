# T422 — 新角色 383 奖励的最小兼容契约（离线建议）

2026-12-07；root 分派基线 `43e15510e7006aa73a0160d00567a5cb6a5563b4`，任务分支 `codex/t422-starter-character-scope`。本次只新增本文件；公共接口和实现由 root 决定。仅读 CURRENT/CONTRACTS 的相关边界、五个 starter_reward 模块、奖励 UI、T199/T213/T248/T254 既有结论；未打开任何真实 journal、var、凭据、数据库、服务或原始游戏资源，未运行奖励工具。以下为代码定位和待实现合同，不是新角色已领取、已保存或当前在线状态证明。

## 结论及先后顺序

先完成 root 的 T419 真实成长/正常重登，再将正常菜单→一次复合领取→130→057完整目的态→正常退出/重登作为下一个可玩交付单位。原 383 choice2 规则没有等级/GP/SP前置；网页的旧专用空前态限制不能当原版规则。新角色仍须当次完整证明背包、装备、宠物、技能、任务为空且称号0；GP/SP允许已自然取得，目标保持其确认时数值。不要为了过门禁清空12000GP/5SP、伪造初态或新建角色。

最小改动是**保持旧v1字节契约，增加独立角色基线和角色journal，并让会话/异步任务绑定该journal**。不能只删除旧identity检查或清除旧墓碑。既有 T248 request_id `b3162d4e-a9ee-4fa7-85f2-18b4a65e124f` 永不重领；真实 `var/starter-reward-journal.json` 原文件、墓碑、旧baseline/postcondition规范digest全部保留。本任务不授权任何现存journal写入。

## 根本事实与精确接线点

|源位置（本基线行号）|事实及影响|
|---|---|
|`starter_reward_snapshot.py:18–19,311–325`|PROFILE固定；`canonical_baseline`只接受slot1/1707120701/type0、130、空资产及GP/SP0。lv/free_points不在此快照，不能顺手增加lv1门禁。|
|`starter_reward_snapshot.py:328–338,365–418`|`_baseline`重建旧canonical；后态另外硬编码gold0/SP0。只放宽前态会把真实非零成长资产误报mismatch。|
|`starter_reward_journal.py:88–118,162–243`|每次加载/写入重算完整baseline、manifest与postcondition；顶层仅一个永久墓碑。不能静默迁移旧schema，也不能仅按UI过滤操作来隔离墓碑。|
|`starter_reward_journal.py:260–270,306–349,365–425`|加载prepared仅公开not_sent/restart_before_write；加载observing公开sealed/restart，原存储事实保持。may_have_sent必须先耐久写、再允许发送；内存epoch水位不等于跨实例仲裁。|
|`starter_reward_session.py:48–105,156–204`|当前初始化一个journal、epoch总水位只读该对象；操作公开虽按identity过滤，candidate/blocks_actions仍看全本。|
|`starter_reward_session.py:230–333,390–444`|operation未捕获journal；guard/finish/recover/expire/reset/compare多次重新取`self.starter_reward_journal`。切角时只换该指针会把旧任务导向新本。|
|`starter_reward_snapshot_adapter.py:196–236`|身份来自真实`client.character`，并有独立66/68/4A/46/43/BE及owner上下文；可复用。最后一行canonical入口须按owner选定的基线版本派发。|
|`web/starter-reward-ui.js:24,36–55`|说明硬编码旧角色；`sync`换epoch只清flight/unknown，未清旧state.revision，`apply`丢弃低revision。因此切到新本后即使epoch新也可能保留旧收据/不可用状态。|

T199 的 choice2 是25次调用，含负8423、12次正物品调用、六宠、称号、MoveZone及复活点；没有GP/SP增减调用或级别检查。T213归档可复用，不重新打开全部原件。T254已实际证明旧角色一次领取、完整重登及限定存档字段，六宠实际随机记录只能证明那次结果。当前配置 loader 仍仅为固定归档配置，`live_configuration_verified/actual_reward_verified=false`必须保留。

## 有限版本与角色隔离

1. `canonical_baseline(snapshot)`及其v1输出保持原义和原字节；新加一个明确名称的角色版本构造函数。新baseline用不同schema（建议`lrmm-starter-character-baseline-v1`），profile仍用现有奖励类型，identity_scope明确仍是本部署slot/name/type组合、无永久wire身份。`_baseline`按精确schema派发，不用“旧失败后试新”的宽松fallback。
2. 新journal用不同schema（建议`lrmm-starter-reward-character-journal-v1`），顶层增加精确`identity`，每个operation的baseline identity必须严格相同；加载时还须与可信owner选择的namespace描述相同。空journal也要有身份绑定，不能等首个operation才知道归属。现有v1 `_validate(value)`语义不变；新validator复用内部验证但明确调用新baseline规范。旧工具默认仍验证旧v1。
3. 路径由owner固定根目录和可信角色描述生成，HTTP只保留原candidate字段，不接受path、namespace、slot/name/type或schema作为授权输入。当前最小上线只登记本部署旧slot1→原路径（冻结只读），新slot2→新固定路径；slot0维持不开放。这样已做到当前已选角色独立journal，暂不做任意账户/角色发现注册服务。
4. 如root采用规范identity摘要作文件名，摘要只是路径键；必须同时验证文件内身份与owner描述，不能拿摘要当身份认证。namespace不包含epoch、entry_generation、客户端对象、地图/Zone或request_id，否则重登/跨服会产生新空本并绕过墓碑。相同slot/name/type若将来删角重建，保守复用原墓碑；本范围不支持删除或身份重用。
5. 旧角色永远指向旧冻结本，不能因为它也符合新schema或路径不存在而换到新空本。原文件缺失/损坏必须关闭旧领取能力并报告，禁止“缺失视为空”。迁移时本部署已有的旧墓碑为已知必需证据。新角色本只在root明确的一次离线初始化中创建；此后运行时要求文件存在，缺失不能重新初始化以绕过曾有墓碑。没有修改旧文件来适应新loader的步骤。

该固定两项registry可放在session模块，不必新增通用路由/注册框架。不同账号/部署的分区不由当前三字段证明；当前固定测试部署外必须明确拒绝，不能声称已经普适支持多账号。

## GP/SP与完整后态

新基线复用normalize的边界、严格JSON类型、完整current屏障、owner/pet枚举和130地图；保留pocket/equipment/pets/skills/quests空、nickname0。gold仍必须u32、SP仍必须完整u16，bool/None/越界均拒绝，不增加等级条件。基线保存原GP/SP并纳入digest，不能将它们置零规范化。

新版本postcondition的gold/SP目标取**已保存的before值**，不是当前world值或硬编码12000/5；skills仍空、称号1、空装备、原manifest物品数量与六宠资源/顺序、057及完整identity校验继续适用。旧v1走原目标/字段/顺序/digest；新分支对旧字节不得产生任何输出漂移。baseline identity与当前选角、after identity必须各自核对；不能只让一个“mismatch结果”解释异角写入。

GP/SP在预览后若变化，发送guard必须重算整个基线使旧确认失效；重新打开/确认新的真实前态即可，不代写余额。技能学习发生前完成本奖励闭环；此小补丁不支持非空技能或任务，也不拓展满背包/满宠等新复杂前态。

宠物随机级别/属性/名字/新raw记录、目的坐标不能照抄T248，不在浏览器补造。继续用当次真实67/完整入图取得记录；配置生成参数保留diagnostic语义。保持revive未知、存档未核，除非本次另有真实证据。T419后四属性/free_points的保存比较由其已有成长投影/工具完成，不为本任务扩张starter规范快照。

## 水位、旧实例与异步生命周期

必须有一个owner级总水位：启动在分配第一个epoch前，验证**所有已登记的角色journal**及只读旧本，取所有epoch_high_water与主机其他现有水位的最大值。不能只加载当前所选角色；否则换角或进程重启会重用另一角色旧epoch，使迟到HTTP/SSE意图重新变得“当前”。

针对当前固定两本，最小方式是不新增全局ledger：旧本只贡献只读下界；唯一新本在初始化即绑定新角色，在owner每次epoch推进时耐久推进其水位（无选角/选旧角/跨服/退出也推进），使新本同时保存本奖励子系统全局上界。未来若登记更多新本，则同步推进已登记可写本并以最大值恢复；任何推进失败停止奖励写/发，正常退出不能被中断。启动顺序、调用点由root在host中确认；本审查未越界读取host。若root已有适合的独立耐久总水位，可复用它，但不能以“全局epoch看起来更大”代替明确耐久来源。

`RLock`与对象内highwater不是旧进程/旧实例防护。部署必须先按root既有流程证明原自有gateway已经停止再启动新owner；同一进程每个namespace只构造一次并保留原对象（尤其faulted/uncertain_mark），不允许在切角、失败、清理任务时重新实例化来清除锁定。底层跨实例写冲突保证不在本次读取边界，不能宣称已经证明；若需同时多owner，这是新增范围，当前直接拒绝。旧二进制不能与新owner并存写旧文件。

operation和post-entry都捕获`journal object + canonical selected identity/namespace + 五坐标context`。finish可对自己捕获的本执行合法未发送/封口；guard/observe/恢复中止连接/后态写入则还须证明当前选中身份、journal及五坐标与捕获者一致。不要拿已换角的self指针读取旧request_id或清除新角色fault。

|生命周期|最低要求|
|---|---|
|登录未选角/选角取消|不凭slot默认绑定；无candidate、无新奖励发送；持久全局水位仍推进。|
|正式选角成功|从已接受的client.character解析登记项；先完成旧操作invalidate，再安装新绑定、清旧post-entry，更新水位。非法或未登记身份不创建文件。|
|HTTP排队与guard前取消|锁内取当前绑定，校验candidate/baseline；旧请求即使request_id巧合也不能读取新角色的历史记录。prepared未发送可记not_sent，不生墓碑。|
|HTTP waiter取消|继续保持已归owner任务的语义，不因HTTP取消重新提交。may_have_sent后永久禁止该角色重发。|
|旧send/expire/finish回调迟到|只使用捕获本；不发布冒充当前角色的状态、不abort新连接、不令新角色故障；guard必须返回false。|
|383跨服130→057|同一角色同一本；invalidate源后自然新66绑定destination_entry，不能因新epoch/Zone当新命名空间或误标reentry。|
|断线、正常退出、重登|保留墓碑/未决及捕获本；恢复只观察、绝不发包。新client的首次完整entry才可reentry，旧barriers不能重标epoch。|
|切回旧角色|显示其原只读收据与不可重领状态；不调用advance_epoch/record_postcondition/封口写旧文件，不重做已完成T248核验。|
|恢复只换过角色后再回原角色|reentry-client去重按namespace保存或随journal绑定正确复位，不能让另一个角色的client去重挡掉当前完整重登；已完成stage不得覆盖。|

成功reentry仅允许清本角色observation_unavailable，不能清storage fault/uncertain_mark。当前文件缺失、坏摘要或I/O失败也不能切去新路径当第一次领取。现有普通动作共同门禁保持服务器裁决；切角后的锁看当前本和仍拥有当前网络上下文的操作，不被无关旧角色墓碑永久锁死，也不把未决事实抹掉。

## UI与root接线范围

保留现有POST/envelope和SSE shape，不新增前端选namespace能力。UI文案改为“当前所选角色首次领取”等准确范围；`sync`检测不同epoch时在`apply`前清state及revision、draft/历史展示，保留同epoch断流未决语义。同一epoch的revision防退继续有效。owner保证切角一定变epoch，跨服虽然同本也可重新接受当次摘要。若root不能证明该保证，就需显式scope字段并按scope+epoch比较；不要只取消所有revision检查。

root实际实现文件边界：snapshot（新baseline/版本派发/目标）、journal（新schema/身份验证/旧只读模式）、session（有限registry/水位/操作捕获/生命周期）、snapshot_adapter（baseline入口）、UI（文案及epoch重置）、现有host的初始化/选角/epoch/entry钩子。`starter_reward_configuration.py`固定来源与manifest不用变；普通NPC策略和choice2独占POST不用变。只增加对应定向测试，不重启区域或配置研究。

本次唯一需root补看的依赖：host在选角安装前后/epoch递增及真实66的调用顺序、现有store是否支持旧只读展示且不改写原文件。无法从本次五模块认证这些host/store事实；这是实施接线检查，不需要重新审整个协议或区域。

## 必要验证与证据复用

- 旧兼容：以合成或已归档副本验证旧v1 baseline/postcondition规范输出及digest逐字不变、原validator仍接受原schema；缺字段/改digest仍拒绝。根本不在真实原路径执行写方法；root保存真实旧文件前后SHA/墓碑只读核对。
- 新前态：slot2当前身份、GP12000/SP5及其他合法非零边界接受；空资产限制、wrong identity、bool、负数、溢出、不完整屏障拒绝。后态保持before GP/SP通过，变化为明确mismatch，不能从after反推expected。
- 隔离/持久：A已有墓碑、B可首次prepare；B墓碑只锁B；任意请求参数不能换namespace；同request_id跨本不泄露或误返回；角色文件互换被拒绝；旧文件缺失不创建；重启prepared/not_sent/observing/uncertain沿原规则，不重发。
- 水位：旧本水位高于新本、非当前角色本最高、切角/取消/跨服/离线及重启都不回退；未持久化失败不能进入send；旧owner未停不启用新owner。测试不能通过重写真实旧水位准备条件。
- 异步：prepare后切角、mark后HTTP取消、旧超时晚到、set_phase同步替换连接、跨服新66及重登新client，确认既不串本也不abort替代连接；第一完整stage只写一次。faulted对象重绑定后仍faulted。
- UI：旧高revision→新角色低revision必须显示新摘要；同epoch低revision仍拒绝；旧stream/SSE/HTTP返回不能恢复旧draft、解锁新未决或重发。保留现有本地取消、共享锁、未知只同步的既有用例。
- 真实验收只做当次必要流程：T419完成后fresh正常选角色核完整非零前态，当前383菜单/预览取消→一次确认→真实完整057后态→正常退出/重登核保存。动作预算、一次自然handoff、失败只观察和原失败报告保留沿用T248/T251/T254证据与工具模式。原工具硬编码角色/零GP/SP/路径的部分需新小范围入口，不直接重跑T248旧角色main；不要为补截图再领奖。

本任务为文档审查，无实现变更，未运行回归或实际游戏操作。root以完整可玩闭环组织下一步，阶段报告不成为新增审批节点；完成相应里程碑后再按持久规则核查补丁等价/集成、停止写入与var证据归档，清理本任务worktree/临时分支。
