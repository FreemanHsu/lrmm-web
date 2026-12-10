# T1403 · 首次学习7有限前件

**建议继续技能7首次正常学习，但先闭合slot2从111返回057的普通前件。** 技能本身的原机制、可信配置、正常页面和后端均已有；当前缺口是有限驱动/完整资产守卫的单7分支及当前地图。不能直接把已验3编号替换成7后运行。此次只写var/t1403、只读现源码和归档，不读凭据/研究原盘，不网络/SQL/游戏/浏览器/服务，不改公共文件、不提交。核查HEAD为6218bea36915c0ad4dbaca439aa42180d084a2c9，root同期808任务独立继续。

## 原证、资格与实际学习含义

- `docs/tasks/T700-skill-learning-family.md:7–28`、`docs/evidence/t700-skill-learning-family.json`：原NPC267/type51/map57/(89,118)，Lua child0 offset182，PC38–43为7；防御分类72，完整路径 **1→53→72→88→121**，最后经济确认201。实际NPC必须为fresh当前kind5实例，不能把resource267编码成A6实例。原返回页对88归类不一致，沿现前向链失效重开，不用“返回”补路径。
- 原LearnSkill `080b91a0–080b93c0` 与loader `08083f27–08083f7f` 已在T700封存；7 property offset264，四字段 **skill7/group0/4000GP/0SP**。原正常函数无独立主人类型/等级/物品门槛；group0不需其它技能满级。必须未学7、有足够GP/SP、完整可信前像；工程有限模式仍固定自有slot2/type0/Lv20、存活和平状态。不能把页面解释“学习1级技能”写成实际lv1。
- `docs/evidence/t703-learning-config-01.json`（2026-12-08T12:42:50Z）已一次观察四行1/2/3/7，唯一7行[7,0,4000,0]、complete/console_logged_out；SHA **f8adfa68efde5c4fbae11c90f0ca126dbdb08110af771868b523c53722fc9fc2**，与`gateway/skill_learning_profiles.py:14,25`固定绑定相同。是历史部署配置，不是新查询/当前服务器内存保证；没有已知漂移证据，不为本盘点再加SQL。
- 正常API `/api/skills/learn`七字段 `{epoch,request_id,npc_key,expected_resource,revision,skill,expected}`，expected含完整GP/SP/skills；session冻结可信路径/配置，并在实际写锁重核。线内仍唯一 **A6 + u16当前NPC实例 + u16(201)**，不是发skill7字段。`gateway/npc.py:9`、`skill_learning_session.py:18,167,359,390–425`。
- 原成功顺序扣SP→46（即使0费用仍要原46）、扣GP→BE、新49→A7。新技能 **7/lv0/allocated_sp0**，GP−4000、SP不变；不加点、不施放、不消费MP。完整49长9B，仅前四定义字段参与投影、尾四不编造；接收序号/RXfloor/同epoch/同NPC/A7 revision+1由现session与root证明。缺包/未知不重发、不靠新4A/66补旧ACK，不从A7文字称成功。

## 当前已验前像与地图缺口

本次独立读取`docs/evidence/t1387-prepared01/report.json.gz`的`dye807_final`：epoch856、map111、1707120702/type0/Lv20、色23017、GP7982724、SP8；技能完整为1lv2/8点、2lv1/3点、3/4/8均lv0/0点，**无7**。六口袋、空装备；8593袋1完整普通记录count98，8326袋0 duration10800。T1390保存只核色/GP/8326/807源空，不能借它声称全技能新SQL已核。完整学习3/全技能保存来自T1360/T1364，此后新业务保护靠实际报告原证链。

根正在进行808独立任务，本报告不读取未来actual、不预设其成功/价格/余额/颜色。未来7 fresh前像必须转用808实际根审/独审/释放及最终完整snapshot（若808失败则用被独立原包证明的真实后像），不能仍把856全部字段硬编码当前。经济资格在856满足，未来仍需fresh核未学7/GP≥4000/SP真实值；不重复学习3。

当前`skill_learning_session._learning_entity:173`、`run_target_learning:282`、`counter_learning_assets.current:99/entry:148`均限定057，NPC267只证057；没有本轮已证111同服务。现057→111 NPC283 choice2证据不证明可逆。**地图是阻止直接执行的确定前件。**

可推进的现有玩家操作候选是slot2一次正常普通8593回城（已有合法源），用于7的返城前件；这不是另造新材料/地图功能。`return_scroll_profiles.py`明确目的地为服务器saved_return_zone且失败可消费；历史slot0 T1170 111→057不能充当slot2目的地承诺。复用`test_return_scroll_live.py:120–175`原85/B0/66/68和`verify_receipt`、现正常物品页面及root transition；新真实66若不是057，完整留证/正常退出并停止，不探新门、不再回城。新完整entry还须保留六宠raw、8326和所有资产；不以回城包出现代替完整资产证明。

## 既有实现与最小下一批

`gateway/skill_learning_family.py:42`及profiles已经给7；T703正常浏览器family-7合成证据已在库。无需新增provider、API或学习session机制。`tests/browser/test_learning_playable_live.py:231,259`仅允许3/4/8与4+8组合；3才接完整raw helper/硬刷新，不能让7掉入旧较弱4/8支路。`counter_learning_assets.py:40,138,187,200,218`把NEW_SKILL、profile(3)、expected.skill固定3，且只057：应有限闭合3/7参数，旧3默认保持，拒bool/其它技能/组合，保留4000/0费用、完整owner66/BD/75/68、六原67和46双捕获规则。它并非任意地图/技能资产框架，不能直接删除057或把学习前回城的85当学习交易放行。

建议root冻结**“slot2返城前件与单7首次学习”一个有限下批合同**，将返城结果独立验收与学习明确分段：fresh已057就不回城；fresh111最多一次合法8593，完整确认057并独立封存新前像后才能进入单7。若为最小改动先独立完成返城并正常退出，随后原学习driver已有登录栈可直接复用；不要为强行同一次登录再造认证/驱动框架。是否同次OwnedSession衔接由root合同选定，不能暗改当前run的登录假设。

文件分工只需既有`test_learning_playable_live.py`、`test_learning_playable_live_driver.py`、`counter_learning_assets.py`及`test_counter_learning_assets.py`、任务/独占var。root拥有返城外壳/完整资产过渡、所有权/加载/租约/正常关闭、真实原包复核以及之后所选保存；必要返城helper差分须另明确归属，不随意改通用守卫。有限检查包括7完整四证、已有7/错49/费用/部分不续、六宠/owner/raw保护、取消和硬刷新0POST、完成态一次resync；保留3/4/8与旧2，不升级或施放7。

所选保存可沿T1364全技能/GP/SP五列固定查询与纯expected构造，新增7后历史五技能变六，原总行6（含主人行）将为7，必须来自未来实际完整记录，不能现在填假后像。无需当前执行查询。

## 本次纯检查与界限

`check.py`只读取具名归档，核T700路径/T703SHA与唯一配置、真实856完整资格、普通8593源；纯`SkillLearningIntent`以明确synthetic请求重放46/BE/49得到7lv0/0点，示例A6实例6仅codec例子不是实际NPC。`check-01.log`首轮通过；不模拟A7/session/root归属、不证明实际7学习/保存或返城落点。所有来源与产物SHA在`sources.json`/`SHA256.json`。已完成有限盘点，停止待root决策。
