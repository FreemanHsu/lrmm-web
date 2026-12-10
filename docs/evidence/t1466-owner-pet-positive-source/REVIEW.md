# T1466：主人强击术2/lv7 → 本人已活动宠

基线 `314f9557eaeb1f5c7a88a8c7bc85581cb2b053d7`。仅离线研究，未实现/施放/召唤/读取现场；产物仅本目录。结论：**原协议与已归档代码足以闭合一个独立的“主人2lv7对自有活动宠”操作，终态最多是 `result_observed`（匹配99成功与主人相邻60MP消费），不能称宠效果持续已确认。** 当前历史slot0的2lv7和543只作首代表背景，必须由root fresh重核；不为本任务召唤或重放已完成操作。

## 原协议与准入

- 原client `0041cc33–0041ccf2`：主人98请求固定11B：`98 03 02 active_slot:u8 owner_entity:u16LE private_identity:5B`。slot仅0..2；entity是主人实体，不是543/resource、口袋槽、pet generation或serial。最后5B由同一个已鉴权GameClient私有取得，不进入HTTP/SSE/raw公开记录。99只容纳10位目标id，产品仍限0..1023，不因98有16位而扩大。
- T709的`0041cc68–0041cced`原字节核同，client比较自己的三个宠对象时使用主人私有身份；服务端`HZC_Request_Use_Skill@080dfee0`对target0..3执行CheckClientInfo。`XHERO::UseSkill@080b3ae8–080b3b53`按主人实体×0x1da90+槽×0x554定位宠物，必须存在、非state1、同图、主人连接状态4；前置可静默返回，没有99保证。
- `GetBattleRelation@08079d90–08079e02`：主人kind3→同owner宠kind0..2是relation2，不是self relation0。原skill2 property偏移44完整44B，两mask均`t1110000`，第三数字允许relation2。rangeClass0、positive1、effect2、effectingStat0。允许关系不能等价为全部目标已准入。
- `CallSkill@0807c13a–0807c182`与目标`chkPrecondSkillToBeApplied@08092040–0809208e`检查同图、存活、资源运行表+0x80禁止位；该位的配置列名及543当前值在本次证据中仍未闭合。不能宣称543绝对不会被拒；客户端可保守列正常完整存活宠，服务端保留最终拒绝权。无必要为此扫描全表/新查账号。
- 主人与目标当前权威静止，完整owner_pet_context、entry代次、目标slot/generation/resource/level均匹配；距离是主人cell→该目标cell，切比雪夫≤8（包含8）。`0807c271–0807c2c0`另调用地图/原射线检查；网页距离门不冒充射线算法，禁止自动走近。主人同cell并不免除目标完整性与归属。

## 固定成本、冷却与配置来源

T692 data偏移208：`ff02073c08003c009411000094110000`，解为skill2、lv7、60MP、maxDistance8、range0、requireSP60、duration4500ms、coolTime4500ms。requireSP是学习/分配阈值，不是本次施法再扣60SP，也不是要求fresh未分配SP≥60。只消费主人MP；不扣宠MP、GP、物品。

现`self_effect_profiles.py`信任T697历史已核配置，报告SHA `802a92c73ea13eda63fe54f83ef273e8c39d05dd66b53b7b4e3bd440d968c9bb`。本次核其唯一2lv7完整33列与两mask/行数，和原候选一致；不执行新SQL，不声称今日运行内存已再核。新目标provider可复用这个精确已信任行并独立投影`target=own_active_pet`，不能直接复用旧self能力授权或由HTTP给profile。

主人共享冷却，不能按宠槽开独立CD，也不能借PetPositive的宠物CD。原`0807c2c0`按caster3跳`0807cee7`写主人冷却，再进入共同公式；0/14或未决不退款、不重发。原基础成功函数skill2 `0804de40`返回100，但共同公式有修正与随机，不能声称必成功。4500ms持续只作配置说明，不建立网页宠效果倒计时。

## 原结果与为何不能套self三证

99严格8B：`99 packed:u16LE result:u8 skill:u16LE unused:u16`，packed=`(3<<13)|(target_slot<<10)|owner_entity`。必须caster3、skill2、冻结目标槽、主人id全部匹配；无level、generation、事务号或caster实体字段。最后2B不作为强度/伤害/剩余CD读取。请求唯一性和同连接/epoch/world/entry/target generation连续性由会话提供。

9A为11B，source=`3<<13|owner_entity`、target=`target_slot<<13|owner_entity`，各保留13位id，另有result/skill/level；广播排除施放者，不能要求own9A或拿旁观广播补确认。原成功主链在效果处理后经`0807ca02`给主人SetAsyncSTS(11)发MP，再`0807c77b–0807c7d3`发99，再9A广播。模型仍可接有限两证双序；实际验收保留真实有序原包，不改写顺序。

`ApplySkillEffectiveTime@0807acb0–0807ae68`的宠分支（acf1–adbf）确实选到该活动宠的内部effect槽；GetEffectValue后比较旧expiry与tick+duration，旧更长则返回0，不重写，否则写active/expiry/value/skill/level/effect。它是内存槽，不是PetView字段；该分支没有SetAsyncSTS、BC、BD或发送调用。T692的两次Apply调用不能转化为两次网页效果开始。

`CallSkill@0807c88a–0807c8d5`明确仅应用返回真且**target kind3**才调用SendStartEffectSkillPacket。因此本操作没有可要求的宠45开始。这里限定这条开始路径，不宣称整个协议45只存在hero（已有monster结束45原证）。本窗的expiry比较是静态内存逻辑；本次没有补查宠expired内存清槽/自然结束完整路径，也没有真实清槽或生命周期观测，不能推断有/无某种宠结束包；当前产品没有完整宠效果表，收到意外包也不应伪补当前状态。

建议新pure终态只对 matching99(1)+主人相邻权威恰扣60 成立 `result_observed`，`effect_observed=false`。每笔owner MP的前值须来自真实写前及逐BD/BC重放，回复可以推进基线，不能把最终净差当消费；第二次/错误下降为冲突。目标或其它宠MP、主人45、恢复66/67、动画均不能补证。

最小首批可保守处理非1：无成功/消费前缀则unconfirmed，有矛盾或已消费则conflict，沿一次既有恢复/零重发。若root希望公开failed/rejected/resisted分类，须按**主人**原早退分支分别冻结；不能照搬宠18的result9，也不能因为有14就假定无消费。当前SelfEffect本来就是非1保守未知，本批无需为取得一个成功入口额外开放所有失败语义。

## 宠属性与恢复可观察的真实边界

1. 2的即时伤害/恢复函数未覆写，默认-1经共同formula归零；effectingStat0且本分支仅写内部effect槽。**不能等待或制造“强击目标BC/BD”作为第三证，也不能要求攻击字段立即增加。** 本次原窗没有给出强度映射/战斗伤害收益，不能按名称反算攻击加成。
2. 实际BC仍能给14个u16属性+synergy；BD给一项，PetLifecycle/PetView可以逐包完整还原、保护origin/generation。它们没有原因/请求id，不能仅因时间靠近就说变化由强击造成。既有PetHeal的仅HP/MP更新门不是强击效果模型；本批保留非vital字段严格一致，若出现真实非vital/synergy变化应留完整原包停止，不为“可能强化”通配归一。
3. 原67的120B包含14stats、budget、装备/时效等，没有宠持续effect表；66中的effect表属于主人，不能当宠表。重登入图可证明新当前宠资产/属性，无法证明旧2持续、自然结束、覆盖或保存，也不得补旧收据ACK。
4. 自然HP/MP仍按当前原BD/BC逐变核，记录全部前后值；跨entry回退债务不豁免、不洗白。首代表无需移动、召唤、召回、吃药或故意制造低MP；若自然观察/恢复触发现有未决债，操作事实与后续失败分开保留，不能刷成功。

## 可实施的有限接口与验收合同建议

- 新独立kind（建议`owner_pet_strike`），固定2lv7；首代表543不是新的宠caster能力，也不要求目标具有skill2/18。产品目标可为当前正常自有active0..2，是否暂限543由root明确作为首批产品范围；不得据resource自动替换某个实例。
- 优先扩现PetHealSession所在主人skill所有权链：共享`skill_intent/skill_context/skill_requests/skill_rx_seq/skill_cooldown_until`与所有业务锁，沿其实际写锁guard、owner宠before/after成功apply、entry/reset/history/一次恢复。不在PetPositiveSession开第二个主人技能owner。纯模型借SelfEffect相邻MP算法和PetPositiveOther的无45结果边界，但不直接实例化其固定caster0..2/skill18/cost16。
- root最终指定新endpoint `owner-pet-positive`，HTTP维持 `{epoch,request_id,expected,target}`；expected固定skill2/level7及预览主人MP，target六字段沿已审Other形状 `{kind,id,entry_generation,generation,resource,level}`，kind为active0..2、id必须等于当前主人entity；会话私有冻结同一身份。私有identity、CD/profile只从可信当前会话内取，HTTP的id仅竞争/身份守卫，绝非任意远端目标权限。实际write前再核技能、MP、完整宠、真实静止位置及共享锁；写前任何换代/召回/死亡/位置污染零98。
- 正常I入口选择2→自有活动宠→真实目标/60MP/共享CD预览→本地取消零POST→一次确认。成功文字只说“收到成功回复，主人消耗60MP；目标当前效果未证”；不播旧self效果/绿回避，不新增假图标/倒计时。已发后不可本地取消退款；历史只展示不重发。
- 有意义离线检查：三槽固定codec与私有身份来源；99错slot/caster/skill/id及旧generation；主人MP/宠MP分离；自然增益后恰扣60、错误/二次扣费；缺99/缺MP/45不能补证；queued写前换代零发送；旧self三证及PetHeal旧路径保持；共享ID/CD/业务锁两个方向；恢复保留原未决与候选全资产。
- root实际验收仅fresh已学2lv7/MP≥60/owner与543目标完整在场且静止，取消一次、唯一施放，实际MP/99/SSE与完整资产核、正常关闭；未知不重发。root另行制定是否一次完成态恢复，恢复比较不得因本操作扩大HPMP容差。原Windows表现、效果强度/结束/覆盖/长期保存均仍独立未验收。

## 本轮检查与原pins

`check.py`/`check01.log`核37个归档代码窗的长度及SHA、2lv7原行/property、T697唯一完整行及固定SHA、6个明确synthetic99、3个真实SelfEffect拒把宠目标当self的检查。没有凭据/真实98 fixture；没有读取原EXE/ELF/MYD或重新反汇编，本轮来源等级是**已有原字节档案重算核同**，不是重新认证原服务器文件。原已认证client/server/ASM pins及精确VA/hex/窗口SHA在`source-evidence.json`；当前使用文件逐SHA在`source-pins.json`。检查首轮通过，无游戏或产品失败生成；没有全默认/浏览器验证。
