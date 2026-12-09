# T1011 · 主人23/24持续伤害族原合同与kind4隔离

基线 `7f57b142`，独立树 `codex/t1011-owner-poison-contract`。本任务只读原1707 PE/ELF、已有反汇编与原离线文件系统快照，不执行原程序、SQL、网络、实服、Chrome、凭据读取或进程操作；只新增本报告与 `var/t1011/**`。历史644的23/24 lv3、allocated75只作研究线索，不是当前已学、施放或种毒授权。

**本次指定的 caster3 → 普通怪kind4 不存在合法施放入口：原23/24普通mask全0，PK mask的怪物关系6也为0，拒绝早于共享CD、MP和效果应用。不得以字段改写、假目标、换kind、人工种毒或网页计时扣HP填补。** 这是已证原规则，不是缺一张怪物效果快照导致的阻塞，也不能将多人前件改成怪物替代。T933的目标限制经本次独立全等级提取与机器码复核保持成立。

与此同时，怪物通用容器确可存8/9且到期广播kind4结束45，但普通 `XMOB::Com` 没有主人/宠的DotEffect调度。**slot8另被怪物攻击间隔计算读取，不能笼统说8/9都像27那样完全无效。** 本文把这条反事实内部路径与合法入口、毒周期分别隔离，不建议实现23/24怪物发送端点。

## 原表、名称与所有等级

两个Property均44B，偏移996/1040；完整13字段与原hex/SHA在 `var/t1011/source.json.properties`。Data每行16B按 `<6BHII` 解码，首byte是MYD记录标志255，不是技能字段。`loadSkillData@08080b20–08080ce3` 逐字段0..7读取并写byte/word/dword；`GetSkillData@08079b20–08079bac`按原宽度复制。Property普通/PK字符串加载及整数4..12也在有限窗口，避免只按中文名称猜字段。

|Property字段|23施毒术|24火毒术|
|---|---:|---:|
|targetClass|`t0000000`|`t0000000`|
|pkTargetClass|`t0001110`|`t0001110`|
|targetRangeClass / positiveEffect|0 / 0|0 / 0|
|effectIndex / effectingStat|8 / 0|9 / 0|
|maxLevel / upgradeType|3 / 9|3 / 3|
|rquireUpdateType|0|0|
|learningGold / learningSP|20000 / 0|20000 / 0|

|skill|级|Data偏移|MP|距离|范围|累计requireSP|continuityTime ms|共享coolTime ms|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|23|1|1904|60|8|0|20|9000|6000|
|23|2|1920|70|8|0|45|10500|7000|
|23|3|1936|80|8|0|75|12000|8000|
|24|1|1952|60|8|0|20|7500|6000|
|24|2|1968|70|8|0|45|9000|7000|
|24|3|1984|80|8|0|75|10500|8000|

SP是累计升级门槛；施放不扣SP或GP，不带等级。23十进制对应wire `0x17`，24对应`0x18`；十进制17是宠治愈，不是23；25解毒是`0x19`。原SCT的23/24名称与MYD完全一致。effect8/9是运行时槽，不能当ef008/ef009素材。

## 关系、98与当前配置门

`GetBattleRelation@08079d90–08079efb`：同kind同entity为0；同ownerEntity目标主人/宠分别1/2；不同主人依队伍/相关阵营判3/4/5；任一方kind4为6（主人与怪数值id碰巧相同仍是6）。mask按去掉`t`后的字符顺序取关系索引，**不是把字符串倒转当整数bitset**。

`08083b45–08083bb5`把普通mask存Property+0x1f，`08083cf3–08083d4b`把PK mask存+0x17。`CallSkill@0807c02d`先调用 `CheckPKAble`，选对应mask，再于`0807c0fc`检查索引；零跳`0807cf0f`返回5。`0x47`地图特判要求targetRangeClass非0，23/24=0时直接回正常关系判断，不能据此开放怪物。

|目标关系|普通环境|原PK允许环境|本任务决定|
|---|---|---|---|
|0本人、1/2本人及自宠关系|拒绝|拒绝|不开放|
|3/4/5其它主人或其宠的合规关系|拒绝|mask允许，但尚有身份/区域/状态/距离等前件|仅记录边界，不扩本任务|
|6普通怪物|拒绝|拒绝|隔离23/24→kind4|

原98固定11B：`98 03 skill:u8 targetKind:u8 targetEntity:u16LE targetOwner:u32LE targetCharacterSlot:u8`。源sender `0041cbc0–0041cd35`和handler `080dfee0–080e00b5`已复核。**kind4尾五字节可用零是协议身份规则，不是施法资格**；若只描述禁止请求布局，它为`98 03 17/18 04 <id> 00 00 00 00 00`，本任务未生成真实身份或发送。非kind4须CheckClientInfo的可信目标私有身份，不可用本人或零尾代替；网页不能提供raw包、私有uid/slot、level、ratio或持续时间。首批99能无损关联的entity限制仍是0..1023。

未来若另任务实施合法PK目标，需独立可信第二自有会话、合法原PK关系和区域、目标私有身份来源与目标代际；仅“有另一账号”并不足够。本任务不请求第二账号，不创建多人接口，不以此扩大实服范围。

`var/t1011/deployment-query.json`保存**未执行**的三个固定只读SELECT：23/24各3行×25整数（完整Data8、核心Property、两mask长度/BINARY字节、每级唯一COUNT、Property唯一COUNT、学习字段、每技能总COUNT3，ORDER level/LIMIT4），另名称/mask原HEX与唯一COUNT两行、LIMIT3。缺行/额外行/重复/NULL/任何漂移均不放行。查询结果若与原表一致，结论仍是kind4拒绝；若部署有不同mask，属于配置漂移，不能自动当新许可或使本合同失效。原静态表≠当前库≠已加载runtime≠fresh已学，本次四者未混用。

## 成功、随机、抵挡与99尾

以下是**原合法目标路径的静态机制**；本次kind4在此前关系门就退出，不宣称已经发生任何扣费、随机、效果或HP变化。

1. 原施法者已学/有效/禁止状态/MP/共享CD检查见`080a37a0`；目标身份、状态、同图、地图、8格等仍由原路径检查。不能给23/24另起独立CD。目标关系拒绝5不登记新CD、不扣本次MP；其他更早的2/4/6/9等拒绝或静默return也不能通过“缺99”推成无发送。
2. `0807cee7`登记主人共享CD；`0804e650`第一道抽`GetRandom(100)`，23/24成功表+0xb8/+0xc0分别指向`0804df80/0804df90`，基础100。施法者signed16字段+0x5e非0时倍率M影响阈值，+0x42字段F作附加同R判定：`R<trunc(100*M/100)`（M=0时基础100）或`R<F`。默认全零修正时第一道通过，不能宣传所有实况100%。失败0已有CD但无本次MP和效果应用。
3. **第二道不是基础100**：初始化表+0x5b8/+0x5c0均指向`GetSkillBlockBreakRateByMath@0804e520`。以无符号word统计数组A/B、施法者等级C与技能级L，`q=trunc((A[3]+A[4]+C-floor(B[2]/2)-floor(B[4]/2))/(40-floor(L/2)))`。这里只按机器字段命名，不新增未核的产品属性别名。`GetPercentSuccessRate@08090460`返回：q≤−4→25，−3→30，−2→35，−1→40，0→45，1..9→50..90每级+5，q≥10→95。L=1/2/3分母40/39/39，不会0。BreakSkillBlock再抽R2∈0..99，要求门槛>R2；负向宠目标另有signed16抵抗扣减，本任务不展开其资格。
4. 第二道失败`0807cdd0`写result14、无新效果，仍走主人MP扣费与99/9A。14是正常可能，不得从T999解毒或T991抢夺默认block100套来“不预期14”。1才进入效果应用；即便1，较长旧expiry可使本次Apply返回false，因此成功不等于覆盖/刷新已证明。
5. 两个技能没有即时damage/positive专用覆盖，默认−1经共同规范为0。99成功尾来自即时damage变量，通常0，**不是毒伤、每跳量、累计伤害、剩余时间或效果槽**。99固定8B：`99 packed:u16 result:u8 skill:u16 tail:u16`，packed=caster<<13|targetKind<<10|id。失败/未知尾保留opaque；现`skill_alarm`不读尾是合适行为。9A是另一个广播，不能替代施法者MP+99或再次结算。

相邻精确主人`BD 03 0b MP:u16`与匹配99(1)可以组成施放处理证据；不能据净MP差扣除自然回复。结果0/14/9/未知及矛盾包沿未确认/冲突恢复，不重发求证、不退款。2..8只在无扣费/成功矛盾证据时视为拒绝。原包的到达顺序不应被静态发送顺序硬编码。

## 存储、覆盖与怪物实际消费

`ApplySkillEffectiveTime@0807acb0–0807ae68`支持kind4通用地址计算。从`XMOB`对象看效果数组是`this+0x234`、步长16B：active+0、stored skill+1、expiry+4、float ratio+8、level+0xc、effect+0xd；未解释的padding不赋语义。怪物绝对基址是zone+id×0x524+0x10e410，Apply使用+0x10e644，二者差0x234。slot8为this+0x2b4，slot9为this+0x2c4。

候选expiry=now+duration；旧expiry>候选则不替换并返回false，≤时写入新skill/value/level/effect。不以技能名、强度或caster决定覆盖，记录没有caster/request_id。23写8、24写9，槽独立，可并存；同槽不同施法者或等级以expiry比较，不可将后来的99成功一律当刷新整段时间。Apply重复调用两次的事实保留，第二返回控制开始45；前端不能执行两次扣血。

原ratio为单精度常量运算，23=`L×0.009999999776482582+0.03999999910593033`，24=`L×0.004999999888241291+0.02500000037252903`，再写float。常用近似为23三级5%/6%/7%，24三级3%/3.5%/4%，不能把十进制近似当原精确浮点或网页HP公式。

**怪物普通路径没有已证周期伤害：** 完整`XMOB::Com@080c7100–080c75ca`处理移动、攻击、死亡移除、effect11及最后`ComSkillEffectTime`，无DotEffect调度。到期函数仅扫描16槽、清槽、发结束45，不扣HP、不安排1500ms、不带伤害源。与主人`Com→DotEffect`显式跳转相对照，这不是漏了一个名称搜索的结论；但仍不宣称全服务端任意脚本/隐藏调用不存在。

必须单列的slot8消费：`XMOB::ComAttack`的`080c4055`将ecx恢复为this，`080c406c`跳入`080c420b`。随后this+0x2a4(slot7)和+0x2b4(slot8)分别经 `CSkillDriver::CallPESkill@0807ab00`；其仅在stored expiry>now时按stored skill调度PE公式。23/24没有覆盖PE默认`0804e380`，该函数将输入值乘ratio并截断；返回用于`080c4331`的攻击间隔比较。**因此假设外部绕过正常mask使23:8进入怪物，它可能影响攻击间隔，而不是产生1500ms毒伤；不能说8完全不消费。** 本任务没有构造该状态，不能声称已触发bug、影响幅度或线上表现；slot9在上述标准Com/间隔链未见相应周期消费，不编造致死/收益路径。不能把改变服务器mask作为修复方案。这个精确非DOT组合与27历史缺陷分别隔离。

普通`XMOB::Damage@080c6c00`会进入伤害列表并扣当前HP，可能致死；通用 `ApplyDamage@0807a400`可携带施法者身份调用它。它是即时伤害/攻击归属路径，不证明效果记录保留毒源。负向kind4通用路径在零即时damage时仍可能有零damage调用，但23/24的正常mask早已拒绝，不能据不可达旁路宣称本次施毒积累仇恨或击杀归属。

## 周期采样、HP与结束包边界

本任务合法范围kind4没有可启用的毒周期，故**没有可承诺的怪物采样间隔、毒跳数、毒致死或施毒者经验归属**。不得用主人DotEffect移植一个假的怪物timer。

只作机制辨别的原主人对照窗口`080ad130–080ad310`：8/9各独立nextTick，条件nextTick<now，采样目标maxHP×stored ratio并按原截断，再使用低16位与当前HP比较。每次后写now+1500ms，非固定追赶次数；Apply本身未重设nextTick，首跳相位不能从99计算。主人Com先expiry再Dot，expiry≤now清除后不补最后一跳。原主人伤害>当前HP时置0并Dead；相等时走SetAsyncSTS(10,0)，本有限窗口不把这个分支替换成“>=即Dead”。这是异kind参考，不授予本人/其他玩家毒目标或宣称怪物也如此。常规存槽没有caster字段，不能从BD/45反推周期伤害源。

|原通道|本次已证事实|边界|
|---|---|---|
|99/9A|施放处理结果，瞬时尾通常0|不含每跳伤害/毒源剩余时间；kind4成功不符合本原配置|
|45开始|单目标发送条件目标kind3且Apply返回true|不能要求怪物必有action0，也不能由99伪造开始45|
|45结束|`XMOB::ComSkillEffectTime@080c2da0`明确发`45 04 id:u16 01 count (storedSkill,slot)*`|广播周围，任何到期槽可同包；不含caster/level/expiry/因果|
|BD怪物|`XMOB::SetAsyncSTS@080c1280`可发7B `BD 04 stat value:u16 id:u16`，HP stat10|该writer存在不等于毒周期调用它；没有skill/caster|
|BD主人对照|真实绝对HP `BD 03 0a value:u16`|不得拿主人路径造怪物HP|
|6E死亡/移除|沿当前权威实体生命周期处理|同id新代不能承接旧收据或效果|

怪物结束函数原循环到expiry≤当前tick时，写原storedSkill与扫描槽index，清active/skill/expiry/level；不证明全部16B归零。slot8/9若存入即可因通用扫描发23/8、24/9结束，这是容器结束能力，不是本技能合法施放/周期验收。没有结束的45不能推成长期有效，收到结束也不能推完整无毒表。

25关系亦要分层：T999已证对合法本人/宠目标只将active8/15 expiry置now，保留9，不是“全部解毒”；与23/24不同槽并存一致。它不授权25→怪物，也不能借这个清槽例程证明怪物DOT。自然到期与25导致结束共享45格式，45无法独证因果。

## 旧实体、刷新及最小工程复用

当前 `monster_stun_profiles/intent/session`仅4/9/10；`MonsterSkillObservations`仅接这三种skill，成功观察是局部事实，45结束按skill处理，始终complete=False。本次probe已确认它忽略23/24结束并拒绝23/24成功输入。`skill_effects`通用45解析可识别原23/8、24/9；本人66完整效果表不能变成怪物完整表。

**本次最小新增产品接口为零**：保持23/24→kind4 capability禁用，可展示已有技能及明确原目标限制。不能只把23/24加进`_FAMILIES`或现MonsterSkillObservations，然后宣称已支持毒/恢复。可复用的只是未来合法目标的共享request_lock、单pending、共享CD、最终write guard、RX水位、严格唯一fresh4A、MP+99意图与恢复不重发骨架；固定profile仍须独立当前配置pin。合法PK目标需要另任务的可信目标registry/私有身份与两边证据归属，不是本次实作。

如未来仅增加原包诊断观察，最小数据应区分：`cast receipt`、`observed effect slot/skill end`、权威绝对HP事件。每条绑定epoch/client/world/zone、entry、key/resource/generation和RX水位，原45不带代际，宿主必须过滤旧上下文。不能从99映射active完整表，不从本地duration删除，也不能将8/9周期伤害归属给caster。

同一连接普通页面刷新可以只读当时仍有效的局部观察与不可重播历史收据；它不会补此前漏包。新的66/6A/6B/6C、换图、移除、重新出现、资源/代际变化、连接恢复必须新建未知观察；旧证据最多作为带旧身份的历史保留，不能重新打开效果/影响新实体HP。死亡结束现态展示但不撤销已完成施放收据；迟到MP/99不能复活目标。没有怪物完整effect表来源，不能宣称全效恢复；也不能因此把已证结束广播或局部事实全部丢成“什么都无法做”。

## 原视听入口与明确欠项

只核索引，不构建缓存：skillinfo 23三级→spl240/241/242，24→spl250/251/252；本次仅解lv3的spl242/spl252选定三行，原主资源ef251/ef252与创建声232/233。原client selector9共用入口`0041aed8`、级别查表`0041aab7`及selector表`0041affc`已保存有限字节。其余级脚本内容、INA、混色、动作、完整WAV、图标、Windows与实服表现另任务，不用其他技能替图。

尚未核：当前部署配置/runtime、任何真实23/24施放/随机/抵挡/周期/死亡/归属/保存，合法多人身份/PK区域，怪物完整效果表、异常外部注入路径、全服务端任意脚本调用。原范围已能明确隔离，停止进一步普查；未创建产品、自动流程或游戏验证。

## 交付与复验

`python3 -B var/t1011/probe.py`重核四原源完整SHA、四MYD/frm SHA、全部六Data/两个Property及名称、54个有限VA窗口的原字节和反汇编行、五个直接从x86原字节解码的rel32目标、六个dispatch写入、float常量、两mask关系、512个纯合成99及现观察器边界。四个存槽模型只转写expiry比较/并存，不执行原机器码、不模拟HP；所有SQL均未执行。probe仅写本独占verification，`--build`另写source/query。source.json大数组保留一行、没有像素或全库反汇编输出。

源pin与T999/T991完全一致：client `666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`；server `5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`；client asm `baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e`；server asm `dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea`。未发现适用AGENTS.md（沿T999/T991祖先与仓库索引记录，当前文件检索亦未发现）。

调查中先观察到普通Com无Dot，进一步追有限攻击间隔链发现slot8实际读数，最终明确保留这个修正；没有改写先前文件或把不存在的怪毒样本记为通过。首轮47窗口probe及补充54窗口复验均离线通过；最终source只保存54窗口最终集合。工作完成后提交允许文件并停止，待root独立审核。
