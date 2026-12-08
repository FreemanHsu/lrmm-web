# T722 · 角色火球术8/lv5 → kind4怪物的有限契约

2026-12-08；受托基线 `0ffc7eb`。有限只读研究完成；仅本文件新增，未提交。读 CURRENT、CONTRACTS技能/战斗、T045/T053/T709及其归档，检查实际 `gateway/skill_cast.py`、`client.py`、`standalone.py`、`gameplay.py`、技能session和 `web/gameplay-ui.js`。仓库无 `combat*.py`，普通攻击实际在 gameplay/standalone。未依赖root未提交的资源/表现接线。原PE/ELF/两反汇编整文件SHA重新匹配已有pins。无游戏、API、SQL、网络、浏览器、配置、cache构建或进程操作。

**已有足够事实实施固定8lv5单次攻击，不需要先重建整个技能系统。静态候选为65 MP、切比雪夫距离≤8、共享3500ms冷却、单目标、无持续效果。最关键差异：正常火球伤害不发怪物HP BD；本人的成功99尾u16才是本次服务器伤害量，原客户端用它扣目标HP。致死6E及掉落/成长可能在99之前到达。不能套治愈的目标HP/主人MP/99三证或“目标死亡即取消pending”。**

当前服8lv5配置、当前角色MP/技能/位置/目标全部未核。T716 actual02的 arlen1707、18项技能及历史MP915只是历史前件，不能许可新发送；固定8lv5需要下一次fresh4A/完整角色快照确认。本报告没有真实火球成功、失败、恢复或随机样本，C04不可标完整验收。

## 原入口、目标和98身份

原I/技能窗、两页F栏入口沿T045/T708复用。`skillinfo.sct`第8行名称“火球术”、说明“喷火攻击技能”、maxLevel5，等级1..5脚本170..174；这只是资源映射，已学状态仍只取4A。原目标激活路径 `433570→433340→433533→41cbc0` 将选中的实体对象与角色已学技能编号送入请求；怪物对象kind4，裸id0..1023，不能用资源编号、地图编号或UI序号代替。网页可复用正常怪物列表/地图点选，I面板或快捷栏选8后确认当前怪物；网页显式确认是保守适配，不声称原版多一个确认窗。

原请求严格11B：

`98 03 08 04 monster_id:u16LE target_identity_uid:u32LE target_identity_slot:u8`

- `41cc68–41cc7d`从目标对象 `+2c/+28`取kind/id。`41cc82–41cce8`仅“本人/三只自宠”分支取主人私有identity；其它目标（包含怪物）取目标对象 `+d8/+dc`。**不能把98末5B普遍称为施法者凭据，尤其不能把角色自己的私有uid填入怪物目标来冒充原规则。** 本轮不追怪物构造器，因此未证明原怪物对象这5B的具体初始值。
- 服务端 `HZC_Request_Use_Skill@080dfee0`无条件读取完整字段；target0..3才调用CheckClientInfo。target4在 `080dffb1`仅核id≤1023，完全跳过末5B身份验证，caster3通过已认证连接找到XHERO。这是明确handler事实。
- 最小网页版可采用内部固定零尾 `98 03 08 04 idLE 00 00 00 00 00`，理由是kind4 handler不使用此尾，和已有普通攻击怪物codec零尾策略一致；这是有证据的规范化编码，不声称原EXE必然发零。HTTP不接uid/slot/raw bytes，不公开或记录私有身份。即使复用GameClient私有zone/identity生命周期guard，编码闭包也应忽略identity参数，不能把它发往怪物。
- `XHERO::UseSkill@080b3bd5–080b3c22`按**施法角色当前地图**索引monster，检查存在、状态不是1，再取目标信息；无效目标可直接返回、没有99。必须绑定当前world/epoch/zone、目标key/resource/**entry_generation**；同id重新出现不是同一目标。

## 前置规则与固定配置

|字段|原离线8lv5/8 property|边界|
|---|---|---|
|consumedMp / requireSP|65 / 65|施放扣MP；requireSP是升级字段，不每次扣65SP|
|maxTargetDistance / targetRange|8 / 0|距离含8；不是欧氏或曼哈顿；无范围攻击|
|continuityTime / coolTime|0 / 3500ms|角色全技能共享冷却，不是火球独立CD|
|targetRangeClass / positiveEffect|0 / 0|单目标、负向效果|
|effectIndex / effectingStat|0 / 10|无45持续槽，伤害HP|
|targetClass / pkTargetClass|`t0000001` / `t0001111`|角色→怪物relation6，两mask都允许；不开放PVP|
|maxLevel|5|本次只支持已学精确lv5|

`GetBattleRelation@08079d90–08079e00`对角色→怪物返回6，包括裸id偶然相同也不当self。mask加载、共享MP/冷却预检查复用T045/T053；目标检查 `XMOB::chkPrecondSkillToBeApplied@080c10c0`不存在/死亡为7，资源运行表字节 `0x825cffc + resource*0x98` 的0x80位非零为5。该位数据库字段名仍未映射，不假设所有monster资源均可被施法；不为首批盲扫全monster表。

原顺序：施法者可用/MP/共享CD → 关系mask → 目标条件 → 同图 → 射线 → 距离 → 写共享CD → 公式/抵挡 → 伤害 → 主人MP → 99/9A。`0807c271`调用CheckSkillEnabledMap；角色分支 `0807a820`调用原XMAP连线碰撞（格word+0x1a=1阻挡，T709已有完整归档）。`0807c2a9`调用xGetTileDistance，即max(abs(dx),abs(dy))；超8为3。不能用寻路可达或画面动画到达替代射线/权威位置。

首批建议限制主人已证明静止、无普通攻击/移动/其它业务未决；不自动走近，不自动连续施法，不带宠物普通攻击。目标若处于运动段且不能证明当前距离，应在合法权威位置后重新选择；发送锁内再核条件。这里是网页有限门禁，不能宣称原版不允许走动目标或混合攻击。伤害会触发怪物反击/角色HP变化和死亡结算，必须保留已有被动状态处理，不冻结整个角色stats强行要求不变。

## 伤害、实际回复与死亡：不能沿自疗三证

下面是同SHA原程序的实际handler调用链；**不是本次实服收包**。

1. 公式调度slot8明确指向 `GetSuccessRateByFireBreath@0804dee0`、`GetDamageByFireBreath@0804e090`（初始化 `0804d401/+40`、`0804d5a0/+140`，调度每slot8B）。`CActiveSkillFormula::CallSkill@0804e682`有GetRandom(100)及属性修正，未通过返回0。无需为实施在网页重算伤害/命中率；不从历史角色属性预测本次伤害，不拿一个样本验证概率。
2. 固定property effectingStat10且负向值非零：`0807cc06→0807d229→0807d286`调用ApplyDamage；其kind4分支 `0807a400–0807a453`调用 `XMOB::Damage@080c6c00`并返回传入的服务器伤害u16；返回写入 `-119a`，经 `0807c6b4`写回结果，再由 `0807c780/0807c7fa`放入99/9A。
3. `XMOB::Damage`先加DamageList，伤害小于当前HP时 `080c6c70–080c6c7c`直接减内存HP后返回，**没有调用SetAsyncSTS，没有HP BD，也没有7B普通攻击包**。专门的XMOB::SetAsyncSTS确实可发7B `BD 04 index valueLE idLE`，但那不是本固定HP伤害路径，不能把它设为必需ACK。
4. 伤害≥HP：`080c6c90`设status1、HP0；可能先发78停止运动，随后 `080c6dbd`构造kind4状态1的6E、广播（不排除本人），再 `080c6e15→ProcDeath`。ProcDeath沿已有怪物死亡归属/成长/物品或核心生成处理，不能把掉落出现当拾取成功，不承诺一定掉落。它发生在函数返回与主人MP/99之前；成长属性/任务/掉落消息属于自然结算，不能被新技能session误判无关经济污染而抢先破坏成功窗口。
5. 返回driver后固定主人扣MP通过 `0807c677→0807ca02` SetAsyncSTS11，发 `BD 03 0B currentMP:u16LE`；然后本人99、排除施放者的9A。正常非致死本连接最小回复是**MP BD → 99(1)**，致死可先见**6E及死亡结算 → MP BD → 99(1)**。不能强制HP BD，也不能强制own9A。

|包|本范围解释|
|---|---|
|99严格8B|`99 packed:u16 result:u8 skill:u16 value:u16`；packed=`3<<13 \| 4<<10 \| monster_id`。仅精确本pending、result1、skill8、已验证lv5上下文的尾value可解释为服务器本次伤害；99本身没有level、owner或request_id|
|9A严格11B|source=`3<<13 \| caster_id`、target=`4<<13 \| monster_id`，result/skill/value/level；目标13位布局不套99的10位。固定8lv5成功可同样解释伤害，但本人成功不等待own9A；他人广播不确认本请求|
|6E严格11B|kind4裸id、status1令该怪物HP0及死亡动作；它不单独证明是谁击杀、不替代本次99|
|7B/7C|普通攻击独立事件；不填火球成功，若反击/其它攻击出现应按各自包正常处理|

原client `99@404099→4041b7→41aa80`，kind4分支 `41ab28–41ab55`明确**仅result1**执行 `mob.hp=max(mob.hp-value,0)`；9A沿同一角色表现入口。由此可增加一个仅8lv5→kind4的语义codec/投影，保留现有通用skill_alarm/skill_broadcast默认不输出value的契约。不能把所有技能或失败value统一公开成damage。纯显示可依服务器伤害值扣血，绝非本地公式预测；重复SSE/HTTP/快照/收据不得再次扣血。

最小确认建议：`matching99(result1,skill8,caster3,target4,id) AND caster_mp_debit_observed`；MP用已有相邻权威更新核65扣费工具，不拿HTTP旧MP减65硬压覆盖自然恢复。保存`damage`、`target_generation`及可选`death_observed`，不等怪物BD。伤害事件在原包处理时仅应用一次，确认收据只叙述；客户端不能再因confirmed重复减血。6E先到时保持该代目标的死亡观察，随后99可正常确认；已发后的“死亡”是合法结果，不沿宠疗目标存活守卫直接cancel。新6A/6B同id换代或移除/替换则不向新对象扣旧伤害。若保留已死亡旧代收据上下文，应与可操作活体引用分离。

未知目标/换代/部分回复/超时/断线只保留unconfirmed并恢复；新epoch快照不能补旧ACK。恢复的同id怪物可能是重生/不同实例，不比较它的HP去推旧请求成功。角色MP可能自然恢复；完整受保护资产仍按已有恢复工具核，允许已证自然时效，死亡带来的合法成长/任务/掉落需按原包说明，不能盲报全资产不变。

## 拒绝、随机失败与取消

|结果|handler事实|首批处理|
|---|---|---|
|1|伤害路径、主人扣MP、99；可已有死亡结算|匹配99与本次MP证据后confirmed|
|2/4/6/9|MP不足/共享冷却/施放禁止/技能不可用的前置早退，本次不扣MP、不重置CD|2/4/6沿既有明确拒绝；9失效技能并恢复；不读value、不重试|
|3/5/7/8|距离/关系或目标条件/目标不可用/图或射线前置拒绝；均早于CD和伤害|新增逐码早退测试后可rejected，5措辞须含目标条件；未接完整分类则保守未知|
|0|公式随机激活失败，已写共享CD；早于MP扣费/伤害，99尾没有保证初始化|显示服务器未生效，保留已发生CD；首批若沿已有unknown恢复策略需如实说明，不称免费无状态变化、不自动补发|
|14|BreakSkillBlock未通过，伤害置0、仍走扣MP、99(14)/广播及共享CD|不是成功伤害也不是免费拒绝；首批保留raw/MP观察并恢复，未实现专门结算不能标完整|
|无99|过期/不存在/已死monster可在外层静默返回|有界超时、旧窗口封闭后恢复，绝不重发98|

固定火球有真实随机激活代码，但本报告没有运行样本或概率结论；无需先为罕见失败反复施放。原client `401470`把0/2/3/4/5/6/7/8/9映射消息资源0x90/0x14/0x87/0x88/0x122/0x123/0x124/0x125/0x126；1/14可进入表现，`404135–404177`对0/1/14设本地CD。中文原消息逐文案与Windows反馈本轮未展开，不能自行将0叫“MP不足”。

发送前取消只撤销选择/预览，零98；发送后不能撤销服务器伤害、退款MP或补发。原98为一次即时动作，本handler不设置普通7A预约，也没有本技能撤销请求；既有“停止攻击”72/普通移动针对普通攻击预约，不能当火球撤回。原具体取消鼠标/按键路径未完整跟踪，网页取消零请求是明确实施契约，原快捷键精确行为仍欠项。

## 最小实施面与可复用代码

- `skill_cast.py`增加固定caster3/skill8/target4/id≤1023/零尾encoder；保持原自疗/宠疗encoder。增加受控成功伤害读取器，先复用严格99/9A结构解析，再只对允许的8lv5/目标怪物成功值开放；拒绝值继续不暴露。
- `GameClient._send_self_skill_guarded`的当前zone捕获、guard和异常脱敏可复用，但当前参数entity_id原是主人id，不能直接换成HTTP任意id。内部固定monster closure捕获目标，继续同client/zone生命周期；公开API只接受epoch/request_id/expected skill8 level5及目标 `{key,resource,entry_generation}`，不接协议kind/uid/raw/value。
- `PetHealSession(SelfEvasionSession)`继承链和共同skill_intent/context/requests/共享CD/RX水位/request_lock复用，增加固定Fireball意图分派；不能并列新pending。`observe_skill_alarm`与`observe_skill_stats`在实际最外层session共同分派。原宠疗“目标死亡失效”及“完整宠物/角色前像不可变”不能机械复用到伤害结算。
- `standalone`当前已给每次6A/6B入场 `entry_generation`（510附近），普通entity/update保持；6E死亡和6D移除、原7B/7C扣血已有生产路径。火球99成功应新增一次性skill_damage事件/原包应用，复用已有怪物HP/死亡UI；不要伪造7B，避免普通攻击动作/自动循环误启动。若接远端9A，只处理有证据的8lv5相同怪物代际，保持它与本人ACK不同归属。
- `web/gameplay-ui.js`已有target选择、epoch/stream/world/entry_generation守卫和目标HP栏；技能UI/quickbar复用这个真实目标，显示65MP和共享CD。目标选择/取消不POST，确认仅一次UUID。表现独立于网络结果与普通攻击参战复选框；无法判断当前目标/能力时禁用并说明，不使用调试入口。
- 原普通攻击会污染主人位置证明；本98路径未观察到自动接近/预约移动代码，因此不应仅因发98就复制7A的永久motion_attack_tainted。若主人后续确有普通移动/攻击或位置未知，继续原已有位置守卫，不通过施法清除旧污染。

## 固定等级表现依赖：只列增量

原skillinfo第8行等级5映射 **spl174**；跳转表 `41b028+(8−2)=3` → `41acc2`，lv5还会创建 **spl175**（地址9a26b0对应脚本175）。不是只有一团静态火球，也没有证据在该固定分支随机选特效。

- spl174原首行：`174 [name] 21 1 1 1 1 8 15 1 0 65 65 0 3500`；唯一active槽按T719已知列为trigger1、attach0、pass1、action0、speed2、stationary0、target姿态1、offset0/0、sound94、resource21。
- spl175附加槽：trigger1、attach0、pass4、action0、speed2、stationary0、target姿态1、offset0/0、sound0、resource20。
- 关键资产 **ef021 / ef020 / 0094.wav** 与当前type0装备组合的角色action3，目标怪物自身受击/死亡动作；方向仍沿T719已证目标格−施法格的原方向函数。`attach0`不能套宠疗attach2锚点；pass4不能套ef140后绘制层。具体两特效轨迹/时序、blend、原音轨与Windows对照未核，列有限表现欠项，不阻塞协议/正常单击交付，也不能报原表现完整。

## 下一次当前配置查询建议（未执行）

只需唯一8lv5 data join唯一skill8 property，不查账户/存档、不全表扫描、不查学习价格。字段：data的skill_index/level/consumedMp/maxTargetDistance/targetRange/requireSP/continuityTime/coolTime；property的skillIndex/targetRangeClass/positiveEffect/effectIndex/effectingStat/maxLevel；两mask长度和binary精确等式；两个键COUNT唯一。NULL用−1、LIMIT2，恰好1行才可接受。

```sql
SELECT COALESCE(d.skill_index,-1),COALESCE(d.level,-1),COALESCE(d.consumedMp,-1),COALESCE(d.maxTargetDistance,-1),COALESCE(d.targetRange,-1),COALESCE(d.requireSP,-1),COALESCE(d.continuityTime,-1),COALESCE(d.coolTime,-1),COALESCE(p.skillIndex,-1),COALESCE(p.targetRangeClass,-1),COALESCE(p.positiveEffect,-1),COALESCE(p.effectIndex,-1),COALESCE(p.effectingStat,-1),COALESCE(p.maxLevel,-1),COALESCE(LENGTH(p.targetClass),-1),COALESCE(CAST(p.targetClass AS BINARY)=CAST('t0000001' AS BINARY),-1),COALESCE(LENGTH(p.pkTargetClass),-1),COALESCE(CAST(p.pkTargetClass AS BINARY)=CAST('t0001111' AS BINARY),-1),(SELECT COUNT(*) FROM S_Data.s_SkillData dc WHERE dc.skill_index=8 AND dc.level=5),(SELECT COUNT(*) FROM S_Data.s_SkillProperty pc WHERE pc.skillIndex=8) FROM S_Data.s_SkillData d JOIN S_Data.s_SkillProperty p ON p.skillIndex=d.skill_index WHERE d.skill_index=8 AND d.level=5 LIMIT 2;
```

候选20数：`[8,5,65,8,0,65,0,3500,8,0,0,0,10,5,8,1,8,1,1,1]`。SQL表观察不等于运行内存；root复用已有版本/配置来源核验及固定查询工具，漂移停止本能力而不自动接受。目标资源0x80条件字段只有出现具体阻碍时再做单点映射，当前不用它延伸为全怪物研究。

## 有限验收与准确欠项

实施可立即进行：codec/单pending/怪物generation绑定/成功伤害投影/MP双证/正常目标UI。最有价值离线例：非致死只有MP+99可确认；死亡6E先到不撤销；同id新generation不能承接旧伤害；重复收据零重复扣血；99失败尾不解析；旧epoch/未知/部分恢复零重发；普通反击/死亡成长正常应用不污染skill归属；取消零98；共享CD不独立。

root下一授权正常会话先被动确认fresh8lv5和MP≥65、存活/可靠位置及合法当前怪物，先取消一次零请求，再明确单次施放。核请求数、MP更新、匹配99与damage、非致死HP或6E/死亡结算、正常退出和完整恢复。不得用自动循环追成功或随机失败。第一次如自然失败0/14，保留原结果和资产/CD证据，按队列继续，不把失败改名成功；当前拒绝与未决恢复、致死/非致死另一分支、远端9A、资源完整轨迹和Windows对照列验收欠项。成功后的恢复不能代替发送中断切点；恢复怪物不是持久角色资产，不以重生HP反推保存。

## 本轮离线证据归档

下列新增窄窗口从已匹配原PE/ELF逐VA提取，连同固定两个表行与SCT原文存于本文件，不依赖临时var存活。T045/T053/T709已归档的公共98、99、9A、MP setter、距离/射线/CD窗口直接复用，不重复全套验证。仅核新窗口与固定数据/跳转；未跑生产全默认，因为本任务没有实现修改。两次只读辅助命令分别因Path类型和顺带读取不存在spl176失败，随后修正为固定路径/实际跳转175；没有数据或业务变化，不据此派生新驱动。

<!-- T722-ARCHIVE -->
```json
{
  "source_sha256": {
    "client": "666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a",
    "server": "5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb",
    "client_asm": "baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e",
    "server_asm": "dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea"
  },
  "anchors": [
    {
      "source": "client",
      "va": "0x41ab03",
      "end_exclusive": "0x41ab55",
      "label": "kind4 result1 applies returned damage to displayed HP",
      "hex": "8d542444528d44241850b978c19e01e8a926ffff8b003b057cc19e010f846d0400008b7010807c2448018b44244c75220fb78e300100000fb7d02bca85c97e0966298630010000eb0966c786300100000000",
      "sha256": "aedef3845b2904da5a16a36d942e700fb5ae5215acc6148f1c2a6d903de8b124"
    },
    {
      "source": "client",
      "va": "0x41acc2",
      "end_exclusive": "0x41ace7",
      "label": "skill8 level5 adds script175",
      "hex": "6a016a006a01568bcd57e83fcc010066837c2450050f8519020000b9b0269a00e902020000",
      "sha256": "e20a4914767ce8bc3287cc9c52ce1b390e817fc127ad4bbf163162ca82eeafb5"
    },
    {
      "source": "client",
      "va": "0x41b02e",
      "end_exclusive": "0x41b02f",
      "label": "skill8 jump-table selector3",
      "hex": "03",
      "sha256": "084fed08b978af4d7d196a7446a86b58009e636b611db16211b65a9aadff29c5"
    },
    {
      "source": "client",
      "va": "0x41b008",
      "end_exclusive": "0x41b00c",
      "label": "selector3 target41acc2",
      "hex": "c2ac4100",
      "sha256": "edd1418d77c6b90cac5d6e75cdd74228c893fab2a741eb19bf3a98d4716c19f5"
    },
    {
      "source": "server",
      "va": "0x80dff37",
      "end_exclusive": "0x80dff65",
      "label": "target4 skips identity",
      "hex": "89f280fa040f879e000000746d0fb6d88b45f0895c2408894424040fb7c7890424e883aafaff84c00f84eb000000",
      "sha256": "5014db6bad50e3a618f482b2928a073c1ea3f5844e5f0df7da2ee17d605473e8"
    },
    {
      "source": "server",
      "va": "0x80dffb1",
      "end_exclusive": "0x80dffb8",
      "label": "monster id10 limit",
      "hex": "6681ffff0376ad",
      "sha256": "f669c3df886436953477951d771dbf915aad7fc349573138776e411e9bf7cd38"
    },
    {
      "source": "server",
      "va": "0x80b3bd5",
      "end_exclusive": "0x80b3c27",
      "label": "own map live monster lookup or silent return",
      "hex": "6681ffff030f8700ffffff0fb7c78b8a6cda010069c0240500008d140880ba14e41000000f84e1feffff80ba3ee41000010f84d4feffff8d55d88d840810e4100089542404890424e81ed40000e909feffff",
      "sha256": "b728f61e2e134ba0d30567e393e9e5d4ea1cfc7b5db60241c81d48b7e18a33e1"
    },
    {
      "source": "server",
      "va": "0x80c10c0",
      "end_exclusive": "0x80c10f9",
      "label": "monster preconditions including resource bit",
      "hex": "5589e58b450880780400742680782e0174200fb740125d69c0980000000fb680fccf250883e0803c0119c083e0fc83c005c35db807000000c3",
      "sha256": "7fb3a629fafdd60bea913feb20ed0786a8060a0a1007075e70a381a4b6bb4433"
    },
    {
      "source": "server",
      "va": "0x807cc01",
      "end_exclusive": "0x807cc13",
      "label": "HP negative value dispatch",
      "hex": "6685c9745580bd5feeffff0a0f8416060000",
      "sha256": "2f2f20dddb7118aa914e7e5fb68cdb6c37e5ed15a7ce63c319eb8c6f9fd7e763"
    },
    {
      "source": "server",
      "va": "0x807d229",
      "end_exclusive": "0x807d297",
      "label": "damage return captured for reply",
      "hex": "0fb7c18b9554eeffff8b8d58eeffff894424248b8550eeffff895424188b9580eeffff894c24208b8d38eeffff8944241c8b8540eeffff8954240c8b5508894c24148b8d44eeffff894424108b8548eeffff891424894c240889442404e815d0ffff66898566eeffffe9c4f9ffff",
      "sha256": "ba1085fbd680ce32b79290117e42efd5c21140f7e977f542fe7733537f2d6b75"
    },
    {
      "source": "server",
      "va": "0x807a400",
      "end_exclusive": "0x807a458",
      "label": "apply damage monster call and return",
      "hex": "0fb645e00fb775dc894424108b4514897424148944240c0fb745e2894424080fb645e1894424040fb745de0fb69000c0250869c72405000069d25ca22b000315e00510098d841010e41000890424e8adc70400e919ffffff",
      "sha256": "cc5cf2a6082492bdc00774f493892952e47e5e176062554b74d9a183a3ff878d"
    },
    {
      "source": "server",
      "va": "0x80c6c00",
      "end_exclusive": "0x80c6cb9",
      "label": "monster nonlethal no BD; death status and zero HP",
      "hex": "5589e583ec48895df48b5d088975f80fb64d0c897dfc0fb755108b7d14807b04000fb645180fb7751c7455807b2e01744f0fb6c00fb7d2668945ee0fb6c1668945f00fb7c6897dea668955f2c74424140100000089442410897c24048b45ee668954240c891c2489442408e890c6ffff0fb743766639c673176629f0668943768b5df48b75f88b7dfc89ec5dc38d7600c6432e010fb683cd0400008b0df40510093a83cb04000066c743760000898bf40400000f8467010000",
      "sha256": "9ef78a5939f469b4bcad38f1efd2d1583be94a9ce1d27384e70786da9d4fb991"
    },
    {
      "source": "server",
      "va": "0x80c6d79",
      "end_exclusive": "0x80c6e1a",
      "label": "death6E broadcast then ProcDeath",
      "hex": "c744241c00000000c7442418000000000fb683cc040000894424140fb683cb040000c744240c01000000894424100fb703c744240404000000c70424202a250889442408e8ee740000c744241802000000c744241402000000c7442410ffffffff0fb683d80400008944240c0fb683d7040000c7442404202a2508894424088b83c4040000890424e8aa9500008b75f8895d088b7dfc8b5df489ec5de986f9ffff",
      "sha256": "36bdf16a9d71d0d4b3c6bc86de1c059f6f209540b2f0a949b46691ce60393e63"
    },
    {
      "source": "server",
      "va": "0x807c6b4",
      "end_exclusive": "0x807c6d3",
      "label": "output value and result1/14 dispatch",
      "hex": "8b45100fb79566eeffff80bd65eeffff01668910747780bd65eeffff0e746e",
      "sha256": "f98e161546ff1cffe128d6430956cc3be82f0008b9f87580f92c2b77bf50905a"
    },
    {
      "source": "server",
      "va": "0x807c77b",
      "end_exclusive": "0x807c7d8",
      "label": "success99 value and queue",
      "hex": "e8d03300000fb78566eeffff8b8d3ceeffff8b9554eeffff893c24894424180fb68565eeffff894c24148b8d44eeffff89542408894424108b8538eeffff894c24048944240ce83a1c05008b8548eeffff897c2404890424e8e87f0600",
      "sha256": "7022dfc8947045a9c2cf1a3d872dfc325659d8c6536fa67ac22b75951fa836a7"
    },
    {
      "source": "server",
      "va": "0x804d401",
      "end_exclusive": "0x804d408",
      "label": "skill8 success formula pointer",
      "hex": "c74140e0de0408",
      "sha256": "523bd3dc36d802826edcc388126dc8e0eefb6a1e9b736d1c70f5364df1fa73f8"
    },
    {
      "source": "server",
      "va": "0x804d5a0",
      "end_exclusive": "0x804d5aa",
      "label": "skill8 damage formula pointer",
      "hex": "c7814001000090e00408",
      "sha256": "596e998fd90ebeed3ee8b97ff686541340125fbbf0f3ac02850442f5fcce750d"
    },
    {
      "source": "server",
      "va": "0x804e682",
      "end_exclusive": "0x804e69c",
      "label": "random and per skill formula dispatch",
      "hex": "c7042464000000e8721603008945e489f00fb6d08b0cd3f6c101",
      "sha256": "af282c3c891e697990cb5ab75a3f96c51d255a6683a9565b7f58c1c97ec3ad0b"
    },
    {
      "source": "server",
      "va": "0x804e6f2",
      "end_exclusive": "0x804e710",
      "label": "formula failure returns0 before damage",
      "hex": "3b45e47f190fbf45e231d23945e47c0e83c43c89d05b5e5f5dc38d742600",
      "sha256": "148079e2517fcfd46ac17b2e7696c63f6dcd2ecca7e7411464abe6b1e56016f6"
    }
  ],
  "table_sha256": {
    "s_SkillData.frm": "9f4bf2563f0bf8269510253dc9993031daaade0ff3ae376fbe3ebc32900c0835",
    "s_SkillData.MYD": "5d1e9b9d12dd39de495010fcc305ea26f8399567246d8c2ffd408a127dfac9fd",
    "s_SkillProperty.frm": "3cf2b4ec7c827d37cd1ec66daec5b8824086071c7418fdd8fc0e5136dcecdb60",
    "s_SkillProperty.MYD": "412ff925becf4b2eaf231577a8010a6d890b8f8efa10dc5dfc21d304918afea9"
  },
  "static_rows": [
    {
      "source": "s_SkillData.MYD",
      "offset": 736,
      "hex": "ff0805410800410000000000ac0d0000",
      "sha256": "6866195e56d7b24d48a3df4db58ddb9166ee43b6152fe7d2f281618f914bfc47"
    },
    {
      "source": "s_SkillProperty.MYD",
      "offset": 308,
      "hex": "030026028e020809e781abe79083e69caf0874303030303030310874303030313131310a0508701700000000",
      "sha256": "5c2da6d07f8edfb64342644d993031d6b48e677dd0062a9870213c7a72e17b69"
    }
  ],
  "sct": [
    {
      "source": "data/script/skillinfo.sct",
      "sha256": "ef4dcddfafb61ae594a2fdd6a4bf1a3230fa0c146be990d35b2bd3f9773d0899",
      "plaintext": "8\t火球术\t5\t170\t171\t172\t173\t174\t-1\t-1\t0\t0\t0\t1\t1\t0\t0\t0\t0\t1\t喷火攻击技能"
    },
    {
      "source": "data/script/spl174.sct",
      "sha256": "12d851744f725f5bf390cf4cb6f6b83d69516e90718a339da3d85987dd81992f",
      "plaintext": "174\t宏饭胶\t21\t1\t1\t1\t1\t8\t15\t1\t0\t65\t65\t0\t3500\r\n1\t0\t0\t0\t0\t0\r\n1\t0\t0\t0\t0\t0\r\n2\t0\t0\t0\t0\t0\r\n0\t0\t0\t0\t0\t0\r\n1\t0\t0\t0\t0\t0\r\n0\t0\t0\t0\t0\t0\r\n2\t0\t0\t0\t0\t0\r\n0\t0\t0\t0\t0\t0\r\n1\t0\t0\t0\t0\t0\r\n0\t0\t0\t0\t0\t0\r\n94\t0\t0\t0\t0\t0\r\n21\t0\t0\t0\t0\t0\r\n阂阑 徽绢 傍拜窍绰 扁贱\t阂阑 徽绢 傍拜窍绰 扁贱\r\n"
    },
    {
      "source": "data/script/spl175.sct",
      "sha256": "54313856203c3365ee35165e9080f890aa33e91ac6d108cddbb8bb4039e5a12d",
      "plaintext": "175\t宏饭胶\t20\t1\t1\t1\t1\t8\t15\t1\t0\t0\t0\t0\t0\r\n1\t0\t0\t0\t0\t0\r\n1\t0\t0\t0\t0\t0\r\n2\t0\t0\t0\t0\t0\r\n0\t0\t0\t0\t0\t0\r\n4\t0\t0\t0\t0\t0\r\n0\t0\t0\t0\t0\t0\r\n2\t0\t0\t0\t0\t0\r\n0\t0\t0\t0\t0\t0\r\n1\t0\t0\t0\t0\t0\r\n0\t0\t0\t0\t0\t0\r\n0\t0\t0\t0\t0\t0\r\n20\t0\t0\t0\t0\t0\r\n阂阑 徽绢 傍拜窍绰 扁贱\t阂阑 徽绢 傍拜窍绰 扁贱\r\n"
    }
  ]
}
```
