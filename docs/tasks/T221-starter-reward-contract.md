# T221 — NPC383 choice2 复合奖励意图、耐久记录与后置核验契约

2026-12-07；root 分派基线 `436243b`，本任务未执行 Git。仅交付本文件，不修改生产、公共 CONTRACTS、历史证据或配置。本文件是下一实现的具体设计，不是已经开放或实服领取的声明。

已读 README、CURRENT、CONTRACTS、T201、T206、T217、T218及root集成报告，定向检查 npc/dialog、Standalone 发送／切图／快照、角色选择／创建 journal、QuestSession、PetView 和 inventory history。任务输入的最新可靠事实优先于 CURRENT 中执行中的旧段落：新角色1707120701，uid1/slot1、130/(134,157)、gold0、全部资产为空、43完整且quests={}、nickname0；T216仅打开和关闭菜单，choice2从未执行。本任务未再调查或连接验证这些事实。

## 实现结论与首版边界

必须建立独立 `StarterRewardSession` 和必选耐久 `StarterRewardJournal`；不能把383加入普通 `transition` choice路径，不能复用 DialogSession 的 A7 超时作为奖励结果。一个明确领取意图至多调用一次 `npc_request(current_npc_id, 2)`；25个Lua子调用全部仍由服务器执行。网页不补发子奖励，不回滚权威状态，不以切图或称号包代替整单ACK。

首版 profile 固定为 `starter383-first-grant-v1`：仅当前专用新角色、原130地图、已收到的383菜单、完整空资产／空任务／称号0／gold0前态，做一次首次领取验收。固定初始坐标(134,157)是已知证据，不必做成新的游戏规则；动作仍使用当前权威范围证明。等级、外观若加入部署allowlist，只是该次专用样本限制，不能称为原Lua等级或外观要求。

**原脚本没有once flag，允许再次调用并可能重复发放。** 本profile的角色级“已可能发送”墓碑只是防误重发和首版专用验收政策，不是原规则。UI必须明确“当前仅开放专用角色首次领取；重复领取尚未接入”。将来合法重复领取必须是新profile或明确的新业务意图、独立request_id、新鲜前态与确认文案；保留此前记录，不能靠删journal、换epoch或换request_id重开本profile，也不能把用户以后独立提出的重复领取自动解释成旧请求重试。首版不能宣称完整复刻原重复领取行为。

首版菜单选择先在本地展示“奖励、称号、传送及复活点变化”的确认；取消本地选择零POST。确认后只调用专属API。奖励六宠是口袋variant1，需另外经NPC复活才可重新评价普通召唤条件；不能显示“已召唤”、自动复活、自动8D或跟随。复活费用、9F和后续召唤不属于本意图。

## 当前架构可复用点和必须补的接线

|代码／接口|可以复用|本轮实现必须补的区别|
|---|---|---|
|`gateway/npc.py:npc_request`|严格A6：npc索引0..63、choice u16；A7原文／唯一选项保留|383是资源号，绝不能编码为npc索引；专属服务固定choice2|
|`dialogs.py:DialogSession`|当前菜单npc/resource/revision及唯一choice2的选择依据；close仅本地|其requests仅entry内256条，A7仅received；选择后无A7是正常脚本形状。专属提交不得调用会创建A7 pending的普通 `flow.request(...,2)`|
|`standalone.py:npc_action`|ready、kind5/resource、已证明位置、16格范围、共享冲突检查|当前3秒A7超时／reconcile会错误中断正常奖励交接；383选择须专用分派，普通select始终拒绝绕过专属API|
|`request_lock`、`check_shop_idle`及反向门禁|同步校验、预留操作，已有技能／购买／召唤互斥|新增starter gate；移动、战斗、拾取、背包、技能、宠物、商店、其他NPC／传送入口都必须检查；不只保护新API本身|
|`client.py:Connection.send`／`GameClient.send_guarded`|取得发送锁后同步guard，在chain变更与writer.write前，无await；drain后trace|guard中调用一次性的journal写前标记，捕获五坐标和独立operation；trace发生在drain后，不能用发送计数0证明没write|
|`character_creation_journal.py`|固定路径、逐层O_NOFOLLOW、普通单链接文件、0600、flock NB、CAS、临时文件fsync→replace→目录fsync、失败锁存|创建schema/4096B/单条latest/epoch+selection排序不能直接复用。奖励需保存前态、分阶段证据、跨epoch墓碑和历史request映射；不得改写现有创建journal|
|`standalone.py:begin_transition`／新66／run_session／logout|旧context撤销、epoch换代、重建权威world、正常交接|这些路径清dialog_session、inventory_requests、world；奖励记录必须在Bridge级独立存在，先封存源entry观察再清world，不跨代清除墓碑|
|`inventory_history.py`|按name/slot展示prior_session的思路|仅内存且换角色清记录，不是持久防重；不能作为本奖励journal|
|`QuestSession`、`entry.map_entry`|42/43/57严格解析，66 nickname，五坐标+latch，43完整标记|在已经成功应用的当前包之后旁路观察；42/57不带业务ID，不能逆向标记25调用成功；一般ready不保证43完整|
|`PetView`／owner lifecycle／68|67完整origin120B、projection、68宠物/背包屏障|收真实随机记录，绝不构造预期120B；跨entry generation/hash不充当永久宠物身份|

公开02角色行和66都没有已验证的角色serial。`client.character`有slot/name/type，66有name/type但entity_id会变化；现有inventory history也只按slot/name。不能把给定SQL serial7716319698333339649伪装成实时wire校验。首版使用固定单账号部署的私有profile范围＋当前已选slot1/name1707120701/type0一致性，保存任务证据中的serial仅作外部核验参考。账号切换、删除重建／改名等超出本profile，不能自动沿用；实现若需多账号须另建立不会泄露认证字段的稳定身份绑定。HTTP不接受用户自报uid/serial作为权限证明，journal不写认证envelope、票据、密码或原登录包。

## 公共接口和纯模型

新增模块建议：`gateway/starter_reward.py`（纯规范化、比较、收据）、`starter_reward_journal.py`（本地耐久存储）、`starter_reward_session.py`（owner适配）。文件名可由root调整，职责和边界保持。纯模型不导入配置、网络、SSH或数据库，不运行Lua。

`GET /api/state` 顶层增加 `starter_reward`，不只挂在会被切图销毁的world：

```text
starter_reward = {
  available: bool, reason: stable_reason|null,
  candidate: null | {profile, epoch, npc_key, expected_resource:383,
                     revision, baseline_digest},
  operation: null | RewardReceipt,
  previous: null | RewardReceipt,
  storage_unavailable: bool
}
```

candidate仅在当前菜单和所有基线条件都成立时提供。`baseline_digest`是服务器对严格规范化前态及菜单归属计算的SHA256，用作陈旧选择检测；不是秘密、授权token或永久资产身份。HTTP提交时重建前态并逐值核验，不仅信任客户端摘要；排队取得Connection锁后再次核验。刷新／GET／SSE恢复不会发送A6。

`POST /api/npc/starter-reward` 严格仅接受：

```json
{
  "epoch": 12,
  "request_id": "browser-generated-unique-id",
  "profile": "starter383-first-grant-v1",
  "npc_key": "5:0",
  "expected_resource": 383,
  "revision": 3,
  "baseline_digest": "64 lowercase hex characters"
}
```

示例epoch/revision/npc索引只是形状示例，禁止硬编码。request_id沿现有安全字符1..80长度，所有整数严格拒绝bool/float，额外字段拒绝；不接受choice、任意奖励数量、随机宠物属性、文件路径或恢复模式。服务器固定choice2。普通 `/api/npc/select` 对383 choice2返回专属服务提示，不能仅改POLICY使其绕过。capabilities应另表达该专属服务及首版限制，不能继续用“免费传送”按钮文案。

API在任何预留前纯校验失败可返回 `status:not_submitted`；一旦预留，返回收据或带收据的错误，不把泛化HTTP失败解释成未发送。同ID＋完全相同原始请求（包括原epoch）从journal返回同一逻辑收据，哪怕当前epoch已变化；同ID不同内容拒绝。不能为了通过当前epoch校验把旧body改为新epoch并重发。此幂等查找只读，不把旧选择重新合法化。新ID且本profile已可能发送返回 `profile_already_attempted` 和旧收据摘要，绝不发A6。

推荐 `RewardReceipt`：

```text
{kind:'starter_reward', profile, request_id, operation_revision,
 original_epoch, character:{slot,name,type},
 delivery:{state:'prepared'|'may_have_sent'|'not_sent', reason},
 source:{state:'observing'|'sealed', reason, last_sequence},
  postcondition:{state:'unobserved'|'incomplete'|'match'|'mismatch',
                stage:null|'destination_entry'|'reentry', epoch, checks},
  expected_manifest:{state:'unverified'|'verified', evidence_ref:null|string},
 persistence:{state:'unverified'|'verified'|'mismatch', evidence_ref:null|string},
 prior_session:bool, blocks_actions:bool, prevents_profile_repeat:bool}
```

这些是独立轴；不提供模糊的 `confirmed:true`／`saved:true`。`may_have_sent`是不可逆事实边界，不是成功；源entry失效后source永久sealed，后续新快照只增补postcondition。独立save证据可以把persistence标为verified但不能凭此伪造原A6 ACK。公开收据不含完整原包；详细前态、67原记录和有限观察写本地journal，输出深拷贝。

SSE `starter_reward {state:上述顶层对象}` 使用当前外层epoch及单调operation_revision，历史收据保留original_epoch；页面先校验当前stream／外层epoch，再更新这一独立历史面板，不能拿original_epoch覆写world。HTTP迟到返回不得覆盖更高revision、SSE或新stream；新epoch不隐藏“先前结果待核对”且不恢复发送按钮。不同角色只显示匹配该角色的摘要，日志仍保留。

纯模块至少提供 `canonical_baseline(snapshot, identity)`、`compare_postcondition(baseline, snapshot, stage)` 和 `RewardOperation.observe_validated(event, context, sequence)`。adapter提供的snapshot必须已通过当前完整屏障，不允许纯模块根据dict存在推断完整。观察函数只接受经生产reducer成功处理后的白名单业务数据，保留来源epoch/generation/sequence；不自行更改资产。内部ctx含 `(epoch,client,world,zone,entry_generation)`；RX屏障在实际写前标记时捕获，不在打开菜单时捕获。

## 前态门禁与写前顺序

1. request_lock内先做持久ID查找，校验当前角色、profile、ready、活着、有效NPC实体kind5/resource383/map130、当次菜单匹配revision且唯一choice2。保留原位置证明和16格范围规则，motion_attack_tainted不得绕过。
2. 要求同entry的有效gold/quest/owner-pet context；完整66、合法68、pets_snapshot_complete、skills_snapshot_complete、quests_snapshot_complete，owner lifecycle无retired及一致的空active/pocket。背包pocket/equipment、技能列表、任务表确为空，skill_points0、gold0、nickname0。单纯 `{}`、ready或seen43不能代替有效完整标记。
3. 所有资产／移动／攻击／NPC／技能／商店／召唤请求均闲置，独立starter operation未在途。以完整权威数据生成不可变前态和digest；读取静态T216报告不能代替此时实时门禁。
4. journal成功写入 `prepared` 后在Bridge安装operation及冲突锁，关闭本地菜单但不创建DialogSession pending；记录NPC身份和菜单revision的不可变副本。request_lock只保护预留和状态转换，不跨网络等待；HTTP waiter的取消不应取消已拥有的内部提交任务（shield），最终关闭网关仍能取消owner任务。
5. 调用一次 `client.send_guarded(npc_request(npc,2), guard)`。guard在Connection锁内重新检查捕获ctx、NPC当前身份／位置、前态、活性及排他锁；接着同步持久化 `delivery=may_have_sent` 和write前RX水位。持久化成功才返回true。guard和write之间不得await，不把fsync放入后台队列。
6. mark前确定拒绝且journal仍prepared时可持久化 `not_sent`，释放动作锁，但原ID终态保留；用户重新打开菜单、取得新前态后可形成新ID。**mark已成功，或replace/dirfsync失败令磁盘结果不明时，一律不再发、不声称not_sent。** 即使实际尚未writer.write，也保守按可能已发处理。这牺牲极小窗口的自动重试，换取不会重复奖励。
7. write/drain返回不代表奖励成功。正常等待源增量和自然B0/B1/66；不沿普通A7三秒超时。建议本地响应观察预算15秒、交接预算30秒，明确是网页恢复预算、不是原游戏时间规则。超时只封存未知并恢复状态，不补发A6。

## 耐久journal、恢复与取消

固定owner路径 `RUNTIME/starter-reward-journal.json`，必须存在可用存储能力才开放新提交。路径不来自HTTP。采用创建journal已实现的安全原子写模式，但独立schema `lrmm-starter-reward-journal-v1`，含版本、单调revision、epoch高水位、部署profile范围、bounded operations列表、完整规范化request／baseline、源观察、目的／重登快照、外部持久化核验引用。

首版最多256个预留ID（包括not_sent），总文件建议1MiB上限；单操作最多256条业务观察、最多3份完整快照（前态、首次完整目的态、一次明确重登态），单43仍服从5598B解析上限。超限不轮转删除防重记录：停止新提交、源观察标overflow/incomplete，保留已持久化证据。不得仅存最新记录而遗忘旧ID／角色墓碑。相同记录CAS比较必须基于磁盘期望版，不能把落后的进程缓存当权威。

首次prepare及write前mark严格同步落盘；接受的有限观察、边界封存和完整快照亦同步持久化，再发布对应收据revision。持久化失败后真实world仍按服务器消息投影，不能回滚资产或终止已经发生的服务器副作用；journal锁存storage_unavailable并保留最早may_have_sent墓碑。后续普通权威收包／关闭连接继续，所有新业务动作保守暂停至恢复；不给失败消息附原认证字节。损坏／重复JSON键／错误类型／不支持schema／符号链接／锁忙／CAS冲突均不能当空记录。

启动只读取并校验journal：prepared且从未mark的记录只读展示为not_sent/restart_before_write，不能自动发送；may_have_sent一律展示为源观察已封存、结果待核，无自动open/choice2。先推进epoch至至少journal高水位，避免重启复用旧页面epoch；正常login再递增。请求防重同时依赖持久ID／profile tombstone，不能只靠水位。改变角色时不删记录。

|事件|必须行为|
|---|---|
|确认前取消|仅清UI草稿；不预留、不发送|
|prepared期间关闭／取消|若确定尚未mark，记录not_sent；owner guard最后仍须复核，不能竞态发送|
|mark后关闭窗口、HTTP断开、浏览器刷新|只隐藏／恢复显示；不撤销、不重新提交；owner继续观察或封存|
|发送异常、超时、CancelledError|mark后保持may_have_sent；取消异常按既有契约传播，封存本operation；终态后迟到异常不能抹掉证据|
|B0/B1或新66|先封存旧观察与ctx，允许自然交接完成；新世界只受新entry包更新；不从旧callback中断新zone|
|断线／正常logout|先记录边界；仍允许关闭和之后只读恢复登录。禁止把未决动作锁做成无法重登的死锁|
|重登已看到全部目标后态|独立postcondition.reentry=match；原source保持sealed／未知，delivery仍may_have_sent，绝无补发|
|只看到部分奖励／异常新资产|保留实际资产及逐项差异；不删除、不回滚、不用新ID“补齐”|

恢复不是新奖励事务。正常跨图与既有连接恢复可以继续；超时仅在捕获client/zone/ctx仍属当前owner时请求本连接重同步，绝不能abort已替换的新zone。提供单独 `POST /api/npc/starter-reward/reconcile`（严格 `{epoch,request_id}`）供显式恢复：若已有当前完整快照只比较，若处于旧源entry且未就绪则返回waiting，若需重入只调用已有安全关闭重连机制一次，不发游戏业务包。不把没有协议依据的“请求43”当恢复命令。

动作锁与profile墓碑分开：正常完整目的态match可解除动作锁但墓碑仍保留；若本次实服验收要求先正常退出核存档，则由验收工具继续保持不操作约束。incomplete／mismatch首版保守阻止新的资产动作，只开放state、reconcile、logout及恢复登录，待root核对；首版不提供清空journal、force-success或重新领取按钮。将来解除差异锁需独立明确审查结论，不代表补发许可。

## 25调用和逐项后置判据

以下是固定脚本顺序及可检查目标，**不是25条ACK列表**。调用丢弃返回值；运行错误可以中断，先前副作用不回滚。没有收到某增量不等于调用拒绝；当前完整快照才适合给出明确后态差异。

|序号|原调用（共同cnum省略）|首版比较|
|---|---|---|
|1–3|EndQuest(161)、(162)、(163)|前态完整{}则三条继续不存在，无42正常；不本地补状态2|
|4|AddItemCount(8423,-999)|前态0、后态0；零扣除本来不发85，不要求“扣除ACK”|
|5–7|AddItemCount(8326,1)、(8593,99)、(8115,10)|独立汇总实际新增数量；配置启用／栈容量未读，99/10是脚本请求目标，不能保证实际发全|
|8–13|AddHench(208,1)三次，再341、327、278各一次|目标六只新口袋记录，资源计数208×3/341×1/327×1/278×1，active仍空；每条variant1|
|14–22|AddItemCount各+1：5904、5905、5906、5907、5908、5908、5909、5909、5910|目标总量5904/5/6/7/10各1、5908/9各2；重复调用不能去重；不硬要求每件独占槽|
|23|SetNickname(1)|合法57仅观察称号赋值；新66和完整后态nickname1独立核验|
|24|MoveZone(57,254)|真实新66 map057；记录实际cell，不预测随机落点；B0/B1形态不硬编码|
|25|SetReviveZone(57)|无出站ACK；66无revive字段；仅协议观察始终unknown|

物品采用已解析完整pocket各resource的数量和明细比较，不要求12次正数调用对应12个槽／12个独立item。全空前态的“名义目标”包括8326×1、8593×99、8115×10及上表饰品目标，合计12次调用、10种resource；任何多余资源、装备变化、gold不再0、技能或点数变化都单独列差异，不能静默忽略。8593或8115数量低于目标时标 `requested_quantity_not_observed`，不捏造“服务器错误”或未审核配置结论。若未有完整后态只标incomplete，不凭缺包判mismatch。

宠物在源entry保留每个接受67的120B record_hex及SHA、storage/slot/resource、原始variant、sequence。全部成功时空口袋应首空依次slot0..5=208,208,208,341,327,278；部分生成失败时后续成功者仍占首空槽，不能将slot位置直接命名为固定第几次调用。先按实际资源／数量／合法地址比较，再记录顺序差异。三只208的个体对应不能由hash或槽位跨重登证明；不要求重登hash严格相同，也不将不同hash算成新的一只。

性别字节、当前等级、成长候选、统计、经验、HP/MP、时效等均读取实际120B或已有公开projection，不预测随机值、不引用一个示例宠物填六只、不强求三只208相同。hash只认证该次原记录；重登保留新原记录另做逐字段对照，变动字段列出未解释项。既有PetView未公开的原字节保留即可；若需要解等级／候选等必须采用T201已核偏移并明确命名边界，不能为此扩大未审核游戏语义。

通用未来任务比较：前态161/162/163为1时目标2；不存在继续不存在；2或其他非1保持原值；本profile只接受空表，因此暂不开放其他前态，但纯比较函数和合成测试应覆盖。未相关任务、未知ID/state全部保留并核差异，不将42过滤成仅三个ID。完整43必须来自对应新entry，而非旧43加42拼成“目的全量”。

T199已审核057/layer254候选矩形x88..94/y107..113（含端点），当前运行地图副本仍未独立证明。检查应记录 `map057` 与 `historical_layer254_bounds` 两项；矩形外报告差异，不把历史边界写成强行改坐标或选择固定落点的规则。层号254本身不在66可直接确认，不能把到达057说成已收到“layer254 ACK”。

整体postcondition.match只表示“已核expected_manifest的所有协议可见目标在本阶段完整后态一致”，必须同时披露复活点和存档未验证。当前奖励配置尚未核定，expected_manifest.state=unverified时，允许各子项记实际数量及 `nominal_target_observed`，整体仍incomplete并列 `manifest_unverified`，不能出现“完整领取／full complete”。尤其99/10只是Lua实参：不可堆叠会只发1，栈容量不足可能整次失败，不能直接把Lua实参预填为已确认产物。配置核验完成后冻结manifest及证据指纹，再开放整体match判据；不因结果与假设不符临时改manifest使测试通过。

单独57、A7、F3、42、B0/B1、新66、金币同值都不能置match。捕获到全部源增量但未得到目的完整屏障，仍不能标目的态match。25调用中的无包操作、潜在失败及返回值本来不可逐一确认，文档／UI不报“25/25成功”。如果先行进行有限领取，配置未核本身就是会保留动作锁的明确限制；建议首个实服提交前完成以下最小配置依赖，避免事后改判据。

最小后续配置调查只针对物品8423、8326、8593、8115、5904..5910以及宠物208/341/327/278的固定行，并首先核定实际s_item/s_hench schema与加载映射，不猜SQL列名或通过位置臆测schema：

|对象|已知内存语义／偏移证据|最小需落实到当前配置的字段|
|---|---|---|
|s_item对应记录|T201行步长0xb8；+0x31类型、+0x32 u16栈容量、+0x82时效类别；启用位语义已证但本报告不猜其列名|resource到行的身份／启用；是否可堆叠及每栈上限；0x3c特殊合并类型；是否时效物品。8423同样须核有效性，不能以持有0掩盖无效配置|
|s_hench对应记录|T201行步长0x98；+2封包resource、+0x7d候选表／+0x83数量、+0x1e/+0x20生成参数、+0x28随机0/1比较阈值|四行是否启用、实际生成resource是否一致、候选数量／列表是否有效及生成参数；随机字段只记录规则来源和有效范围，不预生成随机结果|

以上偏移用于验证加载映射，不是声称数据库具有这些列。若只为确定物品总量，优先落实enabled/stack capacity/resource映射；时效及宠物生成字段决定哪些比较必须保持unknown。当前部署来源与固定历史源必须区分；仅配置读取不能保证运行Lua VM或内存表未被重载。root另开T223补实际67 record35 level投影，本任务不要求另一套pet_view字段或重复实现；journal始终保存原120B作为证据。

## MoveZone之后SetReviveZone与持久化验收

源Lua确实按MoveZone→SetReviveZone排序。已核Q_SetReviveZone只把57写入内存字段，无保存调用或出站包；尚未闭合跨服交接取快照、后写字段、目的服装载和最终保存的先后。因此目的图成功并不能推导revive57；目的66也不能覆盖这一证据缺口。

持久化轴默认unverified。正常下线、三连接完整关闭、之后正常登录并看到相同奖励，是独立“重登后态一致”证据；不能自动扩展到未观测的revive字段或崩溃事务原子性。root后续可在另有权限的精确只读存档核验中检查同serial、hero map/位置/nickname/revive、物品逐项、六宠逐项及任务逐条，并把有限公开核验报告引用附入journal；本文件不设计或执行SQL。

`persistence.verified`仅在该报告明确覆盖本意图声明的全部持久化字段（包括revive57），角色身份及正常退出边界均匹配时使用；若仅检查表计数或部分字段，继续unverified并记录已验证字段。确认持久化差异则mismatch，原保存事实照录，不修改库、不试死亡复活、不领取第二份作验证。持久化核验入口不开放给普通浏览器自报，使用root受控工具导入有界非敏感摘要，或首版仅在验收报告标注，运行API一直unverified。

## 实现和验收清单

1. 纯模型／schema：严格输入类型、extra字段、baseline深拷贝、稳定digest；空任务静默、混合任务1/2/未知、重复5908/5909数量、六宠随机记录保持原值、部分成功／超目标／异常资产分类；缺屏障只incomplete。
2. 持久边界：prepared写失败零A6；mark写前失败零A6但磁盘不明保守封锁；mark成功后write/drain失败不重发；fsync/replace/dirfsync故障、重复JSON key、损坏、文件链接、锁忙、CAS冲突、大小上限全部fail closed。启动prepared不自动送，启动may_have_sent不自动重开菜单。
3. 发送并发：相同ID同请求并发只一次write；相同ID改内容拒绝；新ID不能绕过本profile墓碑；两进程竞争CAS只能一个成功mark。等待Connection锁时NPC更换、前态改变、epoch/client/zone/world/generation任一变化都零write；HTTP取消与关闭窗口不重复提交。
4. 实际dispatcher合成接线：成功85/67/42/57才被旁路观察，写前包／旧client／旧ctx／同序号不归因；自然B0/B1/66先封存后换代，迟到发送异常不能关新连接；42/57不污染目的world。目的68有而43缺失，即便一般ready也不得match。
5. 恢复：只有称号和切图、只有一部分物品、0–5宠、零A7、无42、未切图、目的不匹配、断线期间结果未知、重启后完整吻合；每条分支严格零自动A6／零子奖励补发。源未明与重登postcondition.match可以同时成立，不能回填ACK。
6. 离线浏览器：真实菜单→本地预览→取消零请求；确认唯一专属POST；刷新、双击、旧HTTP／SSE、换stream、跨epoch和重启恢复历史；显示“已观察后态／存档待核”和“口袋宠物需复活”，不显示已召唤或全部领取成功。普通select绕过及reconcile重复触发均须测试。
7. root另行实服验收：冻结实现及工具；重新读当前身份和完整前态；记录唯一choice2意图／写前journal；收有限白名单业务证据，目的完整43/67/68及称号/地图，正常退出、正常重登；必要时精确只读存档核revive。结果未知／部分奖励立即停止业务动作，保留证据，不重跑首次工具。本研究没有实服操作权，也没有执行本步骤。

实施顺序建议先完成pure+journal及故障测试，再接session和所有互斥入口，最后接UI／恢复展示；冻结前383仍open-only。不能以“已生成文档”或“离线合成通过”声称首次奖励可安全重复执行。

## 证据与未决项

本任务实际执行 `python3 -B tools/verify_starter_source_archive.py`，archive-only PASS：59窗口／10984B、24直接call、5分派、10语义锚、1975B Lua／25调用；重新认证外部原源数0，无游戏／Lua执行。固定 `tests/fixtures/starter-source-evidence.json` SHA256 为 `df34ed4dd2d18e7d55c7514d1e833b47c075b0936d9c00d8b686f840a130b7db`。另只读T199报告中已知目的矩形，没有扩展扫描原资源。

主要依据：T201固定奖励／部分失败／MoveZone后revive边界；T206 variant1复活前置；T217原42/43/57/66字段；T218及root集成证明当前纯状态接线；当前源码证明上述可复用点与清理边界。没有联网、console、SQL、Git、进程操作、读取凭据或重验已知角色前态。

实现可在以下未知仍存在时完成，但不得掩盖：实际各奖励配置及数量、六宠随机原记录、真实部分失败序列、实际交接形态、revive跨服保存时序、原Windows领取交互及完整重复领取支持。最关键首版限制是部署身份绑定缺少wire serial，以及协议没有复活点／整体事务ACK；前者通过专用profile约束，后者通过独立分项后态和外部存档核验处理，不凭推断补齐。
