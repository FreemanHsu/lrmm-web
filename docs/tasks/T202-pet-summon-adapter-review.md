# T202 · PetSummon 生产接线合同与独立审查

2026-12-07。任务给定基线 `92b0b11`；本报告审读当前工作区，不调用 Git 核对或更改基线。唯一产物为本文件，未改生产代码、共享文档或原有测试。未联网、SQL、启动/控制服务、读取配置、构建或操作真实资产。以下是**待实施方案**，不是已接线或实服验收记录。新专用角色 T193 零宠由 root 提供；本任务没有复核该实服证据，更没有可用于召唤的授权样本。

## 结论与必须先处理的问题

T145 的实际模型类型兼容生产 owner 生命周期：`OwnerPetSession.reset_owner_pet_entry` 建立的正是 `PetLifecycle`，每包以浅拷贝 candidate 原子替换 `self.owner_pets`。可以保留旧对象作为 before，并将新对象作为 after；不能传 `world.pets`、`snapshot()` 字典或 `PetSnapshot`。T145 的有限双证逻辑可以保留，生产适配层尚未存在。

|优先级|事实及代码位置|实施前要求|
|---|---|---|
|P1|`PetSummon` 无 `.request_id` 属性，`submit_economic` 在 `standalone.py:562` 直接取该属性；`:493` observe_inventory仅排除CorePickup，随后按背包三参数调用observe，与召唤五参数接口不符|不能直接把 PetSummon 塞进 `inventory_intent` 或调用 `submit_economic`。推荐独立 `PetSummonSession` 持有纯对象、收据、状态及上下文；若root选择共享inventory通路，必须加request_id适配、明确排除背包observer、专用owner前后像观察及终态恢复。public无status本身不是阻断原因，submit_economic会添加status；保留T145六字段合同即可|
|P1|生产主人 `6E` 在 `standalone.py:236` 经 `observe_owner_pet` 调 `PetLifecycle.observe_state`；T145 `observe` 重放只支持 `apply`，`parse_pet_control` 不接受 6E|必须定义 6E 策略。最小安全版：真实状态照常应用，召唤 pending 遇任何已归属主人宠物的 6E 后锁存 unconfirmed 并恢复；不要将 6E 直接交给 T145，也不要把合法6E当坏包或无条件忽略。后续若要允许穿插，再扩展 pure 的明确归属状态事件接口及测试|
|P1|`request_lock` 只串行请求/发送过程，响应等待期间已释放；现有 cross-intent 防护分散在 `check_shop_idle`、`check_skill_idle`、`inventory_intent` 等|必须有双向共享 busy 门禁，阻止召唤与核心/物品拾取、购买、转移、技能、移动/攻击、NPC动作交错。新加一把 pet 专属锁不满足要求|
|P1|`StandaloneBridge.emit` 自动使用当前 `self.epoch`；`begin_transition`、logout、run retry 会先变 epoch/world|旧召唤结案不能通过普通 emit 被标成新 epoch。在换代前结案，或仅更新原收据/历史并禁止向新 world/SSE 发布。不可复制现有 finish 方法中无条件 emit 的模式|
|P1|`Connection.send` 在锁内 guard 后 `writer.write` 再 await drain；请求期间接收协程仍能改变宠物源/目标|写锁内 guard 必须复核完整捕获源、目标空/retired、entry/client/world/zone 归属；只核 op identity/ready 不够。写后 drain 异常可能已有真实结果，不能覆盖已锁存结果或重发|
|P2|90 成功应用时 `OwnerPetSession:190` 只发 `pet_notice`，不发 `owner_pets`，但 lifecycle revision/sequence 仍递增|召唤 observe 必须挂在原包归约路径，不能监听 owner_pets 事件来推断90；普通 pet_notice 不能当召唤 ACK|
|P2|`public()` 始终只含身份六字段，终态由 `observe`/`finish_unconfirmed` 返回；T145 没有公开“已见8F”阶段|adapter 自己保存 status 和收据，禁止访问 `_state`/`_target`、自行补状态或以 public 内容判断 pending。阶段只需向用户显示“等待服务器完整确认”|

这不是推翻 T149 对 T145 有限纯合同的通过结论。T149 明确没有验证生产 adapter；6E 的生产输入域、共享 busy、发送时机及换代发布是本次新增接线审查范围。

## 推荐的最小补丁位置

1. 新增 `gateway/pet_summon_session.py`：init/current/check_idle/start/observe/finish/invalidate/reset/recover，集中收据和超时，不写宠物容器。以 `ShopPurchaseSession` 的独立收据思路为参考，但不能照抄它的旧 epoch 发布或跨角色历史行为。
2. `gateway/standalone.py:35,47`：加入 mixin 并 init；`:664–676` 路由新 `POST /api/pets/summon`。`:197` real66 完成 owner reset 后初始化本 entry 的召唤公开状态。`:51` 非 online 同步 invalidate；`:155` begin_transition、`:99` logout、`:111` 新 attempt 的变更顺序必须先封存旧意图，再改变 epoch/world。
3. `standalone.py:218–226`：在调用 `observe_owner_pet` 前保留 `before=self.owner_pets` 和已捕获 context；调用成功后取 `after=self.owner_pets`，确认确有新版本且仍当前，再将**同一原 body、接收 skill_rx_seq、epoch**交给召唤 observer。保持 CorePickup 原始67证据返回及控制包冲突逻辑；不改为生成67。
4. `standalone.py:236–240`：主人6E完成真实归约后执行上述保守 unconfirmed 策略。远端/角色6E不触发该策略。初始68、ready等屏障不是召唤确认包；在线突发 full68若被用作恢复，须先将该 pending 锁存 unconfirmed，不能用它倒填成功。
5. 最小共享动作门禁可放在 `StandaloneBridge.check_shop_idle` override：先 `super().check_shop_idle()`，再 `check_pet_summon_idle()`。已有调用方覆盖下表，召唤 start 自己在登记前也调用同一入口；避免改所有 sibling mixin 的接口。该名称沿用历史，须注释其现已承担共享动作 gate。若另选显式 `check_asset_idle`，必须逐入口接齐，不能只接 API dispatcher 而漏掉内部直接调用。
6. 新增前端独立召唤面板及纯 JS 合同测试；`live-connection.js:138,160` 添加 `pet_operation` 的严格 epoch 检查与事件传递；`world-player.js:67,114–118,145` 接 sync/event/clear。现有 owner_pets→动作代更新继续独立工作。
7. 网页入口/样式/脚本引用、`docs/CONTRACTS.md` 和必要运行记录由 root 统一集成；本报告不改这些公共文件。recall、83宠物交换、自动选空槽及批量召唤不在本补丁内。

### 共享门禁覆盖表

|现有入口|当前共同 gate 调用位置|新增召唤应阻塞|
|---|---|---|
|move|`standalone.py:460`|是，动态active新增期间不能发送旧参与集合|
|move inventory/use HP|`:530`|是|
|core pickup|`:586`|是|
|attack/stop/ordinary pickup|`:697`|是；登出仍允许|
|NPC open/select及legacy teleporter|`:625`，teleporter最终调用npc_action|是；本地close可保留，不发取消经济包|
|resync|`:680`|外部请求不可抢 pending；召唤自己的 recovery直接调用私有恢复方法|
|transfer|`inventory_transfer_session.py:32`|是|
|buy-one|`shop_purchase_session.py:94`|是|
|self-heal|`skill_session.py:74`|是|
|shop open|`shop_session.py:175`|是；本地close保留|

反向也必须成立：召唤 start 检查 shop/skill idle、`inventory_intent is None`、`pickup_pending` 空、`dialog_session.pending/uncertain` 均无、`pending is None`、`combat.target` 空。`request_lock` 要覆盖 validation→缓存查重→登记→单次 send；等待回复时靠 busy 状态持有资产操作权，不持锁阻塞所有 HTTP 至超时。

## 建议公共 API 合同

严格仅接受下列字段；这里 expected_source 是浏览器选中时完整公开宠物行，省略值不是通配符。

```text
POST /api/pets/summon
{
  epoch: integer,
  request_id: /^[A-Za-z0-9_-]{1,80}$/,
  pocket_slot: integer 0..19,
  active_slot: integer 0..2,
  expected_source: deep copy of world.pets['1:' + pocket_slot],
  expected_target: null
}
```

- `expected_source` 必须与当前生产公开行**全量且严格类型**一致，含 generation、origin、projection_revision/provenance/stats_current 及 view字段；JSON里的 bool 不可借 Python `True == 1` 通过 generation/slot/数值域检查。可复用明确的 JSON结构/标量类型相等辅助函数，不能只用普通 dict equality。
- `owner_pet_session._rows` 输出的是扁平 view+generation+origin，不是 lifecycle `records[key]` 的嵌套 `{generation,projection}`；后端须与真实 `world.pets` 行比较，再核它与 lifecycle 同源。避免让前端凭空重建嵌套 projection。
- origin 是收到的67字节来源，generation只在本entry内有意义。不得仅核 resource、raw_hash、名称或 slot；也不得将这些字段称永久pet ID。口袋由别处转换而来时可能没有兼容 `record_hex/raw_hash` 顶层字段，expected应捕获实际行，不能强制补齐伪造字节。
- expected_target 必须显式为 null，并再次核 `records['0:active_slot']` 不存在、retired整体为空、`world.pets`及`latest[active_slot+1]`不存在不一致残留。active_slot是协议0..2，motion slot是1..3，不能混用。
- API严格正/非负安全整数范围采用生产epoch/generation范围；拒绝缺字段、多字段、负epoch、float、bool、未知profile。T145纯模块允许负整数epoch用于合成测试，不是HTTP可接受范围。
- 开始时要求 `phase=='online'`、ready、loaded、client.zone、`_owner_pet_current()`、pet_snapshot.complete、world.pets_snapshot_complete、world.skills_snapshot_complete和 REQUIRED sections 均满足；角色HP及maxHP严格有效且活着。源须 living ordinary variant0/equipment_slots3，HP>0、无明确死亡status；空目标。完整屏障来自实际68和69后ready，不可用有宠物行替代。
- 请求仅发送 `PetSummon.payload` 的8D；不发8C/83补偿，不用原生对象或客户端提供packet。

收据与 SSE 建议独立 `world.pet_operation` / `pet_operation`：

```text
{kind:'pet_summon', request_id, pocket_slot, active_slot,
 source_generation, epoch, status:'pending'|'confirmed'|'rejected'|'conflict'|'unconfirmed'}
```

六身份字段直接从 pure.public() 深拷贝；status来自 adapter 锁存。顶层事件epoch必须等于operation.epoch。expected请求只存私有receipt，不需要反复向SSE广播完整origin字节。confirmed仅表示8F后同代完整BC被观察，不表示SQL保存。409仅用于明确未提交的前置错误；发送已开始后的不确定性应尽可能返回结构化 unconfirmed 收据，不能让前端把任意HTTP错误叫作“服务器拒绝召唤”。

## 重复 ID、写锁与超时

每entry缓存 `{request_id: {intent: deepcopy(original_body), result: deepcopy(receipt)}}`，上限可沿用256。顺序：先验证schema及当前epoch/owner，再查同ID原请求严格相等；相同返回最新缓存，任何字段改变拒绝；然后才检查当前busy/源与目标。这样8F移走源后对同请求的查询仍不会再次发送或因源空误判另一失败。不能只对比 T145 public 六字段，因为它不包含用户expected视图。

context至少捕获 `(epoch, client identity, world identity, zone identity, entry_generation, owner_pet_context identity)`。不能捕获 `owner_pets is initial_lifecycle` 作为长时归属，因为每个合法包都会替换该对象。发送前captured source取生命周期完整record拷贝；初始sequence使用实际本地 receive barrier。未写出前若任何owner包先到，可最保守直接失效，不把发送前的90/8F当本请求结果；需要明确 submitted标记及写入点，不能以“已创建pending”代替已write。

推荐在现有 `send_guarded` 的同步 guard **最后**设置私有 `write_started=True`：只有其余所有条件均通过，且紧随其后准备framing/write时才设置。`Connection.send` guard至writer.write之间无await，故收到包不能插入此段；若framing/write本身抛异常，仍保守unconfirmed。此前只发布本地pending但尚未write时，owner事件应先处理源/目标冲突使guard失败，不能锁存confirmed/rejected。不要调用guard作“预览检查”而误置标记。

写锁内同时复核 context、ready、pending receipt/op identity、原源generation+完整projection、目标仍空、retired为空及屏障。建议明确 `SEND_TIMEOUT=3`、`REPLY_TIMEOUT=3` 沿用既有意图边界；这只是本地操作上界，并非实服承诺。发送完成后重新核context；读包可能已抢先完成双证，此时返回缓存终态，不另设可改写它的timeout。

timeout/发送异常/cancel发生时，如果该context/op仍pending：pure.finish_unconfirmed()→锁存收据→撤busy→将当前会话转reconnecting并仅abort捕获的旧zone；await CancelledError继续传播。若此前confirmed/rejected/conflict已锁存，不能降级覆盖。timer要核context+同op+pending；旧timer不得关闭新zone。恢复只正常重建权威容器，不重发8D。

幂等承诺仅同entry内；新epoch必须拒绝旧请求体，不能把旧ID迁入新epoch再发。自动恢复后若需要展示历史，单独 `pet_previous={original_epoch,prior_session:true,operation}`，绑定实际character name+slot等既有本地owner范围，切角色/显式重新登录清理，不能把上个角色的召唤显示为当前结果。单纯重登后源消失/目标存在不能确认旧意图，也不能证明永久身份或保存。

## 原始包前后快照与事件顺序

生产归约器实际在 `owner_pet_session.py:131` 取得字典before、`:145` copy生命周期、`:182` 替换对象。adapter应在外层另保留**实际对象**before，而非复用函数内部字典。全过程同步，不额外await；归约成功才observe，错误包不推进意图。

|原包|先发生的权威归约|召唤观察|
|---|---|---|
|67|完整新记录新generation；owner_pets发布，可能清理/添加motion|传原67与旧/新模型。源同值但新代仍是冲突；其它无关宠物67可穿插。不能用67当8F或BC|
|8F|精确口袋移到active，新generation，原origin，stats_current=false；actor新增只由OwnerPetSession生成|匹配当前源/目标才累计第一证；资产立即反映，操作仍pending|
|BC主人0..2|实际同代projection完整stats更新|只有已经见匹配8F后、同目标代完整BC才confirmed；BC03角色保持原路由|
|90|真实lifecycle revision+1，容器通常不变，现有pet_notice独立发布|只在write之后完整原前置下匹配pocket才rejected；8F后匹配则conflict；其它pocket无证据|
|BD/53/8E/91|现有归约照常，包括retired及动作撤销|同样传递以检测源/目标被改；BD不能代替完整BC|
|主人6E|先使用现有identity归属检查和observe_state|最小版终止为unconfirmed并恢复；不送入不支持6E的pure.observe|

`observe_owner_pet` 若旧context/sequence直接返回，必须不调用pure.observe。不能以其返回值为None判断无变更：只有67返回parsed，8F/BC/90合法变更也返回None。核 `after is not before`、last_sequence==本包skill_rx_seq和同context即可；pure再验证revision/重放对应性。

顺序是权威容器/owner_pets或pet_notice先发布，pet_operation后发布；终态锁存不阻止迟到包继续归约。例如90先rejected后迟到8F/BC仍更新真实宠物，操作保持rejected。不能在终态 early return 处跳过 owner 归约。建议保留本entry最后相关收据，遇与rejected相矛盾的迟到迁移时保守恢复并说明“以当前宠物状态为准”，不把历史改confirmed。

## 取消、换代和 UI 最小合同

UI提供口袋20槽与明确active3槽的选择、源名称/等级/HP/目标槽确认、单个“召唤”按钮、关闭选择和只读结果。满active、零口袋、源不支持/死亡、retired或屏障未齐均不可提交；不可自动召回现有宠物腾位。关闭尚未提交的选择只清本地选择，不发包。提交后关闭面板不能撤销8D、解锁共享操作或忘掉飞行请求。

每次选择保存 source完整行与 `{world identity,epoch,live.generation,local selection generation}`。owner_pets更换源代/投影视图或目标占用即使同resource也清选择；其它宠物不相关变化不必清。未决时禁用再次提交及互斥动作，已有GameplayUI、InventoryTransferUI、ShopUI、技能/移动快捷键都须反映pet_operation busy；后端仍为最终门禁。

浏览器 POST/SSE可能乱序：同请求权威SSE终态优先于迟到HTTP pending/error；任何旧world/epoch/stream/selection generation结果不改当前选择或新的operation。HTTP断开不代表服务器未发送；本地unknown只GET刷新状态，不再POST召唤，也不以 `LiveConnection.post` 的通用 serverRejected 标志推断实服90拒绝。纯前置409和真正召唤rejected须显示不同语义。

非online先禁用UI并清选择；同epoch SSE恢复可从真实snapshot还原该收据。新epoch显示历史终态必须有prior_session标识，不能恢复旧选择/自动确认。注销应先将旧pending锁存unconfirmed，再同步撤销owner上下文、关自有连接；不发送宠物取消包。对context已经不匹配的finish只写旧私有receipt，不写 `self.world`，也不通过自动附当前epoch的emit广播。

## 实施后最低验收清单（本任务未运行）

使用真实 PetLifecycle/OwnerPetSession/StandaloneBridge 和原codec，transport只mock write/drain；不要用复制PetSummon逻辑的假adapter来证明接线。

- 正常完整屏障→一次8D→8F只有权威容器变化仍pending→完整BC confirmed；60种槽组合由既有pure测试覆盖，session至少验证边界及slot/motion偏移。
- 正常owner对象前后像可重放；snapshot字典拒绝；生产67/90/BD/6E分支都覆盖，90无owner_pets仍可结案，BC03/远端6E不能污染。
- 同ID同body在源消失后仍返回原receipt，异body拒绝，256上限；bool/float expected_generation及错误嵌套源被拒；full body含origin不超过HTTP既有4096字节边界。
- 双向互斥覆盖上表全部入口；active满、零宠、retired、全屏障缺一、死亡、stale expected均零write。
- 写锁排队时源替换/目标占用/epoch或zone变化→零8D；发送前90/8F不归因；drain挂起时真实8F+BC先完成后发送异常不降级；只8F/只BD超时为unconfirmed且不重发。
- pending cancel/超时/退出/切图，旧timer和旧HTTP不能影响新world或socket；phase产生前后的operation epoch一致；旧rejected后迟到8F真实资产照常更新但结果不翻转。
- UI选中源同槽换代、active复用、SSE终态先于HTTP、关闭窗口、stream重连、旧epoch返回；重复点击只有一个请求；零宠状态可浏览但不可召唤。
- root独占执行适当离线Python/JS检查后再决定实服部署。只有自然取得且明确授权的普通核心/空active样本才可实测；真实成功、90拒绝、断网及正常保存仍分开验收。

本次只做静态代码/合同交叉复核，没有运行测试，不把 T145/T149 历史33/77项通过数冒充本轮结果。可先实现上述保守6E版本并离线验收；暂时没有真实宠物样本不妨碍接线开发，也不构成使用旧重要三宠的授权。
