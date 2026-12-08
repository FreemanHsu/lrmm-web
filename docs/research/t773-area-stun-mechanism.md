# T773 · 11/lv1群体昏迷有限可实施契约

2026-12-09；受托基线a8442cb，root同时推进生产，本调查不依赖其未提交修改。已读CURRENT、CONTRACTS技能段、T734/T737/T739/T742、现有monster_stun、skill_cast及skill_packet_capture。只做离线原件阅读与本报告/复核工具/专属var写入，无网络、API、SQL、Chrome、配置、缓存、原目录写入、游戏操作或git提交。**已足够分派固定11/lv1的codec、UI与共享会话实现；不再扩动画或其它技能。未执行实服，下面的成功/空列表/抵挡均为静态契约，非真实样本。**

## 实施结论与固定条件

技能ID确为11，原skillinfo原文“群体昏迷术”“使对象周边的敌人陷入昏迷状态”；不是技能9，也不是在空地指定坐标。使用现有地图实体选择入口，选当前kind4怪物为中心，预览后发送一次固定98。成功确认必须换成**相邻本人MP扣110＋与本次源、中心、技能11/lv1匹配的95**；成功路径没有本人99，也没有9A。逐目标状态与整次施放收据分开。

|字段|11/lv1静态候选|限制|
|---|---:|---|
|consumedMp / requireSP|110 / 20|施放只扣MP；20为该级累计SP门槛|
|maxTargetDistance / targetRange|4 / 4|中心距本人切比雪夫距离≤4；周边收集规则见下文|
|continuityTime / coolTime|4500 / 6000ms|共享角色CD；不得本地到时清状态|
|targetRangeClass / positiveEffect|1 / 0|区域负向路径|
|effectIndex / effectingStat / maxLevel|4 / 0 / 1|与单体4共用效果槽4，但保存技能号11|
|targetClass / pkTargetClass|`t0000001` / `t0000111`|按关系筛选，不能据中心kind4断言列表全是怪物|

固定当前配置查询沿T739/T752既有20列schema，只将两个skill条件改11、level改1、第二mask改`t0000111`，唯一行COUNT及NULL/长度/BINARY比较保持。预期：

```json
[11,1,110,4,4,20,4500,6000,11,1,0,4,0,1,8,1,8,1,1,1]
```

此处调查仅复核原MYD，不等于当前运行配置。收束时root已同步：固定20字段查询全部相等、console正常退出、source稳定，证据`var/t774-area-stun-config-01.json`，无需再查；本代理未执行或代审该SQL。T734历史4A与root复核T747 relogged/final_assets均见arlen1707已学11/lv1/allocated_sp20；新发送仍须fresh完整4A、当前MP/HP/位置/地图/实体代际，不能把历史快照直接当当前权限。

## 入口、98与前置

原客户端实体目标sender `0041cbc0`，构造98的窗口`0041cc33–0041cced`；服务端`080dfee0`顺序读caster/skill/target kind/id/5B身份尾。kind4在`080dffb1`仅核id≤1023，然后走角色UseSkill，不检查该身份尾。可以沿既有规范化尾编码：

```text
98 03 0b 04 <monster_id:u16LE> 00 00 00 00 00
```

固定11B，无HTTP raw/等级字段/坐标或目标数组。零尾是kind4忽略字段的规范化写法，非声称原客户端写零。客户端选择不消耗；取消发送前预览零POST；一次确认唯一request_id与唯一98。

`XHERO::UseSkill@080b39a0`在kind4路径`080b3bd5–080b3c22`按当前地图取活怪物。无效/死亡目标可静默返回无99。`chkPrecondToUseSkill@080a37a0`复用存活/禁用状态、已学等级、MP与共享CD，已证2缺MP、4冷却、6状态限制、9未学/无有效等级。共同CallSkill继续核中心关系、目标可受技能、地图/射线、距4；没有额外“人物必须15级”等施放条件证据。网页的主人权威静止、目标静止、共享请求锁、资产/NPC/移动/战斗互斥沿既有门禁，明确属于有限可用边界，不说成原版全部规则。

`0807cee7`写共享冷却，之后`0807c35a`作一次共同随机判定。11成功公式绑定`0804d4ef→0804df60`，基础100；共同公式仍有修正/随机，不能承诺必成功。skill11没有即时damage/recovery函数覆盖，默认−1经`0804e650`归零；不期待HP BD，不展示“造成0伤害”。

## 区域对象与逐目标结果

`0807c437–0807c474`把**选中目标**的st_SkillVariables和targetRange4传给`GetTargetCreatureList@0807afa0`，不是以本人为中心。`0807afea–0807b00d`取中心当前x/y，`X_ZONE::GetCreature@080d0a60`搜索周边分区；kind4坐标比较在`080d0cb0–080d0cdb`为：

```text
cx - 4 <= x < cx + 4
cy - 4 <= y < cy + 4
```

即整数坐标半开8×8框；不是半径4圆，也不是含双端的9×9方框。网页可以说明范围，以95名单为唯一实际对象来源；不从预览几何生成成功对象。地图边缘/分区边界实测仍欠，不以这个框替代原分区收集实现。

收集循环枚举kind0..4，逐个GetCreatureInfo、可受技能前置、CheckPKAble、GetBattleRelation和target/pk mask；普通怪物关系6可通过两个mask。副目标不复用中心至本人的距4/射线检查；列表里未出现某对象不证明“拒绝”，它可能未通过收集、前置或已经变化。不能把未出现的对象补成失败结果。原`0807b29e–0807b2b4`有计数>99后转下一个kind逻辑，计数并不重置，也不是一个简单全局100截断；本任务不建立“最多100”的codec规则。重复目标的正常出现尚无样本；网页若拒绝重复，须标防御限制而不是原协议规定。

每个候选在`ApplyDamageToMutipleCreatures@0807b350`再检查可受技能并调用BreakSkillBlock。失败者可能被跳过无记录；有记录的已证结果只有：

- `1`：通过逐目标阻挡，调用ApplySkillEffectiveTime；启动原客户端技能状态指示，但不保证刷新到完整4500ms。
- `14`：BreakSkillBlock失败（`0807b664–0807b675`），不应用昏迷，仍在95列表中；整次MP照扣。
- `0`：记录初始化曾为0，但正常append前已写1或14。本次11路径没有行0正常返回的证据，保留未知，不解释为“未命中”。

效果槽共用T734的`ApplySkillEffectiveTime@0807acb0`：kind4在`0807ae27–0807ae63`定位同一个effect4槽；`0807ad71–0807ad80`比较旧expiry与当前tick+duration，旧值更大则返回0，完全不覆盖；否则`0807ad90`后写新expiry及skill/level/effect。调用者`0807b5ad`接收返回值，`0807b5b2`存临时结构effect-applied位（入链后node+0xd），接着`0807b5b8`无条件写result1。**这个bool不传95**，writer取的是node+0xe且重复两次。因此95行1不证明覆盖/续时，4与11的交叉覆盖继续排队，不为实现正常首次施放先深挖。首批可避免已观察活动4/11的对象范围，未知仍须明确为未知，不能宣称无旧槽。

## 95精确格式与安全捕获

server writer `080cfe80–080cffa9`和client reader `004103c0–00410609`双向一致；总长严格`12+6*N`，所有多字节little-endian。

|全包offset|宽度|含义|
|---:|---:|---|
|0|1|`95`|
|1|2|source packed=`kind<<13 \| entity_id`，id13位|
|3|1|中心target kind，独立字节|
|4|2|中心target id，独立u16，不是packed99布局|
|6|1|整次raw_result|
|7|2|skill，当前限定11|
|9|1|level，当前限定1|
|10|2|N|
|12+6i|1|第i目标raw_result|
|13+6i|2|第i目标packed=`kind<<13 \| entity_id`|
|15+6i|2|value，本技能不公开、不当伤害|
|17+6i|1|同一个raw_result再次写入|

`080cff51`与`080cff8b`确实都读list node+0xe，末字节不是等级、effect、bool或第二次随机结果。95中source/逐目标id使用13位，与99的10位不同；中心本次kind4仍应匹配允许的0..1023。解析结构可以保留kind0..4/13位id，但应用只限本次可信机制与已知实体代际。

value与记录其它字节确有初始化：`0807b457`清dword、`0807b475/0807b48b`清word、`0807b483/0807b4a0`清byte；append前`0807b5b8`写result1或`0807b667`写14，writer两次读取相同结果。11默认即时值为0，value正常应为0；依然建议`skill_capture`的95分支严格先解析，再将每个`15+6i`起2B清零，reason标“该技能未公开value语义”，不要误称这条已证记录未初始化。99拒绝尾仍沿原未初始化清零规则。未知opcode/畸形长度不整包dump；未知结果保留结构化raw_result与脱敏value，禁止因此暴露其它字节。

## 正常95、拒绝99与确认边界

共同CallSkill在`0807c765`按rangeClass非0跳`0807c8d5`，跳过单体99/9A构造。MP路径`0807c677→0807ca02`先SetAsyncSTS(11)，后构造95；`0807c961`向周边广播传exclude=-1，施法者在正常可见范围内也收到。UseSkill的`080b3a7d`检测CallSkill返回1后不会补99。

|情况|包/扣费|网页含义|
|---|---|---|
|正常总result1，含行1/14|MP−110＋95，总result1；各行独立|确认施放已处理；行1标服务器成功指示，行14单列抵挡，不断言新槽写入|
|总result1，N=0|空列表仍走MP扣费和95，静态可达|确认“施放已处理，服务器返回0个对象”，不展示群体成功|
|共同公式0|先占CD，早于MP/区域应用；wrapper返回99(0)|保守未确认/同步，不自动补发|
|前置早退2..8或9等|wrapper `080b3a87–080b3ad6`发99；中心失效可能无99|复用已证明确拒绝分类；9/未知/缺证恢复，任何尾都不解释|
|95总14、行0/其它未知、重复字段不等|固定11区域路径未证|不猜结果，不把整组标成功，保留脱敏诊断与未确认|
|缺MP或缺95、发送不明、中心换代、断线|可能已有真实消耗|只恢复权威状态、不重放、不退款、不以重登补旧ACK|

确认谓词：唯一共享pending；发送前RX屏障；同client/world/zone/epoch；当前自有source kind3/id；固定11/lv1；中心kind4/id与冻结target generation；严格完整95且总result1；相邻权威MP下降110（复用自然增长基线）。不要求95名单含中心、不要求所有行1，也不要求等待每只45才确认施放。收到95与收到MP可任意顺序。真实样本验证顺序，不把静态原调用顺序当网络唯一顺序。

## 45结束、恢复与最小接线

共用效果槽4内保存skill=11。`XMOB::ComSkillEffectTime@080c2da0`到期发送`45 04 id:u16 01 count (skill,effect)*`，正常11结束对为**(11,4)**；`0040d4f3–0040d54b`原客户端按第一个skill清状态。不能用effect4把单体4、群体11两者都清掉。覆盖保留旧skill时可能收到旧(4,4)，是既有覆盖欠项，不靠本地4500ms补11结束。

继续`complete=false`的怪物观察模型。root收束决定：11仅新增“服务器成功指示/未完整状态”及独立45结束观察，**不直接增加active_skills11、不重置时长**；这比原显示位更保守，避免把成功指示当新槽生效。原active_skills4及其已验流程保持。以独立skill11观察标记实现即可，不需要重构完整状态系统。同网关刷新恢复已观察状态，新连接/入图/移除/换代清为未知。每行成功仅应用于接收时可明确归属的当前实体；建议发送时冻结当前可见怪物的key/resource/generation集合，以隔离pending期间同id重用。未知/新出现目标仍在收据保留“服务器返回但未归属”，不得凭id制造实体或认领新代。中心失效可封闭整个确认；副目标失效只丢该对象投影，不把未归属目标补成失败。该关联策略是网页保守限制，95本身无generation/事务ID。

建议新增固定`/api/skill/area-stun`，body沿现有`{epoch,request_id,expected:{skill:11,level:1,mp},target:{key,resource,entry_generation}}`；私有sender固定11；新增精确可信profile与一个AreaStun纯意图，沿现有共享skill_intent/context/request表/锁/CD/恢复链。public收据`kind=area_stun`、中心target、mp_observed、area_observed、status、raw_result与有序results（kind/id/raw_result及可选可信target归属），不含value/damage/raw。95开始观察与最终MP双证收据可独立；列表里的14/未知绝不从header1继承成功。

不新增每目标HTTP请求、前端目标数组或通用技能schema。9A与其它人的95当前只脱敏诊断，不确认本pending；远端状态另排队。UI复用正常I/快捷栏/地图目标/预览取消/确认流程，写明110MP、共享6秒CD、配置4.5秒、逐目标服务器结果，空列表与部分抵挡可见。选择/刷新/恢复不发98。

## 下一次真实样本与归档

root先核固定20字段并取fresh11lv1，再沿共享OwnedSession/目标准备工具，一次正常地图目标流程：预览/取消零请求、确认唯一98、110MP与完整95；尽量当前可见至少两只普通怪物，但不把“必须两只”设为重试消耗循环。按实际95逐行核所有行1对象当前代际及对应(11,4)自然45，若仅一只则只记单次区域协议实证，多目标实测欠项保留。随后一次正常恢复：本人资产/已学技能核对、零98重放、新怪物观察未知、正常退出。包捕获先加95结构化脱敏白名单，不能以旧capture“不含95”证明服务器没发。

单次实际成功只验本样本；随机0、行14、空列表、其它kind/PK、区域边界、覆盖、未决切点、Windows表现仍是验收欠项，不为追齐停止新增覆盖。

复核工具：`python3 -B tools/research_area_stun.py > var/t773-research/source-contract.json`。默认服务端在root已建立的持久`var/research-sources`；另支持`--source-dir`、`--server`、`--server-asm`、`--client`、`--client-asm`、`--root-image`，不依赖tmp。输出包含25个窗口原机器码/独立SHA/反汇编、两条原MYD、skillinfo原行，离线重跑成功。归档SHA256：`4ff6fc739cba8f03b3d06d5a8889c3c2d6713551b3da2d179acb3c7a156d10f7`。root验收后应将此唯一专属var归档到持久evidence再清理，不能仅保留报告链接。

|原件|整文件SHA256|
|---|---|
|MixMaster.exe|`666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`|
|client-disassembly.txt|`baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e`|
|ZoneServer|`5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`|
|ZoneServer.asm|`dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea`|

静态data offset912/16B：`ff0b016e040414009411000070170000`，SHA `0448f5a7cf7848947eae3f62d68cc2b8b61d23f1fe0a77f26a380fdf193e7665`；property offset440/52B及其SHA `1784ec0f2f18022ca93ab1b3dd40fb61e2dd1f3f74bb38b61accefe51d64c649`已复核T734原档。没有修改既有单体证据，也没有重复其真实验证。初次宽文本检索输出过多，已改按VA有界摘录，未导致外部或产品操作。
