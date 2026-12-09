# T936 · 角色9虚弱术普通怪物单次意图

基线 `b9e66831e7046b6b25d7cd25009986111e65a92d`，2026-12-09。只完成离线纯意图与原始候选；未接公共Session、codec、HTTP、UI或当前配置，未登录、施放、SQL或修改共享缓存。历史539无9，学习及fresh完整4A由T935/root另验。本文件不把原候选或主线另有部署核对等同当前角色可施放。

## 五级原始配置与来源

原 `s_SkillData.MYD` 五个独立16B行在752/768/784/800/816，逐行解包 `<6BHII`（首字节255）并与固定值匹配；不是按lv3外推。

|等级|MP|距离/range|累计SP门槛|名义持续ms|共享CD ms|
|---|---|---|---|---|---|
|1|40|8/0|5|5500|6000|
|2|50|8/0|15|6000|6500|
|3|60|8/0|25|6500|7000|
|4|70|8/0|40|7000|7500|
|5|80|8/0|55|7500|8000|

原Property offset352、44B：skill9虚弱术；targetClass `t0000001`、pkTargetClass `t0001111`；targetRangeClass0、positiveEffect0、effect6、effectingStat10、maxLevel5。upgradeType3、rquireUpdateType2、learningGold70000、learningSP0仅原配置事实，学习流程归T935。SP是累计等级门槛，不是施法支出。普通关系6允许怪物；不据PK掩码开放其他玩家或宠物。

所有行、原字节/SHA与8个新增ELF/反汇编窗口见 [fixture](../../tests/fixtures/owner_weaken_contract.json)。共同mask、目标验证、98、MP/99/9A、随机0、14、效果保存/覆盖及目标kind3才发45开始的窗口直接复用 [T933](t933-owner-poison-contract.md) 与其固定fixture；45怪物结束与缺少全量效果恢复复用 [T734](../tasks/T734-monster-status-contract.md)，不重复全量研究。

## 必须保留的9自身差别

原9 success槽+0x48→`0804df30`为基础100，但共同随机及修正仍可产生0，不承诺必成。即时数值槽+0x148→`0804e0e0`实际为`80*level+100`；effect槽+0x348→`0804e270`是另一独立函数。`0807cbfd`遇effectingStat10跳`0807d229`并调用`ApplyDamage@0807a2a0`，之后继续效果路径。**所以不能把9称为无即时伤害的纯昏迷，也不能把静态180/260等直接当实际伤害。** 本任务不扩展捕获尾许可、不解释99尾、不本地扣HP或修改怪物攻击力。实际伤害、抵挡/减免及攻击减弱数值归后续权威证据。

同次99(1)和消费仅证明施放处理完成；原效果槽若已有更晚expiry可拒绝刷新，不能宣称刷新了完整名义时长。kind4不发目标本人45开始；99可支持原客户端式成功指示，但本纯意图不创建效果状态。结束通道沿45 kind4/action1中skill9/effect6；没有怪物全量效果快照证据，重新入场或新连接状态为未知。禁止timer到点清状态，禁止拿本人66效果表恢复怪物。

## 固定接口及root接线边界

```python
from owner_weaken_profiles import profile, validated_profile
from owner_weaken_intent import OwnerWeaken
candidate = profile(level)  # 仅1..5原始候选；没有默认等级
pure = OwnerWeaken(request_id, target, before_mp, barrier, profile=candidate)
pure.public()
pure.observe_owner_stats(values, seq)
pure.observe_alarm(parsed99, seq)
pure.observe_target_state(entry_generation, status, seq)
pure.finish('unconfirmed')  # 或conflict
```

构造与MonsterStun一致，但未显式传profile会拒绝。`validated_profile`只接受完整精确原候选及严格字段类型；`CURRENT_CONFIGURATION_VERIFIED=False`，没有伪造current evidence。root须另用可信部署核对、fresh完整4A里唯一9和当前等级、主人存活/MP/静止/无普通攻击未决、当前怪物/代际/静止/距离、唯一pending/写屏障。技能不存在或0级时不开放。本纯对象不核会话、地图、射线或当前学习权限。

收据沿MonsterStun，仅`kind='owner_weaken'`、`skill=9`、level为冻结等级；target仍精确`{key:'4:0..1023',resource:1..65535,entry_generation:正安全整数}`。expected是冻结`{mp,cost}`，status为pending/confirmed/rejected/unconfirmed/conflict，布尔为mp_observed/success_observed/death_observed，匹配结果后有raw_result。无damage/value/HP/效果active字段。首个匹配99成功和相邻主人stat11恰减本等级消耗双证才确认；自然回复更新MP基线，顺序可颠倒。

root应在既有codec增加固定请求`98 03 09 04 <entity:u16LE> 00 00 00 00 00`，entity仍≤1023、禁止截断；尾为怪物忽略的规范零尾，不是目标私有身份声明。响应继续用既有严格99/BD/45/44，不能为9建立独立pending或角色CD。公共`skill_rx_seq`、epoch/world/client/zone及entry_generation由root绑定；目标移除/换代、归属改变必须先finish，再隔离晚到包。当前代死亡可留下观察，不自行取消双证收据或复活目标。

结果1等双证；2..8在未见消费或成功时为rejected，已见任一则conflict；0/14/9及未知码保守unconfirmed并交root恢复，0/14不是免费拒绝。0已进入共用CD、14可能扣MP；root按既有owner策略对0/1/14锁共享CD，不套宠物独立CD或resisted终态。不明/超时/缺证关闭窗口，终态锁存且不重发。拒绝与未知不解释99尾。

## 离线验证与欠项

`test_owner_weaken_intent.py` 10项：五级两种收包顺序；严格profile漂移/缺省拒绝；相邻MP和自然回复；全256结果及部分证据冲突；错误caster/skill/target；尾值不外泄、重复幂等；超时锁存；序号/死亡代际；原子输入拒绝；冻结输入/输出隔离。使用真实codec的合成99，不称真实服务器样本。新增10项与既有MonsterStun/Fireball纯意图共44项已通过；原件重建与归档完全一致，git diff --check通过。

复现命令（不写原件、网络、SQL）：

```sh
PYTHONPATH=tests/unit:gateway:tools python3 -B -m unittest test_owner_weaken_intent test_monster_stun_intent test_fireball_intent
python3 -B tools/research_owner_weaken.py
python3 -B tools/research_owner_weaken.py --sources --source-dir /Users/jun/Repos/lrmm-web/var/research-sources
```

`--sources`核原ELF/asm完整SHA与原root镜像四表SHA，逐VA/行重建fixture；默认仅核提交归档，明确不声称重新核原件。新增证据全部跟踪入Git，无独有var产物。

未验：当前部署/学习/完整4A授权（root另负责）、实际98及MP/99、成功/随机0/14/拒绝、即时伤害/攻击减弱、45自然结束与覆盖、未决断线/完成后恢复、原视觉/Windows对照。公共共享锁/CD、HTTP参数漂移、实际目标换代的零写入需要root集成测试；本纯模块测试只证其接口边界，不冒充Session已接。无需为这些欠项扩大本任务或继续驻留。
