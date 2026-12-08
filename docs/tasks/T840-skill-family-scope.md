# T840 · skill3/7下一技能闭环有限确认

基线 `2e7300c80eed0de73be0a2ad933bb6d093cb984b`。仅离线读取、复用T440/T441/T692/T697/T700/T703/T757和历史资产证据；只写本文件与`var/t840-review`。未修改生产、共享记录、配置、缓存，未联网、登录、SQL、Chrome或控制进程；不声明新增实服成功。

**结论：3反击术和7遮蔽术已具备正常I自用入口、当前可信配置及MP/99/45与66恢复接线，无需重新实现技能族或再查相同配置。下一最快有限闭环选arlen1707已有的3lv5：I选择自己/预览取消→一次50MP施放→skill3/effect3权威开始、结束→完成后恢复。它是首次该技能实际流程验收，不是新增协议或完整反伤系统验收。** 若需要优先防护机制，可在同一受控驱动选择7lv5，不另立配置研究；不要为两编号复制新session。

## 两个技能到底是什么

|技能|原服务端机制与边界|lv1 / lv5当前已核参数|
|---|---|---|
|3 反击术|主动施加本人持续effect3；受到攻击时原`XHERO::DoSkillCounter`检查昏迷槽和反击槽，经`CallPESkill`按存储效果值计算反伤，向攻击者调用Damage，并发送原MRAttack结果。不是学习后永久被动，也不是客户端另发一次攻击。|10MP/3500ms持续/4000ms冷却/累计4SP；50MP/5500ms/6000ms/累计45SP|
|7 遮蔽术|主动持续effect5；原Shield效果值是`1−(10×level+5)×0.01`的float32计算。已定位怪物普通攻击角色分支，将该槽分别用于物理与魔法伤害分量的倍率处理；不是隐身或本地护盾血量。此窗口不证明所有伤害来源、特殊技能都同样处理。|10MP/3300ms持续/3000ms冷却/累计5SP；50MP/6500ms/7000ms/累计50SP|

反击原效果值是`level×float32(0.08)`；通用数学函数乘输入伤害并截断，再由调用路径取u16。该静态结果仅说明服务器语义，**不在网页预测反伤、减伤或精确收益**。3的两个目标mask为`t1110000/t1111110`，7均`t1111110`；当前交付仅self，不据mask扩大宠物、他人或PK目标。

新核原窗口：公式派发表0804d280–0804d854（+300按skill选效果函数，+400数学函数默认）；效果函数0804e200–0804e243；数学函数0804e380–0804e3b1；常量08127b8c/9c/a0；有效期分派0807ab00–0807ab67；反击判定/怪物Damage/结果包080ad580–080ad73a；怪物调用本人反击080c25d8–080c261d；怪物攻击应用本人effect5的物理/魔法分量080c277d–080c2855。后者使用角色外层结构+18a18，与XHERO偏移+6c及effect槽基址1895c相减，恰为slot5×16。不用相似版本说明补证。

## 正常入口、消息和现有覆盖

- 未学角色：NPC267连续前向路径3=`1→53→72→84→121`，7=`1→53→72→88→121`，再预览/取消或唯一201；两者4000GP、学习SP0、前置组0。原LearnSkill创建lv0，必须继续I正常分配至阈值；46/BE/49和对应A7齐证，学习不是施放。T703与provider已覆盖，3/7实际学习仍欠验。
- 已学角色：`web/self-evasion-ui.js`的family和available按完整4A、可信能力、精确level给出I选择；`gateway/standalone.py`提供`self_effect_capabilities`并路由`POST /api/skill/self-effect`。可信`self_effect_profiles.profile()`已覆盖3/7各1–5级。
- HTTP仍只有`{epoch,request_id,expected:{skill,level,mp}}`。私有实体/身份从当前连接获取；`client.send_self_effect_guarded`→`skill_cast.self_effect_request`发送`98 03 skill 03 entity:u16LE identity:5B`。不可由HTTP指定目标或profile。
- `SelfEvasionSession`已参数化skill/level/cost/effect/冷却并复用共享锁、写锁前像、当前owner/epoch、单ID幂等。必须存活、完整资产/技能/本人66效果、MP足够、同effect槽空且无并发未决。占槽保守关闭仍是支持边界，不声称原服务器禁止刷新。
- 确认仍需当前串行窗口**相邻权威MP下降精确cost+匹配成功99+本人45 action0同skill/effect**。任一缺失只保留未决并恢复，不能从HP或HTTP成功推断。45 action1结束；66完整尾表重建/清空，不能倒填旧ACK或重发98，无本地到期。
- 原视觉仅`self-evasion-presentation.js`明确处理skill1 lv1–3；3/7无原动作特效接入。本次正常状态与收据可用不等于完整视觉可用，不可复用回避绿色特效冒充。

## 最小下一实施与前置

T810 actual03已有历史arlen1707 epoch435：MP915、SP90、3lv5/allocated45和7lv5/allocated50；主线当前记录其最终正常offline439。该角色可免学习与升级前件。T828 slot2 epoch441历史则只有1lv2、2lv1、4/8lv0及SP3；即使支付4000GP学到3/7lv0也不足4/5SP，不能为了低级施放临时改规则或假设升级可行。下一实服须root重新读取fresh，历史只用于选路径。

建议仅复用/参数化既有self-effect驱动的角色槽、精确profile、effect包匹配和完整资产基线，移除旧T699固有的“1lv2+药3705+升级4SP”场景前件；不要复制登录/原包/恢复工具。fresh确认3lv5、effect3空、位置安全后，正常I预览取消零POST、一次施放、三证、自然结束，再完成态恢复与正常退出。检查全部非目标资产及原始MP序列，允许已证服务器自然回复，不要求跨恢复MP一定等于最初值减50。若实际当前前件不满足，停该业务写并报告，不自动切另一个未经冻结的技能。

无需生产改动作为本批前件；root可先做受控驱动改动与必要离线场景核对。当前调查已足够决定此安排，停止继续反汇编。若要把“反击在战斗中实际生效”列作该里程碑目标，再以既有怪物战斗流程添加一个明确受击/原MRAttack权威结果子项；本次静态证据与单次自用三证都不能替代它。

## 精确配置缺口及验收欠项

**不存在这两技能self施放/学习参数的待查SQL缺口。** T697 `t697-current-config-02.json`于2026-12-08T12:18:17Z固定查询24完整行、逐键唯一计数1、mask字节匹配并正常console退出；本次离线重新分类全部24行通过，provider SHA一致。T703学习四行报告SHA亦一致。它们不是服务端当前内存证据，下一真实MP/99/45承担实际加载结果核验；没有配置变化信号时无需重查或重做T757（它针对4/8）。

仍单列：3/7真实NPC学习及低级施放；本次所选3lv5首次施放/自然结束/完成态恢复；真实反伤收益与遮蔽减伤收益；原视觉音频；真实拒绝/未决切点、同槽覆盖、PK与外部目标、其它等级。群体/异常特殊槽机制不能按本族泛化。既有1/2的成功或恢复仅复用公共机制证据，不记作3/7实样。

## 本次离线复核与归档

`python3 -B var/t840-review/verify.py`通过：原server及ASM完整SHA一致，T692已归档13代码窗口逐段与原ELF吻合，24静态候选归档自检通过，另8精简窗口及原字节/反汇编/哈希已保存，当前24行重新严格分类通过；未运行实服或重复默认全套测试。

- 原server SHA：`5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`；ASM：`dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea`。读取复用`var/research-sources`，未生成全量反汇编。
- `var/t840-review/evidence.json` SHA：`5b68082b70ba57dc165dabb7dc04eb5887e387c7a0de266239687bca37dc635b`；内含当前14文件指纹、两份历史角色前件摘录及报告SHA、全部新窗口与T697时点/参数。
- T697 SHA `802a92c73ea13eda63fe54f83ef273e8c39d05dd66b53b7b4e3bd440d968c9bb`，T703 SHA `f8adfa68efde5c4fbae11c90f0ca126dbdb08110af771868b523c53722fc9fc2`。

本任务必要新增窗口仅在`var/t840-review`，root里程碑归档时必须连同verify.py/evidence.json一起保存，不能只提交本说明再清理var。未创建分支/worktree，不涉及本任务树清理；交付后停止写入。

root复跑原verify所得SHA与交付完全相同；脚本及原evidence归档docs/evidence/t840-skill-scope。归档版只将ROOT和两历史报告路径改为docs，复跑所得archived-path-replay除两来源path外逐字段相等。未新查SQL。T841复用现driver准备3/7各一次自用激活/结束及恢复，战斗收益仍单列。
