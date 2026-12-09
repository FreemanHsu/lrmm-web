# T998 · 既有火球驱动的固定抢夺术模式

基线 `9757246f`；仅改 `tests/browser/test_fireball_live.py`、`tests/unit/test_snatcher_live_mode.py` 和本任务记录。离线实现，无实服权限；没有启动 Chrome、网络、SQL、进程操作或读取配置凭据。独占产物 `var/t998`。未发现适用 AGENTS.md；已核 CURRENT、CONTRACTS 当前5入口/索引、FEATURES、T995 与 T991 原合同。

显式 `--snatcher-cast` 选择固定主人5/lv7/80MP，输出仅允许新建 `var/t995-snatcher-actualNN`。原默认仍是火球 `var/t728-fireball-actual...`。原 `walk`、`choose`、`proofs` 等公共函数的签名及 AST 完全不变；所有新增 helpers 独立命名。import/help 不启动浏览器或网络，实际入口仍要求 `--execute`、正 gateway PID 和全新输出。PID 是沿原入口的 root attestation，不伪称本任务核过当前运行进程。

fresh 当前 offline 检查、slot0 arlen1707 正常选角、OwnedSession 一次 exact-body HTTP guard 和 finally 正常 close 沿已有实现。已学5lv7/75、9与10各lv1/5、29lv2/65、GP4169084835、SP80、slot1 普通8593 count94、完整8宠、完整4A/44/背包/任务/技能/装备/原始宠记录必须当场核对；历史625仅用于离线测试，不能代替当前状态。技能5的独立当前 profile7、费用80和施放前足够MP另核。

使用原 `approach_visible_monster`、`walk` 和 `INTERIOR_PARTY`：只从当前可见怪规划一次必要接近，最多四段，每段前后完整资产/命令计数核对；禁止跨图、survey、学分、回城、普通 attack、pickup、补药、重试。总1800秒/140段是额外硬保护，实际四段更窄。不追求高HP目标、不制造1HP样本，不保存旧怪ID/坐标作为下一entry资格。最多一次必要正常 resync 恢复主人C=T；不能借4/9/10移动资格。无近目标/恢复资产差异则保存停止报告并正常退出。

完整资产复用 `owner_weaken_assets.check(prepared=True, skill=9)`，仅作现有保护比较；报告明确 `asset_comparator=prepared9_only_no_skill9_action`，没有任何施放9路径。`cast=True` 只标记待审MP下降，必须独立匹配本次三证confirmed收据和唯一相邻80MP下降；完整MP序列的其它变化仅允许自然增长并记录。保护资产差异/经验变化即停；既有严格原宠装备timer核对保持，跨entry宠HP/MP差异绝不自动批准。原活动宠HP/MP保存欠项不被掩盖。

正常 I 开技能、F1 预览并取消，检查零POST和原send计数；随后正常按钮唯一确认5。先记录 capture offset，再发送精确 `{epoch,request_id,expected:{skill:5,level:7,mp},target:{key,resource,entry_generation}}`。当次原98唯一性由当前entry完整send增量核对，若capture含send98还逐字节核主人3/5/怪4/id及五字节零尾；不把不存在的send捕获伪造成包证。

三证独立审查：完整BD/BC相邻MP序列中恰好一次80下降、唯一当前匹配99(1)的专用codec名义damage、首次独立BD03/10绝对HP与同次receipt一致；任意到达顺序。BC不能替代HP证据；HP不要求增加damage。满HP同值只标cap样本；0名义damage有效。HP绝对同步、MP序列、目标当前状态分别保留，目标死亡不归因本次施法。0保留真实随机未成功/无观察到MP扣费及名义CD4000、无重试，不把名义CD当精确实测；14/未知保留停止。只有当前匹配成功且capture未redact的99才读尾，所有其它结果opaque。

完整confirmed后硬刷新、检查零POST、同收据和完整资产，再正常退出；不在本驱动自动重登。独立新entry/重登由root另有observer完成，`independent_relogin_verified`/`persistence_verified` 不据此通过。捕获输出只保留非认证zone战斗/运动包白名单，不保存认证包。source pins包含本驱动、独立test、assets及其依赖、profile/intent/session/codec/verified、正常UI和当前配置/原证/任务记录。

## 离线检查

`python3 -B -m unittest discover -s tests/unit -p test_snatcher_live_mode.py -v` 首次12项通过（`var/t998/unit01.log`）。归档 `docs/evidence/t990-observe01/report.json.gz` fresh625未带新5 capability，测试确认其不能授权；后续profile、目标、结果、MP/HP均明确合成。覆盖fresh门、四段硬限制/逐段资产、单恢复前后宠vital、完整80MP/HP/99三证、255非成功码尾opaque、满HP/0名义damage、旧函数AST和help。

最终专项16项通过，日志 `var/t998/unit04.log`；原火球驱动7项离线回归通过，日志 `var/t998/fireball-regression.log`。额外覆盖完整MP自然增长序列/其它下降拒绝、认证包过滤、0与名义CD分离以及无授权业务send计数拒绝。

这不是新增实服5验收。首次真实施放、正向回血、随机0、实际14/未知、持久化、各级和Windows仍待root独立验收。

## root集成审查

ca508278→9f48d4ee。root重跑16专项及7旧火球检查；首次有限目标收紧HP>1并加入既有当前目标拒绝检查，避免原1HP特殊边界。旧helper未改；原99名义量与绝对HP保持分离。实服尚未执行，证据evidence/t997-root。

actual01 fresh629完整角色已到、实体列表仍空，立即停止、零移动/施放/经济后offline630；不是服务器技能失败或产品缺陷。root仅新增最多20秒/40次只读实体等待，每次复核同entry/完整资产/原send计数，资产异常立即停止；无survey、不借旧实体、不自动重试施放。原失败报告保留。
