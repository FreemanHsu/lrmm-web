# T745 · 自有出战宠普通药品会话/API

状态：离线实现与针对验证完成，待root验收；未做网页或实服。生产共同基线076b8cb（后续任务单提交仅文档），独立codex/t745-pet-stat-session /Users/jun/.codex/worktrees/t745/lrmm-web。root已审T743纯模型16项+原主人13项，原十项宠分支/84/85/BD有限证据足够，不再扩大调查。
目标：接共享经济会话与可信能力/API，支持T743十项药给当前自有出战宠，根负责网页和实服。必读CURRENT、CONTRACTS物品/owner pet/恢复、T743任务与research、pet_stat_consumables.py、stat_item_session.py、standalone经济函数、inventory_history.py、owner_pet_session.py、pet_heal_session.py、test_stat_item_session相关。
公共约定root确定：POST /api/inventory/use-pet-stat严格字段epoch/request_id/source_slot/expected/target/expected_pet。expected是完整源八字段；target严格{slot,generation,resource}，slot活跃0..2；expected_pet严格{status,hp,mp,max_hp,max_mp}，current owner lifecycle与stats数组导出；preview满值也可用，status0且HP0按原规则允许，主人必须正常可用。world.pet_consumable_capabilities={profiles:[profile字段profile_id,item,name,target,quantity,stat_index,stat,maximum_stat,amount]}，target固定own_active_pet。receipt沿T743 public kind use_pet_stat，shared inventory_operation，历史使用inventory_previous只读旧结果不补ACK。
独占修改：新gateway/pet_stat_session.py、tests/unit/test_pet_stat_session.py和本任务；可最小改gateway/standalone.py、inventory_history.py、pet_stat_consumables.py（兼容共享submit所需只读request_id/source属性或明确适配），禁止改web、client发送协议、其它session/总文档。若公共改动扩大先报root。复用submit_economic而非复制新I/O引擎，under write lock核完整source/target/owner/context代际及共享锁/状态，RXfloor只实际write后开。请求ID重入不发重包，变体拒绝。
通过OwnerPet成功应用的当前BD进行属性证据，不把浏览器target给迟到包贴身份。目标移除/换代/死亡/67/BC/68/phase/zone/owner变化终止为不明，旧源85或宠BD不得跨entry确认；其它资产冲突按既有框架恢复，绝无补发。双证前回执pending，85精确1与对应BD属性后确认；记录归属/otherasset检查不能依赖本地猜算。
验证：生产dispatcher/真实Connection写锁synthetic正常两序、MP/HP代表、满值/HP0、旧RX/重复/身份替换/先死亡/queued lock变化/请求ID/共享锁、断线/恢复历史/无重放，另跑主人Stat与owner pet相关必要回归。禁止网络/API/SQL/Chrome/进程/本地配置/共享缓存/旧目录。交付提交、针对结果、具体已接钩子、未验范围与unique var，停止树。完成只待root验收。


## 交付接线与边界

新增 `gateway/pet_stat_session.py`，精确POST `/api/inventory/use-pet-stat` 和 `world.pet_consumable_capabilities` 已接生产standalone。API、capability及public receipt保持任务单契约；公共回执沿既有框架不额外新增epoch，外层epoch负责流隔离。纯T743仅增加只读request_id/source兼容属性，发送、请求表、超时、取消、终态与恢复均复用submit_economic，无第二I/O引擎。

- 真实Connection写锁守卫复核完整源、目标五项属性、entry/client/world/zone/owner-context、当前完整OwnerPet归属和共享业务锁。冻结完整inventory（含equipment）、主人资产/身份、技能/SP、宠lifecycle、地图与技巧。复用既有完整入图/资产验证，不从浏览器授权身份。
- 85仅接受实际对应源的精确减1或末件清槽；BD仅从成功OwnerPet应用后的当前记录提取slot/generation/resource，以before/candidate/after严格一致证明归属。两证任意顺序，双证前始终pending，无本地资产写入。
- 主人自然HP/MP不视为经济变化，其余字段和status存在性冻结；其它宠物实际HP/MP BD更新冻结快照，不能给目标补证。排队期间自然回复仍更新已应用快照，但无ACK；实际write guard才开放RXfloor，目标预期数值发生变化则拒绝写入。所有源/其他资产校验在最终确认之前执行。
- 原67的variant是已证状态byte；缺status时从variant取值，存在status须与variant严格同型同值，仅开放0，HP0和满值仍可用。主人初始66无status合法，已存在status只接受严格整数0，并要求完整正HP/MP。
- 目标移除、换代、死亡、owner变化、67/BC/68或phase/entry失效只保留unconfirmed；未归属其他资产变化conflict。新连接不得被旧回调关闭，恢复不补ACK、不重发。历史use_pet_stat仅沿inventory_previous显示，同ID历史不能重新发送。
- standalone改动仅新mixin/capability/API、成功OwnerPet hook、85/68与BC03快照分派、包尾连续性及共享submit/finish类型分派；inventory_history增加新意图类型。未改web、client协议、其他session或总文档。

## 验证结果

`python3 -B -m unittest discover -s tests/unit -p test_pet_stat_session.py -v`：25项通过，0.886s。真实生产dispatcher、OwnerPet lifecycle及Connection写锁，只有writer/地图文件使用离线夹具。覆盖HP/MP×三槽×双顺序、十项capability、末件清槽、满值/HP0、原状态别名、严格请求、两层锁重验、旧RX/重复回调、非目标自然回复、共享请求ID/锁、源/其他资产冲突、先死亡/换宠/owner/zone替换、未决超时/取消/发送异常、双证优先迟到drain错误、完整66重入历史及无84重放。实际发帧解码校验84/source18/active0..2，不把fake writer结果声称实服。

`PYTHONPATH=tests/unit python3 -B -m unittest test_pet_stat_consumables test_stat_consumables test_stat_item_session test_hp_session test_inventory_history test_owner_pet_session test_pet_heal_session test_pet_summon_session test_pet_state_projection -v`：247项通过，9.282s，0失败/错误/跳过（包含现有测试模块导入的测试类）。未运行全默认；无需重跑原十项机制研究。

开发期首轮夹具错误（假定67含status）触发14项setup KeyError，按已有T675状态byte证据修正；新增重复callback测试曾暴露相同序号被误当conflict，加入会话共用已观察RX水位后通过，未改变预期或跳过测试。以上是离线开发问题，不是实服失败或资产结果。

未验：真实消费/拒绝/隐藏门禁、真实未决恢复/保存、网页操作与原Windows表现；仍待root按整体功能安排有限代表验证，不标完整验收。无任何网络/API/SQL/浏览器/实服/配置/共享缓存操作。

## 独有产物与停止

仅本隔离树 `var/t745/` 两份离线日志；root须先归档再里程碑清理。没有后台任务或运行中的测试进程，交接提交后停止使用该树。

|文件|字节|SHA256|
|---|---|---|
|pet-stat-session.log|4497|ecfc079b53d4ba793ec95cc284f6644a1d207cf492cf324c1d637e20c96d9c96|
|related-regression.log|40560|e8ac22cdc6117a3b1ae6703dc67b5f475ce864f729054077f44135a77374a9fa|
