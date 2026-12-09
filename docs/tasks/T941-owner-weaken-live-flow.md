# T941 · 虚弱术真实正常流程驱动（离线实现，root执行）

基线以建树提交为准。目标以现有OwnedSession和共享资产核对实现一次有限arlen1707 slot0流程：fresh完整登录→普通8593槽1一次回城→若服务器目的地057则选择之镜256高级学习9→5SP分配1级→当前合法怪物唯一9施放→完成后恢复/正常退出/重登资产核对。未满足某阶段或未知结果停止业务，正常退出，不重复消耗。只实现驱动，不操作实服。

必读CURRENT、CONTRACTS、T937/T940、tests/browser/live_owned_session.py、test_return_scroll_live.py、test_learning_playable_live.py、test_pet_target_live.py、test_fireball_live.py（如实际名称不同rg）、相关allocation驱动及t937研究/证据。复用已存在会话、navigation和raw helpers。原9group2/70000GP/0SP，NPC256/map057坐标85,118仅规划hint，路径1/3/22→202，203取消；0级学成须另分配5SP。9lv1/40MP/8格/6秒CD，kind owner_weaken。原9有即时damage分支，99tail不证明伤害。最新539仅历史不可当fresh事实。测试号所有虚拟资产已授权；同账号不可并行。root独占游戏/API/SQL/Chrome/网关和缓存。

仅修改tests/browser/test_owner_weaken_live.py、必要有限tests/unit/test_owner_weaken_live.py、自身task；禁止公共代码/credentials/cache/其它文件，不运行联网或Chrome。T940正在交付tests/browser/owner_weaken_assets.py，可按已商定接口导入，文件未在基线时不要复制：check(initial,previous,current,*,returned=False,learned=False,allocated=False,cast=False,observation_limit_seconds=600)→report，safe/protected_differences/vitals/requires_root_review；safe=False或requires_root_review须保存并停止后续业务。阶段布尔仅真实原收据核后更新。root可独立审核保存差异后接续，但本任务不自动绕过。接口未决及时告root。

return helper固定CHARACTER旧slot2不能照用verify_receipt，复用proofs/after_source/check_counts等纯部分并独立核arlen身份；不要改旧driver。实际return目的地由服务器决定，非057则保存已确认结果正常退出，不盲目继续。若057没有可用怪物，允许按已验证057→003普通出口正常导航；实在复杂则交付学习+分配有限可执行模式与施放明确后续准备，不复制全部地图驱动。学习预览取消零请求，唯一learn正常入口、46/BE/49/A7；分配使用正常UI且48请求、46/47收据按现有契约真实核（4A为完整已学快照）；每次write固定意图防重，unknown绝不自动重发。施放目标fresh敌怪kind4/key4:id与合法正常target gate，不用自有宠或玩家替代。Completed恢复仅64/69不重放。source/root产品hash冻结、RX capture、截图、输出var/t937-weaken-actualNN，失败保留，OwnedSession正常logout/finally复用。

有限测试有意义：intent参数/完整真实收据识别与unknown不重发、阶段唯一消费约束，模拟与实服严格分开；不要为每行写镜像测试。交付提交、测试结果、driver支持范围、未验证边界/独有var清单后停止，root审代码再执行。


## 离线交付 · 2026-12-09

新增 `tests/browser/test_owner_weaken_live.py`，复用 OwnedSession、原8593解析/计数、sanitized RX helpers与既有正常party walk，不复制地图驱动。完整模式由root执行fresh arlen0登录→唯一槽1普通8593→实际057才继续→NPC256正常1/3/22/202学习9→5SP至lv1→当前kind4怪物单次9；057无合法目标或旧移动起点报告时可正常东出口[180,84]进入003取fresh入场。003仍无当前范围内静止目标则不施法，保存部分结果并做完成后恢复/重登。`--stop-after allocation`是明确有限学习/分配模式，也做正常恢复/重登。未提供历史报告接续或自动重试资产动作。

原收据：回城B0/66/68与可选85且独立arlen身份；学习46/BE/49/A7及绑定revision；分配48请求、46/47双证；施放唯一98及匹配9/owner3/target4的99(1)+相邻40MP。99尾统一脱敏、不解释伤害。每stage只有完整收据核过才更新布尔。每次消耗在click前永久占用本次driver预算；HTTP未知/拒绝/未决停止，不再消费。每段正常walk前后核资产与发送预算；单一party72包含全部1..4 actor（已核standalone.send_move一次send_motion_action及protocol.movement），不是每actor一条72。恢复/重登只许64/69。

T940 helper依赖root已集成eb0850c2，本树未复制其文件。root明确授权两条有限auto-review：helper已严格验证fresh67/elapsed/非增的`cross_entry_pet_equipment_seconds`；以及当次完整99(1)与初始MP恰减40同时核过的`owner:owner_cast_mp_requires_root_review`。完整helper report与所有review原因保留，另记auto_review；其他任何review（包括跨entry HP/MP）或safe=False立即停止业务，finally正常logout。没有以HTTP成功、预期值或旧539替代fresh证据。

输出仅新`var/t937-weaken-actualNN`，保留报告、截图、sanitized RX/hash、source hash冻结，标准steps包含fresh_entry/relogged/final_assets。成功status=`confirmed_flow_recovery_relogin`；有限模式=`learning_allocation_verified_cast_not_attempted`；无目标=`learning_allocation_verified_no_current_target`；目的地不同=`confirmed_return_destination_not_057`；异常=`stopped_requires_root_review`。`receipts.returned/learned/allocated/cast`保存结果，cast内`receipt`及相邻MP/99原证分开；`stages`保存已核阶段。正常logout不自动重复。

离线验证：10项新增定向测试全部通过；连同T940资产8项及旧回城10项共28项通过。纯CLI --help、无unit _paths的独立driver/helper import、git diff --check通过。测试中原包/交易均synthetic，未登录、未联网、未启动Chrome、未读凭据、未操作SQL/进程/共享cache。仅写自己的driver、定向测试与此task。独有var产物：无。

复现：`PYTHONPATH=tests/unit:gateway:tests/browser python3 -B -m unittest test_owner_weaken_live test_owner_weaken_assets test_return_scroll_live_driver`（需先集成T940）；`python3 -B tests/browser/test_owner_weaken_live.py --help`。root实测命令入口为`--execute --gateway-pid <owned_pid> --output var/t937-weaken-actualNN [--stop-after allocation]`。

未验边界：整个实服流程、随机0/14/拒绝/未决切点、跨entry vitals回退、更多等级/配方、003额外搜怪/远距离approach、实际伤害/攻击降低/45自然结束、SQL保存与Windows原视觉。本离线交付不把这些标完成；root统一审查后执行与后续里程碑清理。

## actual02有限跟进 · 2026-12-09

root授权只读定位实际02移动中断，仅新增[一页结论](../research/t941-movement-interruption.md)并更新本task；没有修改driver/产品或触碰实服。真实学习9/70000GP与5SP已确认、零cast、normaloffline546来自root主库实际报告，不能回灌本任务离线提交为实服验证。中断充分原因是walk的ownerRevision相等把同代宠物正常HP/MP五更新（18→23）误判为队伍身份变化；同期确有NPC碰撞12→15。建议用精确成员语义+保留原endpoint reached判据修复，并先记录逐项诊断；未绕过守卫，不声称本段已到达。五相关源码hash匹配实际冻结源；无新增var，完成提交后再次停止。
