# T854 · 固定56延时药用于自有出战宠的纯模型

状态：**有限离线实现和专项通过；待root接线、集成及实服验收**。共同基线 `7abed9c`，隔离树 `/Users/jun/.codex/worktrees/t854/lrmm-web`，分支 `codex/t854-delayed-pet-model`。未改session、standalone、共享计时、UI、原目录、配置或缓存；无网络、SQL、API、浏览器或后台进程操作。

## 实现与证据复用

- `gateway/pet_stat_consumables.py`保留旧`ITEMS`十项、旧profile ID和完整profile语义；新增显式`DELAYED_ITEMS`固定56项及`ordinary-own-active-pet-stat-delayed-v1`。枚举顺序为旧10后新56，不随未来主人profile或provider增项自动扩大。
- 新族仅调用T849可信`delayed_consumable_provider.profile`并深拷贝，改投影target为`own_active_pet`；保留stat、amount、client_delay_ms、configuration、effect及全部原evidence，新增`pet_source`、`pet_scope_evidence`和`live_pet_use_verified:false`。未知ID/类型不调用provider；可信provider若没有对应项即不开放。
- `PetStatItemUse.public()`改为读取构造时冻结的`self._profile['profile_id']`。原严格八字段源记录、status0目标、生命周期身份、85/BD双证、RX水位、终态、不明和冲突规则保持；没有本地资产写入、网络发送、恢复补ACK或自动重发。
- 已读CURRENT、CONTRACTS首条T854–T856、T853范围记录、原模型/测试、T743研究记录及T748独审。复核归档输入hash与T853相同：T743 `eedd532eada0a5b4714494495aa67c612411ae865fcf9f27266d23cece5f067e`；T846 `25de3aeeb281be6736efc7c9989632184c6430ee59730a8082b353876dfa2c79`；T849 `dacee8afe73d1a5125163ac0bf6838170f77a4cabf4bbcc5226a990f05923902`。T846固定56条目标列8均1。没有重做源反汇编或查询配置。

## 有限验证

命令：`python3 -B -m unittest discover -s tests/unit -p '*pet*consumables.py' -v`

结果：**23 tests / 0.020s / OK，无跳过**（旧16项与新增7项）。旧十项全槽/双序/数量测试仍限定原十项，未把56项机械套入整个旧矩阵。

新增专项覆盖：

- 固定56与已pin的T846原证一致，逐项原目标列、effect/config/delay及可信provider原证完整保留；枚举66项且两族无交集。
- 全56返回对象的configuration/effect/evidence/delay隔离，目录副本隔离，未知/未来ID和非法类型不继承批准，provider缺项关闭。
- 旧十项profile精确兼容、旧回执ID保持；新回执采用冻结profile，不重新读取provider。
- 164 HP与4376 MP代表×三个出战槽×85/BD两种观察顺序，源堆减1及末件清除；84 source18 active0..2字节正确；单证pending、双证confirmed，预览夹目标自身上限、实际BD值独立保留、回执副本隔离。
- 新族源记录缺字段、附加/时效、bool数量、槽不符和未批准编号拒绝。原身份/代际/错误属性/恢复/冲突专项复用本轮旧16回归。

首次只读归档摘要脚本误把T743 accepted行当T846的client_row结构，出现KeyError并停止；随后按各归档结构读取，只读hash与T846目标列核对通过。这是临时检查器假设错误，没有产品测试失败、原证改写或实服操作。

## 保留边界与交接

未跑全默认测试；未接共享20项计时表、写前门禁、实际发送mark/finally或正常UI。此次没有新实服消费、隐藏状态拒绝、未决切点、恢复重登、存档或Windows验收。HP/MP测试均为离线synthetic，不能标作实际宠物回复、保存或因果增量证明。T747/T751宠HP恢复回退继续保留。

root负责T856公共接线、默认测试接入以及必要集成/实际验收；T855负责UI。新族能力纯实现完成不代表正常页或整个流程已验收。

只改本任务授权四文件（模型、旧专项、新专项、本记录），**没有唯一`var/`产物**，无须额外归档未跟踪材料；测试输出摘要及重跑命令已在本记录。交付后停止，不清理任务树或分支，由root按里程碑验收和安全清理约定处理。
