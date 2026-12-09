# T999 · 主人25解毒术，本人／自有出战宠有限原合同

**编号勘误：主人解毒术是十进制25（wire `0x19`），不是17。十进制17（wire `0x11`）是宠物治愈术；`0x17`则是十进制23施毒术。** 原任务标注17已由root纠正为25。本报告只研究25，不展开宠17、群体30或施毒技能实施。历史4A里的25/lv3只能作线索；任何“历史17/lv3”也不能转换为25的fresh授权。

基线 `9757246f0999f7c25f3e0d81194b265de868ff8a`。祖先及两个仓库递归文件索引未发现适用AGENTS.md；已读CONTRACTS当前索引、FEATURES技能现状及T441/T923/T933/T991有限原证。只读原PE/ELF、已有反汇编、SCT和原离线ext快照中的四个技能表；只写 `/private/tmp/t999-exclusive`。没有网络、SQL、凭据／账号、Chrome、原程序执行、进程控制、服务器修改或人工种毒。

**结论：25可对本人及自有存活出战宠走正常单目标请求；实际清除目标effect8和effect15，不清effect9或全部减益。成功施放与毒槽移除须分开记证：主人MP+99可证明施放；写后精确目标45结束对只能证明所列槽已结束。无毒也可能扣MP成功，不能要求必有毒45或25:10开始45。** 本研究不授予当前部署、fresh已学或真实样本验收。

## 原名、全部等级与配置

skillinfo.sct第25行：`25 解毒术 3 260 261 262 -1 -1 -1 -1 … 使对象能够净化毒素`。第17行明确`17 治愈术 7 … 恢复体力的技能`。仅这两行用于名称核验，未提取音画素材。

原Property完整13字段（MYD offset1084，原字节见source.json）：

|字段|原值|
|---|---|
|skillIndex / name|25 / 解毒术|
|targetClass / pkTargetClass|`t1111110` / `t1111110`|
|targetRangeClass / positiveEffect|0 / 1|
|effectIndex / effectingStat|10 / 0|
|maxLevel / upgradeType / rquireUpdateType|3 / 10 / 0|
|learningGold / learningSP|10000 / 0|

|等级|Data偏移|MP|最大距离|目标范围|累计requireSP|continuityTime|共享coolTime|
|---|---:|---:|---:|---:|---:|---:|---:|
|1|2000|40|8|0|18|0|3000ms|
|2|2016|50|8|0|39|0|4000ms|
|3|2032|60|8|0|63|0|5000ms|

Data每行16B按原`<6BHII`消费全部字段。SP是升级累计门槛，不是施放消耗；98不带等级，由服务器当前已学取级。effect10是原效果槽号，绝非素材ef010或“清10个效果”。continuity0不等于此路径从不写效果槽。

原Property最小映射另存原字节：23施毒术→8、24火毒术→9、31群体施毒术→15。这里只证明名字与槽的对应，不开放这些技能或假定现网配置已核。

## 目标关系与98私有身份

`GetBattleRelation@08079d90`：同kind同ownerEntity关系0；同ownerEntity、目标kind3关系1；同ownerEntity、目标宠kind0..2关系2；其它角色／宠依队伍、阵营等返回3/4/5；怪物关系6。两个25mask都允许0..5、拒绝6。

|目标|原证结论|本批界限|
|---|---|---|
|本人，caster3→target3，同entity|关系0允许；仍需已学/存活/MP/CD|可作首批窄实施目标|
|自有出战宠0..2，同ownerEntity|关系2允许；正常活动、存活与同图/8格/地图检查|可作独立窄目标，须新建其效果观察归属|
|口袋宠、死亡/variant1宠|不是正常当前存活目标|不作为25目标；不借复活规则|
|其它角色或其宠|mask允许关系3..5，但需可信对方私有身份、当前关系/实体等|本批不开放，不把“自有账号”当所有前件|
|普通怪物kind4|关系6位0→拒绝|不用于解毒替代目标|

原sender `0041cbc0–0041cd35`、98 handler `080dfee0–080e00b5`及XHERO::UseSkill目标分派已归档。精确11B：

```text
98 03 19 targetKind:u8 ownerEntity:u16LE targetOwner:u32LE targetCharacterSlot:u8
```

本人targetKind=3；自有出战宠targetKind=0/1/2，entity仍是其主人entity，不是宠资源、宠口袋槽或另造宠ID。目标私有尾是当前同一主人鉴权uid+角色slot；对这些kind必须过CheckClientInfo，不能像kind4请求那样补零。HTTP不得提供uid/私有slot/raw packet/任意kind。现`_send_self_skill_guarded`和主人6→自宠的`send_pet_heal_guarded`是合适身份骨架；`send_pet_target_guarded`代表宠caster→怪物且尾零，不能用于此技能。

原自宠目标UseSkill先核ownerEntity范围、活动宠存在、非死亡状态；driver另核地图、关系、距离与物种禁止位。本人关系0会略过部分目标距离／地图检查，不能反向推断自宠也无距离限制。最小工程沿静止本人及静止自有宠/同图8格，不借T970只给4/9/10的移动资格。

## 实际调用链：清8／15，保留9及其它槽

source.json记录47个有限窗口的VA/end-exclusive、原字节hex/SHA及已有asm行号；原全文件SHA固定，未重跑全库反汇编。

1. `XHERO::UseSkill@080b39a0`→`CSkillDriver::CallSkill@0807bb70`读取25 Property、当前已学等级/Data；主人precondition `080a37a0`检查禁止状态、技能有效、MP及共享CD。原mask/关系判断早于CD和MP；有效目标进一步检查状态、同图、地图和8格。
2. `0807cee7`先写主人共享CD。`0807c317→0804e650`进行成功公式。25成功槽偏移`8*25=0xc8`→`0804dfa0`基础100；伤害/正向值仍是默认函数`0804e830/0804e840`返回−1，被共同规范成0。没有25直接伤害或治疗，也不解释99尾为清除数量。
3. 单目标positive1在`0807ca81→0807cec9`选择目标kind。目标主人在`0807cf19–0807cf74`把已active的8槽、15槽expiry分别改为当前tick；目标宠在`0807cde9–0807ce58`做对应修改。这里不是立即全表清零，也不比较所存skill，任何占该槽的skill均按槽处理。
4. 随后`0807cb0b→BreakSkillBlock`，正常25默认100且positive1跳过负向宠抗性扣减，再经`0807cc5b→0807cd02`两次调用ApplySkillEffectiveTime。两次参数均为同目标kind/entity、effect10、skill25/当前等级和duration0；第二次返回值用于“是否发开始45”。前置清8/15发生在这第二道block判断之前，不能泛化“任何非1都绝无效果改变”。固定原25默认100下本范围不预期14，但真实若见14必须保留原包和效果证据，不能先退款或清状态。
5. `ApplySkillEffectiveTime@0807acb0`通用槽16B，通常写active、skill、expiry=now+0、value1、level、effect10。**目标主人若effect8仍active**，`0807af5c`特殊分支将8和10的expiry置now后返回0；不写新25:10 active。因此正常有8毒的本人成功不应要求25:10开始45。自宠没有此owner专用分支，会走通用10槽写入；开始45 writer仅发给kind3目标，所以自宠正常没有25:10开始45。
6. 之后主人MP stat11扣40/50/60，99及9A发送。目标正常Com中先ComSkillEffectTime再DotEffect（主人`080b839e`，宠`08098e44`）；expiry≤now的active槽才真正清除，组合生成45 action1。结束可与别的自然到期槽同包，原毒对携带原skill，而非改成25。不靠网页计时预测此轮何时到达，不承诺精准结束延迟或HP净变化。

槽地址交叉核验：driver主人数组基址`heroContainer+0x189c8`，8 active `+0x18a48`、8 expiry `+0x18a4c`，15 active `+0x18ab8`、15 expiry `+0x18abc`，10 expiry `+0x18a6c`。XHERO指针本身偏移0x6c，故Com中相同数组写作`this+0x1895c`。宠数组为`heroContainer+slot*0x554+0x4b4`，8 active/expiry `+0x534/+0x538`，15为`+0x5a4/+0x5a8`；XBATTLE_HENCH指针偏移0x280，故其Com数组是`this+0x234`。不是把偏移差错认成不同槽。

16B运行时effect记录的已证字段：byte+0 active、byte+1 skill、dword+4 expiry tick、float+8 effect value、byte+0xc level、byte+0xd effect index；+2/+3/+0xe/+0xf本任务不赋语义。结束循环扫描16项、写原skill与扫描槽index，并清active/skill/expiry/level；value及effect字段不能据此称全部原字节归零。66本人完整尾读取active项的stored skill和stored effect字段；45不是完整表，也不含expiry/value/level/caster/request_id。

## 无毒、随机与拒绝

**没有“目标必须中毒”的前置拒绝检查。** 无8/15且其它正常前件满足，仍能扣主人MP并99(1)。通常本人写25:10零持续槽并发45开始，之后45结束仅含25:10；自宠写10但不发开始45，随后可能有25:10结束。这些都不证明曾有毒或消除了毒。只中火毒9时同理，9仍保留。未来UI可因完整状态已知无可清8/15而关闭“解毒”动作，但应说明这是避免无收益消费的首批产品策略，不冒充原服务器拒绝规则。

|目标起始状态|预计清毒槽|正常25:10开始45|完成解释|
|---|---|---|---|
|本人8 active（可伴15）|8及已active15|通常无；owner特殊返回0|MP+99与8/15结束分证|
|本人仅15 active|15|在10未被更长旧expiry阻挡时有|不能要求8结束|
|本人无8/15|无|通常有短暂10|成功消费，无已证解毒收益|
|自宠8/15 active|对应8/15|无|匹配自宠kind/ownerEntity的结束对|
|本人或自宠仅9 active|无，9保留|同上述各kind|不能称火毒清除|

最小首批排除已占10的未知覆盖组合，避免更长expiry造成应用false；这是有限归属限制，不是整个25停工条件。没有发现必须关闭本人/自有宠所有正常组合的具体原缺陷；若真实出现不符，仅隔离确切目标kind／状态组合。

随机确实被调用：`GetRandom(100)@0807fd00`以`trunc(rand()*100*2^-31)`产生有限0..99。第一道基础100仍受施法者st_SkillVariables signed16(+0x5e)非零倍率M及signed16(+0x42)额外阈值F修正，条件为`R<trunc(100*M/100)`（M=0时用100）或`R<F`。没有这些修正时第一道必过；不应将基础100无条件宣传成所有实况100%。第二道默认100、positive1跳过宠抵抗修正，也抽一次但正常0..99都通过。未解释两个修正字段的产品名称，也不声称概率或种子实测。

第一道失败0早于清8/15和MP，但共享CD已登记；原外层发99(0)。MP不足2、CD4、关系5、施法禁止6、未学9等前置仍有效。部分目标外层条件可静默return，缺99不能当安全拒绝；其它3/7/8/12与未知结果保留原码和证据。99(14)在固定默认路径不预期，不能套负向技能“抵挡必定不解毒”的结论；2..8等仅在无扣费／成功证据矛盾时按既有拒绝政策处理。

## 98／99／45／BD证据与最小产品挂钩

- 99严格8B：`99 packed:u16 result:u8 skill:u16 tail:u16`；packed=`3<<13 | targetKind<<10 | ownerEntity`。固定skill25；本人kind3，自宠kind0..2。尾保持opaque，不读成清毒数、效果ID、伤害或HP。首批entity≤1023，不截断。9A只是广播，不替代99，不重复消费。
- 主人MP是`BD 03 0b currentMP:u16LE`（5B），沿严格当前owner stat11观察。自然回MP可能混入，采用相邻精确扣费证据，不由发送前后净差反推。宠目标仍耗主人MP，宠自身MP不作为扣费通道。HP只读真实BD/死亡，25不本地回血、减伤或取消既有死亡。
- 45严格`45 kind:u8 ownerEntity:u16LE action:u8 count:u8 (skill:u8 effect:u8)*count`；本人kind3，自宠kind=活动槽。action1中的(23,8)/(31,15)或实际原占槽skill才能记“该槽结束已观察”；(25,10)单独出现不等于毒清除。自然到期也发相同45，45自身不能证明结束原因。
- 本人现`SelfSkillEffects`按effect槽增删，45异skill结束也删除该effect槽；不可为25改成按skill匹配才删。receipt的归属证据应另保留raw skill/effect及当前意图，不能改变权威reducer语义。任意单个45、count0、所有已观察槽消失都不能把complete=False提升True。只有完整当前66尾能提供完整本人表；66不得补旧99、MP或某次清毒因果。
- 原client `0040d5e7–0040d648`的pet分支按目标kind选择宠容器，结束清携带skill的标记；不是本人effect UI表。现`SkillEffectSession`只维护kind3本人，其他45只发诊断other；`PetTargetSession`现族是宠caster对怪，不能冒充自宠完整效果表。未来自宠25需独立“部分结束观察”绑定slot+generation+resource+ownerEntity+epoch/entry，保持complete=False，不能借主人66证明宠已无毒。完整宠效果恢复来源在本有限任务未建立。

最小建议实施：独立owner_cleanse三等级profile/verified provider、固定25 codec/sender/intent及正常I/F1本人／自宠选择预览、取消零发送、一次确认；复用现共享owner pending/request_lock/CD/request_id缓存、RX/write屏障、最终guard、当前client/zone/world/epoch/entry和完整唯一fresh已学。本人私有身份复用self helper，自宠身份／存活／generation沿PetHeal骨架；不新增任意目标发包接口。共用主人MP观察且区分目标，任何slot换代、死亡、换图/恢复不得承接旧45。

收据至少分`cast_confirmed`（当次匹配99(1)+相邻精确MP扣费）与`ended_effects_observed`（写后对应目标原45结束集合）。欲称“本次有毒目标解毒流程完成”，另需可信写前8/15活动证据、该前像所有待清槽结束、唯一手动意图／无其它施法污染及正确目标代际；自然到期竞争仍需注明，不能声称45唯一因果证明。本人可利用当前完整66+45前像；自宠缺完整前像时只能报告施放与部分结束观察，不能宣称全毒清空。若要求三证型终态，可以三证确认“预存特定槽的结束已观察”，但无毒分支须以MP+99完成，不等待不存在的毒槽。

任意到包顺序允许；已结束槽不因迟到99/MP而重开；重复99/45不重复结算；同名收据和历史恢复不触发补发。未知／缺证／矛盾按既有未确认恢复，绝不重发98求证，也不本地退款。技能行为不消费GP/SP/物品，不应屏蔽非目标资产变化。

## 固定配置查询与真实样本前提

`deployment-query.json`含两个固定只读SELECT，**本任务未执行**。第一项精确25的三行Data与Property，25整数列（完整Data8、Property核心/两mask长度与BINARY相等、每级COUNT1、Property COUNT1、学习相关字段、Data总COUNT3），ORDER level/LIMIT4；第二项完整原name/mask HEX+唯一COUNT，LIMIT2。缺行、多行、NULL、大小写／字节漂移或字段变动均不放行。原表相等不证明部署库、runtime重载或fresh已学；root独占配置核验后才赋能力。

真实样本由root另掌握：当前fresh完整唯一25及等级、MP、本人/所选自宠存活与身份代际/位置、当前效果证据、全保护资产、明确无正在进行的普通攻击/其它技能／恢复。不把历史lv3当授权，不重学或重分点制造前像。

优先自然已经存在且当前可信的本人8/15毒槽，用正常入口预览取消后唯一确认；保存实际98计数、MP、99、目标45、HP/死亡及资产证据。没有自然毒前像时可完成离线实施与配置准备，把“真实有毒解毒”留待，**不人工施毒、改DB、找人种毒、诱导受毒或循环施放凑样本**。合法无毒消费若未来另有明确测试范围，只能签收“无毒成功消费”，不能代替有毒解除。

完成后正常刷新／新66恢复零重发、正常退出／重登核当前状态与资产。本人新66可确认当时8/15缺席；自宠仅有45时维持部分观察，新entry旧观察失效。既有活动宠HP/MP持久化问题独立保留。

未验证：现部署配置/runtime、fresh25已学、任何真实施放／移除／无毒消费、自然随机0、14异常、拒绝／静默失败／未决切点、多等级样本、8/15同时存在、火毒9共存、自宠完整效果恢复、保存／Windows。其它角色及宠、多目标30、原表现均不在本合同。

## 复验与交付

`python3 -B /private/tmp/t999-exclusive/probe.py`只读重核四源SHA、四表SHA、25完整Property/三级Data、两行SCT、47有限窗口，并与source.json逐字段相等；公共引用SHA变化单列。probe中24个有限模型组合是人工指令转写，1024个99码及4个带明确虚构身份的98是离线合成，未发送；另验证单个45结束8会保留9/15/其它槽，未知表不会变完整。这不是执行原机器码或实服测试。

初次构建中两段窗口终点落在指令内，交付前已改为完整边界（pet precondition到0809208e、UseSkill到080b3c69），重新提取原字节；没有原行为失败或服务器动作。report/source/probe/query/verification及manifest全部只在本独占目录。交付后停止，待root独立核验。
