# T908 · 三宠15/18/21的下一机制

> T917后续勘误：本文将历史variant1当作可施法状态的建议错误。既有原召唤/复活证据与实际正常UI要求先从待复活1转存活0；技能provider必须只接受0。本页原历史观察保持，不能按旧建议开放活动1。配置/协议字节结论不因此改变。

基线 `da7b2398a3ce641638ffb8f75df3d711217180a3`。**先接341Lv38的21/lv3→当前怪物；327Lv38的15/lv3可沿同一宠目标协议并增加独立的怪物昏迷观察，同批有限扩展，无需新公式普查。278Lv35的18/lv3为正向目标机制，单独排队。** 本文与证据只来自原文件和已归档历史，未核当前配置、未登录、未施放，不是生产或实服验收。

## 三条配置与身份

复用T894已核race→技能、当前宠等级→技能等级，不重查20。T891六宠历史中：口袋1:3资源341/Lv38/race6→21lv3，1:4资源327/Lv38/race7→15lv3，1:5资源278/Lv35/race5→18lv3。**三只variant均1**；当前`pet_target_session.py`硬编码variant0会拦截它们，不能只追加resource/level就称入口可用。原口袋加载、成长和技能查询按resource/race/current level/override0派生，没有用variant选另一宠技。本批宜仅许可已核327/341的variant1，保持普通269/208原范围，不开放任意variant。出战slot0..2须来自fresh完整67/BC投影，不用历史口袋号作caster。

所有命名字段与源偏移/原hex/hash在 `docs/evidence/t908-pet-mechanism/source.json.configurations`。三个SkillData均有完整8列，以下每列均为原值：

|skill_index|level|consumedMp|maxTargetDistance|targetRange|requireSP|continuityTime|coolTime|
|---:|---:|---:|---:|---:|---:|---:|---:|
|15|3|16|8|0|16|3000|5000|
|18|3|16|8|0|16|6000|5000|
|21|3|16|8|0|16|0|5000|

Property完整13列分为下列差异列和共同列。共同行：`targetRangeClass=0,maxLevel=7,upgradeType=1,rquireUpdateType=0,learningGold=10,learningSP=0`；保留原拼写`rquireUpdateType`。

|skillIndex|name|targetClass|pkTargetClass|positiveEffect|effectIndex|effectingStat|
|---:|---|---|---|---:|---:|---:|
|15|昏迷术|t0000001|t0001111|0|4|0|
|18|遮蔽术|t1111110|t1111111|1|5|0|
|21|大地之力|t0000001|t0001111|0|7|10|

Data原偏移1136/1472/1808，各16B。Property原偏移636/768/900，长度44/44/48B；复用T894固定schema解压，不按同名主人技能硬套下标。`requireSP16`不是施放消耗主人SP。root只需固定查询所选`S_Data.s_monster(type=327,341).race`、`s_SkillData(skill_index=15|21,level=3)`完整8列及` s_SkillProperty(skillIndex=15|21)`完整13列，每键唯一并与本表严格核同；18以后核，不是本轮前置。静态MYD匹配不证明当前DB/运行内存相同。

## 目标与原消息差异

`GetBattleRelation@08079d90`对同owner+同kind返回0（宠自己），同owner目标主人kind3返回1，同owner另一出战宠返回2，涉及怪kind4返回6。普通mask按这些关系位选择：15/21仅monster位6可用，不能以“负向”给自有主人/宠开放；18有自己/主人/自有宠位0/1/2，普通monster位6为0。PK mask不同是原配置事实，本批不开放PK或其它玩家。

98仍固定11B：`98 caster:u8 skill:u8 targetKind:u8 targetEntity:u16LE targetOwner:u32LE targetCharacterSlot:u8`，没有level。15/21→怪kind4/怪id≤1023，尾沿已有网关归一化零策略；原server怪分支不查身份尾。18→本人kind3，或自宠kind0..2，targetEntity都是**主人当前实体号**，末5B必须由当前私有连接身份生成，不能传零或从HTTP接身份。原`UseSkill@08094190/08094230`还核目标存在/非死亡/同图/在线状态。

99仍8B，packed=`caster<<13 | targetKind<<10 | targetID`；9A仍11B但source/target各用`kind<<13 | entityID`。宠source的entityID是主人实体，不是口袋或出战槽；caster kind才是出战槽。成功仍唯一当前手动意图、同generation和RX屏障内99(1)+**该宠**BC/BD index11相邻下降16双证，先后不限；主人MP和恢复快照不能补证。当前模型里的20/2/10必须随冻结profile参数化，不能把21的包伪装20或把15的收据伪装主人4。

每宠共享CD的存储/扣MP/随机0及抵挡14路径完全复用T894原窗口，不改主人CD。0无扣MP可failed、14+MP为resisted，2/4/6/9按已核拒绝处理；矛盾、未知码、缺证或自动结果不能排除即unconfirmed，重同步不重发。99尾值继续不展示；未实测/未冻结数值契约时不要因21的effectingStat10便把任意99尾当伤害。9A佐证不二次扣MP。距8由宠当前位置测量，不能用主人位置。

## 21与15能共用什么

21原构造分发`8*21`指向`GetHenchSuccessRateByForce@0804d9f0`、damage槽指向`GetHenchDamageByForce@0804dbf0`、effect槽指向`GetHenchEffectValueByForce@0804ddf0`。这是不同于20的具体分发，**不复算伤害/成功率**。原`effectingStat10`走已有单目标HP伤害路径；0持续时间仍写effect7并可能收到45结束，不能宣传持续减益或用本地计时造结束。首21交付可以沿20的“实际结果+MP”反馈，伤害、HP、死亡/掉落只按现有权威包与冻结目标代际投影；完整数值/原表现另列欠项。

15构造表只覆写success槽`GetHenchSuccessRateByStun@0804daa0`，damage/healing保留默认−1，经公共公式变为零即时HP变动；effect4走通用持续槽。**它不是新98/99/9A协议，也不需正向目标身份。** 15可共用15/21/20宠物意图/守卫/冷却/MP模型，但要补下面有限状态差异：

- 3000ms为原配置，不能承诺每次重新生效满3秒。`ApplySkillEffectiveTime@0807ad71`若旧expiry更长则不改槽，而99仍可能成功；怪物没有完整效果快照。
- `0807c88a`明确仅目标kind3才发45开始；15→怪不可等待第三个45开始才确认。沿主人4的**不完整观察模式**，记录当前同代目标服务器报告的15成功，`complete=false`，不驱动本地停止怪物移动/攻击，也不造计时器结束。
- 原怪`ComSkillEffectTime@080c2da0`到期发送`45 04 entity:u16 01 count {skill,effect}`。15为skill15/effect4；必须按skill15精确结束，不因effect4相同误消费主人4或群晕11的结束。45无level/来源caster，不能用结束消息倒填当前pending成功或区分刷新来源。
- 实施上给观察模块显式skill参数或独立15实例，保留原4状态；旧`MonsterSkillObservations`把4/level1..6写死，不能直接无参复用。新连接、换图、怪移除/换代清观察；旧状态不回放动画、不补确认。共享效果槽覆盖与多人来源仍为欠项。

因此21先开放，15可紧接同批。两项都需profile白名单、固定expected、caster variant1范围和参数化纯模型/session/UI；不能只改按钮或只改编码。现有pet20原表现限定20lv2/269或208，必须保持白名单，绝不让15/21借播虚弱术动画。

## 18独立队列与验收欠项

18的正向mask、effect5/6000ms、宠自身MP与共享宠CD明确，但不是主人7原样复制。选择自有主人可利用现有完整66/45效果槽模型：目标effect5先空、99+宠MP+目标主人45开始三证；同槽覆盖返回0不应误判新效果开始。若目标选自身或另一自宠，原单目标路径没有45开始第三证，需要另建宠效果可见性策略；不把目标kind伪装3。18成功率函数为宠专用`0804daf0`，不借主人遮蔽100%结论；双方攻击伤害收益、随机、抵挡仍服从服务器，不由本页预测。

本次未执行实服，也未实施生产接线。root后续在已有正常登录/快照/原包/退出/恢复工具上，以当前可信部署及fresh宠状态开放21；实际一次结果可能失败，不自动刷到成功。确认结果后按必要范围收回、恢复/重登核宠身份、MP/HP与非目标资产；15观察是否收到结束按实际记录，未收到保持未知。拒绝、未决断线、随机结果、15/18效果刷新覆盖与收益、PK、远端玩家/宠、原音画均独立验收队列，不能标完整。少数缺样本不阻塞已证21入口实现。

## 有限复验

`python3 -B docs/evidence/t908-pet-mechanism/probe.py`复核3条精确配置/历史variant与派生、3条有限分发表、142个畸形Property拒绝、9组未发送98/99/9A合成矢量和15/21怪45结束、18主人45开始。默认不是生产session测试；没有把合成矢量当真实发送。

加`--sources`只读重核固定PE/ELF/ASM、原4表、11个新机器码窗口和18个复用窗口；stdout应与source.json逐字一致。源路径及SHA均在source.json，PE/ELF沿T894固定指纹；不读配置或认证文件。不需要重跑已验经济/登录全套。

必要产物全在本任务Git目录；**无独有var、无共享缓存修改**。root集成验收后可直接按里程碑规则清理本树及临时任务分支。
