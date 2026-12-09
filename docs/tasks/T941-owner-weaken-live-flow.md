# T941 · 虚弱术真实正常流程驱动（离线实现，root执行）

基线以建树提交为准。目标以现有OwnedSession和共享资产核对实现一次有限arlen1707 slot0流程：fresh完整登录→普通8593槽1一次回城→若服务器目的地057则选择之镜256高级学习9→5SP分配1级→当前合法怪物唯一9施放→完成后恢复/正常退出/重登资产核对。未满足某阶段或未知结果停止业务，正常退出，不重复消耗。只实现驱动，不操作实服。

必读CURRENT、CONTRACTS、T937/T940、tests/browser/live_owned_session.py、test_return_scroll_live.py、test_learning_playable_live.py、test_pet_target_live.py、test_fireball_live.py（如实际名称不同rg）、相关allocation驱动及t937研究/证据。复用已存在会话、navigation和raw helpers。原9group2/70000GP/0SP，NPC256/map057坐标85,118仅规划hint，路径1/3/22→202，203取消；0级学成须另分配5SP。9lv1/40MP/8格/6秒CD，kind owner_weaken。原9有即时damage分支，99tail不证明伤害。最新539仅历史不可当fresh事实。测试号所有虚拟资产已授权；同账号不可并行。root独占游戏/API/SQL/Chrome/网关和缓存。

仅修改tests/browser/test_owner_weaken_live.py、必要有限tests/unit/test_owner_weaken_live.py、自身task；禁止公共代码/credentials/cache/其它文件，不运行联网或Chrome。T940正在交付tests/browser/owner_weaken_assets.py，可按已商定接口导入，文件未在基线时不要复制：check(initial,previous,current,*,returned=False,learned=False,allocated=False,cast=False,observation_limit_seconds=600)→report，safe/protected_differences/vitals/requires_root_review；safe=False或requires_root_review须保存并停止后续业务。阶段布尔仅真实原收据核后更新。root可独立审核保存差异后接续，但本任务不自动绕过。接口未决及时告root。

return helper固定CHARACTER旧slot2不能照用verify_receipt，复用proofs/after_source/check_counts等纯部分并独立核arlen身份；不要改旧driver。实际return目的地由服务器决定，非057则保存已确认结果正常退出，不盲目继续。若057没有可用怪物，允许按已验证057→003普通出口正常导航；实在复杂则交付学习+分配有限可执行模式与施放明确后续准备，不复制全部地图驱动。学习预览取消零请求，唯一learn正常入口、46/BE/49/A7；分配使用正常UI且8A/4A等按现有契约真实核；每次write固定意图防重，unknown绝不自动重发。施放目标fresh敌怪kind3/合法正常target gate，不用自有宠或玩家替代。Completed恢复仅64/69不重放。source/root产品hash冻结、RX capture、截图、输出var/t937-weaken-actualNN，失败保留，OwnedSession正常logout/finally复用。

有限测试有意义：intent参数/完整真实收据识别与unknown不重发、阶段唯一消费约束，模拟与实服严格分开；不要为每行写镜像测试。交付提交、测试结果、driver支持范围、未验证边界/独有var清单后停止，root审代码再执行。
