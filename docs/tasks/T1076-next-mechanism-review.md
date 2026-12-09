# T1076 · NPC300 收束后的有限新操作筛选

结论：推荐下一项为 **宠18遮蔽术以施法宠自己为目标**，首批只支持已审 `(278,Lv35)→18Lv3` 的 self-pet 分支。它是尚未开放的原正向宠物目标机制，不是重复“宠18→主人”、补随机样本或扩验证驱动。可以立即推进窄合同及实现；“立即推进”不等于当前 arlen 已具备该 caster 或可以立即实服施放。

本轮只读主库 FEATURES/CONTRACTS 的有效补充、相关近期 task 与少量当前实现；没有 HTTP、实服、SQL、进程、共享文件或缓存写入。唯一输出为本文件。root 正在执行的 route02 结果不预判、不读取其活动产物。

## 候选 1（推荐）：宠18→施法宠自己

**原证。** `docs/research/t908-next-pet-mechanism.md`、`docs/research/t923-positive-pet-contract.md` 及其 `docs/evidence/t923-positive-pet-contract/` 已限定：`GetBattleRelation@08079d90` 的同 owner+同 kind 是关系0（宠自己），同 owner 的主人为1、另一自宠为2；18 普通 mask `t1111110` 允许0/1/2，不允许普通怪物6。已审278/35对应18lv3，16MP/8格/5000ms宠共享CD/effect5；98仍11B，目标宠kind为当前出战槽0..2，target entity仍主人实体，尾5B只能取当前已鉴权连接私有身份。**不能将宠物目标伪装kind3。** `0807c88a` 仅目标kind3发送45开始，宠目标没有同样的第三证；缺少完整宠物效果表不是“可以假造45”的理由。

**现实现与精确缺口。** CONTRACTS 有效“T1015宠18本人正向接口”已经明确“自宠等目标仍欠”。当前 `gateway/pet_positive_skill.py:39` 编码固定kind3，构造器目标范围固定3，alarm亦固定3，三证确认固定主人18:5开始45。`gateway/pet_positive_session.py` 只接受当前主人target；`web/pet-positive-ui.js` 的target校验和owner()固定3。这不是藏在现UI中的已有能力。T1021 actual02 的704已做过“278→主人”成功，不能为下一项重演这个目标。

**有限实施边界。** 只新增 `target=self-pet`，先不开放另一自宠/远端/PK/任意skill。目标和caster必须同一活动槽、同generation、同resource、同entry；实际编码kind=caster槽、id=主人实体、identity仍私有。复用已有16MP相邻扣费、matching99、宠共享CD、完整生命周期与操作锁；为这个原来没有45开始的目标策略独立定义“本次请求结果/消费已观察”，不把现有“主人三证confirmed”的门降成通用双证。宠效果是否当前占槽、何时开始/结束、收益和保存保持unknown；不得使用owner完整66效果表填补，也不从本地6000ms生成结束。0/14/拒绝/缺证依既有原分类，不刷成功。首批仅真实结果文字，不把type0主人动画错误播到宠物身上。

**所需文件/依赖。** 独立或窄扩 `gateway/pet_positive_skill.py`、`gateway/pet_positive_session.py`；公共发送接线 `gateway/client.py`，HTTP/公共投影 `gateway/standalone.py`；正常技能入口 `web/pet-positive-ui.js`、必要目标控件所在HTML、`web/world-player.js`。快捷激活只进入该正常预览时才考虑 `web/quickbar-integration.js`，不用新快捷协议。对应纯模型/session/UI有限测试覆盖同宠身份、旧代/召回、kind≠3且无45、私有尾、不串owner收据与取消零发送。既有18 profile/config pin、PetLifecycle、同宠CD及所有者身份sender可复用，无需新地图/第二账号/新导航器/新资源构建。源三证主人分支和其原表现继续独立白名单。

**当前角色条件。** 正在route02的 arlen/Lv200 不能直接宣称可用。既有744存档观察中的8宠资源为543×3、419×2、1318、2035、2034，无已审278/35；不换假profile、不以当前等级推任意宠可施18。可使用已正常完成704主人目标路径的另一自有角色1707120702：固定 `docs/evidence/t1021-pet18-actual02/report.json.gz` 的 fresh_entry704显示主人Lv20、口袋1:5资源278/Lv35/state0/MP65（这是历史前件，不是当前fresh）。该角色此前已正常召唤/施放/召回，故不用再复活或成长造新前件。后续root若选它，应在当前任务安全收束后取得一次fresh完整角色/278前像，正常召唤并确认8F/BC、同代活动0和MP≥16，再做这项新目标请求。不得为了本建议重演主人目标、假设705口袋仍是当前槽、消除旧活动HPMP保存债务或自动重新领取任务。

## 候选 2（不推荐当前接续）：NPC300 的22进入116

原证 `docs/tasks/T817-npc300-entry.md` 已明确正常1→2→真实22菜单，22执行 `MoveZone(116,254)`、不扣物/金币、以新66确认而非A7。当前 CONTRACTS T1059/T1068仍明确22不开放，现正常入口只check_passage/ask_guidance。因此它确实是新玩家操作，不是重新问300或再次启动165。

但T817同样证明116普通出口仅到117，可达集合116/117/181/182不含113/111/057；正常返回服务和完整116资产注册尚未闭合。不能把“先进去再找路”作为任务。所需公共入口包括NPC策略/teleporter、地图注册/原资产和有限返回机制，依赖显著大于候选1，易变成地图扩张。本轮不继续研究、不发22。当前arlen即使真实取得22菜单，也不消除返程前件；无菜单不得伪造有物分支。

## 已剔除，避免重演与旧索引误导

- 组合普通攻击：`T1030-member-groups.md` 与现GameplayUI已支持subset并取消后续未发批次；新实服组合只是验收欠项，不是尚未接线机制。
- 普通占用槽交换：T633及当前 `gateway/inventory_transfer.py` 已有plain-single swap；不采用CONTRACTS旧T105“交换未实现”作为现状。
- 319附加属性升级：T822和现 `web/gameplay-ui.js` 已有319/result4等正常收据，不采用FEATURES旧“319保留”作为新实现理由。
- 任务3：FEATURES F04-3与T631/T632保留NPC262 type52/map0/0,0的常规出生前件阻塞；神树隐藏交接已实际完成，不能再发一次替代缺NPC。
- 23/24 PK、多人聊天/交易继续受第二自有账号约束，不重复询问；26/27原异常机制隔离保持；E06独立自动排序在T771仍未证实，不能造一个自动整理循环。

停止点：推荐只派一个“宠18 self-pet目标策略＋正常入口”的有限功能任务；先定清请求结果与未知效果的公开语义，再实施。若团队只接受“不换当前角色且当场已有caster”的标准，本轮没有证据足够的新候选，应明确该限制，而不是声称arlen已可施18。不要为了补齐旧随机/保存/Windows矩阵重做已完成业务。

## 定向读取指纹

- `docs/FEATURES.md` SHA256 `4029c378920e5c6ccd7d0c349a6922484fa37fee3ea334324c671dd7060f6e03`

- `docs/CONTRACTS.md` SHA256 `8cd4c28e90dac2346f4048693304a5963a326caa7029d5887d01cfe986594f4a`

- `docs/research/t908-next-pet-mechanism.md` SHA256 `2a7bc9fc7ae1551824bd179c998c45d16d6e11bbafee2c6905952959a7164e9f`

- `docs/research/t923-positive-pet-contract.md` SHA256 `b2662dae77c50bd2e98e110e8747566777ea7ec621a5cfba346ca41fc708290c`

- `docs/tasks/T817-npc300-entry.md` SHA256 `83c3622cba3d5a69dd344b5dbf0c5294b498feea6f1afb01be5dbf7e8951d6af`

- `gateway/pet_positive_skill.py` SHA256 `9e55171ba67d525bea54503cf8e418be14b4ae774a26c7c06ac72af7e92c7b27`

- `gateway/pet_positive_session.py` SHA256 `103ba4e94ec4bc0be37aa46d7dc2436289de95a34519ef139cc176a84e594a47`

- `web/pet-positive-ui.js` SHA256 `6f8ad3c2b37f386f5cea57da407bdd6c5f97e9d2198b0b157813453ea40f3df1`

- `docs/evidence/t1021-pet18-actual02/report.json.gz` SHA256 `c20f8ee4779782240dc86094dc9f14dba4f8ee81944a0c8316046d2ab7fcc41c`
