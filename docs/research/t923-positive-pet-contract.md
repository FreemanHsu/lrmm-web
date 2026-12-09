# T923 · 宠18本人目标契约与543→19最短新增覆盖

基线 `3e03446a`，离线有限研究。**现有宠中没有立即可用的18 caster；18可以立即分派接口实现，但真实施放有复活及主人等级前件。543正常换宠后可更快增加19/lv7→怪物覆盖，但19是负向火球术，不能充当正向18验收。** 没有生产修改、SQL、网关、网络、浏览器或游戏操作；不把缺本地配置/缓存认作回归。

初始任务只复用归档。root追加要求后，仅补读原19完整Property/Data各一行，并逐字核既有有限分派窗口；没有新增公式推导、反汇编普查或资源构建。原件指纹、精确字节、引用SHA、14只历史宠最小投影见 `docs/evidence/t923-positive-pet-contract/source.json`。

## 现有caster与最短依赖

|归属/记录|资源与当前历史等级/state|原race→技能|18资格|
|---|---|---|---|
|arlen活动0/1/2|1318/2035/2034，各200/0|1→20、7→15、6→21，均lv7|都不是18；复用T919状态和成功，不重做15/21|
|arlen口袋0/1/2|543×3，各200/0|0→19lv7|不是18；可选已有普通召唤路径|
|arlen口袋3/4|419×2，各106/1|2→14lv7|不是18且须复活|
|1707120702口袋0/1/2|269、208、208，各16/0|1→20lv2|不是18|
|同角色口袋3/4|341/327，各38/1|6→21lv3、7→15lv3|不是18|
|同角色口袋5|278，35/1|5→18lv3|唯一18候选，未活动、须复活且受召唤等级限制|

资产源分别为T919 pet15 actual01.initial_assets与T912 prerequisite-failure.initial_assets，后者是当前记录中最近的六口袋资产。T919源的具体HP/MP不是最新连接权限；CURRENT后续524/525核对无身份/数量变化。T034 `core-icons.md`已证543/419/1318 race列；T894原monster前缀和派生窗口已证其余六口袋与race→技能表，T918独立核2034/2035。技能等级取**当前宠等级**`min(floor(level/15)+1,7)`，不取物种初始等级、主人等级或主人4A。

18：state1必须正常8115或既有NPC复活取得新权威state0，不能以HP字段非零放行。已知主人Lv15，原初始化召唤等级差为5或15，35>15+15，故即使先复活仍不能召唤。若delta15已可信核定，主人至少20；若delta5则至少30；当前运行delta未核，不将任一分支当现库事实。需正常成长/自然取得满足条件的race5宠，或正常满足278前件后，**完整8F/BC确认活动0槽0..2**、fresh等级/MP/存活/代际再开放。不得伪造活动、改等级/DB、借别的角色宠物或以普通口袋槽5作caster。其他race5物种/等级要核各自精确行，不能凭泛族直接开放。

19：arlen200与543200无正等级差前件，现543均state0且HP>0。但三活动槽全满，root须先正常收回一只、确认空槽与身份，再正常召唤选定543，等待实际8F/BC；保留其他活动宠/口袋和543的三个装备及自然耐久。不要连续变更直到上一笔已确认；操作未决时恢复而非换另一只试。首次施放后正常收回、恢复/重登核查使用现工具。此为可推进路线，不表示本任务已经召唤或证明当前网关对每只543的前置都通过。

## 精确配置与19差异

|字段|18候选|19候选|
|---|---|---|
|resource / current pet level / accepted active state|278 / 35 / 0|543 / 200 / 0|
|skill / level / name|18 / 3 / 遮蔽术|19 / 7 / 火球术|
|consumedMp / maxTargetDistance / targetRange|16 / 8 / 0|50 / 8 / 0|
|requireSP / continuityTime / coolTime|16 / 6000 / 5000|24 / 0 / 5000|
|targetClass / pkTargetClass|t1111110 / t1111111|t0000001 / t0001111|
|targetRangeClass / positiveEffect / effectIndex / effectingStat|0 / 1 / 5 / 0|0 / 0 / 0 / 10|
|maxLevel / upgradeType / rquireUpdateType / learningGold / learningSP|7 / 1 / 0 / 10 / 0|7 / 1 / 0 / 10 / 0|

18沿T908 offset1472/16B Data、768/44B Property；**历史variant1仅是资产观察，绝非资格配置**。19新核Data1648/16B=`ff130732080018000000000088130000`；Property812/44B=`030026028e021309e781abe79083e69caf0874303030303030310874303030313131310a07010a0000000000`。用T894同一完整13字段解码器及8字段`<6BHII>`解码，全部字节消费与原表SHA核同。requireSP不是扣主人SP；18和19都耗实际caster MP并用每宠共享CD，不借主人MP/CD。

19的原函数表偏移`8*19=0x98`明确成功槽=`0804d950`，伤害槽`+0x198`=`0804dba0`（T894已归档构造函数窗口）。结合自身原Property，19走现负向单目标怪物路径；不等同主人8，不给客户端伤害公式，也不宣称19与20/21伤害数值相同。正常mask只允许monster关系6；19不能发向主人、自宠或另一自有宠。PK/其它玩家继续不开放。

19可直接依现有pet_target契约增加**精确(543,200)→19lv7、variant0、50MP/距8/CD5000**白名单与可信配置provider，固定98 skill19/kind4/怪id≤1023/忽略身份尾零，99 matching19+本caster相邻MP下降50双证。0/14/拒绝/未决沿已证宠分支分类，**无需45开始**（kind4且effect0）。不能仅改profile：纯codec、sender白名单、session固定expected、UI的支持列表及快捷预览都要同步放行19；原15/20/21视觉白名单不得扩大到19。99尾不当伤害，HP死亡仅走已有权威渠道；首次交付可有真实结果/MP文字，原火球动画另列欠项。

## 18本人目标：建议最小实现契约

单独提供固定18正向入口，复用pet_target共有生命周期/锁/收据规则；不把怪物目标模型改成任意kind通用发包器。建议模块 `pet_positive_skill.py`（codec/纯意图/profile）与 `pet_positive_session.py`（窄会话），root负责现路由/发送及正常页接线。现 `PetTargetCast`硬编码kind4并以双证完成，`SelfEffect`只接受主人1/2/3/7并看主人MP，两者均不能原样实例化成18。

建议正常I面板选择已出战278→选择“本人”→预览“遮蔽术3级、消耗该宠16MP”→取消或一次确认；可挂既有快捷栏但确认仍以fresh身份重核。未具备caster显示具体前件，不显示可点击假能力。首批只本人kind3，原允许宠自己/另一自宠的关系0/2另排，不能把宠目标kind伪成3来索取45。

候选能力：`{profile_id:'own-pet18-level3-self-v1',skill:18,level:3,resource:278,pet_level:35,pet_generation,mp_cost:16,max_distance:8,cooldown_ms:5000,effect:5,target:'owner'}`。配置时长6000仅供说明，**不公布预测剩余效果时间、不本地清效果**。

建议POST `/api/skill/pet-positive` 严格：

```json
{"epoch":1,"request_id":"example-only","caster":{"slot":0,"generation":1,"resource":278,"level":35},"target":{"kind":3,"id":22,"entry_generation":1},"expected":{"skill":18,"level":3,"mp_cost":16}}
```

全部数字只是示例；实际target.id必须等于当前world.player.entity_id、target.entry_generation等于session.entry_generation。99只有10位目标，首批仍限owner id0..1023；拒绝越界，不截断。HTTP不能传owner账号、角色私有槽、identity、原包、任意skill或持续时间。资源等级/profile只能来自已核provider，字段精确且排除bool代int。owner entity和caster槽意义不同，目标不是caster实体或口袋号。

写锁内重新确认online/ready/68、完整当前pets和owner效果快照、同client/zone/world/epoch/entry_generation、owner存活、caster存活state0且完整当前BC/BD属性、原宠身份/等级/代际未变、MP≥16、当前cell与距8、操作锁空闲、每宠CD、无普通攻击/自动结果污染。沿T919已修边界：仅**pending确认前**的反击/战斗归属丢失使未决，完成后的后续怪攻击不能翻写已确认receipt。owner与宠静止的首批门禁是可归属策略，不宣称原版永远禁止移动施法。

开始前要求当前完整 `world.skill_effects` 属于此owner/epoch、effect5空闲；有任何skill占5都禁用本次候选。该空槽检查在write guard重做，**发送后不能继续用“空槽”作continuity条件**，否则本次45开始会被误判冲突。18成功引起的效果变化应由独立observer消费；同槽其他skill开始则终止pending归属。

### 私有98发送接口

复用 `GameClient._send_self_skill_guarded(entity_id,guard,encode,label)`；它已有当前zone与`_self_heal_identity`原对象绑定、写前重核及异常脱敏。身份来源是当前已鉴权uid4B+所选角色slot1B，在实际入区建立，不从公开角色名/HTTP取值。

新增固定窄sender建议 `send_pet_positive_guarded(slot,owner_entity_id,guard)`，内部encoder固定`98, casterSlot,18,3, ownerEntity:u16LE`再拼该helper给出的**私有5B**。encoder只接受slot0..2/ownerID0..1023/identity严格bytes5，不允许任意kind/skill。现 `send_pet_target_guarded`丢弃identity并补零，只适合怪物，不能直接拿来发18本人。targetOwner就是本人账户，targetCharacterSlot就是本人当前角色的私有slot，和caster active slot完全不同。

98/公开日志/错误不得泄露尾；现skill_capture拒绝TX98并保留99尾脱敏，可复用。9A里的source.id是主人实体、source.kind是caster槽；target3/id主人。9A只佐证，不能重复扣MP或作为欠证替代。

### 99 / 宠MP / 主人45与状态

新增纯意图建议 `PetPositiveCast` 接受冻结caster/owner/profile、当前宠MP/maxMP、统一RX barrier，所有三个通道共用严格递增水位。`observe_stats(slot,values,seq)`只认当前caster的已应用BC/BD stat11；自然增长更新相邻基线，恰好下降16才记一次扣费；不明下降/二次扣费/maxMP改变应冲突，不从净差推扣费。`observe_alarm(parsed99,seq)`只认caster槽/18/target3/ownerID；`observe_effect(parsed45,seq)`只认同owner action0且该消息按slot顺序最终effect5=skill18。严格畸形拒绝原子，旧seq忽略，terminal不可翻写。

确认需要三证齐：matching99(1)+caster相邻MP下降16+实时主人45开始`{kind:3,entity:owner,action:0,effects:[{skill:18,effect:5}]}`。在独占唯一意图内允许六种到达排列，不能规定先收到99；既有player MP、66恢复、9A、旧历史45都不能补证。45没有来源caster/level，因此仍需唯一手动意图、当前连接和排除自动战斗，不能单靠45证明谁施放。

|结果/事件|最小判定|
|---|---|
|99=1、MP和开始45齐|confirmed；只表示本次开始已观察，收益/持续长度未验|
|99=0且无本次MP/45|failed随机失败；仍占每宠CD，不自动重试|
|99=14+本宠MP、无开始45|resisted；不等待不存在的成功45，不声明生效|
|99=2/4/6/9且无MP/45|沿已证宠拒绝rejected；仍不读尾|
|失败/拒绝与已到MP/45矛盾；14与开始45矛盾|conflict（或沿现系统统一unconfirmed），保留事实并恢复，不退款/重发|
|其他码、缺任一必要证、超时、换代/退出/断线/来源污染|unconfirmed；新会话只恢复资产/效果当前状态，不补旧确认|
|预览取消|零POST、零98、零CD登记|

当前pet_target纯模型对未知3/5本就不作安全拒绝，18保持这条边界。三证完成后45结束更新当前owner效果而不修改receipt；如45先开始后结束、迟MP最后到达，receipt可以证明“开始曾观察”，页面当前效果必须保持已结束，不能被迟确认重开。

建议public operation沿现收据增量：`{kind:'pet_positive',request_id,skill:18,level:3,caster,target,expected:{mp,cost:16,effect:5},status,mp_observed,result_observed,effect_observed,raw_result,epoch,started_ms,cooldown_until,prior_session?}`；标志是历史证据，当前生效状态始终读既有 `world.skill_effects`。session提供capability/operation/current-live事件，UI继续迟HTTP、旧stream、snapshot/prior不补播放。与负向族共用**按同一pet代际的CD**与共享业务锁/请求ID排他，不能给同一宠开两份独立CD；不得改成主人共CD。

### 覆盖、结束、恢复

T908/T692原`ApplySkillEffectiveTime`旧expiry更长时**函数返回0**，可能仍发99成功，但不产生新45开始；它不是“99返回0随机失败”。初版空槽门禁规避覆盖归属；完整覆盖保留欠项，不宣称支持刷新或重置6000ms。

继续使用 `SkillEffectSession` / `SelfSkillEffects` 原owner模型：66是完整当前快照，45增量按effect slot替换/删除。特别是owner45结束按effect5删除，**即使携带skill7而非18**，也不可改用怪物15的“skill精确结束才删”的观察语义。但这样的结束不能证明“本次18自然期满”；raw结束skill/effect另存证据。owner模型不归属来源、持续时间或收益。

新连接/角色/地图边界将旧receipt标prior，未决封存并只恢复一次，不重发；新66可展示18仍在/已无，但不完成旧三证。当前宠MP恢复回退欠项T747/T751/T874继续保留，不能用本次快照增长抹消。实服root仅一次有意施放，结果可能0/14，按实际结果交付；之后正常收回、退出、恢复/重登核身份、MP/HP和非目标资产，收束明确后继续其他覆盖，不为随机结果刷到成功。

## root精确配置查询与立即分派

不需要普查全表。18当前配置键：`S_Data.s_monster type=278`取type/race并核唯一；`S_Data.s_SkillData(skill_index=18,level=3)`取本表完整8列；`S_Data.s_SkillProperty skillIndex=18`取完整13列。19同理用`type=543`、`skill_index=19,level=7`、`skillIndex=19`。每键计数必须1，字符串按字节/HEX核同（不是不区分大小写collation），数值类型严格，缺行/漂移不能用静态值顶替。T412仅核19 maxLevel7/requireSP24，不足以开放19；静态原表也不证明现库或运行内存。

查询列可直接使用：

```sql
SELECT type,race FROM S_Data.s_monster WHERE type IN (278,543) ORDER BY type;
SELECT skill_index,level,consumedMp,maxTargetDistance,targetRange,requireSP,continuityTime,coolTime
FROM S_Data.s_SkillData WHERE (skill_index=18 AND level=3) OR (skill_index=19 AND level=7)
ORDER BY skill_index,level;
SELECT skillIndex,HEX(name),HEX(targetClass),HEX(pkTargetClass),targetRangeClass,positiveEffect,
       effectIndex,effectingStat,maxLevel,upgradeType,rquireUpdateType,learningGold,learningSP
FROM S_Data.s_SkillProperty WHERE skillIndex IN (18,19) ORDER BY skillIndex;
```

上述SQL仅文档，**本任务未执行**；root还应分别核唯一行计数并保留查询时点。无需查私人密码或登录凭据。278的fresh角色等级/宠state与543召唤身份由实际权威快照核；原召唤delta另为运行参数，不在上述两表中猜造字段。

建议下一批：root先核19配置，分派现负向族19最小白名单/正常入口，正常换宠后一次真实施放和恢复，形成新增可操作覆盖；并行分派18固定本人codec/三证意图与session/UI，以离线合成身份验证权限隔离，能力保持关闭直到真实前件满足。18原自己/另一宠目标、覆盖/随机分支/收益/完整原表现独立验收，不能靠19实测签收。

## 有限验证与交付

`python3 -B docs/evidence/t923-positive-pet-contract/probe.py --sources`已读原固定19两行与15个既有code窗口，输出source.json；默认同命令不带`--sources`验证8个归档SHA、两行完整解码、14只历史宠派生、16个合成99、2个未发送98布局和5项既有owner效果归约，结果见check.json。合成identity是明确伪造测试值，不是账号；没有新生产18/19支持测试。未跑经济/全默认测试，因为只改本任务文档/证据，不据此宣称产品回归全通过。

18/19实际配置、实际施放、拒绝/断线切点、原音画和资产恢复都仍待root。必要材料全部在Git目录，**无独有var、无共享缓存/配置改动**；提交后停止，供root独审、集成、归档和里程碑清理。
