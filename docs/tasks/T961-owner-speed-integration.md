# T961 · 28速攻术本人普通流程集成

目标：在当前已学等级与完整本人效果前像上，以正常I/F1本人选择、预览取消、唯一98、MP/99/开始45三证、刷新/必要恢复及资产核对，增加可玩的28速攻术。原9/10首次已验，不重放它们。

T959原合同见evidence/t959-owner-speed-contract。原28 max3、positiveEffect2/effect13，允许本人；和冰封effect12互斥，第一批必须同时证明12与13均空。真实3级配置70MP/480000ms/CD25000；3级累计SP63只是学习门槛，不消耗SP。攻击间隔实际受原公式与装备/其它加速叠加影响，不能显示假“减少40%”或修改移动速度。

root已用tools/check_owner_speed_configuration.py的固定25列SELECT核当前三行全部匹配，LIMIT4和独立COUNT1/1/3检测重复/额外。只读console正常退出，网关保持offline594、零游戏操作。证据evidence/t961-speed-configuration/profiles.json SHA256 `5e69c34a2573b74f4d7895e7950dc46946e3bba7dd458540b004e4721dcb2083`。原合同source SHA `3e4d947069ea9e366dd2a56ed72ff457a5497c5f733b09e0069c33371fcc3ac0`。这是当前DB，不代表runtime内存或实服成功。

## 公共接口与归属

root负责公共gateway selector/session/client/standalone、配置verified provider、quickbar/world-player与主缓存/实服集成验收。保持旧self family1/2/3/7的original_profile与T697许可范围不变；新增独立owner_speed_profiles候选与可信provider。公共显式selector仅旧族和28，未知拒绝。仍使用kind self_effect、/api/skill/self-effect、同一锁/冷却/RX屏障；不能另复制session或伪造效果。

T962短期任务只独立28纯候选profile/配置校验/双槽前置与窄单元；T963短期任务只正常self-evasion-ui的28选择与收据/双槽门、窄JS。共同基线为本任务文档与配置归档提交。子agent使用gpt-6-astra/high，独占codex分支/worktree，无配置/网络/SQL/Chrome/账号权限。子交付仅待验收，root顺序集成。资料源只读，不建第二实现。

三级candidate.session_parameters与既有接口同七字段：skill/level/target=self/mp_cost/effect/cooldown_ms/duration_ms；不由HTTP指定目标或配置。28profile配置包括positive2完整原Property，与旧positive1分离。双槽前置检查当前完整effect snapshot，并拒绝任意skill占用12或13、重复/非法结构。

首次实服必须fresh完整唯一28行核等级、活着且MP足够、完整66中双槽空、完整资产和动作/连接守卫。无学习/分配/道具/攻击。8分钟是名义值，不能本地移除效果；先验三证、正常刷新零重发，必要恢复只核新66状态与资产，不用恢复补旧ACK。45自然结束、互斥/覆盖、失败/14、攻击节奏、完整原视听、Windows及存档长期性分别保留欠项。复用已有有限self-effect工具，不另造整套驱动。

## root公共集成与离线验收

T962 b1410d36、T963 1142355d顺序集成。root新增独立candidate selector与verified provider，公共session/client/standalone只显式28分支，旧provider保持。123相关后端通过；正常Chrome25检查、三级F1/取消/双槽/三证/结束与迟到/历史以及移动视口通过，root目视3级面板。前两次测试夹具/断言错误原日志保留；45结束后历史确认与当前效果严格分离。证据evidence/t961-root；当前尚未重载、无真实28施放。

T964 actual01首次真实28lv3已主审：epoch595唯一70MP+99(1)+45，正常刷新零重发、完整保护资产六次通过；零业务597/598新66效果恢复、offline599。宠vital保存未过；实际下拉同步回落文案问题由T966修，原表现T965已核，均不重放首次施法。
