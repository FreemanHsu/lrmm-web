# T1041 · NPC251 完成后 choice1 宿主与正常页面最小接线提案

2026-12-10，只读设计；主库检查时 HEAD `b77716db073b4258878235e9bdb0846fe82ae27a`。
本记录只写 `/private/tmp/t1041-handoff-host-proposal.md`，不改主库/隔离树代码，不读运行
journal 或凭据，不访问 HTTP/SSH/SQL/网络/实服，不操作服务或角色。主任务 T1039 不受影响。
T1040 纯模型提交 `37415516` 已审、尚未集成；本提案不是部署许可或真实验收。

## 1. 要交付的玩家行为与固定边界

在017当前可见神树251、fresh完整公开任务2 state2等宿主门均满足时，玩家点击
“向神树询问后续”只打开本地预览；确认才发送一次固定 A6 choice1。不能先普通open
取得菜单：该open本身可能累加隐藏switch10。取消预览零POST、零游戏包；没有choice0。
普通open/select策略及原任务2领取101/提交32保持；不开放任务3或NPC262。

只有本次独占写后、正确上下文和NPC、RX水位后的精确原A7，才记reply_observed。
其它合法同NPC回复仅显示文本，终态unexpected_reply，不暴露选项。不定义“服务器拒绝”
分支：隐藏61/1001/9不可从公开任务2推断，另一个合法菜单也不能证明隐藏写未发生。
所有收据恒为 hidden_count=null、hidden_write_verified=false、persistence_verified=false。

本批建议产品门：每个可信角色的此固定profile一旦may_have_sent，就不再提供新的重复询问
入口（换request_id也不能绕过）。这只是本批保守产品范围，**不是原服一次性规则**；原服
choice1可重复累加。未来若允许主动再次询问，须单独设计明确的新意图，不可清历史后重试。

## 2. 当前已核的具体接线位置

| 当前文件/函数 | 现有事实 | 最小接线建议 |
|---|---|---|
| gateway/quest_action_profile.py: menu_allowed | 251完成态普通open拒绝 | 完全保留，不用新增例外绕开普通open |
| gateway/quest_action_session.py: QuestActionSession | 固定accept/submit，依赖当前菜单；内存请求去重，非耐久 | 继续原用途；新QuestHandoffSession继承它，只增加专用动作和生命周期/共享门链 |
| gateway/quest_action_session.py: _quest_action_entity/_quest_action_snapshot | NPC对象/坐标、16格reported_near、完整资产/quest、上下文核验 | 可复用基础检查，但专用候选不能调用要求旧菜单的_candidate；必须另核资源严格251和公开2严格int2 |
| gateway/skill_allocation_session.py: _skill_allocation_ready | 当前完整66/68/宠/技能、gold_context、owner_pets一致性 | 可复用完整资产就绪检查；仍需额外角色存活与任务43完整门 |
| gateway/dialogs.py: DialogSession.request/close/receive/expire | 唯一pending；choice1允许revision=None；close只把pending.closed=True；receive本身没有RX/write/代次门 | 用作唯一A7预约，不将其received当业务结果；专用A7先行路由，禁止写前旧包被receive消费 |
| gateway/standalone.py: StandaloneBridge基类与__init__ | 现MRO含QuestActionSession；epoch从奖励registry高水位起步 | 以QuestHandoffSession替代该基类槽；新journal初始化、全体耐久高水位取max，并统一推进 |
| gateway/standalone.py: state/api_post | 现quest_action snapshot与/api/quests/action | 独立quest_handoff状态及POST /api/quests/tree-handoff，不扩action枚举 |
| gateway/standalone.py: publish_dialog、A7分支、包末observe_skill_learning/check_* | 普通A7先receive并发布含options的dialog，包末做任务连续性 | 专用pending时先交handoff路由；普通A7路径保持；全包末增加handoff连续性检查和候选发布 |
| gateway/standalone.py: set_phase、logout/reconnect流程、begin_transition、完整66后reset、invalidate_npc | 多个入口撤销上下文；旧包回调由捕获owner过滤 | 在替换world/client/zone/entry前封旧源；66绑定新角色journal，只显示旧收据，不补证 |
| gateway/client.py: GameClient.send_guarded → Connection.send | 真正Connection.lock内同步guard，随后frame/write，无await直到drain | 复用；不新增线上协议或client发送方法 |
| gateway/durable_json_store.py: AtomicJSONStore | strict JSON、字节CAS、非跟随路径、0600、file fsync→replace→dir fsync、故障锁存 | 直接复用的耐久底层 |
| gateway/starter_reward_journal.py / starter_reward_registry.py | prepare/may-have-sent、loaded记录不续发、角色namespace、epoch高水位、tombstone | 复用设计，不直接复用固定奖励schema/实例/目录或private helper |
| web/quest-action-ui.js: QuestActionUI、questText、busy、sync/event/clear | 任务2完成显示后续待接入；旧结果validator只认accept/submit | 同任务面板增加独立handoff controller/状态；旧validator不加入伪confirmed |
| web/npc-ui.js: open/paint/treeStage | 完成态对话禁用；当前显示后续未接入 | 保留禁用；增加独立本地预览按钮或指向任务面板，不能让open重定向发送 |
| web/world-player.js: snapshot同步、event分发、disconnectOnline、实例化/actionUIs | UI统一绑定epoch/stream并先投影world；共享busy多处已引用questActionUI | 将handoff控制器纳入已有任务UI组合，复用这些调用与busy传播 |
| web/live-connection.js: 两处事件白名单 | quest_action当前按epoch过滤/ready分发 | 加quest_handoff并严格当前epoch/stream；history封在当前外层事件中 |
| web/index.html: quest-panel、脚本清单 | 已有正常任务面板和preview/confirm/cancel | 增加少量handoff节点与新controller脚本，遵循正常构建交付流程，不手写缓存 |

## 3. 建议公共接口（可直接作为下一批合同起点）

新增 `POST /api/quests/tree-handoff`，精确字段：

```json
{
  "epoch": 123,
  "request_id": "本次显式确认的UUID",
  "npc_key": "5:3",
  "expected_resource": 251,
  "revision": 7,
  "baseline_digest": "64位小写sha256"
}
```

数值严格int非bool、安全整数范围；resource必须251；npc_key对应0..63。revision是新handoff
候选修订，**不是普通菜单revision**。baseline_digest由宿主完整规范前像计算；客户端仅回传，
不能传choice、隐藏switch/count、奖励、角色身份、文件路径、map或可变profile。
epoch与NPC实体代次、地图都由宿主当前可信状态绑定。digest不是授权秘密，只是前像精确绑定。

状态/SSE统一 `quest_handoff={profile, available, reason, candidates, operations, storage_fault,
blocks_actions, prevents_repeat, revision}`。profile固定例如`npc251-tree-handoff-v1`。
`candidates`为0..63当前可见匹配实体的有界数组；每项就是上面去掉request_id的精确字段。
不假设同resource只会有一个实体，也不从原静态坐标造候选。页面显式选择NPC对应那一项。
`available`仅表示当前至少一项可预览；没有完整真实状态时candidates=[]。

`operations`仅当前可信角色的有界历史；每项包含T1040 public全部字段，并补
original_epoch、entry_generation、npc_key、candidate_revision、baseline_digest、
operation_revision、journal_revision、delivery、reason、prior_session、storage_fault。
不公开原账号身份、角色存档ID、原98、完整私有baseline或文件路径。
delivery可为prepared/not_sent/may_have_sent；其与纯status分开：prepared/pending不证明已发，
may_have_sent+unconfirmed不允许表述成“未发送”。hidden三字段永远保留。
HTTP返回相同投影收据，不让HTTP200自身成为结果；SSE终态优先于晚HTTP/晚异常。

同角色同request_id先查耐久原envelope：严格同义返回旧收据且零A6，异义拒绝。应在当前
候选/epoch门之前查旧收据，否则刷新后的同ID读取会被误当重新确认；读取时仍须可信角色绑定。
新epoch不能改写原envelope后复用同ID。历史不淘汰、不“重置”以恢复发送许可。

## 4. 宿主内部冻结、实际write和互斥

建议新增 `gateway/quest_handoff_session.py`，`QuestHandoffSession(QuestActionSession)`，
提供init/reset/invalidate、`quest_handoff_view`、`quest_handoff_action`、
`check_quest_handoff_idle`、专用A7路由、全包连续性检查。继承仅用于现有生命周期/门禁链；
不改旧quest_action的结果枚举、菜单资格和纯模型。

候选与请求受同一 `request_lock` 保护，冻结：

- 当前epoch/client/world/zone/entry_generation、owner_pet_context、完整66后可信slot/name/type。
- map严格017；实际kind5资源251/id0..63对象身份、key、cell及本entry对象代次。
  同key移除再出现不能复用旧候选；内存必须比对象identity，候选revision必须递增，不只比cell。
- fresh完整43、quest2严格int2；不以历史完成或state==True/浮点代替。
  公开任务1如仍保留既有任务链门，须明确仅是网页范围，不把它推作Lua隐藏前件。
- 完整玩家/金币/背包/装备/技能/SP/口袋与出战宠资产、quest表；完整前像保留于本地journal。
  角色活着、权威位置有效、无战斗污染、静止且原16格/碰撞门满足。
- 无移动/战斗/资产/NPC/商店/学习/旧任务等pending/uncertain；shop/其他经济门也不能反向穿过。

可复用 `_quest_action_entity` 作基础，但它不是strict251专属门；专用调用者必须先核251。
`_quest_action_snapshot` 可借完整资产取像，不可直接拿旧 `_quest_action_candidate`：后者
必须先有菜单并调用menu_allowed，完成态本来就不应通过。连续性先沿当前任务保守完整比较；
自然回复若造成前像差异应拒绝写前或封写后未决，不可把它算作交接消费。若后续希望放行
已知自然vital变化，应另明确复用已审稳定owner投影并测试，不能在本批猜“无害字段”。

共享锁建议接在新类 `check_shop_purchase_idle`：先super检查旧任务，再检查handoff。
这是目前ShopSession.check_shop_idle及多个显式调用底层ShopSession的通路都会经过的位置，
比只加Standalone.check_shop_idle末尾更可靠。核实并覆盖正常NPC、移动/攻击、物品、技能、
召唤/复活/合成、奖励和storage/revival等直接super旁路。自己的write守卫使用专用
`_quest_handoff_other_idle(operation)`，只跳过自身已预约的handoff/同ID对话pending；
仍检查旧quest_action、其它资产、shop、技能和NPC uncertain，不能临时清pending来过门。
现 `_learning_other_idle(operation)` 有同ID flow.pending豁免，可按精确context形状复用。

请求流程建议：

1. 查耐久同ID；验证候选、fresh全前像、独占和journal容量。预构造固定5B请求与纯模型。
2. 耐久prepare完整原envelope/可信前像；失败即不发送。若随后内存预约失败，封not_sent，
   不把这个prepared记录留成可重启续发的队列。
3. 直接 `flow.request(request_id,npc,251,choice=1,revision=None)` 占唯一pending。
   宿主专用资格已核，这不更改普通open策略。再 `flow.close()` 将pending.closed=True；
   保留pending锁并冻结此时flow revision，保证任何回复都不产生普通可选择菜单。
4. 在首次await前记录operation、owner task与全上下文；沿StarterRewardSession模式
   `self.task(...)` + `asyncio.shield`，HTTP等待者取消不取消已经拥有的发送任务。
5. 唯一 `client.send_guarded(payload, guard)`；实际Connection写锁内guard再核全部身份、
   前像、角色/实体代次、位置、其它门、同一closed pending与prepared记录。
6. guard内确定fresh skill_rx_seq并先验证纯marker可接受，执行耐久mark_may_have_sent，
   再同步调用T1040.mark_write_started(sequence=rx)且必须首次True，随后返回True。
   fsync后不得await、publish或调用用户回调；纯marker若意外失败也不发送、不撤tombstone，
   保守may_have_sent+unconfirmed。成功marker也不是发完/存档确认。
7. drain异常/取消/超时只封未知；write前明确guard拒绝且journal从未标记时可not_sent。
   持久mark可能失败在replace/fsync之后时绝不把旧缓存prepared称为未发送：journal故障锁存，
   公开保守may_have_sent，禁止通过重新new store重试。旧回调不得abort新连接。

## 5. A7唯一归属与菜单隔离

当前Standalone A7分支在包末连续性检查之前无条件调用DialogSession.receive；这不适合
直接塞新意图。建议增加专用分支优先级，不给A7新增虚构request ID：

- 专用handoff预约存在时，该A7由handoff路由独占处理，普通receive不能先运行。
  先核捕获client/zone/world/epoch/entry/flow/owner context与同一NPC对象、resource、cell，
  再核同ID flow.pending/closed/revision、may_have_sent和seq>实际write floor。
- 写前/旧序A7只忽略，不调用receive、不移除pending、不打开菜单；错NPC不提供证据，
  保留等待。畸形/GB无效由专用路由捕获并封unconfirmed，不能只记parse错误继续追认。
- 对有资格的同NPCA7，先核完整已投影资产/quest连续性，再调用T1040.observe。
  该包自身不改资产；其它资产包须在正常权威归约后立刻做同一连续性检查。
- 将原始A7 hex/接收seq作为私有有限日志证据持久化；公开只用texts。
  结果耐久成功后，再用closed pending调用flow.receive消费预约（不会建立dialog）；
  publish_dialog只输出closed/null，无选项。即使generic NPC提示“已关闭”，handoff自身
  面板仍明确reply_observed/unexpected_reply，不能让“closed”被误称撤销。
- 收据持久写失败：保留本次观察诊断，锁存storage_fault，不释放为可再试；纯终态不得改成
  未发。是否展示该未耐久观察需显式标本次内存观察，避免伪称重启后必有记录。
- 非预期合法菜单也终态并消费预约，只保留文字。不自动发choice2/32/12/13。
  未决则expire同ID使flow.uncertain，按现机制恢复自己捕获的zone；直到新entry前不能让
  新普通对话接住晚A7。封终态后重复A7不改旧收据；禁止用不同rid再次询问也减少同NPC迟包歧义。

完成回复后不需要42/85，不等待虚构quest3；43/66/68、硬刷新和重登永远不补旧A7。
在所有非online/换图/退出/同NPC移除或换资源入口，在旧对象失效前封旧源。
新完整entry只解除活连接不确定隔离，不改变hidden三字段或历史观察。

## 6. 耐久设计：哪些能复用，哪些必须新建

可直接复用 `AtomicJSONStore`。现 `StarterRewardJournal` 不是通用操作journal：schema/profile、
manifest、383固定字段、source事件、destination/reentry后态验证都绑定奖励；Registry还含
固定legacy迁移、child epoch一致性和只读旧奖励。**不可把251记录塞入奖励实例/目录，亦不可
将visible_targets_match当成此隐藏交接的解锁证明。** 角色创建journal也不是本操作收据模型。

建议新增 `quest_handoff_journal.py`，固定新目录/新schema。最小可选实现为单个有界aggregate
store，内部按可信slot/name/type规范摘要隔离角色，减少双文件注册事务；目录创建/已存在却
缺journal的判定沿StarterRewardRegistry的严谨生命周期，而不是仅因文件缺失就初始化空表。
另一可行选择是独立registry+child；应复用模式但不复制legacy奖励业务。两者择一，勿同时做。

新schema至少保留：

- schema/profile/revision/epoch_high_water及固定部署/账号命名空间约束；不接HTTP路径。
- 每个角色可信identity和保守tombstone（same tuple删除重建也继承），有界不淘汰历史。
- 原request envelope、原epoch/entry_generation、NPC id/resource/map/cell、候选revision，
  规范完整baseline与digest、准备revision。
- delivery prepared/not_sent/may_have_sent、write RX、理由；一旦标记不可降回not_sent。
- 纯receipt、bounded原A7/seq、source是否sealed、终态理由；hidden三字段固定未知。
- `prevents_repeat`由durable tombstone推导；`blocks_actions`由当前源未决/未恢复隔离推导，
  两者分开，不能照搬奖励“后态匹配才解锁”的语义。

只从完整66后的可信selected character绑定namespace；account/deployment隔离必须由宿主
运行目录约束保证，不能仅凭slot/name/type跨账号共用。当前源码奖励registry同样声称仅服务
one deployment/account；本次未读配置验证此运行约束，实施时不能假设切账号仍可共用目录。
不输出账号凭据，不接受浏览器自报identity。

重启规则：loaded prepared → 只读not_sent/restart_before_write，绝不恢复发送；同ID仍不可续发。
loaded may_have_sent → 保留tombstone，pending源封为unconfirmed/prior_session，不接受新连接A7。
已持久reply_observed/unexpected_reply保留原终态；重登完整公开任务表不升级隐藏保存。
新角色可以独立建立候选，旧角色历史不能混显示。记录损坏/缺文件/目录替换/CAS冲突/写失败
均拒绝新handoff，不能重建空表；涉及刚发生可能发送的当前连接应先封源并恢复。

初始化bridge epoch取现有奖励与新handoff高水位max；每个现有advance_starter_reward_epoch
调用点统一推进两者，任何一方失败保持相关能力不可用，不中途抛坏公共生命周期。
容量/size上限与无淘汰规则应在实现合同固定；prepare应预留最坏A7收据空间，防止发送后仅因
预见的容量不足丢失观察。底层磁盘故障仍按保守未知处理。

一般业务解锁：本entry pending/unknown阻挡共享动作，恢复到fresh完整entry后可以解除这一
连接隔离；隐藏结果仍未知，prevents_repeat仍真。journal完全不可读时至少禁本功能；若有
当前未封源则继续共享隔离。不要因“永远无法证明hidden保存”永久锁死玩家所有游戏操作。

## 7. 正常页面的最小实现

建议新 `web/quest-handoff-ui.js` 实现独立controller，作为现QuestActionUI的组合子控制器。
在 `quest-panel` 内加入候选NPC选择/“向神树询问后续”按钮、preview/details/confirm/cancel/status。
普通NPC面板只可增加“询问后续（预览）”捷径并传当前selected key；不得调用普通open/select。
无需新工具栏或先跑HTTP preview。没有候选时显示服务端reason，不本地从任务2造发送许可。

预览文案应说清玩家后果而不泄露实现细节：
“将向神树询问后续，会更新隐藏任务进度。重复询问可能再次更新；公开任务列表无法核验保存。
确认后提交一次，发送后不能撤销。”按钮“确认询问”；取消仅清draft。
reply_observed显示：“已收到神树的后续指引；隐藏进度的保存结果无法由公开任务列表核验。”
并用textContent展示原正文。unexpected_reply：“收到其它回复，本入口未继续选择。”仅原文本。
unconfirmed：“本次询问可能已发送，结果未确认；不会自动重发。”不提供重试按钮。

组合接线可减少当前分散busy调用改动：

- QuestActionUI保持旧localBusy独立值，busy返回旧localBusy || handoff.busy；原sync/event/clear
  转发给子控制器。子controller.busy仅反映自己的本地preview/flight和当前blocks_actions，
  不读取共享gate，避免递归；prevents_repeat历史不等于全局busy。
- handoff.gate检查旧localBusy及现worldPreview.questActionGate（该函数当前不反查自身busy），
  再检查自己的状态；旧preview在handoff busy时禁用。避免用已聚合busy卡住自己confirm。
- 现world-player中的任务UI同步、event分发、清理、actionUIs联动可随组合自然覆盖；无需把
  新busy手工塞进每个技能UI，但须验证已有所有引用都看到聚合结果，以及NPC捷径不绕过。
- live-connection两处事件白名单新增quest_handoff；如果需要phase非ready时的历史显示，
  明确按同epoch/stream分发模式，不能绕过代次校验。snapshot同角色完整state可显示历史。
- 完整envelope冻结于draft；候选revision/digest/NPC对象/cell/角色/epoch/stream一变撤预览。
  confirm首次产生UUID并只POST一次；不在sync/event/paint、页面恢复或promise.catch重建UUID。
- HTTP未知只GET刷新收据/显示同步，不能重新POST。服务端明确输入拒绝只表示该新请求未受理，
  不适用于已有may_have_sent记录；有收据以delivery为准。晚HTTP不得覆盖先到SSE终态。
- 发后收起面板只隐藏；不可叫“取消成功”。硬刷新初始零POST，加载耐久历史不重放A6。

## 8. 下一批应验证的有限集合（本次未执行）

1. 专属journal：prepare/mark/fsync故障、CAS、截断/重复键、已存在缺文件、重启prepared与marked、
   同rid同义/异义、换rid+tombstone、角色隔离、容量预留、epoch回退、终态存储与深拷贝。
2. host离线：旧普通251open仍拒绝；完整43与strict2门；NPC remove/reuse、write锁排队前像变化、
   所有共享门与自身豁免、实际guard只调用一次、HTTP取消不取消owner task。
3. A7：写前旧包不消费flow.pending；错NPC/旧RX/错entry；精确89B、其它菜单、多item/坏编码；
   普通dialog始终null且不发布选项；记录持久失败、晚异常/晚包、全资产漂移先封源。
4. 生命周期：非online前封源、真正new66后的旧history只读、重启/切角色/硬刷新零A6、普通业务
   可在fresh恢复后继续但handoff永不自动重试。旧回调不得关闭或污染新连接。
5. 正常隔离浏览器：任务面板预览/取消零POST、一次确认唯一POST、busy双向、候选变更撤预览、
   SSE/HTTP逆序、其它菜单文本不可点击、未知不显示未发送、硬刷新只GET且保存未知字段保持。

真实一次询问与任何另行存档观察仍由root在T1039完成后的独占fresh条件下安排；本提案没有
取得或推定当前隐藏前态、脚本部署一致性或保存成功。即使未来观察存档字段，也必须另区分
当前值、即时前像与本次增量归属，不能从A7和公开43倒推出保存确认。
