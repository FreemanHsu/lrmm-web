# T692 · 角色自用持续效果机制族

基线 a51bc21，隔离分支 codex/t692-skill-family。离线交付；只增加独占模块、专项测试、本记录、精简原证及复验工具。没有联网、登录、SQL、Chrome、进程、配置或共享缓存操作。不改公共技能会话/UI，不修改 CURRENT/FEATURES/CONTRACTS。

**可复用既有回避术的三证意图与效果归约机制，但现有硬编码不能直接复用为发送入口。首批有限范围为角色 1回避、2强击、3反击、7遮蔽，等级分别1–7、1–7、1–5、1–5，共24组；仅目标自己。** 这不是24组已实服可用。当前可信配置/实际使用沿T442/T451/T452仅覆盖1lv1；新增配置必须经root可信provider核对才开放，现有模块没有接线或开放任何能力。

## 原件与适用条件

`docs/evidence/t692-skill-family.json`归档四张原表SHA、4个候选完整44B property窗口、24个候选完整16B data行、另7个排除条件原表窗口、13个原程序机器码窗口及其SHA。已实际只读复验原ELF SHA `5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`、原ASM和全部4表；默认验证不依赖临时目录。原MYD是历史静态快照，不是当前内存或DB。

Property窗口偏移0/44/88/264。四个块头及压缩标志均为`03 00 27 01 92 02`，name均9字节、两个mask均8字节，所有字段宽度和零字段位置保持一致；对照已核T442的skill1命名字段，而不是编写/宣称任意MyISAM解码器。块内6=skill；18:26/27:35=两mask；35=positiveEffect1；36=effect；37=maxLevel；38=upgradeType2。零压缩字段与skill1完全同布局。完整块入档，可复验精确变更而不猜短块缺位。T442原报告SHA绑定校验其skill1 property字段，当前新增字段仍需独立查询核对。

|原技能|等级|effectIndex|targetClass / pkTargetClass|机制|
|---|---|---|---|---|
|1 回避术|1–7|1|t1110000 / t1110000|自用单目标持续效果|
|2 强击术|1–7|2|t1110000 / t1110000|同上|
|3 反击术|1–5|3|t1110000 / t1111110|同上；不据宽mask开放PVP|
|7 遮蔽术|1–5|5|t1111110 / t1111110|同上；effect不是skill ID|

共同：targetRangeClass0、positiveEffect1、effectingStat0；data的maxTargetDistance8、targetRange0。MP/requireSP/duration/cooldown全部按24原行逐项保存，不按公式补齐。例如2lv4为26MP、2lv7为60MP；7lv1持续3300ms而共享冷却3000ms；1lv2冷却4500ms。requireSP仅阈值，不是施放扣SP。原16B行布局复用T045/T409的FRM字段证据，不重新研究。

原`loadSkillProperty@08083a90`完整窗口将两mask解析为+0x1f/+0x17，字段4/5/6/7放+0x27/+0x28/+0x29/+0x2a。`CallSkill@0807bc02–0807bc45`加载range/effect/stat；`0807c0ab–0807c111`按PK状态取mask、GetBattleRelation的0关系校验后直达自身路径，略过外部距离/目标检查。四行两个mask的自身位均1；这只证明self可选，不是任意目标通行许可。

`AmountSkillFormula@0804d280–0804d854`完整构造表初始化32槽，1/2/3/7的成功函数分别0804de30/40/50/0804ded0，均返回基础100；没有为这四ID覆写+0x100伤害或+0x200恢复槽。默认0804e830/40返回-1，经`0804e650`变为零即时伤害/恢复量；效果值分别走各自+0x300函数，**不由网页计算效果强度或战斗收益**。基础100不等于所有状态下必成功：共同公式还读成功率修正并调用随机源，不能据此把未知/失败99视为安全拒绝。

`0807c3f5`以rangeClass0走单目标，`0807cd02–0807cdd0`将duration/effect/skill/level送`ApplySkillEffectiveTime`，最后返回写入45条件标志；`0807adc0–0807ae27`对effect1/2/3/5均走普通角色效果槽，绕开10/11/12/13/14特殊处理。MP权威BD仍在0807ca02–0807ca27，99在0807c77b–0807c7d3，成功活动45在0807c88a–0807c8d5。完整66恢复和45结束严格复用T441，不以恢复补旧ACK。

**同槽覆盖边界**：0807ad71比较旧expiry与当前tick+duration，旧值更大则返回0，不重写槽；相等或更小才更新。该函数返回值决定45开始条件，所以仅99/MP不能证明新效果开始。本批使用完整当前66/45模型检查目标effect槽空闲，槽内任何skill都阻止候选；这是一条保守交付范围，不宣称原版禁止所有覆盖，也不以本地duration到期清槽。

## 明确排除

- skill6即时自疗继续用既有HP/MP/99机制，不能套45谓词；skill12群疗、11群晕、13圣火等范围技能不经本批单目标契约。对应property不是本批相同模板，原data有targetRange4（11/12/13）。
- 4晕迷、5抢夺、8火球以及23–31其它机制均不在白名单。原4/5/8的块头/压缩标志、self mask、effect/stat条件与本族不同；不以相同98通道或基础成功函数推断兼容。原effect10/11/12/13/14特殊处理分支不可混入。
- 宠物14–22不能从角色4A持有推定，caster和获取技能路径不同；不允许宠物、怪物、其它角色目标。
- level0、超原表等级、未知技能、配置缺行/重复/漂移、字段类型错误全部不给候选。学习/升级费用、批量SP、效果视觉资源、同槽刷新、拒绝分类、真实恢复/随机结果/战斗收益均不在本次验收内。

## 最小接线约定

`gateway/skill_family_profiles.py`仅提供纯配置与前置分类：

1. `original_profile(skill,level)`返回冻结候选或None，**不能当权限**。`configuration()`返回新的`skill_data`8字段与`skill_property`8字段期望；根可信provider应一次核此族所需行，保留来源/时点和每键唯一性，不接受HTTP传入profile。
2. `classify_configuration(skill_data,skill_property,data_count=1,property_count=1)`严格匹配上述全部字段、Python类型和可信查询的唯一行计数，返回候选或None。数据/properties缺字段、多字段、bool代int、不同mask/MP/时长/效果都关闭，不用静态值顶替漂移值。当前加载内存仍由实际权威结果验证。
3. `session_parameters()`返回与原evasion profile同形状的7字段（skill/level/target/mp_cost/effect/cooldown_ms/duration_ms）。需root把SelfEvasion/Session的public、alarm、45匹配和当前技能等级检查参数化，并让GameClient从受控白名单编码该skill的98；身份仍只来自当前连接。不要把2/3/7交给固定skill1 sender，不从客户端接target/entity/owner/profile。
4. 完整当前技能4A中存在精确level、当前角色存活/MP足够、资产与共享操作锁/写锁guard/epoch和owner边界保持；`effect_slot_available(profile,current_effects)`只在已验证当前kind/entity/epoch/角色绑定之后调用。helper本身不判断归属也不代替完整快照验证，写锁内需再核同槽仍空。
5. 三证保留T456的**相邻权威MP下降恰好cost**（增长不当扣费）、匹配自身skill的99(1)、当前目标effect槽45开始携带相同skill。新族仍不得把未知99当无消费拒绝；未决恢复不重发，不补旧ACK。cooldown用被选profile共用既有共享冷却。duration仅配置说明，不能本地结束。
6. 本次无需更动公共学习/分配入口。能用当前已有技能的角色先以正常I流程交付代表机制；若另角色没学所选技能则是独立C03前件，不能虚构已拥有或绕NPC学习。

## 验证与交接

`python3 -B -m unittest discover -s tests/unit -p test_skill_family_profiles.py -v`：7项通过，含24组合原字节对照、逐配置字段/类型漂移拒绝、缺/重复行、同槽别技能/未知完整性/伪造profile、非均匀MP及冷却。`python3 -B tools/research_skill_family.py --full-source`：24 data行、4 property块、13机器码窗口与全部原件指纹通过。没有运行全默认、网络或游戏验证。

交付仅分类模块和可审证据，不把原表匹配或测试计数当“新增玩家入口完成”。实际2/3/7施放、真实MP/99/45、自然结束/完整66恢复、原表现和特殊拒绝尚未验收；root可按一组完整可玩机制组织接线和代表验收，无须每编号重开研究。必要产物均在Git内，无独有var。提交后停写，root统一核验集成/补丁等价并在有限里程碑清理本工作树和任务分支。
