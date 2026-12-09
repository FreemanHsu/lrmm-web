# T1096 · 既有56项延迟药的F直用入口

共同基线为本task提交。完整依据与有限边界见evidence/t1095-next-mechanism/recommendation.md与audit.json，必读T708、T846/T849、现quickbar-integration、GameplayUI/PetStatItemUI及有效CONTRACTS。当前other18真实验收由root独占推进；本任务离线独立树，禁止HTTP/SQL/账号/实服/进程/重启/共享缓存/主库写。

新增玩家操作：现有56项非零间隔普通HP/MP药由F按下沿对唯一当前选择成员直接使用；原目标列56/56为1已核。不称新增药效或56项新实服。只改web/quickbar-integration.js与tests/js/test_quickbar_member_item.js、本task；独占var/t1096。公共gameplay/pet-stat/index及dispatch/browser/root驱动不动，有必要问题提根审。

复用当前directState/directCurrent/directItem、可信精确56项profile、原主人/宠sender与共享delay状态；不新API/计时器/经济逻辑。维持原零间隔十项兼容。F而非pointer直接发；鼠标/拖放/技能仍旧选择；unique member、移动slot0→药3、slot1..3→宠0..2、严格首堆、八字段、owner/epoch/stream/entry/member revision/宠代际/stats/profile冻结，选源同步paint与最终callback再次核。delay未知或剩余正值不能发，不自动排队/到期派发；下一次用户F才是新意图。pending/unconfirmed不由冷却到期解除，迟HTTP不盖SSE，恢复不重发。

窄验证：可信与伪造/重复profile、主人与宠唯一目标、同ID跨槽及跨主人宠间隔、同步/最后callback时界变化、unknown锁、首堆变化、旧代际/epoch、pointer取消零POST、原十项兼容。已有药效原双证不用机械重测。只产有限commit/原失败与最终日志SHA；任务完成即停待root顺序验收。新树缺配置缓存不算回归，不自动构建公共缓存。

首次实际代表4376/MP20/231ms由root后续另fresh与预算，未决定当次源和角色；缺源时只能root明确纳入一次普通购买后使用。子任务不得自己买、用或读现场。真实宠F、其它55项、231ms精确时序/20项满表/Windows及全保存仍欠项。
