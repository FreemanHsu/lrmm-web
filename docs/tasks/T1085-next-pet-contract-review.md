# T1085 · 宠18对另一只自己的活动宠：有限下一操作审查

结论：**推荐在当前self-pet批次安全收束后，新增relation2的另一自宠目标入口。** 原目标关系、mask、身份尾、扣费/回复与宠目标缺45开始的机制足以制定窄实现合同；主库`a59518219a1cef4d8f5b445c9dee30d952e6e760`尚未开放。最近已结束的761快照中有不需复活/成长的第二宠候选208，首选口袋1的Lv20/state0/满HP182/无装备，备选口袋2的Lv16/state0/满HP121/无装备。这只说明已知正常召唤前置可满足，不承诺下一次召唤或施法成功。

本次只读主库与已归档证据；唯一输出本文。未读取正在进行的self实服产物，未HTTP、SQL、Chrome、实服、角色/进程操作、创建工作树或修改仓库/配置/缓存。没有比较额外宠技能：relation2依赖已足够窄，不需引入另一机制或地图研究。下述名称与新字段是**待root冻结的建议合同**，不是当前已存在接口。

## 1. 原证已经支持什么

- `docs/evidence/t908-pet-mechanism/source.json`窗口`GetBattleRelation@08079d90–08079e02`：同owner且同kind为0；同owner但目标kind3为1；同owner而目标是另一个0..2槽为2。不同自宠仍共享主人entity，不能把target.id写成宠资源、口袋槽或永久serial。
- 同文件18完整Property/Data：普通mask `t1111110`允许relation2；278/race5/Lv35→18Lv3，cost16、maxTargetDistance8、targetRange0、coolTime5000、effect5、continuityTime6000。state1是历史资产，不是资格；现技能仍严格state0。此扩展不新增caster种类/等级，也不凭静态mask自行替代当前已审provider。
- `normal mask selected outside PK@0807cff5`与`PK mask relation and target guards@0807c02d`显示普通mask检查及pet目标前置分支。`UseSkill@08094190–08094225`按targetKind*0x554定位主人旗下battle宠，核存在/非state1/同图/在线；不是任意远端宠接口。
- `only hero target gets start45@0807c88a`在target kind3才调用`SendStartEffectSkillPacket`。relation2宠目标不能要求主人45作第三证，也不能把99成功解释为当前宠效果开始/保持/收益/保存。6000ms是配置，不是网页可生成的倒计时。
- `docs/evidence/t894-pet-skill-source/source.json`已有98身份分派`080dfee0`、宠共享CD`0807c2c0`、宠MP扣费与stat11`0807c677`、单目标99/9A`0807c741`、效果表`0807acb0`。原11B为`98 casterSlot 18 targetSlot ownerEntity:u16LE identity5`；末5B只取当前已鉴权连接。targetSlot必须0..2且不等于casterSlot。
- 距离应用于施法宠当前cell到目标宠当前cell；T894原契约已明确不能用主人位置替代。继续沿已审8格保守门`max(abs(dx),abs(dy))<=8`；射线与其余实际可施放条件由服务器判定，不能把这个网页范围门称为原射线算法的完整复现。

本次重算t908的11个、t894的28个已归档机器码hex SHA，全部与各自窗口SHA相等。原记录所指`/private/tmp/lrmm-growth.eTFN7n/ZoneServer.asm`已不存在，因此本次未独立重新读取原ELF/ASM，不将归档核同称为新源认证；引用T355/T103既有原证与已审归档窗口。

## 2. 现实现的精确缺口

当前`PetPositiveSelfCast._target_bounds`把kind严格固定为caster.slot、generation固定为caster.generation；session `_cast_type`把所有0..2目标都导向这个严格self模型，随后selection还会与self精确target比较。现固定self codec也只能输出本caster槽。当前UI仅owner/self_pet，能力仅casters/self_casters。因此另一宠请求现在必须拒绝，不能只改UI option或把self目标槽替换一下就宣称完成。

可复用：`PetPositiveCast`的统一水位、相邻MP及99严格解析；`PetPositiveSelfCast`的无45双证终态规则；`PetPositiveSession`的共享锁/请求ID/CD、write guard、一次恢复、生命周期；`PetLifecycle`完整source/target记录与generation；`GameClient._send_self_skill_guarded`私有身份发送；既有UI预览/取消/确认与旧流隔离。新增工作重点是独立目标宠的资格与两代际连续性。原owner/self入口、收据含义与原owner动画白名单均保持。

## 3. 建议冻结接口

继续原POST `/api/skill/pet-positive`，仍五个顶层字段：

```json
{
  "epoch": 100,
  "request_id": "synthetic-other-pet-example",
  "caster": {"slot": 0, "generation": 11, "resource": 278, "level": 35},
  "target": {"kind": 1, "id": 22, "entry_generation": 9, "generation": 12, "resource": 208, "level": 20},
  "expected": {"skill": 18, "level": 3, "mp_cost": 16}
}
```

数值均为合成例子。**建议other目标严格六字段**：kind为当前目标active slot0..2且≠caster.slot；id为当前主人entity0..1023；entry_generation是当前顶层入图代；generation是目标宠自己的当前代际；resource/level是目标宠当前完整投影。六字段便于显式冻结目标来源并与旧self四字段区分；不要悄改现owner三字段/self四字段。所有数字排bool，未知/额外字段拒绝。resource/level在此证明目标身份，不要求目标也具有18技能或满足278/35 caster profile。

新增纯profile建议`other_profile(caster)`，沿相同已核常量，仅`profile_id=own-pet18-level3-other-pet-v1,target=other_pet`。能力建议新增明确`other_pet_casters`数组，每行为`{caster,profile,cooldown_until,targets:[上述六字段target]}`；targets仅当前完整、存活且非本caster的自有active宠，不能列口袋/远端/未知代际。缺此数组或targets为空则不开放另一宠。owner/self两个旧数组和语义不变，不把静态profile或浏览器自行遍历roster当授权。

新增固定`pet_positive_other_request(caster_slot,target_slot,owner_id,identity)`：skill固定18，两个slot严格0..2且互异、owner≤1023、identity严格5B；不做任意kind/skill发送器。独立`send_pet_positive_other`仍走当前连接私有guarded sender；HTTP不接身份尾。构造器/dispatcher先严格识别对应target形状与关系，再选新纯模型；不把现`_cast_type`的“0..2全是self”改为宽泛任意宠放行。

UI在正常I面板选择“另一只自己的出战宠”，列明确目标宠槽/名字/等级，然后预览/取消/确认；target切换或任一宠换代取消旧预览。pending/unconfirmed继续锁所有目标，不把目标作为快捷栏永久身份存储。绑定请求ID跨owner/self/other不能复用。

## 4. 写前与pending连续性

必须在共享写锁内重核：online/ready/完整68与当前client/zone/world/entry；主人存活、三方静止；caster完整当前BC/BD、278/35/state0/HP>0/MP≥16；target完整当前BC/BD、当前自有active且非caster、state0/HP>0、资源/等级/目标generation相符；共享业务/普通攻击归属空闲。冻结并逐包守护caster与target两个生命周期记录和两代际，不能只凭targetSlot仍有宠就接受替换。目标无需MP≥16，其MP变化不能给caster补消费证据。

范围是caster.cell→target.cell的8格，而非owner→target或caster→owner；owner位置只作归属/静止前件。预览冻结双方身份/位置、casterMP/profile和目标完整身份；确认前自然MP变化重新预览，实际write前合法自然回复可沿当前规则重取相邻MP基线。召回、换代、死亡、失联、目标移除/运动不明或普通战斗污染使pending unconfirmed并沿原一次恢复，不重发；完成后后续变化不能翻写receipt。

同宠CD仍只记施法宠，owner/self/other与原负向宠技共用其generation对应CD；不能按target创建新冷却，也不能扣目标宠或主人MP。两个不同caster仍沿既有各自CD，整个实际施法归属依旧共享锁排他。

## 5. 原99与效果未知边界

新public kind建议`pet_positive_other`，其它通用收据字段保持，effect_observed始终false。匹配条件为caster_kind=冻结caster.slot、target_kind=冻结target.kind、target_id=当前owner、skill18；99没有两宠generation，代际必须由会话连续性保护，旧连接/旧流包不能补。

|当次证据|终态/动作|
|---|---|
|matching99(1)+施法宠相邻恰扣16，任一顺序|`result_observed`，只称本次成功回复与MP消耗已观察|
|只有99或只有MP|pending，超时后unconfirmed，不补确认|
|0且无MP|failed；不重发，保留原共享CD|
|2/4/6/9且无MP|rejected；不读99尾，不退款/重试|
|14+相邻16MP|resisted，effect_observed=false|
|3/5或其它未知码、失败/拒绝却有MP、二次不明扣费、缺证、换代/断线|unconfirmed，保留原事实与一次恢复|

自然MP回复更新相邻基线；两次下降或不明净差不算“总共16”。主人/目标宠MP、9A、66当前快照、任何45都不能补成功。45若消费只推进严格水位，不判宠效果。缺宠完整效果表时**不能**使用owner空effect5门替代目标占用；现宠效果覆盖/刷新及未知原状态可导致真实失败，必须如实记录，不刷成功、不造6秒当前图标/增益/结束/主人动画。

## 6. 当前slot2可行前件与单次操作范围

只引用已经正常关闭的`var/t1082-loading01/report.json`：status=observed_normal_entry_and_close，fresh_entry761，slot2/1707120702，Lv20/HP73，057；六口袋无active。不是当前self任务之后的新前像。

|761口袋|资源/级/state|HP/MP|用途判断|
|---|---|---|---|
|1|208/20/0|182/182，58/58|首选第二目标：无装备，不需复活/成长，等级不高于主人|
|2|208/16/0|121/121，35/35|同样可正常作为第二目标；不得按resource自动替换指定实例|
|0|269/16/0|6/116，26/33|有装备开放槽1且低血，非最小首选；不为此新增治疗/装备操作|
|3、4|341/38/1、327/38/1|历史非零HP不改变state1|不选；复活与等级前件均增加依赖|
|5|278/35/0|610/610，49/65|既有已审caster，当前self批次结束后必须另fresh确认MP/身份|

T103原Make_CoreToBatleHench只需源有效、目标空槽、主人正常/非忙/位置允许与各自等级/时效门，没有“只能出一宠”或额外第二宠等级门；现session亦接受active0..2任一空槽。T355原等级D5/15下，hero20均允许208Lv20和Lv16，因此第二目标不依赖未知locale取值。278/35本身已有704召唤历史且本批self正在核，不能拿第二目标可召唤反推278新批一定可用。

建议root在self结果/资产/正常关闭收束后，另fresh完整核六宠：正常召唤278与指定208至两个当前空active槽，逐笔等真实8F→BC，不并发、不用旧generation，不重复复活/成长/主人或self施法。双方初始在主人格可自然满足距0和静止，无需新移动/地图。若已有活动宠，只按fresh状态复用合法在场者，不为匹配报告样例固定槽而额外召回重召。单次另一宠预览取消→一次确认→实际任一结果→必要正常召回/恢复/全部资产核对；拒绝/未知即停，不改选另一208补试。

两宠召唤/召回的BattleOn/Off可能影响协同/完整属性，不能假设是纯槽位变化；每笔实际原BC/BD须重放并核全部六宠、主人及经济。召回服务器选首空口袋，不能承诺回原槽或自动交换复原。活动HPMP跨entry回退、宠效果收益/自然结束/覆盖/保存、原视听与Windows继续独立欠项。

## 7. 建议有限验收与引用指纹

模型/session必须新增：非本槽正确编码；另一宠两代际；错owner/同槽/错resource或level/死宠/口袋拒绝；caster→target 8/9格、主人距离不可替代；目标/主人MP不补证；99/MP两序与0/14/未知/二次扣费；任一宠召回/更换/断线；共享CD与跨目标request_id；owner三证及self双证旧门不降。UI新增两宠正常选择、完整预览失效/取消零POST、一次确认、未决锁、迟HTTP/旧流/刷新/历史不重发和不播owner表现。root实服仍只一次有限新操作，不以更多随机样本扩大此合同。

本次输入SHA256：

- t908 source.json：`6cc8cdd9e63a9fcb685f64dbbff8cf3706afe1e8c85fe2364133f31dba5a4f8c`
- t923 source.json：`a508b6c9a8a7f1322530a1ece8cb669d295d4a51b24d494b2c6f80db41e35fe7`
- t894 source.json：`c80cc38ed69d8b62031d7cda5e46c896db74452a06b008c0da3b69a4b19a9f3f`
- pet-summon-storage.md：`e945e2073dd0f3f3df5c3358728efdfa4e276dcb649d145268895fba26df9dfc`
- T355-summon-level-prerequisite.md：`0b2672e74819721372e50f4f4e319475816e3fe24d994ee641f6ac8cb498f944`
- T1082已关闭report.json：`fc3121f5b4bf76a5b96a71493865b5a894eb4c3b551a45bdf29d3cf926f188a7`
- 当前pet_positive_skill.py：`9f397ee5fb26122e34433ba780751b953311d2e52dca6b2fe59d8bf258c3d6ea`
- 当前pet_positive_session.py：`e90f316eda3a93bf929de0cf32f6da5fdba169572a04f215b72c17e77696eb22`
- 当前pet-positive-ui.js：`1aafef0c1ba641c8788671b561793c6b47c4031892521c750dd1587f07731321`

已完成有限只读建议，停止待root决策；没有新增产品实现或实服验收结论。
