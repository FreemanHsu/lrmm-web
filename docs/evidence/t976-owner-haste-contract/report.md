# T976 · 29 急行术本人有限合同

基线 `1c13a2a6f3e2d80fd59077cba2202d144b79c713`，2026-12-09。原技能名是“急行术”；本任务对应用户所称“疾行术”。仅离线研究；无连接配置、凭据、网络、SQL执行、浏览器、进程、实服或仓库修改。适用祖先与repo/docs/gateway、资料目录未发现AGENTS.md。已读CONTRACTS当前有效索引和T961/T959。

结论：可沿既有self_effect本人三证机制实施，但必须独立29精确候选/可信配置源；首批空槽门是 **11和14**，不是28的12和13。移动预算已有BC→world→speed→simulation权威接线，不应新增客户端效果倍率或本地到期恢复。当前配置、fresh角色等级/MP/效果与实服均由root另核，本报告没有施放许可。

## 精确原配置

Property偏移1260，44字节完整原块：`skillIndex=29,name=急行术,targetClass=t1111110,pkTargetClass=t1111110,targetRangeClass=0,positiveEffect=2,effectIndex=14,effectingStat=0,maxLevel=2,upgradeType=3,rquireUpdateType=0,learningGold=10000,learningSP=0`。

|等级|Data偏移|MP|最大距离/范围|累计SP门槛|名义持续ms|共享冷却ms|
|---|---:|---:|---|---:|---:|---:|
|1|2176|50|8 / 0|30|360000|15000|
|2|2192|70|8 / 0|65|480000|25000|

Data各16B按`<6BHII`独立解码。不是从28套公式，两个等级有独立原记录。requireSP为累计分配门槛，施放不消费SP。历史29lv2/allocated65仅选候选线索，本任务不据历史授权。fresh完整唯一已学29行才能决定当前等级，不私自学习/分配。

原四技能表由既有只读ext镜像中的固定S_Data四文件读取；未读任何连接/账号/凭据文件。文件SHA、原块hex/hash均在source。原客户端skillinfo.sct解密后第29行：`29 急行术 2 300 301 ... 使对方在一定时间内的移动速度提高`；只取这一行，未扩表现研究。原300/301表现未实现/未验收，不能借28的290/291/292。

source.deployment_query提供**未执行**的固定25列SELECT及expected：正好两行按level排序；每级Data COUNT1、Property COUNT1、Data总COUNT2；LIMIT3溢出哨兵；mask长度8且BINARY精确相同；NULL转−1。名称未列入当前DB核验列；不能宣称现库名称已核。数据库匹配仍不证明runtime内存、fresh状态或实服成功。

## 身份、互斥与有限边界

普通/PK mask均t1111110；原GetBattleRelation本人返回关系0，自宠关系1/2，普通怪6。只有本人0属于本批：距离0，target kind3/own entity，实体仍限0..1023以匹配99的10位ID。原关系窗口server asm 53320–53421 / VA8079d90–8079efb，mask分支55561–55622、56407–56414。

本人slot基址在wrapper +0x189c8，stride16。ApplySkillEffectiveTime对effect14跳807ae68，检查wrapper +0x18a78即slot11 active；有占用时把slot11 expiry(+18a7c)和slot14 expiry(+18aac)设为当前tick并返回false。effect11的807aea5反向检查slot14并同样把两expiry设为当前tick；后续服务器扫描才清状态/发结束45。对应XHERO子对象偏移需减0x6c：slot11 +18a0c、slot14 +18a3c。证据server asm 54395–54543；不能把这两地址误读成28的12/13。

共同同槽规则807ad71：旧expiry大于候选expiry则返回false，不发送新的效果开始；可能有99结果1但没有开始45。首批应要求完整fresh效果快照，任何skill占11或14均拒绝，不只排skill26或29；非法/重复结构拒绝。槽12/13不与29构成此对抵消，不应机械封禁它们。首次实际流程可以另外选择其它效果也为空的简单前像，但这不是原规则。

## 98/99/45与66

本人请求严格11B：`98 03 1d 03 <ownerEntity:u16LE> <privateUID:u32LE> <privateCharacterSlot:u8>`。level/effect/duration/位置/速度不在请求中，尾5B只能由当前已鉴权GameClient本人私有身份取得，不接HTTP注入、不归档真实私有尾。原sender客户端39352–39444 / VA41cbc0–41cd35；服务身份检查160320–160438 / VA80dfee0–80e00b5。

公共意图保持`/api/skill/self-effect`、`{epoch,request_id,expected:{skill:29,level:<fresh>,mp:<fresh>}}`，kind=self_effect，固定本人，I/F1仅选择/预览，取消零发送，确认唯一98。继续共享锁、CD、写前同epoch/client/world/zone/entry_generation/角色身份/HP/MP/已学/完整效果重核及写后RX屏障。不得另造发送会话。

三项独立写后证据才confirmed：相邻本人BD/BC stat11下降该级MP成本；匹配99 caster3/target3/本entity/skill29/raw1；同代本人45 action0最终effect14为skill29。99无level/request_id，45无caster/level/duration，靠唯一当前意图归属。99严格8B的opaque尾不得解释成速度/伤害/剩余时长。原29成功基函数100（server2135–2140，VA804dfe0），不等于所有共同随机/修正路径保证必成。result0/14等保持既有保守语义，不能猜退款或自动重试。

45结束action1只改变当前效果；先结束后迟MP补齐仅完成历史收据，不能重开状态。66完整尾是当前active skill/effect列表，新连接仅据它恢复当前状态，绝不能补旧MP/99/开始45或重发。66没有剩余时间。原完整尾server112697–112780；客户端16082–16146；45客户端18073–18210，server开始53221–53270、结束111289–111399。

## 移动预算的真实变化和恢复

29专属dispatch：server1281–1282（804d49c）指向success804dfe0；server1353–1354（804d74e）指向Moveup804e340。Moveup在2487–2496读取等级并乘VA8127bb4的float32 `0.25`，等级1/2ratio精确0.25/0.5。默认CallPESkill数学函数2515–2535把输入基础值乘ratio后向零截断；这里没有28的攻击间隔加速换算。

Refresh移动段111010–111039先取基础budget `XHERO+4c`为B，并令当前budget `+1aed9=B`；非零装备百分比字段+1af16时按B乘百分比/100截断写入当前预算。effect14活跃时111178–111199调用CallPESkill，传入的仍是B，增加`trunc(B*0.25*level)`；随后处理effect11减量（111156–111177）。字段写回实际是u8，加减可能发生字节截断，然后最终将0改1、大于31改31（111036–111039、111065–111070）。因此不要把任意输入泛化成无溢出的数学clamp。正常无装备/其它修正且B=5时，lv1为6，lv2为7；这仅原算法示例，不是当前角色实测或固定必得速度。

成功开始链已闭合：XHERO::UseSkill的CallSkill返回1，且Property positiveEffect=2，跳80b3c27，然后目标本人Refresh@80b3c4e和SendRefreshSTS@80b3c5f（server112200–112315）。33B `BC 03 stats[14]:u16 free_points:u16 budget:u8`的最后一字节来自+1aed9（90821–90883）。普通Move亦使用该字段（94977–94985）。原客户端BC03读取14属性、free points和末字节，调用418670（2777–2814），该setter同时写stored +E1并转450540写runtime +AC（33231–33234、118980–118982）。**不从45计算速度。**

到期ComSkillEffectTime逐16槽清active/expiry，发action1 45，再Refresh和SendRefreshSTS（111289–111399）。恢复的是当时全部基础/装备/其它效果重新计算所得预算，不保证等于施放前某个缓存值，更不能本地硬恢复5。若BC未到，客户端继续保留最后权威预算，不能凭45结束造一份BC。

新66预算路径独立于effect尾：MakeHeroPacketData将+1aed9存record[50]（112629–112631）；客户端40c353载106B结构，41b7f0内从local record+50调用418670（37741–37744），效果尾另填active槽。网页gateway/entry.py:57同样取record[50]；standalone.py:797–807接BC更新world.player和latest并emit player_stats/speed；world-player.js:383把该slot预算写入budget/storedBudget。刷新与新入图沿现路径即可，不复制移动模型。speed事件本身不充当技能三证之一；实服可额外核BC预算及当前世界/UI一致作为移动功能验收。

## 最小公共改动建议

1. 独立owner_haste候选两级、positive2/effect14/blocked_slots=(11,14)，独立已核provider绑定root当前配置证据；不扩owner_speed_verified，否则会把旧28许可误授29。七字段session_parameters沿原结构；未知/0/3级、bool等拒绝。
2. self_effect_candidates固定集合增加29并按族分派candidate/slot guard；skill_cast.self_effect_request白名单明确加29；standalone可信provider显式29支路。现SelfEffect与SelfEvasionSession已经走统一selector，一般无需复制/重写会话。
3. self-evasion-ui精确29两级参数/effect14、cap上限27→29、收据白名单、槽11/14门和名称/分钟显示；quickbar/world-player公共可用性路由由root检查。28规则原样保留；300/301表现留独立任务。
4. 不需增加HTTP字段、新opcode、新speed倍率或客户端到期计时器。首批正常静止本人施放保持现守卫；移动施法、目标宠/他人、抵消/同槽覆盖均未纳入。
5. 有限离线覆盖两级配置/未核禁用、11或14任意skill占用拒绝、旧28槽门不漂移、MP自然回复与三证各顺序、缺45、旧epoch、结束先到、66只恢复、取消零98、BC改变预算及结束/新66按权威恢复。主线无需重放旧28/9/10实服。

## 未知与停止点

当前DB/runtime/fresh已学行、MP、完整效果槽与资产未由本研究核验；root另负责。真实29施放、实际BC预算、刷新/重连状态、自然结束45+BC、精确时长、移动路程/节奏、Windows/音画、存档长期性、结果0/14、对抗抵消和覆盖都未实测。原名义6/8分钟不提供本地倒计时授权。现T968的28结束证据不能冒充29。模型/codec离线成功不等于新技能已可玩或实服成功。

## 可复现交付

`/private/tmp/t976-exclusive/{probe.py,source.json,report.md,manifest.json}`。`python3 -B /private/tmp/t976-exclusive/probe.py`重新读取四个固定原源、固定四技能表与单一脚本行、有限窗口，验证source的全部原源内容（公共实现引用单独报告漂移），并验证两级记录、256种合成99以及合成45开始/结束/66恢复。37窗口逐行保存原asm绝对行号、VA、原机器码SHA；常量只记VA/hex而无虚构代码行。source引用公共文件SHA是研究时工作树快照，后续root修改这些被引用文件会被probe报告为working_reference_drift，不使原源复核失败；需与此基线版本对照，不据新实现漂移改原证据。

source SHA256：`15149bca7bedf749a1ee11ed6be20d6c543bc94fc6aac7d886d77913374ab4bc`。
客户端PE：`666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`。
服务ELF：`5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`。
客户端asm：`baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e`。
服务asm：`dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea`。

研究到此收束，无公共实现/额外功能研究。
