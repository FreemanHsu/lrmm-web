# T894 · 首个自有宠物手动技能：20/lv2 → 当前怪物

基线 `ac80e4d8e9534e575294dde1ff019ad5909e5cfd`。结论：**首批选择现有269马尔伊诺（或相同机制208）的2级虚弱术，具备最小协议与状态实现契约；当前配置核同和首次真实施放仍由root执行。** 本任务只有离线原文件/历史证据/合成检查，无实服、API、SQL、浏览器、配置或凭据操作，不改变功能矩阵状态。无需先普查全部宠技或公式。

## 六宠候选与技能来源

历史来源仅 `docs/evidence/t891-equipment-root/finish/report.json.initial_assets.pets`，不是当前连接、位置或可立即施放证明：

|原口袋|资源|历史等级|原s_monster.race|推导宠技/等级|
|---|---:|---:|---:|---|
|1:0|269|16|1|20 虚弱术 / 2，首选|
|1:2|208|16|1|20 / 2，同族备用|
|1:3|341|38|6|21 大地之力 / 3，仅候选|
|1:4|327|38|7|15 昏迷术 / 3，仅候选|
|1:5|278|35|5|18 遮蔽术 / 3，仅候选|
|1:6|208|16|1|20 / 2，同族备用|

原 `LoadSMonsterData@08081aa6` 把数据库第2列race写入 `s_monster[type*0x98]+0x1d`；原MYD五个精确前12字段窗口和monster.sct五行一致。`SetUsableMonsterSkills@0807ab70` 只处理分类参数2，显式override=0时race0..7依次映射19/20/14/17/16/18/21/15。非零override另有分支，**本批不允许浏览器传override，也不把s_monster.skill当自有宠技能覆盖**：原口袋加载 `0806198c`、新核创建 `0809a02f`、出战升级 `08099bbb` 均传override=0。

等级来自宠物当前等级，原乘除链 `0807abc3` 在已知0..200域等价 `floor(level/15)+1`，再截到 `s_SkillProperty.maxLevel`，有效1..9。269静态起始等级26不是其当前等级；必须用原67 record35:u16或后续已确认成长投影的16。原client `004040de` 和手动目标选择 `004333cb` 独立用当前出战宠等级/15+1、上限7。因此六宠的候选不依赖主人4A，不投入主人SP、不先学习、不借主人MP。

同步沿现有 `entry.pet_entry` / `PetSnapshot` / `PetLifecycle` / `PetView`：完整67保留资源和等级，68屏障完成后可派生只读候选；召唤后必须由当前storage0槽0..2、完整统计和对应实体生成施放能力。口袋1:*不是caster编号。67替换、召回/死亡/升级/换图/重连均使旧预览失效，再由新代际计算；BC/BD负责实际属性更新。`SetSkillIdx@08091e50` 只选择第一个可用技能供自动逻辑，不是另一个玩家请求，也不是额外技能所有权包。

## 20/lv2的有限原配置闭合

`s_SkillData.MYD` 偏移1680、16B：`ff14020a08000e000000000088130000`，按已证`<6BHII>`严格解为：

|字段|值|
|---|---:|
|skill_index / level|20 / 2|
|consumedMp / maxTargetDistance / targetRange|10 / 8 / 0|
|requireSP / continuityTime / coolTime|14 / 0 / 5000|

requireSP是表配置字段，**不表示此宠施放另扣主人14SP**。请求无等级，server通过宠物可用技能数组读取实际等级（`0807a697–0807a6c5`）。

原Property偏移856、44B：`0300270186021409e8999ae5bcb1e69caf087430303030303031087430303031313131060a07010a00000000`。原schema13列、loader第4..12列及固定块零压缩布局现已有限闭合，不能拿其它技能模板固定下标硬套：

|原字段（0起序号）|原值|运行结构偏移|
|---|---|---|
|0 skillIndex / 1 name|20 / 虚弱术|+1 / +2|
|2 targetClass / 3 pkTargetClass|t0000001 / t0001111|+0x1f / +0x17|
|4 targetRangeClass / 5 positiveEffect|0 / 0|+0x27 / +0x28|
|6 effectIndex / 7 effectingStat / 8 maxLevel|6 / 10 / 7|+0x29 / +0x2a / +0x2b|
|9 upgradeType / 10 rquireUpdateType|1 / 0|+0x2c / +0x2d|
|11 learningGold / 12 learningSP|10 / 0|+0x30 / +0x34|

限定解码规则：header3、big-endian数据长39、尾填充1；数据前2B是10个整数字段（跳过3字符串）的零位图0x0286；整数按schema宽度1×8、4、2，其余按长度前缀读取。位1/2/7/9为零，故串后的`06 0a 07 01 0a000000`有明确字段归属。探针对整块消费长度、尾零、未知位和UTF-8严格拒绝，并以T859技能12和T875技能13的**已有命名候选**交叉复验，不声称新增通用MyISAM恢复器。仅归档这三条结构，不普查全表。学习尾字段只说明这条原表，不开放宠物学习入口。

原`skillinfo.sct`20行的名称、7级上限、目标分类和攻击描述提供独立客户端对应；原正式入口是h003的I/技能按钮内“装备宠物1/2/3”，h008允许宠技进入快捷栏。原PE `004333cb`读取对应出战宠资源的技能及当前等级，`0041b6e1`编码98。本任务未启动Windows，不宣称原拖放/焦点/音画验收。

## 最小一次施放契约

建议公共能力为 `pet_skill_capabilities[active_slot] = {profile_id:'own-pet20-level2-v1', skill:20, level:2, resource, pet_generation, pet_level:16, mp_cost:10, max_distance:8, cooldown_ms:5000, target:'monster'}`。初批仅269/208且当前16级已完整投影；不要因静态族存在便开放全部race/等级。后续按同机制扩展不需要重查协议。

建议唯一正常入口：I面板选当前出战宠→选当前怪物→预览10MP→取消或确认。POST `/api/skill/pet-target`只接 `{epoch,request_id,caster:{slot,generation,resource,level},target:{kind:4,id,generation,resource},expected:{skill:20,level:2,mp_cost:10}}`；字段是待核对期望，不赋予客户端任意发包权限。target身份尾从网关当前会话/既有目标编码策略产生，不接HTTP owner/bytes。沿现有共享操作锁、pending模型、正常恢复工具；不要复制登录驱动。

原98共11B：`98 caster:u8 skill:u8 target_kind:u8 target_entity:u16LE target_owner:u32LE target_character_slot:u8`。本批caster=当前出战槽0..2、skill20、target_kind4、target_id当前怪实体≤1023。怪目标分支跳过CheckClientInfo；原client仍带目标身份尾，不能因此对玩家目标省略身份检查。合成矢量`9800140425000000000000`仅演员0→虚构怪37，**从未发送**。98无level参数。

网关发送前在锁内重核当前epoch/ready、同演员/目标代际和资源、出战状态/等级/MP≥10、当前位置与距8条件。距离取**宠物当前cell**，不能取主人cell或历史坐标。首批宠物未参与普通攻击/自动战斗，禁止普通攻击、召回/更换、物品与其它技能并发；这是首批可归属策略，不冒称所有原版并发都禁止。新活动宠或恢复时不沿用旧actor槽的CD与历史结果。

`XBATTLE_HENCH::chkPrecondToUseSkill@080944d0`核宠状态、禁止效果、该技能available、宠MP和宠自身共享技能冷却。CD存于每只活动宠+0x4f8/+0x4fc（writer `0807c2ea`），**不是主人技能CD**；可以共用HTTP操作锁，不能把主人一次技能误锁成宠物的服务器CD。原client99中0/1/14也启动本地冷却。服务器在公式前更新CD，随机0仍可能用掉CD，不能据MP未变认为可立刻重发。

## 回执、目标与MP

- 99严格8B，packed=`caster<<13 | target_kind<<10 | target_id`；匹配当前唯一pending的caster、skill20、怪目标及冻结代际，没有request_id/手动标记。result1加**该演员本次BD stat11**是首批成功确认的最小两证，顺序不限；属性显示只服从BD/BC。无需主人MP变化，更不能靠“恰少10MP”单独关联。
- 9A严格11B，source=`caster_kind<<13 | owner_entity_id`，target=`4<<13 | monster_id`，后续result/skill/value/level。不能把宠物source.id当口袋槽，不能套99的10位packed。9A用于可见结果/表现佐证，不再次扣MP。
- 原宠MP setter `0807c6f4→080931c0`写`BD actor_slot 0B mp:u16`。拒绝99的value局部变量没有初始化保证；保留raw_result，禁止把value当CD、MP或伤害。首批可复用现有严格99 parser，暂不新增猜测伤害公式。成功伤害/怪HP应用必须沿现有单目标权威广播模型，按冻结目标代际归属；先到死亡/消失不能把旧结果作用于复用ID的新怪。
- 原公式随机0在MP扣除前返回，manual wrapper发99；result14是抵挡路径，仍到MP扣除并发99/9A（value置0）。两者不是“成功且一定有伤害”。静态明确2=MP不足、4=该宠CD、6=禁止状态、9=不可用；3/5等沿已有公共证据保留服务器约束。无效目标/身份还可能直接return而无99。未识别码/缺任一证/同槽换宠/无法排除自动结果均保持unconfirmed，重同步但不重发。
- **手动/自动不能仅凭99区分。** `IsAutoSkill@080942e0`有自动随机路径，`UseAutoSkill@080923e0`和手动UseSkill最终都进同CallSkill；自动成功亦可产生MP+99/9A。首例保持宠物非攻击、唯一手动意图，并记录前置状态。若既有战斗状态不足以排除重叠，操作记录只能称“观察到宠技能结果，归属未确认”，不能强行confirmed。
- **continuityTime=0不等于无效果槽。** effectIndex6仍经`0807cd02→0807acb0`写effect6及截止当前tick；可能继发45结束。不能显示臆造的持续削弱时间，不能等待一个长持续结束才放行，收到实际45则按已实现权威状态模型处理。音画/更深效果收益单列欠项。

## 下一步与验收边界

root先固定核当前`s_monster(type=269,208).race`、`s_SkillProperty(skillIndex=20)`上表全部13列和`s_SkillData(20,2)`8列；不得把本地旧MYD冒称当前运行配置。当前角色实际召唤后的宠等级、MP与位置通过正常完整快照确认。接线可直接实现上面的preview/cancel/单次确认与两证会话，不必先做剩余21/15/18。

首例优先269已有MP（T891历史26/33仅用于选候选，不保证fresh仍26）：召唤后的完整BC→无普通攻击的当前目标→单次20→记录原99/9A/BD及如有45/6E→收回→恢复/重登核完整宠与非目标资产。随机失败属于正常可能结果，不能自动重试到成功；正常失败、成功、未决恢复各按实际获得证据分级，不为补齐全部样本阻塞其它覆盖。首例后，更多等级/其它宠技能、自动战斗并发归属、拒绝、伤害公式/PVP/Windows音画分别排验收欠项。

当前状态是**原协议/有限原配置与离线探针完成；未生产实现、未核当前配置、未实服验收**。

## 复验与精确来源

- `python3 -B docs/evidence/t894-pet-skill-source/probe.py`：只核归档和合成，六宠推导、三个有限Property块、46畸形拒绝、0..200等级算式及3个actor请求/99矢量。
- 同命令加`--sources`：只读`research_inventory`已钉PE/ELF/ASM及原root-read.raw的6个静态表、四SCT、T891与两既有证据；stdout输出可与`source.json`逐字比对。没有配置或认证数据读取、无写缓存、无SQL/network执行。
- 原PE SHA256 `666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`；原ELF `5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`。原路径、ASM/六表/四SCT/T891 SHA、窗口VA/hex/SHA及反汇编均在`docs/evidence/t894-pet-skill-source/source.json`。默认探针只证明归档自洽，`--sources`另重新验证原文件。
- 本任务没有独有var产物；必要探针、原字节、结果全部在可跟踪证据目录，清理worktree不需保留临时源副本。
