# T241 — 首次奖励 owner session（尚未接线）

2026-12-07；root 分派基线 d5b87fa。本任务仅新增 `gateway/starter_reward_session.py`、`tests/unit/test_starter_reward_session.py` 和本文，不执行 Git、不修改 Standalone/UI/公共契约。已核 README/CURRENT/CONTRACTS、T221/T233/T236/T237/T238/T239、NPC/dialog、Connection 发送锁、现有召唤与恢复服务 session。

真实 choice2 从未执行；专用角色最后已知仍130空资产。现网关 c4aaff5 没有被操作。这里的匹配、物品和宠物都是合成离线证据；没有实服、9F、精确费用、SQL、持久存档、配置/凭据读取、网络、进程或现有 var/缓存修改。

## 对外接线接口

|接口|owner 调用位置与含义|
|---|---|
|`init_starter_reward_session(path)`|Bridge 初始化，path 必须来自程序固定 `RUNTIME / 'starter-reward-journal.json'`，绝不接受 HTTP 路径。只构造 T236 journal、读取 T237 固定归档配置，不发送。损坏存储失败关闭业务入口；配置失败仅禁新奖励。|
|`starter_reward_epoch_high_water`|启动至少将 owner epoch 提升到此值，正常 login 再递增；本 mixin 不替 owner 分配 epoch。|
|`advance_starter_reward_epoch()`|owner 分配新 epoch 后同步耐久推进；失败返回 False 并锁存有限 diagnostic，不中断已发生的切图、普通 reducer 或正常退出，不重建/重试故障 journal。|
|`starter_reward_summary()`|供顶层 state/SSE 使用；无发送、无写入。|
|`check_starter_reward_idle()`|接入所有资产、移动、攻击、拾取、背包、技能、召唤、商店、其他NPC/传送共同门禁；**不要**接到只读 state、正常 logout/login/重连。|
|`await starter_reward_action(obj)`|唯一 async HTTP 动作入口。仅接受约定的七字段，固定 choice2。取消 HTTP waiter 不取消独立 owner task。|
|`invalidate_starter_reward(reason)`|**在**清空/替换旧 world/client/zone、snapshot、quest、owner context 前调用。reason 仅 entry_changed/disconnected/logout/cancelled；源同步封存，prepared 则证明未发，不追加业务包。|
|`reset_starter_reward_entry()`|每次真实66成功安装 world、owner/quest、T238 reset 后调用，绑定可证明的后态 stage。不是收到 ready 就补建。|
|`observe_starter_reward_packet(body)`|仅成功 reducer 后、任意 await 前调用，只接受当前源85/67/42/57。过滤旧 client callback 仍是 dispatcher 责任；67须经过实际 owner reducer。|
|`compare_starter_reward_entry()`|真实66 reset 后，每次成功 T238 屏障观察之后、任意 await 前调用；不完整返回 comparison 且不写盘，首次完整 stage 同步落盘。|

源生命周期应先 `invalidate_starter_reward(...)`，再撤销 T238/Quest/Owner 上下文，最后变更 phase、epoch 或 world。B0/B1/new66 的正常交接用 entry_changed；logout 用 logout，非online故障阶段用 disconnected。先封存源再接目的态，不能颠倒。后态比较应在 T238 本包成功观察之后执行，尤其43可以晚于普通 ready。

summary 已和 root/T242 冻结：

```text
{profile, available:bool, reason:stable_code|null,
 candidate:null|{epoch,profile,npc_key,expected_resource:383,revision,baseline_digest},
 operations:[journal receipts], storage_fault:bool, revision:journal_revision}
```

candidate 不含 request_id，由浏览器明确确认时生成。operations 仅展示与实际 `client.character` slot/name/type 严格一致的记录；无 selected character 不展示其他角色。SSE `starter_reward` 带上述 state，外层 epoch 由既有 emit 提供；receipt.intent/original_epoch 保留原值，不得拿旧 original_epoch 覆写当前 world。reason 有限为 storage_unavailable/configuration_unavailable/observation_unavailable/postcondition_unavailable/profile_already_attempted/candidate_unavailable；不输出原始异常或数据。

root 仍需接专属路由、普通 choice2 拦截、全反向互斥、生命周期顺序、成功包路由、主循环高水位和 UI。此模块本身不会开放当前运行服务，也不改变普通 DialogSession 策略。

## 唯一发送与取消

HTTP 严格接受 epoch/request_id/profile/npc_key/expected_resource/revision/baseline_digest，额外字段、bool/float 整数别名、非规范NPC键和非小写64位digest均拒绝。同ID先对 journal 公开原 intent 做严格 JSON 比较，当前epoch/菜单/phase门禁在后；相同意图只读返回，不写盘、不排第二任务、不重发。不同内容拒绝。永久墓碑跨新ID与epoch生效。

候选必须是当前完整空 baseline、已选专用身份、map130、活着、ready/loaded/online、当前 kind5/resource383 对象、已证明16格位置、无 motion_attack_tainted、当前菜单唯一整数 choice2，以及所有共享动作空闲。ready/seen/空容器不能替代实际43/68/技能/owner完整证明。低于 journal 高水位的当前epoch不提供候选。

request_lock 内同步 prepare 成功后安装 operation，捕获五坐标、原NPC对象/cell、完整 baseline、原菜单副本与 DialogSession 对象。仅本地 close，保留关闭后的 revision；没有普通 `DialogSession.request(...,2)` 或 A7 pending。随后创建 owner task 并释放 request_lock，HTTP await shield。旧ID查询即使 owner 尚在 send lock 排队，也只返回 prepared 收据。

唯一任务调用捕获 client 的 `send_guarded(npc_request(original_npc_id, 2), guard)` 一次。guard 重验完整五坐标、operation归属、生命、所有其他动作锁、NPC对象/cell、closed flow/revision、完整baseline逐值一致和当前RX序号。同步 `mark_may_have_sent` 成功后立即 return True，无 await/发布/新验证；Connection 负责同一发送锁内随后 framing/write。

自身 guard 的共享锁直接调用 ShopSession（含 purchase gate）、skill、summon、revive 及 movement/inventory/pickup/dialog/combat检查，不回调 root 的 `check_shop_idle`，避免自己 prepared 锁造成递归或自拒绝。独立私有命名空间 `_starter_reward_*` 不覆盖 T238 的 `_starter_current()`。

HTTP 取消前后均不撤销 owner；owner shutdown 可以取消任务。mark前明确取消/guard拒绝记录 not_sent；mark后异常/取消/未实际write都保持 may_have_sent。prepared ID不可复用；若确实 not_sent，用户重新打开菜单的新明确ID可以预留。无自动重试、补奖励或普通A7超时。

发送预算3秒，源观察预算30秒均为本地恢复预算。超时只封存并请求既有重同步；源已经切代/封存不重发也不恢复旧回调。恢复调用 set_phase 前验证完整五坐标，之后允许 phase 本身正常增加 entry_generation，但仍须同 epoch/client/world/zone、同operation、无新post才 abort 捕获zone；set_phase 期间替换任何所有权对象都不得 abort。

## 源观察、故障和后态

85重新解析并核当前 pocket；67使用真实 PetView 原120B及 raw_hash，核实际 lifecycle last_sequence/owner context/当前原始投影；42/57核 QuestSession 当前上下文及成功reducer序号/投影。只有当前五坐标、source observing 且 sequence 大于 write floor 和已记水位才落盘。其余opcode、重复序号、跨代、封存后的包均零追加。原67不从派生view重序列化。

观察器失败只锁奖励相关业务，已经成功应用的 world 保留，后续普通 reducer 与退出继续。journal故障永不在实例内清除、重建或重试。局部 observation_unavailable 可继续自然交接和独立完整后态比较；只有明确新client/loaded重登的首次完整 reentry=visible_targets_match **已同步耐久记录后**，才清除该局部锁。destination匹配、同client切图、incomplete、mismatch均不清；configuration/init/postcondition/storage错误亦不清。源仍sealed且其有限观察不补全，delivery与墓碑不变，不伪造ACK。

真实66后的 stage 绑定规则：

- 仍是捕获source client，源已因 entry_changed 封存，epoch严格增大，且尚未绑定目的entry：destination_entry。
- 新client，或journal重启加载的历史操作：reentry；同一新client只允许其首次entry作为该次重登入图，普通后续切图不能冒称reentry。
- 无上述证明则不比较。同client的第二次切图即使第一目的entry不完整，也不会被误称重登。

比较仅用 T238 当前完整快照。不完整43/68/skills/owner等不写stage；首次完整match或mismatch由T236永久保留，不被后来包覆盖。reentry与destination独立；完整匹配可依 journal 解除普通动作锁，但永远不能解除profile墓碑。persistence始终unverified，revive始终unknown。

## 离线验证

测试仅使用 TemporaryDirectory 的真实 AtomicJSONStore、T238 + OwnerPetSession + QuestSession 同一host组合、实际66/68/67/85/43/42/57/4A/46/BE codecs，网络仅限内存 send_guarded fake。完整奖励目的态是合成配置向量，不是随机宠物实样。

首轮15项组合测试立即暴露私有 `_starter_current` 与T238同名签名冲突，已全部改为独立 `_starter_reward_*` 命名；其后发现测试把T233实际 `mismatch` 拼成另一名称，修正测试期望，未放宽产品判据。root同步初审另指出 phase 正常递增generation会阻止旧zone恢复，已按上面的两阶段所有权检查修复，并增加反例。

已实际执行：

- session 初步24项通过；当时全部 `test_starter_reward*.py` **115项通过**。
- 补充恢复条件、低epoch候选后，最终session **27项通过**；最终全部 `test_starter_reward*.py` **118项通过**（5.279秒，共享checkout当时测试集）。

27项覆盖：write前prepare/mark落盘与唯一A6、同ID跨epoch严格零写查询、HTTP/owner在guard前及drain中取消、prepared logout、五坐标/NPC对象/cell/menu/baseline/生命/范围排队变化、全部共享锁、真实43缺失、四类源证据/67原文/RX/白名单、跨代迟到send异常、prepare/mark/observe/seal/post存储故障、observer故障不回滚world、首次完整mismatch不可覆盖、完整destination/reentry match与源/墓碑独立、恢复abort的phase generation/替换反例、超时零重发、同client后续切图不冒称重登、重启loaded零自动发送、选角过滤、epoch故障不阻断生命周期、局部observer锁只在耐久完整reentry匹配后解除。

未接Standalone/HTTP/UI，没有实服领取或经济功能完成声明。root需独立审查、最终集成回归与后续明确授权的真实验收。
